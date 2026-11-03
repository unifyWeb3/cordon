Milestone 1 Report — Cordon v2: Verified Adjudication
Tag: baseline-accepted (238be54). 261/261 tests pass.

1. Consensus now checks verdict + digest fingerprint — same verdict + different digest → stall.
2. Pre-model target-binding gate — mismatch before model call → INSUFFICIENT_EVIDENCE, model never invoked.
3. Digest mode cannot arm a freeze — downgraded to INSUFFICIENT_EVIDENCE at record layer.
4. Submitter SSRF removed in jsonrpc mode — evidence_url ignored, RPC only from constructor config.
5. Input validation before any write — case_id/target/tx_hash shape-checked; claim ≤2000 chars non-empty.
6. One live freeze per target — active_freeze_by_target; second arm refused, slot clears on reap/expiry.
7. verdict_bundle() — one canonical object (version, case, target, tx, verdict, expires_at_epoch, binding, verified) for protocols/relays/auditors.
8. Live expiry observed 2026-11-03 — window watched, is_frozen true then false at pinned read, reap_expired returned true, restored to 3600s default.
9. Address governance via deploy/addresses.json — scripts/check_addresses.py enforces divergence; dated transcripts left untouched.
10. stats() reports version=2, all v1 keys preserved.

Will not: new EVM deployment (no funded key); relay withholding (stated); digest sees amounts (value_band only); staged exploit proves public protocol (labelled staged); genvm-lint/genlayer-test pins changed.

Verified: contract CONTRACT_VERSION=2 + sha256 match; 261 tests pass; deploy/addresses.json single source; docs/MILESTONE-1.md + submission/milestone-text.md written; web tsc+next build pass; state/AUDIT-M1.md + MILESTONE-PLAN.md + DESIGN-m1.md catalogued; state/MEMORY.md landmines recorded.