"""Language residue scan: English prose that appears in Japanese output.

Deterministic and heuristic. A hit is an English sentence-like run (at least MIN_WORDS Latin words, no Japanese character) found in a place that
should be Japanese. The scan cannot prove that a Japanese text is a faithful translation, and a clean scan says nothing about meaning. It only
finds text that was never translated and classifies WHERE it came from, so that the common cause can be fixed instead of single sentences.

Excluded on purpose (not prose): URLs, inline code, code blocks, file paths, identifiers with no spaces, and product or brand names.
"""
import html
import re

MIN_WORDS = 4
_JA = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff66-\uff9f]")
_URL = re.compile(r"https?://\S+")
_CODE = re.compile(r"`[^`]*`")
_WORD = re.compile(r"^[A-Za-z][A-Za-z'-]*$")

# Root cause codes
SCHEMA_LACKS_JA = "SCHEMA_LACKS_JA_FIELD"      # the source object has a single English string and no ja field (packages/*.json notes, sources.json text)
TEMPLATE = "ENGLISH_TEMPLATE"                  # fixed English text emitted by a Python template
AGENT_OUTPUT = "AGENT_OUTPUT_NOT_TRANSLATED"   # a localized pair whose ja value is English
FALLBACK = "LANGUAGE_FALLBACK"                 # ja value missing or identical to en, so the English one is shown
RENDERER = "RENDERER_OR_UI_STRING"             # UI string in the site code
UNCLASSIFIED = "UNCLASSIFIED"


def is_english_prose(text):
    """True when text (after removing URLs and code) has at least MIN_WORDS Latin words and no Japanese character."""
    t = _CODE.sub(" ", _URL.sub(" ", text or ""))
    if _JA.search(t):
        return False
    words = [w.strip(".,;:!?()[]\"") for w in t.split()]
    latin = [w for w in words if len(w) >= 2 and _WORD.match(w)]
    # A run made only of capitalised words is a title or product name (for example "AI-DLC | Agentic Dev Pulse"), not a sentence.
    if len(latin) >= MIN_WORDS and all(w[0].isupper() for w in latin):
        return False
    return len(latin) >= MIN_WORDS


def english_segments(text):
    """Split text into sentence-like segments and return those that are English prose."""
    out = []
    for seg in re.split(r"(?<=[.!?。！？])\s+|\n+", text or ""):
        seg = seg.strip()
        if seg and is_english_prose(seg):
            out.append(seg)
    return out


def html_visible_lines(markup):
    h = re.sub(r"(?is)<(script|style|code|pre)\b.*?</\1>", "\n", markup)
    h = re.sub(r"(?s)<[^>]+>", "\n", h)
    return [x.strip() for x in html.unescape(h).split("\n") if x.strip()]


def data_string_origins(docs):
    """Map each English segment of a single-language (non localized) data string to its field name, for the fields that carry English only:
    claim.basis (schema has no ja field) and labels.analysis.note / source_metadata.analysis.note (free text shown as is)."""
    out = {}
    for doc in docs:
        rec = doc.get("record") or {}
        notes = [((doc.get("labels") or {}).get("analysis") or {}).get("note"),
                 (((rec.get("source_metadata") or {}).get("analysis")) or {}).get("note")]
        for n in notes:
            for seg in english_segments(n or ""):
                out[seg] = "labels.analysis.note"
        for c in rec.get("claims") or []:
            for seg in english_segments(c.get("basis") or ""):
                out[seg] = "claim.basis"
    return out


MARKED_ENGLISH = "MARKED_ENGLISH_FALLBACK"     # English shown on purpose with lang="en" and a visible label (not counted as a defect)
_LANG_EN_EL = re.compile(r'<(\w+)\b[^>]*\blang="en"[^>]*>.*?</\1>', re.S)


def classify_page_line(page, line, origins=None):
    """Root cause for an English line found on a rendered JA page. page is the path relative to the JA output root."""
    if "Text is generated from a fixed template" in line or "No model was called" in line or "The section body was not analyzed" in line:
        return TEMPLATE
    if page.startswith("packages/"):
        return SCHEMA_LACKS_JA
    if origins and line in origins:
        return SCHEMA_LACKS_JA if origins[line] == "claim.basis" else RENDERER
    return UNCLASSIFIED


def scan_html_pages(pages, origins=None):
    """pages: {relative_path: html}. Returns a list of hits {where, field, segment, root_cause}."""
    hits = []
    for page, markup in sorted(pages.items()):
        for m in _LANG_EN_EL.finditer(markup):
            for line in html_visible_lines(m.group(0)):
                for seg in english_segments(line):
                    hits.append({"where": page, "field": "marked_fallback", "segment": seg, "root_cause": MARKED_ENGLISH})
        markup = _LANG_EN_EL.sub(" ", markup)
        for line in html_visible_lines(markup):
            for seg in english_segments(line):
                field = (origins or {}).get(seg, "rendered_text")
                hits.append({"where": page, "field": field, "segment": seg, "root_cause": classify_page_line(page, seg, origins)})
    return hits


def _walk_localized(node, path):
    if isinstance(node, dict):
        if "en" in node and "ja" in node and isinstance(node.get("en"), str):
            yield path, node
        else:
            for k, v in node.items():
                yield from _walk_localized(v, path + [str(k)])
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk_localized(v, path + [str(i)])


def scan_localized(doc, where):
    """Scan every {en, ja} pair in a JSON document. A pair with an empty ja, a ja equal to en (when en has Latin prose), or a ja that is
    English prose is a hit. Field names are generalised (list indexes become []) so that counts group by field."""
    hits = []
    for path, pair in _walk_localized(doc, []):
        field = ".".join("[]" if p.isdigit() else p for p in path)
        en, ja = pair.get("en") or "", pair.get("ja")
        if not isinstance(ja, str) or not ja.strip():
            hits.append({"where": where, "field": field, "segment": en[:120], "root_cause": FALLBACK})
        elif ja.strip() == en.strip() and is_english_prose(en):
            hits.append({"where": where, "field": field, "segment": ja[:120], "root_cause": FALLBACK})
        else:
            for seg in english_segments(ja):
                hits.append({"where": where, "field": field, "segment": seg, "root_cause": AGENT_OUTPUT})
    return hits


def summarize(hits):
    """total counts unmarked English prose (defects). Marked fallbacks (lang="en" with a visible label) are counted apart."""
    by_cause, by_field, marked = {}, {}, 0
    for h in hits:
        if h["root_cause"] == MARKED_ENGLISH:
            marked += 1
            continue
        by_cause[h["root_cause"]] = by_cause.get(h["root_cause"], 0) + 1
        k = "%s :: %s" % (h["where"].split("/")[0] if not h["where"].startswith("data/") else "data", h["field"])
        by_field[k] = by_field.get(k, 0) + 1
    return {"total": sum(by_cause.values()), "marked_english_fallback": marked, "by_root_cause": dict(sorted(by_cause.items())),
            "by_field": dict(sorted(by_field.items()))}


def gate_findings(hits, limit=0):
    """Gate style result: the number of hits above limit is a REVIEW signal list. Never a proof of translation quality."""
    bad = [h for h in hits if h["root_cause"] != MARKED_ENGLISH]
    return bad[limit:] if len(bad) > limit else []
