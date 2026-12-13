"""Deterministic record builder (template analysis). NO AI MODEL IS CALLED HERE.

Every record built here says so in source_metadata.analysis: origin DETERMINISTIC_TEMPLATE, ai_generated false,
accuracy NOT_MEASURED. The ja/en text is a fixed template filled with facts read from metadata and from one
CHANGELOG.md heading line. Do not describe this output as measured AI analysis.
"""
import re

from .util import canonical_json, iso, sha256_text

TEMPLATE_ANALYSIS = {"origin": "DETERMINISTIC_TEMPLATE", "ai_generated": False, "accuracy": "NOT_MEASURED",
                     "note": "Text is generated from a fixed template and metadata. No model was called."}
STATUS_JA = {"stable": "安定版", "prerelease": "プレリリース", "draft": "ドラフト", "unknown": "区分不明"}
STATUS_EN = {"stable": "stable", "prerelease": "prerelease", "draft": "draft", "unknown": "unclassified"}
MAX_EXCERPT = 180


_NO_BREAKING = re.compile(r"\b(no|not|without|non|zero)\b[^.;,]{0,20}\bbreaking\b|\bnon-breaking\b", re.I)


def _mentions_breaking(line):
    """True when the line mentions breaking changes and does not negate them ("no breaking changes")."""
    return "breaking" in line.lower() and not _NO_BREAKING.search(line)


def changelog_facts(text, version):
    """Heading line and 'Compatibility:' line of the section for `version`. Returns {} if absent. Text is not kept."""
    if not text or not version:
        return {}
    v = re.escape(version.lstrip("v"))
    lines = text.split("\n")
    start = next((i for i, ln in enumerate(lines) if re.match(r"^##\s+\[?v?%s\]?(\s|$)" % v, ln)), None)
    if start is None:
        return {}
    out = {"heading": lines[start].strip()[:MAX_EXCERPT]}
    for ln in lines[start + 1:]:
        if ln.startswith("## "):
            break
        if ln.startswith("Compatibility:"):
            out["compatibility"] = ln.strip()[:MAX_EXCERPT]
            break
    return out


def _date(cand):
    return {"value": cand.published, "precision": "day", "source": "github.published_at"} if cand.published else None


def build_record(m, decision, reg, collection, now, package_cfg, changelog=None, synthetic=False):
    """m: MergedCandidate. decision: the plan candidate dict. changelog: {"cand": Candidate, "facts": {...}} or None."""
    c = m.candidate
    uid = c.update_id
    repo = package_cfg.get("repository", package_cfg["id"])
    name = package_cfg.get("display_name", package_cfg["id"])
    st = c.release_status
    ver = c.version or c.title
    date_en = c.published or "date unknown"
    date_ja = c.published or "日付不明"
    kind_en = "GitHub release" if c.kind == "release" else "Git tag"
    kind_ja = "GitHub リリース" if c.kind == "release" else "Git タグ"
    refs = [{"ref_id": "e1", "update_id": uid, "locator": "github-%s-metadata:name" % c.kind, "excerpt": ver[:MAX_EXCERPT], "url": c.url}]
    claims = [{"claim_id": "c1", "kind": "FACT", "evidence_refs": ["e1"], "text": {
        "en": "GitHub lists %s %s for %s (%s, published %s)." % (kind_en, ver, repo, STATUS_EN[st], date_en),
        "ja": "GitHub に %s の %s %s(%s、公開日 %s)が登録されています。" % (repo, kind_ja, ver, STATUS_JA[st], date_ja)}}]
    facts = (changelog or {}).get("facts") or {}
    if facts.get("heading"):
        refs.append({"ref_id": "e2", "update_id": uid, "locator": "CHANGELOG.md:section-heading", "excerpt": facts["heading"],
                     "url": changelog["cand"].url})
        claims.append({"claim_id": "c2", "kind": "FACT", "evidence_refs": ["e2"], "text": {
            "en": "CHANGELOG.md has a section for this version.", "ja": "CHANGELOG.md にこのバージョンの節があります。"}})
    if facts.get("compatibility"):
        refs.append({"ref_id": "e3", "update_id": uid, "locator": "CHANGELOG.md:compatibility-line", "excerpt": facts["compatibility"],
                     "url": changelog["cand"].url})
        claims.append({"claim_id": "c3", "kind": "FACT", "evidence_refs": ["e3"], "text": {
            "en": "The CHANGELOG section carries a compatibility line (quoted in the evidence).",
            "ja": "CHANGELOG の該当節に互換性に関する行があります(根拠に引用)。"}})
        if _mentions_breaking(facts["compatibility"]):
            claims.append({"claim_id": "c4", "kind": "INFERENCE", "evidence_refs": ["e3"],
                           "basis": "The compatibility line mentions breaking. The section body was not analyzed.",
                           # publication-contract/2 (adp.candidate_gate, MISSING_LANGUAGE_FIELD): a shown basis needs a Japanese text.
                           "basis_i18n": {"en": "The compatibility line mentions breaking. The section body was not analyzed.",
                                          "ja": "互換性に関する行が破壊的変更に言及しています。節の本文は分析していません。"}, "text": {
                "en": "Users of this tool may need to read the CHANGELOG compatibility notes before upgrading.",
                "ja": "利用者はアップグレード前に CHANGELOG の互換性に関する記述を確認する必要があるかもしれません。"}})
    claims.append({"claim_id": "c5", "kind": "UNKNOWN", "evidence_refs": [], "text": {
        "en": "What behavior changed in this version was not analyzed. Read the upstream CHANGELOG.",
        "ja": "このバージョンで何が変わったかは分析していません。上流の CHANGELOG を参照してください。"}})
    srefs = []
    for sid in m.source_ids:
        s = reg.get(sid)
        srefs.append({"source_id": sid, "role": s["role"], "url": c.url, "retrieved_at": iso(now), "http_status": c.http_status,
                      "raw_sha256": c.raw_sha256, "content_sha256": c.content_sha256, "origin": c.origin})
    if facts and changelog:
        fc = changelog["cand"]
        srefs.append({"source_id": fc.source_id, "role": reg.get(fc.source_id)["role"], "url": fc.url, "retrieved_at": iso(now),
                      "http_status": fc.http_status, "raw_sha256": fc.raw_sha256, "content_sha256": fc.content_sha256, "origin": fc.origin})
    meta = {"data_origin": "SYNTHETIC" if synthetic else "REAL", "analysis": dict(TEMPLATE_ANALYSIS), "unofficial": True,
            "repository": repo, "changelog_section_found": bool(facts.get("heading"))}
    rec = {
        "schema_version": "adp-update-record/v2", "package": package_cfg["id"], "update_id": uid, "product": package_cfg["product"],
        "canonical_key": c.canonical_key,
        "title": {"en": "%s %s (%s)" % (name, ver, STATUS_EN[st]),
                  "ja": "%s %s(%s)" % (name, ver, STATUS_JA[st])},
        "summary": {
            "en": "%s %s of %s, published %s. Generated from release metadata and one CHANGELOG heading. No AI analysis was run; "
                  "the release notes body was not read." % (kind_en, ver, repo, date_en),
            "ja": "%s の %s %s(公開日 %s)。リリースのメタデータと CHANGELOG の見出し 1 行から生成しました。AI による分析は行っていません。"
                  "リリースノート本文は読んでいません。" % (repo, kind_ja, ver, date_ja)},
        "primary_category": None, "related_categories": [], "version": c.version, "release_status": st,
        "published_date": _date(c), "updated_date": None, "retrieved_at": iso(now), "source_url": c.url,
        "source_type": "github_release" if c.kind == "release" else "github_tag", "source_metadata": meta,
        "content_sha256": c.content_sha256, "claims": claims, "flagged_claims": [], "evidence_references": refs,
        "source_references": srefs, "collection": collection.collection_block(), "analysis_level": 1,
        "pipeline_stage": "COLLECTED", "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": uid, "discussion_id": None, "url": None}, "synthetic": bool(synthetic), "model_claim": None,
    }
    if decision["decision"] == "CONTENT_UPDATE":
        rec["supersedes_content_sha256"] = decision["previous_content_sha256"]
    return rec


def analysis_digest(rec):
    """Tamper-evidence for agent text: hash over the parts of a record that carry agent-written content.
    The Gate recomputes it. It proves the record still equals what the validator accepted, not that it is true."""
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    parts = {"summary": rec.get("summary"), "claims": rec.get("claims"),
             "evidence_references": rec.get("evidence_references"), "sections": a.get("sections")}
    if a.get("quick_summary"):  # optional Layer 1; absent keys keep the digest of older records unchanged
        parts["quick_summary"] = a["quick_summary"]
    return sha256_text(canonical_json(parts))
