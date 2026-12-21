"""Multi-package compatibility: kiro.dev identity (.md), versionless duplicate check, Kiro product overview data."""
import copy
import json

from adp import publish_check as PC
from adp import relations as REL
from adp.identity import identity_key
from adp.util import REPO_ROOT, canonical_key, read_json

A = "https://kiro.dev/changelog/extensions/1-5-49"
B = "https://kiro.dev/changelog/mobile/kiro-mobile-for-android"


def test_P_md_and_plain_kiro_urls_unify():
    assert identity_key(A + ".md") == identity_key(A) == identity_key(A + "/")
    assert identity_key(canonical_key(A + ".md")) == identity_key(A)
    assert identity_key("https://kiro.dev/blog/some-post.md") == identity_key("https://kiro.dev/blog/some-post")


def test_N_different_kiro_articles_and_other_hosts_do_not_unify():
    assert identity_key(A) != identity_key(B)
    assert identity_key(A) != identity_key("https://kiro.dev/changelog/ide/1-5-49")
    other = "https://example.invalid/changelog/x.md"
    assert identity_key(other) == other  # only kiro.dev is normalized
    assert identity_key("https://kiro.dev/changelog/models.md/x") == "https://kiro.dev/changelog/models.md/x"


def test_B_github_tag_identity_is_unchanged():
    k = "https://github.com/Awslabs/AIDLC-Workflows/releases/tag/v1.0.0"
    assert identity_key(k) == "https://github.com/awslabs/aidlc-workflows/releases/tag/v1.0.0"
    assert identity_key(None) is None


def test_P_stored_kiro_records_and_md_candidates_unify_without_rewriting_stored_values():

    for f in sorted((REPO_ROOT / "data" / "updates").glob("*/*/data.json")):
        rec = read_json(f)
        if rec.get("package") != "kiro" or not rec.get("source_url", "").endswith(".md"):
            continue
        assert not rec["canonical_key"].endswith(".md")
        assert identity_key(rec["canonical_key"]) == identity_key(canonical_key(rec["source_url"]))


def _kiro(uid, key, version=None):
    return {"package": "kiro", "update_id": uid, "version": version, "canonical_key": key, "source_url": key + ".md"}


def test_P_versionless_kiro_articles_do_not_collide_but_the_same_article_does():
    a, b = _kiro("kiro-changelog-mobile-a", B), _kiro("kiro-changelog-mobile-b", B.replace("android", "ios"))
    assert PC.duplicate_key(a) != PC.duplicate_key(b)
    same = _kiro("kiro-changelog-mobile-a-again", B + ".md")
    assert PC.duplicate_key(same) == PC.duplicate_key(_kiro("x", B))


def test_P_versioned_keys_keep_their_form_and_kiro_products_are_kept_apart():
    assert PC.duplicate_key({"package": "aidlc", "version": "1.2.0", "canonical_key": "https://github.com/awslabs/aidlc-workflows/releases/tag/v1.2.0"}) \
        == ("version", "aidlc", "1.2.0")
    ide = _kiro("i", "https://kiro.dev/changelog/ide/0-8", "0.8")
    cli = _kiro("c", "https://kiro.dev/changelog/cli/0-8", "0.8")
    assert PC.duplicate_key(ide) != PC.duplicate_key(cli)
    assert PC.duplicate_key(ide) == PC.duplicate_key(dict(ide, update_id="other"))


def test_N_relations_group_md_and_plain_keys_together():
    def r(uid, pkg, key):
        return {"update_id": uid, "package": pkg, "canonical_key": key, "content_sha256": "0" * 64, "related_updates": []}
    out = REL.resolve([r("u1", "kiro", A), r("u2", "other", A + ".md")])
    assert any(f["code"] == "AMBIGUOUS_OWNER" for f in out["findings"])


def test_P_kiro_package_carries_the_approved_overview_text_in_both_languages():
    pkg = json.loads((REPO_ROOT / "packages" / "kiro" / "package.json").read_text(encoding="utf-8"))
    assert pkg["display_name"] == "Kiro" and pkg["product"] and pkg["repository_note"] and pkg["repository_note_ja"]
