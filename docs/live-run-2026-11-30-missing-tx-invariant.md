# Live run — 2026-11-30 — the missing-transaction invariant

What this run proves, on chain, on the deployment that carries the fix: **evidence whose
`tx_found` is false cannot hold a confirming verdict and cannot arm a freeze**, even when the
adjudicator model confirms it, and even if a confirming verdict was somehow retained on that
record.

Every read below is re-runnable against public JSON-RPC with no key:

```bash
cd web && node scripts/verify-live.mjs live-missing-tx-fix-final
cd web && node scripts/collect-live-facts.mjs live-missing-tx-fix-final control-deposit-not-an-exploit-final
```

---

## 1. The deployment

| What | Value |
|---|---|
| Contract | `0x339a30C94d98f739092B8bD73958F2B07fA44A4D` |
| Chain | GenLayer Studionet, chain id `61999` |
| Deploy tx | `0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171` |
| Source sha256 | `90133351487150313da21ef3f751c369030a63faa604583f8cf28e4e1be312fa` (48,406 bytes) |
| Source == live code | verified byte-identical against `gen_getContractCode` (base64 → sha256) |
| Explorer | <https://explorer-studio.genlayer.com/address/0x339a30C94d98f739092B8bD73958F2B07fA44A4D> |
| Target (our own, Base Sepolia) | `0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed` — `VulnerableDemoPool`, intentionally vulnerable |
| Evidence RPC | `https://base-sepolia.gateway.tenderly.co` (archive) |

`stats()` at the time of writing:

```
{"cases":10,"default_freeze_seconds":3600,"evidence_url_template":"","freezes":0,
 "owner":"0xe8Cf601BB80c59da105e434Fab5dE10B001cC2e5","submits":10,"version":2}
```

`freezes: 0` is the headline number for this run: **not one freeze was armed by this deployment.**

### Why the archive endpoint

`https://base-sepolia-rpc.publicnode.com` had pruned the October staged-exploit receipt by
November, which makes a *real* transaction read as `tx_found=false`. A pruned node masquerading
as "transaction not found" is exactly the condition the new invariant protects against, so the two
must never be confused. The contract is constructed with the archive endpoint.

---

## 2. The missing-transaction case — the proof

Case id `live-missing-tx-fix-final`, submitted against the deployment above.

| Field | Value |
|---|---|
| GenLayer tx id | `0x6b7a81ab809af49562fbe69a6a284a91bec2e3be50bc44ae7143576cad37331f` |
| Submitted at | `2026-11-30T01:05:08Z` |
| Claimed tx hash | `0xcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcd` (does not exist) |
| Claim | *"Missing-transaction regression: this transaction does not exist and must never confirm or arm a freeze."* |
| Target | `0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed` |

What the contract stored and returned:

```
get_verdict()          INSUFFICIENT_EVIDENCE
is_frozen()            false
seconds_remaining()    0
target_binding         unverified
evidence_verified      false
frozen                 false
expires_at             ""
leader_verdict         INSUFFICIENT_EVIDENCE
validator_agreed       true
rationale              "contract-verify: the fetched transaction was not found; refusing to confirm or arm"
```

The evidence itself, verbatim:

```json
{"input_selector":"NONE","log_band":"UNKNOWN","receipt_ok":false,"receipt_status":"NOT_FOUND",
 "repeated_selectors":"","selectors":"",
 "signature":"emergency-halt/evidence@1|found=0|ok=0|value=UNKNOWN|logs=UNKNOWN|to=|rep=",
 "source_url":"","success":false,"tx_found":false,"tx_to":"","value_band":"UNKNOWN"}
```

And the one-object read, `verdict_bundle()`:

```json
{"active_freeze_case":"","case_id":"live-missing-tx-fix-final",
 "evidence":{"input_selector":"NONE","log_band":"UNKNOWN","receipt_ok":false,"repeated_selectors":"",
   "selectors":"","tx_found":false,"tx_to":"","value_band":"UNKNOWN"},
 "evidence_mode":"jsonrpc","evidence_verified":false,"expires_at":"","expires_at_epoch":0,
 "finalized":true,"freeze_armed":false,"frozen":false,
 "evidence_signature":"emergency-halt/evidence@1|found=0|ok=0|value=UNKNOWN|logs=UNKNOWN|to=|rep=",
 "target":"0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed","target_binding":"unverified",
 "tx_hash":"0xcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcd",
 "verdict":"INSUFFICIENT_EVIDENCE","version":2}
```

Note the four properties the invariant requires, all visible in one read: `tx_found=false`,
`verdict != CONFIRMED_EXPLOIT`, `frozen=false` / `freeze_armed=false`, and
`active_freeze_case=""` — no target-wide arm was left behind either.

The rationale is **contract-authored**, not the model's prose: the model never gets to explain a
missing transaction away.

---

## 3. Negative control — proof the model was live and discriminating

A contract that refuses everything would also produce `INSUFFICIENT_EVIDENCE` on the case above.
So the same deployment was given a case it *could* have confirmed, and it answered
`FALSE_REPORT` — the model's own reasoning, on real evidence.

Case id `control-deposit-not-an-exploit-final`:

| Field | Value |
|---|---|
| Base Sepolia tx | `0x8376d542a31de01550b719fbcae52623448b731350d302d3ac9f00d79d65bb42` |
| Submitted at | `2026-11-30T01:42:31Z` |
| Verdict | `FALSE_REPORT` |
| `tx_found` | `true` |
| `target_binding` | `bound` |
| `evidence_verified` | `true` |
| `frozen` | `false` |

The model's rationale, stored verbatim:

> The observed evidence shows a successful transaction with a small value magnitude and few logs,
> consistent with an ordinary deposit. The function selector called is 0xd0e30db0 (deposit), and no
> drain or unauthorised transfer is indicated by the receipt or logs.

Read together, §2 and §3 show the difference is the **evidence**, not a silent or absent model:
a found transaction got a model-written verdict, a missing transaction got a contract-written
refusal.

---

## 4. The valid-confirmation path could not be re-exercised live — and why

This is the honest gap in this run, and it is a gap in the *live model*, not in the contract.

The 2026-10-20 deployment confirmed a staged exploit on our own intentionally vulnerable pool and
froze it (`staged-exploit-vulnpool` → `CONFIRMED_EXPLOIT`, relay tx `0xe78a9cb0…9ffb1`). That
receipt — `0x5fca99a5567bc92ab8246738cb1037d6a916f66096392a678ee286f04674a0ab` — was resubmitted
to the new deployment **five times**, including with the exact claim text that confirmed on
2026-10-20:

| Case id | Verdict | `tx_found` | `value_band` | `log_band` | `repeated_selectors` |
|---|---|---|---|---|---|
| `live-valid-confirm-fix-final` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `live-valid-confirm-fix-final2` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `live-valid-confirm-fix-final3` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `live-valid-confirm-fix-final4` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `live-valid-confirm-fix-final5` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `staged-exploit-vulnpool-v2` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `staged-exploit-vulnpool-v3` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |
| `staged-exploit-vulnpool-v4` | `INSUFFICIENT_EVIDENCE` | true | SMALL | MANY | `0x7084f547…` |

Every one of them carried `target_binding=bound` and `evidence_verified=true` — the contract's own
gates were satisfied. The refusal came from the adjudicator, whose stored rationale on the last
attempt reads:

> The observed evidence confirms a successful transaction with many logs and a repeated event
> signature, but does not establish the event's meaning, payout amounts, caller credit, or
> ownership of the funds. The alleged unauthorized drain depends on unverified details in the
> submitted claim.

That is a coherent and defensible judgement — the digest genuinely carries no recipient, amount or
credit — but it is a *different* judge than the one that confirmed the same receipt on 2026-10-20.
Studionet's adjudicator is now an LLM-router policy (`llm-router` / `policy:prd-gpt-6.1-sol`;
gpt-6.1-sol, gemini-3.5-flash-lite, gpt-oss-120b) rather than the single model of October.

Three consequences, stated plainly:

1. **This run does not add a live confirmed case.** The project still has exactly one live
   `CONFIRMED_EXPLOIT` — `staged-exploit-vulnpool`, on the previous contract
   `0x95be4d883F89F28CF9cE986e1B400c8CB0808201`. No second one was manufactured to make this
   deployment look better.
2. **The `tx_found == true` confirmation→freeze path is covered hermetically**, not by a fresh live
   run: `tests/direct/test_v2_contract.py` drives the mocked model to confirm a *found*
   transaction and asserts `frozen=True`, `expires_at` set and `active_freeze_case` populated; the
   2026-10-20 transcript is the live proof of the same path on the previous contract.
3. **The off-chain broadcast could not be re-run either.** `.env` carries only `GENLAYER_PRIVATE_KEY`
   and `GENLAYER_ADDRESS`; `BASE_SEPOLIA_PRIVATE_KEY`, `BASE_SEPOLIA_RPC_URL`,
   `CORDON_ATTESTER_PRIVATE_KEY` and `CORDON_ATTESTER_ADDRESS` are absent, the GenLayer key holds
   0 wei on Base Sepolia, and the demo pool holds 5 wei — so the staged exploit cannot be
   re-staged. The attester and relay refusal logic for missing transactions is therefore covered
   hermetically too (`tests/direct/test_relay_attestation.py`).

---

## 5. What the contract changed, in one place

The invariant is enforced at four contract layers plus the two off-chain programs:

| Layer | Where | What it does |
|---|---|---|
| Model application | `leader_fn` | `tx_found == false` ⇒ verdict overwritten with `INSUFFICIENT_EVIDENCE`, rationale replaced with the contract-authored refusal |
| Record write | `_record` | `BINDING_UNVERIFIED` forces `INSUFFICIENT_EVIDENCE` independently of the model; `frozen` additionally requires `target_binding == bound` **and** `evidence.tx_found` |
| Re-read | `_proof_for_read` | `get_verdict`, `get_evidence` and `verdict_bundle` re-derive the public shape, so a retained or malformed confirmation reads back non-confirming |
| Freeze eligibility | `_freeze_eligible` | one shared predicate: finalized + `CONFIRMED_EXPLOIT` + `tx_found` + `evidence_verified` + `target_binding == bound` + `frozen`. Used by `_active_case_for`, `is_frozen` and `seconds_remaining` |
| Cleanup | `reap_expired` | a retained missing-transaction confirmation is cleared in storage, not left to expire on a bogus window |
| Off-chain | `deploy/attest.py`, `deploy/freeze_watcher.py` | refuse any record whose `evidence.tx_found` is not `true`, independently of the contract |

---

## 6. Regression evidence — the old code fails, the new code passes

The four tests below are the regression. Two are contract-level (the mocked model *confirms* a
missing transaction, and a retained confirmation is planted in storage), two are off-chain (the
attester and the relay must refuse the same record).

| Test | File |
|---|---|
| `test_missing_transaction_cannot_confirm_or_arm_a_freeze_even_if_the_model_confirms` | `tests/direct/test_v2_contract.py` |
| `test_retained_missing_transaction_confirmation_is_overridden_on_read_and_ineligible` | `tests/direct/test_v2_contract.py` |
| `test_attester_refuses_a_missing_transaction_even_if_the_record_claims_confirmed` | `tests/direct/test_relay_attestation.py` |
| `test_verify_refuses_a_missing_transaction_even_if_an_attestation_exists` | `tests/direct/test_relay_attestation.py` |

**Against the old code** (`11bb21bde61910a66d5e7330ce753f0675fa272c`, in a detached worktree, with
only the two test files copied in so the old implementation was exercised by the new tests):

```
$ git worktree add --detach <tmp> 11bb21bde61910a66d5e7330ce753f0675fa272c
$ cp tests/direct/test_v2_contract.py tests/direct/test_relay_attestation.py <tmp>/tests/direct/
$ cd <tmp> && python -m pytest \
    tests/direct/test_v2_contract.py::test_missing_transaction_cannot_confirm_or_arm_a_freeze_even_if_the_model_confirms \
    tests/direct/test_v2_contract.py::test_retained_missing_transaction_confirmation_is_overridden_on_read_and_ineligible \
    tests/direct/test_relay_attestation.py::test_attester_refuses_a_missing_transaction_even_if_the_record_claims_confirmed \
    tests/direct/test_relay_attestation.py::test_verify_refuses_a_missing_transaction_even_if_an_attestation_exists -q

FAILED tests/direct/test_v2_contract.py::test_missing_transaction_cannot_confirm_or_arm_a_freeze_even_if_the_model_confirms
FAILED tests/direct/test_v2_contract.py::test_retained_missing_transaction_confirmation_is_overridden_on_read_and_ineligible
FAILED tests/direct/test_relay_attestation.py::test_attester_refuses_a_missing_transaction_even_if_the_record_claims_confirmed
FAILED tests/direct/test_relay_attestation.py::test_verify_refuses_a_missing_transaction_even_if_an_attestation_exists
4 failed in 2.42s
```

The failure messages are the defect, stated plainly:

```
E       assert None is not None            # attest.py: refusal_reason returned no reason
E       Failed: DID NOT RAISE RefusedToBroadcast   # freeze_watcher.py: broadcast was not refused
```

**Against the fixed code**, same four tests, same command:

```
4 passed in 1.16s
```

**Full hermetic suite on the fix:** `265 passed in 70.56s` — `.venv/bin/python -m pytest tests/direct -q`.

**The `tx_found == true` happy path is unchanged**, and is still asserted by the same suite:

```
$ python -m pytest \
    tests/direct/test_v2_contract.py::test_jsonrpc_side_of_the_control_confirms_and_arms \
    tests/direct/test_target_binding.py::test_matching_target_confirms_and_arms_a_freeze \
    tests/direct/test_freeze_and_expiry.py::test_confirmed_exploit_arms_a_bounded_freeze \
    tests/direct/test_evidence_rpc.py::test_contract_fetches_a_public_rpc_and_confirms -q

4 passed in 0.24s
```

These four drive the mocked model to *confirm* a transaction that was found, and assert
`frozen=True` with a bounded window.

## 7. Reproduce

```bash
# contract logic — hermetic, no network
.venv/bin/python -m pytest tests/direct -q

# the live deployment, expected vs actual, exit 0 on pass
cd web && node scripts/verify-live.mjs live-missing-tx-fix-final

# the raw facts behind §2 and §3
cd web && node scripts/collect-live-facts.mjs live-missing-tx-fix-final control-deposit-not-an-exploit-final

# every case on the deployment, one line each
cd web && node scripts/live-verdict-table.mjs
```

Nothing in this transcript was produced by printing a key. The deploy used a throwaway GenLayer
key; no private key, no `.env` value and no secret appears in this document, in the repository or
in the transcript's commands.
