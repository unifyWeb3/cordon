# AGENTS.md — Cordon

GenLayer Intelligent Contract for adjudicated emergency pause on DeFi protocols.

Read `state/MEMORY.md` before touching the SDK or the contract; it carries the verified landmines
with the reasoning. This file is the short version plus the facts that are wrong in places you would not
think to look.

## Live deployment

| What | Value |
|---|---|
| Contract (current) | `0x339a30C94d98f739092B8bD73958F2B07fA44A4D` on Studionet, chain 61999 — v2 + the missing-transaction invariant, deployed 2026-11-30 |
| Deploy tx (current) | `0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171` |
| Source sha256 (current) | `90133351487150313da21ef3f751c369030a63faa604583f8cf28e4e1be312fa` (48,406 bytes), byte-identical to `gen_getContractCode` |
| Contract (previous, v1) | `0x95be4d883F89F28CF9cE986e1B400c8CB0808201` on Studionet, chain 61999 — still holds the one confirmed case |
| Contract explorer | `https://explorer-studio.genlayer.com/address/0x339a30C9…4A4D` |
| Target protocol | `0xe9797e7102d5B2b35C0DeE0C12257542ddD1359E` on Base Sepolia (deployed 2026-10-20, attester key held) |
| Staged exploit target | `0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed` on Base Sepolia — `VulnerableDemoPool`, **intentionally vulnerable**, frozen live 2026-10-20 on the v1 contract |
| App | `https://cordon-oxunify.vercel.app` |
| Headline case (current deployment) | `/case/live-missing-tx-fix-final` → `INSUFFICIENT_EVIDENCE`, `frozen=false` — the missing-transaction invariant, proven live |
| Headline case (v1, history) | `/case/staged-exploit-vulnpool` → `CONFIRMED_EXPLOIT` (staged, our own vulnerable testnet pool) |
| This run’s transcripts | `docs/live-run-2026-11-30-missing-tx-invariant.md` (the current deployment), `docs/live-run-2026-10-20.md` (the negative result on `HaltablePool`), `docs/live-run-2026-10-20-confirmed.md` (the confirmed→freeze lifecycle on `VulnerableDemoPool`, v1) |

The previous pool `0x9e6c83C8ea2b6d15aBe38105484FDCD6BA91300e` is still on chain but its owner key is
dead and its attester is not one we hold, so **nothing we hold can freeze it**. Ignore it except as
history.

**The app tracks the current deployment.** `web/.env.local` sets `NEXT_PUBLIC_HALT_ADDRESS` to the
v2 address above, so the app's default case is `live-missing-tx-fix-final`. The one confirmed case
(`staged-exploit-vulnpool`) lives on the **v1** address and is therefore *not* readable from the
current deployment — do not point the app back at v1 to make it show, and do not describe the v2
deployment as holding a confirmed case.

**The live adjudication model changed after 2026-10-20.** Studionet's adjudicator is now an
LLM-router policy (`llm-router` / `policy:prd-gpt-6.1-sol`; gpt-6.1-sol, gemini-3.5-flash-lite,
gpt-oss-120b), and it returns `INSUFFICIENT_EVIDENCE` for the October staged receipt — five
attempts, including the exact claim that confirmed on 2026-10-20. The model wants recipients,
amounts and credits that the digest structurally lacks. That is a live-model limitation, not a
contract defect, and it is not a reason to manufacture a public-target confirmed case.

**Base Sepolia's publicnode endpoint now prunes the October receipt**, which makes a known
transaction look missing. Use `https://base-sepolia.gateway.tenderly.co` (archive) everywhere the
contract reads evidence from.

**`cordon.vercel.app` is a different project** ("Condor Gaming", another account). Vercel subdomains
are globally unique. Do not share that URL.

**Do not use `GENLAYER_EXPLORER_URL`.** It points at Bradbury, chain 4221, while the contract is on
Studionet 61999 — the page resolves and is empty. GenLayer's docs list `explorer-studio.genlayer.com`
for 61999. The contract page path is `/address/<addr>`; `/contracts/<addr>` redirects there.

## Verify against the target, never the return value

This project's recurring defect class is **a call that reports a result contradicting reality**. It
happened four times, and each time the return value was the wrong thing to believe:

- `gl.evm.contract_interface(...).emit()` returns normally and delivers nothing — first under
  GLSim, then on real GenVM. The freeze hop is `deploy/freeze_watcher.py`, off-chain.
- `NEXT_PUBLIC_HALT_ADDRESS` had a zero-address fallback, so a missing variable produced a page that
  rendered cleanly and read nothing.
- `NEXT_PUBLIC_GENLAYER_RPC` had a hardcoded endpoint fallback, so a misconfigured deploy would
  quietly talk to an endpoint nobody chose. Both now throw.
- `genlayer-py` 0.18.0 reports the live contract as **not found** at the correct endpoint, correct
  chain, correct address — while `genlayer-js` reads it. **This defect is open and unfixed.** It
  weakens the watcher delivery-path claim in `docs/integration.md` §5. Use `genlayer-js` for anything
  that reads live state, including `web/scripts/verify-live.mjs`.

## Hard claims that must not drift

The single most important line in this repo: **the contract cannot emit the freeze itself.** Any
copy implying "consensus freezes your protocol" is false to a reviewer who opens the code. Grep the
built output for `does not deliver` / `off-chain watcher` before publishing.

Also standing:

- There is exactly **one** live `CONFIRMED_EXPLOIT`, and it is not evidence about a public protocol:
  `staged-exploit-vulnpool`, a real zero-credit drain of our own **intentionally vulnerable**
  `VulnerableDemoPool` on Base Sepolia, labelled staged. It confirmed because its receipt carried the
  measurable drain shape (`value=SMALL logs=MANY rep=0x7084f547…`) on a transaction sent to the
  target. All cases against the non-vulnerable `HaltablePool` and random public transactions are
  `FALSE_REPORT` / `INSUFFICIENT_EVIDENCE`. Do not generalise the confirmed case to a public target,
  and do not manufacture another.
- **The evidence digest cannot see an ETH outflow.** It carries the transaction's own `msg.value`,
  a log count and selectors — no balance and no transferred amount. A real, complete drain of the
  ETH demo pool was adjudicated live on 2026-10-20 (`staged-drain-plain`) as `FALSE_REPORT`, with
  `value=ZERO logs=FEW rep=`. Never describe the digest as showing funds leaving; the vulnerable
  pool's drain is visible only as receipt *shape* (`SMALL`/`MANY`/repeated topic), not as an amount.
- The old claim that **a truthfully labelled staged test cannot be `CONFIRMED_EXPLOIT`** was wrong as
  a universal statement, and the live record says so. The `staged-exploit-vulnpool` rationale reads
  "Even though the claim labels this a 'staged test,' the on-chain behavior (MANY logs, repeated
  identical event, successful execution draining funds…" and confirms on the receipt. The earlier
  `FALSE_REPORT` was driven by `value=ZERO logs=FEW`, not by the label alone. Both transcripts are
  dated 2026-10-20; keep the distinction between the target and the receipt.
- No claim of beating Kelp's 46-minute response. Consensus takes ~1 minute and is tier-2 judgement
  for ambiguous cases, not a deterministic tripwire.
- Runtime evidence must be **emitted by the page**, not asserted in prose.
- Never print, log, or commit any `.env` value. Report key names only. Public endpoints included.

## Checks

```bash
# contract logic — hermetic, no network, 265 tests, ~120 s
.venv/bin/python -m pytest tests/direct -q

# live deployment, prints expected vs actual, exit 0 on pass
cd web && node scripts/verify-live.mjs [caseId]

# frontend
cd web && ./node_modules/.bin/tsc --noEmit && ./node_modules/.bin/next build

# demo video (silent walkthrough; needs playwright + ffmpeg + a chromium already on disk)
python scripts/make_demo_video.py --check
```

Two venvs on purpose: `.venv` (genlayer-test 0.28.0, pins genlayer-py 0.9.0) for tests,
`.venv-deploy` (genlayer-py 0.19.2) for deployment. They are not interchangeable.

## Pinned versions

- `genlayer-js` **1.1.8**. 2.0.0-rc.1 encodes the method under an empty-string key and breaks every
  read. Reason recorded in `web/package.json`.
- `next` **15.5.27**, inside the 15.x line. Vercel *blocks* deploys on critical advisories rather
  than warning. Going to 16.3.8 to clear the last moderate one is a semver major — take it
  deliberately, not as part of another change.

## Boundaries

- `contracts/emergency_halt.py` is the deliverable. Do not modify it during frontend or docs work;
  report suspected bugs instead.
- `studio-dev` is unusable: fee-charging, no published Python SDK speaks its ABI, and every deploy
  returns `FINISHED_WITH_ERROR` with `num_of_rounds=0`. The brief named it; Studionet is the live
  target. `deploy/README.md` has the evidence.
- Base Sepolia's clock runs ~53 s ahead of this host. Any deadline must use chain time, or `freeze()`
  silently reverts.