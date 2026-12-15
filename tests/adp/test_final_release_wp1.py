"""Final release prep WP1: the 11 Finding-article combinations (B-004, A-017, SA-002, SC-010, SC-014, SC-036).

Guards that fail if a fixed or re-checked safety claim of the latest candidate reverts, in either language. The latest candidate of each
update is the canonical one of docs/ops/phase-1.1-final-defect-closure/canonical-candidate-registry.json, except v0.1.8, whose batch 3
candidate (scripts/closure_content_revisions.py --batch 3) is built on top of that canonical closure-r2 candidate.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from adp import revision_contract as RC  # noqa: E402
import closure_content_revisions as CC  # noqa: E402

OPS = ROOT / "docs" / "ops"
OUT3 = OPS / "phase-1.1-final-release-candidates"
LATEST = {
    "aidlc-release-v0.1.7": OPS / "phase-1.1-crew-candidates",
    "aidlc-release-v0.1.8": OUT3,
    "aidlc-release-v1.0.0": OPS / "phase-1.1-closure-revision-candidates-r2",
    "aidlc-release-v1.0.1": OPS / "phase-1.1-crew-candidates",
    "aidlc-release-v2.11.0": OPS / "phase-1.1-crew-candidates",
    "aidlc-release-v2.11.1": OPS / "phase-1.1-closure-revision-candidates-r2",
    "aidlc-release-v2.11.4": OPS / "phase-1.1-closure-revision-candidates",
    "aidlc-release-v2.11.5": OPS / "phase-1.1-crew-candidates",
    "aidlc-tag-v2.1.4": OPS / "phase-1.1-closure-revision-candidates",
}


def rec(uid):
    return json.loads((LATEST[uid] / uid / "record.candidate.json").read_text(encoding="utf-8"))


def text(uid, cid):
    return next(c for c in rec(uid)["claims"] if c["claim_id"] == cid)["text"]


def test_latest_candidate_of_each_combination_matches_the_canonical_registry():
    reg = json.loads((OPS / "phase-1.1-final-defect-closure" / "canonical-candidate-registry.json").read_text(encoding="utf-8"))
    canon = {}
    for u in reg["updates"]:
        for c in u["candidates"]:
            if c.get("state") == "CANONICAL_REVIEW_CANDIDATE":
                canon[u["update_id"]] = c["path"]
    for uid, d in LATEST.items():
        if d == OUT3:  # built on top of the canonical candidate, not listed in the registry
            assert canon[uid] == "docs/ops/phase-1.1-closure-revision-candidates-r2/%s/record.candidate.json" % uid
        else:
            assert canon[uid] == str((d / uid / "record.candidate.json").relative_to(ROOT))


# B-004 v0.1.8 (batch 3): the README caution of agent-driven setup is in the summary, in both languages
def test_b004_v018_summary_carries_the_readme_setup_caution():
    s = rec("aidlc-release-v0.1.8")["summary"]
    for w in ("README", "shell access", "`curl`", "`unzip -o`", "`rm -rf`", "no approval step", "experimental"):
        assert w in s["en"], w
    for w in ("README", "シェルへのアクセス", "`curl`", "`unzip -o`", "`rm -rf`", "承認の手順は述べていません", "実験的"):
        assert w in s["ja"], w
    t = text("aidlc-release-v0.1.8", "specific-changes-13")
    assert "not necessarily 0.1.8" in t["en"] and "0.1.8 とは限りません" in t["ja"]


def test_b004_v018_batch3_candidate_verifies_and_changes_only_the_named_fields():
    uid = "aidlc-release-v0.1.8"
    cand = rec(uid)
    doc = json.loads((OUT3 / uid / "revision.json").read_text(encoding="utf-8"))
    assert RC.verify_revision(doc, CC.parent_of(uid), cand) == []  # CURRENT generation, no legacy registry needed
    assert doc["finding_ids"] == ["B-004"] and doc["approval_state"] == "CANDIDATE_UNAPPROVED"
    assert doc["independent_verification"]["state"] == "NONE" and doc["generation_path"] == "HAND_EDITED"
    assert doc["verification"]["verdict"] == "REVIEW" and doc["verification"]["blocking_checks"] == []
    base = json.loads((OPS / "phase-1.1-closure-revision-candidates-r2" / uid / "record.candidate.json").read_text(encoding="utf-8"))
    fields = {d["field"] for d in CC.field_delta(base, cand)}
    assert fields == {"summary.en", "summary.ja", "claims[specific-changes-13].text"}
    assert CC.edit3(uid, base)["claims"] == cand["claims"]
    assert {e["ref_id"] for e in base["evidence_references"]} == {e["ref_id"] for e in cand["evidence_references"]}  # no new source
    assert "\u2014" not in json.dumps(CC.field_delta(base, cand), ensure_ascii=False)


def test_batch3_stale_base_and_non_empty_output_are_refused():
    with pytest.raises(SystemExit):  # the stored batch 3 candidate no longer holds the old text, so a second edit is refused
        CC.edit3("aidlc-release-v0.1.8", rec("aidlc-release-v0.1.8"))
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "closure_content_revisions.py"), "--batch", "3", "--out", str(OUT3)], capture_output=True, text=True)
    assert p.returncode == 2 and "append-only" in p.stderr


# B-004 v0.1.7, v1.0.0, v1.0.1: README cautions of the pinned commit stay attributed in both languages
def test_b004_readme_cautions_of_v017_v100_v101():
    t = text("aidlc-release-v0.1.7", "specific-changes-2")
    assert "directional reference" in t["en"] and "before deploying in production" in t["en"]
    assert "方向性を示す参考" in t["ja"] and "本番" in t["ja"]
    t = text("aidlc-release-v1.0.0", "specific-changes-3")
    assert "resiliency" in t["en"] and "security extension" in t["en"] and "thoroughly test" in t["en"]
    assert "十分にテスト" in t["ja"] and "security 拡張機能" in t["ja"]
    t = text("aidlc-release-v1.0.0", "aws-developer-impact-3")
    assert "experimental" in t["en"] and "AWS Bedrock" in t["en"] and "実験的" in t["ja"] and "AWS Bedrock" in t["ja"]
    t = text("aidlc-release-v1.0.0", "constraints-1")
    assert "Preview" in t["en"] and "Preview" in t["ja"] and "alpha" in t["en"] and "alpha" in t["ja"]
    t = text("aidlc-release-v1.0.1", "aws-developer-impact-1")
    assert "Amazon Bedrock" in t["en"] and "Amazon Bedrock" in t["ja"] and "credentials" in t["en"] and "認証情報" in t["ja"]


# SA-002 v1.0.0 and the A-017 part of v1.0.0 (semgrep exclusion)
def test_sa002_and_a017_v100():
    s = rec("aidlc-release-v1.0.0")["summary"]
    assert "AWS Bedrock" in s["en"] and "AWS Bedrock" in s["ja"]
    t = text("aidlc-release-v1.0.0", "security-considerations-1")
    assert "#311" in t["en"] and "does not say what effect this has on security checking" in t["en"]
    assert "#311" in t["ja"] and "どのような影響を与えるかは書かれていません" in t["ja"]
    for lang in ("en", "ja"):
        assert "not meant to disable" not in t[lang] and "無効にするという趣旨ではなく" not in t[lang]


# A-017 v2.11.0: the safety-weakening defaults and prompts are stated, with their unknowns, in both languages
def test_a017_v2110_safety_weakening_changes_are_stated():
    t = text("aidlc-release-v2.11.0", "specific-changes-1")
    assert "`off`" in t["en"] and "`strict`" in t["en"] and "does not say what Guard Policy `off` skips" in t["en"]
    assert "`off`" in t["ja"] and "`strict`" in t["ja"] and "何を省略するのか" in t["ja"]
    t = text("aidlc-release-v2.11.0", "specific-changes-5")
    assert "review that did not finish" in t["en"] and "完了していないレビュー" in t["ja"]
    t = text("aidlc-release-v2.11.0", "security-considerations-2")
    assert "without a permission prompt or approval card" in t["en"] and "承認カードなし" in t["ja"]
    t = text("aidlc-release-v2.11.0", "security-considerations-5")
    assert "`[y/N]`" in t["en"] and "`[y/N]`" in t["ja"] and "`--yes`" in t["ja"]
    t = text("aidlc-release-v2.11.0", "security-considerations-6")
    assert "warns and asks instead of refusing" in t["en"] and "`AIDLC_ALLOW_ADMIN_INSTALL`" in t["ja"]
    t = text("aidlc-release-v2.11.0", "specific-changes-17")
    assert "no longer runs the advisory linter" in t["en"] and "リンター" in t["ja"]


# A-017 v2.11.5: approving a Unit whose check failed, and the strict lock that keeps it required
def test_a017_v2115_approve_as_it_is_and_its_limits():
    for cid in ("security-considerations-1", "specific-changes-20"):
        t = text("aidlc-release-v2.11.5", cid)
        assert "did not pass" in t["en"] and "stays required" in t["en"] and "not gone over" in t["en"]
        assert "必須のまま" in t["ja"] and "見過ごして承認する対象ではありません" in t["ja"]
    t = text("aidlc-release-v2.11.5", "specific-changes-6")
    assert "does not lower the team's policy" in t["en"] and "下げることはありません" in t["ja"]


# SC-010 v2.11.1: JA names the untrusted repository hook risk as EN does
def test_sc010_enja_parity():
    t = text("aidlc-release-v2.11.1", "security-considerations-5")
    assert "untrusted" in t["en"] and "hooks could run as well" in t["en"]
    assert "信頼できないリポジトリの場合は、そのリポジトリのフックも実行される可能性があります。" in t["ja"]


# SC-014 v2.11.4: both languages say the installer is a one-line remote script named only for the two kinds of PC
def test_sc014_enja_parity():
    t = text("aidlc-release-v2.11.4", "applicability-5")
    assert "one-line remote script" in t["en"] and "named only for these two kinds of PC" in t["en"]
    assert "1 行のリモートスクリプト" in t["ja"] and "この 2 種類の PC についてだけ" in t["ja"]


# SC-036 tag-v2.1.4: both languages keep the UNKNOWN about approval by other means
def test_sc036_enja_unknown_parity():
    t = text("aidlc-tag-v2.1.4", "applicability-1")
    assert "Only that route is removed" in t["en"] and "does not say an agent can no longer approve by any other means" in t["en"]
    assert "なくなったのは `--test-run` による経路です。" in t["ja"] and "エージェントが他の手段で承認できなくなったとは、CHANGELOG は述べていません。" in t["ja"]
    t = text("aidlc-tag-v2.1.4", "constraints-1")
    assert "`AIDLC_SKIP_ARTIFACT_GUARD=1`" in t["en"] and "not an approval" in t["en"] and "ゲートの承認ではありません" in t["ja"]
