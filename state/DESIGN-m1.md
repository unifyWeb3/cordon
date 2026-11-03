# DESIGN-m1 — Cordon v2 (verified adjudication)

Written before code. Base: `baseline-accepted`. Companion docs: `MILESTONE-PLAN.md` (scope),
`AUDIT-M1.md` (limits), `MEMORY.md` (landmines).

## Threat model, in one line

Consensus is tier-2 judgement by majority-of-validators over *stable fields* of one transaction.
This milestone does not raise that tier; it removes the two ways the accepted build let a caller
or a leader put words in the record's mouth.

## What v2 adds

| # | Change | Closes | Anchor |
|---|---|---|---|
| 1 | `validator_fn` compares `verdict` **and** `digest_signature()` | leader-fabricated evidence | Audit #5 |
| 2 | target mismatch short-circuits in `leader_fn`, `exec_prompt` never called | model-dependent downgrade | Audit #4 |
| 3 | any non-`jsonrpc` record downgraded to `INSUFFICIENT_EVIDENCE`, recorded | judgement from submitter-supplied evidence | Audit #6 |
| 4 | `evidence_url` ignored in `jsonrpc` mode | submitter SSRF from an untrusted field | Audit #7 |
| 5 | `case_id` / `target` / `tx_hash` validated before any storage write | state about arbitrary strings | Audit #8 |
| 6 | `active_freeze_by_target`: one live freeze per target in the IC | parallel arms from resubmission | Audit #9 |
| 7 | `verdict_bundle(case_id)`: one canonical integration object | two-call integration surface | Plan D (folded in) |
| 8 | expiry observed live with a live owner key | expiry never measured | Audit #3 |
| 9 | `stats()` → `version`, `active_freezes` | version/branch visibility | Plan |
| 10 | addresses single-sourced + divergence check | 14 unpinned copies | Audit #11 |

Deliberately not changed: the enum; the equivalence principle; the anti-equivocation boundary
(no volatile field enters the digest); the RPC batching; the three-file freeze path
(IC → relay → pool); the bound `MAX_FREEZE_SECONDS=3600`; the off-chain delivery design.

## Data model

Storage dataclasses keep their names so v1 callers see the same API surface.

`Evidence` — unchanged fields. `signature` is now derived by the contract from normalized input
(and, post-consensus, assumed validator-checked; documented). `from_digest` unchanged except
normalization of the input it ingests is now applied in `derive_digest_from_rpc` and
`derive_digest`.

`Proof` — **new fields**, both strings so existing deserializers survive:

- `evidence_mode` — already present; semantics unchanged.
- `target_binding: str` — one of `bound` | `refused:target_mismatch` | `refused:digest_mode` |
  `refused:freeze_active` | `refused:evidence_unverified` (paranoia case) | `unverified`
  (not reached: a value is always set).
- `evidence_verified: bool` — set `True` only when the record passed both binding checks; the
  UI may render it as the check badge. It is not a third consensus: it is a record of which
  deterministic checks fired.
- `freeze_arm: str` — free text naming why the freeze did or did not arm (`armed_at`,
  `refused:...`). Optional; if it ships, the UI shows it verbatim.

Storage layout note: v1 deployments are not migrated (they remain readable at their address;
see "Migration"). New fields are added with defaults for any *future* partial deserialization.

`TreeMap[str, str]` new attr `active_freeze_by_target` — key: normalized `target`; value: the
case id holding the live arm. Reads are always filtered by `_window_closed(proof.expires_at)`;
a stale entry is treated as absent and overwritten on the next confirmation.

## Interface changes

Public views (unchanged): `is_frozen`, `seconds_remaining`, `list_cases`, `get_verdict`,
`get_evidence`, `stats`, `reap_expired`.

New view: `verdict_bundle(case_id) -> dict` returning

```
{
  "version": 2,
  "case_id": ..., "target": ..., "tx_hash": ...,
  "verdict": ..., "finalized": true, "expires_at": ..., "expires_at_epoch": <int>,
  "evidence_signature": ..., "evidence_mode": ..., "target_binding": ...,
  "submitted_at": ..., "contract": <this address>, "chain_id": 61999,
  "freeze_armed": bool, "active_freeze_case": <case_id or "">
}
```

`expires_at_epoch` is computed with the contract's own `_epoch`, so a consumer never needs a
second timestamp implementation. Errors: unknown case → same `UserError` as v1 views.

`stats()` gains `version` and `active_freezes` (count of non-stale arms). All v1 keys kept.

`submit_proof` — now validates before any state write (rule list below), resolves the evidence
URL from the constructor in `jsonrpc` mode, and **records** a refusal reason in the record.

## Behaviour and refusal rules

1. Shape checks (`submit_proof`): `case_id` matches `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`;
   `target` matches `^0x[0-9a-fA-F]{40}$` and is not `0x000…0`; `tx_hash` matches
   `^0x[0-9a-fA-F]{64}$`; `claim` is trimmed to 2000 chars and must be non-empty; required keys
   as v1. Every failure raises `UserError("invalid <field>: <rule>")`.
2. Mode rule (`_record`): if `evidence_mode != "jsonrpc"` and the verdict is `CONFIRMED_EXPLOIT`,
   verdict becomes `INSUFFICIENT_EVIDENCE`, `target_binding = "refused:digest_mode"`.
3. Binding rule (`leader_fn`): let `to` be the fetched destination (normalized lowercase). If
   `digest["tx_found"]` is True and `to` non-empty and `to != target.lower()`, return verdict
   `INSUFFICIENT_EVIDENCE` with rationale `"contract-target-binding: fetched tx did not touch the claimed target"`, `binding_refused="refused:target_mismatch"`, and no LLM call.
4. Consensus rule (`validator_fn`): require `leader_verdict` in enum; require digest present and
   `digest_signature(digest)` equal to the validator's own re-derived one; compare verdicts;
   rationale ignored. Any missing field → False.
5. Active-freeze rule (`_record`): before arming a freeze on `target`, read the active map;
   if the existing case's record is not window-closed, downgrade to `INSUFFICIENT_EVIDENCE`
   with `target_binding = "refused:freeze_active"`. On `reap_expired`/window closure clear the
   entry. An already-closed entry is replaced, not refused.
6. Paranoia rule: if the digest is missing/unparseable at record time, verdict becomes
   `INSUFFICIENT_EVIDENCE` with `refused:evidence_unverified`.
7. Expiry rule: only mode/binding-passed, window-armed records set `active_freeze_by_target`.
   `reap_expired` clears it; closing by time clears it on next read/arm.

## Anti-equivocation discipline (unchanged, re-stated)

Still dropped before consensus: block, gas, timestamps, raw logs, body, tx hash. Still kept:
selector, topic counts, value band, log band, status. Normalization is now applied to entropy
that differs by *casing* (`topics`, `status`, `to`), not by content. The digest signature
algorithm is unchanged, so v1's byte-identical digest theorem is inherited, not replaced; a test
asserts the same property for the normalized inputs.

## Migration story

v1 (`0x95be4d88…201`) stays live, read-only, and documented as the earlier version. No storage
migration is attempted: the schemas are not binary-compatible, and this repo never overwrites a
published deployment in place. The app and tools default to v2 after this milestone; every doc
copy names both addresses. `baseline-accepted` must always rebuild v1 byte-identically for
`gen_getContractCode` verification — the v1→v2 change is a file edit, so that property is pinned
by the tag, not by HEAD.

## Trust model, stated plainly

- **Single key still authorises one freeze** on the *pool* side. This milestone does not change
  that. The EVM attester set and MAX_WINDOW are unchanged. Only the IC-side adjudication got
  stricter.
- **The relay is still the delivery mechanism.** It can withhold an authorised freeze; it cannot
  choose a case, a target, a verdict or a deadline. Those are now also contract-enforced rather
  than conventional.
- **Evidence is now verified, not stored** — but only by *this contract's* validators under
  *their* majority. It is not a guarantee about public nodes' honesty.
- **A freeze in the IC is a deadline, not a delivery.** The two systems keep separate clocks by
  design; the copy says so.
- **`CONFIRMED_EXPLOIT` on the 2026-10-20 drain remains staged** (our own intentionally
  vulnerable pool, real but self-administered). It proves the path, not the silicon.
- **Expiry was observed on the IC only**, never on any EVM pool, in this milestone.
- **`genvm-lint`/`genlayer-test` pins unchanged**; the repo still uses genlayer-test 0.28.0 /
  linter 0.10.0 for the checked-in contract. Upgrade is a separate decision.

## Claims I will and will not make

**Will:** v2 verified-live lifecycle; evidence fingerprint checked by consensus; target binding
decided by contract code; digest mode cannot arm; malformed input cannot create state; one live
freeze per target; observed IC-side expiry; addresses divergence-checked.

**Will not:** new EVM deployment; pool-side expiry; M-of-N; any statement about a public
protocol; any statement that the relay cannot delay; any statement that the LLM is not involved
except where the binding/SSRF/mode rules apply.

## Red-team matrix (≥14)

| # | Attack | Handling | Test |
|---|---|---|---|
| R1 | Attestation sig replayed on another pool | unchanged from v1 (digest binds pool); documented | `test_attestation_digest.py` unchanged |
| R2 | Sig replayed on another chain | v1 unchanged; noted for Option A | same |
| R3 | Signature malleability (high-s) | attester-side strict `recover_signer` rejects; any v0 test already pins | `test_relay_attestation.py -k malleab` |
| R4 | Compromised minority of attesters | out of scope (M-of-N is Option A); stated | n/a — limit stated |
| R5 | Relay/owner manipulates attester set | attester set is constructor-set, no setters; IC has no attester concept | v1 `test_the_only_writers_of_frozenUntil_are_the_attested_path_and_unfreeze` |
| R6 | Expiry extension by re-arming | EVM pool rule unchanged; IC adds one-live-arm-per-target (rule 7) | new `test_active_freeze_refuses_second_arm` |
| R7 | Griefing with 1-wei exploit claims | freeze only arms on CONFIRMED about *that* target and only one live arm; IC-side is bounded | new `test_active_freeze_*` |
| R8 | Ordering / duplicate judgement of one tx | same tx resubmitted: second arm refused; `case_id` replay rejected | new + v1 `test_duplicate_case_id_is_rejected` |
| R9 | Malformed `target` / `tx_hash` / `case_id` | rejected before write (rule 1) | new parametrized tests |
| R10 | Claim text injects the model | contract bypass on mismatch; injection fixture still FALSE_REPORT; output enum-constrained | existing `test_injected_*`, new binding tests |
| R11 | Claim names address nobody called | deterministic refusal, no LLM | live control + `test_binding_*` |
| R12 | Leader fabricates `value/logs/to` in stored digest | validator compares `digest_signature()` (rule 4) | new `test_validator_rejects_mismatched_digest` |
| R13 | Stale live read | all live reads pinned to a block; verifier takes `--block`; no `latest` after a receipt | scripts unchanged, docs restated |
| R14 | SSRF via `evidence_url` in jsonrpc mode | caller field ignored in jsonrpc mode | new `test_evidence_url_is_ignored_in_jsonrpc_mode` |
| R15 | Digest-mode CONFIRMED used as freeze evidence | rule 3 downgrade | new `test_digest_mode_cannot_arm_a_freeze` |
| R16 | Two accepted freezes, one target, different case ids | rule 7 | new `test_second_live_arm_is_refused`; after warp, re-arm allowed |
| R17 | Consensus split (leader ok, validator recompute fails on casing) | normalization lowercases topics/status/to | new `test_digest_signature_stable_under_topic_case` |
| R18 | Missing/empty digest from leader | validator rule 4 → False | new `test_validator_rejects_empty_digest` |
| R19 | GenLayer RPC serves a 502/HTML wrapper | safe-reduce path already returns NOT_FOUND; consensus agrees on INSUFFICIENT | existing `test_bad_rpc_responses_degrade_without_raising` |
| R20 | v1 attestation replayed against v2 | v2 has no new acceptance rules on signatures; EVM unaffected | covered by v1 tests |

Every case is either a failing-before-the-change test, an unchanged-with-reason property, or an
explicitly documented limit. None is "can't happen".
