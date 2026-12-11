"""Deterministic token check of the 21 rewritten claims: first-pass en vs revision en vs cited lines, and ja vs new en."""
import json
import re
import sys

R = "docs/evidence/phase-1/backfill-readiness/"
u = "aidlc-release-v2.12.0.json"
old = json.load(open(R + "wp4/integration-output/" + u))["final_output"]
new = json.load(open(R + "wp4-rev1/integration-output/" + u))["final_output"]
b = json.load(open(R + "wp4/analysis-input/" + u))
lines = {}
byref = {}
for ch in b["changelog_section"]["chunks"]:
    for l in ch["lines"]:
        lines[l["file_line"]] = l["text"]
        byref[l["ref_id"]] = (l["file_line"], l["text"])
IDS = "specific-changes-25,33,34,38,42,43,48,49,applicability-1,compatibility-4,5,6,7,8,11,12,13,14,15,16,security-considerations-1".split(",")
ids = []
pre = None
for x in IDS:
    if "-" in x:
        pre = x.rsplit("-", 1)[0]
        ids.append(x)
    else:
        ids.append(pre + "-" + x)
NEG = r"\b(no longer|no|not|never|without|only|cannot|can't|none|nor|neither|nothing|unless|except|instead|still|already|by default|otherwise|stops?|refuses?)\b"
COND = r"\b(if|when|whenever|until|before|after|while|once|both|either|any|all|each|every|at least|at most|more than|fewer than|less than|first|then|same|also|again|twice)\b"


def toks(t):
    return {"num": sorted(set(re.findall(r"\d+(?:[.,]\d+)*", t))),
            "code": sorted(set(re.findall(r"`[^`]+`", t))),
            "exit": sorted(set(x.lower() for x in re.findall(r"exit(?:s|ed)?\s+(?:code\s+)?\d+", t, re.I))),
            "neg": sorted(set(m.lower() for m in re.findall(NEG, t, re.I))),
            "cond": sorted(set(m.lower() for m in re.findall(COND, t, re.I)))}


def src(f, fld, i):
    o = f["fields"][fld][int(i) - 1]
    r = {x["ref_id"]: x for x in f["references"]}
    parts = []
    for ref in o["evidence_refs"]:
        if ref in byref:
            parts.append("[r%d] %s" % byref[ref])
            continue
        for n in range(r[ref]["first_line"], r[ref]["last_line"] + 1):
            if n in lines:
                parts.append("[r%d] %s" % (n, lines[n]))
    return " ".join(parts), o


out = {}
for cid in ids:
    fld, i = cid.rsplit("-", 1)
    fld = fld.replace("-", "_")
    s, o = src(old, fld, i)
    s2, n = src(new, fld, i)
    rec = {"claim": cid, "kind_old": o["kind"], "kind_new": n["kind"], "refs_old": o["evidence_refs"], "refs_new": n["evidence_refs"],
           "same_source_text": s == s2, "ja_unchanged": o["text"]["ja"] == n["text"]["ja"], "en_changed": o["text"]["en"] != n["text"]["en"],
           "other_keys_same": {k: o[k] == n[k] for k in o if k != "text"}}
    srct = re.sub(r"\[r\d+\] ", "", s)
    T = {"src": toks(srct), "old_en": toks(o["text"]["en"]), "new_en": toks(n["text"]["en"]), "ja": toks(n["text"]["ja"])}
    rec["diff_old_to_new"] = {}
    rec["new_vs_source"] = {}
    for k in T["src"]:
        a, bb, c = set(T["old_en"][k]), set(T["new_en"][k]), set(T["src"][k])
        rec["diff_old_to_new"][k] = {"lost_vs_old": sorted(a - bb), "added_vs_old": sorted(bb - a)}
        rec["new_vs_source"][k] = {"in_new_not_source": sorted(bb - c), "in_source_not_new": sorted(c - bb)}
    ja = n["text"]["ja"]
    jn = set(re.findall(r"\d+(?:[.,]\d+)*", ja))
    en_ = set(T["new_en"]["num"])
    jc = set(re.findall(r"`[^`]+`", ja))
    rec["ja_vs_new_en"] = {"num_ja_only": sorted(jn - en_), "num_en_only": sorted(en_ - jn),
                           "code_ja_only": sorted(jc - set(T["new_en"]["code"])), "code_en_only": sorted(set(T["new_en"]["code"]) - jc)}
    rec["texts"] = {"source": s, "old_en": o["text"]["en"], "new_en": n["text"]["en"], "ja": ja}
    out[cid] = rec
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
for cid, r in out.items():
    flags = []
    if not r["same_source_text"]:
        flags.append("SRC_DIFF")
    if r["refs_old"] != r["refs_new"]:
        flags.append("REFS")
    if not r["ja_unchanged"]:
        flags.append("JA_CHANGED")
    if r["kind_old"] != r["kind_new"]:
        flags.append("KIND")
    if not all(r["other_keys_same"].values()):
        flags.append("OTHERKEYS")
    for k in ("num", "code", "exit"):
        v = r["diff_old_to_new"][k]
        if v["lost_vs_old"] or v["added_vs_old"]:
            flags.append("%s -%s +%s" % (k, v["lost_vs_old"], v["added_vs_old"]))
    for k in ("neg", "cond"):
        v = r["diff_old_to_new"][k]
        if v["lost_vs_old"] or v["added_vs_old"]:
            flags.append("(word)%s -%s +%s" % (k, v["lost_vs_old"], v["added_vs_old"]))
    j = r["ja_vs_new_en"]
    if any(j.values()):
        flags.append("JA/EN %s" % {k: v for k, v in j.items() if v})
    print(cid, flags or "clean")
