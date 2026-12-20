# WP2 review notes

Additive notes from the WP2 review. WP2 evidence files are in the ledger and are not edited.

1. CONDITIONAL conditions are source-wide, not per stage. `source["conditions"]` is checked in full for every stage whose registry state is CONDITIONAL. A condition that only concerns one stage still blocks the other CONDITIONAL stages until it is satisfied. Per-stage conditions would need a registry schema change and are not part of WP2.
2. A MANUAL source can be allowed at the collect stage by the existing `registry.check_stage`, but the new gate denies it at ACQUIRE with `STATE_NOT_APPLICABLE`. This is intended: manual registration is not acquisition by an adapter, and NOT_APPLICABLE never allows anything.
