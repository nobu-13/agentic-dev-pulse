"""Reader view model (Phase 1.1 WP6): the eleven reader sections built from a stored record, read only and optional.

The stored record keeps its own section list (analysis.sections). This module maps it to the reader architecture:

    product_overview, quick_summary, key_changes, who_is_affected, technical_analysis, aws_developer_impact, recommended_actions,
    security_and_risks, compatibility, limitations, evidence

Nothing is rewritten and nothing is dropped: `migration_gaps` lists every claim id of the stored sections that the view does not place. A
record without analysis (Metadata-only) gets a view whose only content is the unanalysed reason in both languages. The view is a layout, not
new content: it never adds a claim, a definition or a recommendation that the record does not carry.
"""
from . import glossary as GL

READER_SECTIONS = ("product_overview", "quick_summary", "key_changes", "who_is_affected", "technical_analysis", "aws_developer_impact",
                   "recommended_actions", "security_and_risks", "compatibility", "limitations", "evidence")

# Stored section (analysis.sections key) to reader section. recommended_actions has no stored section of its own: it is the how_to_use claims.
STORED_TO_READER = {
    "specific_changes": "key_changes", "applicability": "who_is_affected", "use_cases": "who_is_affected",
    "how_to_use": "recommended_actions", "constraints": "technical_analysis", "aws_developer_impact": "aws_developer_impact",
    "security_considerations": "security_and_risks", "compatibility": "compatibility", "unknowns": "limitations",
}

# Reader-visible reason a version has no analysis, by reason code (adp.metadata_only.reason_for). Fixed text, no model, no invented cause.
UNANALYSED_REASONS = {
    "NO_CHANGELOG_FILE": {"en": "There is no CHANGELOG.md at this version's tagged commit, so no change description was available to analyze.",
                          "ja": "このバージョンのタグが指すコミットに CHANGELOG.md がないため、分析できる変更の説明がありませんでした。"},
    "NO_CHANGELOG_SECTION": {"en": "The CHANGELOG at this version's tagged commit has no section for this version, so no change description was available to analyze.",
                             "ja": "このバージョンのタグが指すコミットの CHANGELOG にこのバージョンの節がないため、分析できる変更の説明がありませんでした。"},
    "EMPTY_CHANGELOG_SECTION": {"en": "The CHANGELOG section for this version is empty, so nothing was available to analyze.",
                                "ja": "このバージョンの CHANGELOG の節が空のため、分析できる内容がありませんでした。"},
    "NO_COMMIT": {"en": "No commit could be obtained for this version, so nothing was available to analyze.",
                  "ja": "このバージョンのコミットを取得できなかったため、分析できる内容がありませんでした。"},
    "NOT_A_FORMAL_VERSION": {"en": "This is not a formal release version. Whether to analyze it awaits a human decision.",
                             "ja": "正式なリリースバージョンではありません。分析するかどうかは人間の判断を待っています。"},
    "OTHER": {"en": "No analysis is recorded for this version.", "ja": "このバージョンの分析は記録されていません。"},
}
POLICY_NOTE = {"en": "A later CHANGELOG may describe this version. Analyzing from a later commit needs a human policy decision.",
               "ja": "後のコミットの CHANGELOG に記載がある場合でも、後のコミットから分析するかどうかは人間による方針判断が必要です。"}


def unanalysed_reason(code):
    r = UNANALYSED_REASONS.get(code) or UNANALYSED_REASONS["OTHER"]
    return {"code": code if code in UNANALYSED_REASONS else "OTHER", "text": dict(r), "policy_note": dict(POLICY_NOTE)}


def build_view(rec, glossary=None, reason_code=None):
    """The reader view of one record. glossary is a loaded glossary document; only verified AI-DLC overview text is used."""
    analysis = ((rec.get("source_metadata") or {}).get("analysis")) or {}
    stored = analysis.get("sections") or {}
    view = {s: [] for s in READER_SECTIONS}
    placed = set()
    for key, ids in stored.items():
        target = STORED_TO_READER.get(key)
        if target:
            view[target] += list(ids)
            placed |= set(ids)
    view["quick_summary"] = [c for q in analysis.get("quick_summary") or [] for c in q.get("claim_ids") or []]
    view["evidence"] = sorted({r for c in rec.get("claims") or [] for r in c.get("evidence_refs") or []})
    out = {"schema": "adp-reader-view/v1", "sections": view, "product_overview": None, "unanalysed": None,
           "migration_gaps": sorted(set(i for ids in stored.values() for i in ids) - placed)}
    if glossary is not None:
        for e in GL.renderable(glossary):
            if e["term"] == "AI-DLC" and rec.get("package") == glossary.get("package"):
                out["product_overview"] = {"term": e["term"], "definition_en": e["definition_en"], "definition_ja": e.get("definition_ja"),
                                           "source_url": e["source"]["url"], "ja_status": e.get("definition_ja_status")}
    if not rec.get("claims") and reason_code:
        out["unanalysed"] = unanalysed_reason(reason_code)
    return out
