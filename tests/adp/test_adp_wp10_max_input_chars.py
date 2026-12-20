"""kiro-run --max-input-chars (WP10 Step 2): passed through to the bundle builder, range checked, default unchanged. Fakes only, no network."""
import json

import pytest
from adp import cli
from adp import kiro_cli as KC
from adp import agentic as AG
from kiro_flow_fx import World, kiro_run, NOW, DEFN
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

VERSIONS = ("1.4.0", "1.3.0")


def _run(tmp, monkeypatch, value):
    """kiro-run with the fake world; `value` is set on the Namespace (None means the option was not given)."""
    seen = []
    real_prepare = AG.prepare

    def spy(*args, **kw):
        seen.append(kw.get("max_input_chars", "ABSENT"))
        return real_prepare(*args, **kw)

    monkeypatch.setattr(KC.AG, "prepare", spy)
    real_run = KC.run

    def run(a, *args, **kw):
        if value is not None:
            a.max_input_chars = value
        return real_run(a, *args, **kw)

    monkeypatch.setattr(KC, "run", run)
    w = World(tmp, versions=VERSIONS)
    rc, rep, a = kiro_run(tmp, w, w.plan())
    return rc, rep, seen


def test_max_input_chars_is_passed_to_the_bundle_builder(tmp_path, monkeypatch):
    rc, rep, seen = _run(tmp_path, monkeypatch, 45000)
    assert rc == 0 and rep["analyses"]
    assert seen and set(seen) == {45000}


def test_default_leaves_the_bundle_builder_unchanged(tmp_path, monkeypatch):
    rc, rep, seen = _run(tmp_path, monkeypatch, None)
    assert rc == 0 and rep["analyses"]
    assert seen and set(seen) == {None}


def test_the_default_in_the_parser_is_none():
    p = cli.argparse.ArgumentParser()
    cli._kiro_args(p)
    ns = p.parse_args(["--plan", "p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o"])
    assert ns.max_input_chars is None
    ns = p.parse_args(["--plan", "p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o", "--max-input-chars", "30001"])
    assert ns.max_input_chars == 30001


@pytest.mark.parametrize("value", [999, 60001, 0, -5])
def test_out_of_range_value_is_refused_with_exit_code_2(value, capsys):
    rc = cli.main(["kiro-run", "--plan", "p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o", "--manual-run", "--max-input-chars", str(value)])
    assert rc == 2
    assert "--max-input-chars must be between 1000 and %d" % AG.MAX_INPUT_CHARS_CEILING in capsys.readouterr().err


@pytest.mark.parametrize("value", [1000, 60000])
def test_range_bounds_are_accepted_by_the_check(value, capsys):
    rc = cli.main(["kiro-run", "--plan", "/nonexistent/p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o", "--manual-run", "--max-input-chars", str(value)])
    assert "--max-input-chars must be between" not in capsys.readouterr().err


def test_the_command_line_value_reaches_the_bundle_builder_through_cli_main(tmp_path, monkeypatch):
    """Real cli.main (parser, range check, manual-run rule) up to AG.prepare; only the transport, registry and loader are the fakes."""
    seen = []
    real_prepare = AG.prepare

    def spy(*args, **kw):
        seen.append(kw.get("max_input_chars", "ABSENT"))
        return real_prepare(*args, **kw)

    monkeypatch.setattr(KC.AG, "prepare", spy)
    w = World(tmp_path, versions=VERSIONS)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(w.plan()))
    real_run = KC.run

    def run(a, verify, use_gh=False, gh_max_launches=None):
        return real_run(a, verify, w.reg, NOW, w.client, w.loader)

    monkeypatch.setattr(KC, "run", run)
    out = tmp_path / "out"
    with w.scope():
        rc = cli.main(["kiro-run", "--plan", str(plan_path), "--state-root", str(tmp_path / "kiro-state"), "--scheduled-definition", DEFN,
                       "--out", str(out), "--mode", "DRY_RUN", "--manual-run", "--max-input-chars", "45000"])
    assert rc == 0
    assert seen and set(seen) == {45000}


def test_a_scheduled_run_may_not_pass_the_option(capsys):
    rc = cli.main(["kiro-run", "--plan", "p", "--state-root", "kiro-state", "--scheduled-definition", DEFN, "--out", "o", "--request-budget", "40", "--max-input-chars", "45000"])
    assert rc == 2
    assert "--max-input-chars needs --manual-run" in capsys.readouterr().err
