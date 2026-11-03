# MILESTONE-PLAN — Milestone 1 decision

Frozen 2026-11-03. Scope below is final: no additions except fixes for verified blockers or
security issues found in Stages 4–5. Baseline: tag `baseline-accepted` (`238be54…`).

## Candidates evaluated

### Option A — M-of-N attester threshold on the target + strict typed-data digest
- **What:** new `HaltablePool`/`VulnerableDemoPool` v2: constructor takes N attesters and M
  required signatures; `freezeFromAttestation` verifies M distinct signatures over a strict
  EIP-712 typed-data digest (`hashTypedDataV4`-equivalent), per-case replay protection; the IC
  emits the matching digest view; new deployment on Base Sepolia; relay signs with N keys.
- **Pros:** directly removes the single-attester trust the baseline admits; the most
  review-legible milestone; matches "new contract functionality" and "security improvement".
- **Cons:** needs a *new* EVM deployment on Base Sepolia = gas = a human faucet action and a
  readable key. Neither exists here: the funded Base Sepolia deployer is mode-600 at
  `/root/cordon/.env` and unreadable from this uid; `git` has no credentials; `gh` is absent.
  Half of the work would be shipped unproven, which this repo's rules forbid. It also doubles the
  review surface (Solidity + IC + relay) and any consensus surprise lands at the worst time.
- **Strongest argument against:** it is the right milestone and the wrong one *this week*: it
  cannot be proven live here at all, so the submission would be a design note.

### Option B — IC v2: verified evidence, deterministic target binding, observed live expiry
- **What:** evolve `contracts/emergency_halt.py`; new Studionet deployment; new claims below.
- **Pros:** every step is executable on Studionet, which is verified working from this host;
  touches the exact artifacts the portal evaluates (the contract, the record, the tests, the
  live chain); closes five audit limits with live proof instead of prose.
- **Cons:** does not reduce the single attester; the delivery hop stays off-chain.
- **Strongest argument against:** "this is hardening, not new work" — answered by the new
  contract functionality (`verdict_bundle`, evidence verification by consensus, submitter-SSRF
  removal, cross-case active-freeze rule) *and* by the live proofs, including the one the
  baseline never had: observed expiry.

### Option C — Observed expiry + unfreeze only
- **What:** point the deployed IC at a short window, wait, observe `isFrozen() == false`.
- **Pros:** tiny, certain, honest.
- **Cons:** no contract functionality, no new deployment, nothing for a steward to diff; it is a
  measurement, not progress. Rubric explicitly rejects thin upgrades.
- **Strongest argument against:** it would not move the project at all.

### Option D — Off-chain threshold/aggregation relay + third-party integration
- **What:** a relayer that collects M-of-N attestations and an HTTPS watcher feed.
- **Pros:** adoption-shaped; cheap.
- **Cons:** adds a new trusted component instead of removing one; no contract change, so the
  repo-vs-baseline delta is docs + a script; nothing live can be claimed about a third party
  that has not agreed to use it.
- **Strongest argument against:** it makes the trust model worse (one more key in the loop)
  while claiming to make it better.

### Option E — Redeploy everything to Bradbury Phase 2 (chain 4221)
- **What:** the same IC, redeployed on the newest network with real LLMs.
- **Pros:** "a new deployment"; current toolchain; visible.
- **Cons:** no canonical single RPC; Bradbury fees and wallet bootstrap differ; the app and the
  documented live record would be orphaned; a cold redeployment proves nothing new about the
  project; funds are faucet-gated (human). It also strands the one confirmed replay record.
- **Strongest argument against:** breadth is not depth; it delays every proof and fixes none of
  the six limits.

### Option F — Strict EIP-712 typed-data digest, no Solidity change
- **What:** replace `abi.encodePacked` with an `abi.encode` typed-data encoding in Python and in
  the IC's digest helper; keep the pool as-is.
- **Pros:** standards-compliant; deletes the hand-kept width table and its 1-byte `bool`.
- **Cons:** the deployed pool verifies the *old* encoding, so switching silently breaks the one
  property the project proved — a valid attestation would stop freezing. It can only become
  honest when paired with the Option-A redeployment, which needs funding.
- **Strongest argument against:** shipping it alone ships a signature mismatch.

## Chosen: Option B (with C folded in and D's integration surface as a view)

**Chosen scope — all must ship, all must be verifiable:**

1. Evolve `contracts/emergency_halt.py` → v2, same project, new deployment on Studionet
   (`baseline-accepted` tag retains v1). `stats()` reports `version=2`.
2. **Evidence verification by consensus** — `validator_fn` compares `verdict` *and*
   `digest_signature()` of the stable digest the leader reports; a digest that does not match
   the validator's own disqualifies the leader result. Rationale remains never-compared.
3. **Deterministic target binding, isolated from the model** — inside `leader_fn`, if the
   fetched `to` differs from the submitted `target`, the verdict is `INSUFFICIENT_EVIDENCE`
   with a fixed contract-authored rationale and `exec_prompt` is **never called**. Audit #4
   closed as a live control, not as a model-dependent downgrade.
4. **Digest-mode can never arm a freeze** — any record whose `evidence_mode != "jsonrpc"` that
   would confirm is downgraded by the contract, recorded as such. Audit #6 closed at contract
   level.
5. **Submitter-SSRF removed** — an attacker-supplied `evidence_url` in `jsonrpc` mode is
   ignored; only the constructor-configured source speaks in jsonrpc mode. Audit #7 closed.
6. **Input validation** — `case_id`, `target`, `tx_hash` shape-checked before any storage
   write; nothing global can be created about a malformed address. Audit #8 closed.
7. **Cross-case active-freeze rule** — at most one *live* adjudicated freeze per target in the
   IC (`active_freeze_by_target`), refusing concurrent arms and clearing on expiry/reap.
   Audit #9 closed. (EVM non-extension rule unchanged.)
8. **`verdict_bundle(case_id)` view** — canonical read-only integration payload
   (case, target, tx, verdict, expiry epoch, evidence fingerprint) so a third-party protocol or
   attester can consume one object instead of two records. Part of Option D, done where it can
   be proven.
9. **Observed live expiry** — after the live CONFIRMED_EXPLOIT, the window (180 s) is watched;
   `is_frozen` / `seconds_remaining` / budget read both sides of the boundary; `reap_expired`
   returns true; state is restored to a 3600 s default afterwards. Audit #3 closed.
10. **Addresses in one source of truth** + `scripts/check_address_divergence.py`; web reads the
    new contract through existing env vars; docs/README/AGENTS/MILESTONE updated; dated run
    transcripts left untouched. Audit #11 closed.
11. **README first screen** — what changed since the accepted version; no reference to any other
    project or author. Audit #12 closed. Web gets a pure `deriveCaseState()` used by the case
    page, with unit tests asserting it against the contract's known state machine. Audit #13
    closed.

**Explicitly not in this milestone:** the EVM M-of-N threshold redeploy (Option A) — it is the
*next* milestone and is blocked on a funded Base Sepolia key, which this host cannot read;
Bradbury Phase 2 (Option E); strict EIP-712 (Option F) — same dependency; the off-chain watcher,
which remains unchanged and un-trusted-but-present; and any claim that the relay can or cannot do
a thing that it plainly can (withholding an authorised freeze is possible and is stated).

## Why this counts as "clear new work"

Against `docs/MILESTONE-1.md`'s before/after table: a new contract lineage (v2), a new
deployment address, **five** contract-level controls that live on the chain with their own
tests, a new public integration view, live confirmation on the real 2026-10-20 drain receipt,
a live deterministic-refusal control that cannot be passed for the wrong reason, a live expiry
observation, address governance with a divergence test, and a first screen that states its own
limits. Nothing in it restates the accepted submission.

## Claims this milestone will and will not make

**Will:** v2 conserved the v1 interface; evidence is consensus-checked; target binding is
contract-side and model-free; digest mode cannot freeze; the new contract confirmed the real
2026-10-20 drain receipt live; expiry was observed live; addresses are now divergence-checked.
**Will not:** any claim about a *new* EVM target deployment; any claim that the relay is
trustless; any claim the digest sees amounts; any claim the staged exploit proves anything about
a public protocol; any claim the expiry was observed on the Base Sepolia pool; any claim that
`genvm-lint` passed if only the local-runtime path passed.
