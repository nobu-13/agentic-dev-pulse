"""WP10: the Historical Backfill (adp.backfill) for package kiro. It reuses the backfill state file, its statuses and tiers, `backfill-init`, `backfill-run`,
`backfill-complete` and `backfill-status`. Python never calls a model and no gate is bypassed: this module only keeps the WORK LIST.

Inventory (`build_inventory`): a read-only snapshot made from ONE plan.json of package kiro (every candidate of the collection plan, so the snapshot is as complete as the
plan: COMPLETE only when every REQUIRED source of the plan was read OK and exhaustively) plus the Kiro Crew CHANGELOG.md section list. It records, per candidate, the
facts the plan already holds (decision, reason code, category, content hash, sources), and the mapping of the Crew CHANGELOG sections to tags and kiro.dev crew entries.
No entry body is read at inventory time.

State (`init_state`): the same file as the AI-DLC backfill (backfill-state.json, schema adp-backfill-state/v1, mode HISTORICAL_BACKFILL_HUMAN_STARTED) with items of
kind KIRO_ENTRY. The existing statuses carry the answer to "collected, generated, insufficient evidence, unobtainable, duplicate":

  PENDING      collected, a candidate for analysis, not prepared yet
  PREPARED     in the current batch (batch.json) or analysed once already (candidate.kind RUN_STATE): waits for run-state-persist / ingest, Quality Gate
  DONE         analysis persisted in the run state (stage INGESTED, gate verdict PASS or REVIEW, files verified): an article can be delivered; never published here. DONE does NOT mean delivered: the state has no delivered status, delivery is tracked by Draft PRs (see DONE_MEANS)
  FAILED       the analysis or its run state is not valid (error says why); INSUFFICIENT_SOURCES outputs end here with that code
  SKIPPED      not analysed on purpose; `error` starts with a code: EXCLUDED:<plan reason code> (prerelease, insider, unconfirmed product tag, no CHANGELOG section,
               supporting file) or DUPLICATE_OF:<update id> (a kiro.dev Crew entry whose release has its own tag article)

`batch.json` (written by `backfill-run`) is the manual batch: `kiro-run --backfill-work-dir` raises the analysis cap from 3 to the batch size (at most BATCH_MAX = 25, the
per-process entry page limit) only for that batch. Decision, Permission Gate, run-targets-verify, Quality Gate, Candidate Gate, Delivery Gate and Human gate are unchanged.
"""
import base64
import os
import re

from . import backfill as BF
from . import inventory as INV
from . import pinning as PIN
from . import run_state as RS
from .util import iso, read_json, sha256_text, write_json

PACKAGE = "kiro"
SCHEMA = "adp-kiro-backfill-inventory/v1"
BATCH_FILE = "batch.json"
BATCH_SCHEMA = "adp-kiro-backfill-batch/v1"
BATCH_MAX = 25
KIND = "KIRO_ENTRY"
CHANGELOG_PATH = "CHANGELOG.md"
_HEAD = re.compile(r"^##\s+\[?v?(?P<ver>\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\]?(?P<rest>.*)$")
_STABLE_TAG = re.compile(r"^kiro-tag-v(\d+\.\d+\.\d+)$")
_RC_TAG = re.compile(r"^kiro-tag-v(\d+\.\d+\.\d+)-(rc|insider)\.(\d+)$")
_CREW_ENTRY = re.compile(r"^kiro-changelog-crew-(\d+(?:-\d+)+)$")


def category_of(uid):
    """ide, cli, web, models, crew, general, extensions, mobile, govcloud, blog, file (CHANGELOG.md and README.md of the Crew repository, supporting files) or tag (a Kiro Crew git tag) from a plan update id."""
    if uid.startswith("kiro-tag-"):
        return "tag"
    if uid.startswith("kiro-blog-"):
        return "blog"
    if uid.startswith("kiro-file-"):
        return "file"
    m = re.match(r"^kiro-changelog-([a-z0-9]+)-", uid)
    return m.group(1) if m else "unknown"


# Division of each plan category (WP10): crew covers its kiro.dev entries, its git tags and its supporting files; blog has no division.
DIVISION_OF_CATEGORY = {"ide": "ide", "cli": "cli", "web": "web", "crew": "crew", "tag": "crew", "file": "crew", "models": "models",
                        "general": "general", "extensions": "extensions", "mobile": "mobile"}
DIVISION_ORDER = ("ide", "cli", "web", "crew", "models", "general", "extensions", "mobile", "powers")
_POWERS_SLUG = re.compile(r"(?:^|-)powers?(?:-|$)")


def division_counts(items):
    """Candidates per division (ide, cli, web, crew, models, general, extensions, mobile, powers) plus `blog` (no division) and `other` (a category without a
    division), summing to the number of items. A kiro.dev entry belongs to the division of the category in its update id. Powers has no category of its own
    on kiro.dev (no powers.md index): `powers` counts entries whose update id slug names Powers as a category and is 0 otherwise; `powers_mentions` lists the
    update ids whose slug mentions Powers (the entry keeps its own division)."""
    out = dict.fromkeys(DIVISION_ORDER, 0)
    out["blog"] = out["other"] = 0
    mentions = []
    for it in items:
        cat = it["category"]
        if cat == "blog":
            out["blog"] += 1
        elif cat == "powers":
            out["powers"] += 1
        elif cat in DIVISION_OF_CATEGORY:
            out[DIVISION_OF_CATEGORY[cat]] += 1
        else:
            out["other"] += 1
        if cat != "tag" and _POWERS_SLUG.search(it["update_id"]):
            mentions.append(it["update_id"])
    out["powers_mentions"] = sorted(mentions)
    return out


def crew_entry_version(uid):
    """The version a kiro.dev Crew entry key names (`0-16` is 0.16.0, `0-14-1` is 0.14.1), or None for a key that is not a version."""
    m = _CREW_ENTRY.match(uid)
    if not m:
        return None
    parts = m.group(1).split("-")
    return ".".join((parts + ["0", "0"])[:3]) if len(parts) <= 3 else None


def changelog_sections(text):
    """The `## [x.y.z]` sections of CHANGELOG.md in file order: version, heading, 1-based first and last line, non-blank line count, section hash, section facts."""
    lines = text.replace("\r\n", "\n").split("\n")
    heads = [(i, _HEAD.match(ln)) for i, ln in enumerate(lines) if ln.startswith("## ")]
    out = []
    for n, (i, m) in enumerate(heads):
        end = heads[n + 1][0] if n + 1 < len(heads) else len(lines)
        if not m:
            continue
        facts = INV.section_facts(text, m.group("ver"))
        out.append({"version": m.group("ver"), "heading": lines[i].strip().replace("\u2014", "-"), "first_line": i + 1, "last_line": end,
                    "nonblank_lines": facts["nonblank_lines"] if facts else 0, "feature_bullets": facts["feature_bullets"] if facts else 0,
                    "breaking_marker": facts["breaking_marker"] if facts else False, "section_sha256": facts["section_sha256"] if facts else None})
    return out


def crew_map(sections, plan_by_id):
    """One row per CHANGELOG section: the stable tag, the release-candidate tags, the kiro.dev Crew entry and what that means for an article.
    state: STABLE_TAG (a stable tag and this section exist: the CHANGELOG is the technical basis), RC_ONLY (only rc tags: no stable tag yet, no article),
    NO_TAG (no tag of this version at all), plus STABLE_TAG_NO_SECTION rows for stable tags that no section names."""
    rows, seen = [], set()
    entries = {crew_entry_version(u): u for u in plan_by_id if crew_entry_version(u)}
    for s in sections:
        v = s["version"]
        stable = "kiro-tag-v%s" % v
        rcs = sorted(u for u in plan_by_id if (m := _RC_TAG.match(u)) and m.group(1) == v)
        d = plan_by_id.get(stable)
        if d:
            state = "STABLE_TAG"
        elif rcs:
            state = "RC_ONLY"
        else:
            state = "NO_TAG"
        seen.add(stable)
        rows.append({"section_version": v, "heading": s["heading"], "lines": [s["first_line"], s["last_line"]], "nonblank_lines": s["nonblank_lines"],
                     "state": state, "stable_tag": stable if d else None, "stable_tag_decision": (d or {}).get("decision"),
                     "stable_tag_reason": (d or {}).get("reason_code"), "rc_tags": rcs, "kiro_dev_entry": entries.get(v),
                     "article": "the stable tag is the article target (CHANGELOG section as evidence)" if state == "STABLE_TAG" and (d or {}).get("decision") in ("NEW", "CONTENT_UPDATE")
                     else "no article: " + ({"RC_ONLY": "only release-candidate tags exist (a prerelease needs its own technical evidence)",
                                             "NO_TAG": "no tag of this version, so the version is not pinned to a commit"}.get(state, "the stable tag is excluded (%s)" % (d or {}).get("reason_code")))})
    for uid, d in sorted(plan_by_id.items()):
        m = _STABLE_TAG.match(uid)
        if m and uid not in seen:
            rows.append({"section_version": None, "heading": None, "lines": None, "nonblank_lines": 0, "state": "STABLE_TAG_NO_SECTION", "stable_tag": uid,
                         "stable_tag_decision": d.get("decision"), "stable_tag_reason": d.get("reason_code"), "rc_tags": sorted(
                             u for u in plan_by_id if (r := _RC_TAG.match(u)) and r.group(1) == m.group(1)), "kiro_dev_entry": entries.get(m.group(1)),
                         "article": "no article from the CHANGELOG: a stable tag without a section (%s); the kiro.dev entry, if any, is the only evidence" % d.get("reason_code")})
    return rows


def _plan_complete(plan):
    comp = plan.get("source_completeness") or {}
    req = comp.get("required") or []
    problems = [("%s: %s %s" % (r.get("source_id"), r.get("status"), r.get("scope"))) for r in req
                if r.get("status") != "OK" or r.get("scope") not in ("COMPLETE_HISTORY", "INCREMENTAL_REACHED_KNOWN", "LIMITED")]
    return problems


def _run_state_dir(runs_root, uid, origin):
    if not runs_root:
        return None
    d = RS.item_dir(runs_root, "kiro", uid, origin)
    return d if os.path.isdir(d) else None


def build_inventory(plan, plan_sha256, now, changelog_text=None, changelog_meta=None, runs_root=None):
    """The snapshot (dict, schema adp-kiro-backfill-inventory/v1). `status` is COMPLETE only when the plan's required sources were read OK (a LIMITED feed is
    accepted because the Markdown indexes list every entry) and, when a CHANGELOG text is given, the Crew sections are mapped. Raises BF.BackfillError for a plan of
    another package."""
    if plan.get("package") != "kiro":
        raise BF.BackfillError("the plan is not a package kiro plan")
    cands = {c["update_id"]: c for c in plan.get("candidates") or []}
    problems = _plan_complete(plan)
    if changelog_text is None:
        problems.append("Crew CHANGELOG.md was not read: the section mapping is missing")
    sections = changelog_sections(changelog_text) if changelog_text is not None else []
    cmap = crew_map(sections, cands) if changelog_text is not None else []
    sec_by_ver = {s["version"]: s for s in sections}
    items = []
    for uid in sorted(cands):
        c = cands[uid]
        cat = category_of(uid)
        row = {"update_id": uid, "category": cat, "plan_decision": c["decision"], "reason_code": c.get("reason_code"), "origin_content_sha256": c["content_sha256"],
               "canonical_key": c.get("canonical_key"), "source_ids": list(c.get("source_ids") or []), "tier": None, "tier_reason": None, "status": None, "note": None,
               "run_state": None, "duplicate_of": None}
        m = _STABLE_TAG.match(uid)
        if m and m.group(1) in sec_by_ver:
            s = sec_by_ver[m.group(1)]
            v = {"access": "OBTAINABLE", "classification": "TAG_ONLY_FORMAL_CANDIDATE", "changelog": {"state": "SECTION_FOUND"},
                 "section": {"nonblank_lines": s["nonblank_lines"], "breaking_marker": s["breaking_marker"], "feature_bullets": s["feature_bullets"]}}
            row["tier"], row["tier_reason"] = BF.classify_tier(v)
        ev = crew_entry_version(uid)
        if ev and "kiro-tag-v%s" % ev in cands and cands["kiro-tag-v%s" % ev]["decision"] in ("NEW", "CONTENT_UPDATE"):
            row["duplicate_of"] = "kiro-tag-v%s" % ev
        sd = _run_state_dir(runs_root, uid, c["content_sha256"])
        if sd:
            row["run_state"] = os.path.relpath(sd, os.path.abspath(runs_root))  # relative to the runs root (evidence/runs)
        items.append(row)
    snap = {"schema_version": SCHEMA, "package": "kiro", "fetched_at": iso(now), "status": "INCOMPLETE" if problems else "COMPLETE", "problems": problems,
            "plan_sha256": plan_sha256, "plan_generated_at": plan.get("generated_at"), "plan_outcome": plan.get("outcome"), "plan_state": plan.get("package_state"),
            "sources": [{"source_id": r["source_id"], "status": r["status"], "scope": r["scope"], "inventory_count": r.get("inventory_count")}
                        for r in (plan.get("source_completeness") or {}).get("required", [])],
            "crew_changelog": dict(changelog_meta or {}, sections=len(sections)), "crew_map": cmap, "items": items}
    snap["counts"] = counts(snap)
    return snap


def counts(snap):
    items = snap["items"]
    by_cat, by_dec, by_reason = {}, {}, {}
    for it in items:
        by_cat.setdefault(it["category"], {}).setdefault(it["plan_decision"], 0)
        by_cat[it["category"]][it["plan_decision"]] += 1
        by_dec[it["plan_decision"]] = by_dec.get(it["plan_decision"], 0) + 1
        if it["reason_code"]:
            by_reason[it["reason_code"]] = by_reason.get(it["reason_code"], 0) + 1
    states = {}
    for r in snap.get("crew_map", []):
        states[r["state"]] = states.get(r["state"], 0) + 1
    return {"candidates": len(items), "by_division": division_counts(items), "by_decision": by_dec, "by_category_decision": by_cat, "by_reason_code": by_reason,
            "crew_sections": sum(1 for r in snap.get("crew_map", []) if r["section_version"]), "crew_map_states": states,
            "duplicates": sum(1 for it in items if it["duplicate_of"]), "with_run_state": sum(1 for it in items if it["run_state"])}


def load_inventory(path):
    snap = read_json(path)
    if not isinstance(snap, dict) or snap.get("schema_version") != SCHEMA or not isinstance(snap.get("items"), list):
        raise BF.BackfillError("not a Kiro backfill inventory snapshot")
    return snap


def is_snapshot(raw):
    """True when the bytes of a snapshot file are a Kiro backfill inventory (so backfill-init picks this module)."""
    import json
    try:
        return json.loads(raw.decode("utf-8")).get("schema_version") == SCHEMA
    except (ValueError, UnicodeDecodeError, AttributeError):
        return False


def is_state(st):
    return bool(st) and any(i.get("kind") == KIND for i in st["items"].values())


def init_state(work_dir, snap, now, snapshot_sha256, versions=None):
    """backfill-init for a Kiro inventory. A snapshot that is not COMPLETE is refused (same rule as the AI-DLC backfill). Never overwrites a state."""
    if snap.get("status") != "COMPLETE":
        raise BF.BackfillError("snapshot status is %s: a historical backfill needs a COMPLETE inventory (%s)" % (snap.get("status"), "; ".join(snap.get("problems") or [])[:200]))
    if os.path.isfile(os.path.join(work_dir, BF.STATE_FILE)):
        raise BF.BackfillError("%s already exists in %s: a backfill state is never overwritten; use a new --work-dir" % (BF.STATE_FILE, work_dir))
    want = set(versions) if versions else None
    items = {}
    for it in snap["items"]:
        if want is not None and it["update_id"] not in want:
            continue
        if it["plan_decision"] in ("NEW", "CONTENT_UPDATE") and it["duplicate_of"]:
            status, tier, why, err = "SKIPPED", "METADATA_ONLY", "duplicate of %s" % it["duplicate_of"], "DUPLICATE_OF:%s" % it["duplicate_of"]
        elif it["plan_decision"] in ("NEW", "CONTENT_UPDATE"):
            status, err = "PENDING", None
            tier, why = (it["tier"], it["tier_reason"]) if it["tier"] else ("STANDARD", "kiro.dev entry or tag without CHANGELOG facts: the entry body is read when its batch is prepared")
        else:
            status, tier, why, err = "SKIPPED", "METADATA_ONLY", "not analysed: %s" % it["reason_code"], "EXCLUDED:%s" % it["reason_code"]
        cand = None
        if it["run_state"] and status == "PENDING":
            status, cand = "PREPARED", {"kind": "RUN_STATE", "path": it["run_state"], "publishable": False, "human_approval": "NOT_GRANTED"}
        key = "%s@%s" % (it["update_id"], it["origin_content_sha256"][:16])
        items[key] = {"kind": KIND, "version": it["update_id"], "update_id": it["update_id"], "category": it["category"], "commit_sha": None,
                      "input_sha256": it["origin_content_sha256"], "origin_content_sha256": it["origin_content_sha256"], "tier": tier, "tier_reason": why,
                      "section_sha256": None, "status": status, "attempts": 0, "started_at": None, "finished_at": None, "elapsed_seconds": None,
                      "credits": dict(BF.NOT_MEASURED), "error": err, "candidate": cand}
    if want and {i["update_id"] for i in items.values()} != want:
        raise BF.BackfillError("requested ids not in the snapshot: %s" % sorted(want - {i["update_id"] for i in items.values()}))
    os.makedirs(work_dir, exist_ok=True)
    st = {"schema_version": BF.STATE_SCHEMA, "repo": "kirodotdev/KiroCrew+kiro.dev", "package": "kiro", "snapshot_fetched_at": snap["fetched_at"],
          "snapshot_sha256": snapshot_sha256, "plan_sha256": snap["plan_sha256"], "created_at": iso(now), "mode": "HISTORICAL_BACKFILL_HUMAN_STARTED", "items": items}
    BF.save_state(work_dir, st)
    return st


def process_batch(work_dir, now, batch_size, retry_failed=False, ids=None, categories=None, snapshot_sha256=None):
    """backfill-run for a Kiro state: selects up to `batch_size` PENDING items (FAILED too with retry_failed), marks them PREPARED, writes items/<id>/work-item.json and
    batch.json (the ONLY thing `kiro-run --backfill-work-dir` accepts). A batch is at most BATCH_MAX. Items that are already PREPARED (an earlier batch or a stored
    analysis) are not selected again. Never calls a model."""
    st = BF.load_state(work_dir)
    if st is None or not is_state(st):
        raise BF.BackfillError("no Kiro backfill state in %s: run backfill-init with a Kiro inventory first" % work_dir)
    if snapshot_sha256 is not None and snapshot_sha256 != st.get("snapshot_sha256"):
        raise BF.BackfillError("snapshot file differs from the one used by backfill-init (sha256 mismatch)")
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or not 1 <= batch_size <= BATCH_MAX:
        raise BF.BackfillError("batch size must be 1 to %d" % BATCH_MAX)
    prev = read_json(os.path.join(work_dir, BATCH_FILE)) if os.path.isfile(os.path.join(work_dir, BATCH_FILE)) else None
    if prev:
        open_ = [k for k in prev["keys"] if st["items"].get(k, {}).get("status") == "PREPARED" and (st["items"][k].get("candidate") or {}).get("kind") != "RUN_STATE"]
        if open_:
            raise BF.BackfillError("the previous batch %d still has %d item(s) PREPARED: run backfill-complete for each (or mark it FAILED) first" % (prev["batch"], len(open_)))
    keys = [k for k in BF.select_batch(st, len(st["items"]) or 1, retry_failed, set(ids) if ids else None)
            if st["items"][k]["status"] != "PREPARED" and (not categories or st["items"][k]["category"] in categories)][:batch_size]
    for k in keys:
        it = st["items"][k]
        it.update(status="PREPARED", attempts=it["attempts"] + 1, started_at=it["started_at"] or iso(now), error=None)
        d = os.path.join(work_dir, "items", BF._safe(it["update_id"]))
        os.makedirs(d, exist_ok=True)
        write_json(os.path.join(d, "work-item.json"), {
            "schema_version": "adp-backfill-work-item/v1", "kind": KIND, "update_id": it["update_id"], "category": it["category"], "tier": it["tier"],
            "tier_reason": it["tier_reason"], "origin_content_sha256": it["origin_content_sha256"],
            "next_steps": ["kiro-run --backfill-work-dir <this dir> (a fresh plan; the batch is the target list, Decision and Permission Gate apply)",
                           "analyze, Agent A, Agent B, Integration, dual-ingest, run-state-persist", "backfill-complete --version %s --out <runs root>" % it["update_id"]]})
    batch = {"schema_version": BATCH_SCHEMA, "batch": (prev or {}).get("batch", 0) + 1, "created_at": iso(now), "size": len(keys), "keys": keys,
             "update_ids": [st["items"][k]["update_id"] for k in keys],
             "origin_content_sha256": {st["items"][k]["update_id"]: st["items"][k]["origin_content_sha256"] for k in keys}}
    if keys:
        write_json(os.path.join(work_dir, BATCH_FILE), batch)
        BF.save_state(work_dir, st)
    return {"processed": keys, "skipped_duplicates": [], "remaining": sum(1 for i in st["items"].values() if i["status"] in ("PENDING", "IN_PROGRESS")), "batch": batch if keys else None}


def load_batch(work_dir):
    """(ids, {id: origin hash}) of the current batch for kiro-run, or raises BF.BackfillError. Every id must be PREPARED in the state, and its
    origin hash must equal the state's."""
    st = BF.load_state(work_dir)
    if st is None or not is_state(st):
        raise BF.BackfillError("no Kiro backfill state in %s" % work_dir)
    p = os.path.join(work_dir, BATCH_FILE)
    if not os.path.isfile(p):
        raise BF.BackfillError("no %s in %s: run backfill-run first" % (BATCH_FILE, work_dir))
    b = read_json(p)
    if b.get("schema_version") != BATCH_SCHEMA or not isinstance(b.get("keys"), list) or not 1 <= len(b["keys"]) <= BATCH_MAX:
        raise BF.BackfillError("%s is not a valid batch (1 to %d items)" % (BATCH_FILE, BATCH_MAX))
    for k in b["keys"]:
        it = st["items"].get(k)
        if not it or it["status"] != "PREPARED" or it["origin_content_sha256"] != b["origin_content_sha256"].get(it["update_id"]):
            raise BF.BackfillError("batch item %s is not PREPARED in the state (or its hash differs)" % k)
    return [st["items"][k]["update_id"] for k in b["keys"]], dict(b["origin_content_sha256"])


def complete_item(work_dir, update_id, runs_root, now, generation_hash=None):
    """backfill-complete for a Kiro item: DONE only when the committed run state of the item (runs_root/kiro/<id>/<origin8>, or the re-analysis target directory
    `generation_hash`) verifies (run_state.verify_item: file hashes, manifest, bound outputs, record, REVIEW_REQUIRED, gate verdict not BLOCK) and its stage is INGESTED.
    Otherwise FAILED with the problem codes (an INSUFFICIENT_SOURCES result is such a case: no article). Never publishes and never sets a human approval."""
    st = BF.load_state(work_dir)
    if st is None or not is_state(st):
        raise BF.BackfillError("no Kiro backfill state in %s" % work_dir)
    keys = [k for k, i in st["items"].items() if i["update_id"] == update_id and i["status"] in ("PREPARED", "FAILED")]
    if len(keys) != 1:
        raise BF.BackfillError("%s has no single PREPARED or FAILED item" % update_id)
    it = st["items"][keys[0]]
    problems, gate, d = [], None, None
    for h in (it["origin_content_sha256"], generation_hash):
        if h and os.path.isdir(RS.item_dir(runs_root, "kiro", update_id, h)):
            d = RS.item_dir(runs_root, "kiro", update_id, h)
            break
    if d is None:
        problems.append("NO_RUN_STATE")
    else:
        problems += RS.verify_item(d)
        s, _ = RS.read_state(d)
        if s is None or s.get("stage") != "INGESTED":
            problems.append("STAGE_NOT_INGESTED:%s" % (s or {}).get("stage"))
        try:
            gate = read_json(os.path.join(d, RS.ARTIFACTS["gate_result"])).get("verdict")
        except (OSError, ValueError, KeyError):
            problems.append("GATE_RESULT_UNREADABLE")
    it["finished_at"] = iso(now)
    if problems:
        it.update(status="FAILED", error="; ".join(problems)[:300])
    else:
        it.update(status="DONE", error=None, candidate={"kind": "ANALYZED", "run_state": os.path.relpath(d, os.path.abspath(runs_root)), "gate_verdict": gate,
                                                       "publishable": False, "publication_gate": "NOT_EXECUTED", "human_approval": "NOT_GRANTED"})
    BF.save_state(work_dir, st)
    return it


SKIP_CODES = ("DUPLICATE_OF", "INSUFFICIENT_SOURCES")


def skip_item(work_dir, update_id, code, ref, note, now):
    """backfill-skip (WP10): a PENDING, PREPARED or FAILED item is not published and ends as SKIPPED with `error` DUPLICATE_OF:<update id> (a blog post that substantially restates
    a changelog entry whose article is DONE) or INSUFFICIENT_SOURCES:<ref> (the sources hold too little to analyse). `note` is kept in tier_reason, so a later review can undo it
    (set the status back to PENDING with a new batch). Never DONE, never FAILED, no run state is written and no human approval is set."""
    if code not in SKIP_CODES or not note or not note.strip():
        raise BF.BackfillError("backfill-skip needs a code (%s) and a note" % ", ".join(SKIP_CODES))
    st = BF.load_state(work_dir)
    if st is None or not is_state(st):
        raise BF.BackfillError("no Kiro backfill state in %s" % work_dir)
    keys = [k for k, i in st["items"].items() if i["update_id"] == update_id and i["status"] in ("PENDING", "PREPARED", "FAILED")]
    if len(keys) != 1:
        raise BF.BackfillError("%s has no single PENDING, PREPARED or FAILED item" % update_id)
    if code == "DUPLICATE_OF" and not any(i["update_id"] == ref and i["status"] == "DONE" for i in st["items"].values()):
        raise BF.BackfillError("DUPLICATE_OF needs the update id of a DONE item, got %s" % ref)
    it = st["items"][keys[0]]
    it.update(status="SKIPPED", error="%s:%s" % (code, ref), tier_reason=note.strip()[:400], finished_at=iso(now))
    BF.save_state(work_dir, st)
    return it


DONE_MEANS = ("DONE = analysed and ingested (run state verified, gate not BLOCK). It does NOT mean delivered: a Draft PR is created by "
              "deliver --execute, at most one per run (SHARED_INDEX_ONE_PER_RUN), and the backfill state does not record it")


def status_by_category(st):
    """{category: {status: n}} of a Kiro state, for backfill-status (the by-status and by-tier counts of adp.backfill stay)."""
    out = {}
    for i in st["items"].values():
        out.setdefault(i.get("category", "?"), {}).setdefault(i["status"], 0)
        out[i.get("category", "?")][i["status"]] += 1
    return out


def estimate(st, batch_size=3):
    """Agent launches of the work still to do, from the item counts (INFERENCE). One analysis is Agent A, Agent B and the Integration agent (3 launches, the
    existing DUAL_RUNS_PER_ANALYZED_VERSION); each role may be re-run once after a validator or Quality Gate rejection (+1 each, so 3 to 6 per article)."""
    todo = [i for i in st["items"].values() if i["status"] in ("PENDING", "IN_PROGRESS", "FAILED") and i["tier"] != "METADATA_ONLY"]
    by = {}
    for i in todo:
        by[i.get("category", "?")] = by.get(i.get("category", "?"), 0) + 1
    n = len(todo)
    low, high = n * BF.DUAL_RUNS_PER_ANALYZED_VERSION, n * BF.DUAL_RUNS_PER_ANALYZED_VERSION * 2
    return {"label": "INFERENCE", "articles_to_generate": n, "by_category": dict(sorted(by.items())), "launches_per_article": {"min": 3, "max": 6},
            "agent_launches": {"min": low, "max": high}, "batches": -(-n // batch_size) if n else 0, "batch_size": batch_size, "credits": "NOT_MEASURED"}


def decode_contents(body):
    """The text of a `contents` API body (the minimized JSON the GitHub client returns): base64 UTF-8 and a verified git blob SHA."""
    import json
    d = json.loads(body.decode("utf-8"))
    raw = base64.b64decode(d["content"], validate=False)
    if d.get("path") != CHANGELOG_PATH or PIN.git_blob_sha(raw) != d.get("sha"):
        raise BF.BackfillError("CHANGELOG.md response: path or blob SHA does not verify")
    return raw.decode("utf-8"), {"path": d["path"], "blob_sha": d["sha"], "file_sha256": sha256_text(raw.decode("utf-8"))}


def render_report(snap):
    """Markdown summary of the snapshot: counts by category and plan decision, reason codes, and the Crew CHANGELOG section map."""
    c = snap["counts"]
    out = ["# Kiro backfill inventory", "", "- Snapshot status: **%s**" % snap["status"], "- Plan: %s (sha256 %s), %s" % (snap["plan_generated_at"], snap["plan_sha256"][:12], snap["plan_state"]),
           "- Candidates: %d (%s)" % (c["candidates"], ", ".join("%s %d" % kv for kv in sorted(c["by_decision"].items()))),
           "- Crew CHANGELOG.md sections: %d; duplicates (kiro.dev Crew entry of a release that has a tag article): %d; with a stored analysis: %d" % (c["crew_sections"], c["duplicates"], c["with_run_state"])]
    if snap["problems"]:
        out += ["", "Problems (the snapshot is not complete):", ""] + ["- %s" % p for p in snap["problems"]]
    out += ["", "## Candidates by category and plan decision", "", "| Category | NEW | EXCLUDED | Other |", "|---|---|---|---|"]
    for cat, d in sorted(c["by_category_decision"].items()):
        out.append("| %s | %d | %d | %d |" % (cat, d.get("NEW", 0), d.get("EXCLUDED", 0), sum(v for k, v in d.items() if k not in ("NEW", "EXCLUDED"))))
    out += ["", "## Exclusion reasons", "", "| Reason code | Count |", "|---|---|"] + ["| %s | %d |" % kv for kv in sorted(c["by_reason_code"].items())]
    if snap["crew_map"]:
        out += ["", "## Kiro Crew CHANGELOG.md sections", "", "| Section | Lines | State | Stable tag | Tag decision | rc tags | kiro.dev entry |", "|---|---|---|---|---|---|---|"]
        for r in snap["crew_map"]:
            out.append("| %s | %s | %s | %s | %s | %d | %s |" % (r["section_version"] or "(none)", "-".join(str(x) for x in r["lines"]) if r["lines"] else "-", r["state"], r["stable_tag"] or "-",
                                                         (r["stable_tag_decision"] or "-") + (" " + r["stable_tag_reason"] if r["stable_tag_reason"] else ""), len(r["rc_tags"]),
                                                         r["kiro_dev_entry"] or "-"))
    return "\n".join(out) + "\n"
