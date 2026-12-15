#!/usr/bin/env python3
"""Final closure WP2 to WP4: five content fixes as new REVIEW_REQUIRED revision candidates (nothing approved is touched).

Parent: the approved record of the same update (data/updates/<id>/<hash8>/data.json), read only.
Edited input: the Kiro Crew candidate of the same update (docs/ops/phase-1.1-crew-candidates/<id>/record.candidate.json), read only,
plus the fixed wording in FIXES below. No article is regenerated, no claim is re-analysed and no score is computed.
Allowed evidence: the CHANGELOG and README at the pinned commit of each update. Release Notes, official docs, Issue and PR bodies are not used.
Every fix carries its before text in the revision's `changes` list (computed by adp.revision_contract, not supplied here).

Fixes (finding of the independent incremental audit at 45f7323, unit):
  SA-001 (A-017)         v1.0.0  claims security-considerations-1: the sentence "not meant to disable security checks" had no basis in CHANGELOG L19.
  SA-002 (A-007/JA-026)  v1.0.0  summary: says "no AWS mention" without the README statement (L734-738, evidence p1) that the Design Reviewer uses AWS Bedrock.
  SC-010                 v2.11.1 claims security-considerations-5, JA: names the mechanism of the untrusted repository hook risk as EN does.
  SC-014                 v2.11.4 claims applicability-5, JA: says the installer is a remote one-line script named only for the two kinds of PC.
  SC-036                 v2.1.4  claims applicability-1, JA: keeps the UNKNOWN that other approval routes are not excluded.
Output (unpinned, derived only): docs/ops/phase-1.1-closure-revision-candidates/<update_id>/{record.candidate.json,revision.json} and
closure-summary.json. Append-only: refuses a non-empty output directory.
Usage: python3 scripts/closure_content_revisions.py [--out DIR]
"""
import argparse
import copy
import glob
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import registry as R  # noqa: E402
from adp import revision_contract as RC  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates"
CREW = ROOT / "docs" / "ops" / "phase-1.1-crew-candidates"
NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)

SEMGREP_EN_OLD = "The semgrep entry excludes scanner rules that the line calls noisy; it does not describe disabling security checks."
SEMGREP_EN_NEW = ("The semgrep entry (#311) says only that noisy rules that generate false positives are excluded; "
                  "the CHANGELOG does not say what effect this has on security checking.")
SEMGREP_JA_OLD = "#311 の項目は、ノイズが多いとする scanner のルールを除外するもので、セキュリティチェックを無効にするという趣旨ではなく、そうすることを勧める記述でもありません。"
SEMGREP_JA_NEW = "#311 の項目は、誤検知を生むノイズの多い semgrep のルールを除外するとだけ述べており、これがセキュリティチェックにどのような影響を与えるかは書かれていません。"

SUMMARY_EN_OLD = "The CHANGELOG gives no breaking change, migration step or AWS mention; this does not show compatibility or absence of AWS impact."
SUMMARY_EN_NEW = ("The CHANGELOG gives no breaking change or migration step and does not mention AWS. The README at the same commit says that "
                  "the AIDLC Design Reviewer added in this release uses Claude models via AWS Bedrock, so the missing CHANGELOG mention does not "
                  "show absence of AWS impact. Compatibility is not shown either.")
SUMMARY_JA_OLD = "破壊的変更、移行手順、AWS への言及はなく、これは互換性があることや AWS への影響がないことを示すものではありません。"
SUMMARY_JA_NEW = ("破壊的変更や移行手順の記載はなく、CHANGELOG は AWS に触れていません。ただし同じコミットの README は、このリリースで追加された "
                  "AIDLC Design Reviewer が AWS Bedrock を通じて Claude のモデルを使うと述べているため、CHANGELOG に AWS の記載がないことは "
                  "AWS への影響がないことを示しません。互換性があることも示しません。")

SC010_JA_OLD = "信頼できないリポジトリでは注意が必要です。"
SC010_JA_NEW = "信頼できないリポジトリの場合は、そのリポジトリのフックも実行される可能性があります。"

SC014_JA_OLD = "インストーラーの実行後は、`aidlc update`、`aidlc use`、`aidlc rollback` が通るようになります。"
SC014_JA_NEW = SC014_JA_OLD + "このインストーラーは README にある 1 行のリモートスクリプトで、CHANGELOG はこの 2 種類の PC についてだけ挙げています。"

SC036_JA_OLD = "なお、なくなったのは `--test-run` による経路です。"
SC036_JA_NEW = SC036_JA_OLD + "エージェントが他の手段で承認できなくなったとは、CHANGELOG は述べていません。"

# (update_id) -> (finding ids, rationale per finding, edit function name)
PLAN = {
    "aidlc-release-v1.0.0": {
        "SA-001": "A-017 residual: security-considerations-1 stated that the semgrep exclusion (#311) is not meant to disable security checks. CHANGELOG L19 "
                  "(blob 1d4599de, commit 31edd162) has only the line 'exclude noisy semgrep rules that generate false positives (#311)'. The sentence is "
                  "replaced by a statement of what the line says and that its effect on security checking is not stated (EN and JA).",
        "SA-002": "A-007 / JA-026 residual: the summary said the CHANGELOG has no AWS mention without the README statement at the same commit "
                  "(README.md L734-738, blob 76f5f901, evidence p1, already used by claim aws-developer-impact-3): the Design Reviewer uses Claude models "
                  "via AWS Bedrock. The last summary sentence now says so (EN and JA). No new evidence is added.",
    },
    "aidlc-release-v2.11.1": {
        "SC-010": "JA claim security-considerations-5 said only that caution is needed for untrusted repositories. It now says what EN says: the hooks of an "
                  "untrusted repository could run too. The claim stays INFERENCE with its basis (CHANGELOG L34 at 895a35d8 names hooks in the user's git setup)."},
    "aidlc-release-v2.11.4": {
        "SC-014": "JA claim applicability-5 now says, as EN does, that the installer is a one-line remote script from the README that the CHANGELOG names only for "
                  "the two kinds of Windows PC (CHANGELOG at 61fdb122, Windows paragraph, e10)."},
    "aidlc-tag-v2.1.4": {
        "SC-036": "JA claim applicability-1 now keeps the UNKNOWN that EN states: the CHANGELOG removes only the --test-run route and does not say an agent can "
                  "no longer approve by other means (the 2.1.4 CHANGELOG itself keeps AIDLC_SKIP_ARTIFACT_GUARD=1 as a bypass, e4)."},
}


def replace_once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit("STALE_BASE: %s does not contain the expected text exactly once" % where)
    return text.replace(old, new)


def claim(rec, cid):
    return next(c for c in rec["claims"] if c["claim_id"] == cid)


def edit(uid, rec):
    rec = copy.deepcopy(rec)
    if uid == "aidlc-release-v1.0.0":
        t = claim(rec, "security-considerations-1")["text"]
        t["en"] = replace_once(t["en"], SEMGREP_EN_OLD, SEMGREP_EN_NEW, uid + " sec-1 en")
        t["ja"] = replace_once(t["ja"], SEMGREP_JA_OLD, SEMGREP_JA_NEW, uid + " sec-1 ja")
        rec["summary"]["en"] = replace_once(rec["summary"]["en"], SUMMARY_EN_OLD, SUMMARY_EN_NEW, uid + " summary en")
        rec["summary"]["ja"] = replace_once(rec["summary"]["ja"], SUMMARY_JA_OLD, SUMMARY_JA_NEW, uid + " summary ja")
    elif uid == "aidlc-release-v2.11.1":
        t = claim(rec, "security-considerations-5")["text"]
        t["ja"] = replace_once(t["ja"], SC010_JA_OLD, SC010_JA_NEW, uid)
    elif uid == "aidlc-release-v2.11.4":
        t = claim(rec, "applicability-5")["text"]
        t["ja"] = replace_once(t["ja"], SC014_JA_OLD, SC014_JA_NEW, uid)
    elif uid == "aidlc-tag-v2.1.4":
        t = claim(rec, "applicability-1")["text"]
        t["ja"] = replace_once(t["ja"], SC036_JA_OLD, SC036_JA_NEW, uid)
    return rec


def delta_vs_crew(crew, cand):
    """Field-level before (Kiro Crew candidate) and after (this revision) of the closure fixes only."""
    out = []
    for lang in ("en", "ja"):
        if crew["summary"][lang] != cand["summary"][lang]:
            out.append({"field": "summary.%s" % lang, "before": crew["summary"][lang], "after": cand["summary"][lang]})
    cc = {c["claim_id"]: c for c in crew["claims"]}
    for c in cand["claims"]:
        for lang in ("en", "ja"):
            if cc[c["claim_id"]]["text"][lang] != c["text"][lang]:
                out.append({"field": "claims[%s].text.%s" % (c["claim_id"], lang), "before": cc[c["claim_id"]]["text"][lang], "after": c["text"][lang]})
    return out


def parent_of(uid):
    files = glob.glob(str(ROOT / "data" / "updates" / uid / "*" / "data.json"))
    if len(files) != 1:
        raise SystemExit("%s: expected exactly one approved record, found %d" % (uid, len(files)))
    return json.loads(Path(files[0]).read_text(encoding="utf-8"))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    out = Path(ap.parse_args(argv).out)
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    summary = {"schema": "adp-closure-revision-summary/1", "generated_for": "FEAT-002", "revisions": [], "blocked": []}
    for uid, rationale in sorted(PLAN.items()):
        crew = json.loads((CREW / uid / "record.candidate.json").read_text(encoding="utf-8"))
        res = RC.generate_revision(parent_of(uid), edit(uid, crew), sorted(rationale), rationale, reg, NOW)
        v = res["revision"]["verification"]
        row = {"update_id": uid, "finding_ids": sorted(rationale), "verdict": v["verdict"], "blocking_checks": v["blocking_checks"],
               "review_checks": v["review_checks"], "revision_hash": res["revision"]["revision_hash"],
               "artifact_sha256": res["revision"]["artifact_sha256"], "claim_ids": res["revision"]["claim_ids"],
               "closure_delta_vs_crew_candidate": delta_vs_crew(crew, res["candidate"])}
        if res["proceed"]:
            RC.write_revision(str(out), res)
            summary["revisions"].append(row)
        else:
            summary["blocked"].append(row)
        print(uid, v["verdict"], v["blocking_checks"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "closure-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if not summary["blocked"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
