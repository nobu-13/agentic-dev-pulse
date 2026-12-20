"""Synthetic fixture variants for the release_status scenarios (WP7.2 completion, Track E). Every variant is a copy of the e2e fixture
below tmp_path; the shared fixture itself is never edited by a test. No network, no model.

The shared fixture states `Release status: stable.` in every entry, so the real collection level gate reaches PASS. A variant changes
the source text only (never a gate, a verdict or a result), so every verdict below comes from the unchanged AI-DLC Quality Gate."""
import re
import shutil
from pathlib import Path

from test_adp_wp71_e2e import FX

STATEMENT = " Release status: stable."


def copy_fx(tmp_path):
    d = Path(tmp_path) / "fx"
    d.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(FX, d)
    return d


def rewrite(d, fn, variant="base"):
    """Apply fn(text) -> text to the three source bodies of one body variant."""
    for f in sorted((Path(d) / "bodies" / variant).iterdir()):
        f.write_text(fn(f.read_text(encoding="utf-8")), encoding="utf-8")


def review_fx(tmp_path):
    """No release status statement in any source: release_status stays unknown, the gate verdict is REVIEW."""
    d = copy_fx(tmp_path)
    for v in ("base", "updated", "added"):
        rewrite(d, lambda t: t.replace(STATEMENT, ""), v)
    return d


def only_in_entry(d, title_part, replacement, variant="base"):
    """Replace the release status sentence of the entry whose title contains `title_part` (all three copies)."""
    def fn(t):
        parts = re.split(r"(?=<item>|<entry>|<article)", t)
        return "".join(p.replace(STATEMENT, replacement) if title_part in p else p for p in parts)
    rewrite(d, fn, variant)
