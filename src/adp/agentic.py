"""Agentic analysis workflow. PYTHON NEVER CALLS A MODEL AND NEVER WRITES ANALYSIS TEXT.

Python selects candidates, structures the input bundle (quote-limited excerpts of eligible sources), validates the
output file that the Kiro agent wrote, and merges it into an adp-update-record/v2 record. See
docs/design/phase-1/functional/agentic-analysis.md. The deterministic template in analysis.py stays as the explicit
fallback (origin DETERMINISTIC_TEMPLATE, ai_generated false).
"""
import copy
import json
import os
import re

from . import analysis as AN
from . import collection as C
from . import delivery as D
from . import gate as G
from . import plan as P
from . import schema
from . import sitedata as S
from .util import canonical_json, iso, read_json, sha256_text, write_json

INPUT_SCHEMA = "adp-agentic-input/v1"
OUTPUT_SCHEMA = "adp-agentic-analysis/v1"
PROMPT_VERSION = "agentic-analysis-prompt/v1"
ORIGIN = "AGENT_INFERENCE"
FACT_ACCURACY = "UNCONFIRMED_PENDING_HUMAN_REVIEW"
FIELDS = ("specific_changes", "aws_developer_impact", "use_cases", "how_to_use", "applicability", "constraints",
          "compatibility", "security_considerations", "unknowns")
MAX_SECTION_LINES = 60
MAX_TEXT = 1000
FORBIDDEN_SOURCE_MARKERS = ("release-notes", "third-party", "kiro.dev")
CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
AWS_RE = re.compile(r"\b(AWS|Amazon)\b", re.I)


class AgenticError(ValueError):
    pass


def _forbidden(source_id):
    return any(m in source_id for m in FORBIDDEN_SOURCE_MARKERS)


def _allowed_sources(reg, package_id):
    """Eligible GitHub API sources of the package that are not Release Notes bodies, third-party or official-site sources."""
    return sorted(s["source_id"] for s in reg.sources(package_id)
                  if s["eligibility_status"] == "ELIGIBLE" and s["method"] == "GITHUB_API" and not _forbidden(s["source_id"]))


def _section(text, version):
    """Lines of the CHANGELOG section for `version` (heading first) or None."""
    if not text or not version:
        return None
    v = re.escape(version.lstrip("v"))
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(r"^##\s+\[?v?%s\]?(\s|$)" % v, ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def _src_ref(reg, cand, now):
    return {"source_id": cand.source_id, "role": reg.get(cand.source_id)["role"], "url": cand.url, "retrieved_at": iso(now),
            "http_status": cand.http_status, "raw_sha256": cand.raw_sha256, "content_sha256": cand.content_sha256,
            "origin": cand.origin}


def build_analysis_input(m, decision, reg, collection, now, package_cfg, quality, changelog_cand=None, synthetic=False):
    """Structured input for the agent. Section text is kept only as quote-limited line excerpts (never the whole file)."""
    c = m.candidate
    pid = package_cfg["id"]
    allowed = _allowed_sources(reg, pid)
    for sid in m.source_ids + ([changelog_cand.source_id] if changelog_cand is not None else []):
        if sid not in allowed:
            raise AgenticError("source %s is not allowed as analysis input" % sid)
    limit = min([quality.get("quote_limit_chars", 200)] + [reg.get(s)["project_policy"]["quote_limit_chars"] for s in allowed])
    ver = c.version or c.title
    kind = "release" if c.kind == "release" else "tag"
    ev = [{"ref_id": "e1", "locator": "github-%s-metadata:name" % kind, "source_id": c.source_id, "url": c.url, "excerpt": ver[:limit]},
          {"ref_id": "e2", "locator": "github-%s-metadata:status-and-date" % kind, "source_id": c.source_id, "url": c.url,
           "excerpt": ("release_status=%s; published=%s" % (c.release_status, c.published or "unknown"))[:limit]}]
    sec = _section(changelog_cand.text, c.version) if changelog_cand is not None else None
    meta = {"found": sec is not None, "total_lines": len(sec) if sec else 0, "excerpt_lines": 0, "truncated": False,
            "lines_cut_to_limit": 0}
    if sec:
        n = 3
        nonblank = [(i, ln.strip()) for i, ln in enumerate(sec) if ln.strip()]
        for i, ln in nonblank[:MAX_SECTION_LINES]:
            cut = ln[:limit]
            meta["lines_cut_to_limit"] += int(len(ln) > limit)
            loc = "CHANGELOG.md:section-heading" if i == 0 else "CHANGELOG.md:section-line-%d" % i
            ev.append({"ref_id": "e%d" % n, "locator": loc, "source_id": changelog_cand.source_id, "url": changelog_cand.url,
                       "excerpt": cut})
            n += 1
        meta["excerpt_lines"] = n - 3
        meta["truncated"] = len(nonblank) > MAX_SECTION_LINES
    srefs = [{**_src_ref(reg, c, now), "source_id": sid, "role": reg.get(sid)["role"]} for sid in m.source_ids]
    if sec is not None:
        srefs.append(_src_ref(reg, changelog_cand, now))
    name = package_cfg.get("display_name", pid)
    labels_en = {"stable": "stable", "prerelease": "prerelease", "draft": "draft", "unknown": "unclassified"}
    return {
        "schema_version": INPUT_SCHEMA, "update_id": c.update_id, "package": pid, "product": package_cfg["product"],
        "repository": package_cfg.get("repository", pid), "prepared_at": iso(now), "prompt_version": PROMPT_VERSION,
        "quote_limit_chars": limit, "allowed_source_ids": allowed, "release_notes_body_used": False,
        "synthetic": bool(synthetic), "output_schema": "schemas/agentic-analysis.schema.json",
        "candidate": {"kind": c.kind, "version": c.version, "title": c.title, "published": c.published,
                      "release_status": c.release_status, "url": c.url, "canonical_key": c.canonical_key,
                      "content_sha256": c.content_sha256, "source_ids": list(m.source_ids)},
        "plan_decision": {k: decision[k] for k in ("decision", "previous_content_sha256") if k in decision},
        "changelog_section": meta, "evidence_candidates": ev,
        "record_seed": {"title": {"en": "%s %s (%s)" % (name, ver, labels_en[c.release_status]),
                                  "ja": "%s %s(%s)" % (name, ver, AN.STATUS_JA[c.release_status])},
                        "source_type": "github_release" if c.kind == "release" else "github_tag",
                        "source_references": srefs, "collection": collection.collection_block()},
    }


def input_sha256(bundle):
    return sha256_text(canonical_json(bundle))


# ----------------------------------------------------------------------------------------------- validation

def validate_analysis_output(out, bundle):
    """Returns a list of error strings. Empty means the output may be merged. Python judges structure and grounding only."""
    if not isinstance(out, dict):
        return ["$: output is not an object"]
    errs = ["schema %s" % e for e in schema.validate(out, "agentic-analysis.schema.json")]
    if errs:
        return errs
    if bundle.get("schema_version") != INPUT_SCHEMA:
        return ["bundle: unsupported schema_version"]
    if bundle.get("release_notes_body_used") is not False:
        errs.append("bundle: Release Notes body must not be used")
    if any(_forbidden(s) for s in bundle.get("allowed_source_ids", [])):
        errs.append("bundle: forbidden source in allowed_source_ids")
    if out["update_id"] != bundle["update_id"]:
        errs.append("update_id differs from the bundle")
    if out["input_sha256"] != input_sha256(bundle):
        errs.append("input_sha256 does not match the bundle (output was written for another input)")
    allowed = set(bundle["allowed_source_ids"])
    for s in out["sources"]:
        if _forbidden(s) or s not in allowed:
            errs.append("sources: %s is not an allowed source" % s[:60])
    limit = bundle["quote_limit_chars"]
    excerpts = {e["ref_id"]: e["excerpt"] for e in bundle["evidence_candidates"]}
    quotes = {}
    for e in out["evidence"]:
        rid = e["ref_id"]
        if rid in quotes:
            errs.append("evidence: duplicate ref_id %s" % rid)
        elif rid not in excerpts:
            errs.append("evidence: ref_id %s is not in the bundle" % rid)
        elif e["quote"] not in excerpts[rid]:
            errs.append("evidence: quote for %s is not verbatim in the bundle excerpt" % rid)
        if len(e["quote"]) > limit:
            errs.append("evidence: quote for %s exceeds %d chars" % (rid, limit))
        quotes[rid] = e["quote"]
    pairs = [("summary", out["summary"])]
    insufficient = out["status"] == "INSUFFICIENT_SOURCES"
    found = bundle["changelog_section"]["found"]
    if not found and not insufficient:
        errs.append("status must be INSUFFICIENT_SOURCES when no CHANGELOG section for this version was found")
    for f in FIELDS:
        items = out["fields"][f]
        if insufficient and f != "unknowns" and items:
            errs.append("%s: must be empty when status is INSUFFICIENT_SOURCES" % f)
        if not items and (f == "unknowns" or not insufficient):
            errs.append("%s: at least one item is required (use an UNKNOWN item when nothing is known)" % f)
        for i, it in enumerate(items):
            where = "%s[%d]" % (f, i)
            refs = it.get("evidence_refs") or []
            kind = it["kind"]
            for r in refs:
                if r not in quotes:
                    errs.append("%s: evidence_ref %s has no entry in evidence" % (where, r))
            if kind == "FACT" and not refs:
                errs.append("%s: FACT without evidence_refs" % where)
            if kind == "INFERENCE" and not (it.get("basis") or "").strip():
                errs.append("%s: INFERENCE without basis" % where)
            if f == "unknowns" and kind != "UNKNOWN":
                errs.append("%s: unknowns items must be UNKNOWN" % where)
            if f == "aws_developer_impact" and kind in ("FACT", "INFERENCE") and not refs:
                errs.append("%s: ungrounded AWS developer impact (needs evidence_refs, else use UNKNOWN)" % where)
            if kind == "FACT" and AWS_RE.search(it["text"]["en"]) and not any(AWS_RE.search(quotes.get(r, "")) for r in refs):
                errs.append("%s: FACT mentions AWS or Amazon but no cited quote does" % where)
            if kind == "UNKNOWN" and refs:
                errs.append("%s: UNKNOWN must not cite evidence" % where)
            pairs.append((where, it["text"]))
    for n, t in pairs:
        ja, en = t["ja"].strip(), t["en"].strip()
        if not ja or not en:
            errs.append("%s: ja and en are both required" % n)
            continue
        if len(ja) > MAX_TEXT or len(en) > MAX_TEXT:
            errs.append("%s: text longer than %d chars" % (n, MAX_TEXT))
        if ja == en:
            errs.append("%s: ja equals en" % n)
        if len(ja) >= 10 and not CJK_RE.search(ja):
            errs.append("%s: ja text has no Japanese characters" % n)
    return errs


# ----------------------------------------------------------------------------------------------- merge

def build_record_from_output(out, bundle, now):
    """Merge a VALIDATED output into a v2 record. Raises AgenticError if validation fails."""
    errs = validate_analysis_output(out, bundle)
    if errs:
        raise AgenticError("; ".join(errs[:5]))
    uid = bundle["update_id"]
    cand, seed = bundle["candidate"], bundle["record_seed"]
    ev_by_id = {e["ref_id"]: e for e in bundle["evidence_candidates"]}
    refs = [{"ref_id": e["ref_id"], "update_id": uid, "locator": ev_by_id[e["ref_id"]]["locator"], "excerpt": e["quote"],
             "url": ev_by_id[e["ref_id"]]["url"]} for e in out["evidence"]]
    claims, sections = [], {}
    for f in FIELDS:
        sections[f] = []
        for i, it in enumerate(out["fields"][f], 1):
            cid = "%s-%d" % (f.replace("_", "-"), i)
            cl = {"claim_id": cid, "kind": it["kind"], "text": it["text"], "evidence_refs": list(it.get("evidence_refs") or [])}
            if it.get("basis"):
                cl["basis"] = it["basis"]
            claims.append(cl)
            sections[f].append(cid)
    analysis = {"origin": ORIGIN, "ai_generated": True, "accuracy": "NOT_MEASURED", "fact_accuracy": FACT_ACCURACY,
                "status": out["status"], "validated": True,
                "model": {"name": out["model"]["name"], "produced_by": "kiro-agent"}, "prompt_version": out["model"]["prompt_version"],
                "input_sha256": out["input_sha256"], "sections": sections,
                "note": "Written by the Kiro agent from the input bundle. Python validated structure and quote grounding only."}
    rec = {
        "schema_version": "adp-update-record/v2", "package": bundle["package"], "update_id": uid, "product": bundle["product"],
        "canonical_key": cand["canonical_key"], "title": seed["title"], "summary": out["summary"],
        "primary_category": None, "related_categories": [], "version": cand["version"], "release_status": cand["release_status"],
        "published_date": {"value": cand["published"], "precision": "day", "source": "github.published_at"} if cand["published"] else None,
        "updated_date": None, "retrieved_at": iso(now), "source_url": cand["url"], "source_type": seed["source_type"],
        "source_metadata": {"data_origin": "SYNTHETIC" if bundle["synthetic"] else "REAL", "analysis": analysis, "unofficial": True,
                            "repository": bundle["repository"], "changelog_section_found": bundle["changelog_section"]["found"]},
        "content_sha256": cand["content_sha256"], "claims": claims, "flagged_claims": [], "evidence_references": refs,
        "source_references": copy.deepcopy(seed["source_references"]), "collection": seed["collection"],
        "analysis_level": 3, "pipeline_stage": "ANALYZED", "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": uid, "discussion_id": None, "url": None}, "synthetic": bundle["synthetic"],
        "model_claim": out["model"]["name"],
    }
    if bundle["plan_decision"].get("decision") == "CONTENT_UPDATE":
        rec["supersedes_content_sha256"] = bundle["plan_decision"]["previous_content_sha256"]
    analysis["output_sha256"] = AN.analysis_digest(rec)
    return rec


# ----------------------------------------------------------------------------------------------- plan handling

def narrow_plan(plan, keep, reason):
    """Return a copy of plan where NEW/CONTENT_UPDATE candidates outside `keep` become PENDING(reason)."""
    plan = copy.deepcopy(plan)
    for d in plan["candidates"]:
        if d["decision"] in ("NEW", "CONTENT_UPDATE") and d["update_id"] not in keep:
            d["decision"], d["reason_code"] = "PENDING", reason
            d.pop("previous_content_sha256", None)
    counts = {"candidates": len(plan["candidates"])}
    for key, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
                     ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        counts[key] = sum(1 for d in plan["candidates"] if d["decision"] == dec)
    counts["to_process"] = counts["new"] + counts["content_update"]
    plan["counts"] = counts
    req = plan["source_completeness"]["required"]
    plan["outcome"] = P.derive_outcome(plan["package_state"], [r["status"] for r in req], counts, [r.get("scope") for r in req])
    return plan


def select_candidates(collection, plan, select=None, latest_stable=1):
    todo = {d["update_id"] for d in plan["candidates"] if d["decision"] in ("NEW", "CONTENT_UPDATE")}
    if select:
        bad = [s for s in select if s not in todo]
        if bad:
            raise AgenticError("not a NEW/CONTENT_UPDATE candidate: %s" % ", ".join(bad))
        return list(select)
    by_id = {m.update_id: m.candidate for m in collection.candidates}
    stable = sorted((u for u in todo if by_id[u].kind == "release" and by_id[u].release_status == "stable"),
                    key=lambda u: (by_id[u].published or "", u), reverse=True)
    return stable[:latest_stable]


# ----------------------------------------------------------------------------------------------- prepare / ingest

def prepare(reg, cfg, quality, adapters, now, out_dir, select=None, latest_stable=1, published=None, open_prs=None,
            orphan_branches=None, synthetic=False, session_id=None):
    """Collect, plan, pick candidates and write analysis-input/<update_id>.json. Calls no model."""
    pid = cfg["id"]
    store = C.PrivateStore()
    try:
        col = C.collect_package(reg, pid, adapters, now, store)
        sid = session_id or "%s-agentic-%s" % (pid, iso(now).replace(":", "").replace("-", "").lower())
        plan = P.build_plan(col, sid, now, published=published, open_prs=open_prs, orphan_branches=orphan_branches,
                            max_updates=10 ** 6, synthetic=synthetic, prerelease_policy=cfg["prerelease_policy"])
        # The session limit must not pick the candidates (it keeps the lowest update_ids). Selection is explicit or
        # newest stable first, and the session limit is then applied to the selection.
        chosen = select_candidates(col, plan, select, latest_stable)
        if len(chosen) > cfg["max_updates_per_session"]:
            raise AgenticError("selection exceeds max_updates_per_session=%d" % cfg["max_updates_per_session"])
        plan = narrow_plan(plan, set(chosen), "NOT_SELECTED_FOR_AGENTIC_ANALYSIS")
        plan["limits"]["max_updates_per_session"] = cfg["max_updates_per_session"]
        by_id = {m.update_id: m for m in col.candidates}
        cl = next((m.candidate for m in col.candidates
                   if m.candidate.kind == "file" and m.candidate.title == cfg.get("changelog_file", "CHANGELOG.md")), None)
        os.makedirs(os.path.join(out_dir, "analysis-input"), exist_ok=True)
        decisions = {d["update_id"]: d for d in plan["candidates"]}
        for uid in chosen:
            b = build_analysis_input(by_id[uid], decisions[uid], reg, col, now, cfg, quality, cl, synthetic)
            write_json(os.path.join(out_dir, "analysis-input", uid + ".json"), b)
    finally:
        store.cleanup()
    write_json(os.path.join(out_dir, "plan.json"), plan)
    summary = {"schema_version": "adp-agentic-prepare/v1", "package": pid, "prepared_at": iso(now), "package_state": plan["package_state"],
               "selected": chosen, "counts": plan["counts"], "scope": col.scope_summary(), "disabled_sources": col.disabled(),
               "release_notes_body_used": False, "model_called_by_python": False}
    write_json(os.path.join(out_dir, "prepare-summary.json"), summary)
    return summary


def ingest(reg, cfg, gate_cfg, out_dir, now, remote=None, published=None, open_prs=None):
    """Validate analysis-output/<id>.json against analysis-input/<id>.json, build records, run the Gate, dry-run delivery,
    export a site data preview. Rejected or missing outputs are recorded and produce no record."""
    plan0 = read_json(os.path.join(out_dir, "plan.json"))
    in_dir = os.path.join(out_dir, "analysis-input")
    results, records, bundles = [], [], {}
    for fn in sorted(os.listdir(in_dir)):
        if not fn.endswith(".json"):
            continue
        uid = fn[:-5]
        bundle = read_json(os.path.join(in_dir, fn))
        bundles[uid] = bundle
        op = os.path.join(out_dir, "analysis-output", fn)
        if not os.path.isfile(op):
            results.append({"update_id": uid, "result": "MISSING_OUTPUT", "errors": []})
            continue
        try:
            out = read_json(op)
        except ValueError:
            results.append({"update_id": uid, "result": "REJECTED", "errors": ["output is not valid JSON"]})
            continue
        errs = validate_analysis_output(out, bundle)
        if errs:
            results.append({"update_id": uid, "result": "REJECTED", "errors": errs[:20]})
            continue
        records.append(build_record_from_output(out, bundle, now))
        results.append({"update_id": uid, "result": "ACCEPTED", "errors": []})
    accepted = {r["update_id"] for r in records}
    plan = narrow_plan(plan0, accepted, "AGENTIC_OUTPUT_NOT_ACCEPTED")
    run_dir = os.path.join(out_dir, "run")
    os.makedirs(os.path.join(run_dir, "updates"), exist_ok=True)
    for r in records:
        write_json(os.path.join(run_dir, "updates", r["update_id"] + ".json"), r)
    write_json(os.path.join(run_dir, "plan.json"), plan)
    gate_res = G.run_gate(run_dir, reg, gate_cfg, published, open_prs, now)
    write_json(os.path.join(out_dir, "gate-result.json"), gate_res)
    deliveries = []
    if records and gate_res["verdict"] in ("PASS", "REVIEW") and remote is not None:
        for r in records:
            files = {"data/updates/%s/%s/data.json" % (r["update_id"], r["content_sha256"][:8]):
                     (json.dumps(r, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")}
            res = D.deliver(remote, r["update_id"], r["content_sha256"], files, gate_res, "Add %s" % r["update_id"],
                            "Dry run only.", dry_run=True)
            deliveries.append({"update_id": r["update_id"], "state": res["state"], "reason_code": res["reason_code"],
                               "branch": res["branch"], "dry_run": res["dry_run"]})
    write_json(os.path.join(out_dir, "delivery-dry-run.json"), {"results": deliveries})
    # No site data for a BLOCKed run: a record the Gate rejects is not shown, not even as a preview.
    exportable = records if gate_res["verdict"] in ("PASS", "REVIEW") else []
    index = S.export_site_data(exportable, os.path.join(out_dir, "site-data"), now,
                               states=("REVIEW_REQUIRED", "APPROVED", "PUBLISHED"), preview=True)
    summary = {"schema_version": "adp-agentic-ingest/v1", "package": cfg["id"], "generated_at": iso(now),
               "results": results, "accepted": sorted(accepted), "gate_verdict": gate_res["verdict"],
               "gate_reason_codes": gate_res["reason_codes"], "delivery_dry_run": [d["state"] for d in deliveries],
               "remote_writes": 0, "exported_items": len(index["items"]), "fact_accuracy": FACT_ACCURACY,
               "model_called_by_python": False}
    write_json(os.path.join(out_dir, "ingest-summary.json"), summary)
    return summary
