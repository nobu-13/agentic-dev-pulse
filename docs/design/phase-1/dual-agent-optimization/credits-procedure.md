# Reading Kiro credits before and after a run (procedure for a human)

Status: the credit consumption of the pilot is **NOT_MEASURED**. This session cannot read the Usage Dashboard, and neither the platform nor the sub-agent tool reported credits. The exact names of the dashboard fields and the refresh delay are UNKNOWN to the author of this document. The steps below name what to record, not button labels. Adjust them to what the dashboard shows.

## What to record

| Field | Where from |
|---|---|
| Credit total used (and the limit or remaining, if shown) | Usage Dashboard |
| Time and time zone of the reading | your clock, to the minute |
| Account, plan and billing period shown | Usage Dashboard |
| Whether any other Kiro session, task or person used the same account in the window | you |

## Steps

1. **Quiet the account.** Close other Kiro sessions and pause scheduled tasks on the same account. Credits used by anything else in the window cannot be separated afterwards.
2. **Reading A (before).** Open the Usage Dashboard. Write down the credit total, the time and the plan. Take a screenshot of the page and save it with the reading.
3. **Run one unit of work only.** For example one dual run of one version: Agent A, Agent B and Integration. Write down start and end time. Do not start other work in the same window. The orchestrating session also consumes credits for its own turns; note that it is included, or run the orchestrator in a separate window and read the dashboard between them.
4. **Wait** until the dashboard has refreshed. The delay is UNKNOWN. Read again after 5 minutes and again after 15 minutes. If the value changes between those two reads, keep waiting until two reads agree.
5. **Reading B (after).** Write down the credit total, the time and take a screenshot.
6. **Difference.** B minus A is the credit use of the window. Label it REPORTED, with the two screenshots as the source.
7. **Repeat** with a second window (a different version, or the same version again) to see the spread. One window gives one number and no error bar.
8. **Record the result** with `backfill-complete --credits N --credits-source "Usage Dashboard, readings A and B, <date and time>"` for the version. Without both options the item stays NOT_MEASURED.

## Reading the result

- The number covers everything the account did in the window: the three agent runs, the orchestrator's turns and any capability or retry runs. Dividing it by claims or by versions is INFERENCE.
- To split cost by role, run A, B and Integration in separate windows and read between them. This costs more time and adds the dashboard delay to each window.
- Do not compare credits across different versions, models or instruction versions and call it an improvement. A fair comparison needs the same input run under both settings.
- The pilot's own cost is not known, so no cost per accepted claim, per version or for a full backfill can be stated. The estimate in `final-report.md` item 11 uses time, not credits.
