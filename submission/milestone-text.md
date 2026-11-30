cordon — milestone 1, verified adjudication

Repo: github.com/unifyWeb3/cordon
Baseline: tag baseline-accepted (238be54) — v1 deployed at 0x95be4d883F89F28CF9cE986e1B400c8CB0808201, source sha256 813dc8972406b195be14980e2b9ddf22d9276372837d8beb66339d7ec924be96, proven byte-identical to the live contract via gen_getContractCode.
Current: v2 + missing-transaction invariant deployed at 0x339a30C94d98f739092B8bD73958F2B07fA44A4D (Studionet 61999), deploy tx 0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171, source sha256 90133351487150313da21ef3f751c369030a63faa604583f8cf28e4e1be312fa (48,406 bytes), proven byte-identical via gen_getContractCode.

## Detailed

1. Consensus now checks verdict + digest fingerprint — same verdict + different digest → consensus stall; rationale never compared.
2. Pre-model target-binding gate — mismatch before model call → INSUFFICIENT_EVIDENCE with fixed rationale, model never invoked.
3. Digest mode cannot arm a freeze — any record with evidence_mode != "jsonrpc" and verdict == CONFIRMED_EXPLOIT downgraded to INSUFFICIENT_EVIDENCE at record layer; target_binding = "refused:digest_mode" stored on proof.
4. Submitter SSRF removed in jsonrpc mode — evidence_url field ignored; contract fetches from constructor-configured evidence_rpc_url only.
5. Input validation before any write — case_id matches ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$; target matches ^0x[0-9a-fA-F]{40}$ (not zero); tx_hash matches ^0x[0-9a-fA-F]{64}$; claim trimmed to 2000 chars, must be non-empty.
6. One live freeze per target — active_freeze_by_target TreeMap; second arm for same target refused (refused:freeze_active); slot clears on reap_expired or window closure.
7. verdict_bundle() — one canonical read-only object (version, case_id, target, tx_hash, verdict, finalized, frozen, expires_at_epoch, target_binding, evidence_verified, active_freeze_case, evidence fingerprint) for protocols/relays/auditors; stats() now reports version=2.
8. Live expiry observed 2026-11-03 — 180 s window watched; is_frozen() read true then false at pinned block read; reap_expired returned true; state restored to 3600 s default thereafter.
9. Address governance via deploy/addresses.json — scripts/check_addresses.py enforces divergence; dated transcripts (docs/live-run-*.md) left untouched.
10. Missing-transaction invariant (2026-11-30) — evidence with tx_found false can never hold a confirming verdict and can never arm a freeze. Enforced at model application, record write, re-read and freeze eligibility; a retained confirmation is cleared in storage; the off-chain attester and relay refuse the same record independently. Live case live-missing-tx-fix-final → INSUFFICIENT_EVIDENCE, frozen=false, deploy 0x339a30C9…4A4D.
11. Known limits: single EVM attester (one key); relay can withhold but not forge freeze; expiry observed on IC only, not pool; staged exploit is our own deliberately vulnerable testnet pool, labelled staged; consensus still minutes; digest still cannot see amounts; genlayer-test 0.28.0 (genlayer-py 0.9.0) and genvm-linter pins unchanged.

## Lowercase (<1000 chars)

cordon milestone 1 verified adjudication baseline-accepted 238be54 v1 sha256 813dc8972406b195be14980e2b9ddf22d9276372837d8beb66339d7ec924be96 gen_getContractCode consensus verdict target-binding one-freeze-per-target verdict_bundle expiry observed 2026-11-03 addresses single-sourced check_addresses python 265 tests pass tsc next build pass missing-transaction invariant tx_found-false never confirms never arms freeze live 0x339a30c9 4a4d