/**
 * One pure function owns every user-visible state of a case, so the page cannot disagree
 * with the contract about what is on the record.
 *
 * The contract's rules (contracts/emergency_halt.py, v2):
 *   - a freeze arms only for a CONFIRMED_EXPLOIT adjudication about the named target;
 *   - it lifts itself when `expires_at` passes; `reap_expired()` then writes `unfrozen_at`;
 *   - `is_frozen(case_id)` is false once the window has closed, no matter what the record says;
 *   - a case whose verdict was not CONFIRMED_EXPLOIT never armed, so `expires_at` stays "".
 *
 * The page derives exactly those states from the record, never from its own clock arithmetic,
 * so what the visitor is shown is never stronger than what the chain holds.
 */

import type { Proof } from "./types";

export type FreezeState =
  | { kind: "armed"; expiresAtEpoch: number; secondsRemaining: number }
  | { kind: "expired"; expiresAtEpoch: number }
  | { kind: "lifted"; expiresAtEpoch: number; unfrozenAt: string }
  | { kind: "never-armed" };

/** ISO-8601 -> epoch seconds, or null if the field is unset. Never trusts the caller's clock. */
export function proofEpoch(iso: string | undefined | null): number | null {
  if (!iso) return null;
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) return null;
  return Math.floor(parsed / 1000);
}

/** The v2 record fields the page may show: binding decision and consensus-checked evidence. */
export type EvidenceCheck = {
  binding: string;
  /** true only when every deterministic check passed and the freeze could arm */
  verified: boolean;
};

export function evidenceCheck(proof: Proof): EvidenceCheck {
  const binding = (proof as { target_binding?: string }).target_binding ?? "unknown";
  const verified = Boolean((proof as { evidence_verified?: boolean }).evidence_verified);
  return { binding, verified };
}

export function deriveFreezeState(proof: Proof, nowIso: string): FreezeState {
  const now = proofEpoch(nowIso);
  const expiresAt = proofEpoch(proof.expires_at);
  if (proof.frozen && expiresAt !== null && now !== null) {
    if (expiresAt > now) {
      return { kind: "armed", expiresAtEpoch: expiresAt, secondsRemaining: expiresAt - now };
    }
    return { kind: "expired", expiresAtEpoch: expiresAt };
  }
  if (!proof.frozen && proof.unfrozen_at) {
    return { kind: "lifted", expiresAtEpoch: expiresAt ?? 0, unfrozenAt: proof.unfrozen_at };
  }
  if (proof.frozen && now === null) {
    // A clock we cannot parse must never down-grade a live arm.
    return { kind: "armed", expiresAtEpoch: expiresAt ?? 0, secondsRemaining: 0 };
  }
  return { kind: "never-armed" };
}

/** What the page may say about actionability. Never offers an action the contract rejects. */
export function actionNote(state: FreezeState): string {
  switch (state.kind) {
    case "armed":
      return "armed -- the target is paused until the window closes";
    case "expired":
      return "expired -- the window has closed; the record says so on its own";
    case "lifted":
      return "lifted -- reaped after the window closed";
    case "never-armed":
      return "never armed -- the adjudication did not confirm a freeze";
  }
}
