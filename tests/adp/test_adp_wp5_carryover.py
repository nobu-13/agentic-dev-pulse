"""WP5 carry-over from the WP4 review (v2 minor 1): report_matches_plan rejects a source listed in more than one division.
Synthetic data only, no network."""
import copy

from adp import kiro_scope as KS
from adp_helpers import make_plan, make_record
from test_adp_wp4_scope import declaration, report


def _plan():
    return make_plan([make_record()], state="COLLECTION_PARTIAL")


def test_consistent_report_still_matches():
    assert KS.report_matches_plan(_plan(), report(), declaration()) is None


def test_source_in_two_divisions_is_rejected():
    rep = copy.deepcopy(report())
    rep["divisions"]["ide"]["sources"]["syn-tags"] = copy.deepcopy(rep["divisions"]["crew"]["sources"]["syn-tags"])
    assert KS.report_matches_plan(_plan(), rep, declaration()) == "REPORT_SOURCE_IN_MULTIPLE_DIVISIONS"


def test_duplicate_listing_is_rejected_even_when_status_is_identical_and_plan_otherwise_matches():
    rep = copy.deepcopy(report())
    rep["divisions"]["ide"]["sources"] = {"syn-tags": dict(rep["divisions"]["crew"]["sources"]["syn-tags"])}
    assert set(rep["divisions"]["ide"]["sources"]) == set(rep["divisions"]["crew"]["sources"])
    assert KS.report_matches_plan(_plan(), rep, declaration()) is not None
