import { describe, expect, it } from "vitest";
import { sourceDisplayable } from "../src/lib/product-view";

/** WP8b verification: edge cases of sourceDisplayable (mirror of adp.permission_gate.display_allowed) that the mutation run showed were not pinned. */
const TODAY = "2026-12-09";
const cls = (extra: any = {}) => ({ scope: "IN_SCOPE", prohibition_review: "RESOLVED", known_prohibitions: [], ...extra });
const src = (extra: any = {}) => ({ source_id: "s", eligibility_status: "ELIGIBLE", publication_permission: { state: "UNCONFIRMED", basis: ["NONE"] }, conditions: [], ...extra });
const ev = (extra: any = {}) => ({ PUBLISH: { basis: ["LICENSE"], scope: ["PUBLISH"], confirmed_at: "2025-01-01", expires_at: "2099-01-01", revoked: false, revoked_at: null, ...extra } });
const unmet = [{ text: "c", satisfied: false }];

describe("sourceDisplayable edges", () => {
  it("refuses a malformed known prohibition entry", () => {
    expect(sourceDisplayable(src(), cls({ known_prohibitions: ["x"] }), TODAY)).toBe(false);
    expect(sourceDisplayable(src(), cls({ known_prohibitions: [{ text: "no stages" }] }), TODAY)).toBe(false);
  });
  it("refuses malformed PUBLISH evidence", () => {
    expect(sourceDisplayable(src({ permission_evidence: ev() }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(src({ permission_evidence: { PUBLISH: "x" } }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ permission_evidence: ev({ basis: "LICENSE" }) }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ permission_evidence: ev({ scope: "PUBLISH" }) }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ permission_evidence: ev({ revoked: "no" }) }), cls(), TODAY)).toBe(false);
  });
  it("refuses evidence with revoked_at even when revoked is false", () => {
    expect(sourceDisplayable(src({ permission_evidence: ev({ revoked_at: "2026-12-01" }) }), cls(), TODAY)).toBe(false);
  });
  it("a grant that expires today is not yet expired, one that expired yesterday is", () => {
    expect(sourceDisplayable(src({ conditions: unmet, permission_evidence: ev({ expires_at: TODAY }) }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(src({ conditions: unmet, permission_evidence: ev({ expires_at: "2026-12-08" }) }), cls(), TODAY)).toBe(false);
  });
  it("only a permitting basis makes a lapsed record an expired grant; a stale confirmation stays displayable until a condition is unmet", () => {
    const stale = ev({ basis: ["HUMAN_DECISION"], expires_at: "2026-01-01" });
    expect(sourceDisplayable(src({ permission_evidence: stale }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(src({ conditions: [{ text: "c", satisfied: true }], permission_evidence: stale }), cls(), TODAY)).toBe(true);
    expect(sourceDisplayable(src({ conditions: unmet, permission_evidence: stale }), cls(), TODAY)).toBe(false);
  });
  it("an expired explicit time-limited grant is refused with or without conditions, whatever the publication state", () => {
    const lapsed = ev({ expires_at: "2026-01-01" });
    expect(sourceDisplayable(src({ permission_evidence: lapsed }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ publication_permission: { state: "GRANTED", basis: ["LICENSE"] }, permission_evidence: lapsed }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ publication_permission: { state: "GRANTED", basis: ["LICENSE"] }, permission_evidence: ev() }), cls(), TODAY)).toBe(true);
  });
  it("revoked evidence is refused even when the publication state is GRANTED", () => {
    expect(sourceDisplayable(src({ publication_permission: { state: "GRANTED", basis: ["LICENSE"] }, permission_evidence: ev({ revoked: true, revoked_at: "2026-12-01" }) }), cls(), TODAY)).toBe(false);
  });
  it("refuses a permission_evidence that is neither an object nor an array", () => {
    expect(sourceDisplayable(src({ permission_evidence: "x" }), cls(), TODAY)).toBe(false);
    expect(sourceDisplayable(src({ permission_evidence: 5 }), cls(), TODAY)).toBe(false);
  });
});
