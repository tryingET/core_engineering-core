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
`tools/check.sh`) that **verify** the pinned Bend `2.0.40` commit
(`624dd9f4607cd29b0871a9b96d413bfb11e92f52`) or SHA-256 release archive (`bend version` ==
`bend 2.0.40`), never trusting a bare path locator or `PATH` binary. Export `BEND_NO_TELEMETRY=1`,
keep build and scratch outputs under `build/` or `$TMPDIR` (never `/tmp`, and never dot-prefixed
paths if `.bend` files import through them), run `check`/`test`/`build` offline after `just deps`,
and compile heavy native `bend` targets sequentially rather than fanned out.

## Self-contained purity, non-empty law, and `+RTS` guards

When a repository does not ship `prove.sh` or `check_rts.py` yet, wire these checks into
`just doctor` / `just check`:

```bash
# 1. Pure core + non-vacuous law inventory (0 laws vacuously prints ALL PROOFS CHECK!)
! grep -nE '^import "|@unsafe|\?TODO' src/*-core.bend LAWS.bend PROOF.bend
test "$(grep -c '^law ' LAWS.bend)" -ge "${MIN_LAWS:-1}"

# 2. +RTS hygiene gate: reject --threads or --gpu outside +RTS ... -RTS in automation files
python3 -c 'import pathlib,re,sys; s=re.compile(r"\+RTS\b(?:(?!-RTS\b)[^`])*(?:-RTS\b)?"); f=re.compile(r"--(threads|gpu)\b"); roots=[p for r in ("Justfile","Makefile","scripts","tools","tests",".github") if pathlib.Path(r).exists() for p in ([pathlib.Path(r)] if pathlib.Path(r).is_file() else pathlib.Path(r).rglob("*")) if p.is_file()]; bad=[f"{p}:{i}:{l.strip()}" for p in roots for i,l in enumerate(p.read_text("utf-8","ignore").splitlines(),1) if f.search(s.sub("",l))]; sys.exit("\n".join(bad) if bad else 0)'
```

## Recommended target mappings

- `just help`
  - prefer: `just --list`
- `just doctor`
  - verify pinned Bend `2.0.40` (`git rev-parse HEAD` == `624dd9f4607cd29b0871a9b96d413bfb11e92f52`
    or SHA-256-installed `bend version` == `bend 2.0.40`), `bun --version`, and `lean --version`
    (`4.34.0`) when `--verdict` is used; run the `+RTS ... -RTS` flag scan
- `just deps`
  - the **only** network-touching target (`tools/deps.sh`): provision pinned Bend, Lean,
    SHA-256-verified native libraries, **and** prefetch or vendor the entire transitive BendHub
    `name@a.b.c.d` import closure so `check`, `test`, and `build` succeed with network disabled
- `just check`
  - offline: assert pure-core purity and `[ "$(grep -c '^law ' LAWS.bend)" -ge "$MIN_LAWS" ]`
    (`MIN_LAWS >= 1`), optionally run `lawcheck` asserting the exact `Error: <N> TODOs found.`
    diagnostic on stubbed laws (never bare `LAWS.bend` exit status, since open laws exit `rc=1`),
    then run `PROOF.bend --check-only` and `PROOF.bend --verdict` requiring `ALL PROOFS CHECK`
- `just test`
  - offline: run compiled native and/or Bun JS harnesses (`bun out.js -- <args>`), planted-mutant
    checks, and (when parallel lets exist) `+RTS --threads 1 -RTS` versus `+RTS --threads 4 -RTS`
    parity checks, one heavy `bend` build/run at a time
- `just build`
  - offline: compile entry points natively (`bend <entry>.bend -o build/<app>`) or to JS/ESM
    (`bend <entry>.bend -o dist/<mod>.mjs`) and assert `[ -s <artifact> ]` on every output
- `just lint`
  - optional advisory performance report (`bunx bend-lint --jobs max`); keep separate from
    blocking `ci` unless individual rules are measured and promoted locally
- `just fmt`
  - omit; there is no pinned Bend 2 formatter in this pilot
- `just ci`
  - `doctor`, `check`, `test` (run offline after provisioning)

## Optional repo-loop-validation-v1 mappings

- `loop-verify-fast`: non-empty law check + `PROOF.bend --check-only` plus fast unit probes (or
  `lawcheck` asserting expected `<N> TODOs found.` when authoring laws before code)
- `loop-impact-wide`: `just check` and affected native/JS test harnesses
- `loop-landing-check`: `just ci` (including `PROOF.bend --verdict`)

Shared loop semantics live in `disciplines/validation.md`.

## Omission rule

Do not name a target `prove` or `verdict` if it allows zero laws, skips `--verdict`, or filters
out `@unsafe` / foreign-code errors without saying so. Do not name a target `gpu` unless it
executes without `+RTS --gpu off -RTS` and verifies backend device compilation (on Linux/CUDA:
`ldd <bin> | grep -q libnvrtc`, since missing `nvrtc.h` silently builds a CPU binary; on
macOS/Metal: `-DBEND_METAL=1`).
