---
name: ec-lane-bend2-justfile
description: "[ec-lane] Bend 2 pilot lane standardized Justfile addendum. Load when: A repo using the bend2 pilot lane is missing, establishing, or reconciling the standardized Justfile surface.; Standard targets are absent, drifting, or need lane-specific command mapping."
---

---
summary: "Bend 2 pilot lane standardized Justfile addendum."
read_when:
  - "A repo using the bend2 pilot lane is missing, establishing, or reconciling the standardized Justfile surface."
  - "Standard targets are absent, drifting, or need lane-specific command mapping."
type: "guide"
---

# Bend 2 lane — standardized Justfile addendum (pilot)

Read this addendum only when a repo using the `bend2` pilot lane is missing the standardized
Justfile surface, the standard targets are absent or drifting, or you are establishing
`Justfile` behaviour on purpose. Use it with `disciplines/validation.md`.

## Mapping rule

Keep `just` recipes thin and delegate to checked-in scripts (`tools/deps.sh`, `tools/prove.sh`,
`tools/check.sh`) that invoke the repository's pinned Bend `2.0.40` (for example
`bun .deps/bend-v2.0.40/bend2/main.ts` or `~/.bend/bin/bend` after a version assertion), never an
unpinned `bend` from `PATH`. Export `BEND_NO_TELEMETRY=1`, keep build and scratch outputs under
`build/` or `$TMPDIR` (never `/tmp`, and never dot-prefixed directories if `.bend` files import
through them), and run heavy native `bend` compilations sequentially rather than fanned out.

## Recommended target mappings

- `just help`
  - prefer: `just --list`
- `just doctor`
  - verify pinned Bend `2.0.40` (`624dd9f4...` or SHA-256 archive), `bun --version`, and
    `lean --version` (`4.34.0`) when `--verdict` is used; run the `+RTS ... -RTS` flag scan if
    the repo executes compiled binaries
- `just deps`
  - optional network-touching provisioning step (`tools/deps.sh`) for pinned Bend, Lean, or
    SHA-256-verified native libraries; build, check, and test targets must not download
- `just check`
  - assert pure core `.bend` files contain no `@unsafe`, `?TODO`, or foreign `.c`/`.js` imports,
    then run the proof ladder on `PROOF.bend`: fast checker (`--check-only`) followed by the Lean
    BendTT kernel (`--verdict`), requiring `ALL PROOFS CHECK` on both
- `just test`
  - run compiled native and/or Bun JS harnesses (`bun out.js -- ...`), planted-mutant checks, and
    (when parallel lets are used) `+RTS --threads 1 -RTS` versus multi-thread parity checks, one
    heavy `bend` build/run at a time
- `just build`
  - compile entry points natively (`bend <entry>.bend -o build/<app>`) or to JS/ESM
    (`bend <entry>.bend -o dist/<mod>.mjs`)
- `just lint`
  - optional advisory performance report (`bunx bend-lint --jobs max`); keep it separate from
    blocking `ci` unless individual rules are measured and promoted locally
- `just fmt`
  - omit; there is no pinned Bend 2 formatter in this pilot
- `just ci`
  - `doctor`, `check`, `test`

## Optional repo-loop-validation-v1 mappings

- `loop-verify-fast`: `bend LAWS.bend --check-only` / `bend PROOF.bend --check-only` plus fast unit probes
- `loop-impact-wide`: `just check` and affected native/JS test harnesses
- `loop-landing-check`: `just ci` (including `PROOF.bend --verdict`)

Shared loop semantics live in `disciplines/validation.md`.

## Omission rule

Do not name a target `prove` or `verdict` if it skips `--verdict` or filters out `@unsafe` /
foreign-code errors without saying so, and do not name a target `gpu` unless it verifies the
binary links `libnvrtc` and runs without `+RTS --gpu off -RTS`.
