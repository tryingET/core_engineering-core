---
name: ec-lane-c-justfile
description: "[ec-lane] C lane standardized Justfile addendum. Load when: A repo using the C lane is missing, establishing, or reconciling the standardized Justfile surface.; Standard targets are absent, drifting, or need lane-specific command mapping."
---

---
summary: "C lane standardized Justfile addendum."
read_when:
  - "A repo using the C lane is missing, establishing, or reconciling the standardized Justfile surface."
  - "Standard targets are absent, drifting, or need lane-specific command mapping."
type: "guide"
---

# C lane — standardized Justfile addendum

Read this addendum only when a repo using the C lane is missing the standardized Justfile surface, the
standard targets are absent or drifting, or you are establishing or reconciling `Justfile` behavior.
Use it with `disciplines/validation.md`.

## Mapping rule

Keep the outer `just` names standard and the bodies thin: delegate to the lane's CMake presets or to the
repo's own scripts when those already define the workflow (cui-kit's `build/test/sanitize/smoke/lint`
recipes are a valid realization).

## Recommended target mappings

- `just help` — `just --list`
- `just doctor` — print pinned tool, compiler and library versions (`pkg-config --modversion`), and check
  source pins (for example `CUI_PIN` against the checkout); install nothing
- `just fmt` / `just fmt-check` — `clang-format` over tracked `*.c` / `*.h`
- `just lint` — `run-clang-tidy.py -p build-ci -quiet` with a checked-in `.clang-tidy`
- `just build` — `cmake --preset ci && cmake --build --preset ci`
- `just test` — `ctest --preset ci` (errors when no tests are found)
- `just sanitize` — ASan+UBSan workflow; `just tsan` — ThreadSanitizer workflow (threaded targets)
- `just check` — format check + lint + test
- `just ci` — `check` + `sanitize` + `tsan`, or the repo's canonical CI wrapper
- optional `just smoke` — headless UI screenshots (`--shot`), labeled as smoke, not test
- optional `just run`, `just clean`

## Reference implementation sketch

**Justfile:**
```just
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

help:
    @just --list

doctor:
    cmake --version
    ninja --version
    clang-format --version
    clang-tidy --version
    ${CC:-cc} --version

build:
    cmake --preset ci
    cmake --build --preset ci

test: build
    ctest --preset ci

sanitize:
    cmake --workflow --preset asan

tsan:
    cmake --workflow --preset tsan

fmt:
    git ls-files -z --cached --others --exclude-standard '*.c' '*.h' | xargs -0 -r clang-format -i

fmt-check:
    git ls-files -z --cached --others --exclude-standard '*.c' '*.h' | xargs -0 -r clang-format --dry-run --Werror

lint: build
    run-clang-tidy.py -p build-ci -quiet

check: fmt-check lint test

ci: check sanitize tsan

clean:
    rm -rf build-ci build-asan build-tsan
```

## Omission rule

Do not invent a `run` for a library or a `smoke` without a UI. Omit `tsan` only when no target creates
threads, and say so in `docs/engineering.local.md`.
