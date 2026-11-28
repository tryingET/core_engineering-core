---
name: ec-lane-bend2
description: "[ec-lane] Pilot lane for Bend 2: Bend 2.0.40 and Lean v4.34.0 verification, pure-core/effect-shell layout, non-vacuous LAWS/PROOF/--verdict ladder, +RTS flags, syntax traps, C/JS effects, and CPU/GPU performance rules. Load when: Writing, type-checking, proving or compiling Bend 2 (.bend) code, LAWS.bend or PROOF.bend.; Provisioning or invoking Bend 2.0.40, bun bend2/main.ts or Lean v4.34.0 (--verdict).; Writing Bend 2 C/JS foreign effects, dlopen native bindings or bounded worker processes.; Benchmarking or tuning Bend 2 parallel lets, GPU bangs (!) or +RTS runtime flags."
---

---
summary: "Pilot lane for Bend 2: Bend 2.0.40 and Lean v4.34.0 verification, pure-core/effect-shell layout, non-vacuous LAWS/PROOF/--verdict ladder, +RTS flags, syntax traps, C/JS effects, and CPU/GPU performance rules."
read_when:
  - "Writing, type-checking, proving or compiling Bend 2 (.bend) code, LAWS.bend or PROOF.bend."
  - "Provisioning or invoking Bend 2.0.40, bun bend2/main.ts or Lean v4.34.0 (--verdict)."
  - "Writing Bend 2 C/JS foreign effects, dlopen native bindings or bounded worker processes."
  - "Benchmarking or tuning Bend 2 parallel lets, GPU bangs (!) or +RTS runtime flags."
type: "guide"
---

# Bend 2 lane (pilot)

**Status: pilot.** Mined from `bend-kit` (`fa97618`), `BendTorch` (`f91e3b2`), `bend-cli`
(`9547abe`), `bend-native` (`e84b14a`), `paradee-bend` (`6751693`), and `misegraph-kitchen`
(`5c02766`); CPU-verified on Bend `2.0.40` (`624dd9f4`) + Lean `v4.34.0` (`293d5d0c`). GPU and
benchmark numbers are **source-observed**. No repo declares `lane: "bend2"` yet, provisioning
spans three mechanics, and CI lacks Bend + Lean for `scripts/lane-conformance.py`. Evidence:
[docs/evidence/2026-11-28-bend2-lane-pilot.md](https://github.com/tryingET/core_engineering-core/blob/main/docs/evidence/2026-11-28-bend2-lane-pilot.md);
promotion:
[docs/content-lifecycle.md#pilot-to-stable](https://github.com/tryingET/core_engineering-core/blob/main/docs/content-lifecycle.md#pilot-to-stable).

## Toolchain, verification, and offline closure

- **Pin and verify Bend `2.0.40` (`v2.0.40`, `624dd9f4607cd29b0871a9b96d413bfb11e92f52`) on Bun.**
  Never run unpinned `bend` from `PATH` (`bend-native` ADR-0004). **A locator is not a verifier:**
  `misegraph-kitchen/.../build-bend.sh` (`5c02766`) checks `[ -f "$BEND_MAIN" ]` only
  (`bend-native/tools/deps.sh` installs it). Gates must verify compiler identity **and** non-empty
  `-o` outputs (`[ -s <out> ]`):
  - **Source clone on Bun** (`bend-native/tools/deps.sh`, `paradee-bend/tools/prove.sh`): clone
    `bendlang/bend` at `v2.0.40`, assert `git -C <dir> rev-parse HEAD` ==
    `624dd9f4607cd29b0871a9b96d413bfb11e92f52`, and run `bun <dir>/bend2/main.ts`.
  - **Release archive** (`bend-kit/scripts/install-bend.sh`, `BendTorch/scripts/setup.sh`): verify
    SHA-256 of `bend-2.0.40-<os>-<arch>.tar.gz` (`linux-x64`:
    `c9ff8d67bd903fb6ad9a26b43d8a62c01021de82a44d55ce4a3dcd4732113d6b`), unpack to `~/.bend`, and
    assert `[ "$(bend version)" = "bend 2.0.40" ]`.
- **Lean `v4.34.0` for `--verdict`:** install `leanprover/lean4:v4.34.0` via `elan`
  (`BendTorch/scripts/setup.sh`). Export `BEND_NO_TELEMETRY=1` (`BendTorch/Makefile`).
- **Read `bend guide` and `bend base <Name>` first:** Python/Haskell/Bend 1 priors fail. Run
  `bend guide` (`effects`, `shaders`) and `bend base IO` on the pinned compiler (`bend-kit/AGENTS.md`,
  `bend-cli/AGENTS.md`). Where guide and checker disagree, the checker wins.
- **No dot-directories in `.bend` imports:** stage cloned `.bend` sources under `build/deps/` or
  `build/vendor/`, never `.deps/` (`paradee-bend` ADR-0002, `tools/deps.sh`).
- **BendHub pins and offline closure:** import hub packages as `name@a.b.c.d`, never `0x<hash>`
  unless allowlisted with an issue (`bend-kit/scripts/pins.sh`). Because `--check-only` fetches
  uncached `name@ver` imports over HTTPS, prefetch or vendor the **full BendHub closure** in
  `deps.sh` and run `check`/`test`/`build` offline. `--publish` uploads only the entry file and
  its transitive imports (`BendTorch/CLAUDE.md`).

## Pure core, effect shell, and canonical layout

Keep domain logic, parsers, codecs, and specs pure over `Data`; confine `IO`, `@unsafe`, and
`.c`/`.js` bindings to a thin shell (`<name>-core.bend` vs `<name>.bend`,
`bend-native/docs/engineering.local.md`; `cli.bend` vs `run.bend`, `bend-cli/AGENTS.md`;
`disciplines/design-patterns.md`).

- **Keep `main.bend`, `@unsafe`, and `.c`/`.js` effects out of `LAWS.bend` / `PROOF.bend`:** one
  unused transitive import fails every law (`defs rely on unsafe or foreign code`,
  `bendlang/bend#1558`, `bend-cli/AGENTS.md`). Isolate unavoidable `@unsafe` (`Array.fork` in
  `BendTorch` `torch/{fast,gpu}.bend`) outside the law graph, pin affected defs, and prove bit
  parity against the pure core (`BendTorch/CLAUDE.md`, `BendTorch/Makefile`).

```bend
# core.bend
import Base
def add_n(n: Nat, acc: U32) -> U32:
  match n:
    case 0n: acc
    case 1n+p: add_n(p, (acc + 1 : U32))
# LAWS.bend — standalone --check-only exits rc=1 with 1 TODO per open law
import Base
import ./core.bend as Core
law add_zero:
  for acc: U32
  {Core.add_n(0n, acc) == acc : U32}
# PROOF.bend — --check-only and --verdict -> ALL PROOFS CHECK
import Base
import ./core.bend as Core
import ./LAWS.bend as Laws
def Laws.add_zero(acc):
  {==}
```

## Laws, proofs, and the checking ladder

- **`LAWS.bend` is human-owned and non-empty.** Zero laws + `PROOF.bend` vacuously prints `ALL
  PROOFS CHECK`; assert `[ "$(grep -c '^law ' LAWS.bend)" -ge "$MIN_LAWS" ]` (`MIN_LAWS >= 1`).
  Never weaken a law or widen a tolerance (`bend-cli/AGENTS.md`, `BendTorch/CLAUDE.md`).
- **Checking ladder by cost** (`bend-cli/AGENTS.md`, `BendTorch/Makefile`,
  `bend-native/tools/pkg/prove.sh`; timings source-observed on `bend-cli`):
  1. **`bend LAWS.bend --check-only` (sub-second):** valid open laws exit `rc=1` with
     `Error: <N> TODOs found.`. Assert `<N>` equals expected open laws plus a planted type-error
     rejection (`bend-cli/tools/lawcheck.sh -p`), never bare exit status.
  2. **`bend PROOF.bend --check-only` (`<1s`..`~40s`):** require `ALL PROOFS CHECK`
     (`bend-kit/scripts/verdict.sh` only filters `--check-only` foreign errors on entry files, not
     Lean). Isolate multi-law failures via `bend-cli/tools/perlaw.sh`.
  3. **`bend PROOF.bend --verdict` (Lean `v4.34.0` BendTT kernel, `~3m` on `bend-cli`):** required
     landing gate. Lacks eta (`bendlang/bend#1623`); non-first matched args can cost quadratic fuel.
- **Mutant gate:** plant likely bugs; require every mutant to fail a law or test
  (`bend-cli/AGENTS.md`, `BendTorch/Makefile`, `bend-native/tools/pkg/mutants.sh`).
- **Reduction limits:** `(x + 0 : U32)` is stuck under `{==}`—state universal `U32` laws over
  `U32.to_nat` (`bend-mathlib` / `bend-kit/lemmas`), keeping `pow2(32n)` folded (`bendlang/bend#1071`,
  `bend-kit/lemmas/README.md`). Omit `F32.read` (unreduced) and huge `Nat` literals (`100000n`
  overflows unary normalization; `Nat` literals cap at `4294967295n`, `bend-cli/AGENTS.md`).

## Termination, syntax traps, and affine types

- **Left-to-right termination; no mutual recursion.** Unchanged leading args before a shrinking arg
  pass (`keep(step, p)` checks), while **mutating** an arg left of the shrinking one (`bad((acc + 1
  : U32), p)`) or non-shrinking calls (`spin(1n+p)`) fail (`BendTorch/CLAUDE.md`). Put shrinking
  args before accumulators, declare helpers above callers, merge mutual recursion via a tag, and
  never bypass termination with `@unsafe` (`bend-kit/AGENTS.md`, `bend-cli/AGENTS.md`).
- **Syntax and checker traps (`2.0.40`):**
  - **Unspaced `1n+p` vs spaced `(a + b : T)`:** patterns forbid spaces (`case 1n+p:`), while
    expressions require spaces + type parens (`(acc + 1 : U32)`): unspaced `x+y` parses `+y` as a
    binder (`expected : '='`), and `5n+x - 4n` swallows `- 4n` (`bend-cli/AGENTS.md`).
  - **Explicit types:** polymorphic `Base` defs take explicit types (`IO.pure(Unit, Unit{})`,
    `IO.die(Unit, 2, msg)` vs `IO.exit(2)`). `_` is not a hole; `==` is the equality type
    (`U32.is_eq` / `String.eq` test values, `bend-kit/AGENTS.md`).
  - **Error decoder** (`bend-cli/AGENTS.md`): `"an unfilled law is a dead claim"` = call above
    `def`; `"expected : Data"` = `&2` on `Type` (closure, `A & B`, `Array`, handle); `"expected : a
    pattern"` after `<-` = plain `let` in `do`; on `--verdict` mismatch, read `In <def>:` above.
- **`match` and strict affine calls:** `match` takes only a parameter/pattern variable in
  declaration order (`BendTorch/CLAUDE.md`). Variables are single-use unless `+x` (`Data` only;
  handles return `Handle & Result`). Calls evaluate all args eagerly, including `Bool.pick`,
  `Bool.and`, `Bool.or`, and `Maybe.or` (`bend-cli/AGENTS.md`).

## Runtime flags (`+RTS ... -RTS`), `IO.args`, and process bounds

- **Bracket runtime flags in `+RTS ... -RTS` (since `2.0.38`):** run `./app +RTS --threads 16 -RTS
  <args>` (`--gpu` / `--gpu off`, or `BENDRTS`), and `--RTS` before RTS-like app args
  (`BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`). Bare `./app --threads 16` passes argv to `main` on
  default threads; verify via `IO.thread_count()` and scan scripts (`BendTorch/scripts/check_rts.py`).
- **`IO.args()` starts with `argv[0]`; Bun strips `--`:** `IO.args()` returns `prog <> user_args`;
  zero-arg test binaries reject `case prog <> arg <> _: IO.die(Unit, 2, ...)`. Launch JS under Bun
  as `bun app.js -- <args>` (`bend-cli/AGENTS.md`).
- **Bound memory (`MemoryMax` + `MemorySwapMax=0`) and fan-out:** native `bend` runs grow
  unboundedly (56 GB panicked a 48 GB host, `bend-kit/AGENTS.md`), and `bend file.bend` overflows
  past ~30 KB strings. Compile big inputs (`-o`), run one heavy `bend` job at a time
  (`bend-kit/scripts/native-check.sh`), and pair a **finite `MemoryMax=<limit>`** with
  `MemorySwapMax=0` and `TasksMax=<N>` (`MemorySwapMax=0` alone leaves `memory.max=max`,
  `paradee-bend` ADR-0002).

## Foreign C and JS effects

- **Per-def C/JS selection and `#ifdef CID(Name)`:** per foreign `def`, Bend picks the **first**
  `.c` import for native and **first** `.js` for JS (`bend2/comp.ts:2667`); distinct `def`s may
  use distinct `.c` files, while one file cannot span two namespaces. Guard every C `io_eff` in
  `#ifdef CID(Name)`: unused defs emit no `CID_<Name>` (`bend-cli/sys.c`, `bend-kit/wire/effs/wire.c`).
  Return `Fail{(95, ...)}` (`ENOTSUP`) on JS when native-only (`bend-native/packages/espeak-ng/espeak-ng.js`).
  Proofs skip host code.
- **Linker and `dlopen` (`bend2/main.ts:482-514`):** Linux CPU links `-lpthread -lm` (`-lX11 -ldl`
  on `<X11/...>`, `-lasound` on `<alsa/...>`); macOS builds `#import`/`!` as Objective-C. Other
  libraries load via `dlopen` from SHA-256-pinned paths or `BEND_LIB<NAME>`; re-check bounds/NULs
  in C and pass `(len, Array<U32>)` (`bend-kit/AGENTS.md`, `bend-native/packages/espeak-ng/espeak-ng.c`).

## Performance and GPU rules (source-observed)

- **Tail loops under parallel lets:** fork balanced halves (`a b = f(x) g(y)`) with tail-recursive
  leaf accumulators; `IO.fork` is concurrency, not multi-core (`bendlang/bend#1415`,
  `BendTorch/CLAUDE.md`, `bend-cli/AGENTS.md`). Check `+RTS --threads 1 -RTS` vs `N` bit parity.
- **GPU `!` bangs by backend (`bend2/main.ts:493-514`, `BendTorch/CLAUDE.md`):** device lanes have
  a 2,048-word stack (`bendlang/bend#1393`), loop error polling (`4–20x` on tiny bodies, `#1776`),
  and 128-lane leaf permutation (`#1780`). On **Linux/CUDA**, missing `nvrtc.h` silently falls back
  to CPU—assert `ldd <bin> | grep -q libnvrtc` (`BendTorch/Makefile`); **macOS/Metal** uses `-DBEND_METAL=1`.
- **Data layout and C byte loops:** `Array` `get`/`set` are O(1) on a flat block; matching
  `ALeaf`/`ANode` copies halves (`BendTorch/CLAUDE.md`). `String` (`base.bend:73`) has one cell per
  `Char` (`File.read_at`: one `List<U32>` cell per byte); in `bend-kit`, `Array` measured `9–270x`
  faster than `String` (`bytes` bench) and C effects `~100x` faster on byte loops (`AGENTS.md:50`).
  Use `bunx bend-lint` as advisory (`BendTorch/Makefile`) and check `-o x.c` refcounts (`bend-cli/AGENTS.md`).

## Conditionally loaded addenda

### Justfile addendum

Read the lane-specific Justfile addendum only when:
- `Justfile` is missing
- the standardized targets are absent or drifting
- you are explicitly establishing or reconciling the repo-local `Justfile`

Otherwise, do not load the addendum by default.

Companion doc:
- `engineering-bend2.justfile.md`
