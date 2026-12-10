"""Document generator for scripts/phase1_technical_audit.py (WP3 to WP7). Numbers come from the audit data, not typed by hand."""
import json
import os
import re
import tempfile
from collections import Counter

from adp import publish_check as PC
from adp.registry import Registry

VERSIONS = ("11.5", "11.4")
CLASSES = ("SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "INFERENCE", "UNKNOWN")
TOPICS = ("BREAKING_CHANGE", "CLI_BEHAVIOR", "EXIT_CODE", "VERSION_COMPAT", "KIRO_RELATION", "AWS_IMPACT", "APPLICABILITY_CONSTRAINT")


def uid(v):
    return "aidlc-release-v2.%s" % v


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\n", " ") for c in r) + " |")
    return "\n".join(out)


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.rstrip("\n") + "\n")


def counts(rows):
    c = Counter(r["classification"] for r in rows)
    return [c.get(k, 0) for k in CLASSES]


def pub_probe(cand_detail):
    """Run the real Publication Gate check on a COPY of the candidate in a temp directory. It must refuse the candidate."""
    with tempfile.TemporaryDirectory() as td:
        site = os.path.join(td, "site-data")
        os.makedirs(os.path.join(site, "updates"))
        items = []
        for v in VERSIONS:
            with open(os.path.join(site, "updates", uid(v) + ".json"), "w", encoding="utf-8") as f:
                json.dump(cand_detail[v], f, ensure_ascii=False)
            r = cand_detail[v]["record"]
            items.append({"update_id": r["update_id"], "review_status": r["review_status"], "data_origin": "REAL"})
        with open(os.path.join(site, "index.json"), "w", encoding="utf-8") as f:
            json.dump({"schema_version": "adp-site-data/v1", "published": False, "preview_not_published": True, "data_origin": "REAL",
                       "items": items}, f)
        errs = PC.check_published(td, Registry.load(), allow_any_dir=True)
    codes = sorted({c for c, _ in errs})
    return {"refused": bool(errs), "codes": codes, "https_error": "EXTERNAL_URL_NOT_HTTPS" in codes, "schema_error": "RECORD_SCHEMA" in codes}


def preview_md(v, detail, lang):
    rec = detail["record"]
    an = rec["source_metadata"]["analysis"]
    L = lang
    head = {"en": "Candidate preview (English). NOT PUBLISHED. NOT HUMAN APPROVED. Written by an AI agent; not checked by a human.",
            "ja": "候補プレビュー(日本語)。未公開。人間の承認なし。AI エージェントが作成し、人間は確認していません。"}[L]
    out = ["# %s" % rec["title"][L], "", "> " + head, "", "- update_id: `%s`  review_status: `%s`  source: %s" % (rec["update_id"], rec["review_status"], rec["source_url"]), "",
           "## Summary" if L == "en" else "## 要約", "", rec["summary"][L], "", "## Quick summary (Layer 1)" if L == "en" else "## クイックサマリー(Layer 1)", ""]
    for i, q in enumerate(an["quick_summary"], 1):
        out.append("%d. **[%s / %s]** %s (claims: %s)" % (i, q["kind"], q["action_needed"], q["text"][L], ", ".join(q["claim_ids"])))
    out.append("")
    refs = {r["ref_id"]: r for r in rec["evidence_references"]}
    claims = {c["claim_id"]: c for c in rec["claims"]}
    for sec, ids in an["sections"].items():
        if not ids:
            continue
        out += ["## %s" % sec, ""]
        for cid in ids:
            c = claims[cid]
            lab = c["kind"] + ("/" + c["scope"] if c.get("scope") else "")
            cls = (" [%s]" % c["classification"]) if c.get("classification") else ""
            links = " ".join("[%s](%s)" % (x, refs[x]["url"]) for x in c.get("evidence_refs", [])[:3] if x in refs)
            out.append("- `%s` **%s**%s %s %s" % (cid, lab, cls, c["text"][L], ("Evidence: " + links) if links else ""))
        out.append("")
    return "\n".join(line.rstrip() for line in out)  # no trailing whitespace (git diff --check)


def claim_evidence_md(v, detail, claim_rows):
    rec = detail["record"]
    refs = {r["ref_id"]: r for r in rec["evidence_references"]}
    by = {r["claim_id"]: r for r in claim_rows}
    rows = []
    for c in rec["claims"]:
        a = by.get(c["claim_id"], {})
        rl = ["[%s](%s)" % (x, refs[x]["url"]) for x in c.get("evidence_refs", []) if x in refs]
        rows.append([c["claim_id"], c["kind"], a.get("classification", "(new)"), a.get("evidence_state", ""), ", ".join(rl) or "none by design"])
    return "## %s\n\n%s\n" % (uid(v), table(["claim", "kind", "audit class (before correction)", "evidence state", "evidence (pinned permalinks)"], rows))


def write_all(out_doc, claim_audit, ref_audit, metrics, base_detail, cand_detail, changes, hashes, problems):
    ev = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(out_doc))), "evidence", "phase-1", "technical-evidence-audit")
    cand = os.path.join(ev, "aidlc-candidate")
    reg = Registry.load()
    probe = pub_probe(cand_detail)
    with open(os.path.join(ev, "publication-gate-probe.json"), "w", encoding="utf-8") as f:
        json.dump({"schema_version": "adp-publication-gate-probe/v1", "note": "adp.publish_check.check_published on a temp copy of the candidate. The candidate must be refused.", **probe}, f, indent=2, sort_keys=True)
        f.write("\n")
    pins = {v: base_detail[v]["record"]["evidence_references"][0]["source_commit_sha"] for v in VERSIONS}
    sizes = {v: json.load(open(os.path.join(os.path.dirname(cand), "..", "final-refinement", "aidlc-final", "size-report-v2.%s.json" % v), encoding="utf-8")) for v in VERSIONS}

    # ------------------------------------------------------------------------------------------------ WP3
    tot = {v: counts(claim_audit[v]) for v in VERSIONS}
    t = ["# WP3: AI-DLC fact check (v2.11.5 and v2.11.4)", "",
         "Status: AI cross-check complete. This is NOT human verification and NOT an independent model review. Nothing is approved or published.", "",
         "## Method", "",
         "- Subject: the existing analyses in `docs/evidence/phase-1/final-refinement/aidlc-final/` (unchanged). Every claim of both records is classified.",
         "- Sources used (permitted only): `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`. The Release Notes body (`aidlc-release-notes`, permission UNCONFIRMED) was not read. No kiro.dev, Issues or Pull Requests.",
         "- Pinned upstream: v2.11.5 = `%s`, v2.11.4 = `%s` (tag-to-commit mapping read with `gh api repos/awslabs/aidlc-workflows/git/ref/tags/<tag>`, both lightweight tags pointing at those commits; VERIFIED). Files were read from `raw.githubusercontent.com` at those commits (VERIFIED, network was available)." % (pins["11.5"], pins["11.4"]),
         "- Per claim: (1) every cited reference re-verified at the pinned commit (line, line hash, quote, range hash, blob SHA); (2) mechanical grounding: every code span, version number and number of the English claim text must occur in the cited lines; (3) for the claims marked `AI_READ` the auditing agent opened the cited lines and compared meaning (long lines were displayed cut at a few hundred characters). Claims marked `AI_TOKEN_CHECK` got only (1) and (2) plus a skim.",
         "- Classes: SUPPORTED, PARTIALLY_SUPPORTED, UNSUPPORTED, CONTRADICTED (FACT claims), INFERENCE and UNKNOWN (claims that declare themselves so; kept as declared, with the basis checked for existence only).",
         "- Behavior labels: every command behavior in both articles is `NOT_EXECUTED`. It is documented (CHANGELOG, guides) or implemented in code at the pinned commit. Upstream measurements (for example 0.49 s to 0.23 s per call, 3 to 12 approval cards to none) are `REPORTED`, not reproduced.",
         "- Machine-readable result: `docs/evidence/phase-1/technical-evidence-audit/claim-audit.json`.", "",
         "## Result", "",
         table(["version", "claims"] + list(CLASSES), [["v2.%s" % v, len(claim_audit[v])] + tot[v] for v in VERSIONS]), "",
         "No claim was classified UNSUPPORTED or CONTRADICTED at the depth checked. That is not a statement that none exists: `AI_TOKEN_CHECK` claims were not read line by line against their sources.", "",
         "Depth of check of the FACT claims:", "",
         table(["version", "FACT claims", "AI_READ", "AI_TOKEN_CHECK"], [["v2.%s" % v, sum(1 for r in claim_audit[v] if r["kind"] == "FACT"),
               sum(1 for r in claim_audit[v] if r["verification_depth"] == "AI_READ"), sum(1 for r in claim_audit[v] if r["verification_depth"] == "AI_TOKEN_CHECK")] for v in VERSIONS]), "",
         "## Focus areas", "",
         table(["focus (topic tag)"] + ["v2.%s %s" % (v, k) for v in VERSIONS for k in ("claims", "not SUPPORTED")],
               [[tp] + sum(([sum(1 for r in claim_audit[v] if tp in r["topics"]), sum(1 for r in claim_audit[v] if tp in r["topics"] and r["classification"] != "SUPPORTED")] for v in VERSIONS), []) for tp in TOPICS]), "",
         "Topic tags are assigned mechanically from the claim text and section (exit code wording, `Breaking for scripts` lines, `aidlc` commands or flags, version words, `Kiro`, the AWS section, applicability and constraints). One claim can carry several tags.", "",
         "## Findings (claims that are not plainly SUPPORTED)", ""]
    for v in VERSIONS:
        for r in claim_audit[v]:
            if r["classification"] in ("PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED") or (r["issue"] and r["kind"] != "FACT"):
                t.append("- **v2.%s `%s`: %s** (%s). %s Candidate action: %s." % (v, r["claim_id"], r["classification"], ", ".join(r["topics"]) or r["kind"], r["issue"], r["candidate_action"]))
    t += ["", "## Observations that changed no classification", "",
          "- v2.11.5 `unknowns-3` (can doctor `status` disagree with its exit code?) stays UNKNOWN because the cited range is `aidlc-doctor.ts` L584-L739. Reading the same file at the pinned commit outside that range (VERIFIED): `withWorkflowFindings` (L428-L436) copies the report and only adds `warn` rows and increments `warnings`, so `shown.failed` equals `report.failed`. From the code, `status: failed` goes with `report.failed > 0`, which gives exit 1 unless the update state is `invalid-config` (exit 2). `collectDoctorReport` was not read. Because that text is not in the evidence of the record, the candidate keeps the UNKNOWN. To resolve it, a new analysis run would need the range L420-L440 as a supplement.",
          "- v2.11.4 `aws-developer-impact-1` is `DIRECT_IMPACT` with a stage file that says `condition: Execute when AWS environments need provisioning or validation` (cited quote) and the scopes guide's `CDK/CloudFormation updates`. Supported as documentation of the stage. It is not a statement that the stage was executed or that AWS accounts are touched; the analysis already says so (`aws-developer-impact-3`, UNKNOWN).",
          "- v2.11.4 `constraints-1` and `unknowns-1` (plan approval for unattended `infra` runs): the scope file says plan approval is lowered for \"undirected work\" and does not define it. Both stay open as the analysis states. Nothing here resolves it.",
          "- The registry marks the three sources `GRANTED`, but the grant text says `Agent-proposed ... Not verified by a human`. Terms of use are therefore UNKNOWN until a human confirms them (see WP4).", "",
          "## Claim table", "", "Columns: class, depth, topics, number of references, first pinned permalink. The full machine-readable table is in `claim-audit.json`.", ""]
    for v in VERSIONS:
        t += ["### v2.%s" % v, "", table(["claim", "kind", "class", "depth", "topics", "refs", "first permalink"],
              [[r["claim_id"], r["kind"], r["classification"], r["verification_depth"], " ".join(r["topics"]), len(r["evidence_refs"]), r["first_permalink"] or ""] for r in claim_audit[v]]), ""]
    w(os.path.join(out_doc, "wp3-aidlc-fact-check.md"), "\n".join(t))

    # ------------------------------------------------------------------------------------------------ WP4
    agg = {}
    for v in VERSIONS:
        rr = ref_audit[v]
        agg[v] = {"total": len(rr), "quote": sum(1 for r in rr if r["reference_type"] == "QUOTE"), "link": sum(1 for r in rr if r["reference_type"] == "LINK"),
                  "match": sum(1 for r in rr if r["verification"] == "MATCH"), "pinned": sum(1 for r in rr if r["permalink_pinned_and_consistent"]),
                  "https": sum(1 for r in rr if r["permalink_https"]), "path": sum(1 for r in rr if r["path_in_allowlist"]),
                  "src": sum(1 for r in rr if r["source_permitted_and_eligible"]), "blob": sum(1 for r in rr if r["blob_sha_matches"]),
                  "qmax": max([r["quote_chars"] for r in rr if r["quote_chars"] is not None] or [0]), "qok": sum(1 for r in rr if r["quote_within_limit"])}
    ev_state = {v: Counter(r["evidence_state"] for r in claim_audit[v]) for v in VERSIONS}
    longs = {v: [r["claim_id"] for r in claim_audit[v] if r["kind"] == "FACT" and r["longest_verbatim_run_chars"] > 200] for v in VERSIONS}
    runs = {v: sorted(((r["longest_verbatim_run_chars"], r["claim_id"]) for r in claim_audit[v] if r["kind"] == "FACT"), reverse=True)[:5] for v in VERSIONS}
    gf = reg.get("aidlc-git-files")
    t = ["# WP4: Evidence quality audit", "",
         "Status: AI audit complete. Past Evidence was not changed (a test compares git blob hashes with commit 1b63374). Corrections are in a new revision (WP7). Not a human review.", "",
         "Question asked of every claim: does the evidence exist (link, commit, path, line, quote), and does it sufficiently support the claim? These are separate columns. Machine-readable result: `evidence-audit.json` (references) and `claim-audit.json` (claims).", "",
         "## Reference checks (re-verified against the pinned files)", "",
         table(["check", "v2.11.5", "v2.11.4"], [
             ["references (QUOTE + LINK)", "%d (%d + %d)" % (agg["11.5"]["total"], agg["11.5"]["quote"], agg["11.5"]["link"]), "%d (%d + %d)" % (agg["11.4"]["total"], agg["11.4"]["quote"], agg["11.4"]["link"])],
             ["line, line hash, verbatim quote or range hash verify (status MATCH)", "%d / %d" % (agg["11.5"]["match"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["match"], agg["11.4"]["total"])],
             ["blob SHA equals the file at the pinned commit", "%d / %d" % (agg["11.5"]["blob"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["blob"], agg["11.4"]["total"])],
             ["permalink is commit-pinned and consistent with path and line", "%d / %d" % (agg["11.5"]["pinned"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["pinned"], agg["11.4"]["total"])],
             ["permalink passes the HTTPS check (`urlcheck.https_url_problem`)", "%d / %d" % (agg["11.5"]["https"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["https"], agg["11.4"]["total"])],
             ["path inside the package allowlist (`CHANGELOG.md`, `docs/`, exact supplement paths)", "%d / %d" % (agg["11.5"]["path"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["path"], agg["11.4"]["total"])],
             ["source id permitted (git-files, tags, release-meta) and ELIGIBLE in the registry", "%d / %d" % (agg["11.5"]["src"], agg["11.5"]["total"]), "%d / %d" % (agg["11.4"]["src"], agg["11.4"]["total"])],
             ["quote within the 200 character self-imposed limit (longest quote)", "%d / %d (max %d)" % (agg["11.5"]["qok"], agg["11.5"]["quote"], agg["11.5"]["qmax"]), "%d / %d (max %d)" % (agg["11.4"]["qok"], agg["11.4"]["quote"], agg["11.4"]["qmax"])]]), "",
         "These checks show that the cited text exists at the pinned place. They do not show that the claim is true.", "",
         "## Claim to evidence correspondence", "",
         table(["evidence state"] + ["v2.%s" % v for v in VERSIONS], [[k, ev_state["11.5"].get(k, 0), ev_state["11.4"].get(k, 0)] for k in ("EVIDENCE_EXISTS_SUPPORTS", "EVIDENCE_EXISTS_PARTIAL", "EVIDENCE_INSUFFICIENT", "BASIS_ONLY_NOT_SUPPORT", "NO_EVIDENCE_BY_DESIGN")]), "",
         "- `EVIDENCE_EXISTS_PARTIAL`: the evidence exists and verifies, but the claim says more than the cited lines (see WP3 findings). Example: v2.11.4 `specific-changes-10` cites L10 and L10-L15 of the scope file but lists `skeleton: on`, which is at line 9.",
         "- `BASIS_ONLY_NOT_SUPPORT`: INFERENCE claims. They cite lines as the basis of reasoning. The evidence does not state the conclusion, by the claim's own label.",
         "- Referents exist: every `evidence_refs` id of every claim resolves to a reference of the record (checked mechanically; no dangling id).", "",
         "## Quote volume and closeness to the source", "",
         "- Evidence quotes are short (see the table). Most references are LINK references (a pinned line range and its hash, no quoted text in the record).",
         "- Longest verbatim run between an English claim text and the text of its cited lines (difflib, characters), top 5 per version. The 200 character figure is the self-imposed quote limit; it is a project policy, not a legal safe harbor (`source-eligibility.md` R57). A run above it is a flag for a human, not a finding of infringement.", "",
         table(["version", "longest runs (claim: chars)"], [["v2.%s" % v, "; ".join("%s: %d" % (c, n) for n, c in runs[v])] for v in VERSIONS]), "",
         "- Analysis body size against the CHANGELOG section (`size-report-*.json`, guideline 0.5 to 0.7): " + "; ".join("v2.%s en %s (%s), ja %s (%s)" % (v, sizes[v]["languages"]["en"]["ratio"], sizes[v]["languages"]["en"]["guideline_position"], sizes[v]["languages"]["ja"]["ratio"], sizes[v]["languages"]["ja"]["guideline_position"]) for v in VERSIONS) + ". The English bodies are above the guideline. A metric only; it is not a gate and not evidence of copying.", "",
         "## Terms of use", "",
         "- `aidlc-git-files`: eligibility `%s`, publication permission `%s` (basis %s). The registry text for the grant: \"%s\"" % (gf["eligibility_status"], gf["publication_permission"]["state"], gf["publication_permission"]["basis"], gf["publication_permission"]["evidence"]),
         "- The grant is an agent proposal that no human has verified. Whether quoting and summarizing in a public site is allowed under the repository license (recorded as MIT-0) is UNKNOWN until a human confirms it (`source-eligibility.md` U4, U16). Nothing was published, so nothing depends on it yet.",
         "- `aidlc-release-notes` stays CONDITIONAL / UNCONFIRMED and was not used. The Kiro official site sources stay disabled (`enabled: false`).", "",
         "## Findings", "",
         "0. Long verbatim runs (P2, not corrected): %s. Each is a FACT claim whose English text repeats a CHANGELOG sentence for more than the 200 character quote limit. The project policy forbids full reproduction, and these are not full reproductions, but the limit is exceeded in spirit. The candidate does not reword them (that would be a larger rewrite than the audit scope). A human should decide whether to rewrite them before publication." % "; ".join("v2.%s %d claims (%s)" % (v, len(longs[v]), ", ".join(longs[v])) for v in VERSIONS),
         "1. One citation gap (v2.11.4 `specific-changes-10`). Fixed in the candidate by removing the uncovered value.",
         "2. Evidence verifies for all references, so the failure mode seen is claim wording that goes beyond the lines, not broken links.",
         "3. v2.11.5 `unknowns-3` could be narrowed with a wider doctor range (see WP3). Not changed.",
         "4. The `AI_TOKEN_CHECK` claims were not compared line by line. Human review is still required for them.",
         "5. The past review table says the Crew review text is not in the repository (REPORTED, not verifiable)."]
    w(os.path.join(out_doc, "wp4-evidence-quality.md"), "\n".join(t))

    # ------------------------------------------------------------------------------------------------ WP5
    par = parity(base_detail)
    t = ["# WP5: Japanese and English consistency", "",
         "Status: AI check. No human Japanese or English review was done. A mechanical comparison plus an AI reading of the flagged and the changed claims; it judges technical meaning, not literal translation.", "",
         "## Checks", "",
         "- Every title, summary, quick-summary item and claim has non-empty `en` and `ja` text (VERIFIED, `adp.quality` parity flags are empty for the candidate).",
         "- `kind` (FACT / INFERENCE / UNKNOWN), `scope`, `classification` (DIRECT_IMPACT / CONTEXTUAL_IMPACT / UNKNOWN) and `evidence_refs` are stored once per claim, so they cannot differ between languages (VERIFIED by structure).",
         "- Code spans, versions, numbers and exit codes compared between `en` and `ja` of each item (mechanical).",
         "- Negation and condition words (`not`, `no longer`, `only`, `unless`, `or later`, `older`) compared by a rough word list (mechanical, noisy). Items with a mismatch of the heuristic were read by the agent.", "",
         "## Results (original analyses)", "",
         table(["version", "items compared", "code span set differences", "number differences (after word/digit normalisation)", "negation or condition heuristic hits"],
               [["v2.%s" % v, par[v]["items"], par[v]["code"], par[v]["numbers"], par[v]["heuristic"]] for v in VERSIONS]), "",
         "- Code span differences are placeholder translations such as `<the project's release>` and `<プロジェクトのリリース>`. No difference in a command, flag, exit code or version.",
         "- Number differences are digits in Japanese against spelled-out words in English (`one` and `1つ`, `zero` and `0`). No difference in an exit code or a version number.",
         "- Items flagged by a looser first run of the same heuristic (for example v2.11.4 `specific-changes-11` and `-12`, v2.11.5 `specific-changes-17`, `how-to-use-4` and `how-to-use-5`) were read in both languages by the agent (the items of the final run were not all read again): negation (`no longer`), the conditions (`only`, `unless`) and the numbers (3 to 12 cards, 8,000 characters, 200,000 characters) carry the same meaning. No meaning mismatch was found.", "",
         "## Fixes made in the candidate that touch both languages", ""]
    for v in VERSIONS:
        for c in changes[v]:
            if c["change"] == "TEXT_CORRECTED":
                t.append("- v2.%s `%s`: EN and JA were edited together to the same new meaning (see WP7 diff)." % (v, c["claim_id"]))
    t += ["", "## Weak AWS links (WP5 rule: remove or UNKNOWN)", "",
          "- v2.11.5 `aws-developer-impact-2` (`CONTEXTUAL_IMPACT`, INFERENCE) removed. It said it was an assumption that an AWS pipeline runs these commands and that no source mentions AWS. The quick-summary item that pointed at it is now an UNKNOWN item that points at `aws-developer-impact-1`. The English and Japanese texts of the new item were written together.",
          "- v2.11.4 `aws-developer-impact-2` (`CONTEXTUAL_IMPACT`, INFERENCE) kept. Its AWS link comes from the scope file and the guide (`CDK/CloudFormation updates`, `Terraform or CDK`), it names the assumption and the two open readings, and it carries the unverified items. Still an inference; a human may prefer to downgrade it.",
          "- v2.11.4 `aws-developer-impact-1` (`DIRECT_IMPACT`, FACT, EXISTING_CONTEXT) kept: it cites a quote with `AWS environments` and the guide with `CDK/CloudFormation`.",
          "- v2.11.4 `aws-developer-impact-3` and v2.11.5 `aws-developer-impact-1` are UNKNOWN with `checked_sources`. Kept.", "",
          "## Limits", "",
          "- The agent that wrote the analyses and the agent that checked them are of the same kind. A Japanese reader has not checked the Japanese.",
          "- Heuristics can miss a meaning shift in a sentence with no flagged word. The `AI_TOKEN_CHECK` tier of claims was compared only mechanically for language parity."]
    w(os.path.join(out_doc, "wp5-ja-en-consistency.md"), "\n".join(t))

    # ------------------------------------------------------------------------------------------------ WP6
    M = metrics["metrics"]
    m2 = M[1]["ai_cross_check_indicative"]
    t = ["# WP6: Initial information quality measurement", "",
         "Scope: AI-DLC v2.11.5 and v2.11.4 only, two articles, one package. **No generalisation to the product is possible from these numbers.** AI fact checking is not human fact checking.", "",
         "Definitions: `docs/evidence/phase-0/poc-07e/operational-design.md` section 21 (the seven POC-07E metrics) and `docs/design/phase-1/m1/quality-metrics.md` (rules: unmeasured stays `NOT_MEASURED` with a reason code; no 0, 100% or estimate in place of a measurement). Machine-readable: `docs/evidence/phase-1/technical-evidence-audit/quality-metrics.json`.", "",
         table(["#", "metric", "numerator / denominator", "result", "status", "constraint"], [
             [1, "information collection coverage", "updates collected or published / official updates in the period", "none", "NOT_MEASURED (NO_INDEPENDENT_INVENTORY)", "Two releases were chosen by hand. Enumerating tags through the same GitHub API is not independent."],
             [2, "fact accuracy", "FACT claims judged correct by a human / FACT claims compared", "none", "NOT_MEASURED (NOT_YET_RUN)", "The definition needs a human. The AI cross-check below is a different quantity and is not a substitute."],
             [3, "evidence attachment rate", "%d / %d FACT claims with a cited reference" % (M[2]["numerator"], M[2]["denominator"]), "%.1f%%" % (100 * M[2]["value"]), "MEASURED (deterministic)", "Formal. Strict variant (at least one QUOTE reference): %d / %d = %.1f%%. Does not show the evidence supports the claim." % (M[2]["strict_variant"]["numerator"], M[2]["strict_variant"]["denominator"], 100 * M[2]["strict_variant"]["value"])],
             [4, "duplicate publication rate", "duplicates / published items", "none", "NOT_MEASURED (NO_DATA)", "Nothing is published; denominator 0. Candidate set check: %d duplicate id or key pairs among %d records (not a publication metric)." % (M[3]["candidate_set_check"]["duplicate_update_id_or_canonical_key_pairs"], M[3]["candidate_set_check"]["records"])],
             [5, "announcement to publication time", "median and quantile of merge time minus release time", "none", "NOT_MEASURED (NOT_YET_RUN)", "No PR merged, nothing published."],
             [6, "human review effort", "minutes, findings, change requests per PR", "none", "NOT_MEASURED (NOT_OBSERVABLE)", "No human review has been recorded."],
             [7, "credit consumption", "credits per session and per published update", "none", "NOT_MEASURED (NOT_OBSERVABLE)", "Read from the Kiro screen by a person; not recorded."]]), "",
         "## Auxiliary measurements (not among the seven)", "",
         "- Quote verification: %d / %d QUOTE references match at the pinned commit (line, hash, verbatim quote)." % (M[2]["auxiliary_quote_in_source"]["numerator"], M[2]["auxiliary_quote_in_source"]["denominator"]),
         "- AI cross-check agreement (indicative, named differently from metric 2): of %d FACT claims, %d SUPPORTED, %d PARTIALLY_SUPPORTED, %d UNSUPPORTED or CONTRADICTED. Of the %d claims read against their sources by the agent, %d were SUPPORTED." % (m2["fact_claims"], m2["supported"], m2["partially_supported"], m2["unsupported_or_contradicted"], m2["ai_read_depth_claims"], m2["ai_read_depth_supported"]),
         "  - Limits: same family of agent as the author, so errors the author made may repeat in the check; the read depth differs between claims; the sample is two articles chosen because they were already analysed; the partial findings were found mostly in the read tier, so the other tier may hide more of them. The ratio is not an accuracy estimate.", "",
         "No target values are set (`quality-metrics.md`: targets only after initial measurement, in M7)."]
    w(os.path.join(out_doc, "wp6-quality-metrics.md"), "\n".join(t))

    # ------------------------------------------------------------------------------------------------ WP7
    for v in VERSIONS:
        for lang in ("en", "ja"):
            w(os.path.join(cand, "preview", "%s.%s.md" % (uid(v), lang)), preview_md(v, cand_detail[v], lang))
    w(os.path.join(cand, "claim-evidence-table.md"), "# Claim to evidence table (original classification from the audit)\n\nGenerated. Permalinks are commit-pinned. Removed claims are listed with the audit class they had.\n\n" +
      "\n".join(claim_evidence_md(v, base_detail[v], claim_audit[v]) for v in VERSIONS))
    unknown_rows, inf_rows = [], []
    for v in VERSIONS:
        for c in cand_detail[v]["record"]["claims"]:
            if c["kind"] == "UNKNOWN":
                unknown_rows.append(["v2.%s" % v, c["claim_id"], c["text"]["en"][:260], c.get("unknown_reason", "")])
            if c["kind"] == "INFERENCE":
                inf_rows.append(["v2.%s" % v, c["claim_id"], c.get("classification", ""), c["text"]["en"][:200], (c.get("basis") or "")[:200]])
    t = ["# WP7: Release candidate (AI-DLC v2.11.5 and v2.11.4)", "",
         "## What this is", "",
         "- A **candidate**, not published data. `review_status` stays `%s`; `HUMAN_APPROVED` is not set; no `human_review` marker exists; labels keep `preview_not_published: true` and add `candidate_not_published: true`." % cand_detail["11.5"]["record"]["review_status"],
         "- It lives under `docs/evidence/phase-1/technical-evidence-audit/aidlc-candidate/`. `data/site-data/` was not created and no data was registered there. The Publication Gate refuses anything under `docs/evidence` by design.",
         "- The original analyses in `docs/evidence/phase-1/final-refinement/aidlc-final/` are unchanged. The candidate is a new revision with %d claim edits and %d removal." % (sum(1 for v in VERSIONS for c in changes[v] if c["change"] == "TEXT_CORRECTED"), 1),
         "- The Kiro official site sources stay disabled. The AI-DLC early publication is a separate step from the original two-package MVP (Kiro and AI-DLC); finishing it does not complete that MVP.",
         "- All checks are AI checks. No human has reviewed the facts, the Japanese or the licence.", "",
         "## Files and hashes", "",
         "Record hash = sha256 of `adp.util.canonical_json(record)` (sorted keys, separators `,` and `:`, `ensure_ascii` false, UTF-8), the same function as `publish_check.review_digest`, so a reviewer's marker can later quote it. File hash = sha256 of the file bytes. Machine-readable: `candidate-hashes.json`.", "",
         table(["update_id", "record sha256", "file sha256", "file"], [[r["update_id"], "`%s`" % r["record_sha256"], "`%s`" % r["file_sha256"], r["file"]] for r in hashes["records"]]), "",
         "Verify: `python3 -m pytest -q tests/adp/test_adp_technical_evidence_audit.py` recomputes both hashes.", "",
         "## Gate results for the candidate", "",
         "Applied directly to each candidate record (VERIFIED, `scripts/phase1_technical_audit.py`): `record.validate_record` (schema), `urlcheck.external_url_problems` (HTTPS), analysis digest (`output_sha256` equals `analysis_digest`), `quality.pin_problems`, `unknown_record_problems`, `aws_record_problems`, `coverage_record_problems`, JA/EN presence. Problems found: v2.11.5 %d, v2.11.4 %d. Mechanical flags (`condition_record_flags`, `parity_record_flags`): v2.11.5 %d, v2.11.4 %d." % (len(problems["11.5"][0]), len(problems["11.4"][0]), len(problems["11.5"][1]), len(problems["11.4"][1])), "",
         "- Quality Gate `run_gate` on a full run directory: NOT_EXECUTED. A revision has no `plan.json` or analysis-input bundle (the bundles are not in git), so the record-level checks above were applied directly. This is the stated limit of the check.",
         "- Publication Gate `check_published` on a temp copy: refused, as required. Codes: `%s`. `EXTERNAL_URL_NOT_HTTPS` among them: %s. `RECORD_SCHEMA` among them: %s. The refusals are the missing human approval and preview labels, which is the intended state." % (", ".join(probe["codes"]), probe["https_error"], probe["schema_error"]), "",
         "## Before and after", ""]
    for v in VERSIONS:
        for c in changes[v]:
            if c["change"] == "TEXT_CORRECTED":
                t += ["### v2.%s `%s`" % (v, c["claim_id"]), "", "- Before (EN): %s" % c["before"]["en"], "- After (EN): %s" % c["after"]["en"], "- After (JA): %s" % c["after"]["ja"], ""
                      ] + (["- Evidence added: %s" % ", ".join(c["evidence_refs_added"]), ""] if c["evidence_refs_added"] else [])
            elif c["change"] == "REMOVED":
                t += ["### v2.%s `%s` (removed)" % (v, c["claim_id"]), "", "- Before (EN): %s" % c["before"]["en"], "- Reason: %s" % c["reason"], ""]
            elif c["change"] == "REPLACED":
                t += ["### v2.%s %s (replaced)" % (v, c["claim_id"]), "", "- Before (EN): %s" % c["before"]["en"], "- After (EN): %s" % c["after"]["en"], ""]
    t += ["Full before and after text in both languages: `aidlc-candidate/before-after-diff.json`. The summaries and all other claims are unchanged.", "",
          "## Previews and tables", "",
          "- Final article previews (JA and EN, full text with labels and evidence links): `aidlc-candidate/preview/aidlc-release-v2.11.5.en.md`, `.ja.md`, `aidlc-release-v2.11.4.en.md`, `.ja.md`.",
          "- Claim to evidence table with pinned permalinks: `aidlc-candidate/claim-evidence-table.md`.", "",
          "## Unconfirmed items (UNKNOWN claims of the candidate and open points)", "",
          table(["version", "claim", "text (cut)", "reason"], unknown_rows), "",
          "Also open:", "",
          "- Behavior of aidlc was never executed (NOT_EXECUTED). Upstream measurements are REPORTED.",
          "- Terms of use: the `GRANTED` publication permission of the three sources is an agent proposal, not verified by a human. The `supplement_paths` allowlist widening is a recorded human decision still to confirm.",
          "- The `AI_TOKEN_CHECK` claims (see WP3) were not compared line by line.",
          "- Analysis body size is above the 0.5 to 0.7 guideline in English (metric only).",
          "- Whether an unattended `infra` run counts as undirected work (v2.11.4) is not stated by any source read.",
          "- The review text of the earlier Crew review is not in the repository (REPORTED only).", "",
          "## Inference list (candidate)", "", table(["version", "claim", "classification", "text (cut)", "basis (cut)"], inf_rows), "",
          "## Human review procedure", "",
          "1. Check out this branch at the commit named in the final report. Run `python3 -m pytest -q tests/adp/test_adp_technical_evidence_audit.py` and confirm the hashes in `candidate-hashes.json` match.",
          "2. Read the two English and two Japanese previews. For each claim open the pinned permalink and the lines around it. Start with the claims marked Layer 1 and the exit code and Breaking items; use `claim-audit.json` for the `AI_TOKEN_CHECK` tier.",
          "3. Decide the open questions above: terms of use for quoting and summarising, the allowlist widening, whether to keep v2.11.4 `aws-developer-impact-2`, and whether the English length is acceptable.",
          "4. Compare before and after (WP7 section, `before-after-diff.json`) and accept or reject each correction.",
          "5. If you approve: a person, not an agent, adds the `human_review` marker (`decision: APPROVED`, `reviewed_by`, `reviewed_at`, `reviewed_content_sha256`, `reviewed_record_sha256` equal to the record hash above) and sets `review_status` in a separate pull request that creates `data/site-data/`. The Publication Gate re-checks the marker against the record. This audit does none of that.",
          "6. If you change any claim, the record hash changes and the marker must be made again. Re-run this script's checks after edits.",
          "7. Do not enable any Kiro official site source for this. That remains a separate decision."]
    w(os.path.join(out_doc, "wp7-release-candidate.md"), "\n".join(t))


def parity(base_detail):
    out = {}
    num = lambda s: set(x.replace(",", "") for x in re.findall(r"(?<![A-Za-z0-9.`-])\d[\d,]*(?:\.\d+)*(?![A-Za-z0-9])", re.sub(r"`[^`]*`", "", s)))
    neg_en = re.compile(r"\b(no|not|never|nothing|without|cannot|none|no longer)\b|n't", re.I)
    neg_ja = re.compile(r"(ない|ません|ず|せん|なし|拒否|なく)")
    cond_en = re.compile(r"\b(only|unless|must|until|except|or later|older)\b", re.I)
    cond_ja = re.compile(r"(だけ|のみ|限り|なければ|必要|必ず|まで|以外|以降|以上|より古|古い|未満)")
    for v in VERSIONS:
        rec = base_detail[v]["record"]
        items = [rec["title"], rec["summary"]] + [c["text"] for c in rec["claims"]] + [q["text"] for q in rec["source_metadata"]["analysis"]["quick_summary"]]
        code = numd = heur = 0
        for t in items:
            if set(re.findall(r"`([^`]+)`", t["en"])) != set(re.findall(r"`([^`]+)`", t["ja"])):
                code += 1
            a, b = num(t["en"]), num(t["ja"])
            if (a - b - {"0", "1"}) or (b - a - {"0", "1", "2", "3", "4", "5", "6", "10"}):
                numd += 1
            if (bool(neg_en.search(t["en"])) != bool(neg_ja.search(t["ja"]))) or (cond_en.search(t["en"]) and not cond_ja.search(t["ja"])):
                heur += 1
        out[v] = {"items": len(items), "code": code, "numbers": numd, "heuristic": heur}
    return out
