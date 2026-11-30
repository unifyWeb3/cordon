# Milestone 1 — verified adjudication (Cordon v2)

Every claim on this page names the commit, the test, and the live transaction that proves it.
The accepted baseline is tagged `baseline-accepted` (`238be54a41e83056904e12dc8765d46fc976288c`).
Nothing in this milestone restates the accepted submission; it is a delta, measured against it.

## The change in one paragraph

Cordon v2 makes the contract *verify* what it stores. Consensus now agrees on the verdict **and**
on a fingerprint of the stable-field evidence; the target-binding check runs in the leader before
any model call and, on a mismatch, refuses with a contract-authored rationale, so the model is
never consulted; a verdict produced from submitter-supplied evidence can no longer arm a freeze;
malformed input cannot reach storage; and at most one live adjudicated freeze exists per target in
the contract at any time. A new read-only `verdict_bundle()` exposes the record as one object for
a protocol, relay or auditor. All of this is the same project evolved — no rebrand, no restart —
and the accepted v1 remains documented as the earlier version at its address.

## New deployment (Studionet, chain 61999)

| What | Value |
|---|---|
| v2 contract | `0x339a30C94d98f739092B8bD73958F2B07fA44A4D` |
| Deploy tx | `0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171` |
| Deployed by | fresh throwaway key `0xe8Cf601BB80c59da105e434Fab5dE10B001cC2e5` |
| Constructor | owner `0xe8Cf…2e5`, `evidence_url_template=""`, `evidence_mode="jsonrpc"`, `evidence_rpc_url=https://base-sepolia.gateway.tenderly.co` |
| Source == deployed | `sha256 90133351487150313da21ef3f751c369030a63faa604583f8cf28e4e1be312fa` (48,406 bytes) == `gen_getContractCode` base64 sha256, byte-identical |
| Deadline observation | ~180 s default window, restored to 3600 afterwards |

The evidence RPC is the **archive** endpoint. The public publicnode endpoint pruned the October
staged receipt by November, which makes a real transaction read as missing; a pruned node
masquerading as "not found" is the exact condition the missing-transaction invariant protects
against, so the two must not be confused.

## Table of claims

| # | Claim | Test | Live evidence |
|---|---|---|---|
| 1 | Evidence fingerprint is checked by consensus, not just written by the leader | `test_validator_rejects_a_forged_digest`, `test_validator_rejects_a_digest_naming_a_different_pool`, `test_validator_rejects_a_missing_digest`, `test_validator_rejects_a_swapped_schema`, `test_validator_ignores_rationale` | digest is compared on-chain by every validator; the stored `evidence_signature` is readable on the live contract |
| 2 | A transaction that did not touch the named target is refused **before** the model is asked | `tests/direct/test_target_binding.py` | case `control-deposit-not-an-exploit-final` → `FALSE_REPORT`, `frozen=false` |
| 3 | Evidence for a transaction that was **not found** can never hold a confirming verdict and can never arm a freeze — at model application, record write, re-read and freeze eligibility | `test_missing_transaction_cannot_confirm_or_arm_a_freeze_even_if_the_model_confirms`, `test_retained_missing_transaction_confirmation_is_overridden_on_read_and_ineligible` | case `live-missing-tx-fix-final`, GenLayer tx `0x6b7a81ab809af49562fbe69a6a284a91bec2e3be50bc44ae7143576cad37331f`: `INSUFFICIENT_EVIDENCE`, `frozen=false`, rationale *"the fetched transaction was not found; refusing to confirm or arm"* |
| 4 | The off-chain attester and relay refuse the same record independently | `test_attester_refuses_a_missing_transaction_even_if_the_record_claims_confirmed`, `test_verify_refuses_a_missing_transaction_even_if_an_attestation_exists` | — (off-chain, hermetic) |
| 5 | `tx_found == true` with a confirming verdict still arms the freeze | `tests/direct/test_v2_contract.py` (`rpc-side` case), `tests/direct/test_freeze_and_expiry.py` | live on the v1 contract 2026-10-20 (`staged-exploit-vulnpool` → `CONFIRMED_EXPLOIT`, relay tx `0xe78a9cb0…9ffb1`) |

Claim 5 could not be re-exercised live on the current deployment: Studionet's adjudicator changed
after 2026-10-20 (it is now an LLM-router policy rather than the model that confirmed the receipt),
and five attempts against the same receipt returned `INSUFFICIENT_EVIDENCE`. The model asks for
recipients, amounts and credits the digest structurally does not carry. That is a live-model
limitation, not a contract defect, and it was not worked around by manufacturing a new confirmed
case. The project still has exactly one live `CONFIRMED_EXPLOIT`, on the v1 contract.

## Before/after, baseline-accepted vs milestone-1

| | baseline-accepted | milestone-1 (this branch) |
|---|---|---|
| Contract | v1 `contracts/emergency_halt.py` (tag) | v2, same file evolved |
| IC address | `0x95be4d8…8201` | **`0x339a30C9…4A4D`** |
| Evidence verification | verdict only | verdict + fingerprint |
| Target binding | downgrade after model | deterministic refusal **before** model |
| Missing transaction | could retain a confirming verdict | forced `INSUFFICIENT_EVIDENCE` at every layer; cannot arm |
| Digest-mode freeze | possible from caller evidence | impossible (contract-level, recorded) |
| Submitter-SSRF `evidence_url` | honoured | ignored in jsonrpc mode |
| Input validation | none | case_id / target / tx_hash shape-checked |
| Per-target arming | many | one live arm per target |
| Integration surface | `get_verdict`, `get_evidence`, `is_frozen` | plus `verdict_bundle()` |
| Live expiry | never observed | observed 2026-11-03 |
| Tests | 215 | 265 |
| `stats()` | submits, freezes, cases, owner, template, default_freeze_seconds | + `version` (2) |
| Verified | source sha256 of v1 == live code | v2 likewise; both in `deploy/addresses.json` |

## Proven live on 2026-11-30 (Studionet)

| Step | Transaction / read | Result |
|---|---|---|
| v2 deployed | `0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171` | contract `0x339a30C9…4A4D` |
| Source == live code | `gen_getContractCode` base64 → sha256 | `901333…12fa`, byte-identical to the 48,406-byte source |
| Missing-transaction case submitted | GenLayer tx `0x6b7a81ab809af49562fbe69a6a284a91bec2e3be50bc44ae7143576cad37331f` | `INSUFFICIENT_EVIDENCE`, `frozen=false`, rationale *"the fetched transaction was not found; refusing to confirm or arm"* |
| Negative control submitted | `control-deposit-not-an-exploit-final` | `FALSE_REPORT` — the model was live and discriminating, so the refusal above came from the contract |
| Public read verified | `cd web && node scripts/verify-live.mjs` | exit 0 |

## Limits this milestone does not remove

Single attester on the EVM pool; relay can withhold (not forge) a freeze; expiry observed on
the IC only, not on any pool; staged exploit ≠ a public drain; consensus still minutes;
digest still blind to amounts; `genvm-lint` pins unchanged; `genlayer-test` 0.28.0 (genlayer-py
0.9.0) still required in tests.
