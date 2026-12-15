# Keeping private audit material and unpushed commits safe (local only)

Status: PROPOSED (guidance for a human, not a formal contract).

Private audit material (verification logs, internal environment details, gateway addresses, credentials) must stay out of tracked files. Unpushed commits exist only in the local clone, so keep a copy before the sandbox is discarded. All steps below are local. They do not upload, push or create repositories.

## Unpushed commits: git bundle

```bash
# from the repository root; BASE is the last commit that exists on origin
git bundle create ../adp-ops-unpushed.bundle origin/main..fix/ops-scheduled-pipeline-integrity
git bundle verify ../adp-ops-unpushed.bundle
# restore later in any clone that has the base commit
git fetch ../adp-ops-unpushed.bundle fix/ops-scheduled-pipeline-integrity:fix/ops-scheduled-pipeline-integrity
```

Use `git bundle create ... --all` for a full copy. Check `git bundle verify` before relying on the file.

## Private files (untracked)

Archive the untracked task directory, then encrypt it before it leaves the machine:

```bash
tar -czf adp-private-audit.tar.gz .agents/tasks
gpg --symmetric --cipher-algo AES256 adp-private-audit.tar.gz   # or age -p
sha256sum adp-private-audit.tar.gz.gpg > adp-private-audit.sha256
```

## Rules

- Store the bundle and the encrypted archive on a local disk or removable media that you control. Keep the passphrase separate from the archive.
- Never commit the archive, and never put it in a public Actions log, Issue or PR.
- Before archiving, check what is inside. `verification.md` and similar files may hold internal URLs and paths. Do not share them publicly.
- Confirm that the bundle restores (`git bundle verify`) and the archive decrypts before deleting the original.
- Untracked files excluded through `.git/info/exclude` are not saved by any git command. Copy them with the archive step.
