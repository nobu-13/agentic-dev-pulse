import pytest


@pytest.fixture(autouse=True)
def _isolate_github_actions_env(monkeypatch):
    """Tests must not depend on the runner's ref. The main-context guard reads GITHUB_ACTIONS/GITHUB_REF,
    so on a PR or feature-branch CI run `merge_context="main"` would be (correctly) refused.
    Tests that exercise the guard pass an explicit env dict or set these variables themselves."""
    for name in ("GITHUB_ACTIONS", "GITHUB_REF", "GITHUB_EVENT_NAME", "GITHUB_BASE_REF", "GITHUB_HEAD_REF"):
        monkeypatch.delenv(name, raising=False)
