"""Japanese reader-facing register (Phase 1.1 final closure WP6): plain-form (である・だ) sentence endings versus です・ます.

Reader-facing Japanese body text is written in です・ます. This module finds sentence endings that are in plain form and offers a
conservative conversion. It is a helper for candidates and a detector for reports. It never touches text inside code spans, quotation marks
or brackets that carry official wording, and a sentence it cannot convert with certainty is returned unchanged and listed as unresolved,
so a person decides. It does not change identifiers, paths or quoted official text.
"""
import re

_SENT = re.compile(r"[^。]+。|[^。]+$")
_CODE = re.compile(r"`[^`]*`")

# (plain-form tail, polite tail). The first match wins; order matters (longer tails first).
_RULES = (
    ("ではない", "ではありません"),
    ("ていない", "ていません"),
    ("れていない", "れていません"),
    ("にない", "にありません"),
    ("でない", "ではありません"),
    ("である", "です"),
    ("ている", "ています"),
    ("しうる", "する可能性があります"),
    ("含まない", "含みません"),
    ("基づく", "基づきます"),
    ("れる", "れます"),
    ("する", "します"),
    ("した", "しました"),
)
# Tails that are already polite or that are not sentence-final plain verbs.
_POLITE = ("です", "ます", "ません", "ました", "でした", "ください", "でしょう")


def _body(s):
    """The sentence without its closing 。 and trailing parenthetical or whitespace; returns (core, tail)."""
    s = s.rstrip()
    end = "。" if s.endswith("。") else ""
    core = s[: -len(end)] if end else s
    m = re.search(r"((?:[（(][^（()）]*[）)])+)$", core)
    paren = m.group(1) if m else ""
    if paren:
        core = core[: -len(paren)]
    return core, paren + end


def is_plain(sentence):
    """True when the sentence ends in plain form (である, ている, ない, ...) and not in polite form."""
    core, _ = _body(sentence)
    core = _CODE.sub("", core).rstrip()
    if not core or core.endswith(_POLITE):
        return False
    return core.endswith(tuple(r[0] for r in _RULES) + ("ない", "ある", "いる", "る", "た", "う", "だ", "く", "ぐ", "す", "つ", "ぬ", "ぶ", "む"))


def plain_sentences(text):
    return [s.strip() for s in _SENT.findall(text or "") if s.strip() and is_plain(s)]


def to_desu_masu(text):
    """(converted text, unresolved sentences). Only the sentence-final tail is changed."""
    out, unresolved = [], []
    for s in _SENT.findall(text or ""):
        if not s.strip() or not is_plain(s):
            out.append(s)
            continue
        core, tail = _body(s)
        done = False
        for plain, polite in _RULES:
            if core.endswith(plain):
                out.append(core[: -len(plain)] + polite + tail)
                done = True
                break
        if not done:
            if core.endswith("ない"):
                stem = core[:-2]
                out.append(stem + ("ありません" if stem[-1:] in "はがもにので" else "ません") + tail)
            elif core.endswith("ある"):
                out.append(core[:-2] + "あります" + tail)
            elif core.endswith("いる"):
                out.append(core[:-2] + "います" + tail)
            else:
                out.append(s)
                unresolved.append(s.strip())
    return "".join(out), unresolved
