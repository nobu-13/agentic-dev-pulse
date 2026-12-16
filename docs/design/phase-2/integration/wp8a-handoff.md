# WP8-A handoff

Status: **WP8-A implementation is not started.** H-1, the WP8 Budget and real source fetching remain **unapproved**.

## Order and dependencies

Each step depends on the one before it.

1. Real Transport.
2. Permission Gate enforcement (needs 1).
3. Connection to the current CLI, Decision and Run State (needs 2).
4. Prompt generation management and item 21 (needs 3).
5. Independent agent contract (needs 4).
6. Runtime Gate and Delivery Gate (needs 5).
7. End-to-end verification in a synthetic environment (needs 6).

## Not approved

- H-1.
- WP8 Budget.
- Real source fetching. Kiro stays `NOT_REGISTERED` and `enabled: false`.
