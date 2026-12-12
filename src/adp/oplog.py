"""Operational log and failure-issue rendering (Markdown). Structured input only, so source text cannot leak.

Only whitelisted fields are printed. Codes must match ^[A-Z0-9_]+$. Free text is never accepted. A final redaction
pass removes secrets, local paths and e-mail addresses as defence in depth.
"""
import os
import re

CODE_RE = re.compile(r"^[A-Z0-9_]{1,64}$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._/-]{0,127}$")
REDACTIONS = [
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(-----END [A-Z ]*PRIVATE KEY-----|$)"), "[REDACTED_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}=*"), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"(?i)(authorization)(\s*[:=]\s*).*"), r"\1\2[REDACTED]"),
    (re.compile(r"(?i)(x-api-key|api[_-]?key|token|password|secret)(\s*[:=]\s*)\S+"), r"\1\2[REDACTED]"),
    (re.compile(r"://[^/\s:@]+:[^/\s@]+@"), "://[REDACTED]@"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[REDACTED_EMAIL]"),
    (re.compile(r"[A-Za-z]:\\(?:Users|Documents and Settings)\\[^\s\"']*"), "[LOCAL_PATH]"),
    (re.compile(r"(?<![\w.:-])/(?:home|Users|root|tmp|var/folders|var/tmp|private/var|workspace|projects|mnt)(?:/[^\s\"'`)\]]*)?"), "[LOCAL_PATH]"),
]


def redact(text):
    for rx, rep in REDACTIONS:
        text = rx.sub(rep, text)
    cwd = os.getcwd()
    if len(cwd) > 3:
        text = text.replace(cwd, "[LOCAL_PATH]")
    return text


def _code(v):
    return v if isinstance(v, str) and CODE_RE.match(v) else "INVALID_CODE"


def _id(v):
    return v if isinstance(v, str) and ID_RE.match(v) else "invalid-id"


def _check_id(v):
    return v if isinstance(v, str) and re.match(r"^[a-z_]+\.[a-z_]+$", v) else "invalid.check"


def _int(v):
    return str(v) if isinstance(v, int) and not isinstance(v, bool) else "n/a"


def _failures(items):
    rows = ["| Source | Kind | HTTP | Code |", "|---|---|---|---|"]
    for f in items or []:
        rows.append("| `%s` | %s | %s | %s |" % (_id(f.get("source_id")), _code(f.get("kind")), _int(f.get("http_status")),
                                                 _code(f.get("message_code"))))
    return rows if items else ["None."]


def render_run_log(s):
    """s: {run_id, package, session_id, generated_at, package_state, outcome, counts, failures,
    auxiliary_failures, disabled_sources, gate_verdict, gate_reason_codes, delivery_state, synthetic}"""
    c = s.get("counts") or {}
    lines = ["# Run log: %s" % _id(s.get("package")), ""]
    if s.get("synthetic"):
        lines += ["> SYNTHETIC RUN: test data, not a real collection.", ""]
    lines += ["- Session: `%s`" % _id(s.get("session_id")),
              "- Package state: %s" % _code(s.get("package_state")),
              "- Outcome: %s" % _code(s.get("outcome")),
              "- Gate verdict: %s" % _code(s.get("gate_verdict", "NOT_RUN")),
              "- Delivery: %s" % _code(s.get("delivery_state", "NOT_RUN")), "",
              "## Counts", ""]
    for k in ("candidates", "new", "content_update", "unchanged", "pending", "excluded", "to_process"):
        lines.append("- %s: %s" % (k, _int(c.get(k))))
    lines += ["", "## Required source failures", ""] + _failures(s.get("failures"))
    lines += ["", "## Auxiliary source failures", ""] + _failures(s.get("auxiliary_failures"))
    lines += ["", "## Disabled sources", ""]
    ds = s.get("disabled_sources") or []
    lines += ["- `%s`" % _id(d) for d in ds] if ds else ["None."]
    codes = s.get("gate_reason_codes") or []
    lines += ["", "## Gate reason codes", ""] + (["- `%s`" % _check_id(x) for x in codes] if codes else ["None."])
    return redact("\n".join(lines) + "\n")


def render_failure_issue(s):
    """Issue title and body for a failed run (COLLECTION_FAILED, BLOCK, delivery failure)."""
    title = "Run failed: %s (%s)" % (_id(s.get("package")), _code(s.get("outcome") or s.get("gate_verdict") or "FAILED"))
    body = ["## Summary", "",
            "The run did not produce a pull request. No source text is included in this issue.", "",
            render_run_log(s).split("\n", 1)[1].lstrip("\n"), "",
            "## Next step", "",
            "A maintainer reviews the codes above. HTTP 403 and 429 are not retried or worked around; "
            "they are re-evaluation triggers for the source."]
    return redact(title), redact("\n".join(body) + "\n")
