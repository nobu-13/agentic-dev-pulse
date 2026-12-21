"""WP-OPS-05.3 trust boundary: synthetic fixtures only (tmp git repos, a tmp gitconfig, fake runners, host
gw.example.invalid). No real network, no real gateway value, no remote write."""
import copy
import json
import os
import subprocess

import pytest

from adp import cli, delivery as D, scheduled as SC, trust as T

SLUG = "nobu-13/agentic-dev-pulse"
GH = "https://github.com/%s.git" % SLUG
HOST = "gw.example.invalid"
DEFINITION = {"repository": {"tracker": SLUG, "upstream": "awslabs/aidlc-workflows", "clone": "git clone %s" % GH}}


def _git(cwd, *args, env=None):
    r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, env=env)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def gitenv(tmp_path, monkeypatch):
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\tname = t\n\temail = t@example.invalid\n[init]\n\tdefaultBranch = main\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv(T.WRITE_ENV, raising=False)
    return cfg


def _rewrite(cfg, base, original="https://github.com/", push=False):
    with open(cfg, "a") as f:
        f.write('[url "%s"]\n\t%s = %s\n' % (base, "pushInsteadOf" if push else "insteadOf", original))


@pytest.fixture
def clone(tmp_path, gitenv):
    d = tmp_path / "clone"
    d.mkdir()
    _git(d, "init", "-q")
    _git(d, "remote", "add", "origin", GH)
    (d / "f.txt").write_text("x\n")
    _git(d, "add", "f.txt")
    _git(d, "commit", "-q", "-m", "c")
    return d


def head(d):
    return _git(d, "rev-parse", "HEAD")


def gw_profile(tmp_path, d, **over):
    p = {"schema": T.PROFILE_SCHEMA, "profile_id": "gw-test", "state": "APPROVED", "human_approved": True,
         "approval_ref": "synthetic-approval-1", "scheme": "https", "host_sha256": T.host_hash(HOST), "port": 443,
         "repo_path_prefix": "/git", "repository": SLUG, "repo_numeric_id": T.TRACKER_REPO_ID,
         "pinned_commit": head(d)}
    p.update(over)
    p = {k: v for k, v in p.items() if v is not ...}
    path = tmp_path / "profiles" / "gw.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(p))
    return str(path)


def gateway(tmp_path, gitenv, d, **over):
    _rewrite(gitenv, "https://%s/git/" % HOST)
    return gw_profile(tmp_path, d, **over)


def ok_id():
    return T.TRACKER_REPO_ID


def read(d, **kw):
    kw.setdefault("fetch_id_fn", ok_id)
    return T.evaluate_read_gate(DEFINITION, SLUG, str(d), **kw)


# ---------------------------------------------------------------- read gate: canonical and gateway
def test_canonical_github_passes_and_write_gate_stays_blocked(clone):
    r = read(clone, repo_id_pin=T.TRACKER_REPO_ID, pinned_commit=head(clone))
    assert r["trust_state"] == "CANONICAL_GITHUB" and r["verdict"] == "PASS_CANONICAL"
    assert r["write_gate"] == "BLOCKED" and "does not prove" in r["note"]


def test_canonical_needs_id_pin(clone):
    r = read(clone)
    assert r["verdict"] == "FAIL_IDENTITY_MISMATCH" and r["id_state"] == "ID_PIN_UNSET"


def test_approved_gateway_is_pass_unattested_not_pass(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    assert SC.verify_actual_origin(DEFINITION, SLUG, None, str(clone))  # canonical check still fails
    r = read(clone, profile_path=prof)
    assert r["trust_state"] == "UNATTESTED_GATEWAY_APPROVED" and r["verdict"] == "PASS_UNATTESTED"
    assert r["verdict"] != "PASS" and r["write_gate"] == "BLOCKED" and r["human_approved_profile"] is True
    assert T.evaluate_write_gate(r, {k: True for k in T.WRITE_CONDITION_KEYS}) == "BLOCKED"


def test_gateway_without_profile_is_unknown(tmp_path, gitenv, clone):
    gateway(tmp_path, gitenv, clone)
    r = read(clone)
    assert r["trust_state"] == "UNKNOWN_GATEWAY" and r["verdict"] == "FAIL_UNKNOWN_GATEWAY"


def test_gateway_with_other_host_profile_is_unknown(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone, host_sha256=T.host_hash("other.example.invalid"))
    assert read(clone, profile_path=prof)["trust_state"] == "UNKNOWN_GATEWAY"


def test_profile_missing_file(tmp_path, gitenv, clone):
    gateway(tmp_path, gitenv, clone)
    assert read(clone, profile_path=str(tmp_path / "nope.json"))["trust_state"] == "UNKNOWN_GATEWAY"


def test_profile_inside_clone_and_symlink_into_clone(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    inside = clone / "profile.json"
    inside.write_bytes(open(prof, "rb").read())
    r = read(clone, profile_path=str(inside))
    assert r["trust_state"] == "UNKNOWN_GATEWAY" and "PROFILE_INSIDE_CLONE" in r["reasons"]
    link = tmp_path / "profiles" / "link.json"
    os.symlink(str(inside), str(link))
    assert "PROFILE_INSIDE_CLONE" in read(clone, profile_path=str(link))["reasons"]


@pytest.mark.parametrize("over,code", [
    ({"human_approved": "true"}, "PROFILE_NOT_HUMAN_APPROVED"),
    ({"human_approved": False}, "PROFILE_NOT_HUMAN_APPROVED"),
    ({"approval_ref": "  "}, "PROFILE_NO_APPROVAL_REF"),
    ({"state": "PENDING"}, "PROFILE_NOT_APPROVED"),
    ({"state": "ATTESTED_GATEWAY"}, "ATTESTATION_NOT_AVAILABLE"),
    ({"schema": "ATTESTED_GATEWAY"}, "ATTESTATION_NOT_AVAILABLE"),
    ({"extra": 1}, "PROFILE_UNKNOWN_KEY"),
    ({"port": "443"}, "PROFILE_BAD_PORT"),
    ({"port": True}, "PROFILE_BAD_PORT"),
    ({"scheme": "http"}, "PROFILE_BAD_SCHEME"),
    ({"repository": "other/repo"}, "PROFILE_BAD_REPOSITORY"),
    ({"repo_numeric_id": 1}, "PROFILE_BAD_REPO_ID"),
    ({"pinned_commit": "abc"}, "PROFILE_BAD_COMMIT"),
    ({"schema": "adp-gateway-profile/v0"}, "PROFILE_BAD_SCHEMA"),
    ({"approval_ref": ...}, "PROFILE_MISSING_KEY"),
])
def test_invalid_profiles_fail_closed(tmp_path, gitenv, clone, over, code):
    prof = gateway(tmp_path, gitenv, clone, **over)
    r = read(clone, profile_path=prof)
    assert r["trust_state"] == "UNKNOWN_GATEWAY" and code in r["reasons"]


def test_profile_tampered_or_not_json(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    open(prof, "w").write("{not json")
    assert "PROFILE_UNREADABLE" in read(clone, profile_path=prof)["reasons"]
    open(prof, "w").write("[]")
    assert read(clone, profile_path=prof)["trust_state"] == "UNKNOWN_GATEWAY"


def test_attested_gateway_is_never_returned(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    states = {read(clone, profile_path=prof)["trust_state"], read(clone)["trust_state"],
              read(clone, profile_path=prof, delivery_mode="EXECUTE")["trust_state"]}
    assert "ATTESTED_GATEWAY" not in states


# ---------------------------------------------------------------- repository identity
@pytest.mark.parametrize("fetch,pin,state", [
    (lambda: 5, 5, "ID_MATCH"), (lambda: 6, 5, "ID_MISMATCH"), (lambda: None, 5, "ID_MISSING"),
    (lambda: "5", 5, "ID_MISSING"), (lambda: 5, None, "ID_PIN_UNSET"), (lambda: 5, True, "ID_PIN_UNSET")])
def test_identity_states(fetch, pin, state):
    assert T.repo_identity_state(fetch, pin) == state


def test_identity_fetch_failure():
    def boom():
        raise RuntimeError("x")
    assert T.repo_identity_state(boom, 5) == "ID_FETCH_FAILED"


def test_gateway_redirect_to_other_repository_is_identity_mismatch(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    r = read(clone, profile_path=prof, fetch_id_fn=lambda: 999)
    assert r["trust_state"] == "IDENTITY_MISMATCH" and r["verdict"] == "FAIL_IDENTITY_MISMATCH"


def test_gateway_id_fetch_failure_is_endpoint_unreadable(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)

    def boom():
        raise RuntimeError("x")
    assert read(clone, profile_path=prof, fetch_id_fn=boom)["trust_state"] == "ENDPOINT_UNREADABLE"
    assert read(clone, profile_path=prof, fetch_id_fn=lambda: None)["trust_state"] == "IDENTITY_MISMATCH"


# ---------------------------------------------------------------- URL strictness
def _profile_obj():
    return {"host_sha256": T.host_hash(HOST), "port": 443, "repo_path_prefix": "/git"}


@pytest.mark.parametrize("url", [
    "https://%s/git/%s" % (HOST, SLUG), "https://%s/git/%s.git" % (HOST, SLUG), "https://%s:443/git/%s.git" % (HOST, SLUG)])
def test_url_match_accepts_exact_forms(url):
    assert T.url_matches_profile(url, _profile_obj())


@pytest.mark.parametrize("url", [
    "https://user@%s/git/%s.git" % (HOST, SLUG), "https://user:pw@%s/git/%s.git" % (HOST, SLUG),
    "https://%s:8443/git/%s.git" % (HOST, SLUG), "https://GW.EXAMPLE.INVALID/git/%s.git" % SLUG,
    "https://%s/git/%s/" % (HOST, SLUG), "https://%s/git/%s.git/" % (HOST, SLUG),
    "https://%s/git/%%6Eobu-13/agentic-dev-pulse.git" % HOST, "https://%s/git/%s.git?x=1" % (HOST, SLUG),
    "https://%s/git/%s.git#f" % (HOST, SLUG), "https://%s/git/%s.git " % (HOST, SLUG),
    "https://%s/git/x/../%s.git" % (HOST, SLUG), "https://%s/git//%s.git" % (HOST, SLUG),
    "https://%s\\git/%s.git" % (HOST, SLUG), "https://%s/git/%s.gitx" % (HOST, SLUG),
    "https://%s/evil/git/%s.git" % (HOST, SLUG), "https://%s/%s.git" % (HOST, SLUG),
    "https://%s/git/other/%s.git" % (HOST, "repo"), "https://%s/git/%s" % (HOST, "nobu-13/other"),
    "https://%s/git/xnobu-13/agentic-dev-pulse.git" % HOST, "https://x.%s/git/%s.git" % (HOST, SLUG),
    "https://%s" % HOST, "http://%s/git/%s.git" % (HOST, SLUG), "git@%s:%s.git" % (HOST, SLUG),
    "https://xn--gw-test.example.invalid/git/%s.git" % SLUG, None, "https://%s/git/%s\n.git" % (HOST, SLUG)])
def test_url_match_rejects_ambiguous_forms(url):
    assert not T.url_matches_profile(url, _profile_obj())


def test_port_in_profile_must_match(tmp_path, gitenv, clone):
    _rewrite(gitenv, "https://%s:8443/git/" % HOST)
    assert read(clone, profile_path=gw_profile(tmp_path, clone))["trust_state"] == "UNKNOWN_GATEWAY"
    assert read(clone, profile_path=gw_profile(tmp_path, clone, port=8443))["verdict"] == "PASS_UNATTESTED"


def test_push_url_mismatch_blocks(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    _rewrite(gitenv, "https://other.example.invalid/git/", "https://github.com/", push=True)
    r = read(clone, profile_path=prof)
    assert r["trust_state"] == "UNKNOWN_GATEWAY" and "PROFILE_URL_MISMATCH" in r["reasons"]


def test_multiple_push_urls_and_fetch_urls_fail(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    _git(clone, "remote", "set-url", "--add", "--push", "origin", "https://%s/git/%s.git" % (HOST, SLUG))
    _git(clone, "remote", "set-url", "--add", "--push", "origin", "https://%s/git/other/x.git" % HOST)
    assert read(clone, profile_path=prof)["trust_state"] == "UNKNOWN_GATEWAY"
    # several fetch URLs: origin cannot be read as a single URL
    c2 = clone.parent / "clone2"
    c2.mkdir()
    _git(c2, "init", "-q")
    _git(c2, "remote", "add", "origin", GH)
    _git(c2, "config", "--add", "remote.origin.url", GH.replace("agentic-dev-pulse", "x"))
    r = read(c2, profile_path=prof)
    assert r["verdict"] != "PASS_UNATTESTED"


def test_pushinsteadof_to_gateway_without_fetch_rewrite_fails_canonical(tmp_path, gitenv, clone):
    _rewrite(gitenv, "https://%s/git/" % HOST, push=True)
    assert SC.verify_actual_origin(DEFINITION, SLUG, None, str(clone))
    assert read(clone, repo_id_pin=T.TRACKER_REPO_ID)["verdict"] == "FAIL_UNKNOWN_GATEWAY"


def test_origin_unreadable(tmp_path, gitenv):
    d = tmp_path / "noorigin"
    d.mkdir()
    _git(d, "init", "-q")
    assert read(d)["trust_state"] in ("ENDPOINT_UNREADABLE", "UNKNOWN_GATEWAY")
    assert read(d)["verdict"].startswith("FAIL_")


# ---------------------------------------------------------------- code integrity
def test_integrity_pass_and_head_unchanged(clone):
    c = T.check_code_integrity(str(clone), head(clone))
    assert c["ok"] and set(c["checks"]) == {"HEAD_PINNED", "NOT_SHALLOW", "FSCK", "CLEAN_TREE"}
    assert T.check_code_integrity(str(clone), head(clone).upper())["ok"]
    assert T.head_unchanged(c["head"], head(clone)) and not T.head_unchanged(c["head"], "0" * 40)
    assert not T.head_unchanged(None, None)


def test_integrity_pin_mismatch_and_short_pin(clone):
    assert T.check_code_integrity(str(clone), "0" * 40)["checks"]["HEAD_PINNED"] == "FAIL"
    assert T.check_code_integrity(str(clone), head(clone)[:12])["checks"]["HEAD_PINNED"] == "FAIL"
    assert T.check_code_integrity(str(clone), None)["ok"] is False


def test_integrity_dirty_tree_untracked_and_tamper(clone):
    pin = head(clone)
    (clone / "new.txt").write_text("u")
    assert T.check_code_integrity(str(clone), pin)["checks"]["CLEAN_TREE"] == "FAIL"
    os.remove(clone / "new.txt")
    (clone / "f.txt").write_text("tampered\n")
    assert T.check_code_integrity(str(clone), pin)["checks"]["CLEAN_TREE"] == "FAIL"


def test_integrity_local_exclude_is_not_whitelisted(clone):
    pin = head(clone)
    (clone / "secret.txt").write_text("u")
    (clone / ".git" / "info" / "exclude").write_text("secret.txt\n")
    assert T.check_code_integrity(str(clone), pin)["ok"]  # ignored files are not reported by git status
    assert T.check_code_integrity(str(clone), pin)["checks"]["CLEAN_TREE"] == "PASS"


def test_integrity_commit_changes_head(clone):
    pin = head(clone)
    (clone / "g.txt").write_text("g")
    _git(clone, "add", "g.txt")
    _git(clone, "commit", "-q", "-m", "more")
    assert T.check_code_integrity(str(clone), pin)["checks"]["HEAD_PINNED"] == "FAIL"


def test_integrity_shallow_clone(tmp_path, gitenv, clone):
    (clone / "g.txt").write_text("g")
    _git(clone, "add", "g.txt")
    _git(clone, "commit", "-q", "-m", "more")
    sh = tmp_path / "shallow"
    _git(tmp_path, "clone", "-q", "--depth", "1", "file://%s" % clone, str(sh))
    c = T.check_code_integrity(str(sh), head(sh))
    assert c["checks"]["NOT_SHALLOW"] == "FAIL" and not c["ok"]


def test_integrity_fsck_failure_corrupt_object(clone):
    pin = head(clone)
    blob = _git(clone, "rev-parse", "HEAD:f.txt")
    p = clone / ".git" / "objects" / blob[:2] / blob[2:]
    os.chmod(p, 0o644)
    p.write_bytes(b"garbage")
    c = T.check_code_integrity(str(clone), pin)
    assert c["checks"]["FSCK"] == "FAIL" and not c["ok"]


def test_gateway_read_gate_code_integrity_mismatch(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone, pinned_commit="1" * 40)
    r = read(clone, profile_path=prof)
    assert r["trust_state"] == "CODE_INTEGRITY_MISMATCH" and "HEAD_PINNED" in r["reasons"]
    prof = gateway_profile_dirty = gw_profile(tmp_path, clone)
    (clone / "x.txt").write_text("d")
    assert read(clone, profile_path=gateway_profile_dirty)["trust_state"] == "CODE_INTEGRITY_MISMATCH"


def test_canonical_with_pinned_commit_mismatch(clone):
    r = read(clone, repo_id_pin=T.TRACKER_REPO_ID, pinned_commit="2" * 40)
    assert r["verdict"] == "FAIL_CODE_INTEGRITY_MISMATCH"


def test_missing_trust_state_never_allows_write():
    assert T.evaluate_write_gate({}, {k: True for k in T.WRITE_CONDITION_KEYS}) == "BLOCKED"
    assert T.evaluate_write_gate(None, {}) == "BLOCKED"


@pytest.mark.parametrize("mode,env,code", [("EXECUTE", {}, "DELIVERY_MODE_NOT_DRY_RUN"),
                                           ("DRY_RUN", {T.WRITE_ENV: "1"}, "REMOTE_WRITES_ENV_SET")])
def test_gateway_read_gate_blocks_execute_and_write_env(tmp_path, gitenv, clone, mode, env, code):
    prof = gateway(tmp_path, gitenv, clone)
    r = read(clone, profile_path=prof, delivery_mode=mode, env=env)
    assert r["verdict"] == "FAIL_UNKNOWN_GATEWAY" and code in r["reasons"]


# ---------------------------------------------------------------- write gate
def canonical_record():
    return {"trust_state": "CANONICAL_GITHUB", "verdict": "PASS_CANONICAL", "write_gate": "BLOCKED"}


def full_conditions(**over):
    c = {"trusted_human_environment": True, "canonical_fetch_url": True, "canonical_push_urls": True,
         "id_state": "ID_MATCH", "api_endpoint_verification": "VERIFIED", "human_approval_ref": "APPR-1",
         "target_commit": "a" * 40, "file_list": ["data/x.json"], "delivery_mode": "EXECUTE", "writes_env": "1",
         "execute_flag": True, "quality_gate": "PASS", "human_gate_approved": True}
    c.update(over)
    return c


def test_write_gate_all_conditions_met():
    assert set(full_conditions()) == set(T.WRITE_CONDITION_KEYS)
    assert T.evaluate_write_gate(canonical_record(), full_conditions()) == "WRITE_CONDITIONS_MET"
    assert T.evaluate_write_gate(canonical_record(), full_conditions(quality_gate="REVIEW")) == "WRITE_CONDITIONS_MET"


@pytest.mark.parametrize("key", [k for k in T.WRITE_CONDITION_KEYS if k != "api_endpoint_verification"])
def test_write_gate_each_missing_condition_blocks(key):
    c = full_conditions()
    del c[key]
    assert T.evaluate_write_gate(canonical_record(), c) == "BLOCKED"


@pytest.mark.parametrize("key,bad", [
    ("trusted_human_environment", False), ("canonical_fetch_url", False), ("canonical_push_urls", False),
    ("id_state", "ID_MISMATCH"), ("human_approval_ref", ""), ("target_commit", "short"), ("file_list", []),
    ("delivery_mode", "DRY_RUN"), ("writes_env", "0"), ("execute_flag", False), ("quality_gate", "BLOCK"),
    ("human_gate_approved", False), ("api_endpoint_verification", "FAILED")])
def test_write_gate_each_bad_condition_blocks(key, bad):
    assert T.evaluate_write_gate(canonical_record(), full_conditions(**{key: bad})) == "BLOCKED"


def test_write_gate_not_verifiable_is_never_a_pass():
    for v in (None, "NOT_VERIFIABLE"):
        res = T.evaluate_write_gate(canonical_record(), full_conditions(api_endpoint_verification=v))
        assert res == "NOT_VERIFIABLE" and res != "WRITE_CONDITIONS_MET"
    assert T.real_api_endpoint_verification() == "NOT_VERIFIABLE"


@pytest.mark.parametrize("state", [s for s in T.TRUST_STATES if s != "CANONICAL_GITHUB"])
def test_write_gate_blocked_for_every_other_state(state):
    rec = {"trust_state": state, "verdict": "PASS_UNATTESTED"}
    assert T.evaluate_write_gate(rec, full_conditions()) == "BLOCKED"


def test_read_pass_does_not_imply_write_pass(clone):
    r = read(clone, repo_id_pin=T.TRACKER_REPO_ID, pinned_commit=head(clone))
    assert r["verdict"] == "PASS_CANONICAL" and r["write_gate"] == "BLOCKED"
    assert T.evaluate_write_gate(r, {}) == "BLOCKED"


# ---------------------------------------------------------------- GhApiRemote write authorization
class Runner:
    def __init__(self):
        self.calls = []

    def __call__(self, args, input=None):
        self.calls.append(args)
        return 0, b'{"object": {"sha": "%s"}}' % (b"a" * 40), b""


@pytest.mark.parametrize("auth", [None, "BLOCKED", "NOT_VERIFIABLE", {"verdict": "BLOCKED"}, "PASS"])
def test_ghapi_write_refused_without_authorization(auth):
    run = Runner()
    g = D.GhApiRemote("o/r", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization=auth)
    br = "adp/aidlc-x/12345678"
    with pytest.raises(D.DeliveryError) as e:
        g.write_branch(br, {"data/a.json": b"x"})
    assert e.value.code == "WRITE_GATE_NOT_PASSED"
    with pytest.raises(D.DeliveryError):
        g.create_pr(br, "t", "b")
    assert not any("POST" in c or "PUT" in c for c in run.calls)


def test_ghapi_write_allowed_with_met_authorization():
    run = Runner()
    g = D.GhApiRemote("o/r", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization={"verdict": "WRITE_CONDITIONS_MET"})
    g.create_pr("adp/aidlc-x/12345678", "t", "b")
    assert any("POST" in c for c in run.calls)


def test_cli_execute_is_blocked_by_delivery_gate(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.setattr(T, "default_api", lambda path: None)  # REST unreadable: the gate fails closed
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda *a, **k: pytest.fail("remote read before the write gate"))
    monkeypatch.setattr(cli, "load_package", lambda *a: ({}, {}))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: object()))
    code = cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", SLUG, "--execute"])
    assert code == 2 and "DELIVERY_GATE_BLOCKED" in capsys.readouterr().err


def test_cli_execute_blocked_even_with_canonical_origin(tmp_path, monkeypatch, capsys, clone):
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.setattr(T, "default_api", lambda path: None)
    monkeypatch.chdir(clone)
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda *a, **k: pytest.fail("remote read"))
    monkeypatch.setattr(cli, "load_package", lambda *a: ({}, {}))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: object()))
    assert cli._write_authorization(type("A", (), {"package": "aidlc", "repo": SLUG})()) in ("BLOCKED", "NOT_VERIFIABLE")
    assert cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", SLUG, "--execute"]) == 2
    assert "DELIVERY_GATE_BLOCKED" in capsys.readouterr().err


# ---------------------------------------------------------------- provenance
PIN = "b" * 40


def _manifest(tmp_path, state="CANONICAL_GITHUB", paths=("out/a.json",), **kw):
    root = tmp_path / "arts"
    for p in paths:
        f = root / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"content of " + p.encode())
    rec = {"trust_state": state, "verdict": "PASS_CANONICAL" if state == "CANONICAL_GITHUB" else "PASS_UNATTESTED",
           "id_state": "ID_MATCH", "delivery_mode": "DRY_RUN", "write_gate": "BLOCKED"}
    args = dict(run_id="r1", created_at="2026-01-01T00:00:00Z", repository=SLUG, repo_numeric_id=T.TRACKER_REPO_ID,
                pinned_commit=PIN, head_before=PIN, head_after=PIN,
                profile_sha256=None if state == "CANONICAL_GITHUB" else "c" * 64,
                profile_id=None if state == "CANONICAL_GITHUB" else "gw-test")
    args.update(kw)
    arts = {p: (root / p).read_bytes() for p in paths}
    return T.build_provenance_manifest(rec, arts, **args), str(root)


def verify(m, root, **kw):
    return T.verify_provenance_manifest(m, root, kw.get("pin", PIN), kw.get("rid", T.TRACKER_REPO_ID), kw.get("psha"))


def test_provenance_positive_and_deterministic(tmp_path):
    m, root = _manifest(tmp_path)
    assert verify(m, root) == [] and verify(m, root) == []
    m2, _ = _manifest(tmp_path)
    assert m == m2 and m["schema"] == T.PROVENANCE_SCHEMA and "does not prove authenticity" in m["authenticity_note"]
    mu, ru = _manifest(tmp_path, state="UNATTESTED_GATEWAY_APPROVED")
    assert verify(mu, ru, psha="c" * 64) == [] and mu["write_gate"] == "BLOCKED" and mu["profile_id"] == "gw-test"
    assert verify(m, {"out/a.json": b"content of out/a.json"}) == []


def _resign(m):
    m["manifest_sha256"] = T._manifest_hash(m)
    return m


def test_provenance_tamper_cases(tmp_path):
    m, root = _manifest(tmp_path)
    assert verify(m, root, pin="d" * 40) == ["COMMIT_MISMATCH", "HEAD_CHANGED"]
    assert verify(m, root, rid=1) == ["ID_NOT_MATCH"]
    t = copy.deepcopy(m)
    t["run_id"] = "other"
    assert verify(t, root) == ["MANIFEST_HASH_MISMATCH"]
    t = _resign(dict(copy.deepcopy(m), head_after="e" * 40))
    assert "HEAD_CHANGED" in verify(t, root)
    t = _resign(dict(copy.deepcopy(m), id_state="ID_MISMATCH"))
    assert verify(t, root) == ["ID_NOT_MATCH"]
    t = _resign(dict(copy.deepcopy(m), schema="x"))
    assert verify(t, root) == ["BAD_SCHEMA"]
    t = _resign(dict(copy.deepcopy(m), trust_state="UNKNOWN_GATEWAY"))
    assert "BAD_TRUST_STATE" in verify(t, root)
    t = _resign(dict(copy.deepcopy(m), trust_state="ATTESTED_GATEWAY"))
    assert "ATTESTED_NOT_AVAILABLE" in verify(t, root)
    t = _resign(dict(copy.deepcopy(m), extra=1))
    assert verify(t, root) == ["UNKNOWN_FIELD"]
    t = copy.deepcopy(m)
    del t["run_id"]
    assert "MISSING_FIELD" in verify(t, root)
    assert verify("nope", root) == ["BAD_SCHEMA"] and verify({}, root)


def test_provenance_artifact_problems(tmp_path):
    m, root = _manifest(tmp_path)
    open(os.path.join(root, "out", "a.json"), "wb").write(b"changed")
    assert verify(m, root) == ["ARTIFACT_HASH_MISMATCH"]
    os.remove(os.path.join(root, "out", "a.json"))
    assert verify(m, root) == ["ARTIFACT_MISSING"]
    t = _resign(dict(copy.deepcopy(m), artifacts=[{"path": "../x", "sha256": "0" * 64}]))
    assert verify(t, root) == ["ARTIFACT_MISSING"]


def test_provenance_unattested_state_checks(tmp_path):
    m, root = _manifest(tmp_path, state="UNATTESTED_GATEWAY_APPROVED")
    assert verify(m, root, psha="f" * 64) == ["PROFILE_MISMATCH"]
    t = _resign(dict(copy.deepcopy(m), write_gate="WRITE_CONDITIONS_MET"))
    assert verify(t, root) == ["WRITE_GATE_NOT_BLOCKED"]
    t = _resign(dict(copy.deepcopy(m), profile_sha256=None))
    assert verify(t, root) == ["PROFILE_MISMATCH"]


@pytest.mark.parametrize("path", ["data/updates/x/data.json", "docs/evidence/a.json", "docs/approvals/r.json", "evidence/runs/a.json"])
def test_provenance_unattested_in_trusted_path(tmp_path, path):
    m, root = _manifest(tmp_path, state="UNATTESTED_GATEWAY_APPROVED", paths=(path,))
    assert verify(m, root) == ["UNATTESTED_IN_TRUSTED_PATH"]
    c, croot = _manifest(tmp_path, paths=(path,))
    assert verify(c, croot) == []


def test_cli_trust_provenance_verify(tmp_path, capsys):
    m, root = _manifest(tmp_path)
    mp = tmp_path / "trust-provenance.json"
    mp.write_text(json.dumps(m))
    args = ["trust-provenance-verify", "--manifest", str(mp), "--artifact-root", root, "--pinned-commit", PIN,
            "--repo-id-pin", str(T.TRACKER_REPO_ID)]
    assert cli.main(args) == 0 and "PASSED" in capsys.readouterr().out
    m["run_id"] = "x"
    mp.write_text(json.dumps(m))
    assert cli.main(args) == 2 and "MANIFEST_HASH_MISMATCH" in capsys.readouterr().out
    assert cli.main(args[:2] + [str(tmp_path / "missing.json")] + args[3:]) == 2


# ---------------------------------------------------------------- CLI trust-check, regressions
def _definition_file(tmp_path):
    p = tmp_path / "def.json"
    p.write_text(json.dumps(DEFINITION))
    return str(p)


def test_cli_trust_check_gateway_profile_and_out(tmp_path, gitenv, clone, capsys, monkeypatch):
    prof = gateway(tmp_path, gitenv, clone)
    monkeypatch.setattr(T, "default_fetch_id", lambda slug, client=None: ok_id)
    out = tmp_path / "rec.json"
    code = cli.main(["trust-check", "--definition", _definition_file(tmp_path), "--repo", SLUG, "--repo-dir", str(clone),
                     "--profile", prof, "--out", str(out)])
    text = capsys.readouterr().out
    assert code == 0 and "verdict=PASS_UNATTESTED" in text and "write_gate=BLOCKED" in text and HOST not in text
    assert json.loads(out.read_text())["trust_state"] == "UNATTESTED_GATEWAY_APPROVED"


def _sha(path):
    import hashlib
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def test_gateway_profile_sha256_binding_and_cli_pins(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    r = read(clone, profile_path=prof, profile_sha256=_sha(prof))
    assert r["verdict"] == "PASS_UNATTESTED" and r["profile_sha256"] == _sha(prof)
    assert read(clone, profile_path=prof)["profile_sha256"] == _sha(prof)  # recorded even when not asserted
    r = read(clone, profile_path=prof, profile_sha256="c" * 64)
    assert r["verdict"] == "FAIL_UNKNOWN_GATEWAY" and r["reasons"] == ["PROFILE_SHA256_MISMATCH"]
    r = read(clone, profile_path=prof, pinned_commit="d" * 40)
    assert r["verdict"] == "FAIL_CODE_INTEGRITY_MISMATCH" and r["reasons"] == ["PINNED_COMMIT_MISMATCH"]
    r = read(clone, profile_path=prof, pinned_commit=head(clone), repo_id_pin=1)
    assert r["verdict"] == "FAIL_IDENTITY_MISMATCH" and r["reasons"] == ["REPO_ID_PIN_MISMATCH"]
    r = read(clone, profile_path=prof, pinned_commit=head(clone), repo_id_pin=T.TRACKER_REPO_ID, profile_sha256=_sha(prof))
    assert r["verdict"] == "PASS_UNATTESTED"


def test_cli_trust_check_profile_sha256_mismatch_exits_2(tmp_path, gitenv, clone, capsys, monkeypatch):
    prof = gateway(tmp_path, gitenv, clone)
    monkeypatch.setattr(T, "default_fetch_id", lambda slug, client=None: ok_id)
    base = ["trust-check", "--definition", _definition_file(tmp_path), "--repo", SLUG, "--repo-dir", str(clone), "--profile", prof]
    assert cli.main(base + ["--profile-sha256", "c" * 64]) == 2
    assert "PROFILE_SHA256_MISMATCH" in capsys.readouterr().out
    assert cli.main(base + ["--profile-sha256", _sha(prof), "--pinned-commit", head(clone)]) == 0


def test_cli_trust_check_without_profile_on_gateway_exits_2(tmp_path, gitenv, clone, capsys):
    gateway(tmp_path, gitenv, clone)
    code = cli.main(["trust-check", "--definition", _definition_file(tmp_path), "--repo", SLUG, "--repo-dir", str(clone)])
    text = capsys.readouterr().out
    assert code == 2 and "FAIL_UNKNOWN_GATEWAY" in text and "write_gate=BLOCKED" in text and HOST not in text


def test_cli_trust_check_bad_definition(tmp_path, capsys):
    assert cli.main(["trust-check", "--definition", str(tmp_path / "x.json"), "--repo", SLUG]) == 2


def test_scheduled_check_stays_failed_with_gateway_even_with_valid_profile(tmp_path, gitenv, clone, capsys):
    gateway(tmp_path, gitenv, clone)
    code = cli.main(["scheduled-check", "--definition", _definition_file(tmp_path), "--repo", SLUG, "--repo-dir", str(clone)])
    cap = capsys.readouterr()
    assert code == 2 and "FAILED" in cap.out and SC.FAILURE_CODE in cap.err and HOST not in cap.err + cap.out


def test_scheduled_origin_regex_is_unchanged():
    assert SC.origin_slug("https://%s/git/%s.git" % (HOST, SLUG)) is None
    assert SC.origin_slug(GH) == SLUG


# ---------------------------------------------------------------- contract documents (synthetic)
RO_TEXT = " READ_ONLY_POLICY is not a platform permission"


def _contract_root(tmp_path, steps=("a", "b"), prompt="DRY_RUN" + RO_TEXT, extra=""):
    base = tmp_path / "croot" / "docs" / "ops" / "scheduled-tasks"
    base.mkdir(parents=True)
    (base / "run-prompt.md").write_text(prompt)
    for n in ("aidlc.json", "kiro.json"):
        (base / n).write_text(json.dumps({"note": "DRY_RUN" + RO_TEXT + extra, "steps": [{"id": s} for s in steps]}))
    return str(tmp_path / "croot")


def test_contract_documents_consistent(tmp_path):
    assert T.check_contract_documents(_contract_root(tmp_path)) == []


def test_contract_documents_problems(tmp_path):
    assert any("FAILURE_ISSUE" in p for p in T.check_contract_documents(_contract_root(tmp_path, extra=" open a failure Issue")))
    assert any("NO_DRY_RUN" in p for p in T.check_contract_documents(_contract_root(tmp_path / "b", prompt="x" + RO_TEXT)))
    assert T.check_contract_documents(str(tmp_path / "empty"))


# ---------------------------------------------------------------- no real gateway value in src
def test_src_has_no_gateway_registration_or_internal_host():
    src = os.path.join(os.path.dirname(__file__), "..", "..", "src", "adp")
    text = "".join(open(os.path.join(src, f), encoding="utf-8").read() for f in os.listdir(src) if f.endswith(".py"))
    assert "example.invalid" not in text
    assert "profiles/" not in text and "adp-gateway-profile" in text


def test_profile_fixtures_only_under_tmp(tmp_path, gitenv, clone):
    prof = gateway(tmp_path, gitenv, clone)
    assert os.path.realpath(prof).startswith(os.path.realpath(str(tmp_path)))


# ---------------------------------------------------------------- review v1 regressions
def test_canonical_without_pin_is_not_a_pass(clone):
    r = read(clone, repo_id_pin=T.TRACKER_REPO_ID)
    assert r["verdict"] == "FAIL_CODE_INTEGRITY_MISMATCH" and r["reasons"] == ["PIN_UNSET"] and r["integrity"] is None


def test_cli_trust_check_canonical_without_pin_exits_2(tmp_path, clone, capsys, monkeypatch):
    monkeypatch.setattr(T, "default_fetch_id", lambda slug, client=None: ok_id)
    args = ["trust-check", "--definition", _definition_file(tmp_path), "--repo", SLUG, "--repo-dir", str(clone),
            "--repo-id-pin", str(T.TRACKER_REPO_ID)]
    assert cli.main(args) == 2 and "PIN_UNSET" in capsys.readouterr().out
    assert cli.main(args + ["--pinned-commit", head(clone)]) == 0


@pytest.mark.parametrize("path", ["./data/updates/x.json", "data//x.json", "Data/updates/x.json", "docs/./evidence/a.json",
                                  "DOCS/Approvals/r.json", "./evidence/runs/a.json", "a/../data/x.json", "data\\x.json"])
def test_provenance_trusted_path_spellings(tmp_path, path):
    m, _ = _manifest(tmp_path, state="UNATTESTED_GATEWAY_APPROVED", paths=("out/a.json",))
    t = _resign(dict(copy.deepcopy(m), artifacts=[{"path": path, "sha256": T.sha256_hex(b"z")}]))
    assert "UNATTESTED_IN_TRUSTED_PATH" in verify(t, {path: b"z"})
    assert T._in_trusted_dir(path)


def test_provenance_untrusted_path_is_not_flagged():
    assert not T._in_trusted_dir("out/data/a.json") and not T._in_trusted_dir("database/a.json")


def test_provenance_read_verdict_and_delivery_mode_are_validated(tmp_path):
    m, root = _manifest(tmp_path, state="UNATTESTED_GATEWAY_APPROVED")
    t = _resign(dict(copy.deepcopy(m), read_verdict="PASS"))
    assert verify(t, root) == ["BAD_READ_VERDICT"]
    t = _resign(dict(copy.deepcopy(m), read_verdict="PASS_CANONICAL"))
    assert verify(t, root) == ["BAD_READ_VERDICT"]
    t = _resign(dict(copy.deepcopy(m), delivery_mode="EXECUTE"))
    assert verify(t, root) == ["BAD_DELIVERY_MODE"]
    c, croot = _manifest(tmp_path)
    assert verify(_resign(dict(copy.deepcopy(c), read_verdict="PASS")), croot) == ["BAD_READ_VERDICT"]
    assert verify(_resign(dict(copy.deepcopy(c), delivery_mode="x")), croot) == ["BAD_DELIVERY_MODE"]


def test_provenance_canonical_write_gate_cannot_be_open(tmp_path):
    c, root = _manifest(tmp_path)
    assert verify(_resign(dict(copy.deepcopy(c), write_gate="WRITE_CONDITIONS_MET")), root) == ["WRITE_GATE_NOT_BLOCKED"]
    assert verify(_resign(dict(copy.deepcopy(c), write_gate="NOT_VERIFIABLE")), root) == []
    rec = {"trust_state": "CANONICAL_GITHUB", "verdict": "PASS_CANONICAL", "write_gate": "WRITE_CONDITIONS_MET"}
    built = T.build_provenance_manifest(rec, {}, "r", "t", SLUG, T.TRACKER_REPO_ID, PIN, PIN, PIN)
    assert built["write_gate"] == "BLOCKED"


def test_cli_provenance_verify_prints_authenticity_limit(tmp_path, capsys):
    m, root = _manifest(tmp_path)
    mp = tmp_path / "trust-provenance.json"
    mp.write_text(json.dumps(m))
    assert cli.main(["trust-provenance-verify", "--manifest", str(mp), "--artifact-root", root, "--pinned-commit", PIN,
                     "--repo-id-pin", str(T.TRACKER_REPO_ID)]) == 0
    assert "not independent proof" in capsys.readouterr().out


def test_write_authorization_is_blocked_not_not_verifiable(tmp_path, monkeypatch):
    import types
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.setattr(SC, "verify_actual_origin", lambda *a, **k: [])
    assert cli._write_authorization(types.SimpleNamespace(package="aidlc", repo=SLUG)) == "BLOCKED"
    assert "always BLOCKED" in cli._write_authorization.__doc__


@pytest.mark.parametrize("text", ["open an Issue for it", "create an Issue", "run gh issue create", "POST repos/o/r/issues"])
def test_contract_check_catches_issue_instructions(tmp_path, text):
    import shutil
    root = tmp_path / "root"
    shutil.copytree(os.path.join(os.path.dirname(__file__), "..", "..", "docs", "ops", "scheduled-tasks"),
                    root / "docs" / "ops" / "scheduled-tasks")
    assert T.check_contract_documents(str(root)) == []
    p = root / "docs" / "ops" / "scheduled-tasks" / "run-prompt.md"
    p.write_text(p.read_text() + "\n" + text + "\n")
    assert T.check_contract_documents(str(root)) == ["CONTRACT_FAILURE_ISSUE:run-prompt.md"]
