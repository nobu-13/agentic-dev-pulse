// Harness navigation (Phase 2.1, WP14/WP16). Planned only: the five items are non-link entries at the end of the Packages list and no data is collected for them yet.
// Timing is undecided and the order does not imply priority. Primary sources are listed in docs/design/phase-2.1/harness-navigation.md.
export interface Harness {
  id: string;
  label: string;
  /** Minimum versions named by the primary source, for the record only. Not rendered. */
  minVersion?: string;
}

export const harnesses: readonly Harness[] = [
  { id: "claude-code", label: "Claude Code" },
  { id: "codex-cli", label: "Codex CLI", minVersion: ">=0.145.0" },
  { id: "cursor", label: "Cursor" },
  { id: "opencode", label: "opencode", minVersion: ">=1.18.29" },
  { id: "github-copilot", label: "GitHub Copilot", minVersion: "Copilot CLI >=1.0.74 / VS Code >=1.130" },
];

// Primary sources (never rendered or fetched):
// - awslabs/aidlc-workflows README at v2.12.0: https://github.com/awslabs/aidlc-workflows/blob/v2.12.0/README.md
// - harness directories claude, codex, copilot, cursor, opencode, kiro, kiro-ide; guides under docs/guide/harnesses/*
// - minimum versions are in the minVersion fields above.
