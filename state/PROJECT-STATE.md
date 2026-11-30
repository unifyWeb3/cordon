# Project state — adjudicated emergency pause

Updated 2026-10-02. Repo: `/home/unify/mys` (git initialised during this build, 7 commits).

## What exists

| Milestone | Status | Evidence |
|---|---|---|
| M0 consensus gate | **done** | 38 hermetic tests, `tests/direct/` |
| M0b EVM-emit gate | **done — negative result** | `M0B-R1-EVM-EMIT.md` |
| M1 contract v1 | **done** | `contracts/emergency_halt.py`, 11 methods |
| M2 evidence + auto-expiry | **done** | `tests/direct/test_freeze_and_expiry.py` |
| M3 EVM action | **partial** | verdict + expiry verified live; EVM `emit()` **unverified** |
| M4 frontend | **done** | `web/`, `next build` EXIT=0 |
| M5 demo target | **partial** | `demo-target/HaltablePool.sol` written, **not deployed** |
| M6 adversarial script | **done** | `deploy/submit_proof.py`, `tests/direct/fixtures.py` |
| M7 docs | **done** | `README.md`, `docs/integration.md`, `deploy/README.md` |
| M8 rubric self-review | **done** | `M0-RUBRIC-SELF-REVIEW.md` — 7 lines Met, 1 partially, 1 weak, 1 not done |
| M9 demo video | **done** | `demo/cordon-demo.mp4` (41s, silent) via `scripts/make_demo_video.py` |
| M9 public post | **not started** | needs your account; `docs/SUBMISSION.md` is drafted |

## Deployed

`0x339a30C94d98f739092B8bD73958F2B07fA44A4D` — Studionet (chain 61999), deployed 2026-11-30 with
the missing-transaction invariant (deploy tx
`0xf3528f4d26b478c7cc1af9e03a0a7f5ad34bf65c0e9645195d65a5a242124171`).

Previous: `0x95be4d883F89F28CF9cE986e1B400c8CB0808201` — Studionet, deployed 2026-10-20. Still live
and still holds the project's one confirmed case (`staged-exploit-vulnpool`).

Not studio-dev: contract execution is broken there (see below).

## Verification status

| Check | Command | Result |
|---|---|---|
| Hermetic suite | `.venv/bin/python -m pytest tests/direct/ -q` | **265 passed** in 119.32s (2026-11-30) |
| Contract lint + SDK validation | `.venv/bin/genvm-lint check contracts/emergency_halt.py` | **passed** (12 methods) |
| Frontend types | `web/node_modules/.bin/tsc --noEmit` | **clean** |
| Frontend rendered | operator loaded the running app, 2026-10-03 | **confirmed** |
| Production deploy | cordon-oxunify.vercel.app, readyState=READY | **confirmed** |
| Production read | `/case/live-missing-tx-fix-final` 200 + live verdict `INSUFFICIENT_EVIDENCE`, `frozen=false` | **confirmed** 2026-11-30 |
| Demo video | 41.2s, 1600x900, 1101 frames | **rendered + spot-checked** |
| Frontend build | `web/node_modules/.bin/next build` | **EXIT=0** |
| Live consensus | `deploy/submit_proof.py` | MAJORITY_AGREE. 2026-11-30: missing-tx case → `INSUFFICIENT_EVIDENCE`, `frozen=false`; negative control → `FALSE_REPORT`. The October staged receipt now returns `INSUFFICIENT_EVIDENCE` — Studionet's adjudicator changed (LLM-router policy). |

`npm run lint` fails on every commit, before and after the 2026-11-30 change: the repo has no
ESLint config, so the script exits 1 with "Could not find a configuration file". Pre-existing.

Suite runtime is ~82s rather than ~25s because an unrelated Rust build on the shared host is
loading the CPU. Test count and behaviour are unchanged.

## Environments

| venv | Contents | Purpose |
|---|---|---|
| `.venv` | `genlayer-test==0.28.0` (pins `genlayer-py==0.9.0`), `genvm-linter==0.10.0` | tests |
| `.venv-deploy` | `genlayer-py==0.19.2` | deploy / submit |

`genlayer-test` hard-pins `genlayer-py==0.9.0`, so the test env cannot be upgraded without
breaking the pinned harness.

## Known-broken things

1. **studio-dev (61997) cannot execute contracts.** Every deploy, including the 20-line
   `contracts/minimal_probe.py`, finalizes `FINISHED_WITH_ERROR` / `MAJORITY_AGREE` /
   `num_of_rounds=0`, with and without `leaderOnly`, and registers no contract. Identical code
   runs on Studionet. `gen_dbg_traceTransaction` is also absent there.
2. **EVM `emit()` unverified.** Silent no-op under local GLSim (`gltest`'s WASI mock has no
   `EthSend` branch; `gl_call_generic` maps the failure sentinel to `None` and `_generate_send`
   swallows it). Never observed on real GenVM.
3. **`.view()` (`EthCall`) is broken in the pinned SDK** `1jb45aa8…`: `_generate_view` reads
   `self.parent.address` but the generated proxy only defines `_proxy_parent`.

## Durable lessons (see MEMORY.md)
