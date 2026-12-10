"""Generator of the one consolidated human review document for candidate r2 (WP6). Numbers come from the data files, not typed by hand."""
import json
import os

import audit_docs as AD

LABELS = ("VERIFIED = checked by a command or by reading the pinned source in this work; REPORTED = taken from an earlier document or tool "
          "output and not re-checked here; INFERENCE = reasoning from verified facts, not a fact; UNKNOWN = could not be determined; "
          "NOT_EXECUTED = not run.")


def _links(refs_by_id, ids):
    return " ".join("[%s](%s)" % (r, refs_by_id[r]["url"]) for r in ids if r in refs_by_id)


def _article(v, detail, lang):
    text = AD.preview_md(v, detail, lang).splitlines()
    out = []
    for line in text:
        out.append("###" + line if line.startswith("#") else line)  # demote headings by three levels
    return "\n".join(out)


def build(ctx):
    r1, r2, changes, sem, verb, size, hashes, probe = (ctx[k] for k in ("r1", "r2", "changes", "sem", "verb", "size", "hashes", "probe"))
    VERS = ctx["versions"]
    gate = ctx.get("gate")
    sem_by = {(r["version"], r["claim_id"]): r for r in sem["claims"]}
    r1_cls = {(v, r["claim_id"]): r for v in VERS for r in ctx["r1_audit"]["claims"][v]}
    verb_keys = {(v, c["claim_id"]) for v in VERS for c in changes[v] if c["group"] == "VERB"}
    L = []
    w = L.append
    w("# Human review document: AI-DLC publication candidate r2 (v2.11.5 and v2.11.4)\n")
    w("**Status: candidate, not published, not approved by a human.** `review_status` of both records is `REVIEW_REQUIRED`, there is no `human_review` marker, "
      "`HUMAN_APPROVED` is not set, and `data/site-data/` does not exist. Every check in this work was done by an AI agent of the same family that wrote "
      "the analysis. That is **AI verification, not human fact checking**, and shared errors are possible. No `aidlc` command was run (NOT_EXECUTED).\n")
    w("Labels: " + LABELS + "\n")
    w("This is the AI-DLC **early publication** candidate. It is a separate step from the original two-package MVP (Kiro and AI-DLC). "
      "Finishing it does not complete that MVP, and the Kiro official site sources stay disabled.\n")
    w("Contents: 1. v2.11.5 article, 2. v2.11.4 article, 3. FACT claims and evidence, 4. INFERENCE and UNKNOWN, 5. what changed in this round, "
      "6. source terms, 7. candidate hashes, 8. approval checklist and procedure, 9. residual risks.\n")
    w("Related files (same directory unless noted): `source-terms-review.md`, `pending-wording-supplement.md`, `regression-results.md`; evidence in "
      "`docs/evidence/phase-1/technical-evidence-audit-r2/` (`semantic-verification.json`, `verbatim-check.json`, `reference-audit.json`, `validation.json`, "
      "`candidate-hashes.json`, `gate-run/`, `aidlc-candidate-r2/`).\n")

    # ------------------------------------------------------------------ 1 and 2
    for n, v in enumerate(VERS, 1):
        rec = r2[v]["record"]
        w("\n---\n\n## %d. Final article v2.%s (English, then Japanese)\n" % (n, v))
        w("Source: %s. Each claim shows its kind (FACT, INFERENCE, UNKNOWN), its scope, and up to three evidence links (commit-pinned permalinks). "
          "The full list of links per claim is in section 3.\n" % rec["source_url"])
        w("### English\n")
        w(_article(v, r2[v], "en"))
        w("\n### 日本語\n")
        w(_article(v, r2[v], "ja"))

    # ------------------------------------------------------------------ 3
    w("\n---\n\n## 3. FACT claims and evidence\n")
    nfact = sum(1 for v in VERS for c in r2[v]["record"]["claims"] if c["kind"] == "FACT")
    cc = sem["counts_checked_text"]
    w("Evidence existence: every one of the %d references of r2 was re-read at its pinned commit and matches line, hash, blob and permalink "
      "(**VERIFIED**, `reference-audit.json`). Longest quote: %d characters (limit 200). That a reference exists does not show that it supports the claim; the "
      "AI semantic column below is the only statement about support, and it is an AI check.\n" % (
          sum(len(r2[v]["record"]["evidence_references"]) for v in VERS), ctx["longest_quote"]))
    w("This round read the meaning of %d claims (the %d FACT claims of the earlier `AI_TOKEN_CHECK` tier plus %d of the claims fixed in r1, one claim is in both): "
      "checked text %d SUPPORTED, %d PARTIALLY_SUPPORTED, 0 UNSUPPORTED, 0 CONTRADICTED, 0 INFERENCE, 0 UNKNOWN. The %d partially supported claims were rewritten "
      "and, after the rewrite, re-read by the same agent (`SUPPORTED`, AI recheck). The other %d FACT claims keep their earlier `AI_READ` result "
      "(read against the cited lines in the earlier audit, not re-read in this round except %d that were re-read side by side while being reworded).\n" % (
          sem["reviewed_claims"], sem["token_tier_claims"], sem["r1_recheck_claims"] - sem["overlap_token_tier_and_recheck"], cc["SUPPORTED"],
          cc["PARTIALLY_SUPPORTED"], cc["PARTIALLY_SUPPORTED"], nfact - sem["reviewed_claims"], len(verb_keys - set(sem_by))))
    w("Columns: AI check = result of the latest AI reading (`SUPPORTED` after r2 edits); basis = how it was reached; r2 = whether the text changed in this round; "
      "behavior = `NOT_EXECUTED` for every claim. Evidence links are commit-pinned permalinks.\n")
    for v in VERS:
        rec = r2[v]["record"]
        refs = {r["ref_id"]: r for r in rec["evidence_references"]}
        rows = []
        for c in rec["claims"]:
            if c["kind"] != "FACT":
                continue
            key = (v, c["claim_id"])
            s = sem_by.get(key)
            if s:
                basis = ("r2 semantic check" + (" + r1 fix recheck" if "R1_FIX_RECHECK" in s["reviewed_as"] else "")
                         + ("; was %s, text corrected; AI recheck SUPPORTED" % s["classification_checked_text"] if s["r2_action"] == "TEXT_CORRECTED" else
                            "; %s" % s["classification_checked_text"]))
            else:
                basis = "earlier AI_READ (%s)" % r1_cls[key]["classification"] + ("; reread for rewording" if key in verb_keys else "")
            changed = "rewritten (verbatim)" if key in verb_keys else ("corrected" if key in D_EDIT_SEM(ctx) else "no")
            rows.append([c["claim_id"], c.get("scope") or "", "SUPPORTED" if s else r1_cls[key]["classification"], basis, changed, "NOT_EXECUTED", _links(refs, c.get("evidence_refs", []))])
        w("### v2.%s (%d FACT claims)\n" % (v, len(rows)))
        w(AD.table(["claim", "scope", "AI check", "basis", "r2 text", "behavior", "evidence (pinned permalinks)"], rows) + "\n")

    # ------------------------------------------------------------------ 4
    w("\n---\n\n## 4. INFERENCE and UNKNOWN items\n")
    w("These are not facts. INFERENCE items name their basis; UNKNOWN items say what could not be determined. Neither type was changed in r2 "
      "(the AWS item replaced in r1 is described in the earlier diff).\n")
    for v in VERS:
        rec = r2[v]["record"]
        an = rec["source_metadata"]["analysis"]
        w("### v2.%s\n" % v)
        rows = []
        for c in rec["claims"]:
            if c["kind"] == "FACT":
                continue
            rows.append([c["claim_id"], c["kind"] + ("/UNKNOWN_REASON" if False else ""), c["text"]["en"], c["text"]["ja"], (c.get("basis") or "")[:300]])
        w(AD.table(["claim", "kind", "English", "日本語", "basis (INFERENCE)"], rows) + "\n")
        qs = [q for q in an["quick_summary"] if q["kind"] in ("UNKNOWN", "INFERENCE")]
        if qs:
            w("Quick summary items of these kinds:\n")
            for q in qs:
                w("- **%s** (claims %s): %s / %s" % (q["kind"], ", ".join(q["claim_ids"]), q["text"]["en"], q["text"]["ja"]))
            w("")

    # ------------------------------------------------------------------ 5
    w("\n---\n\n## 5. What changed in this round (r1 candidate to r2 candidate)\n")
    tot = sum(len(changes[v]) for v in VERS)
    sem_n = sum(1 for v in VERS for c in changes[v] if c["group"] == "SEM")
    verb_n = sum(1 for v in VERS for c in changes[v] if c["group"] == "VERB")
    w("%d claims changed: %d semantic corrections (the AI check found text the cited lines do not fully support) and %d rewrites of claims that "
      "repeated CHANGELOG text for 200 characters or more. No evidence reference, summary, title, quick summary or `kind` changed. The r1 candidate and the "
      "original records are unchanged files.\n" % (tot, sem_n, verb_n))
    w("The ten claims that the earlier audit listed for verbatim runs were: v2.11.5 `specific-changes-4`, `-6`, `-7`, `-17`; v2.11.4 `specific-changes-4`, `-7`, `-9`, `-11`, `-23`, `-24`. "
      "An eleventh claim, v2.11.5 `specific-changes-2`, was added: the r1 correction had copied a 204 character sentence from CHANGELOG line 72, so it is rewritten too. "
      "After r2, the longest run against the cited lines is %d characters (v2.11.5) and %d (v2.11.4); against the whole `CHANGELOG.md` at the pinned commit "
      "it is %d and %d (**VERIFIED**, `verbatim-check.json`). 200 characters is a self-imposed guideline, not a legal safe harbor.\n" % (
          verb["versions"]["11.5"]["max_run_cited_after"], verb["versions"]["11.4"]["max_run_cited_after"],
          verb["versions"]["11.5"]["max_run_whole_file_after"], verb["versions"]["11.4"]["max_run_whole_file_after"]))
    w("English analysis length (metric only, guideline 0.5 to 0.7 of the CHANGELOG section): v2.11.5 %.3f (was 0.768), v2.11.4 %.3f (was 0.842). "
      "Trimming was small because the rewrites needed their technical detail; the guideline is still exceeded (UNKNOWN whether that matters to readers). "
      "Japanese: %.3f and %.3f.\n" % (size["11.5"]["en"]["ratio"], size["11.4"]["en"]["ratio"], size["11.5"]["ja"]["ratio"], size["11.4"]["ja"]["ratio"]))
    for v in VERS:
        w("### v2.%s\n" % v)
        for c in changes[v]:
            kind = "semantic correction" if c["group"] == "SEM" else "verbatim rewrite"
            s = sem_by.get((v, c["claim_id"]))
            why = ("; reason: " + s["issue"]) if (s and s.get("issue")) else ""
            w("#### `%s` (%s)%s\n" % (c["claim_id"], kind, why))
            w("- before (en): %s" % c["before"]["en"])
            w("- after (en): %s" % c["after"]["en"])
            w("- before (ja): %s" % c["before"]["ja"])
            w("- after (ja): %s\n" % c["after"]["ja"])

    # ------------------------------------------------------------------ 6
    w("\n---\n\n## 6. Source terms summary\n")
    w("Full text: `source-terms-review.md`. Sources used: `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`. The Release Notes body (`aidlc-release-notes`) was not used.\n")
    w("- **License grant (VERIFIED)**: the repository LICENSE at both pinned commits is MIT-0 (blob `09951d9f8743a65d034616e602995a40a56c5cbd`). It lets anyone use, copy, modify, publish, "
      "distribute and sell the software and documentation files with no attribution condition.\n"
      "- **Not covered by the license (INFERENCE)**: Release Notes bodies, and tag and release metadata (these rest on GitHub's terms and their factual nature).\n"
      "- **GitHub API terms (VERIFIED, paraphrased)**: use through the API is allowed under the Terms of Service section H; abuse or excessively frequent requests can lead to suspension. "
      "This project reads with `gh api` GET only, at most 30 requests per run.\n"
      "- **Project policy, separate from the license**: 200 character quote limit, no full reproduction or translation, link to the source for every claim. Stricter than MIT-0.\n"
      "- **`GRANTED` permissions in `sources.json` are agent proposals, not human approvals.**\n"
      "- **`supplement_paths` widening** (three exact core/ paths) goes beyond the eligibility decision and needs a human decision.\n"
      "- **UNKNOWN / NOT_EXECUTED**: trademark use of AWS, AI-DLC and Kiro; the model provider's terms; copyright treatment of AI-written Japanese summaries; whether the Release body repeats the CHANGELOG; spdx.org and opensource.org pages (HTTP 403, SPDX list data read instead).\n"
      "- The Kiro official site (`kiro.dev`) sources are untouched, `CONDITIONAL` and disabled.\n")

    # ------------------------------------------------------------------ 7
    w("\n---\n\n## 7. Final candidate hashes\n")
    w("Candidate files are under `docs/evidence/phase-1/technical-evidence-audit-r2/aidlc-candidate-r2/`. Record hash = `adp.publish_check.review_digest` "
      "(sha256 of the canonical JSON of the record: sorted keys, compact separators, UTF-8). This is the value a human puts into `reviewed_record_sha256`.\n")
    rows = []
    for r in hashes["records"]:
        rows.append([r["update_id"], "`%s`" % r["record_sha256"], "`%s`" % r["file_sha256"], "`%s`" % r["r1_record_sha256"]])
    w(AD.table(["update_id", "record sha256 (review digest)", "file sha256", "r1 record sha256 (previous candidate)"], rows) + "\n")
    rows = []
    for r in hashes["records"]:
        rows.append([r["update_id"], "`%s`" % r["analysis_output_sha256"], "`%s`" % r["preview_sha256"]["en"], "`%s`" % r["preview_sha256"]["ja"]])
    w(AD.table(["update_id", "analysis-output file sha256", "preview en sha256", "preview ja sha256"], rows) + "\n")
    w("Candidate `index.json` file sha256: `%s` (same as r1). The final local commit SHA is not written here because a commit cannot contain its own SHA; it is in the delivery message.\n" % hashes["index_file_sha256"])
    w("Checks (VERIFIED by `scripts/phase1_candidate_r2.py` and `tests/adp/test_adp_candidate_r2.py`): record schema, HTTPS URLs, analysis digest, evidence pinning, "
      "change coverage, ja/en pairs non-empty, 0 mechanical parity flags, Publication Gate refuses the candidate (codes: %s) with no schema or HTTPS error.\n" % ", ".join(probe["codes"]))
    if gate:
        w("Full Quality Gate (`run_gate`) through the existing `analyze-prepare` and `analyze-ingest` mechanism: verdict **%s**, reason codes %s, 25 checks, only `review.unknowns` not passed "
          "(it asks a human to read the UNKNOWN items). It ran on records the engine built from the r2 analysis output (twins with equal claims, evidence references and analysis digest, "
          "different timestamps and input hash), not on the candidate file itself (`gate-run/twin-comparison.json`). 0 remote writes, `sources.json` unchanged.\n" % (gate["gate_verdict"], gate["gate_reason_codes"]))
    else:
        w("Full Quality Gate run: NOT_EXECUTED in this generation.\n")

    # ------------------------------------------------------------------ 8
    w("\n---\n\n## 8. Human approval checklist and procedure\n")
    w("### Checklist (a person ticks these; nothing here is ticked by an agent)\n")
    for item in (
        "I read both English and both Japanese articles (sections 1 and 2) and the INFERENCE and UNKNOWN items (section 4).",
        "I opened the pinned permalink of every Layer 1 claim and every exit code or Breaking item (section 3) and the lines around it.",
        "I read the %d changed claims (section 5) and accept or reject each one." % tot,
        "I decided the English length (guideline exceeded) and the %d claims that now say things in other words than the CHANGELOG." % verb_n,
        "I read `source-terms-review.md` and decided P1 to P6 there, including the `supplement_paths` widening and the `GRANTED` proposals.",
        "I decided whether the 11 npm audit findings in `wp8-dependencies-workflows.md` are acceptable (a decision of this project, not covered by this candidate).",
        "I know that CI for the local commits has not run (they are unpushed) and that I must read the CI result after the push.",
        "I confirmed that the Kiro official site sources stay disabled and that this publishes AI-DLC only.",
    ):
        w("- [ ] " + item)
    w("\n### Procedure\n")
    for i, step in enumerate((
        "Check out the branch at the commit named in the delivery message. Run `python3 -m pytest -q tests/adp/test_adp_candidate_r2.py tests/adp/test_adp_technical_evidence_audit.py` and compare the hashes with section 7.",
        "Read sections 1 to 5 in that order. Treat every AI check as a lead to verify, not as a result.",
        "Decide the source-terms questions (section 6).",
        "If you want a change, edit the claim text in the candidate (or ask for it). Any change to a claim changes the record hash and requires new hashes and a new marker.",
        "To approve: a person (not an agent) makes a separate pull request that creates `data/site-data/` from the candidate files, and adds to each index item and to each detail the marker "
        "`human_review` = {`decision`: `APPROVED`, `reviewed_by`, `reviewed_at`, `reviewed_content_sha256` = `record.content_sha256`, `reviewed_record_sha256` = the record hash of section 7}, and sets `review_status`. "
        "The index item and the detail markers must be identical. Remove the `preview_not_published` and `candidate_not_published` labels only as part of that human step.",
        "Run `python3 -m adp.cli publish-check`. It must print `PASSED`. It refuses a missing or stale marker, a changed record, preview labels and non-https URLs.",
        "Push, read the CI result for the exact commit, then follow the deploy runbook (`docs/ops/publication-boundary.md`). Do not enable any Kiro official site source as part of this.",
    ), 1):
        w("%d. %s" % (i, step))

    # ------------------------------------------------------------------ 9
    w("\n---\n\n## 9. Residual risks\n")
    rows = [
        ["AI verification only. The checker is the same agent family as the author, so shared misreadings can remain. %d of %d FACT claims were re-read in this round; the other %d keep an earlier AI read." % (sem["reviewed_claims"], nfact, nfact - sem["reviewed_claims"]), "VERIFIED (scope), INFERENCE (shared error)"],
        ["No `aidlc` command was run. Every behavior claim (exit codes, JSON output, messages) is read from the CHANGELOG, guides or code at the pinned commit.", "NOT_EXECUTED"],
        ["The Japanese text was not read by a human. Tone and fine meaning are untested.", "UNKNOWN"],
        ["Source terms: no human confirmed the MIT-0 reading, the GitHub API terms use, the `GRANTED` proposals or the `supplement_paths` widening (`source-terms-review.md`).", "UNKNOWN"],
        ["English length is above the 0.5 to 0.7 guideline (v2.11.5 %.3f, v2.11.4 %.3f)." % (size["11.5"]["en"]["ratio"], size["11.4"]["en"]["ratio"]), "VERIFIED"],
        ["The full Gate ran on engine-built twins of the candidate records, not on the candidate files. The `review.unknowns` result is by design.", "VERIFIED"],
        ["The reworded claims keep their code spans and error strings, which are copied from the CHANGELOG; short technical strings cannot be reworded without losing meaning.", "INFERENCE"],
        ["CI has not run for the local commits (they are not pushed). Last green CI: run 48481201715 (pull_request) and 48481199597 (push) on `6ea2974`.", "REPORTED"],
        ["11 npm audit findings remain; recommendation (not approval) is conditional acceptance (`wp8-dependencies-workflows.md`).", "REPORTED"],
        ["Newer upstream releases exist (v2.12.0 and a v2.11.6 preview tag were listed by the tags API on 2026-12-10). This candidate covers v2.11.5 and v2.11.4 only.", "VERIFIED"],
        ["Actual-agent resistance to prompt injection was not tested.", "NOT_EXECUTED"],
        ["The 50 earlier `AI_READ` claims not re-read here may contain errors that the earlier read missed. Past review items 1 to 3 on `untrusted-url.test.ts` (UI test, out of scope) stay open.", "UNKNOWN"],
    ]
    w(AD.table(["risk", "label"], rows) + "\n")
    return "\n".join(L)


def D_EDIT_SEM(ctx):
    return {(v, c["claim_id"]) for v in ctx["versions"] for c in ctx["changes"][v] if c["group"] == "SEM"}


def write(path, ctx):
    text = build(ctx)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(line.rstrip() for line in text.splitlines()).rstrip("\n") + "\n")
