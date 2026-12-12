// Figures of the Latest Updates side column. Computed from the rows that match the current filters, at build time for the
// unfiltered list and again in the browser after every filter change, so both use this one function.

export interface AggRow {
  package: string;
  state: string;
  review: string;
}

export interface Aggregate {
  total: number;
  analyzed: number;
  /** Rows whose analysis state is anything other than ANALYZED. */
  notAnalyzed: number;
  /** Rows whose human review is still required. */
  pending: number;
  /** Count per package id, in the order of `packageIds` (a package with no match has 0). */
  byPackage: [string, number][];
}

export function aggregate(rows: AggRow[], packageIds: string[]): Aggregate {
  const analyzed = rows.filter((r) => r.state === "ANALYZED").length;
  return {
    total: rows.length,
    analyzed,
    notAnalyzed: rows.length - analyzed,
    pending: rows.filter((r) => r.review === "REVIEW_REQUIRED").length,
    byPackage: packageIds.map((id) => [id, rows.filter((r) => r.package === id).length]),
  };
}

export interface Arc {
  /** Visible length of the arc on a circle of the given circumference. */
  length: number;
  /** stroke-dashoffset that starts the arc where the previous one ended (starting at the top with rotate(-90)). */
  offset: number;
}

/** Arcs of a donut chart. A zero value gives a zero-length arc. All zero gives all zero arcs. */
export function donutArcs(values: number[], circumference: number): Arc[] {
  const total = values.reduce((a, b) => a + b, 0);
  let used = 0;
  return values.map((v) => {
    const length = total > 0 ? (v / total) * circumference : 0;
    const arc = { length, offset: -used };
    used += length;
    return arc;
  });
}
