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
