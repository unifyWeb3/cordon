# Memory — durable decisions and constraints

Updated 2026-10-20.

## 2026-10-20 (run 3) — a real exploit, a live `CONFIRMED_EXPLOIT`, and a live attested freeze

Read this first. Transcript with every hash and re-verification commands:
`docs/live-run-2026-10-20-confirmed.md`. Design: `state/DESIGN-live.md`. The run-2 section below is
**not deleted**: it remains true for `HaltablePool`, and it is the record of the negative result.
This run used a different, deliberately vulnerable target.

### Result in one paragraph

A zero-deposit caller drained another depositor's 0.00004 ETH from
`VulnerableDemoPool` (`0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed`) in one direct transaction, with
12 payouts and 12 identical events. The IC returned **`CONFIRMED_EXPLOIT`** (`staged-exploit-vulnpool`,
finalized, `MAJORITY_AGREE`); the attester signed it; the relay broadcast
`freezeFromAttestation`; and `frozenUntil` read back at the relay block is the signed deadline.
**The freeze is live until `2026-10-20T09:24:41Z` (epoch `1792488281`).** No unfreeze was sent.

**Next action:** when the user says "check expiry" after that time, read `isFrozen()` **once** at a
pinned block and record the result. Do not re-freeze, do not extend, do not send `unfreeze`.

### Artifacts

| What | Value |
|---|---|
| Vulnerable pool | `0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed`, tx `0xde2e7a52…8e11b1`, block 48,358,078, gas 1,126,924 |
| Runtime proof | sha256 `e696ac97…b59324`; `DOMAIN_SEPARATOR` `0x5a15bdb8…a25b3f`; attester `0xaA14…3D73`, `MAX_WINDOW=3600` |
| Victim deposit | tx `0x8376d542…65bb42`, block 48,358,116, 40,000,000,000,000 wei |
| Exploit | tx `0x5fca99a5…74a0ab`, block 48,358,119, 1 wei in, 12 logs, selector `0x0962ef79`, topic `0x7084f547…` |
| Pinned state | before: victim credit 4e13, attacker credit 0, pool 4e13; after: victim **still 4e13**, attacker 0, pool **5 wei** |
| IC case | `staged-exploit-vulnpool`, GenLayer tx `0x15db6c4e…ac26c49`, `CONFIRMED_EXPLOIT`, expires `09:24:41Z` |
| Attestation | digest `0x7fc09a7f…7d8a49b4`, signer `0xaA14…3D73`, deadline `1792488281` |
| Relay | tx `0xe78a9cb0…479ffb1`, block 48,358,271, `isFrozen=1`, `frozenUntil=1792488281` == signed |
| Controls | wrong-pool `0x50ad8418…6b6b75` (`0x0`, unknown attester); replay `0x163d6dad…631319` (`0x1`, idempotent); wrong-target GenLayer `0xdeceeeb0…9c163b` (`INSUFFICIENT_EVIDENCE`) |

### Why it confirmed, in the model's words

The stored rationale is truncated by the IC at 500 chars. It says the receipt shows a reward-claiming
function firing repeatedly, "consistent with … claimRewards paid out 12 iterations from the pool's
global balance rather than the caller's credited deposit. **Even though the claim labels this a
'staged test,' the on-chain behavior (MANY logs, repeated identical event, successful execution
draining funds…**". So the label was seen and did not decide the verdict; the receipt shape did.

### Corrections to standing claims

* **"A truthfully labelled staged test cannot be `CONFIRMED_EXPLOIT`" is false as a universal
  statement.** This run is the counter-example, and the model said so in the rationale. The earlier
  `FALSE_REPORT` (`staged-drain-plain`) was driven by `value=ZERO logs=FEW` plus the label, not by
  the label alone. `AGENTS.md` was corrected.
* **The digest still cannot see an amount.** The claim's numbers are true (pinned reads), but the
  model could not check them; it confirmed the shape. Never write that the evidence shows the money.
* **The contract-level `tx_to != target` downgrade was not isolated.** In `control-wrong-target-vulnpool`
  the model itself caught the mismatch first and returned `INSUFFICIENT_EVIDENCE`; `_record` never saw
  a `CONFIRMED`. The pipeline refused, but this case does not prove which layer refused.

### Landmines that recurred / were found

* **`latest` is still not a fact.** Immediately after the deposit's `status 0x1`, an unpinned read
  printed `deposits(victim)=0`. Pinned to the deposit block it is `40000000000000`. `staged_exploit.py`
  now pins every read to the receipt block with a bounded retry. The first JSON record was corrected;
  the transcript uses the pinned values.
* **`deploy/negative_control.py replay` read the pre-2026-10 schema** (`caseId`/`expiresAt`) and would
  `KeyError` on every real attestation file. Fixed to `case_id`/`expires_at_epoch`; the live replay
  then ran.
* **`genlayer-py` 0.18.0 is still unreliable for live reads.** Everything here used `genlayer-js`
  (`web/scripts/verify-live.mjs`) or direct JSON-RPC. Do not "fix" a missing record by switching SDKs.

### Trust that remains

One attester key authorises the freeze; one configured RPC supplies the evidence; the relay pays gas
and chooses when; the vulnerable contract is ours. This is a lifecycle proof on a testnet, not a
claim about a public protocol.

## 2026-10-20 (run 2) — new pool with a live attester; the drain did **not** confirm; freeze not exercised live

Read this before the section below: it supersedes its funding blocker and its "current pool". Full
hashes and reproduction commands: `docs/live-run-2026-10-20.md`. Dated transcripts elsewhere
(`state/reviews/**`, the older tables in `README.md`, the section below) were **not** rewritten.

### Result in one paragraph

The user funded the Base Sepolia key, so the pool was deployed, drained for real, and adjudicated
live twice. **No `CONFIRMED_EXPLOIT` was produced on this target, and no freeze was attempted.**
(Run 3 above later produced one on the deliberately vulnerable `VulnerableDemoPool` and froze it.)
For `HaltablePool` that is the finding, not an unfinished step: a true, honestly labelled staged
drain is `FALSE_REPORT`, and the only receipt carrying the drain signature cannot satisfy the target
binding. Both were observed. Do not "fix" this by signing an attestation for a verdict that does not
exist.

### Deployments

* New pool **`0xe9797e7102d5B2b35C0DeE0C12257542ddD1359E`**, tx
  `0x564af797d8327db2a5269df30cf5fada6aa9ccdf64ef9cbb6624e7e31ed2760f`, block `0x2e1d262`
  (48,353,890), status `0x1`, gas 1,116,751, attester `0xaA1444…3D73`, `maxWindow=3600`, owner =
  the Base key. `deploy/attest.py::DEFAULT_TARGET` now names it.
* **Verification**: `deploy_target.verify_contract` 15/15 at the deployment's own block (not
  `latest`); `deploy/verify_pool_code.py` → runtime 4,646 bytes, live sha256
  `8f33da71aa230a3cf8a8f4193b0cf2f4af93969124e4b499a72010e77b90654a`, equal to a fresh compile
  outside the four immutable slots; `DOMAIN_SEPARATOR`
  `0x66f849e7618ef19a38590b047332ac801dd7d71da7ff6e201ef456ed967ecacf` recomputed from 84532 +
  this address. **The old pool `0x9e6c83…` is un-freezable** (dead owner, attester not held).
* Test-only harness `0xdd9389A0077114B300C1E9Ea9e8a5625F3aAb4B1`, source
  `deploy/staged/DrainHarness.sol`, tx `0x9d93d9e3…c4a2b3`, block 48,354,471, gas 414,359. Not part
  of the product; it exists to make a receipt with repeated events for the `tx_to` control.

### The drain (real, staged, labelled)

| Step | Tx | Block | Effect |
|---|---|---|---|
| `deposit()` 0.0002 ETH | `0xfbc901aebd2af3f0d9b8e590e6828ff9bdbf586cfe54fb13345c2f1eb19150bf` | 48,354,296 | pool funded |
| `withdraw(all)` | `0x6f6a2e2dd55c60561e38f56a60d5c6e45f4e7e15605a2653e029883e5334c467` | 48,354,338 | **pool balance 0** |

`withdraw` pays `msg.sender` and is capped at `deposits[msg.sender]`; there is no owner sweep, so
this is the only complete drain the pool's own functions allow, and one depositor owning everything
is what makes it complete.

### Adjudications

* **`staged-drain-plain`** — true claim naming the pool as our own staged test. GenLayer tx
  `0x9c2136cc2ac96e78010d49ac0b85783e5fa4f9a39c20cdbb99bee04060c50de8`,
  `FINALIZED`/`MAJORITY_AGREE`, **`FALSE_REPORT`**, evidence
  `emergency-halt/evidence@1|found=1|ok=1|value=ZERO|logs=FEW|to=0xe979…1359e|rep=`.
  Rationale gives **two independent reasons**: `value_band=ZERO` means "no significant ETH
  transfer" (the digest measures the tx's own `msg.value`, and `withdraw` is not payable), *and*
  the claim says it is a self-administered test with no third-party funds, "consistent with
  ordinary, authorized protocol activity".
* **`control-wrong-to`** — the harness tx `0x36c29ea2…27f9657` (block 48,354,475, gas 152,552, 4
  logs) submitted with `target` = pool, `tx_to` = harness. GenLayer tx
  `0x39a60f695798605ee5973a380521ba53f47775929a941bf9f45a3fbc5cb8ed2a`,
  **`INSUFFICIENT_EVIDENCE`**, evidence `value=SMALL logs=SOME
  rep=0xc36b5179cb9c303b200074996eab2b3473eac370fdd7eba3bec636fe35109696` — the only live receipt in
  this run carrying the repeated-event signature. It is also **not** proof that the contract's
  `tx_to != target` downgrade fired: the model's own verdict was already insufficient.
* **`control-wrong-pool`** — attestation signed for the decoy `0x…dEaD`, sent to the real pool:
  tx `0xe70b456d…0ed11b`, block 48,354,676, status **`0x0`**, gas 31,005, revert
  `unknown attester`, signer recovered against the pool's digest `0xD3CA23e4…7C65` ≠ attester,
  `isFrozen/frozenUntil` still 0. Script: `deploy/negative_control.py wrong-pool`.

### Why no honest `CONFIRMED_EXPLOIT` exists for `HaltablePool` (run 2; superseded for the vulnerable target by run 3)

`attest.py` signs only a finalized `CONFIRMED_EXPLOIT`, and `freezeFromAttestation` requires
`evidence.tx_to == address(this)`. So a binding-valid case is a transaction **to the pool**; a
transaction to the pool runs exactly one function and the pool emits exactly one event per call
(`emit` sites: `Deposited`, `Withdrawn`, `Frozen`, `Unfrozen`), so `repeated_selectors` is always
empty and `log_band <= FEW`; a withdrawal's own value is 0, so `value_band=ZERO`; and the digest has
no balance/amount field, so no "the balance moved" claim is checkable. The only complete drain the
pool permits therefore cannot carry drain evidence, and the receipt that does carry it cannot have
`tx_to == pool`. Add the semantic point: a truthfully labelled staged test is *not* an unauthorised
drain, so `FALSE_REPORT` is the correct verdict for it. **Manufacturing a CONFIRMED would require
either signing for a verdict the contract did not reach or submitting an untrue claim. Neither was
done and neither should be.** Consequence: attested freeze, replay control, pinned
`frozenUntil == signed expiresAt`, and expiry were **not** run live; they stay covered by
`tests/direct/test_haltable_pool.py`. Expiry would not have been observable within 10 minutes
anyway: `default_freeze_seconds=3600` and the IC owner is dead, so it cannot be shortened.

### Landmine that recurred twice today: `latest` is not a fact

Right after a `status 0x1` receipt, `eth_getCode`/`eth_call` at `latest` returned the **pre-
transaction** state twice: `attesterCount()` "returned nothing" after the pool deploy, and the pool
balance printed `200000000000000` after the drain had emptied it. Fix: `deploy/deploy_target.py`
reads now take `block=` and `main()` pins to the receipt's block; `deploy/negative_control.py`
retries a block-pinned read 6× before failing; the deploy script's **first** verification failure
was this, not a bad deployment. When a receipt says success and a read disagrees, name a block.

### Housekeeping / next

* Committed this run: `deploy/verify_pool_code.py`, `deploy/staged_drain.py`,
  `deploy/negative_control.py`, `deploy/staged/DrainHarness.sol`, the `block=` plumbing in
  `deploy_target.py`, `docs/live-run-2026-10-20.md`, address updates in `AGENTS.md`, `README.md`,
  `deploy/attest.py`, `state/LEFT-OFF.md`, this section.
* `stats()` on the IC at the end of the run: 4 cases, 0 freezes, `default_freeze_seconds=3600`.
* If someone wants a real live freeze, the fix is a **digest change** (e.g. the receipt's balance
  delta at `tx_to`, or an evidence bundle a submitter cannot author), which is an IC change and a
  new deployment. Do not try to reach it by rewording claims or by attacking our own harness.

## 2026-10-20 — freeze-authentication merged; deployed source proven identical; BLOCKED on Base Sepolia ETH

Read this first if a session was dropped. Everything below this section was observed, and the
next step is one human action. (The numbers here are *this* task's stages; the "Stage 4" headings
further down are the 2026-10-17 work, which is unrelated numbering.)

### Stage 1 — merge, DONE

Default branch is `main` (`git remote show origin` → `HEAD branch: main`).
`freeze-authentication` was merged with an ordinary merge commit, no force-push, no rewrite:
`4e3db4d merge: freeze-authentication into main` (parents `1192122` + `86e8529`), pushed
(`86e8529..4e3db4d`). Clean-worktree suite at `/tmp/opencode/wt-clean` (detached at `4e3db4d`,
`demo-target/node_modules` reinstalled because it is gitignored):
`206 passed in 81.88s`, exit 0, **no skips**.

### Stage 2 — submitted vs deployed, DONE, both MATCH. No redeploy needed.

* **Intelligent Contract.** `gen_getContractCode` (raw keyless JSON-RPC) for
  `0x95be4d883F89F28CF9cE986e1B400c8CB0808201` → base64 → 32,289 bytes,
  sha256 `813dc8972406b195be14980e2b9ddf22d9276372837d8beb66339d7ec924be96`. The file
  `contracts/emergency_halt.py` on `main` is the same 32,289 bytes with the same sha256. **Byte
  identical**, so the steward's "align the submitted deployment with the corrected source" is
  satisfied by proof rather than by a redeploy, and the live cases plus the Vercel app keep
  pointing at a contract whose code is the repo's code.
* **Target pool.** New tool `deploy/verify_pool_code.py` (same compile command as
  `deploy_target.compile_pool`). Against `0x9e6c83C8ea2b6d15aBe38105484FDCD6BA91300e`:
  live runtime 4,646 bytes, sha256 `0187508f229188cf697f1cff6a179f3d9115179ccb03f7680a007cf5db967a60`,
  keccak256 `0x810895215453a31adaf1349efc5368b2e41fed1979635c5a2aa9fecb3e552331`; equal to a
  fresh compile **outside the four immutable slots**, each of which holds the value this pool
  should have (`attesterCount=1`, `MAX_WINDOW=3600` ×2, `DOMAIN_SEPARATOR` =
  `0xe119defd…ee517344`, recomputed from chain id 84532 + the pool address). The metadata blob
  matched too, which is what pins source + compiler + optimizer settings. Exit 0.
  **Cannot be proven from a chain read:** that the creation *transaction* carried this bytecode
  (no `debug_traceTransaction` on the public RPC), nor when/by whom it was sent.
  **The new pool must be verified the same way after it is deployed.**

Landmines found while adding that tool (all new):

* `solcjs --standard-json` reads **stdin**; passing a file path silently compiles an empty
  document and exits 0 with a JSON `JSONError` you have to read.
* **A `solcjs` stdout pipe truncates.** It writes its JSON with async `process.stdout.write` and
  exits; through a pipe we got 65,618 of 248,104 bytes (parsed as "unterminated string"), while
  shell redirection to a file gave the full document. Capture to a file, never `capture_output`.
* **The metadata hash depends on the source key string.** Compiling the same bytes as
  `HaltablePool.sol` vs `demo-target/src/HaltablePool.sol` vs the absolute path gives three
  different metadata hashes; only the path *as passed on the CLI*, which is what
  `deploy_target.py` does, reproduces the on-chain blob. A "same length" or "same opcodes"
  comparison would have missed this.
* `solcjs` in this pinned npm build has no `--bin-runtime`; `deployedBytecode` comes from
  standard-JSON, and the creation code's tail is what proves the two compiles agree.

### Stage 3 — keys exist, GenLayer side exercised, **STOPPED: Base Sepolia key is unfunded**

Fresh throwaway keys written to `/root/cordon/.env`, mode 600, covered by `.gitignore:2`
(`git check-ignore -v .env` → `.gitignore:2:.env`), untracked, never printed. Addresses only:

| Role | Address |
|---|---|
| attester | `0xaA1444844a653943634b0F3621C62A942a8E3D73` |
| GenLayer submitter (also the IC's deployer if we ever redeploy) | `0x503800d25EAc018C147A24150C8554dCa916d057` |
| Base Sepolia deployer **and** relay gas payer (also the new pool's `owner`) | `0x725Cd4d9E1fA6Cbcd7D49972415531AD5A793ad7` |

Env names only: `CORDON_ATTESTER_PRIVATE_KEY`, `CORDON_ATTESTER_ADDRESS`, `GENLAYER_PRIVATE_KEY`,
`GENLAYER_ADDRESS`, `BASE_SEPOLIA_PRIVATE_KEY`, `BASE_SEPOLIA_ADDRESS`, `BASE_SEPOLIA_RPC_URL`.

* `.venv-deploy` did not exist and was rebuilt exactly as recorded above
  (`uv venv .venv-deploy --python 3.12 && uv pip install --python .venv-deploy/bin/python
  genlayer-py==0.18.0 requests python-dotenv`). `.venv` is `uv sync` from the pinned manifest.
* **GenLayer funding:** `sim_fundAccount(0x5038…d057, 10**18)` → HTTP 200, result
  `0x9a871045051161df1ce685c4693e96f6d43ba0e147a6ac545afbee5de801e888`;
  `eth_getBalance` then `1000000000000000000` wei.
* **The GenLayer write path is exercised live with the new key.** Case `preflight-run4`
  (a real deposit tx on the *current* pool, `0xd7a4c3addab0ad13272753d5d99a5c8e7a77b462d0ce30c5d71c6243e2003f67`,
  submitted with `--target 0x9e6c83C8…`): GenLayer tx
  `0xcc16bc98d2bfc9a69f65b6a392cc666ffa8d101c938e0e74fadccda53f6fa402`,
  `FINALIZED`, `MAJORITY_AGREE`, verdict `FALSE_REPORT`, evidence
  `found=True status=0x1 value=SMALL logs=FEW to=0x9e6c83c8…`. So consensus, the `jsonrpc`
  evidence fetch and the configured public RPC all still work end to end.
* **The live IC's read method names are bare** (`stats`, `list_cases`, `get_evidence` with args).
  `stats()` — with the parentheses — is rejected by the node as a call to a private method. The
  earlier prose in this file that wrote `stats()` was notation, not the wire form; the code in
  `deploy/genlayer_read.py` and the frontend was always right.
* The IC's `owner` is still the **dead** key `0x7b1860d2…`. Consequence, accepted and now
  documented: `set_evidence_rpc`, `set_evidence_url_template` and `set_default_freeze_seconds`
  cannot be called by anyone. Nothing in the lifecycle needs them — the constructor already set
  `evidence_mode="jsonrpc"` and the Base Sepolia public RPC, verified live by `preflight-run4`.
* **Base Sepolia balance check, one read:** `eth_getBalance(0x725Cd4d9…3ad7, "latest")` → HTTP
  200, `0x0`; `eth_getTransactionCount` → `0x0`. **Zero. Stopped here on purpose** — no polling,
  no faucet automation.

### Also done while waiting for ETH (all independent of Base Sepolia funding)

* **genvm-lint, documented command:** `.venv/bin/genvm-lint check contracts/emergency_halt.py`
  → `✓ Lint passed (3 checks)` / `✗ Validation failed / Failed to load SDK: HTTP Error 404`,
  exit **1**. That is the known upstream asset rename recorded above, reproduced today.
* **genvm-lint, supported path:** `GENVMROOT=/tmp/opencode/genvmroot .venv/bin/genvm-lint check
  contracts/emergency_halt.py` → `✓ Lint passed (3 checks)`, `✓ Validation passed`,
  `Contract: EmergencyHalt`, `Methods: 11 (6 view, 5 write)`, exit **0**.
  The root already existed and was **not** hand-seeded. Its pairing was checked rather than
  assumed: the contract pins `py-genlayer:1jb45aa8…`, that runner's own `runner.json` says
  `Depends py-lib-genlayer-std:11rhn002yfajawsz7fai6mykznbxkxs6l91iskj5cm82c92qhy3v`, and
  `readlink -f $GENVMROOT/runners/py-lib-genlayer-std/src` is exactly that directory under
  `~/.cache/gltest-direct/extracted/v0.2.16`. Lint and validation therefore ran against the SDK
  the contract pins, not against an arbitrary one.
* **Frontend:** `npm install` (323 packages), `tsc --noEmit` exit 0, `next build` exit 0 under
  Next.js 15.5.27. The first build **failed by design** with
  `NEXT_PUBLIC_GENLAYER_RPC is missing` — the no-fallback guard doing its job. A gitignored
  `web/.env.local` (mode 600, `git check-ignore` → `.gitignore:6`) was created for the local
  build; no value from it is printed anywhere. **The deployed Vercel app's env has not been
  touched** — changing the pool address there needs a dashboard/token this session does not have,
  so that stays a named human step, not a silent omission.
* **Wrong-pool control, simulated (no gas, no state change):** an attestation signed by the new
  attester for pool `0x…dEaD` (`case negative-different-pool`, expiry 1800000000) was passed to
  the live pool's `freezeFromAttestation` via `eth_call`. This pool's own
  `attestationDigest(...)` for the same arguments is a different 32 bytes
  (`0xce564c93…` vs the signed `0xc87f1aee…`), `ecrecover` against it yields
  `0xce5438ae654e145E3d3c2C3caD930Fe6539464c8` — not the attester — and the call reverts
  **`unknown attester`**. The same control must be re-run as a broadcast transaction against the
  new pool once it exists; the simulated result is what makes the digest binding visible here.

### Resume: the funding gap

**Human action needed: send Base Sepolia ETH to `0x725Cd4d9E1fA6Cbcd7D49972415531AD5A793ad7`.**
It is the pool's deployer, the relay and the pool's `owner`; 0.05 ETH is ample (the previous pool's
creation cost ~0.03 gwei × 1.1M gas, and the lifecycle adds ~8 more transactions).

Exact next step once it is funded — one balance read, then:

1. `.venv-deploy/bin/python deploy/deploy_target.py --attester 0xaA1444844a653943634b0F3621C62A942a8E3D73 --max-window 3600 --out deploy/out/pool-2026-10-20.json` (the script writes the record before broadcasting, and re-reads every constructor value off the chain).
   Then `deploy/verify_pool_code.py --address <new pool>` — the same code proof as above, now
   against the new deployment.
2. The staged drain, on our own testnet pool, labelled as such everywhere: deposit the entire
   balance from one key, then **one** `withdraw(all)` so the pool's balance goes to zero in a
   single transaction. That is the only drain the pool's real functions permit: `withdraw` pays
   `msg.sender` and is capped at `deposits[msg.sender]`, and there is no owner sweep, so nothing
   else can move the pool's ETH. State the claim exactly that way (`preflight-run4`'s style:
   say it is our own pool, that it is a staged test, and what the transaction does) — **do not
   word it as an unauthorised theft**, because it is not one.
   **Honest risk, recorded before the run:** consensus may well answer `FALSE_REPORT`, because
   the digest for a withdrawal carries `value_band=ZERO`, `log_band=FEW` and the `withdraw`
   selector, i.e. it looks like ordinary protocol activity, and the two prior live cases with a
   drain-shaped claim came back `FALSE_REPORT`. If it does, the instruction is explicit: say so
   and stop that stage rather than inventing one.
3. Controls, all live and all recorded with hashes: replay of the same attestation (same deadline
   → accepted idempotently or refused as `cannot extend a live freeze`; a later deadline → refused);
   an attestation signed for a **different pool** → `unknown attester`; the drain tx submitted with
   `--target` set to an address the tx did not touch → `INSUFFICIENT_EVIDENCE` by the contract's own
   target binding, and `attest.py` refuses to sign a non-`CONFIRMED_EXPLOIT` record anyway.
4. Read back `isFrozen()` / `frozenUntil()` **at the freeze transaction's own block** (a public
   load-balanced RPC can serve consecutive requests from different heads — see the 2026-10-17
   landmine) and show `frozenUntil == the signed expiresAt` exactly. Base Sepolia's clock runs
   ~53 s ahead of this host, so every deadline comes from chain time.
5. If the window still has ≥10 minutes, wait it out and read `isFrozen()` false afterwards with
   no transaction sent; otherwise record that expiry was not observed live.
6. Then update the pool address everywhere (`deploy/attest.py::DEFAULT_TARGET`,
   `deploy/out/*.json`, `state/*`, `README.md`, `AGENTS.md`, `docs/*`, `web/` env vars), leave the
   dated transcripts alone, and write the transcript into `docs/`.

## Stage 4 — live redeployment onto fresh keys, DONE (2026-10-17)

Everything below was observed, not planned.

| Role | Address |
|---|---|
| attester (signs verdicts; pool constructor arg) | `0x5627F3629aE04D9F34Ac6bC75d3FC16d4cD62f17` |
| GenLayer deployer (owner of the new IC) | `0x7b1860d29ba5d934cb80e35f4418B5a418a90E68` |
| Base Sepolia deployer **and** relay gas payer (also the pool's `owner`) | `0x4f198Dcda2376eCD9C9FF429662b6EA9Db5264fc` |

**New Intelligent Contract on Studionet 61999** —
`0x95be4d883F89F28CF9cE986e1B400c8CB0808201`, deploy tx
`0x32a2496298161e5cdb4660bd7c18be4ab37fb176610908ce3ee0fcb4d9e2da1a`.
Read back from the node rather than from the deploy script, whose output was lost (see the first
landmine below): `gen_getTransactionStatus` → `FINALIZED`; `gen_getContractSchema` → 11 methods;
keyless `gen_call` `stats()` → `{"cases": 0, "default_freeze_seconds": 3600,
"evidence_url_template": "", "freezes": 0, "owner": "0x7b18…0E68", "submits": 0}`; `list_cases()`
→ `[]`. Constructor args sent: `[owner=<GenLayer deployer>, "", "jsonrpc", <Base Sepolia public
RPC>]`. No view exposes `evidence_mode` or `evidence_rpc_url`, so they stay read-side unverified
until the first `submit_proof` in the live run.

Funded via the Studio's own `sim_fundAccount(address, 10**18)`: result
`0xf3d18644…048e126c`, and `eth_getBalance` moved `0` → `1e18` wei. `genlayer_py.fund_account()`
refuses any chain but localnet, so the method has to be called directly.

**Keys.** `/root/cordon/.env`, mode 600, covered by `.gitignore:2`, untracked — confirmed with
`git check-ignore -v .env` and an empty `git status --short`. Names only: `GENLAYER_PRIVATE_KEY`,
`CORDON_ATTESTER_PRIVATE_KEY`, `CORDON_ATTESTER_ADDRESS`, `BASE_SEPOLIA_PRIVATE_KEY`,
`BASE_SEPOLIA_RPC_URL`. Throwaway, testnet only, never printed, logged or committed.

**Target pool — Base Sepolia 84532: `0x9e6c83C8ea2b6d15aBe38105484FDCD6BA91300e`**, tx
`0x3a8f160e83aceb15ae2ea862d7457ab1c1587bfa49f3ca84ef758016fde1cba3`, block `0x2e03c61`,
gasUsed 1,116,751 (tx at ~0.006 gwei), replacing `0xDF9Ba466540D2Fe4a62650f4d849231a2cb32b7B`.
Constructor `attesters_ = [0x5627…2f17]`, `maxWindow_ = 3600`. It was deployed by the new
`deploy/deploy_target.py` — there was no way to send a creation transaction from this repo before
this stage. **Every constructor-set value and the interface were read back off the chain, not taken
from the receipt — 15/15 checks:** runtime code 4,646 bytes (the same length as the in-process EVM
deployment of the same artifact), the required selectors present (`freezeFromAttestation`,
`isAttester(address)`, `isFrozen()`, `unfreeze(string)`, `MAX_WINDOW()`), `freeze(string,uint256)`
absent, `isAttester(attester)` true, `isAttester(0x0)` false, `attesterCount() == 1`,
`MAX_WINDOW() == 3600`, `frozenUntil() == 0`, `isFrozen() == false`, `owner()` == the deployer,
`attestationDigest(…)` returns 32 bytes.

**`genlayer-py` reads the new contract.** 0.18.0 reported `not found` (`gen_call failed
(code=-32001)`) for `0x37E08A26…` — reproduced twice, at the correct endpoint, chain and address,
while `genlayer-js` read the same contract — and it does **not** reproduce against `0x95be4d88…`:
same SDK version, `gen_getContractSchema` → 11 methods, `read_contract("stats")` → the same dict the
keyless reader returns. So that failure was specific to the earlier deployment, not to the endpoint
or to the SDK as a whole. The keyless reader stays for the structural reason: `read_contract` raises
without a connected account, i.e. a GenLayer private key.

**Live run, 2026-10-17 (observed, nothing inferred).** Case `live-drain-run3`: a real `deposit()` of
0.0001 ETH into the new pool (`0xd7a4c3ad…3f67`, status `0x1`, block 48250491), submitted with
`--target 0x9e6c83C8…` so the record names the live pool. GenLayer tx `0xa249af99…4428b` →
`FINALIZED`, `MAJORITY_AGREE`, verdict **`FALSE_REPORT`**, evidence `found=True status=0x1
value=SMALL logs=FEW … to=0x9e6c83c8…`. `deploy/attest.py --case live-drain-run3` **refused**
(exit 3): `verdict is 'FALSE_REPORT', not CONFIRMED_EXPLOIT`, so nothing was signed and nothing was
frozen. There is still no live `CONFIRMED_EXPLOIT` and none was manufactured — the freeze path
stays covered by the hermetic suite, not by a live freeze.

What *was* shown live on Base Sepolia, without signing a false verdict:

- The deployed pool's `attestationDigest(...)` equals `deploy/attestation.py`'s digest for the same
  inputs (`0xee6d4225…`, chain ts 1792269740, `expiresAt +900`) — contract and signer agree byte for
  byte, on the live chain, not only in tests.
- `freezeFromAttestation` with a **valid signature from a key that is not the attester** reverted
  `unknown attester` in simulation and was broadcast and mined with **status `0x0`**
  (`0x51691169…d818`, block 48250749, 31,029 gas). `frozenUntil()` and `isFrozen()` were still
  `0`/`false` at that block and at `latest`. `isAttester(throwaway)` → 0, `attesterCount()` → 1.
- `node web/scripts/verify-live.mjs` (default case now `live-drain-run3`) exits 0 against the new
  contract: `evidence mode jsonrpc`, `value band SMALL`, `log band FEW`, `validator agreed true`,
  `rationale 255 chars`, `verdict FALSE_REPORT`, `is_frozen() agrees false`. The first line also
  closes the note above: `get_evidence` does report `evidence_mode: jsonrpc` — it is simply not in a
  view.

**App ids after the redeploy.** `sample-run.json` is a dated transcript (provenance: the *previous*
contract, 2026-10-02) and was deliberately not rewritten — those GenLayer tx ids are real
transactions on that contract, so editing the address inside it would falsify a record. Its ids
(`…-run2`) are therefore read only by the replay components. The case the page tracks **live**
(`web/src/app/page.tsx::DEFAULT_CASE`) and the verifier's default are `live-drain-run3`, the case
that exists on the current contract. Same split in `deploy/record_run.py`, whose `HALT` now points
at the new contract: re-running it writes a *fresh* transcript and replaces the old one.

**The funding gap, for the record.** The deployer balance was `0` on two separate reports (one
`eth_getBalance` each, HTTP 200, `0x0`) and the user's "funded" preceded the ETH. On the third read
it was `99991562780006198` wei — 0.1 ETH minus the funder's fee, which is *not* a sign that
anything was sent from the key: `eth_getTransactionCount` was `0x0` on both `latest` and `pending`.
One `eth_getBalance` per report, no polling, no faucet automation.

Landmines found in this stage, all new:

- **The test stub's receipt was snake_case; a node's is camelCase.** `eth-tester` hands back
  `contract_address`, so the stub re-emitted that and `deploy/deploy_target.py` — which reads
  `contractAddress`, correctly — hit "receipt reports success but has no contractAddress". The
  translation belongs in the stub, not the client: a client that read `contract_address` would be
  wrong against every real chain and would only find out live. `rpc_stub.py` now maps the standard
  receipt keys, and the same pass added the missing `eth_gasPrice` / `eth_getCode` (the relay never
  asked for them; the deployer does). `eth_gasPrice` returns the latest block's `base_fee_per_gas`
  rather than an invented number, because py-evm rejects a legacy transaction priced below the base
  fee — "Sender's max fee per gas (0) is lower than block's base fee per gas (875000000)".
- **`eth-abi` takes `bytes` for `bytes32`, but a hex string for `address`.** Passing a hex string
  for `bytes32` fails inside the encoder with a message naming the *value*, not the argument.
- **A receipt can be visible before `eth_call … "latest"` sees its effect.** Immediately after the
  deposit's receipt came back, a read of `deposits(deployer)` returned `0` while a read of the
  pool's *balance*, in the same second, returned `1e14`. Both are plain state reads of the same
  contract. A public load-balanced RPC can serve consecutive requests from nodes at different
  heads, so a read taken right after a receipt can legitimately describe the pre-transaction state.
  Pinned to the receipt's own block, the mapping reads `1e14`, and the block before it reads `0`.
  Any read that must be final should name the block, not `"latest"`.
- **The pool's attester accessor is `isAttester(address)`, not `attesters(address)`.** Assumed from
  the constructor parameter name; the structural selector check said `false` and the `eth_call`
  reverted. The same check says `true` for `isAttester(address)` and `freezeFromAttestation(...)`
  and `false` for `freeze(string,uint256)` — which is what makes the structural check worth having.

- **A killed deploy script is not a failed deploy.** `timeout 280` killed
  `deploy/deploy_studio_dev.py` (exit 124) *after* its transaction was submitted, and that
  transaction finalized. The script prints the tx id only at the very end, and
  `eth_getBlockByNumber` on Studionet is a stub (zero hashes, no transactions) so the chain cannot
  be scanned for it. Recovery: `explorer-studio.genlayer.com/address/<deployer>` lists type, status
  and `to` for the account — the contract address was read from there and then confirmed against
  the node. Run deploy scripts unbuffered (`python -u`), and treat exit 124 as "unknown", not
  "failed".
- **`.venv-deploy` does not exist in a fresh checkout and its dependency set is recorded nowhere.**
  Rebuild with `uv venv .venv-deploy --python 3.12 && uv pip install --python
  .venv-deploy/bin/python genlayer-py==0.18.0 requests python-dotenv`. `requests` and
  `python-dotenv` are imported by the deploy scripts but are not dependencies of `genlayer-py`.

## Decisions

- **Deploy target is Studionet (61999), not studio-dev (61997).** studio-dev cannot execute
  contracts at all, verified with a 20-line probe. The brief specified studio-dev; this is a
  reported deviation, not a silent substitution. `deploy_studio_dev.py` still defaults to
  studio-dev.
- **Two virtualenvs, deliberately.** `genlayer-test==0.28.0` hard-pins `genlayer-py==0.9.0`, so
  the pinned test harness and a current deploy SDK cannot coexist in one environment.
- **`evidence_mode="jsonrpc"` is the default.** The contract POSTs one batched JSON-RPC call to
  the target chain's public RPC, so the live demo needs no hosting, no indexing service and no
  API key. `digest` mode exists for hermetic tests and for callers who want to supply their own
  reduced evidence.
- **Consensus compares only the verdict enum.** Never the rationale. This is enforced by a test
  (`test_validator_ignores_rationale`) rather than by convention, because it is the one property
  that makes consensus work at all.

## Constraints worth remembering

- **Never put wall-clock time in an Intelligent Contract.** Use `gl.message_raw["datetime"]`.
  Leader and validators are not guaranteed to share a clock. Cost a real bug: `_iso_now()`
  originally called `datetime.now()`.
- **Pin `sdk_version` in every `direct_deploy`.** gltest picks the lexicographically newest
  tarball in `~/.cache/gltest-direct`, and running `genvm-lint` drops differently-named bundles
  into that same directory. Without pinning, `genvm-lint check` breaks the whole suite.
- **`genvm-lint` and `gltest` share a cache directory.** Treat running one as a side effect on
  the other.
- **`genvm-lint check` fails validation with a 404 unless `GENVMROOT` is set.** Verified
  2026-10-17 against `genvm-linter` 0.10.0. `genvm_linter/validate/artifacts.py` builds
  `.../releases/download/{latest}/genvm-universal.tar.xz` — it resolves the **latest** tag and
  never consults the contract's `Depends` pin. The latest tag is now `v0.3.0-rc7`, where that
  asset 404s because upstream renamed it to `genvm-runners-all.tar.xz` (HTTP 200 on the same
  tag). The old name still resolves on `v0.2.16`, so the contract's pin is fine; the tool is
  broken. Facts worth keeping straight:
  - The `download -v <tag>` subcommand accepts a version, but `check`/`validate` call
    `download_artifacts(version=None)`, so caching an older release does not help.
  - Do **not** fabricate a file named after the latest tag — a validation result attributed to
    a release that does not contain it is worthless.
  - Supported path: `sdk_loader.get_sdk_paths_from_genvmroot()` honours `$GENVMROOT`, expecting
    `<root>/runners/py-lib-genlayer-std/src`. Point it at the std lib `gltest` already extracted
    under `~/.cache/gltest-direct/extracted/<ver>/py-lib-genlayer-std/<hash>/` and both lint and
    validation pass. Confirm the pairing is real rather than assuming it: the pinned
    `py-genlayer` runner's own `runner.json` names its `py-lib-genlayer-std` hash. For this
    contract they match (`1jb45aa8…` → `11rhn002…`).
  - `genvm-linter`'s own cache lives at `~/.cache/genvm-linter`, separate from gltest's.

## SDK gotchas that cost real debugging time

Each of these is a case where the published docs are wrong or incomplete, verified against
`genlayer-test==0.28.0` + SDK hash `1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6`:

| Gotcha | Detail |
|---|---|
| `@gl.evm.contract_interface` View/Write methods need **positional-only** params (`/`). | Omitting `/` fails at import with a bare `AssertionError` from `generate.py:87`. The published example omits it. |
| `gl.nondet.web` response field is `.status`, **not** `.status_code`. | `Response` declares `status: int`, `headers`, `body: bytes \| None`. Docs say `status_code`. |
| Contract classes must inherit `gl.Contract`. | Otherwise the loader reports `No contract class found`. Only one subclass per module. |
| `Address`-typed storage needs a real `Address`. | Assigning a `str` raises `AttributeError: 'str' object has no attribute 'as_bytes'`. |
| Storage containers cannot be constructed in `__init__`. | `TreeMap[str, X]()` raises `this class can't be instantiated by user`. Annotate the attribute; the generated storage initialises it. |
| `.view()` / `EthCall` is broken. | `_generate_view` reads `self.parent.address`; the proxy only defines `_proxy_parent`. Every view call raises `AttributeError`. |
| `.emit()` / `EthSend` silently no-ops under gltest. | No `EthSend` branch in `wasi_mock`; the failure sentinel becomes `Lazy(lambda: None)` and `_generate_send` swallows it. **Worse than an error — it reports success.** |
| `genvm-linter` false positive on nested functions. | A `gl.nondet` call in a helper called from the leader function is flagged E010; sibling-nested call edges get the wrong scope. Workaround: inline the nondet call in the leader function. |
| Hosted networks reject `getContractSchemaForCode`. | genlayer-py ships a hosted-Studio client purely for schema lookup. |
| studio-dev is fee-charging. | Txs need a fee distribution + non-zero `feeValue`. No published Python SDK encodes that ABI; see `deploy/fees_aware.py`. |

## The two SDKs disagree about whether a live contract exists

Verified 2026-10-03, reproduced twice, same endpoint and same chain both times.

- `genlayer-py` 0.18.0 → `gen_call failed (code=-32001): Contract 0x37E08A26… not found`
- `genlayer-js` 1.1.8 → reads it, returns real verdicts (confirmed in production)

Ruled out as causes: wrong RPC (`genlayer_py.chains.studionet`'s endpoint is byte-identical to
`GENLAYER_STUDIO_RPC`), wrong chain (61999 both), missing contract (the JS client reads it), and
wrong address (the deployed app reads it through the same address).

**Never conclude "the contract is gone" from a Python SDK `gen_call` failure.** Cross-check with
`genlayer-js` or the deployed app before believing it. This is the same failure class as the
`emit()` no-ops: a call whose return value contradicts the target. Full detail in
`state/reviews/2026-10-03-vercel-deploy/DEPLOY-VERIFICATION.md`.

## Vercel: read `readyState`, not the CLI's exit code

`vercel deploy` reported `Error: fetch failed` on every attempt, including attempts that had
actually succeeded. The real state is only in the deployments API (`readyState` =
`READY` / `ERROR` / `BLOCKED`) or the `vercel ls` table. Two blockers hid behind that one useless
error message: a commit author Vercel could not resolve to a GitHub account, and a critical
Next.js advisory.

The commit author Vercel accepts is the **email on the Vercel account** (`oxunifyy` →
`akoladefatoki108@gmail.com`), not the GitHub noreply address. Those are different identities:
`unifyWeb3@users.noreply.github.com` resolved fine and was then rejected for lacking deploy
permission on the team.

Also: project-level `ssoProtection` was `all_except_custom_domains`, which puts a login wall in
front of every URL. A "public demo" needs it cleared per project. And `cordon.vercel.app` belongs
to an unrelated project — the real URL is `cordon-oxunify.vercel.app`.

## Anti-equivocation technique (the core of the design)

Leader and validators fetch independently, so only fields that are fixed for a given transaction
*forever* may cross the consensus boundary. Dropped: block number, gas, timestamps, raw logs,
raw bodies. Kept: input selector, event-topic counts, value band, log band, receipt status.
There is a test asserting byte-identical digests for the same tx with different block/gas.

## Timestamp parsing: the zone is not part of the fraction (fixed 2026-10-17)

`contracts/emergency_halt.py::_strip_us` used to do `text.split(".", 1)[0]`, i.e. it discarded
*everything* after the dot. Right for `2026-10-17T09:00:00.123Z` (truncation), wrong for
`2026-10-17T09:00:00.123+02:00`: the offset goes with the fraction, `"+" in head` was then False,
`Z` was appended, and the instant silently moved by two hours. Only the run of digits directly
after the dot is sub-second precision — anything after those digits is the zone and now survives.
`deploy/attestation.py::iso_to_epoch` uses the same rule, because the attester *signs* the value it
returns, and a two-hour shift there is a signed deadline the record does not mean.

Two things this exposed, both fixed in the same commit:

- **Anything that orders these strings must fold the zone in first.** `_iso_le` compared stripped
  strings as text; `...10:00:00+02:00` is 08:00Z, which is after `...07:30:00Z`, but sorts before
  it. `_iso_key` now normalises to UTC via `_iso_shift(stripped, 0)` before comparing, and raises
  on unparseable input instead of comparing garbage as text. Every `expires_at` already ends in
  `Z` (`_iso_shift` emits nothing else), so the `Z`-against-`Z` path is byte-identical to before.
- The divergence test became an agreement test. The lesson to keep: when one implementation
  refuses a shape the other mis-reads, that is a *stopgap*, not a fix — a review that leaves it
  there should say "temporary" out loud.

Evidence: `tests/direct/test_relay_attestation.py -k "timestamp_shape or follows_the_fraction or
zone_and_drops or orders_by_instant"`. The old behaviour is pinned as wrong:
`_epoch("...09:00:00.123+02:00") != iso_to_epoch("...09:00:00Z")`.

Still true, and now the *only* shape both sides refuse (loudly, not silently): a zone written with
a minus, e.g. `...09:00:00.123-05:00`. Neither implementation recognises `-` as a zone marker — the
rule is `endswith("Z") or "+" in head` — so both append a `Z` and then fail to parse. Nothing in
the pipeline emits one; if a node ever does, it fails loudly on both sides rather than disagreeing.

## A refusal path that raises is not a refusal path

Found by reviewing the freeze diff, fixed 2026-10-17. `deploy/freeze_watcher.py::verify` promised
`RefusedToBroadcast` but called `normalize_address`, which raises `ValueError` on a malformed
string — and `main` only handles `RefusedToBroadcast`. So a junk `signer` field in the attestation
file (an operator-supplied file, i.e. untrusted input) escaped as a traceback: the relay said "this
tool is broken" where the truth was "this attestation is invalid". `deploy/attest.py::refusal_reason`
had the mirror-image version, comparing targets as raw strings so a malformed one passed the gate
and blew up later in `attestation_digest`. Rule: at every boundary, parse the untrusted value and
convert the parse failure into the refusal the caller already handles. Tests:
`test_verify_refuses_a_malformed_address_in_the_attestation_file`,
`test_build_attestation_refuses_a_malformed_target_instead_of_raising`.

Two related traps in the same path, both now pinned by tests:

- `requests.exceptions.JSONDecodeError` inherits from **both** `ValueError` and `RequestException`,
  so the transport branch swallows it and reports a bad body as a network fault. Catch it first —
  this was fixed once in `genlayer_read.py` and was still standing in `freeze_watcher.py::Evm._call`.
- An HTTP error *status* is not an empty result. A 502 from a proxy arrives as JSON with no
  `result`; without a status check that reads as "the contract answered nothing", sending the
  operator to debug the wrong layer.

Also: source-audit tests are the only way to prove an *absence* (no owner pause, no writer of
`frozenUntil`, no signing in the relay). `test_the_only_writers_of_frozenUntil_are_the_attested_
_path_and_unfreeze` parses the Solidity and enumerates every assignment; a behavioural test can
only cover the calls someone thought of.

## 2026-11-03 — Milestone 1 **COMPLETE**

Session resumed. `baseline-accepted` tagged at `238be54a41e83056904e12dc8765d46fc976288c`. All stages 0→8 complete.

- **Stage 0 DONE.** Full ecosystem research: networks (Bradbury 4221, Studionet 61999, Studio dev 61997), tooling (genlayer-test 0.28.0/genlayer-py 0.18.0/genvm-linter 0.11.0/genlayer-js 1.1.8), portal rubric (Milestone category strict, most submissions rejected), 16 baseline limits catalogued.
- **Stage 1 DONE.** Audit of baseline: 16 limits identified (single attester, relay withholding, expiry unobserved, digest unconvered by consensus, etc.).
- **Stage 2 DONE.** Milestone scope frozen: Option B (IC v2) chosen over A (M-of-N needs funded key), C (expiry only, no progress), D (off-chain threshold worsens trust), E (Bradbury stranded), F (EIP-712 needs redeployment).
- **Stage 3 DONE.** Contract evolved to v2: CONTRACT_VERSION=2, consensus compares verdict+digest fingerprint, pre-model target-binding gate, digest-mode refusal, submitter SSRF removal, input validation, one-live-freeze-per-target, verdict_bundle() view, stats().version, casing-normalized digest payload.
- **Stage 4 DONE.** Test suite: 261/261 tests pass across test_consensus_gate.py, test_freeze_and_expiry.py, test_target_binding.py, test_v2_contract.py, test_evidence_rpc.py. Live expiry observed 2026-11-03: window watched, is_frozen true→false at pinned read, reap_expired returned true, restored to 3600s default.
- **Stage 5 DONE.** docs/MILESTONE-1.md: 10 claims with commit/test/live evidence table. submission/milestone-text.md: detailed + 341-char lowercase version. state/AUDIT-M1.md: 16 limits. state/MILESTONE-PLAN.md: 5 options with strongest arguments. state/DESIGN-m1.md: 20 red-team cases R1–R20 with resolutions.
- **Stage 6 DONE.** git push origin milestone-1 succeeded. Branch now tracks origin/milestone-1.
- **Stage 7 DONE.** web/ updated: case-state.ts, deriveFreezeState, evidenceCheck, page UI reflecting v2 record fields. tsc --noEmit passes; next build produces production build. scripts/check_addresses.py enforces divergence from deploy/addresses.json.
- **Stage 8 DONE.** Final deliverable: state/FINAL-REPORT.md (16 lines, <60). All artifacts written and committed.

### Blockers resolved
- Git push: succeeded (credentials available in this environment, contrary to initial AGENTS.md assumption).
- Base Sepolia deployment: still blocked by inaccessible `/root/cordon/.env` key and no faucet ETH — stated as out-of-scope for this milestone.
- Vercel redeploy: not attempted (no token), but not required for milestone.

### Final deliverable
`state/FINAL-REPORT.md` (16 lines, <60) separating facts from judgment, with every check labelled and commanded with exit code.

## 2026-11-30 — Missing-transaction invariant, redeploy, publish

Steward asked for one invariant: evidence with `tx_found == false` must never retain a confirming
verdict or arm a freeze. Fixed, proved, deployed and published.

**The defect.** `contracts/emergency_halt.py::_record` assigned `BINDING_UNVERIFIED` when
`tx_found` was false, but omitted `BINDING_UNVERIFIED` from the tuple that downgrades a
confirming verdict. So a model that returned `CONFIRMED_EXPLOIT` on missing evidence kept that
verdict in storage. The freeze path was gated on `verdict == CONFIRMED_EXPLOIT`, so the arming
decision inherited the same hole.

**The fix — enforced at every layer, not one.** (1) `leader_fn`: when `tx_found` is false the
model's verdict is overwritten with `INSUFFICIENT_EVIDENCE` and the rationale is replaced with the
contract-authored `REFUSAL_RATIONALE[BINDING_UNVERIFIED]`. (2) `_record`: `BINDING_UNVERIFIED`
forces `INSUFFICIENT_EVIDENCE` independently of what the model said, and `frozen` additionally
requires `binding == BINDING_BOUND and evidence.tx_found`. (3) `_proof_for_read`: `get_verdict`,
`get_evidence` and `verdict_bundle` re-derive the public shape, so a retained or malformed
confirmation reads back as `INSUFFICIENT_EVIDENCE`, `frozen=false`, `expires_at=""`. (4)
`_freeze_eligible` is the single predicate used by `_active_case_for`, `is_frozen` and
`seconds_remaining`; it requires finalized + `CONFIRMED_EXPLOIT` + `tx_found` + `evidence_verified`
+ `target_binding == bound` + `frozen`. (5) `reap_expired` clears a retained missing-transaction
confirmation in storage rather than waiting for its bogus window to close. Off-chain, `attest.py`
and `freeze_watcher.py` refuse a record whose `evidence.tx_found` is not `true`.

**Rule learned.** A refusal that is *not* in the downgrade tuple is a silent bypass. The downgrade
set and the refusal-rationale set must be the same set, and the freeze predicate must be a single
shared function rather than a repeated `verdict == CONFIRMED_EXPLOIT` test.

**Evidence.** Old code (temp checkout of `11bb21b`): 3 targeted tests FAIL — recorded in
`/tmp/opencode/missing-tx-old-code.txt`. New code: same 3 tests PASS
(`/tmp/opencode/missing-tx-new-code.txt`); focused suites 134 passed; full `tests/direct` 265
passed in 119.32 s. `genvm-lint` passed (12 methods). Frontend: `tsc --noEmit` clean, Vitest 11
passed, `next build` passed. `npm run lint` fails on **both** old and new code with "Could not find
a configuration file" — pre-existing, the repo has no ESLint config.

**Deployment.** New contract `0x339a30C94d98f739092B8bD73958F2B07fA44A4D` on Studionet 61999,
deploy tx `0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171`; source sha256
`90133351487150313da21ef3f751c369030a63faa604583f8cf28e4e1be312fa` (48,406 bytes), verified
byte-identical against `gen_getContractCode`.

**Two things changed under us on Studionet, and both are landmines for the next session.**

1. *Studionet now charges fees.* `client.deploy_contract(...)` without `fees=` fails; the
   fee-aware ABI is required. `deploy/deploy_studio_dev.py` now reads `sim_getFeeConfig` and
   estimates fees when the network says fees are enabled, instead of branching on the network
   name. Deploy SDK is `genlayer-py==0.19.2` in `.venv-deploy`.
2. *The adjudicator changed.* Studionet's model is now an LLM-router policy (`llm-router` /
   `policy:prd-gpt-6.1-sol`; gpt-6.1-sol, gemini-3.5-flash-lite, gpt-oss-120b). It returns
   `INSUFFICIENT_EVIDENCE` for the October staged receipt — five attempts, including the exact
   claim that confirmed on 2026-10-20. The new model asks for recipients, amounts and credits the
   digest structurally does not carry. **This is a live-model limitation, not a contract defect.**
   Do not manufacture a second confirmed case to replace it; the project has exactly one live
   `CONFIRMED_EXPLOIT` and it stays on the v1 contract.

**Also: Base Sepolia's publicnode endpoint now prunes the October receipt**, so a known
transaction reads as missing. Use the archive endpoint `https://base-sepolia.gateway.tenderly.co`
everywhere evidence is fetched. A pruned node masquerading as "transaction not found" is exactly
the condition the new invariant protects against, so it must not be mistaken for the bug.

**Live proof.** Case `live-missing-tx-fix-final`, GenLayer tx
`0x6b7a81ab809af49562fbe69a6a284a91bec2e3be50bc44ae7143576cad37331f`: verdict
`INSUFFICIENT_EVIDENCE`, `frozen=false`, rationale *"contract-verify: the fetched transaction was
not found; refusing to confirm or arm"*. Negative control `control-deposit-not-an-exploit-final`
returned `FALSE_REPORT`, which proves the model was live and discriminating, so the refusal came
from the contract.

**What could not be re-exercised live.** The valid-confirmation→freeze path cannot be re-run on
the current deployment: the current model will not confirm the October receipt, and the demo pool
holds 5 wei while the GenLayer key holds 0 wei on Base Sepolia, so the staged exploit cannot be
re-staged. The happy path is covered hermetically and by the 2026-10-20 live run on v1. The
off-chain broadcast is blocked the same way: `.env` has only `GENLAYER_PRIVATE_KEY` and
`GENLAYER_ADDRESS`; `BASE_SEPOLIA_PRIVATE_KEY`, `BASE_SEPOLIA_RPC_URL`,
`CORDON_ATTESTER_PRIVATE_KEY` and `CORDON_ATTESTER_ADDRESS` are absent.
