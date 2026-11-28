---
summary: "Evidence and decision record for the Bend 2 pilot lane, mined on 2026-11-28 from bend-kit, BendTorch, bend-cli, bend-native, paradee-bend, and misegraph-kitchen."
read_when:
  - "Deciding whether the bend2 pilot lane should be promoted, revised or retired."
  - "Checking where a rule in engineering-bend2.md came from."
type: "evidence"
---

# Bend 2 lane pilot: evidence and decision record (AK9420)

## Sources (read-only survey, 2026-11-28)

1. `~/ai-society/softwareco/contrib/bend-kit` (`fa97618a549f7b2b3eefc98f63f2bc6ebffcd0e2`):
   `AGENTS.md`, `scripts/install-bend.sh`, `scripts/check.sh`, `scripts/verdict.sh`,
   `scripts/native-check.sh`, `scripts/pins.sh`, `scripts/pins.allow`, `lemmas/README.md`,
   `wire/wire.bend`, `wire/effs/wire.c`, `wire/effs/wire.js`.
2. `~/ai-society/softwareco/contrib/BendTorch` (`f91e3b275ff084a341f4d7f4a8b44040bd5a008e`):
   `CLAUDE.md`, `Makefile`, `scripts/setup.sh`, `scripts/check_rts.py`, `bend-lint.json`.
3. `~/ai-society/softwareco/contrib/bend-cli` (`9547abe9c3af28957546ac1345f9c7b7f906b870`):
   `AGENTS.md`, `tools/lawcheck.sh`, `tools/perlaw.sh`, `run.bend`, `sys.c`.
4. `~/ai-society/softwareco/owned/bend-native` (`e84b14a036711367f9a1dc7b4221ec9d6d197e58`):
   `AGENTS.md`, `docs/decisions/0004-bend-pin.md`, `docs/engineering.local.md`, `tools/deps.sh`,
   `tools/pkg/prove.sh`, `packages/espeak-ng/espeak-ng.{bend,c,js}`.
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
  `--verdict`:** `bend-native/tools/deps.sh` & ADR-0004, `BendTorch/scripts/setup.sh` &
  `CLAUDE.md`, `bend-kit/scripts/install-bend.sh`, `bend-cli/tools/lawcheck.sh`
  (`BEND_TOOLS_PIN=2.0.40`), `misegraph-kitchen/packages/nutrition-core/scripts/build-bend.sh`.
- **Checking ladder (`LAWS.bend --check-only` -> `PROOF.bend --check-only` -> `PROOF.bend --verdict`),
  human-owned `LAWS.bend`, one proof `def` per law, mutant checks:** `bend-cli/AGENTS.md`,
  `bend-cli/tools/lawcheck.sh`, `bend-cli/tools/perlaw.sh`, `bend-kit/AGENTS.md`,
  `BendTorch/Makefile`, `bend-native/tools/pkg/prove.sh`, `paradee-bend/tools/prove.sh`.
  (Disambiguated `bend-kit/scripts/verdict.sh`, which is a shell filter over `--check-only` for
  foreign entry modules rather than the Lean `--verdict` kernel.)
- **Pure core / effect shell and keeping `main.bend`, `@unsafe`, and `.c`/`.js` effects out of
  `LAWS`/`PROOF` (`bendlang/bend#1558`):** `bend-cli/AGENTS.md` & `run.bend`,
  `bend-native/docs/engineering.local.md` & `tools/pkg/prove.sh`, `paradee-bend/tools/prove.sh`,
  `BendTorch/CLAUDE.md` & `Makefile`.
- **`+RTS ... -RTS` runtime flags since `2.0.38` (bare `--threads` / `--gpu` silently passed to
  `main`) and `bun app.js --`:** `BendTorch/CLAUDE.md`, `BendTorch/scripts/check_rts.py`,
  `BendTorch/Makefile`, `bend-cli/AGENTS.md`.
- **Left-to-right structural termination (shrinking/matched argument first, quadratic `--verdict`
  fuel otherwise), no mutual recursion, parameter-only `match`, affine quantities:**
  `bend-kit/AGENTS.md`, `BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`.
- **`#ifdef CID(Name)` around C `io_eff` registrations, C/JS twins, `dlopen` (`-lpthread -lm`
  only), single C import, dot-path import refusal:** `bend-cli/sys.c` & `AGENTS.md`,
  `bend-kit/wire/wire.bend` & `wire/effs/wire.{c,js}`,
  `bend-native/docs/engineering.local.md` & `packages/espeak-ng/espeak-ng.{bend,c,js}`,
  `paradee-bend` ADR-0002 & `tools/deps.sh`.
- **`U32` non-reduction under `{==}` (`U32.to_nat` + folded `pow2(32n)`, `bendlang/bend#1071`),
  no `F32.read` or huge unary `Nat` literals in laws:** `bend-kit/AGENTS.md` & `lemmas/README.md`,
  `bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`.
- **Performance and GPU rules (tail loops under parallel lets, 2,048-word GPU stack
  `bendlang/bend#1393`, `IO.fork` concurrency `bendlang/bend#1415`, flat `Array` vs O(n) match,
  ~100x C effect boundary on byte loops, bounded memory/single-process builds, `bend-lint` and C
  refcount checks):** `BendTorch/CLAUDE.md`, `BendTorch/Makefile`, `BendTorch/bend-lint.json`,
  `bend-kit/AGENTS.md`, `bend-kit/scripts/native-check.sh`, `bend-cli/AGENTS.md`,
  `paradee-bend` ADR-0002.

## Decision record

- **Problem:** Bend 2 is young and violates common functional/imperative priors: bare `--threads`
  silently tests single-pool defaults, one transitive foreign or `@unsafe` import invalidates
  every law, unguarded `CID(Name)` macros break native C builds when an effect is unused, `U32`
  and `F32.read` fail `{==}` proofs or blow the unary `Nat` stack, non-tail helpers inside
  parallel lets or GPU bangs kill scaling or fault the 2,048-word device stack, and parallel
  native builds can exhaust workstation RAM. Six repos independently paid for and documented
  overlapping subsets of these rules.
- **Audience and scope:** repositories writing, proving, binding, or embedding Bend 2 packages
  and kernels. Non-goals: Bend 1 / HVM1 syntax and tooling.
- **Rule:** publish an opt-in `bend2` pilot lane in `catalog.pilots.json` consolidating the
  verified `2.0.40` / Lean `v4.34.0` pin, the pure-core/effect-shell split, the three-step
  `LAWS` / `PROOF` / `--verdict` ladder, `+RTS ... -RTS` hygiene, left-to-right termination,
  `#ifdef CID(Name)` C/JS effect rules, law reduction limits, and CPU/GPU performance guards.
- **Strongest alternatives:**
  1. *Ship a stable default lane in `catalog.json` now.* Rejected: no repo declares `bend2` yet,
     provisioning mechanics have not converged, and `engineering-core` CI cannot run a Bend 2 +
     Lean conformance fixture without new toolchain infrastructure.
  2. *Leave rules repo-local in `AGENTS.md` / `CLAUDE.md`.* Rejected: `bend-native`,
     `paradee-bend`, and `misegraph-kitchen` already duplicate subset rules and cross-repo
     handoffs need one retrievable contract.
- **Counterevidence and exceptions:**
  - `bend-kit` ADR/CI history spanned `2.0.38` (`bend-native` ADR-0004 note) to `2.0.40`
    (`bend-kit/scripts/install-bend.sh`); compiler semantics and runtime flags changed across
    point releases (`+RTS` arrived in `2.0.38`, `bendlang/bend#1558` tightened foreign-import
    law rejection).
  - `BendTorch` carries owner-approved `@unsafe` modules (`torch/fast.bend`, `torch/gpu.bend`
    using `Array.fork`) and foreign weight loading (`torch/load.bend`), mitigated by strict
    import isolation and bit-equivalence gates against `torch/main.bend`.
  - `bend-native/packages/espeak-ng/espeak-ng.c` exposes a single always-reached effect gated by
    `#ifndef ESPK_STANDALONE` rather than per-def `#ifdef CID(...)`, which works only while a C
    file registers no optional effects.
- **Falsification:** a Bend release that removes the `+RTS` bracket requirement, reduces `U32` /
  `F32.read` natively in the checker, lifts the 2,048-word GPU lane stack, or allows unused
  foreign imports outside proved defs revises or retires the corresponding rule on pin upgrade.
- **Adoption and compatibility:** opt-in pilot in `catalog.pilots.json` (`id: "bend2"`,
  `category: "language-lane-pilot"`), with skill projections `ec-lane-bend2` and
  `ec-lane-bend2-justfile`. No default catalog or scanner behavior changes. There is no
  `scripts/lane-conformance.py` fixture because `.github/actions/lane-toolchains` does not
  provision Bend `2.0.40` or Lean `v4.34.0`. Rollback: remove the `bend2` entry from
  `catalog.pilots.json`, delete `engineering-bend2*.md`, and regenerate skill projections.
- **Review trigger:** two owned repositories adopting `lane: "bend2"` in
  `policy/engineering-lane.json`, a coordinated toolchain pin bump past Bend `2.0.40` / Lean
  `v4.34.0`, or `2027-05-28`, whichever comes first. An expired pilot stays a proposal.
- **Retirement signal:** owned repositories drop Bend 2 in favor of Rust/C/TypeScript kernels for
  12 months, or upstream `bend guide` and compiler defaults make these guardrails redundant.

## Evidence still missing before promotion to a stable lane

1. **Single toolchain install and invocation contract:** converge the three current patterns
   (prebuilt tarball in `~/.bend/bin/bend`, git-commit clone run via
   `bun <deps>/bend-v2.0.40/bend2/main.ts`, and sibling-repo `BEND_V2_0_40_MAIN` overrides) plus
   deterministic Lean `v4.34.0` provisioning.
2. **Executable `scripts/lane-conformance.py bend2` fixture in CI:** install pinned Bun + Bend +
   Lean in `.github/actions/lane-toolchains` and prove positive gates plus must-fail probes (open
   law in `LAWS.bend`, `@unsafe` or `.c` import leaked into `PROOF.bend`, bare `--threads` outside
   `+RTS ... -RTS`, and non-first shrinking parameter).
3. **Declared repository adoption:** at least two owned repositories (`bend-native` and
   `paradee-bend` currently carry empty `policy/.gitkeep`, and `misegraph-kitchen/packages/nutrition-core`
   declares `lane: "ts"`) adopting `lane: "bend2"` in `policy/engineering-lane.json` and running
   the standardized `Justfile` targets cleanly.
4. **Settled BendHub supply-chain posture:** publication of `bend-native-*` packages on BendHub
   (`paradee-bend` ADR-0002 / `bend-native` AK8553) and a uniform lock/hash verification rule for
   third-party BendHub imports compatible with `disciplines/dependency-governance.md`.
