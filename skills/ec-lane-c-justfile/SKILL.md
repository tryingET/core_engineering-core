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
- `just toolchain` — exact pinned versions; `just ci` runs it first
- `just test` — `ctest --preset ci` (errors when no tests are found), then every name in
  `tests/required-tests.txt` must have run
- `just sanitize` — ASan+UBSan workflow; `just tsan` — ThreadSanitizer workflow (threaded targets)
- `just check` — format check + lint + test
- `just ci` — `check` + `sanitize` + `tsan`, or the repo's canonical CI wrapper
- optional `just smoke` — headless UI screenshots (`--shot`), labeled as smoke, not test
- optional `just run`, `just clean`

## Reference implementation sketch

**Justfile:**
```just
set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

owned := "git ls-files -z --cached --others --exclude-standard -- 'src/*.[ch]' 'include/*.[ch]' 'tests/*.[ch]'"

help:
    @just --list

doctor:
    cmake --version
    ninja --version
    clang-format --version
    clang-tidy --version
    ${CC:-cc} --version

# Exact pinned versions, whole lines; ctest and run-clang-tidy.py from the same install; the invoking just.
toolchain:
    cmake --version | head -n1 | grep -Fx 'cmake version 4.4.3'
    ctest --version | head -n1 | grep -Fx 'ctest version 4.4.3'
    test "$(dirname "$(command -v ctest)")" = "$(dirname "$(command -v cmake)")"
    ninja --version | grep -Eqx '1\.13\.2(\.git\..*)?'
    clang-format --version | grep -Fx 'clang-format version 22.1.8'
    clang-tidy --version | grep -Eq '^ *LLVM version 22\.1\.8$'
    test "$(dirname "$(command -v run-clang-tidy.py)")" = "$(dirname "$(command -v clang-tidy)")"
    {{just_executable()}} --version | grep -Fx 'just 1.58.0'

build:
    cmake --preset ci
    cmake --build --preset ci

# Every name in tests/required-tests.txt must run and pass, in each preset.
test: build
    python3 scripts/required-tests.py ci build-ci

sanitize:
    cmake --preset asan
    cmake --build --preset asan
    python3 scripts/required-tests.py asan build-asan

tsan:
    cmake --preset tsan
    cmake --build --preset tsan
    python3 scripts/required-tests.py tsan build-tsan

fmt:
    {{owned}} | xargs -0 -r clang-format -i

fmt-check:
    test "$({{owned}} | tr -cd '\0' | wc -c)" -gt 0 || { echo 'no owned C sources under src/ include/ tests/'; exit 1; }
    {{owned}} | xargs -0 clang-format --dry-run --Werror

# Owned TUs and headers only, anchored at the repo root with regex metacharacters escaped (a `+` in the path).
lint: build
    python3 scripts/owned-includes.py
    root=$(printf '%s' "$PWD" | sed 's/[][\.*^$+?(){}|]/\\&/g'); grep -Eq "\"file\": \"$root/(src|tests)/" build-ci/compile_commands.json || { echo 'no owned translation units'; exit 1; }; run-clang-tidy.py -p build-ci -quiet -header-filter "^$root/(include|src|tests)/" "^$root/(src|tests)/"

check: fmt-check lint test

ci: toolchain check sanitize tsan

clean:
    rm -rf build-ci build-asan build-tsan
```

## Omission rule

Do not invent a `run` for a library or a `smoke` without a UI. Omit `tsan` only when no target creates
threads, and say so in `docs/engineering.local.md`.
