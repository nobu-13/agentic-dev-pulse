#!/usr/bin/env python3
"""Phase 1.1 FEAT-004 pass 2: verdicts of audit findings that this pass changed, with the measurement or reading behind each.

Output: docs/evidence/phase-1.1/content-quality-hardening/feat004-pass2.json. scripts/phase1_1_adjudicate.py reads its `findings` block like
finding-probes.json, so the verdicts reach unified-findings.json and remediation-matrix.json only through that script.

Two kinds of entry, both IMPLEMENTER work (the agent that wrote the fixes), not an independent review:
  RENDERER   a defect marker that the audit names is counted in the rendered pages of three builds (audited e2aea21, current official HEAD,
             current candidate review build). FIXED_IN_CODE only when it is present at the audit and absent now.
  CANDIDATE  the candidate record (docs/.../candidates/<update>/record.candidate.json) now carries wording that answers the finding and the approved
             record does not. FIXED_IN_CANDIDATE. The candidate is unregistered and needs human approval; whether the new wording is right is a
             reading by the implementer, recorded in `reading`.
`rechecked_unchanged` lists findings whose verdict stayed and what was looked at again. No audit sentence is copied here.

Usage:
  python3 scripts/phase1_1_feat004_pass2.py write [--dist-aud DIR] [--dist-off DIR] [--dist-cand DIR]   # needs the three builds
  python3 scripts/phase1_1_feat004_pass2.py check                                                         # offline: re-verifies the candidate entries
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import publish_check as PC  # noqa: E402
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
OUT = EVID / "feat004-pass2.json"
RM = "RM-23"
TESTS_CAND = ["tests/adp/test_adp_phase11_feat004.py", "tests/adp/test_wp9_candidates.py"]
TESTS_CODE = ["site/tests/feat004-pass2.test.ts"]

# RENDERER entries: finding -> (marker name, category). Markers are regexes over the visible text of rendered pages (prefix = path prefix of the pages).
MARKERS = {
    "status_line": (r"人間承認済み.{0,30}確認前", "ja/"),
    "analysis_note_en": (r"Written by the Kiro agent from the input bundle", "ja/"),
    "internal_ids": (r"FEAT-003|source_metadata\.content_revision", ""),
    "not_measured": (r"NOT_MEASURED|モデル: ?UNKNOWN", "ja/"),
    "aws_none": (r"AWS への影響 ?なし", "ja/"),
}
RENDERER = {
    "JA-004": ("status_line", "status_line", "The status line no longer pairs 'human approved' with 'facts before human check'. It says the approval is for publication and that facts were not checked one by one."),
    "JA-064": ("status_line", "status_line", "Same status line fix as JA-004."),
    "JA-114": ("status_line", "status_line", "Same status line fix as JA-004."),
    "JA-230": ("status_line", "status_line", "Same status line fix as JA-004."),
    "JA-247": ("status_line", "status_line", "Same status line fix as JA-004. The internal NOT_MEASURED value is also gone from the Japanese pages."),
    "JA-291": ("status_line", "status_line", "Same status line fix as JA-004."),
    "JA-063": ("analysis_note_en", "dropped_condition", "The English method sentence and the internal ticket and field names are no longer shown on the Japanese pages."),
    "JA-113": ("analysis_note_en", "dropped_condition", "Same note fix as JA-063."),
    "JA-169": ("analysis_note_en", "dropped_condition", "Same note fix as JA-063; the internal values NOT_MEASURED and UNKNOWN are also gone."),
    "JA-198": ("analysis_note_en", "dropped_condition", "Same note fix as JA-063."),
    "JA-229": ("analysis_note_en", "dropped_condition", "Same note fix as JA-063; the internal values NOT_MEASURED and UNKNOWN are also gone."),
    "JA-041": ("aws_none", "aws_class", "The header no longer says 'AWS impact: none' for a page whose text says the impact cannot be determined (it says not stated or undetermined)."),
}
RENDERER_INTERNAL = {"JA-063": "internal_ids", "JA-113": "internal_ids", "JA-169": "internal_ids", "JA-198": "internal_ids", "JA-229": "internal_ids"}

# CANDIDATE entries: finding -> (update id, [strings that the candidate record must contain and the approved record must not], reading).
CAND = {
    "JA-074": ("aidlc-tag-v2.1.6", ["Do not make the automation imitate a human prompt to get past the gate", "ゲートを通すために自動化で人間のプロンプトを模擬してはならない"],
               "The step now says the call is refused without a real human action and that the automation must stop on the refusal and must not imitate a human turn. The basis names this as the analysis's reasoning."),
    "JA-112": ("aidlc-release-v2.7.0", ["not a new change for an install already on 2.6.124", "すでに 2.6.124 の環境にとっては新しい変更ではない", "they are a new change only for an install from before 2.6.124"],
               "The first claim, the layout and default-scope claims and the Classic key point now say these items are new only for an install from before 2.6.124 (CHANGELOG line 6: no runtime change from 2.6.124)."),
    "JA-132": ("aidlc-release-v2.8.1", ["Newer releases exist", "see the security note below", "CVE-2026-111497"],
               "The update key point and step now say a pinned 2.8.1 is an old build, and an inference with a basis points to the 2.11.3 section of the same CHANGELOG (native aidlc 2.11.2 or earlier, CVE-2026-111497, CISA exploited, fix by aidlc update). Checked against line 16 of that section."),
    "JA-185": ("aidlc-release-v2.11.1", ["This is a looser rule than before", "That is a looser rule than refusing"],
               "The Security claim and the changes claim now say that a refusal became a prompt and that confirming the prompt lets the operation run."),
    "JA-186": ("aidlc-release-v2.11.1", ["is no longer available to them", "does not say why root is refused by default"],
               "The key point and claims now name the tools the engine starts, say a variable set only in the .env file is no longer available to them, and an unknown says the CHANGELOG gives no reason for the root refusal or the risk --allow-root accepts."),
    "JA-195": ("aidlc-release-v2.11.2", ["the CHANGELOG line does not say which prompt this answers", "Do not put access keys or other secrets"],
               "The earlier verdict came from a quote match that did not see the corner brackets of the key point. The key point and claims now say which environment is meant and that the CHANGELOG line does not say which prompt 'keep current' answers. A new inference warns against secrets in the committed file and labels it the analysis's caution."),
    "JA-196": ("aidlc-release-v2.11.2", ["name no AWS service. The Bedrock change in the items above does"],
               "The claim no longer says the CHANGELOG names no AWS service. It says the two script changes name none and that the Bedrock change does."),
    "JA-287": ("aidlc-release-v2.12.0", ["Approve once at the end of each Unit\" (one approval", "Before, the agent could record it before you were asked"],
               "The claim names the option, says it is recorded only when the person chooses it, and says what the agent could do before. Checked against line 25 of the pinned CHANGELOG."),
    "JA-288": ("aidlc-release-v2.12.0", ["no letter or digit that AI-DLC can keep", "AI-DLC が名前に残せる文字や数字が 1 つもない名前"],
               "The condition now matches the CHANGELOG (a name with no letter or digit it can keep) in both languages, and a new unknown says whether names without a Latin base letter pass is not stated."),
    "JA-107": ("aidlc-tag-v2.6.18", ["does not say whether a later update of the shipped files overwrites a value you set there"],
               "The step now says the overwrite behavior and the way to set the variable on other harnesses are not stated."),
    "JA-117": ("aidlc-release-v2.7.0", ["Set it only for a driver that really runs without a person present", "人が付かずに本当に動くドライバーにだけ設定すること"],
               "The step now says to set the variable only for a driver with no person present and points to the older section that says it withholds human-presence authority."),
    "EN-072": ("aidlc-release-v2.7.0", ["Set it only for a driver that really runs without a person present"], "Same wording as JA-117."),
    "JA-121": ("aidlc-release-v2.7.0", ["can overwrite files you changed inside it", "ツリー全体を置き換えると、その中で自分が変更したファイルが上書きされる可能性がある"],
               "A new inference says replacing the whole tree can overwrite edited files and to keep a copy first. The basis says the CHANGELOG gives no backup instruction."),
    "JA-165": ("aidlc-release-v2.10.0", ["keep a copy of them first", "must replace the complete runtime tree from the archive"],
               "The added emphasis ('only then complete', 'part of the stated procedure') is replaced by the CHANGELOG's own 'must replace the complete tree' and a note on hand edited files."),
    "JA-173": ("aidlc-release-v2.11.0", ["accepts the warning that the installer shows"], "The step now says -Yes accepts the installer's warning and suggests running without administrator rights."),
    "JA-174": ("aidlc-release-v2.11.0", ["Plan Approval (the display of each code plan for approval) off"],
               "The constraint now says the approval gates are unchanged according to the CHANGELOG and names the three things that do change, including Plan Approval off on express and poc."),
    "JA-176": ("aidlc-release-v2.11.0", ["the CHANGELOG does not say what runs out"], "The phrase 'exhausted question box' now says that what runs out is not stated."),
    "JA-178": ("aidlc-release-v2.11.0", ["so `enterprise` is not `off` for them"], "The unknown now says enterprise is not off for Guard Policy and Collaborators, the value is not given, and the Plan Approval default is not stated."),
    "EN-034": ("aidlc-release-v2.11.0", ["In-flight intents keep their recorded Guard Policy, sensors, learnings and summary confirmation"],
               "The key point names what in-flight work keeps and says that outside enterprise the remaining stages run with the lead agent only unless collaborators are turned on."),
    "EN-133": ("aidlc-release-v2.11.0", ["infrastructure work (including work on AWS)"], "The infra scope is no longer tied to AWS only."),
    "JA-182": ("aidlc-release-v2.11.0", ["infrastructure work (including work on AWS)"],
               "The AWS framing is widened and the renderer note on the AWS section now says the AWS link of context items is the analysis's reasoning (see the renderer fix in site/src)."),
    "JA-201": ("aidlc-release-v2.11.2", ["a teammate's clone gets one warning"], "The warning is now attributed to the teammate's clone."),
    "JA-206": ("aidlc-release-v2.11.2", ["which used to read as trusted while another project's entry was current"], "The trust fix now says what was wrong before."),
    "JA-213": ("aidlc-release-v2.11.2", ["It does not say whether other runs exit 4"], "The sentence no longer says 'only'; it reports the four stated conditions and says other runs are not stated."),
    "JA-234": ("aidlc-release-v2.11.3", ["turning the check off does not take effect while that variable is set"], "The step says plainly that the switch is not effective while the variable is set."),
    "JA-236": ("aidlc-release-v2.11.3", ["so until then a write it makes is not held by them either"], "The claim now says the second chat's writes are not checked until its first AI-DLC step and that /aidlc carries the work on (CHANGELOG line 30)."),
    "JA-268": ("aidlc-release-v2.11.5", ["Trust all trusts every hook of the project"], "The claim now says what Trust all trusts and labels the caution as the analysis's."),
    "JA-276": ("aidlc-release-v2.11.5", ["依頼と一緒に入力した設定(depth、レビュー水準、Guard Policy)"], "The term 'mode setting' is replaced by the settings the CHANGELOG names."),
    "JA-299": ("aidlc-release-v2.12.0", ["The approval stays your decision"], "The claim now says the person gives the approval and that under a strict lock that answer is not accepted."),
    "EN-070": ("aidlc-release-v2.12.0", ["The approval stays your decision"], "Same wording as JA-299."),
    "JA-303": ("aidlc-release-v2.12.0", ["`--merge-main` (brings main in;", "so what was pushed before is overwritten"], "Both push options now say what they do, including that --replace overwrites the earlier push."),
    "JA-150": ("aidlc-release-v2.9.0", ["(including for AWS delivery)", "including scripts that automate AWS deployment or operations"], "The AWS wording is widened to what the CHANGELOG supports."),
    "JA-111": ("aidlc-tag-v2.6.18", ["sets AI-DLC's default scope; the CHANGELOG does not tie it to AWS CLI or SDK settings"], "The variable name is explained as an AI-DLC setting."),
    "JA-086": ("aidlc-tag-v2.1.7", ["(including AWS ones)"], "The unsupported effect sentence is removed and the AWS wording is widened."),
    "JA-073": ("aidlc-tag-v2.1.5", ["not a change to the Bedrock service itself"], "The claim now says it is a change to the shipped Claude Code settings."),
    "EN-052": ("aidlc-release-v2.11.4", ["This concerns an AWS pipeline only if the Terraform or CDK it generates targets AWS"], "The inference no longer asserts an AWS pipeline; it says when it applies."),
    "EN-081": ("aidlc-release-v2.8.1", ["(including one used for AWS development)"], "The umask failure is described as generic to CI jobs."),
    "EN-138": ("aidlc-release-v2.11.1", ["up to three separate changes"], "One script is no longer said to break three ways."),
    "EN-149": ("aidlc-release-v2.11.3", ["would not run that install"], "The claim says the install is not run and the command is named, not that the job stops."),
    "EN-136": ("aidlc-release-v2.11.1", ["Use it only there: AI-DLC refuses root by default"], "The step now says to use --allow-root only where root is the only user."),
    "EN-134": ("aidlc-release-v2.11.0", ["so `enterprise` is not `off` for them"], "Same wording as JA-178: the unknown no longer says nothing is stated; it says enterprise is the exception and the value is not given."),
    "EN-199": ("aidlc-tag-v2.1.7", ["(including AWS ones)"], "The unsupported effect sentence is removed.", ["easier to reproduce"]),
    "JA-037": ("aidlc-release-v1.0.1", ["プラットフォーム別セットアップ(Platform-Specific Setup)の索引"], "The English document name is glossed in Japanese."),
    "JA-106": ("aidlc-tag-v2.6.18", ["確定処理(settlement)", "古くなった受領記録(stale receipt)"], "The mistranslated 'settlement' and the English term are replaced."),
}

# Findings that the keyword rules would move to FIXED_IN_CANDIDATE (the quoted words are gone) but that are only partly answered: they stay OPEN.
PARTIAL = {
    "JA-157": "Measured: the contradictory status line and the internal values NOT_MEASURED and UNKNOWN are gone from the official Japanese pages (present at the audit). The prompt version string the finding also names is still shown on the page and was not changed. Stays OPEN.",
    "JA-192": "The English term 'presence check off' in a Japanese sentence is now glossed in Japanese in the candidate. The second point of the finding is not done: unknowns that describe the analysis's own limits are still listed among the CHANGELOG's unknowns, and the English basis lines named by the audit were not re-read here. Stays OPEN.",
}

# Findings whose verdict did not change in this pass, and what was looked at again.
RECHECKED = {
    "JA-014": "Candidate class UPSTREAM_REPO_CI_CD and the claim no longer names an audience in a FACT (sentence removed in pass 2). Measured on the built pages: the official Japanese page header says direct impact, the candidate page header says the impact cannot be determined from primary sources. Stays FIXED_IN_CANDIDATE.",
    "EN-002": "Same record and fix as JA-014. Stays FIXED_IN_CANDIDATE.",
    "JA-020": "Candidate class UPSTREAM_REPO_CI_CD; the approved decision for this claim is HUMAN_DECISION (upstream CI only or context). Stays FIXED_IN_CANDIDATE, human choice open.",
    "EN-003": "Same record and fix as JA-020. Stays FIXED_IN_CANDIDATE.",
    "JA-245": "Candidate class NOT_STATED (no AWS word in the cited CHANGELOG lines); human choice between NOT_STATED and CDK context is open (aws-impact-decisions.json). Stays FIXED_IN_CANDIDATE.",
    "JA-088": "Pass 2 added an explanation of fail-open (general meaning, with the statement that the CHANGELOG does not confirm it here). Stays FIXED_IN_CANDIDATE.",
    "JA-001": "Measured with adp.lang_residue on the built Japanese pages: official build 222 marked English fallback segments, candidate review build 0; the two remaining unmarked hits are a quoted screen label. Stays FIXED_IN_CANDIDATE.",
    "JA-168": "Same measurement as JA-001. Stays FIXED_IN_CANDIDATE.",
    "JA-228": "Same measurement as JA-001. Stays FIXED_IN_CANDIDATE.",
    "JA-244": "Same measurement as JA-001. Stays FIXED_IN_CANDIDATE.",
    "JA-015": "Source scope: the audit's evidence is the workflow file, not CHANGELOG.md. The claim already says 'According to the CHANGELOG' and an unknown says the label condition cannot be determined. Stays HUMAN_DECISION_REQUIRED.",
    "JA-026": "Pass 2 added that only the CHANGELOG was read and other files were not, so the 'cannot be determined' sentence no longer reads as proof of no AWS link. The audit's correction needs other repository files: Stays HUMAN_DECISION_REQUIRED.",
    "JA-034": "Same pass 2 sentence as JA-026. Stays HUMAN_DECISION_REQUIRED.",
    "EN-004": "Needs the GitHub release body, a disabled source. Stays HUMAN_DECISION_REQUIRED.",
    "EN-005": "Needs the GitHub release body, a disabled source. Stays HUMAN_DECISION_REQUIRED.",
}


def sha_files(uid):
    ap = PC.registered_revision_paths(str(ROOT / "data"), uid)
    return ap[0] if ap else None


def blob(path):
    return json.dumps(json.loads(Path(path).read_text(encoding="utf-8")), ensure_ascii=False)


def cand_check(fid):
    uid, strings, _, *rest = CAND[fid]
    absent = rest[0] if rest else []
    cpath = EVID / "candidates" / uid / "record.candidate.json"
    apath = sha_files(uid)
    cb = blob(cpath)
    ab = blob(apath) if apath else ""
    # strings are matched on the JSON text, so a double quote inside a string is written escaped there
    present = [s for s in strings if json.dumps(s, ensure_ascii=False)[1:-1] in cb]
    in_approved = [s for s in strings if json.dumps(s, ensure_ascii=False)[1:-1] in ab]
    res = {"update_id": uid, "candidate_record": str(cpath.relative_to(ROOT)), "strings_checked": len(strings), "present_in_candidate": len(present), "present_in_approved_record": len(in_approved)}
    if absent:
        # wording that the fix removed: in the approved record, gone from the candidate
        res.update(removed_strings_checked=len(absent), removed_still_in_candidate=sum(1 for x in absent if x in cb), removed_present_in_approved_record=sum(1 for x in absent if x in ab))
    return res


def visible(h):
    h = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))


def count_marker(dist, name):
    rx, prefix = MARKERS[name]
    d = Path(dist)
    n = pages = 0
    for p in d.rglob("*.html"):
        rel = str(p.relative_to(d))
        if not rel.startswith(prefix):
            continue
        k = len(re.findall(rx, visible(p.read_text(encoding="utf-8"))))
        n += k
        pages += 1 if k else 0
    return {"occurrences": n, "pages": pages}


def build(a):
    meas = {}
    for name in MARKERS:
        meas[name] = {lab: count_marker(d, name) for lab, d in (("audited_e2aea21", a.dist_aud), ("official_head", a.dist_off), ("candidate_review_build", a.dist_cand))}
    findings = {}
    for fid, (marker, cat, why) in sorted(RENDERER.items()):
        names = [marker] + ([RENDERER_INTERNAL[fid]] if fid in RENDERER_INTERNAL else [])
        for nm in names:
            m = meas[nm]
            if not (m["audited_e2aea21"]["occurrences"] > 0 and m["official_head"]["occurrences"] == 0):
                raise SystemExit("%s: marker %s is not present at the audit and gone now: %s" % (fid, nm, m))
        findings[fid] = {
            "verdict": "FIXED_IN_CODE", "adjudication": "CONFIRMED", "final_status": "FIXED", "reproduction_result": "REPRODUCED_AT_AUDITED_BUILD", "category": cat,
            "remediation": RM, "tests": TESTS_CODE,
            "probe": "visible text of the rendered pages of three builds (audited e2aea21, current official HEAD, current candidate review build), marker counted per build",
            "result": {nm: meas[nm] for nm in names},
            "rationale": "%s Measured: the marker is present at the audited build and absent from the current official build (official data is unchanged since the audit, so the renderer changed the text). Implementer measurement, not an independent re-audit." % why}
    for fid in sorted(CAND):
        uid, strings, reading = CAND[fid][:3]
        chk = cand_check(fid)
        if chk["present_in_candidate"] != len(strings) or chk["present_in_approved_record"] != 0 or chk.get("removed_still_in_candidate", 0) or (CAND[fid][3:] and chk["removed_present_in_approved_record"] != chk["removed_strings_checked"]):
            raise SystemExit("%s: candidate check failed %s" % (fid, chk))
        findings[fid] = {
            "verdict": "FIXED_IN_CANDIDATE", "adjudication": "CONFIRMED", "final_status": "DEFERRED", "owner": "FEAT-004", "reproduction_result": "REPRODUCED_AT_AUDITED_BUILD",
            "remediation": RM, "tests": TESTS_CAND,
            "probe": "candidate record read against the audit's problem statement and the cited CHANGELOG lines at the pinned commit; new wording looked for in the candidate record and in the approved record",
            "result": chk,
            "rationale": "Implementer reading (the agent that wrote the fix), not an independent review: %s The wording is in the unregistered candidate only and needs human approval." % reading}
    for fid, why in sorted(PARTIAL.items()):
        findings[fid] = {"verdict": "OPEN", "owner": "FEAT-004", "adjudication": "PARTIALLY_CONFIRMED", "final_status": "DEFERRED", "reproduction_result": "PARTIALLY_REPRODUCED",
                         "probe": "reading of the finding against the candidate record", "result": {"part_done": True, "part_open": True}, "rationale": why}
    return {
        "schema": "adp-phase1.1-feat004-pass2/v1", "task": "FEAT-004", "review_kind": "IMPLEMENTER_REVIEW",
        "independent_review": "NOT_DONE: a separate fresh reviewer runs later; nothing here is an independent verification",
        "note": "Findings under `findings` were OPEN before pass 2. They are now FIXED_IN_CODE or FIXED_IN_CANDIDATE (one, JA-195, was already FIXED_IN_CANDIDATE by a quote match that missed the text), except the partial ones, which stay OPEN. Audit sentences are not copied.",
        "markers": {k: {"regex": v[0], "pages_under": v[1] or "all"} for k, v in MARKERS.items()}, "measurements": meas,
        "findings": findings, "rechecked_unchanged": RECHECKED}


def check():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    errs = []
    for fid, e in d["findings"].items():
        if fid in CAND:
            chk = cand_check(fid)
            if chk["present_in_candidate"] != chk["strings_checked"] or chk["present_in_approved_record"] != 0 or chk.get("removed_still_in_candidate", 0) or chk.get("removed_present_in_approved_record", 0) != chk.get("removed_strings_checked", 0):
                errs.append("%s: candidate wording missing or already in the approved record: %s" % (fid, chk))
            if e["result"] != chk:
                errs.append("%s: stored candidate check differs from the current one" % fid)
        elif fid in PARTIAL:
            pass
        elif fid in RENDERER:
            for nm, m in e["result"].items():
                if not (m["audited_e2aea21"]["occurrences"] > 0 and m["official_head"]["occurrences"] == 0):
                    errs.append("%s: stored marker %s does not show present-then-gone" % (fid, nm))
        else:
            errs.append("%s: not a known entry" % fid)
        if e["verdict"] not in ("FIXED_IN_CODE", "FIXED_IN_CANDIDATE") and fid not in PARTIAL:
            errs.append("%s: verdict %s" % (fid, e["verdict"]))
    if set(d["findings"]) != set(CAND) | set(RENDERER) | set(PARTIAL):
        errs.append("entry sets differ from the script")
    for e in errs:
        print("ERROR", e)
    print("feat004 pass 2", "OK" if not errs else "FAILED", len(d["findings"]), "changed findings,", len(d["rechecked_unchanged"]), "rechecked")
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=["write", "check"])
    ap.add_argument("--dist-aud", default="/projects/sandbox/_fe2/dist-aud")
    ap.add_argument("--dist-off", default="/projects/sandbox/_fe4b/dist-off")
    ap.add_argument("--dist-cand", default="/projects/sandbox/_fe4b/dist-cand")
    a = ap.parse_args(argv)
    if a.cmd == "write":
        write_evidence(OUT, json.dumps(build(a), ensure_ascii=False, indent=1) + "\n")
        print("wrote", OUT.relative_to(ROOT))
        return 0
    return check()


if __name__ == "__main__":
    sys.exit(main())
