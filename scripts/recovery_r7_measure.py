#!/usr/bin/env python3
"""Measures the r7 review build (static HTML and CSS of the built site). No browser is available in the sandbox, so pixel sizes are not measured:
CSS rules are read from the built stylesheet and page text from the built HTML.

Usage: python3 scripts/recovery_r7_measure.py DIST_DIR OUT_JSON   (OUT_JSON must not exist; append-only evidence)
"""
import glob
import html
import json
import re
import sys
from pathlib import Path


def text(path):
    s = Path(path).read_text(encoding="utf-8")
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)))


def raw(path):
    return Path(path).read_text(encoding="utf-8")


def main(dist, out):
    dist = Path(dist)
    if Path(out).exists():
        print("refusing to overwrite", out, file=sys.stderr)
        return 2
    R = {}
    pages = sorted(glob.glob(str(dist / "**" / "index.html"), recursive=True))
    R["page_count"] = len(pages) + (1 if (dist / "404.html").exists() else 0)

    def page(lang, uid):
        return dist / ("ja" if lang == "ja" else "") / "updates" / uid / "index.html"

    # JA-006: the featured card does not say the same sentence twice
    ja_top = text(dist / "ja" / "index.html")
    en_top = text(dist / "index.html")
    ja_block = ja_top[ja_top.find("2026-12-09 •"):ja_top.find("分析を全文で読む")]
    en_block = en_top[en_top.find("2026-12-09 •"):en_top.find("Read full analysis")]
    R["JA-006"] = {"ja_featured_block": ja_block, "en_featured_block": en_block, "ja_count_of_phrase": ja_block.count("スクリプトに対して破壊的"), "en_count_of_phrase": en_block.count("breaking for scripts")}

    # JA-010: tag-only rows are ordered by version among themselves (newest first) after the dated rows
    upd = raw(dist / "updates" / "index.html")
    ids = re.findall(r'href="[^"]*/updates/([a-z0-9.-]+)/"', upd)
    seen = []
    for i in ids:
        if i not in seen:
            seen.append(i)
    R["JA-010"] = {"order_of_links_in_default_sort": seen, "tag_rows": [i for i in seen if i.startswith("aidlc-tag-")]}

    # JA-012 / EN-109: CSS rules in the built stylesheet
    css = "\n".join(Path(f).read_text(encoding="utf-8") for f in glob.glob(str(dist / "_astro" / "*.css")))
    css_n = css.replace(" ", "")
    R["JA-012"] = {"auto_phrase_rule": "word-break:auto-phrase" in css_n, "text_wrap_balance": "text-wrap:balance" in css_n}
    m = re.search(r"\.locator,\.src-link[^{]*\{[^}]*\}", css_n)
    R["EN-109"] = {"locator_src_link_rule": m.group(0) if m else None, "tap_token": re.search(r"--tap:([0-9.]+rem)", css_n).group(1) if re.search(r"--tap:([0-9.]+rem)", css_n) else None,
                   "min_height_var_tap": bool(m and "min-height:var(--tap)" in m.group(0)), "measured_in_browser": False}

    def has(lang, uid, *needles):
        t = text(page(lang, uid))
        return {n: (n in t) for n in needles}

    R["JA-023"] = has("ja", "aidlc-release-v0.1.8", "上流リポジトリ(awslabs/aidlc-workflows)自身の CI について")
    R["EN-126"] = has("en", "aidlc-release-v0.1.8", "Upstream repository CI (the repository's own workflows")
    R["EN-124"] = has("en", "aidlc-release-v0.1.7", "Upstream repository CI and developer tooling: ")
    R["EN-024"] = has("en", "aidlc-release-v1.0.0", "AI-DLC (AI-Driven Development Life Cycle) v1.0.0", "OpenAI Codex", "does not define the term \"stage\"")
    t = text(page("ja", "aidlc-tag-v2.1.2"))
    R["JA-051"] = {"release_form_sentence_present": "タグのみの版である" in t, "constraints_heading_before_sentence": t.find("互換性と制限事項") < t.find("タグのみの版である") if "タグのみの版である" in t else None}
    titles = {u: re.search(r"<title>([^<]*)</title>", raw(page("ja", u))).group(1) for u in ("aidlc-tag-v2.1.1", "aidlc-tag-v2.1.2", "aidlc-tag-v2.1.3", "aidlc-tag-v2.1.4", "aidlc-tag-v2.1.5")}
    t5 = text(page("ja", "aidlc-tag-v2.1.5"))
    R["JA-070"] = {"titles": titles, "titles_all_different": len(set(titles.values())) == 5, "status_line_has_reason": "記録なし(タグのみで、リリース日がない)" in t5,
                   "related_updates": t5[t5.find("関連する更新"):t5.find("関連する更新") + 160]}
    t = text(page("ja", "aidlc-release-v2.8.1"))
    R["JA-134"] = {"old_sentence_gone": "フックが動くために必須とはCHANGELOGに書かれていません" not in t,
                   "new_sentence_present": "2.8.0 で設定したプロジェクトはバイナリの更新だけで動作します" in t}
    bad = re.compile(r"(?: ひとつ| ふたつ| みっつ| [一二三四五六七八九十][つ回度件個])")
    bad_hits = {}
    for f in glob.glob(str(dist / "ja" / "updates" / "*" / "index.html")):
        t = text(f)
        hits = [t[max(0, m.start() - 8):m.end() + 6] for m in bad.finditer(t) if re.match(r"[ぁ-んァ-ヶ一-龥]", t[max(0, m.start() - 1):m.start()] or " ")]
        if hits:
            bad_hits[Path(f).parent.name] = hits[:3]
    R["JA-181_JA-239"] = {"kana_or_kanji_numeral_after_space_not_after_sentence_end": bad_hits}
    t = text(page("ja", "aidlc-release-v2.12.0"))
    R["JA-304"] = {"carry_on_quoted": "「Carry on with <作業>, or not now?」" in t, "old_phrase_gone": "あなたのものとして残る質問" not in t and "利用者のものとして残る質問" not in t,
                   "commit_sentence": "それらを独立した1コミットとしてコミットしてよいかを一度だけ尋ね(CHANGELOG の例のブランチは main" in t}
    tag = {}
    for v in ("v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18"):
        te = text(page("en", "aidlc-tag-" + v))
        tj = text(page("ja", "aidlc-tag-" + v))
        tag[v] = {"en_http_404": "returned \"not found\" (HTTP 404)" in te, "ja_http_404": "HTTP 404" in tj, "en_assertion_gone": not ("is not a publication date" in te or "not a Release or publication date" in te or "is not a Release date" in te),
                  "ja_assertion_gone": "公開日ではない" not in tj and "公開日でもない" not in tj}
    R["tag_only_group"] = tag
    t = text(page("en", "aidlc-release-v1.0.1"))
    R["EN-129_EN-167"] = {"count_scope_note_en": "cover only these key points" in t, "count_scope_note_ja": "見出しの件数はこの要点だけの件数" in text(page("ja", "aidlc-release-v1.0.1"))}
    R["JA-241_JA-292"] = {"ja_v2.12.0_aws_card": re.search(r"影響が不明の主張 \d+ 不明な項目\(全セクション\) \d+", text(page("ja", "aidlc-release-v2.12.0"))).group(0),
                          "ja_v2.11.3_aws_card": re.search(r"影響が不明の主張 \d+ 不明な項目\(全セクション\) \d+", text(page("ja", "aidlc-release-v2.11.3"))).group(0)}
    R["JA-199_JA-293"] = {"legend_en": "with a quoted excerpt where one is recorded" in text(page("en", "aidlc-release-v2.12.0")), "legend_ja": "引用抜粋がある場合は併記" in text(page("ja", "aidlc-release-v2.12.0"))}
    s = raw(page("en", "aidlc-release-v2.11.4"))
    R["EN-156"] = {"integration_branch_in_code_element": bool(re.search(r"<code[^>]*>[^<]*Integration branch[^<]*</code>", s)), "literal_markdown_bold_in_text": "- **Integration branch**" in text(page("en", "aidlc-release-v2.11.4")).replace("`", "") and not re.search(r"<code[^>]*>[^<]*\*\*Integration branch", s)}
    kiro = text(dist / "packages" / "kiro" / "index.html")
    R["EN-009"] = {"internal_ids_shown": [w for w in ("H-1", "sources.json", "NOT_COVERED") if w in kiro], "feed_target_urls_shown": [u for u in ("https://kiro.dev/changelog/feed.xml", "https://kiro.dev/blog/feed.xml") if u in kiro],
                   "synthetic_data_wording": "synthetic data" in kiro}
    Path(out).write_text(json.dumps(R, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
