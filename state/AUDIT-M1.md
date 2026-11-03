# AUDIT-M1 — hostile-steward audit of the accepted baseline

Written for Milestone 1. Every tool/endpoint below was reachable and re-checked on
**2026-11-03** from this host unless marked otherwise. Repo tag: `baseline-accepted` = `238be54a41e83056904e12dc8765d46fc976288c`
(current default-branch HEAD at the time). Findings, not fixes.

## 0. Baseline identity, verified

| What | Value |
|---|---|
| Tag | `baseline-accepted` @ `238be54a41e83056904e12dc8765d46fc976288c` |
| IC (Studionet 61999) | `0x95be4d883F89F28CF9cE986e1B400c8CB0808201` |
| IC source == deployed | `sha256 813dc8972406b195be14980e2b9ddf22d9276372837d8beb66339d7ec924be96`, 32,289 bytes, via `gen_getContractCode` (keyless JSON-RPC) — **MATCH** |
| Vulnerable demo pool (Base Sepolia 84532) | `0x4d7b0793476Ce614539feC663fccD4ab6f1eFaed` |
| Non-vulnerable pool `HaltablePool` | `0xe9797e7102d5B2b35C0DeE0C12257542ddD1359E` |
| Dead-attester pool (do not use) | `0x9e6c83C8ea2b6d15aBe38105484FDCD6BA91300e` |
| Repo == HEAD == `main` == `milestone-1` at tag time | yes (`git status` clean) |

## 1. What is current in the ecosystem NOW (all checked 2026-11-03)

### Networks (docs.genlayer.com/developers/networks, page `last_updated: 2026-10-20`)

| Network | Chain ID | Notes |
|---|---|---|
| Testnet **Bradbury Phase 2** | **4221** | "Production-like with real AI/LLM workloads." GenLayer Chain RPC `https://rpc.testnet-chain.genlayer.com`; faucet `testnet-faucet.genlayer.foundation`; explorer `scan.testnet-chain.genlayer.com`. Warning to verify genesis block `0x17d897…` and AddressManager `0x3F71AE…` before sending funds. GenLayer node RPC is "use the Phase 2 node RPC published in the release announcement, or your own qualified node" — no single canonical endpoint. |
| **Studionet** | **61999** | Hosted dev, stable, built-in faucet. `https://studio.genlayer.com/api`; explorer `explorer-studio.genlayer.com`. **Verified live from this host on 2026-11-03**: `eth_chainId` → `0xf22f` (61999); `gen_getContractSchema` for the baseline IC → 11 methods; `sim_fundAccount(<addr>, 1e18)` → HTTP 200 with a GenLayer tx hash; `eth_blockNumber` → `0x6ae9…`; `gen_getContractCode` → the byte match above. |
| Studio dev (RC) | 61997 | Fee-charging; still **not** usable by any published Python SDK contract execution. |
| Localnet | 61127 | `glsim`/Studio local. |

**Studionet cannot host an EVM contract.** Verified directly on 2026-11-03:
`eth_sendRawTransaction` returned a *GenLayer* transaction (status `FINALIZED`, receipt
`blockNumber: 0x0`, GenLayer-style logs, `contractAddress: null`); `eth_getCode` for the IC
returns `0x`; `eth_gasPrice` returns `0x0`. There is no place in Studionet to deploy the
EVM-side target. **Consequence: any redeployed EVM target still needs Base Sepolia (84532) and
that needs gas, which needs a human faucet action or an accessible key.** (See §4.)

### Tooling releases (pypi.org / registry.npmjs.org / api.github.com, 2026-11-03)

| Package | Baseline pinned | Latest stable | Latest RC | Note |
|---|---|---|---|---|
| `genlayer-test` | 0.28.0 | **0.29.2** (2026-04-20, pins `genlayer-py<0.17`) | — | 0.28.0 hard-pins genlayer-py 0.9.0; repo keeps it deliberately. |
| `genlayer-py` | 0.9.0 (test) / 0.18.0 (deploy) | **0.18.0** (2026-04-22) | 0.19.0-rc.2 (2026-09-03) | 0.18.0 is what deploy scripts use. |
| `genvm-linter` | 0.10.0 | **0.11.0** (2026-06-04) | 0.11.1-rc.2 | Probe running in §7. |
| `genlayer-js` | 1.1.8 | **1.1.8** (2026-05-06) | **2.0.0-rc.2** (2026-10-19; dist-tag `rc` modified 2026-10-19) | AGENTS.md pin "1.1.8 because 2.0.0-rc.1 breaks reads" still stands for stable; 2.0.0 line is RC-only. |
| `genlayer-studio` | — | v0.123.0-rc.5 (2026-09-03) … **v0.123.0-rc.7** (2026-09-17) | RC | Studio web app releases ahead of Studionet. |
| `genlayer-project-boilerplate` | — | **v0.2.0** (2025-12-09) | — | Recommended starting point (docs). |

Python **3.12** is required by the pinned toolchain (and `requires-python >=3.12,<3.13`).
The host ships 3.14 only, so 3.12.16 was installed via `uv` into `/tmp/opencode/pythons`.
Node **18+** (docs); this host used the official 22.14.0 binary in `/tmp/opencode/tools`.

### Portal / Builder Program (portal.genlayer.foundation, SPA bundle re-extracted 2026-11-03)

New bundle: `assets/App-BlLQ5I-1.js` (4.0 MB), replacing the 2026-10-01 capture. Relevant
strings, verbatim from the bundle:

- Category **Milestone**: *"An improvement to an accepted project"*; criteria: *"Builds on the
  accepted version."*, *"Documented delta."*, *"Substantial improvement."*
- *"The delta from the last accepted state is what gets evaluated."*
- *"The same work does not count twice."*
- *"This category is strict. Most submissions are rejected."*
- Rejection reason: *"The use case or implementation falls short. Fixes or new evidence
  require a new submission, which uses a slot."*
- Milestone eligibility: *"Milestones can only be accepted for a contribution approved for
  Project Explorer and owned by the selected user."*
- Notes: *"Submission notes must state exactly what changed and why it matters."*
- Steward suspension: *"Steward suspensions still block new milestones."*
- Community reviews affect Explorer visibility only, not points; *"Automatic hiding does not
  reverse rewards or prevent new milestones."*

Reviewer heuristics therefore: the milestone must be visibly built on `baseline-accepted`, the
notes must be a precise changelog, and every claim needs a commit + test + live tx. No other
GenLayer project is named or referenced here by design — no wording or code was copied from
anywhere.

### GenLayer Foundation (genlayer.foundation, 2026-11-03)

- Rolling Builder Program on **points.genlayer.foundation**; points have no monetary value; it is
  not a dated hackathon. Steward review; acceptance rate ~18.5% (site's own figure). Portal:
  GitHub OAuth verified; contributions reviewed by stewards. Categories include
  "Projects & Milestones". Grants mission is "programmable trust"; builders are invited to apply.

### Fee model, as documented now

- Studionet: no real fees — `sim_fundAccount(addr, 1e18)` is the funding mechanism (verified
  2026-11-03); `eth_gasPrice` = 0x0; GEN is simulated.
- Studio dev / Bradbury: **fee-charging**. Docs describe writes requiring
  `client.estimateTransactionFeesForWrite(...)` and a `fees: {distribution, feeValue}` object
  (`/developers/intelligent-contracts/tooling-setup`, `/developers/decentralized-applications/writing-data`).
- No published Python SDK encodes the studio-dev fee ABI; unchanged from the baseline finding.

## 2. Baseline known limits (stated in its own docs), plus newly measured ones

1. **One attester key** (`0xaA1444…`) signs every permitted freeze; the pool bounds it only by
   `MAX_WINDOW=3600`. Trust is narrowed, not removed.
2. **Freeze delivery is off-chain and relay-dependent** — the IC cannot emit; `deploy/attest.py`
   signs, `deploy/freeze_watcher.py` broadcasts and pays gas. A relay can withhold a freeze it
   should carry (it just cannot forge one).
3. **Expiry never observed live.** The 2026-10-20 confirmed freeze's window closed
   2026-10-20T09:24:41Z; nobody re-read `isFrozen()` afterwards, and the IC's owner key is dead so
   its `default_freeze_seconds` cannot be shortened. The baseline lifecycle claim has a hole in it.
4. **Target-binding downgrade was never isolated live.** In the only wrong-target live control,
   the model itself returned `INSUFFICIENT_EVIDENCE`; `_record` never saw a `CONFIRMED_EXPLOIT`.
   Which layer refused is unproven.
5. **The persisted evidence digest is not verified by consensus.** Only the `verdict` enum is
   compared. A leader can record any digest it likes; the contract stores it, and only re-derives
   `evidence_signature` from it. Nothing stops a fabricated `value/logs/to` reaching the public
   record.
6. **Digest `evidence_mode` is broken by design for freezing but not blocked by the contract.**
   `digest` mode lets the submitter supply `to` and every field; a `CONFIRMED_EXPLOIT` in digest
   mode could arm a freeze on an arbitrary address from fabricated evidence. Only an off-chain
   convention (attest.py refuses digest) stands in its way.
7. **`submit_proof` takes `evidence_url`** — in `digest` mode the caller points the contract at
   an arbitrary URL to fetch. Unauthenticated, and it creates public state from caller input.
8. **No input validation.** `case_id`, `target`, `tx_hash` are not checked for shape; a caller
   can create state about an arbitrary "target" string.
9. **No cross-case uniqueness for a transaction.** The same drain can be resubmitted under N case
   ids; `freeze_count`/`submit_count` inflate and the IC-side record shows many "frozen" arms for
   one underlying event. (The EVM pool caps extension, but the IC-side state does not.)
10. **`genvm-lint check` fails on the documented command.** `genvm-linter==0.10.0` resolves its
    `latest` asset (`genvm-universal.tar.xz`) and 404s. (This is what `AGENTS.md` records; the
    2026-11-03 probe with 0.11.0 is in §7 — not called fixed until the command actually passes.)
11. **No committed single source of truth for addresses** — 14+ copies across `AGENTS.md`,
    `README.md`, `docs/`, `deploy/`, `web/.env.example`, `web/src/*`. Nothing fails when one
    diverges.
12. **`README.md` references another project by name** ("BuildersClaw") and cites a prize it won.
    That is off-brand and contradicts the rule that the notes never reference other projects or
    authors. `web/src/lib/content.ts` reuses the same motif.
13. **`web` pins Next `^15.5.27`**; the lockfile should be re-checked against the current 15.x line
    at build time (see Stage 8). Also: `web` has no test for the contract-state → UI-state mapping,
    so a refusal the contract performs can still render as an available action.
14. **Expiry mirror semantics.** The IC's `is_frozen()` is a read of its own `expires_at`; the real
    deadline is the pool's `frozenUntil`. Two systems, two clocks, one "frozen". Any copy that
    conflates them overclaims.
15. **`genlayer-py` live reads unreliable**; `genlayer-js` is the only confirmed live reader.
16. **The `verify-live.mjs` default case** and `page.tsx` DEFAULT_CASE both track
    `staged-exploit-vulnpool` on the *old* address — after a redeploy they must move together.

## 3. Environment reality of this run (why some items are blocked, not excused)

| Check | Status | Note |
|---|---|---|
| Python 3.12 | installed (uv, `/tmp/opencode`) | host has 3.14 only |
| node | installed (22.14.0 binary in `/tmp/opencode`) | host has none |
| `.venv` (`uv sync`) | created | 215 tests expected; tree restored |
| `.venv-deploy` (genlayer-py 0.18.0) | created | for deploy/reads |
| `.env` / keys | **absent**; baseline deployer lives at `/root/cordon/.env`, mode 600, unreadable from this uid |
| Base Sepolia deployer `0x725Cd4d9…Ad7` | balance `0x2421bb26770aa` ≈ 0.000663 ETH — spendable only by a key nobody can read here |
| Git credentials / `gh` | **absent** — `git push` prompts for a username |
| Vercel token | absent |
| Network | outbound HTTPS works |

## 4. Which limits this milestone can and cannot remove

**Can, with the tooling verified live on 2026-11-03:** #4, #5, #6, #7, #8, #9, #11, #12, #13, #16, #3 (IC-side live expiry with a live owner key).
**Cannot, without a funded Base Sepolia key:** #1, #2 (EVM-side re-freeze on a *new* target), #7 (strict typed-data digest verified by a *new* pool), and any claim about a *new* EVM deployment.
**Cannot change by design, and will be stated instead of hidden:** #2's relay withholding, #14's two-clock mirror, #15.

## 5. Verified-asset list for the submission (all reproducible)

- tag `baseline-accepted`
- `sha256sum contracts/emergency_halt.py` == `gen_getContractCode` base64 sha256
- `docs/MILESTONE-1.md` (claim → commit → test → live tx)
- live re-adjudication of `0x5fca99a5…` (the staged-exploit receipt, our own vulnerable demo
  pool, labelled staged) on a **new** IC address
- live short-window expiry observation on that IC
