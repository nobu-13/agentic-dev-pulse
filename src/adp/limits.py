"""Session limits (OPS-003). Two different limits with two different owners.

system max (packages/<id>/package.json max_updates_per_session): the hard ceiling the pipeline accepts.
session cap (Scheduled Task definition session.session_cap): how many updates one scheduled run analyzes.
The effective cap is the session cap when one is given, otherwise the system max. A session cap above the system max
is rejected, never clamped silently.
"""
SCHEDULED_SESSION_CAP = "SCHEDULED_SESSION_CAP"
SYSTEM_MAX = "SYSTEM_MAX"


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def effective_session_cap(system_max, session_cap=None):
    """Returns (effective, source). Raises ValueError for an invalid system max or session cap."""
    if not _is_int(system_max) or system_max < 1:
        raise ValueError("system max_updates_per_session must be an integer >= 1, got %r" % (system_max,))
    if session_cap is None:
        return system_max, SYSTEM_MAX
    if not _is_int(session_cap) or session_cap < 1:
        raise ValueError("session cap must be an integer >= 1, got %r" % (session_cap,))
    if session_cap > system_max:
        raise ValueError("session cap %d exceeds the system max_updates_per_session %d" % (session_cap, system_max))
    return session_cap, SCHEDULED_SESSION_CAP


def check_selection(selected_count, effective):
    """Raises ValueError when more updates are selected than the effective cap allows."""
    if selected_count > effective:
        raise ValueError("selection of %d exceeds the effective session cap %d" % (selected_count, effective))


def summary_fields(system_max, session_cap=None):
    """Additive plan-summary.json keys. The legacy 'session_cap' key of the summary stays the system max (legacy alias)."""
    effective, source = effective_session_cap(system_max, session_cap)
    return {"system_max_updates_per_session": system_max, "session_cap_requested": session_cap,
            "effective_session_cap": effective, "effective_session_cap_source": source}


def cap_from_definition(definition, package_id, system_max):
    """A (scheduled) task definition's session.session_cap, validated (OPS-003 A). Raises ValueError when the definition is not
    for this package, has no session.session_cap, or the value is invalid or above the system max. Never falls back to the
    system max: a scheduled run whose cap cannot be read must stop."""
    if not isinstance(definition, dict):
        raise ValueError("scheduled definition is not a JSON object")
    if definition.get("package") != package_id:
        raise ValueError("scheduled definition is for package %r, not %r" % (definition.get("package"), package_id))
    session = definition.get("session")
    if not isinstance(session, dict) or "session_cap" not in session:
        raise ValueError("scheduled definition has no session.session_cap")
    cap = session["session_cap"]
    if cap is None:  # effective_session_cap treats None as "no cap" (system max); a definition must name its cap
        raise ValueError("scheduled definition session.session_cap is null")
    effective_session_cap(system_max, cap)  # validates type, >= 1 and <= system max
    return cap


def plan_run_split(plan_todo_ids, ordered_ids, cap):
    """(this_run, carried_over) for NEW/CONTENT_UPDATE ids. ordered_ids: priority order. this_run never exceeds cap."""
    todo = set(plan_todo_ids)
    order = [u for u in ordered_ids if u in todo] + sorted(todo - set(ordered_ids))
    return order[:cap], order[cap:]


def check_plan_limits(plan, expected_cap=None):
    """Independent check (OPS-003 D) of plan.json limits against the plan's own candidates. Returns [(code, detail)].
    expected_cap: the session cap read from the scheduled definition. When given, the plan must carry exactly that cap with
    source SCHEDULED_SESSION_CAP and an explicit this_run list; a missing or different value is rejected."""
    errs = []
    lim = plan.get("limits") if isinstance(plan, dict) else None
    if not isinstance(lim, dict):
        return [("LIMITS_MISSING", "plan.limits")] if expected_cap is not None or "limits" in plan else []
    cands = plan.get("candidates")
    if not isinstance(cands, list):
        return [("LIMITS_MISSING", "plan.candidates")]
    todo = {d.get("update_id") for d in cands if isinstance(d, dict) and d.get("decision") in ("NEW", "CONTENT_UPDATE")}
    cap, mx = lim.get("effective_session_cap"), lim.get("max_updates_per_session")
    if expected_cap is not None:
        if not _is_int(expected_cap) or expected_cap < 1:
            return [("LIMITS_EXPECTED_INVALID", "expected cap %r" % (expected_cap,))]
        if cap != expected_cap:
            errs.append(("LIMITS_CAP_MISMATCH", "plan effective_session_cap %r, definition %r" % (cap, expected_cap)))
        if lim.get("effective_session_cap_source") != SCHEDULED_SESSION_CAP:
            errs.append(("LIMITS_SOURCE_MISMATCH", "plan was not built under the scheduled cap"))
        if "this_run" not in lim:
            errs.append(("LIMITS_THIS_RUN_MISSING", "limits.this_run"))
    if cap is None:
        return errs  # legacy or manual plan without a recorded cap
    if not _is_int(cap) or cap < 1 or (_is_int(mx) and cap > mx):
        errs.append(("LIMITS_CAP_INVALID", "effective_session_cap %r, max_updates_per_session %r" % (cap, mx)))
        return errs
    if "this_run" in lim:
        this_run, carried = lim.get("this_run"), lim.get("carried_over", [])
        if not isinstance(this_run, list) or not isinstance(carried, list):
            errs.append(("LIMITS_THIS_RUN_INVALID", "this_run and carried_over must be lists"))
            return errs
        if len(this_run) != len(set(this_run)) or set(this_run) & set(carried):
            errs.append(("LIMITS_THIS_RUN_INVALID", "duplicate ids or id in both this_run and carried_over"))
        if len(this_run) > cap:
            errs.append(("SESSION_CAP_EXCEEDED", "this_run %d > effective cap %d" % (len(this_run), cap)))
        if not set(this_run) <= todo:
            errs.append(("LIMITS_THIS_RUN_INVALID", "this_run lists an id that is not NEW or CONTENT_UPDATE"))
        if not todo <= set(this_run) | set(carried):
            errs.append(("LIMITS_THIS_RUN_INVALID", "a NEW or CONTENT_UPDATE candidate is neither this_run nor carried_over"))
    elif len(todo) > cap and lim.get("effective_session_cap_source") == SCHEDULED_SESSION_CAP:
        errs.append(("SESSION_CAP_EXCEEDED", "%d NEW/CONTENT_UPDATE candidates > effective cap %d and no this_run list" % (len(todo), cap)))
    return errs
