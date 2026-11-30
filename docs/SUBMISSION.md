# Submission notes

Drafted against the portal's required three-part instruction `[A6]`: **what it does**, **the problem
it solves**, and **how to use it**. Trim to taste, but keep the three headings — the form asks for
them.

Repo: <https://github.com/unifyWeb3/cordon> (public)
Live app: <https://cordon-oxunify.vercel.app>
Headline case: <https://cordon-oxunify.vercel.app/case/live-missing-tx-fix-final>
Demo video: [`demo/cordon-demo.mp4`](demo/cordon-demo.mp4) — 41 s, silent

Not `cordon.vercel.app` — that subdomain belongs to an unrelated project called *Condor Gaming*.
Vercel subdomains are globally unique, so the short name was never available for this repo.

---

## What it does

**Cordon** is a GenLayer Intelligent Contract that adjudicates exploit reports against DeFi
protocols and issues a freeze that expires on its own.

Anyone can propose a freeze. Nobody performs one alone. The contract reads the referenced
transaction directly from the protocol's own public JSON-RPC endpoint — no oracle, no indexer, no
API key — reduces it to a set of **stable fields**, and asks a committee of validators for one
discrete verdict:

| Verdict | What happens to the target |
|---|---|
| `CONFIRMED_EXPLOIT` | A freeze is armed, with a **mandatory auto-expiry**. No human performs it. |
| `FALSE_REPORT` | Nothing happens. The evidence contradicted the claim. |
| `INSUFFICIENT_EVIDENCE` | Nothing happens. There is nothing unambiguous to judge. |

The result is a discrete enum, not a scalar risk score. A protocol cannot be "partially frozen".

The property that matters: **a wrong freeze lifts itself.** Freeze authority is time-boxed by
construction, so being wrong is bounded rather than permanent.

## The problem it solves

Today, freeze authority in DeFi is a single unaccountable privileged key. That is bad in both
directions, and both directions have cost real money:

- **Too slow.** Kelp DAO's pauser multisig froze a protocol 46 minutes after a ~$292M drain.
- **Too dangerous to use.** Aave is in SDNY fighting a freeze of 30,766 ETH (~$73M) applied to
  Arbitrum DAO.

The circuit breakers are controlled by humans, which the Curve founder Michael Egorov named as an
attack surface in itself: *"The circuit breakers are controlled by humans, which means they could
become a potential vulnerability themselves."*

A freeze that a single key can apply is a key worth attacking. A freeze that only a validator
committee can arm, whose expiry is enforced on-chain, removes both the single point of failure and
the incentive to hold the key.

Cordon is **not** a replacement for a deterministic tripwire. Consensus takes about a minute, so
it is tier-2 judgement for ambiguous cases. Pair it with one.

## How to use it

**Read the app — no setup, no wallet.** <https://cordon-oxunify.vercel.app> renders a real
adjudication recorded against the deployed contract on GenLayer Studionet (chain 61999), and every
case has a shareable link at `/case/<caseId>`.

**Run the tests.** The contract is hermetic — 265 tests, no network:

```bash
uv sync
uv run pytest tests/direct -q
```

**Point it at your own protocol.** The integration path is documented in
[`docs/integration.md`](docs/integration.md): submit a proof with a target address, a transaction
hash, and a claim. The contract reads that transaction itself.

## Latest fix (2026-11-30)

The contract now enforces one invariant end to end: **evidence whose `tx_found` is false can never
hold a confirming verdict and can never arm a freeze.** It is applied where the model's verdict
enters the contract, where the record is written, where the record is re-read, and at every freeze
eligibility check, so a retained or malformed `CONFIRMED_EXPLOIT` on missing evidence is downgraded
instead of trusted. The off-chain attester and relay refuse the same record independently. A
regression test drives the mocked model to *confirm* a missing-transaction case and asserts that
the stored verdict is non-confirming, no freeze is armed, and a freeze attempt is rejected; the
`tx_found == true` confirmation→freeze path is kept and tested.

Live on Studionet at `0x339a30C94d98f739092B8bD73958F2B07fA44A4D` (deploy tx
`0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171`), case
`live-missing-tx-fix-final`, GenLayer tx
`0x6b7a81ab809af49562fbe69a6a284a91bec2e3be50bc44ae7143576cad37331f`: verdict
`INSUFFICIENT_EVIDENCE`, `frozen=false`, rationale *"the fetched transaction was not found;
refusing to confirm or arm"*.

## What I want feedback on

- **Is the stable-field boundary right?** Block number, gas, timestamps, raw logs and raw bodies
  are dropped before consensus, because two honest nodes reading the same transaction must not
  disagree on the evidence. A test asserts byte-identical digests across differing blocks and gas.
  I would like a reviewer's opinion on whether that set is correct or over-narrow.
- **Is a discrete enum the right output shape** for an automated circuit breaker, versus a score
  with a threshold?
- **The freeze delivery hop is not what the brief assumed.** See below — this is the part most
  likely to be wrong.

## Honest limitations

Stated plainly, because a demo that overclaims is worse than one that does not:

1. **The contract cannot itself deliver the freeze transaction.** `gl.evm.contract_interface(...).emit()`
   does not deliver — verified first under GLSim, then against a probe contract on Studionet, where
   it silently no-ops. The `emit` calls have since been **removed** from the contract, so there is no
   longer a call that reports a success it did not achieve. The last hop is off-chain and split in
   two: `deploy/attest.py` signs a statement naming the case, the pool and the deadline, and
   `deploy/freeze_watcher.py` carries it and pays the gas. The **attester** key is the one that can
   freeze, and with one attester configured that is still a single key — bounded by the pool's
   maximum window, but single. The **relay** key cannot freeze at all: it can neither choose the
   pool, the verdict nor the deadline, because any edit breaks the signature. As the pool's `owner`
   it can clear a live deadline early and can never create or extend one — the two write sites are
   enumerated in `tests/direct/test_haltable_pool.py`, and a deployment that does not want the gas
   payer to hold even that can give `owner` a different address. So the honest summary
   is that an unaccountable pause key has been replaced by an attributable, window-bounded
   signature; the trust property the project set out to remove is narrowed, not eliminated.
   Full write-up in the README under *Tested, and found broken*.

2. **There is exactly one live `CONFIRMED_EXPLOIT`, and it is a staged test, not a public drain.**
   It is `staged-exploit-vulnpool`: a real zero-credit drain of our own **intentionally vulnerable**
   testnet pool on Base Sepolia, confirmed and frozen live on 2026-10-20. It lives on the
   2026-10-20 deployment (`0x95be4d88…8201`). Every case against a non-vulnerable pool or a random
   public transaction is `FALSE_REPORT` or `INSUFFICIENT_EVIDENCE`, which is the correct verdict for
   them. On the **current** deployment (`0x339a30C9…4A4D`) there is no confirmed case at all:
   Studionet's adjudicator changed after 2026-10-20 (it is now an LLM-router policy rather than the
   model that confirmed the receipt), and five attempts against that same receipt returned
   `INSUFFICIENT_EVIDENCE`. The freeze-arming path is therefore covered by the hermetic suite and by
   the 2026-10-20 live run, not by a fresh live run. Manufacturing a fake drain to produce one would
   have been dishonest.

3. **Not deployed to studio-dev**, the brief's stated target. It is fee-charging and no published
   Python SDK encodes its ABI; every deploy returned `FINISHED_WITH_ERROR` with `num_of_rounds=0`,
   including a 20-line probe contract. The live deployment is on Studionet. (Studionet itself became
   fee-charging after the first deployment; the deploy script now reads the network's fee config and
   uses the fee-aware ABI when it is on.)

4. **Consensus is not a deterministic tripwire.** Roughly a minute, and validator rotation can
   change the answer: one recorded tx was re-run four times and rotated between `FALSE_REPORT` and
   `INSUFFICIENT_EVIDENCE` on a byte-identical digest. It settled toward the conservative verdict.
   Both times, nothing was frozen.

5. **A `genlayer-py` read failure was observed against the previous deployment and does not
   reproduce against the current one.** `genlayer-py` 0.18.0 reported
   `Contract 0x37E08A26… not found` for a contract that `genlayer-js` 1.1.8 read successfully at
   the same endpoint on the same chain. Reproduced twice; endpoint, chain, address and existence
   all ruled out. On 2026-10-17, after the redeployment, the same SDK version read
   `0x95be4d88…` — schema, `stats()` — with no error, so whatever it was, it was specific to that
   contract rather than to the endpoint. The relay does not depend on it either way: it reads
   keyless, which it has to do regardless because the SDK's read path requires a private key.