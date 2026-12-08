# Discussions and giscus setup guide (not enabled)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Discussions and giscus are OFF. `site/src/config/community.ts` has `giscus.enabled = false` and empty IDs, and `Giscus.astro` renders a placeholder with the discussion key and loads no script. A site test (`site/tests/community.test.ts`) checks this. Enabling is task T6.7 and is a human action. Agents must not do it.

## Steps for a human (later)

1. Review `docs/community/policy.md` and confirm you accept moderation duty.
2. In the repository settings, enable Discussions. Create a category (for example "Update comments") of type Announcement or Q&A.
3. Install the giscus GitHub App on the repository only.
4. Get `repo`, `repoId`, `category` and `categoryId` from the giscus configuration page. These are public identifiers, not secrets.
5. In a reviewed PR, set the values in `site/src/config/community.ts`, set `enabled: true`, and implement the embed script in `Giscus.astro` (it is deliberately not implemented while disabled). Update the site test in the same PR, and keep the mapping `discussion.key = update_id`.
6. Re-check the privacy page wording (a third-party embed is added) in both languages.

## Not verified

Behavior of giscus against this repository is UNKNOWN. It was never executed.
