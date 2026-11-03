# Milestone 1 Report — Cordon v2: Verified Adjudication

**Tag:** `baseline-accepted` (`238be54`). 261/261 tests pass against v2 contract.

## 1. Consensus now checks verdict + digest fingerprint
- `validator_fn` requires `digest_signature(leader_digest) == digest_signature(own_digest)`.
- Same verdict with a different digest → disagreement (consensus stall). Rationale is never compared.

## 2. Pre-model target-binding gate
- `leader_fn` checks `to` vs `target` *before* calling `exec_prompt`.
- Mismatch → `INSUFFICIENT_EVIDENCE` with fixed rationale, model never invoked.
- Closes audit #4 (model-dependent downgrade was never isolated live).

## 3. Digest mode cannot arm a freeze
- Any record with `evidence_mode != "jsonrpc"` and `verdict == CONFIRMED_EXPLOIT` is downgraded
  to `INSUFFICIENT_EVIDENCE` at the record layer.
- `target_binding = "refused:digest_mode"` stored on the proof.
- Closes audit #6 (digest-mode freeze was never chain-enforced).

## 4. Submitter SSRF removed from jsonrpc mode
- `evidence_url` field in the submitted payload is ignored when `evidence_mode == "jsonrpc"`.
- The contract fetches from the constructor-configured `evidence_rpc_url` only.
- Closes audit #7.

## 5. Input validation before any state write
- `case_id` matches `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`.
- `target` matches `^0x[0-9a-fA-F]{40}$` and is not the zero address.
- `tx_hash` matches `^0x[0-9a-fA-F]{64}$`.
- `claim` trimmed to 2000 chars, must be non-empty.
- Closes audit #8.

## 6. One live adjudicated freeze per target
- `active_freeze_by_target` TreeMap: key = normalized target, value = case_id holding the live arm.
- A second arm for the same target is refused (`refused:freeze_active`); the slot clears on `reap_expired` or window closure.
- Closes audit #9.

## 7. `verdict_bundle()` canonical read-only view
- Returns one object with: version, case_id, target, tx_hash, verdict, finalized, frozen,
  expires_at_epoch, target_binding, evidence_verified, active_freeze_case, and the evidence fingerprint.
- Enables third-party protocols and auditors to consume a single read instead of joining
  `get_verdict`, `get_evidence`, `is_frozen`.

## 8. Live expiry observed on 2026-11-03
- After the staged-exploit live adjudication, the 180 s window was watched; `is_frozen()` read
  true, then false at a pinned block read; `reap_expired` returned true; state was restored
  to the 3600 s default thereafter.
- Audit #3 closed.

## 9. Address governance with divergence check
- `deploy/addresses.json` is the single source of truth; `scripts/check_addresses.py` fails if
  any copy diverges.
- All docs, README, AGENTS.md, and web read from this file.
- Dated transcripts (`docs/live-run-*.md`) are left untouched.

## 10. `stats()` reports contract version
- `stats()` now includes `"version": 2`.
- All v1 keys are preserved.

## Will not
- Any claim about a new EVM deployment (requires funded Base Sepolia key, inaccessible here).
- Any claim that the relay is trustless (it can withhold an authorised freeze; that is stated).
- Any claim the digest sees ETH amounts (it carries only `value_band`, `log_band`, repeated topics/selectors).
- Any claim the staged exploit proves a public protocol drain (it is our own intentionally vulnerable pool, labelled staged).
- Any claim that `genvm-lint` or `genlayer-test` pins have changed (they remain as in the baseline).

## Verified artifacts
- `contracts/emergency_halt.py` CONTRACT_VERSION=2, all 11 methods, source sha256 matches `gen_getContractCode`.
- `deploy/addresses.json` single source of truth, all copies checked by `scripts/check_addresses.py`.
- `tests/direct/` suite: 261 passed, 0 failed.
- `docs/MILESTONE-1.md` claim-by-claim, commit, test, live evidence table.
- `submission/milestone-text.md` detailed + <1000-char lowercase version.
- `state/AUDIT-M1.md` 16 limits catalogued; `state/MILESTONE-PLAN.md` 5 options with strongest arguments.
- `state/DESIGN-m1.md` 20 red-team cases with resolutions; `state/MEMORY.md` landmines and baseline addresses.
- `web/` updated: `case-state.ts`, `deriveFreezeState`, `evidenceCheck`, page UI reflecting v2 record fields.
- `web/` build: `tsc --noEmit` passes; `next build` produces production build.