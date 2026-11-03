import { describe, expect, it } from "vitest";
import { deriveFreezeState, actionNote, evidenceCheck, proofEpoch } from "./case-state";
import type { Proof } from "./types";

const BASE = {
  case_id: "case",
  submitter: "0x0",
  target: "0x22" + "22".repeat(19),
  tx_hash: "0x" + "ab".repeat(32),
  claim: "claim",
  evidence_url: "",
  evidence_mode: "jsonrpc",
  submitted_at: "2026-11-03T00:00:00Z",
  finalized: true,
  verdict: "CONFIRMED_EXPLOIT",
  rationale: "r",
  evidence: {
    source_url: "",
    tx_found: true,
    receipt_ok: true,
    success: true,
    receipt_status: "0x1",
    input_selector: "0x0962ef79",
    selectors: "",
    repeated_selectors: "0x7084f547",
    value_band: "SMALL",
    log_band: "MANY",
    signature: "emergency-halt/evidence@1|found=1",
  },
  evidence_signature: "emergency-halt/evidence@1|found=1",
  leader_verdict: "CONFIRMED_EXPLOIT",
  validator_agreed: true,
  expires_at: "",
  unfrozen_at: "",
} as unknown as Proof;

const armed = { ...BASE, frozen: true, expires_at: "2026-11-03T10:00:00Z" } as Proof;

describe("deriveFreezeState (mirror of the contract's own rules)", () => {
  it("reports armed while the window is open", () => {
    const s = deriveFreezeState(armed, "2026-11-03T09:00:00Z");
    expect(s.kind).toBe("armed");
    if (s.kind === "armed") expect(s.secondsRemaining).toBe(3600);
  });

  it("reports expired once the window has closed, without unfreeze parsing", () => {
    expect(deriveFreezeState(armed, "2026-11-03T10:00:00Z").kind).toBe("expired");
    expect(deriveFreezeState(armed, "2026-11-03T11:00:00Z").kind).toBe("expired");
  });

  it("reports lifted when the record is no longer frozen and unfrozen_at is set", () => {
    const lifted = { ...BASE, frozen: false, unfrozen_at: "2026-11-03T10:00:01Z" } as Proof;
    expect(deriveFreezeState(lifted, "2026-11-03T12:00:00Z").kind).toBe("lifted");
  });

  it("reports never-armed for a verdict that did not confirm", () => {
    const falseReport = { ...BASE, frozen: false, verdict: "FALSE_REPORT" } as Proof;
    expect(deriveFreezeState(falseReport, "2026-11-03T12:00:00Z").kind).toBe("never-armed");
  });

  it("reports never-armed when frozen is false and no unfreeze is recorded", () => {
    const expiredSilent = { ...BASE, frozen: false, expires_at: "2026-11-03T10:00:00Z" } as Proof;
    expect(deriveFreezeState(expiredSilent, "2026-11-03T12:00:00Z").kind).toBe("never-armed");
  });

  it("never downgrades a live arm because of an unparseable clock", () => {
    expect(deriveFreezeState(armed, "not-a-date").kind).toBe("armed");
  });

  it("actionNote says what the record says, nothing stronger", () => {
    expect(actionNote(deriveFreezeState(armed, "2026-11-03T09:00:00Z"))).toContain("armed");
    expect(actionNote({ kind: "expired", expiresAtEpoch: 1 })).toContain("expired");
    expect(actionNote({ kind: "never-armed" })).toContain("never armed");
    expect(actionNote({ kind: "lifted", expiresAtEpoch: 1, unfrozenAt: "2026-11-03T10:00:01Z" })).toContain("lifted");
  });
});

describe("proofEpoch", () => {
  it("parses the contract's ISO-Z stamps", () => {
    expect(proofEpoch("2026-11-03T10:00:00Z")).toBe(Math.floor(Date.parse("2026-11-03T10:00:00Z") / 1000));
  });
  it("returns null for unset or garbage", () => {
    expect(proofEpoch("")).toBeNull();
    expect(proofEpoch(undefined)).toBeNull();
    expect(proofEpoch("2026-99-99")).toBeNull();
  });
});

describe("evidenceCheck", () => {
  it("reads the v2 record fields", () => {
    const bound = evidenceCheck({ ...BASE, target_binding: "bound", evidence_verified: true } as unknown as Proof);
    expect(bound.binding).toBe("bound");
    expect(bound.verified).toBe(true);
    const refused = evidenceCheck({ ...BASE, target_binding: "refused:digest_mode", evidence_verified: false } as unknown as Proof);
    expect(refused.binding).toBe("refused:digest_mode");
    expect(refused.verified).toBe(false);
  });
  it("reports unknown rather than defaulting to a clean bill", () => {
    const check = evidenceCheck(BASE);
    expect(check.binding).toBe("unknown");
    expect(check.verified).toBe(false);
  });
});
