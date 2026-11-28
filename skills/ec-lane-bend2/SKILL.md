---
name: ec-lane-bend2
description: "[ec-lane] Pilot lane for Bend 2: Bend 2.0.40 and Lean v4.34.0 pinning, LAWS/PROOF/--verdict checking ladder, +RTS runtime flags, termination and affine rules, C/JS foreign effects, and CPU/GPU performance rules. Load when: Writing, type-checking, proving or compiling Bend 2 (.bend) code, LAWS.bend or PROOF.bend.; Provisioning or invoking Bend 2.0.40, bun bend2/main.ts or Lean v4.34.0 (--verdict).; Writing Bend 2 C/JS foreign effects, dlopen native bindings or bounded worker processes.; Benchmarking or tuning Bend 2 parallel lets, GPU bangs (!) or +RTS runtime flags."
---

---
summary: "Pilot lane for Bend 2: Bend 2.0.40 and Lean v4.34.0 pinning, LAWS/PROOF/--verdict checking ladder, +RTS runtime flags, termination and affine rules, C/JS foreign effects, and CPU/GPU performance rules."
read_when:
  - "Writing, type-checking, proving or compiling Bend 2 (.bend) code, LAWS.bend or PROOF.bend."
  - "Provisioning or invoking Bend 2.0.40, bun bend2/main.ts or Lean v4.34.0 (--verdict)."
  - "Writing Bend 2 C/JS foreign effects, dlopen native bindings or bounded worker processes."
  - "Benchmarking or tuning Bend 2 parallel lets, GPU bangs (!) or +RTS runtime flags."
type: "guide"
---

# Bend 2 lane (pilot)

**Status: pilot.** Mined on 2026-11-28 from `bend-kit` (`fa97618`), `BendTorch` (`f91e3b2`),
`bend-cli` (`9547abe`), `bend-native` (`e84b14a`), `paradee-bend` (`6751693`), and
`misegraph-kitchen` (`5c02766`). No repo declares `lane: "bend2"` in
`policy/engineering-lane.json` yet, provisioning spans three mechanics, and there is no
`scripts/lane-conformance.py` fixture because `engineering-core` CI does not install Bend `2.0.40`
or Lean `v4.34.0`. Provenance, promotion gaps, and the decision record are in
`docs/evidence/2026-11-28-bend2-lane-pilot.md`.

## Toolchain and pinning

- **Pin Bend `2.0.40` (`v2.0.40`, commit `624dd9f4607cd29b0871a9b96d413bfb11e92f52`) and run on
  Bun.** Never run an unpinned `bend` from `PATH` in a gate (`bend-native` ADR-0004). Pin via one
  of two verified shapes:
  - **Source clone on Bun** (`bend-native/tools/deps.sh`, `paradee-bend/tools/prove.sh`,
    `misegraph-kitchen/packages/nutrition-core/scripts/build-bend.sh`): clone `bendlang/bend` at
    `v2.0.40`, assert `HEAD == 624dd9f4607cd29b0871a9b96d413bfb11e92f52`, and run
    `bun <deps>/bend-v2.0.40/bend2/main.ts`.
  - **Release archive** (`bend-kit/scripts/install-bend.sh`, `BendTorch/scripts/setup.sh`): verify
    SHA-256 of `bend-2.0.40-<os>-<arch>.tar.gz` (`linux-x64`:
    `c9ff8d67bd903fb6ad9a26b43d8a62c01021de82a44d55ce4a3dcd4732113d6b`), unpack to `~/.bend`, and
    assert `bend version` is `2.0.40`.
- **Lean `v4.34.0` for `--verdict`:** `bend <file> --verdict` runs the Lean-proved BendTT kernel
  and requires `leanprover/lean4:v4.34.0` via `elan` (`BendTorch/scripts/setup.sh`). Export
  `BEND_NO_TELEMETRY=1` (`BendTorch/Makefile`).
- **Read `bend guide` first:** Python, Haskell, and Bend 1 priors fail. Run `bend guide` (plus
  `bend guide effects` and `bend guide shaders` when relevant) and `bend base <Name>` from the
  pinned compiler (`bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`). Where guide and checker disagree,
  the checker wins.
- **No dot-directories in Bend imports:** Bend refuses relative imports across dot-prefixed paths.
  Stage cloned `.bend` dependencies under `build/deps/` or `build/vendor/`, never `.deps/`
  (`paradee-bend` ADR-0002, `tools/deps.sh`).
- **BendHub pins:** import published hub packages as `name@a.b.c.d`, never by `0x<hash>` unless
  allowlisted with a removal issue (`bend-kit/scripts/pins.sh`). `--publish` sends only the entry
  file and its transitive imports (`BendTorch/CLAUDE.md`).

## Pure core and effect shell

- Keep domain decisions, parsers, codecs, and specs in pure functions over `Data`, and isolate
  `IO`, `@unsafe`, and host bindings in a thin outer shell (`<name>-core.bend` vs `<name>.bend` in
  `bend-native/docs/engineering.local.md`; `cli.bend` vs `run.bend`/`main.bend` in
  `bend-cli/AGENTS.md`; see `disciplines/design-patterns.md`).
- **Keep `main.bend`, `@unsafe`, and `.c`/`.js` effects out of the `LAWS.bend` / `PROOF.bend`
  import graph.** One unused transitive import fails every law with `defs rely on unsafe or
  foreign code` (`bendlang/bend#1558`, `bend-cli/AGENTS.md`). Gate core purity before running
  proofs (`bend-native/tools/pkg/prove.sh`, `paradee-bend/tools/prove.sh`, `BendTorch/Makefile`).
- When performance requires `@unsafe` (such as `Array.fork` in `BendTorch`'s `torch/fast.bend` and
  `torch/gpu.bend`), keep it outside the law graph, pin its affected defs in CI, and check bit or
  oracle equivalence against the pure core (`BendTorch/CLAUDE.md`, `BendTorch/Makefile`).

## Laws, proofs, and the checking ladder

- **`LAWS.bend` is human-owned.** Write claims as `law <name>:` in `LAWS.bend` and prove each with
  one `def <Alias>.<name>(...)` in `PROOF.bend`. Never delete or weaken an accepted law—or widen
  an oracle tolerance—to pass (`bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`).
- **Run the three-step checking ladder by cost** (`bend-cli/AGENTS.md`, `BendTorch/Makefile`,
  `bend-native/tools/pkg/prove.sh`):
  1. **`bend LAWS.bend --check-only` (sub-second):** type-checks law statements before code
     exists; exits with `Error: <N> TODOs found.` (one per open law). Check law diffs against
     `?TODO` stubs plus a planted type error (`bend-cli/tools/lawcheck.sh -p`).
  2. **`bend PROOF.bend --check-only` (`<1s` per lemma probe up to `~40s` on large suites):**
     fast evaluator/checker; must print `ALL PROOFS CHECK` (`bend-kit/scripts/verdict.sh` is only
     a shell filter over `--check-only` for foreign entry files, not the Lean kernel). Isolate
     multi-law failures one law per file (`bend-cli/tools/perlaw.sh`).
  3. **`bend PROOF.bend --verdict` (Lean `v4.34.0` BendTT kernel, slowest—`~3m` on `bend-cli`):**
     required landing gate for pure cores. The kernel lacks eta (`bendlang/bend#1623`), and
     matching a non-first parameter costs quadratic fuel (`bend-cli/AGENTS.md`).
- **Mutant checks:** plant likely bugs against new laws and require every mutant to fail a law or
  test (`bend-cli/AGENTS.md`, `BendTorch/Makefile`, `bend-native/tools/pkg/mutants.sh`).
- **Reduction limits in laws:**
  - **`U32` does not reduce symbolically under `{==}`:** `(x + 0 : U32)` is stuck. State universal
    `U32` laws over `U32.to_nat` (`bend-mathlib` / `bend-kit/lemmas`), and keep `pow2(32n)` folded
    so conversion checks never expand `2^32` into unary successors and overflow the stack
    (`bendlang/bend#1071`, `bend-kit/AGENTS.md`, `bend-kit/lemmas/README.md`).
  - **Avoid `F32.read` and large `Nat` literals in laws:** `F32.read("1.5")` does not reduce, and
    unary `Nat` normalization on counts like `100000n` overflows the checker stack
    (`bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`). `Nat` literals cap at `4294967295n`.

## Termination, matching, and affine types

- **Shrinking/matched argument first; no mutual recursion.** Termination checks parameters left to
  right: leading arguments must stay unchanged until one structurally shrinks (erased `-x` skipped).
  Put the shrinking/matched parameter first, declare helpers above callers, and merge mutually
  recursive defs with a selector tag (`bend-kit/AGENTS.md`, `BendTorch/CLAUDE.md`,
  `bend-cli/AGENTS.md`). Use `Nat` fuel only for external bounds; never use `@unsafe` to bypass it.
- **`match` takes only a parameter or pattern variable** in parameter declaration order—never a
  call result or destructured `let` (`bend-kit/AGENTS.md`, `BendTorch/CLAUDE.md`). Move branches on
  computed values to a helper `def`.
- **Affine variables and strict calls:** variables are single-use unless marked `+x` (`Data` only;
  `Type` values—closures, `A & B` pairs, `Array`, `Socket`, `File`—thread handles back as pairs).
  Annotate every operator (`(n - 1 : U32)`) and `do IO<T>:` bind (`x : T <- m`); `==` is the
  equality type (`U32.is_eq` / `String.eq` test values). Calls evaluate all arguments eagerly,
  including both arms of `Bool.pick`, `Bool.and`, `Bool.or`, and `Maybe.or` (`bend-cli/AGENTS.md`).

## Runtime flags (`+RTS ... -RTS`) and process bounds

- **Bracket runtime flags in `+RTS ... -RTS` (since `2.0.38`):** run `./app +RTS --threads 16 -RTS
  <args>` (including `--gpu` / `--gpu off`, or `BENDRTS`), and use `--RTS` before literal RTS-like
  app args (`BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`). Bare `./app --threads 16` passes argv to
  `main` and silently runs default threads; enforce with a `+RTS` scan (`BendTorch/scripts/check_rts.py`).
- **Bun `--` handling:** run compiled JS as `bun app.js -- <args>` (`bend-cli/AGENTS.md`).
- **Memory bounds:** native `bend` runs can grow unboundedly (56 GB across three runs panicked a
  48 GB host in `bend-kit/AGENTS.md`), and `bend file.bend` overflows past ~30 KB strings. Compile
  large inputs natively (`-o`), run one heavy `bend` process at a time (`bend-kit/scripts/native-check.sh`),
  and run untrusted C workers in a scope with `MemorySwapMax=0` (`paradee-bend` ADR-0002).

## Foreign C and JS effects

- **C/JS twins:** define effects with `import "./effs/<pkg>.c"` plus `import "./effs/<pkg>.js"`
  (`bend-kit/wire/wire.bend`, `bend-cli/run.bend`; Bend builds only the first C import per package,
  `bend-native/docs/engineering.local.md`). When JS lacks the native library, return `Fail{(95,
  ...)}` (`ENOTSUP`, `bend-native/packages/espeak-ng/espeak-ng.js`). Proofs do not cover host code.
- **Guard every C `io_eff` with `#ifdef CID(Name)`:** unreachable defs emit no `CID`, breaking
  native C builds if unguarded (`bend-cli/sys.c`, `bend-kit/wire/effs/wire.c`). JS needs no guard.
- **`dlopen` and wire checks:** `bend -o` links only `-lpthread -lm`; `dlopen` SHA-256-pinned
  libraries or `BEND_LIB<NAME>` overrides, re-validate inputs in C, and pass `(len, Array<U32>)`
  instead of linked-list `String`s (`bend-kit/AGENTS.md`, `bend-native/packages/espeak-ng/espeak-ng.c`).

## Performance and GPU rules

- **Tail-recursive leaves under parallel lets:** fork balanced halves (`a b = f(x) g(y)`) and use
  tail-recursive accumulators at leaves; non-tail helpers in the fork tree kill scaling
  (`BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`). Check byte-identical output and speedup between
  `+RTS --threads 1 -RTS` and `+RTS --threads N -RTS`.
- **`IO.fork` is concurrency, not parallelism** (`bendlang/bend#1415`, `BendTorch/CLAUDE.md`).
- **GPU `!` bangs have a 2,048-word lane stack** (`bendlang/bend#1393`, `BendTorch/CLAUDE.md`):
  non-tail recursion inside `!` faults on device even when `+RTS --gpu off -RTS` passes. Use flat
  tail loops, verify GPU builds link `libnvrtc` (`BendTorch/Makefile`), and mind device-loop error
  polling (`bendlang/bend#1776`) and 128-lane leaf permutation (`bendlang/bend#1780`).
- **Data layout and ~100x C effects:** `Array` `get`/`set` are O(1) on a flat block, while
  matching `ALeaf`/`ANode` copies halves (`BendTorch/CLAUDE.md`). `String` and `File.read_at`
  allocate one cell per byte (`Array<U32>` is 9–270x faster), and pure Bend is ~100x slower than C
  on byte loops—put crypto, codecs, compression, bulk IO, and OS work in a C effect (`bend-kit/AGENTS.md`).
- **Perf lint and C refcounts:** treat `bunx bend-lint` (`bend-lint-rules`) as an advisory prompt
  to measure (`BendTorch/Makefile`, `bend-lint.json`), and check emitted C (`-o x.c`) for
  `term_keep`, `ctr_take`, and `rfc_seal` regressions on hot defs (`bend-cli/AGENTS.md`).

## Conditionally loaded addenda

### Justfile addendum

Read the lane-specific Justfile addendum only when:
- `Justfile` is missing
- the standardized targets are absent or drifting
- you are explicitly establishing or reconciling the repo-local `Justfile`

Otherwise, do not load the addendum by default.

Companion doc:
- `engineering-bend2.justfile.md`
