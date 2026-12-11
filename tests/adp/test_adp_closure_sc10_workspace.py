"""Closure WP4: SC10 as a question that can be answered honestly, and the agent workspace deviation rules (instruction level)."""
from adp import dual as DU
from adp import integration_checks as IC
from adp import workspace as WS
from test_adp_dual import Flow, errs_of


def sc10():
    return next(c for c in DU.SEMANTIC_CHECKLIST if c["item_id"] == "SC10")


def set_sc10(answer, note=None):
    def mut(i):
        for c in i["semantic_checklist"]:
            if c["item_id"] == "SC10":
                c["answer"] = answer
                if note is not None:
                    c["note"] = note
    return mut


def test_sc10_is_a_question_whose_yes_is_the_good_answer_and_defines_all_three_answers():
    c = sc10()
    assert c["text"].startswith("Does every FACT") and "Is anything stated as FACT" not in c["text"]
    assert set(c["answers"]) == {"YES", "NO", "NOT_APPLICABLE"}
    assert "Never answer YES to finish" in c["answers"]["NO"] and "note" in c["answers"]["NOT_APPLICABLE"]


def test_yes_needs_no_note_and_passes(tmp_path):
    f = Flow(tmp_path).agents().integrate(mutate=set_sc10("YES"))
    res, errs = f.verify()
    assert errs == []


def test_no_with_a_note_is_accepted_and_reaches_the_review_queue_at_p1(tmp_path):
    f = Flow(tmp_path).agents().integrate(mutate=set_sc10("NO", "specific-changes-2 states the exit code as observed; the source only shows the code"))
    res, errs = f.verify()
    assert errs == []
    q = res["dual"]["integration_checks"]["review_queue"]
    hit = [i for i in q["items"] if "CHECKLIST_NO" in i["codes"]]
    assert hit and hit[0]["priority"] == "P1" and hit[0]["ref"] == "SC10"


def test_no_without_a_note_and_not_applicable_without_a_note_are_rejected(tmp_path):
    assert "SC10 answered NO" in errs_of(Flow(tmp_path / "a").agents().integrate(mutate=set_sc10("NO")))
    assert "SC10 answered NOT_APPLICABLE without the required note" in errs_of(Flow(tmp_path / "b").agents().integrate(mutate=set_sc10("NOT_APPLICABLE")))
    f = Flow(tmp_path / "c").agents().integrate(mutate=set_sc10("NOT_APPLICABLE", "no FACT describes code or AWS behavior; checked all FACT claims"))
    assert f.verify()[1] == []


def test_other_items_still_reject_no_even_with_a_note(tmp_path):
    def mut(i):
        i["semantic_checklist"][0].update(answer="NO", note="x")
    assert "SC1 answered NO" in errs_of(Flow(tmp_path).agents().integrate(mutate=mut))


def test_an_older_input_with_the_old_sc10_keeps_its_old_rules():
    old = [dict(c) for c in DU.SEMANTIC_CHECKLIST]
    old[9] = {"item_id": "SC10", "text": "Is anything stated as FACT that rests on code that was not executed or on an unverified AWS behavior?"}
    inp = {"semantic_checklist": old}
    integ = {"semantic_checklist": [{"item_id": c["item_id"], "answer": "YES"} for c in old]}
    assert DU._check_checklist(integ, inp) == []
    integ["semantic_checklist"][9].update(answer="NO", note="n")
    assert DU._check_checklist(integ, inp)  # the old item does not accept NO


def test_review_queue_lists_every_no_answer_without_dropping_others():
    integ = {"comparison": [], "new_facts": [], "semantic_checklist": [{"item_id": "SC10", "answer": "NO", "note": "claim x"}]}
    final = {"fields": {f: [] for f in IC.AG.FIELDS}}
    q = IC.review_queue(integ, final, {}, [])
    assert q["counts"]["P1"] == 1 and q["items"][0]["codes"] == ["CHECKLIST_NO"]


# ---- agent workspace deviation rules
def test_brief_carries_stop_record_and_report_rules(tmp_path):
    brief = WS._brief("A", {"run_id": "r-a", "files": {"input/x.json": "h"}})
    for needle in ("## Deviations: stop, record, report", "STOP and report", "RECORD and continue", "DEVIATIONS:", "never opened",
                   "Do not explore", "Do not list /tmp"):
        assert needle in brief, needle
    assert "Report only what you did or saw" in brief


def test_rules_do_not_claim_isolation():
    assert "Full isolation is NOT claimed" in WS.__doc__
    assert "keeping the context apart (same machine, same OS user)" in WS.INSTRUCTION_ONLY
