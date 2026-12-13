"""Helpers for the Phase 1.1 recovery r7 candidate edits (text edits, new claims with verified references, quick summary edits).

The pinned CHANGELOG of a reference (approved source, commit pinned) is fetched read-only from raw.githubusercontent.com and checked against
the blob sha recorded in the record before any line is used. Nothing is written into the repository except by the caller.
"""
import copy
import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from adp import pinning as PIN  # noqa: E402

EV = ROOT / "docs" / "evidence" / "phase-1.1"
BASES = [EV / "content-quality-hardening" / "candidates", EV / "content-quality-hardening-r6" / "candidates-r6"]
CACHE = Path("/projects/sandbox/.scratch/clcache")


def base_path(uid):
    """The latest candidate before r7 (r6 overlay wins over the r1 candidate)."""
    for b in reversed(BASES):
        p = b / uid / "record.candidate.json"
        if p.exists():
            return p
    raise FileNotFoundError(uid)


def pinned_lines(commit, path="CHANGELOG.md", repo="awslabs/aidlc-workflows"):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / ("%s_%s" % (commit, path.replace("/", "_")))
    if not f.exists():
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (repo, commit, path)
        with urllib.request.urlopen(url, timeout=60) as r:  # approved source at a pinned commit, read only
            f.write_bytes(r.read())
    return f.read_bytes()


class Rec:
    def __init__(self, uid):
        self.uid = uid
        self.data = json.loads(base_path(uid).read_text(encoding="utf-8"))
        self.base = copy.deepcopy(self.data)
        self.log = []

    # -- lookup
    def claim(self, cid):
        for c in self.data["claims"]:
            if c["claim_id"] == cid:
                return c
        raise KeyError("%s: no claim %s" % (self.uid, cid))

    @property
    def analysis(self):
        return self.data["source_metadata"]["analysis"]

    def _note(self, field, old, new):
        self.log.append({"update_id": self.uid, "field": field, "old": old, "new": new})

    # -- text edits (an exact, unique old string is required, so a stale edit fails loudly)
    def replace(self, cid, lang, old, new):
        c = self.claim(cid)
        t = c["text"][lang]
        if t.count(old) != 1:
            raise SystemExit("%s %s text.%s: %r occurs %d times" % (self.uid, cid, lang, old[:60], t.count(old)))
        c["text"][lang] = t.replace(old, new)
        self._note("claims.%s.text.%s" % (cid, lang), t, c["text"][lang])

    def set_text(self, cid, lang, new):
        c = self.claim(cid)
        old = c["text"][lang]
        c["text"][lang] = new
        self._note("claims.%s.text.%s" % (cid, lang), old, new)

    def prefix(self, cid, en, ja):
        for lang, p in (("en", en), ("ja", ja)):
            c = self.claim(cid)
            self.set_text(cid, lang, p + c["text"][lang])

    def set_scope(self, cid, scope):
        c = self.claim(cid)
        self._note("claims.%s.scope" % cid, c.get("scope"), scope)
        if scope is None:
            c.pop("scope", None)
        else:
            c["scope"] = scope

    def set_kind(self, cid, kind):
        c = self.claim(cid)
        self._note("claims.%s.kind" % cid, c["kind"], kind)
        c["kind"] = kind

    def set_refs(self, cid, refs):
        c = self.claim(cid)
        self._note("claims.%s.evidence_refs" % cid, c["evidence_refs"], refs)
        c["evidence_refs"] = refs

    def summary(self, lang, old, new):
        t = self.data["summary"][lang]
        if t.count(old) != 1:
            raise SystemExit("%s summary.%s: %r occurs %d times" % (self.uid, lang, old[:60], t.count(old)))
        self.data["summary"][lang] = t.replace(old, new)
        self._note("summary.%s" % lang, t, self.data["summary"][lang])

    def set_summary(self, lang, new):
        old = self.data["summary"][lang]
        self.data["summary"][lang] = new
        self._note("summary.%s" % lang, old, new)

    # -- structure
    def add_claim(self, section, cid, kind, scope, refs, en, ja):
        if any(c["claim_id"] == cid for c in self.data["claims"]):
            raise SystemExit("%s: claim %s exists" % (self.uid, cid))
        c = {"claim_id": cid, "evidence_refs": list(refs), "kind": kind, "text": {"en": en, "ja": ja}}
        if scope is not None:
            c["scope"] = scope
        self.data["claims"].append(c)
        self.analysis["sections"].setdefault(section, []).append(cid)
        self._note("claims.%s" % cid, None, c)
        return c

    def move_claim(self, cid, from_section, to_section):
        secs = self.analysis["sections"]
        secs[from_section].remove(cid)
        secs.setdefault(to_section, []).append(cid)
        self._note("sections.%s" % cid, from_section, to_section)

    def rename_claim(self, old, new):
        if any(c["claim_id"] == new for c in self.data["claims"]):
            raise SystemExit("%s: claim %s exists" % (self.uid, new))
        self.claim(old)["claim_id"] = new
        for sec in self.analysis["sections"].values():
            sec[:] = [new if x == old else x for x in sec]
        for q in self.analysis["quick_summary"]:
            q["claim_ids"] = [new if x == old else x for x in q["claim_ids"]]
        self._note("claim_id", old, new)

    def remove_claim(self, cid):
        self.claim(cid)
        self.data["claims"] = [c for c in self.data["claims"] if c["claim_id"] != cid]
        for sec in self.analysis["sections"].values():
            sec[:] = [x for x in sec if x != cid]
        for q in self.analysis["quick_summary"]:
            q["claim_ids"] = [x for x in q["claim_ids"] if x != cid]
            if not q["claim_ids"]:
                raise SystemExit("%s: quick summary item would lose all claims by removing %s" % (self.uid, cid))
        self._note("claims.%s" % cid, "removed", None)

    def add_ref(self, ref):
        if any(e["ref_id"] == ref["ref_id"] for e in self.data["evidence_references"]):
            raise SystemExit("%s: ref %s exists" % (self.uid, ref["ref_id"]))
        self.data["evidence_references"].append(ref)
        self._note("evidence_references.%s" % ref["ref_id"], None, ref)

    def link_ref(self, ref_id, start, end=None):
        """A LINK reference to CHANGELOG lines start..end of the commit that this record already pins. The hash is computed from the fetched file."""
        end = end or start
        tmpl = next(e for e in self.data["evidence_references"] if e.get("path") == "CHANGELOG.md" and e.get("source_kind") == "GIT_FILE")
        raw = pinned_lines(tmpl["source_commit_sha"])
        if PIN.git_blob_sha(raw) != tmpl["blob_sha"]:
            raise SystemExit("%s: pinned CHANGELOG blob mismatch" % self.uid)
        lines = raw.decode("utf-8").split("\n")
        ref = {k: tmpl[k] for k in ("blob_sha", "path", "repo", "source_commit_sha", "source_content_sha256", "source_id", "source_kind", "source_label", "update_id")}
        ref.update({"aws_terms": [], "condition_words": [], "line_start": start, "line_end": end, "locator": "CHANGELOG.md:L%d-L%d" % (start, end),
                    "range_sha256": PIN.range_sha256(lines[start - 1:end]), "ref_id": ref_id, "reference_type": "LINK", "unit_ids": [],
                    "url": PIN.permalink(tmpl["repo"], tmpl["source_commit_sha"], "CHANGELOG.md", start, end)})
        self.add_ref(ref)
        return lines[start - 1:end]

    def line(self, n):
        tmpl = next(e for e in self.data["evidence_references"] if e.get("path") == "CHANGELOG.md" and e.get("source_kind") == "GIT_FILE")
        return pinned_lines(tmpl["source_commit_sha"]).decode("utf-8").split("\n")[n - 1]

    # -- quick summary
    def qs_item(self, en_contains):
        hits = [q for q in self.analysis["quick_summary"] if en_contains in q["text"]["en"]]
        if len(hits) != 1:
            raise SystemExit("%s quick_summary %r matches %d items" % (self.uid, en_contains, len(hits)))
        return hits[0]

    def qs_set(self, en_contains, en=None, ja=None, action=None, claim_ids=None, kind=None):
        q = self.qs_item(en_contains)
        idx = self.analysis["quick_summary"].index(q)
        for k, v in (("en", en), ("ja", ja)):
            if v is not None:
                self._note("quick_summary.%d.text.%s" % (idx, k), q["text"][k], v)
                q["text"][k] = v
        if action is not None:
            self._note("quick_summary.%d.action_needed" % idx, q["action_needed"], action)
            q["action_needed"] = action
        if claim_ids is not None:
            self._note("quick_summary.%d.claim_ids" % idx, q["claim_ids"], claim_ids)
            q["claim_ids"] = claim_ids
        if kind is not None:
            self._note("quick_summary.%d.kind" % idx, q["kind"], kind)
            q["kind"] = kind

    def qs_add(self, en, ja, claim_ids, action, kind="FACT"):
        q = {"action_needed": action, "claim_ids": claim_ids, "kind": kind, "text": {"en": en, "ja": ja}}
        self.analysis["quick_summary"].append(q)
        self._note("quick_summary.%d" % (len(self.analysis["quick_summary"]) - 1), None, q)

    def changed(self):
        return self.data != self.base

    def write(self, outdir):
        d = Path(outdir) / self.uid
        d.mkdir(parents=True, exist_ok=True)
        (d / "record.candidate.json").write_text(json.dumps(self.data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        (d / "diff-vs-prior.json").write_text(json.dumps(self.log, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
