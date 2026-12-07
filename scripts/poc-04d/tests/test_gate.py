import copy
import json
import os
import subprocess
import sys
import time
import unittest

import helpers as H
from helpers import C, collect, quality_gate

CL, REL = "/changelog/cli/9-9-9/", "/repos/org/repo/releases/tags/v9.9.9-preview.1"
GATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "quality_gate.py")
SCHEMA = quality_gate.DEFAULT_SCHEMA


def write(path, obj):
    if os.path.exists(path):
        os.chmod(path, 0o600)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def claim(cid, typ="FACT", refs=("r1",), n="9.9.9", basis=None, **extra):
    c = {"claim_id": cid, "type": typ, "text_ja": "バージョン %s の変更 (#12)" % n, "text_en": "Change in %s (#12)" % n}
    if refs:
        c["evidence_refs"] = list(refs)
    if basis:
        c["basis"] = basis
    c.update(extra)
    return c


def record(src, run_id, analysis_id, level, stage, tag):
    uid, excerpt = src["update_id"], src["text"][:30]
    return {
        "schema_version": "adp-update-record/v1", "update_id": uid, "product": src["product"],
        "primary_category": src["primary_category"], "related_categories": src["related_categories"],
        "change_types": ["new_feature"], "title": src["title"], "version": src["version"],
        "release_status": src["release_status"], "published_date": src["published_date"],
        "updated_date": src["updated_date"], "retrieved_at": src["retrieved_at"], "source_url": src["source_url"],
        "source_type": src["source_type"], "source_metadata": src["source_metadata"],
        "content_sha256": src["content_sha256"], "input_sha256": src["content_sha256"],
        "summary_ja": "%s: バージョン 9.9.9 の要約 (#12)" % tag, "summary_en": "%s: summary of 9.9.9 (#12)" % tag,
        "changes": [claim("c1")], "technical_impact": [claim("t1", "INFERENCE", basis="based on change c1; assumes default config")],
        "security_considerations": [], "compatibility_considerations": [], "known_limitations": [],
        "unknowns": [{"claim_id": "u1", "type": "UNKNOWN", "text_ja": "不明な点 9.9.9", "text_en": "Unknown about 9.9.9"}],
        "evidence_references": [{"ref_id": "r1", "update_id": uid, "locator": "text", "excerpt": excerpt}],
        "analysis_level": level, "pipeline_stage": stage, "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": uid, "discussion_id": None, "url": None},
        "run_id": run_id, "analysis_id": analysis_id, "model_claim": None,
    }


class GateBase(unittest.TestCase, H.Workdir):
    cats = "CLI"

    def setUp(self):
        self.setUpWork()
        self.srv = H.Server({CL: {"body": H.kiro_html(cats=self.cats)}, REL: {"body": H.release_json()}})
        self.srv.__enter__()
        t = [{"kind": "kiro_changelog", "url": self.srv.base + CL},
             {"kind": "github_release", "repo": "org/repo", "tag": "v9.9.9-preview.1", "api_base": self.srv.base}]
        self.run_id = C.new_run_id()
        r = collect.collect_run(os.path.join(self.work, "runs"), self.run_id, t, 5, log=lambda *_: None)
        self.dir, self.manifest = r["run_dir"], r["manifest_sha256"]
        self.uids = sorted(e["update_id"] for e in read(os.path.join(self.dir, "run.json"))["sources"])
        self.src = {u: read(os.path.join(self.dir, "source-%s.json" % u)) for u in self.uids}

    def tearDown(self):
        self.srv.__exit__()
        self.tearDownWork()

    def p(self, name):
        return os.path.join(self.dir, name)

    def build(self, mode="dual"):
        for u, s in self.src.items():
            write(self.p("analysis-a-%s.json" % u), record(s, self.run_id, "analysis-a", 2 if mode == "single" else 3, "ANALYZED", "A"))
            if mode == "dual":
                write(self.p("analysis-b-%s.json" % u), record(s, self.run_id, "analysis-b", 3, "ANALYZED", "B"))
                g = record(s, self.run_id, "aggregate", 4, "CROSS_CHECKED", "G")
                g["cross_check"] = {"dual_analysis_complete": True,
                                    "analysis_a_sha256": C.sha256_file(self.p("analysis-a-%s.json" % u)),
                                    "analysis_b_sha256": C.sha256_file(self.p("analysis-b-%s.json" % u)),
                                    "human_review_items": [{"item": "check translation"}]}
                write(self.p("aggregate-%s.json" % u), g)

    def edit(self, name, fn):
        path = self.p(name)
        obj = read(path)
        fn(obj)
        write(path, obj)

    def gate(self, mode="dual", stage="analyzed", **kw):
        return quality_gate.Gate(self.dir, stage, mode, kw.pop("expected", self.manifest), **kw).run_all()

    def failed(self, rep):
        return set(rep["failed_checks"])

    def assertRejected(self, rep, check_prefix):
        self.assertEqual(rep["overall"], "FAILED")
        self.assertTrue(any(c.startswith(check_prefix) for c in rep["failed_checks"]),
                        "expected a failed check starting with %r, got %s" % (check_prefix, rep["failed_checks"]))


class Positive(GateBase):
    def test_collected_stage_passes(self):
        rep = self.gate(stage="collected")
        self.assertEqual((rep["overall"], rep["counts"]["failed"]), ("PASSED", 0), rep["failed_checks"])
        self.assertTrue(rep["coverage"]["manifest_anchored"])

    def test_dual_passes_and_never_recommends_approval(self):
        self.build("dual")
        rep = self.gate()
        self.assertEqual(rep["overall"], "PASSED", [c for c in rep["checks"] if c["result"] == "FAILED"])
        for v in rep["per_update"].values():
            self.assertEqual(v["recommended_review_status"], "REVIEW_REQUIRED")
        text = json.dumps(rep)
        self.assertNotIn('"APPROVED"', text.replace("claims", ""))
        self.assertIn("NOT_PROVEN", rep["coverage"]["model_verification"])
        self.assertIn("NOT_PERFORMED", rep["coverage"]["semantic_checks"])
        self.assertIn("SUBSET_STDLIB", rep["coverage"]["schema_validation"])
        self.assertEqual(rep["coverage"]["schema_keywords_unsupported"], [])

    def test_single_model_mode_passes_with_only_analysis_a(self):
        self.build("single")
        self.assertEqual(self.gate("single")["overall"], "PASSED")

    def test_single_mode_rejects_wrong_analysis_level(self):
        self.build("single")
        self.edit("analysis-a-%s.json" % self.uids[0], lambda o: o.update(analysis_level=1))
        self.assertRejected(self.gate("single"), "record.level")

    def test_unanchored_manifest_is_warning_unless_required(self):
        self.build("dual")
        rep = self.gate(expected=None)
        self.assertEqual(rep["overall"], "PASSED")
        self.assertGreaterEqual(rep["counts"]["warnings"], 1)
        self.assertFalse(rep["coverage"]["manifest_anchored"])
        self.assertRejected(self.gate(expected=None, require_anchor=True), "manifest.anchor")

    def test_validation_json_hashes_cover_artifacts(self):
        self.build("dual")
        rep = self.gate()
        self.assertIn("run.json", rep["artifact_sha256"])
        self.assertEqual(rep["artifact_sha256"]["run.json"], C.sha256_file(self.p("run.json")))
        self.assertTrue(any(k.startswith("analysis-a-") for k in rep["artifact_sha256"]))


class Integrity(GateBase):
    def test_missing_required_files(self):
        self.build("dual")
        u = self.uids[0]
        for name, prefix in (("analysis-a-%s.json", "analysis_a"), ("analysis-b-%s.json", "analysis_b"), ("aggregate-%s.json", "aggregate")):
            with self.subTest(name):
                path = self.p(name % u)
                data = read(path)
                os.remove(path)
                self.assertRejected(self.gate(), prefix + ".exists")
                write(path, data)

    def test_one_analysis_missing_is_never_dual_success(self):
        self.build("dual")
        u = self.uids[0]
        os.remove(self.p("analysis-b-%s.json" % u))
        rep = self.gate()
        self.assertRejected(rep, "analysis_b.exists")
        self.assertRejected(rep, "dual.complete")

    def test_missing_source_and_manifest(self):
        os.remove(self.p("source-%s.json" % self.uids[0]))
        self.assertRejected(self.gate(stage="collected"), "source.exists")
        os.chmod(self.p("run.json"), 0o600)
        os.remove(self.p("run.json"))
        self.assertRejected(self.gate(stage="collected"), "manifest.exists")

    def test_empty_file_rejected(self):
        self.build("dual")
        open(self.p("analysis-a-%s.json" % self.uids[0]), "w").close()
        self.assertRejected(self.gate(), "analysis_a.nonempty")

    def test_invalid_json_rejected(self):
        self.build("dual")
        with open(self.p("analysis-b-%s.json" % self.uids[0]), "w") as f:
            f.write('{"update_id": ')
        self.assertRejected(self.gate(), "analysis_b.json")

    def test_json_non_object_rejected(self):
        self.build("dual")
        write(self.p("aggregate-%s.json" % self.uids[0]), ["x"])
        self.assertRejected(self.gate(), "aggregate.json")

    def test_source_tampering_changes_hash_checks(self):
        self.edit("source-%s.json" % self.uids[0], lambda o: o.update(text=o["text"] + " injected"))
        rep = self.gate(stage="collected")
        self.assertRejected(rep, "source.content_sha256")
        self.assertRejected(rep, "source.file_sha256")

    def test_raw_response_tampering(self):
        raw = self.p("raw/%s.raw" % self.uids[0])
        os.chmod(raw, 0o600)
        with open(raw, "ab") as f:
            f.write(b"x")
        self.assertRejected(self.gate(stage="collected"), "source.raw_sha256")

    def test_manifest_rewritten_is_caught_only_with_anchor(self):
        self.edit("run.json", lambda o: o.update(note="edited"))
        self.assertRejected(self.gate(stage="collected"), "manifest.anchor")
        self.assertEqual(self.gate(stage="collected", expected=None)["overall"], "PASSED")  # unanchored: not detectable

    def test_analysis_input_hash_mismatch(self):
        self.build("dual")
        self.edit("analysis-a-%s.json" % self.uids[0], lambda o: o.update(input_sha256="0" * 64))
        self.assertRejected(self.gate(), "record.input_sha256")

    def test_aggregate_citing_stale_analysis_hash(self):
        self.build("dual")
        u = self.uids[0]
        self.edit("analysis-a-%s.json" % u, lambda o: o.update(summary_en="A2: summary of 9.9.9 (#12)", summary_ja="A2: バージョン 9.9.9 の要約 (#12)"))
        self.assertRejected(self.gate(), "dual.aggregate_hash_a")

    def test_identical_analyses_rejected(self):
        self.build("dual")
        u = self.uids[0]
        write(self.p("analysis-b-%s.json" % u), read(self.p("analysis-a-%s.json" % u)))
        rep = self.gate()
        self.assertRejected(rep, "dual.distinct")

    def test_duplicate_update_id_in_manifest(self):
        os.chmod(self.p("run.json"), 0o600)
        run = read(self.p("run.json"))
        run["sources"].append(copy.deepcopy(run["sources"][0]))
        write(self.p("run.json"), run)
        self.assertRejected(self.gate(stage="collected", expected=None), "update_id.unique")

    def test_other_run_id_mixed_in(self):
        self.build("dual")
        other = C.new_run_id()
        self.edit("analysis-b-%s.json" % self.uids[0], lambda o: o.update(run_id=other))
        self.assertRejected(self.gate(), "record.run_id")

    def test_reused_older_artifact_by_mtime(self):
        self.build("dual")
        path = self.p("analysis-a-%s.json" % self.uids[0])
        old = time.time() - 3600
        os.utime(path, (old, old))
        self.assertRejected(self.gate(), "artifact.fresh")

    def test_artifact_for_unknown_update_is_orphan(self):
        self.build("dual")
        write(self.p("analysis-a-kiro-changelog-cli-0-0-0.json"), {"x": 1})
        self.assertRejected(self.gate(), "artifact.orphan")

    def test_partial_collection_fails(self):
        os.chmod(self.p("run.json"), 0o600)
        run = read(self.p("run.json"))
        run.update(status="partial", failures=[{"target": "t", "kind": "timeout", "message": "m"}])
        write(self.p("run.json"), run)
        self.assertRejected(self.gate(stage="collected", expected=None), "manifest.status_complete")


class Content(GateBase):
    def mutate(self, fn, which="analysis-a"):
        self.build("dual")
        u = self.uids[0]
        self.edit("%s-%s.json" % (which, u), fn)
        if which != "aggregate":  # keep the aggregate's cited hashes in sync so only the intended defect remains
            def sync(g):
                g["cross_check"]["analysis_a_sha256"] = C.sha256_file(self.p("analysis-a-%s.json" % u))
                g["cross_check"]["analysis_b_sha256"] = C.sha256_file(self.p("analysis-b-%s.json" % u))
            self.edit("aggregate-%s.json" % u, sync)
        return self.gate()

    def test_missing_required_attribute(self):
        self.assertRejected(self.mutate(lambda o: o.pop("summary_en")), "record.schema")

    def test_wrong_attribute_type(self):
        self.assertRejected(self.mutate(lambda o: o.update(title=123)), "record.schema")

    def test_invalid_status_value(self):
        self.assertRejected(self.mutate(lambda o: o.update(review_status="DONE")), "record.schema")
        self.assertRejected(self.mutate(lambda o: o.update(pipeline_stage="FINISHED")), "record.schema")

    def test_ai_self_declared_approval_and_publication_rejected(self):
        for status in ("APPROVED", "PUBLISHED"):
            with self.subTest(status):
                rep = self.mutate(lambda o: o.update(review_status=status, approval={"approved_by": "ai", "approved_at": "now", "approval_ref": "self"},
                                                     publication={"published_at": "now", "deployment_ref": "self"}))
                self.assertRejected(rep, "record.no_ai_approval")

    def test_approved_without_approval_record_fails_schema_too(self):
        self.assertRejected(self.mutate(lambda o: o.update(review_status="APPROVED")), "record.schema")

    def test_validation_failed_not_allowed_as_ai_artifact_state(self):
        self.assertRejected(self.mutate(lambda o: o.update(review_status="VALIDATION_FAILED")), "record.review_status")

    def test_aggregate_cross_checked_with_unresolved_human_items_is_allowed(self):
        self.build("dual")
        rep = self.gate()
        g = read(self.p("aggregate-%s.json" % self.uids[0]))
        self.assertTrue(g["cross_check"]["human_review_items"])
        self.assertEqual((g["pipeline_stage"], g["review_status"]), ("CROSS_CHECKED", "REVIEW_REQUIRED"))
        self.assertEqual(rep["overall"], "PASSED")

    def test_wrong_pipeline_stage_for_aggregate(self):
        self.assertRejected(self.mutate(lambda o: o.update(pipeline_stage="ANALYZED"), "aggregate"), "record.pipeline_stage")

    def test_japanese_or_english_missing(self):
        self.assertRejected(self.mutate(lambda o: o["changes"][0].pop("text_ja")), "record.schema")
        self.assertRejected(self.mutate(lambda o: o["changes"][0].update(text_en="")), "record.schema")
        self.assertRejected(self.mutate(lambda o: o.update(summary_ja="")), "record.schema")

    def test_bilingual_token_mismatch(self):
        rep = self.mutate(lambda o: o["changes"][0].update(text_ja="バージョン 9.9.9 の変更"))  # PR number dropped in ja
        self.assertRejected(rep, "bilingual.parity")

    def test_fact_requires_evidence_and_existing_refs(self):
        self.assertRejected(self.mutate(lambda o: o["changes"][0].pop("evidence_refs")), "claim.fact_has_evidence")
        self.assertRejected(self.mutate(lambda o: o["changes"][0].update(evidence_refs=["nope"])), "claim.refs_exist")

    def test_evidence_excerpt_must_exist_in_source(self):
        rep = self.mutate(lambda o: o["evidence_references"][0].update(excerpt="this text is not in the source"))
        self.assertRejected(rep, "evidence.excerpt_in_source")

    def test_evidence_excerpt_length_limited_by_schema(self):
        self.assertRejected(self.mutate(lambda o: o["evidence_references"][0].update(excerpt="x" * 201)), "record.schema")

    def test_metadata_locator_must_name_collected_field(self):
        ok = self.mutate(lambda o: o["evidence_references"].append({"ref_id": "r2", "update_id": o["update_id"], "locator": "metadata:version"}))
        self.assertEqual(ok["overall"], "PASSED")
        bad = self.mutate(lambda o: o["evidence_references"].append({"ref_id": "r2", "update_id": o["update_id"], "locator": "metadata:no_such"}))
        self.assertRejected(bad, "evidence.locator")

    def test_published_unsupported_or_contradicted_claims_rejected(self):
        for typ in ("UNSUPPORTED", "CONTRADICTED"):
            with self.subTest(typ):
                self.assertRejected(self.mutate(lambda o: o["technical_impact"].append(claim("x1", typ, refs=()))), "claim.published_type")

    def test_inference_needs_basis_but_is_not_a_violation(self):
        self.assertRejected(self.mutate(lambda o: o["technical_impact"][0].pop("basis")), "claim.inference_basis")
        rep = self.mutate(lambda o: o["technical_impact"].append(claim("t2", "INFERENCE", refs=(), basis="reasoned from c1")))
        self.assertEqual(rep["overall"], "PASSED")

    def test_flagged_claims_counted_once_per_dedupe_key(self):
        def add(o):
            o["flagged_claims"] = [claim("f1", "UNSUPPORTED", refs=(), dedupe_key="k1"), claim("f2", "UNSUPPORTED", refs=(), dedupe_key="k1"),
                                   claim("f3", "CONTRADICTED", refs=(), dedupe_key="k2")]
        rep = self.mutate(add)
        self.assertEqual(rep["overall"], "PASSED")
        warn = [c for c in rep["checks"] if c["id"] == "flagged.count"]
        self.assertEqual(len(warn), 1)
        self.assertIn("2 distinct", warn[0]["detail"])

    def test_duplicate_claim_ids_rejected(self):
        self.assertRejected(self.mutate(lambda o: o["changes"].append(claim("c1"))), "claim.unique_id")

    def test_discussion_cannot_be_invented(self):
        self.assertRejected(self.mutate(lambda o: o["discussion"].update(discussion_id="D_kwDOxxxx")), "record.discussion")
        self.assertRejected(self.mutate(lambda o: o["discussion"].update(key="other-id-123")), "record.discussion")

    def test_product_category_consistency(self):
        kiro = [u for u in self.uids if u.startswith("kiro")][0]
        aidlc = [u for u in self.uids if u.startswith("aidlc")][0]
        self.build("dual")
        self.edit("analysis-a-%s.json" % kiro, lambda o: o.update(primary_category="Nonexistent"))
        self.assertRejected(self.gate(), "record.category")
        self.build("dual")
        self.edit("analysis-a-%s.json" % aidlc, lambda o: o.update(primary_category="CLI"))
        self.assertRejected(self.gate(), "record.category")
        self.build("dual")
        self.edit("analysis-a-%s.json" % kiro, lambda o: o.update(primary_category=None, related_categories=["IDE"]))
        self.assertRejected(self.gate(), "record.category")

    def test_product_identity_changed_by_analysis(self):
        self.assertRejected(self.mutate(lambda o: o.update(product="Kiro" if o["product"] == "AI-DLC" else "AI-DLC")), "record.source_identity")

    def test_archived_level_needs_no_analysis_fields(self):
        v = quality_gate.schema_lite.Validator(read(SCHEMA))
        s = next(iter(self.src.values()))
        rec = record(s, self.run_id, "analysis-a", 1, "COLLECTED", "x")
        for k in ("summary_ja", "summary_en", "changes", "change_types", "technical_impact", "security_considerations",
                  "compatibility_considerations", "known_limitations", "unknowns"):
            rec.pop(k)
        self.assertEqual(v.validate(rec), [])
        rec["analysis_level"] = 2
        self.assertTrue(any("summary_ja" in m for _, m in v.validate(rec)))


class Unclassified(GateBase):
    cats = None  # Kiro page without any category attribute

    def test_unclassified_kiro_update_is_kept_and_visible_in_product_view(self):
        kiro = [u for u in self.uids if u.startswith("kiro")][0]
        self.assertIsNone(self.src[kiro]["primary_category"])
        self.build("dual")
        self.assertEqual(self.gate()["overall"], "PASSED")
        updates = [read(self.p("aggregate-%s.json" % u)) for u in self.uids]
        self.assertEqual(len(C.select_view(updates, "overview")), 2)
        self.assertIn(kiro, [u["update_id"] for u in C.select_view(updates, "product", "Kiro")])
        for cat in ("CLI", "General", "IDE"):
            self.assertNotIn(kiro, [u["update_id"] for u in C.select_view(updates, "category", ("Kiro", cat))])


class MultiCategory(GateBase):
    cats = "Models, CLI"

    def test_update_appears_in_each_related_category_with_one_record(self):
        self.build("dual")
        self.assertEqual(self.gate()["overall"], "PASSED")
        kiro = [u for u in self.uids if u.startswith("kiro")][0]
        updates = [read(self.p("aggregate-%s.json" % u)) for u in self.uids]
        for cat in ("Models", "CLI"):
            self.assertEqual([u["update_id"] for u in C.select_view(updates, "category", ("Kiro", cat))], [kiro])
        self.assertEqual([u["update_id"] for u in C.select_view(updates, "category", ("Kiro", "General"))], [])


class MetadataIntegrity(GateBase):
    """Collected values are authoritative: an analysis may not change or invent them."""

    def uid(self, prefix):
        return [u for u in self.uids if u.startswith(prefix)][0]

    def assert_field_rejected(self, prefix, field, fn):
        self.build("dual")
        u = self.uid(prefix)
        self.edit("analysis-a-%s.json" % u, fn)
        self.edit("aggregate-%s.json" % u, lambda g: g["cross_check"].update(analysis_a_sha256=C.sha256_file(self.p("analysis-a-%s.json" % u))))
        rep = self.gate()
        self.assertRejected(rep, "record.metadata.%s" % field)
        self.assertNotIn("record.schema", rep["failed_checks"])  # the edit is schema-valid: only the metadata check can catch it

    def test_title_differs(self):
        self.assert_field_rejected("kiro", "title", lambda o: o.update(title="A different title"))

    def test_version_differs(self):
        self.assert_field_rejected("kiro", "version", lambda o: o.update(version="1.0.0"))

    def test_published_date_differs(self):
        self.assert_field_rejected("kiro", "published_date", lambda o: o.update(
            published_date={"value": "2020-01-01", "precision": "day", "source": "html:article>time(text)"}))

    def test_published_date_cannot_be_dropped(self):
        self.assert_field_rejected("aidlc", "published_date", lambda o: o.update(published_date=None))

    def test_updated_date_cannot_be_invented_when_source_is_null(self):
        self.assert_field_rejected("kiro", "updated_date", lambda o: o.update(
            updated_date={"value": "2027-01-01", "precision": "day", "source": "analysis"}))

    def test_release_status_differs(self):
        self.assert_field_rejected("aidlc", "release_status", lambda o: o.update(release_status="stable"))

    def test_primary_category_differs_even_if_valid_in_registry(self):
        self.assert_field_rejected("kiro", "primary_category", lambda o: o.update(primary_category="IDE"))

    def test_related_categories_differ_even_if_valid_in_registry(self):
        self.assert_field_rejected("kiro", "related_categories", lambda o: o.update(related_categories=["IDE"]))

    def test_source_commit_differs(self):
        def f(o):
            o["source_metadata"]["source_commit"] = "b" * 40
        self.assert_field_rejected("aidlc", "source_commit", f)

    def test_source_type_differs(self):
        self.assert_field_rejected("kiro", "source_type", lambda o: o.update(source_type="blog_post"))

    def test_retrieved_at_differs(self):
        self.assert_field_rejected("kiro", "retrieved_at", lambda o: o.update(retrieved_at="2020-01-01T00:00:00Z"))

    def test_other_source_metadata_differs(self):
        def f(o):
            o["source_metadata"]["etag"] = '"forged"'
        self.assert_field_rejected("kiro", "source_metadata", f)

    def test_unmodified_analysis_passes_and_inference_is_still_allowed(self):
        self.build("dual")
        rep = self.gate()
        self.assertEqual(rep["overall"], "PASSED")
        self.assertFalse([c for c in rep["checks"] if c["id"].startswith("record.metadata") and c["result"] != "PASSED"])
        self.assertTrue(any(c["id"] == "claim.inference_basis" for c in rep["checks"]))


class MetadataIntegrityUnclassified(GateBase):
    cats = None

    def test_null_category_stays_null(self):
        self.build("dual")
        kiro = [u for u in self.uids if u.startswith("kiro")][0]
        self.edit("analysis-a-%s.json" % kiro, lambda o: o.update(primary_category="CLI"))
        self.assertRejected(self.gate(), "record.metadata.primary_category")


class Spy:
    """Records every path the gate hashes or parses, so tests can prove an outside file was never read."""

    def __enter__(self):
        self.seen = set()
        self.o_hash, self.o_read = C.sha256_file, C.read_json

        def note(p):
            self.seen.add(os.path.realpath(p))
            self.seen.add(os.path.abspath(p))

        def h(p):
            note(p)
            return self.o_hash(p)

        def r(p):
            note(p)
            return self.o_read(p)
        C.sha256_file, C.read_json = h, r
        return self

    def __exit__(self, *a):
        C.sha256_file, C.read_json = self.o_hash, self.o_read


class ArtifactBoundary(GateBase):
    def setUp(self):
        super().setUp()
        self.outside_dir = os.path.join(self.work, "outside")
        os.makedirs(self.outside_dir)
        self.outside = os.path.join(self.outside_dir, "outside.json")
        with open(self.outside, "w") as f:
            f.write('{"synthetic": "harmless"}')

    def gate_spy(self, **kw):
        with Spy() as spy:
            rep = self.gate(**kw)
        self.assertNotIn(os.path.realpath(self.outside), spy.seen, "gate read a file outside the run directory")
        return rep

    def set_raw_file(self, value, uid=None):
        uid = uid or self.uids[0]

        def f(o):
            for e in o["sources"]:
                if e["update_id"] == uid:
                    e["raw_file"] = value
        self.edit("run.json", f)

    def test_normal_run_has_no_path_findings(self):
        self.build("dual")
        rep = self.gate_spy()
        self.assertEqual(rep["overall"], "PASSED")
        self.assertFalse([c for c in rep["checks"] if c["id"].startswith("path.") and c["result"] != "PASSED"])

    def test_raw_file_absolute_path_rejected_and_not_read(self):
        self.set_raw_file(self.outside)
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.boundary")
        self.assertNotIn(("source.raw_sha256", self.uids[0]), [(c["id"], c["update_id"]) for c in rep["checks"]])

    def test_raw_file_outside_run_dir_rejected(self):
        for value in ("../outside/outside.json", "raw/../../outside/outside.json", "./raw/x", "raw//x", ""):
            with self.subTest(value):
                self.set_raw_file(value)
                rep = self.gate_spy(stage="collected", expected=None)
                self.assertRejected(rep, "path.boundary")

    def test_raw_file_must_be_the_expected_path(self):
        self.set_raw_file("run.json")  # inside the run dir, but not this update's raw file
        self.assertRejected(self.gate_spy(stage="collected", expected=None), "path.boundary")
        self.set_raw_file("raw/%s.raw" % self.uids[1])
        self.assertRejected(self.gate_spy(stage="collected", expected=None), "path.boundary")

    def test_raw_file_wrong_type_rejected(self):
        self.set_raw_file(None)
        self.assertRejected(self.gate_spy(stage="collected", expected=None), "path.boundary")

    def test_raw_file_symlink_to_outside_rejected_and_not_read(self):
        u = self.uids[0]
        raw = self.p("raw/%s.raw" % u)
        os.chmod(raw, 0o600)
        os.remove(raw)
        os.symlink(self.outside, raw)
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.boundary")
        self.assertRejected(rep, "path.symlink")

    def test_raw_directory_symlinked_outside_rejected(self):
        u = self.uids[0]
        shutil_rmtree(self.p("raw"))
        with open(os.path.join(self.outside_dir, "%s.raw" % u), "w") as f:
            f.write("synthetic")
        os.symlink(self.outside_dir, self.p("raw"))
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.boundary")
        self.assertRejected(rep, "path.symlink")

    def test_source_file_symlink_rejected_and_not_read(self):
        u = self.uids[0]
        src = self.p("source-%s.json" % u)
        os.chmod(src, 0o600)
        os.remove(src)
        os.symlink(self.outside, src)
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.boundary")

    def test_analysis_and_aggregate_symlinks_rejected_and_not_read(self):
        for prefix in ("analysis-a", "analysis-b", "aggregate"):
            with self.subTest(prefix):
                self.build("dual")
                path = self.p("%s-%s.json" % (prefix, self.uids[0]))
                os.remove(path)
                os.symlink(self.outside, path)
                self.assertRejected(self.gate_spy(), "path.boundary")
                os.remove(path)

    def test_manifest_symlink_rejected_and_not_read(self):
        os.chmod(self.p("run.json"), 0o600)
        os.remove(self.p("run.json"))
        os.symlink(self.outside, self.p("run.json"))
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.boundary")

    def test_hashed_inventory_never_follows_symlinks_outside(self):
        self.build("dual")
        os.symlink(self.outside, self.p("notes.json"))
        rep = self.gate_spy()
        self.assertRejected(rep, "path.symlink")
        self.assertEqual(rep["artifact_sha256"]["notes.json"], "SYMLINK_NOT_READ")

    def test_symlinked_directory_in_run_dir_rejected(self):
        os.symlink(self.outside_dir, self.p("extra"))
        rep = self.gate_spy(stage="collected", expected=None)
        self.assertRejected(rep, "path.symlink")

    def test_boundary_violation_exit_code_is_nonzero(self):
        self.build("dual")
        os.symlink(self.outside, self.p("notes.json"))
        r = subprocess.run([sys.executable, GATE, "--run-dir", self.dir, "--expected-manifest-sha256", self.manifest],
                           capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("FAILED path.symlink", r.stdout)


def shutil_rmtree(path):
    import shutil
    for root, dirs, files in os.walk(path):
        os.chmod(root, 0o700)
    shutil.rmtree(path)


class Cli(GateBase):
    def run_cli(self, *extra):
        return subprocess.run([sys.executable, GATE, "--run-dir", self.dir, *extra], capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})

    def test_exit_codes_and_validation_json_written_by_script(self):
        self.build("dual")
        ok = self.run_cli("--expected-manifest-sha256", self.manifest)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("GATE PASSED", ok.stdout)
        v = read(self.p("validation.json"))
        self.assertEqual(v["overall"], "PASSED")
        self.assertEqual(v["generated_by"], "scripts/poc-04d/quality_gate.py (deterministic, no LLM)")
        os.remove(self.p("analysis-b-%s.json" % self.uids[0]))
        bad = self.run_cli("--expected-manifest-sha256", self.manifest)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("FAILED analysis_b.exists", bad.stdout)
        self.assertEqual(read(self.p("validation.json"))["overall"], "FAILED")

    def test_usage_error_exit_code(self):
        self.assertEqual(self.run_cli("--expected-manifest-sha256", "nothex").returncode, 2)
        self.assertEqual(subprocess.run([sys.executable, GATE], capture_output=True).returncode, 2)

    def test_missing_run_dir_fails(self):
        r = subprocess.run([sys.executable, GATE, "--run-dir", os.path.join(self.work, "nope"), "--out", os.path.join(self.work, "o.json")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)

    def test_validation_json_is_not_counted_as_artifact_on_rerun(self):
        self.build("dual")
        self.run_cli()
        rep = self.gate()
        self.assertNotIn("validation.json", rep["artifact_sha256"])


class SchemaLite(unittest.TestCase):
    def test_reports_unsupported_keywords_instead_of_claiming_support(self):
        v = quality_gate.schema_lite.Validator({"type": "object", "patternProperties": {"x": {}}, "properties": {"a": {"format": "uri", "type": "string"}}})
        self.assertEqual(v.validate({"a": "x"}), [])
        self.assertEqual(v.unsupported, {"patternProperties"})
        self.assertEqual(v.ignored, {"format"})


if __name__ == "__main__":
    unittest.main()
