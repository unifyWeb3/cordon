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
| v2 contract | `0x<FILL-ADDRESS>` |
| Deploy tx | `0x<FILL-TX>` |
| Deployed by | fresh throwaway key `0xe8Cf601BB80c59da105e434Fab5dE10B001cC2e5` |
| Constructor | owner `0xe8Cf…2e5`, `evidence_url_template=""`, `evidence_mode="jsonrpc"`, `evidence_rpc_url=https://base-sepolia-rpc.publicnode.com` |
| Source == deployed | `sha256 <FILL>` == `gen_getContractCode` base64 sha256, byte-identical (see §5) |
| Deadline observation | ~180 s default window, restored to 3600 afterwards |

## Table of claims

| # | Claim | Commit | Test | Live evidence |
|---|---|---|---|---|
| 1 | Evidence fingerprint is checked by consensus, not just written by the leader | <FILL> | `test_validator_rejects_a_forged_digest`, `test_validator_rejects_a_digest_naming_a_different_pool`, `test_validator_rejects_a_missing_digest`, `test_validator_rejects_a_swapped_schema`, `test_validator_ignores_rationale` | <FILL> |
| 2 | ... | | | |

(FILL after live run.)

## Before/after, baseline-accepted vs milestone-1

| | baseline-accepted | milestone-1 (this branch) |
|---|---|---|
| Contract | v1 `contracts/emergency_halt.py` (tag) | v2, same file evolved |
| IC address | `0x95be4d8…8201` | **`<FILL>`** |
| Evidence verification | verdict only | verdict + fingerprint |
| Target binding | downgrade after model | deterministic refusal **before** model |
| Digest-mode freeze | possible from caller evidence | impossible (contract-level, recorded) |
| Submitter-SSRF `evidence_url` | honoured | ignored in jsonrpc mode |
| Input validation | none | case_id / target / tx_hash shape-checked |
| Per-target arming | many | one live arm per target |
| Integration surface | `get_verdict`, `get_evidence`, `is_frozen` | plus `verdict_bundle()` |
| Live expiry | never observed | observed 2026-11-03 |
| Tests | 215 | <FILL> |
| `stats()` | submits, freezes, cases, owner, template, default_freeze_seconds | + `version` (2) |
| Verified | source sha256 of v1 == live code | v2 likewise; both in `deploy/addresses.json` |

## Proven live on 2026-11-03 (Studionet)

| Step | Transaction / read | Result |
|---|---|---|
| Fresh GenLayer key funded | `sim_fundAccount(0xe8Cf…2e5, 1e18)` → `0x486b5d…37cd6` | balance `0xde0b6b3a7640000` |
| v2 deployed | `0x<FILL-TX>` | `<FILL>` |
| ... | | |

## Limits this milestone does not remove

Single attester on the EVM pool; relay can withhold (not forge) a freeze; expiry observed on
the IC only, not on any pool; staged exploit ≠ a public drain; consensus still minutes;
digest still blind to amounts; `genvm-lint` pins unchanged; `genlayer-test` 0.28.0 (genlayer-py
0.9.0) still required in tests.
