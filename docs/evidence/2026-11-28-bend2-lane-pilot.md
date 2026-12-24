---
summary: "Evidence, CPU-executed Bend 2.0.40 + Lean 4.34.0 probe receipts, and decision record for the Bend 2 pilot lane (AK9420)."
read_when:
  - "Deciding whether the bend2 pilot lane should be promoted, revised or retired."
  - "Checking where a rule in engineering-bend2.md came from or how it was verified."
type: "evidence"
---

# Bend 2 lane pilot: evidence and decision record (AK9420)

Owner promotion procedure: `docs/content-lifecycle.md#pilot-to-stable`
(`https://github.com/tryingET/core_engineering-core/blob/main/docs/content-lifecycle.md#pilot-to-stable`).

## Sources (read-only survey + pinned compiler source, 2026-11-28)

1. `~/ai-society/softwareco/contrib/bend-kit` (`fa97618a549f7b2b3eefc98f63f2bc6ebffcd0e2`):
   `AGENTS.md`, `scripts/install-bend.sh`, `scripts/check.sh`, `scripts/verdict.sh`,
   `scripts/native-check.sh`, `scripts/pins.sh`, `scripts/pins.allow`, `lemmas/README.md`,
   `wire/wire.bend`, `wire/effs/wire.{c,js}`.
2. `~/ai-society/softwareco/contrib/BendTorch` (`f91e3b275ff084a341f4d7f4a8b44040bd5a008e`):
   `CLAUDE.md`, `Makefile`, `scripts/setup.sh`, `scripts/check_rts.py`, `bend-lint.json`.
3. `~/ai-society/softwareco/contrib/bend-cli` (`9547abe9c3af28957546ac1345f9c7b7f906b870`):
   `AGENTS.md`, `LAWS.bend`, `PROOF.bend`, `tools/lawcheck.sh`, `tools/perlaw.sh`, `run.bend`,
   `sys.c`.
4. `~/ai-society/softwareco/owned/bend-native` (`e84b14a036711367f9a1dc7b4221ec9d6d197e58`):
   `AGENTS.md`, `docs/decisions/0004-bend-pin.md`, `docs/engineering.local.md`, `tools/deps.sh`,
   `tools/pkg/prove.sh`, `packages/espeak-ng/espeak-ng.{bend,c,js}`, plus pinned Bend `v2.0.40`
   compiler sources in `.deps/bend-v2.0.40/bend2/{main.ts,comp.ts,base.bend}` (`624dd9f4607cd29b0871a9b96d413bfb11e92f52`).
5. `~/ai-society/softwareco/owned/paradee-bend` (`6751693d1dae3c6ac15745ac2fc2f7126673d5e9`):
   `AGENTS.md`, `docs/decisions/0002-pinned-deps-and-bounded-worker.md`, `tools/deps.sh`,
   `tools/prove.sh`, `tools/check.sh`, `src/paradee.bend`.
6. `~/ai-society/softwareco/owned/misegraph-kitchen` (`5c027665934efb243f1cf4d36e9686140f92cfa1`):
   `packages/nutrition-core/scripts/build-bend.sh`,
   `packages/nutrition-core/docs/engineering.local.md`,
   `packages/nutrition-core/policy/engineering-lane.json`,
   `packages/nutrition-core/src/{kernel,proofs}.bend`.

## Rule provenance summary

- **Bend `2.0.40` (`624dd9f4607cd29b0871a9b96d413bfb11e92f52`) on Bun + Lean `v4.34.0` for
  `--verdict`, and locator vs. verifier:** `bend-native/tools/deps.sh` & ADR-0004,
  `BendTorch/scripts/setup.sh` & `CLAUDE.md`, `bend-kit/scripts/install-bend.sh`,
  `bend-cli/tools/lawcheck.sh` (`BEND_TOOLS_PIN=2.0.40`). Distinguished
  `misegraph-kitchen/packages/nutrition-core/scripts/build-bend.sh` (`5c02766:5-15`), which only
  checks `[ -f "$BEND_MAIN" ]` (a locator, not a commit/artifact verifier), and BendHub HTTPS
  fetches on cold cache (requiring offline gate execution after `deps.sh`).
- **Non-vacuous checking ladder (`LAWS.bend --check-only` -> `PROOF.bend --check-only` ->
  `PROOF.bend --verdict`), human-owned `LAWS.bend`, one proof `def` per law, mutant checks:**
  `bend-cli/AGENTS.md`, `bend-cli/tools/lawcheck.sh`, `bend-cli/tools/perlaw.sh`,
  `bend-kit/AGENTS.md`, `BendTorch/Makefile`, `bend-native/tools/pkg/prove.sh`,
  `paradee-bend/tools/prove.sh`, plus AK review `#23750` (0-law `LAWS.bend` vacuously prints
  `ALL PROOFS CHECK`, requiring a parsed law floor, `tools/laws.ts`; a `grep '^law '` floor is fooled by strings and misses indented/tabbed laws).
- **Pure core / effect shell and keeping `main.bend`, `@unsafe`, and `.c`/`.js` effects out of
  `LAWS`/`PROOF` (`bendlang/bend#1558`):** `bend-cli/AGENTS.md` & `run.bend`,
  `bend-native/docs/engineering.local.md` & `tools/pkg/prove.sh`, `paradee-bend/tools/prove.sh`,
  `BendTorch/CLAUDE.md` & `Makefile`.
- **`+RTS ... -RTS` runtime flags since `2.0.38`, `IO.args()` (`argv[0]` included),
  `IO.thread_count()`, `bun app.js --`, and `MemoryMax` + `MemorySwapMax=0`:**
  `BendTorch/CLAUDE.md`, `BendTorch/scripts/check_rts.py`, `BendTorch/Makefile`,
  `bend-cli/AGENTS.md`, `bend base IO`, `paradee-bend` ADR-0002:18,24 (`MemorySwapMax=0` without a
  finite `MemoryMax` leaves `memory.max=max`).
- **Left-to-right structural termination, no mutual recursion, unspaced `1n+p` vs spaced
  `(a + b : U32)`, explicit `-A: Type` parameters, parameter-only `match`, affine quantities:**
  `bend-kit/AGENTS.md`, `BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`, live `bend 2.0.40` probes.
- **Per-def `.c`/`.js` selection (`comp.ts:2667-2687`), `#ifdef CID(Name)` C guards, backend-scoped
  linker flags (`main.ts:482-514`), `dlopen`, and dot-path import refusal:** `bend2/comp.ts:2667-2687`,
  `bend2/main.ts:482-514`, `bend-cli/sys.c` & `AGENTS.md`, `bend-kit/wire/wire.bend` &
  `wire/effs/wire.{c,js}`, `bend-native/packages/espeak-ng/espeak-ng.{bend,c,js}`,
  `paradee-bend` ADR-0002 & `tools/deps.sh`.
- **`U32` non-reduction under `{==}` (`U32.to_nat` + folded `pow2(32n)`, `bendlang/bend#1071`),
  no `F32.read` or huge unary `Nat` literals in laws:** `bend-kit/AGENTS.md` & `lemmas/README.md`,
  `bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`.
- **Source-observed performance and GPU rules (tail loops under parallel lets, 2,048-word GPU
  stack `bendlang/bend#1393`, Linux CUDA `nvrtc.h` vs macOS Metal `-DBEND_METAL=1` in
  `main.ts:493-514`, `IO.fork` concurrency `bendlang/bend#1415`, flat `Array` vs O(n) match,
  `String` one cell per `Char` in `base.bend:70-75`, `9–270x` `bytes` bench and `~100x` C byte
  loop figures in `bend-kit/AGENTS.md:48-50`):** `BendTorch/CLAUDE.md`, `BendTorch/Makefile`,
  `BendTorch/bend-lint.json`, `bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`. GPU and benchmark numbers
  are reported as source-observed, not independently hardware-verified here.

### Per-rule citations moved out of the lane doc (AK9524)

The lane doc is projected into a skill that is cut at 12,000 bytes, and it had about 50 bytes
left. These source citations were removed from `engineering-bend2.md` to free about 940 bytes. No
rule text changed. The six source commits are listed under Sources above.

- Never run unpinned `bend` from `PATH`: `bend-native` ADR-0004.
- Lean `v4.34.0` via `elan`: `BendTorch/scripts/setup.sh`. `BEND_NO_TELEMETRY=1`: `BendTorch/Makefile`.
- Read `bend guide` and `bend base <Name>` first: `bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`.
- No dot-directories in `.bend` imports: `paradee-bend` ADR-0002, `tools/deps.sh`.
- `--publish` uploads only the entry file and its transitive imports: `BendTorch/CLAUDE.md`.
- Isolated `@unsafe` proven bit-identical to the pure core: `BendTorch/CLAUDE.md`, `BendTorch/Makefile`.
- Never weaken a law or widen a tolerance: `bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`.
- Checking ladder by cost: `bend-cli/AGENTS.md`, `BendTorch/Makefile`, `bend-native/tools/pkg/prove.sh`.
- Left-to-right termination examples: `BendTorch/CLAUDE.md`; helper order and no `@unsafe`
  bypass: `bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`.
- Unspaced `1n+p` vs spaced `(a + b : T)`, the error decoder, eager call arguments,
  `bun app.js -- <args>`: `bend-cli/AGENTS.md`. Explicit types: `bend-kit/AGENTS.md`.
- `match` takes only a parameter or pattern variable; `ALeaf`/`ANode` matching copies halves:
  `BendTorch/CLAUDE.md`.
- `+RTS ... -RTS` and `--RTS`; tail loops under parallel lets: `BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`.
- Per-def C/JS selection: `bend2/comp.ts:2667`. Linker and `dlopen`: `bend2/main.ts:482-514`.
- GPU `!` bangs by backend: `bend2/main.ts:493-514`, `BendTorch/CLAUDE.md`.
- `String` has one cell per `Char`: `base.bend:73`. C effects `~100x` faster on byte loops:
  `bend-kit/AGENTS.md:50`.

## Executed CPU verification ledger (2026-11-28, workstation scratch probes)

Executed under `/data/ai-society-scratch/` against `bun 1.4.4`, `bend 2.0.40`
(`bend-native/.deps/bend-v2.0.40/bend2/main.ts`, commit `624dd9f4`), and
`Lean 4.34.0` (`commit 293d5d0c0c3f`):

| Probe | Command / Input | Observed Output |
|---|---|---|
| Checking ladder (1/3) | `bun main.ts LAWS.bend --check-only` (2 open laws) | Exited `rc=1`: `SOME PROOFS FAIL` / `Error: 2 TODOs found.` |
| Checking ladder (2/3) | `bun main.ts PROOF.bend --check-only` (2 proved laws) | `ALL PROOFS CHECK` (`Use --verdict for mathematical validity.`) |
| Checking ladder (3/3) | `bun main.ts PROOF.bend --verdict` | `ALL PROOFS CHECK` |
| Vacuous 0-law control | `empty_laws.bend` (`import Base` only) + `empty_proof.bend` | Both `--check-only` and `--verdict` printed `ALL PROOFS CHECK` (proving why the parsed `tools/laws.ts` floor, `MIN_LAWS >= 1`, is mandatory) |
| Review round 2 controls (AK9420 #23755, CPU, `624dd9f4`) | addendum `tools/{bend,check,laws,guards}` blocks on positive/plural/indented/tab/empty/string/wrongtype laws; `MIN_LAWS=0`/`x`; `@unsafe`, indented foreign import, missing core; `+RTS` clean/bare/`echo +RTS; ./app --threads 4`/`--RTS`/continuation/`--gpu=on`; edited, subdir and `.git` compiler trees | positive/plural/indented/tab rc0; empty/string/wrongtype/MIN_LAWS 0,x rc1; impure and missing core rc1; RTS bare/two-command/`--gpu=on` rc1, clean/`--RTS`/continuation rc0; edited/subdir/.git tree rc1, clean copy rc0. GPU unproven (no device run) |
| Positive control: unchanged 1st arg | `def keep_first(+step: U32, n: Nat)` recursing on `keep_first(step, p)` | Passed both `--check-only` and `--verdict` (`ALL PROOFS CHECK`) |
| Positive control: two `.c` files | `def A.get` (`effs/a.c` -> `10`) + `def B.get` (`effs/b.c` -> `32`) in one module | Native binary built and printed `42` (per-def selection in `comp.ts:2667`) |
| Native + JS `#ifdef CID` & `+RTS` | `shell.bend -o app` & `-o app.js` (unused `Host.unused` guarded by `#ifdef CID(Host.unused)`) | `./app +RTS --threads 1 -RTS` -> `threads=1 ans=42`; `+RTS --threads 4 -RTS` -> `threads=4 ans=42`; `bun app.js +RTS --threads 1 -RTS` -> `threads=1 ans=42` |
| Falsifier 1: bare `--threads` | `./app --threads 4` and `bun app.js -- --threads 4` | Passed `--threads` as `argv[1]` after `argv[0]`; `check_argv` exited `2` (`unexpected argv: --threads`) |
| Falsifier 2: spaced `1n + p` | `case 1n + p:` in `core.bend` | Rejected: `a pattern (a successor takes no spaces: 1n+p)` |
| Falsifier 3a: mutated arg left of shrinking | `def bad_add(acc: U32, n: Nat)` recursing on `bad_add((acc + 1 : U32), p)` | Rejected: `expected : a call smaller than bad_add(acc, 1n+p) (arguments are read left to right: each passed unchanged until one shrinks)` |
| Falsifier 3b: non-decreasing recursion | `def spin(n: Nat)` recursing on `spin(1n+p)` | Rejected: `expected : a call smaller than spin(1n+p)` |
| Falsifier 4: symbolic `U32` `{==}` | `{(x + 0 : U32) == x : U32}` proved by `{==}` | Rejected: `expected : U32.add(x, 0)` / `observed : x` |
| Falsifier 5: foreign import leak | Unused `import ./shell.bend` in `PROOF.bend` | Rejected: `Error: 3 defs rely on unsafe or foreign code` |
| Falsifier 6: unguarded `CID(Name)` | Unreachable `io_eff(CID(Host.unused), ...)` without `#ifdef` | Clang failed native build: `use of undeclared identifier 'CID_Host_unused'` |

## Decision record

- **Problem:** Bend 2 violates standard functional and systems priors: 0-law files pass `PROOF`
  vacuously, bare path locators pass when pointed at unrelated scripts, cold BendHub imports fetch
  over the network during `--check-only`, bare `--threads` passes argv to `main`, `IO.args()`
  prepends `argv[0]`, `case 1n + p:` fails while `x+y` parses `+y` as a binder, one unused foreign
  or `@unsafe` import invalidates every law, unguarded `CID(Name)` macros break native C builds,
  `MemorySwapMax=0` without `MemoryMax` leaves RAM uncapped, and Linux GPU builds without
  `nvrtc.h` silently fall back to CPU.
- **Audience and scope:** repositories writing, proving, binding, or embedding Bend 2 packages
  and kernels. Non-goals: Bend 1 / HVM1 syntax and tooling.
- **Rule:** publish an opt-in `bend2` pilot lane in `catalog.pilots.json` with verified compiler
  pinning, offline dependency closure rules, non-vacuous law-inventory gates, syntax/error
  decoders, per-def C/JS effect rules, and backend-scoped performance guards.
- **Strongest alternatives:**
  1. *Ship a stable default lane in `catalog.json` now.* Rejected: no repo declares `bend2` yet,
     provisioning mechanics have not converged, and `engineering-core` CI does not install Bend
     `2.0.40` or Lean `v4.34.0`.
  2. *Keep prose-only repo-local notes.* Rejected: both initial authoring and independent review
     (`AK #23750`) proved unverified prose hid vacuous passes and misattributed compiler rules.
- **Counterevidence and exceptions:**
  - `BendTorch` carries owner-approved `@unsafe` modules (`torch/fast.bend`, `torch/gpu.bend`
    using `Array.fork`) and foreign weight loading (`torch/load.bend`), mitigated by strict
    import isolation and bit-equivalence gates against `torch/main.bend`.
  - `bend-native/packages/espeak-ng/espeak-ng.c` gates its single always-reached effect with
    `#ifndef ESPK_STANDALONE` rather than per-def `#ifdef CID(...)`, which holds only while every
    effect in the C unit is reachable.
- **Falsification:** a Bend release that removes `+RTS` bracketing, fails closed on 0-law proof
  files, reduces `U32`/`F32.read` in the checker, lifts the 2,048-word GPU stack, or permits
  unused foreign imports outside proved defs revises or retires the corresponding rule on upgrade.
- **Adoption and compatibility:** opt-in pilot in `catalog.pilots.json` (`id: "bend2"`,
  `category: "language-lane-pilot"`), projected into `ec-lane-bend2` and `ec-lane-bend2-justfile`
  and covered by offline catalog/adoption/gate-hygiene tests in `tests/test_catalog_pilots.py`. No
  `scripts/lane-conformance.py` fixture runs in CI yet because `.github/actions/lane-toolchains`
  does not install Bend `2.0.40` or Lean `v4.34.0`. Rollback: remove `bend2` from
  `catalog.pilots.json`, delete `engineering-bend2*.md`, and regenerate skill projections.
- **Review trigger:** two owned repositories adopting `lane: "bend2"` in
  `policy/engineering-lane.json`, a coordinated pin upgrade past Bend `2.0.40` / Lean `v4.34.0`,
  or `2027-05-28`, whichever comes first. An expired pilot stays a proposal.
- **Retirement signal:** owned repositories drop Bend 2 for 12 months, or upstream compiler
  checks and `bend guide` make these guardrails redundant.

## Evidence still missing before promotion to a stable lane

1. **Single toolchain install and offline closure contract:** converge `~/.bend` release tarballs,
   `bun <deps>/bend-v2.0.40/bend2/main.ts` git checkouts at `624dd9f4`, and BendHub closure
   prefetching/vendoring alongside deterministic Lean `v4.34.0` setup.
2. **CI-executed `scripts/lane-conformance.py bend2` fixture:** provision Bun + Bend `2.0.40` +
   Lean `v4.34.0` in `.github/actions/lane-toolchains` and automate the positive + falsifying
   probes above (including vacuous 0-law rejection and offline `--check-only`) on every release.
3. **Declared repository adoption:** at least two owned repositories (`bend-native` and
   `paradee-bend` currently carry empty `policy/.gitkeep`; `misegraph-kitchen/packages/nutrition-core`
   declares `lane: "ts"`) adopting `lane: "bend2"` in `policy/engineering-lane.json` and running
   the standardized `Justfile` surface end-to-end.
4. **Settled BendHub supply-chain posture:** publication of `bend-native-*` packages on BendHub
   (`paradee-bend` ADR-0002 / `bend-native` AK8553) and uniform lock/hash verification compatible
   with `disciplines/dependency-governance.md`.
