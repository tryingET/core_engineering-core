---
summary: "C engineering lane: ISO C11/C17 with CMake, CTest, sanitizers, pinned format/lint tools, dependency pins, and the C design patterns of our native UI and worker code."
read_when:
  - "Working in a repo or package whose selected engineering-core lane is c."
  - "Choosing C tooling, flags, test/sanitizer gates, dependency pins, or C structural patterns (handles, workers, ownership)."
type: "guide"
---

# C lane — native UIs, libraries, tools, and effect shells

Use this lane when C is the implementation language: immediate-mode native UIs on CUI and cui-kit,
small native tools and libraries, C effects for other runtimes (for example Bend C effects), and
embedded-style code that must stay ISO-portable. Use the `cpp` lane only when the code is C++.

This lane was mined from our own C practice (cui-kit, contrib/CUI, misegraph-kitchen
`apps/planner-desktop`, nodecode-scope viewer, security-watch UI, obsbot-control, workspace-studio);
every rule below that is not a general C fact names the incident that taught it.

## Purpose / when to use

- Use C for native UIs on CUI/cui-kit, deterministic small binaries, stable C ABIs, FFI shells and
  effects called from other languages, and code that must build with any conforming compiler.
- Prefer a managed lane for web/API work and data plumbing; prefer `rust` for new memory-safety-critical
  parsers of untrusted input unless an existing C codebase owns them.
- C is a contract-heavy lane: explicit standard and extensions, explicit warnings, explicit
  sanitizers, explicit dependency pins, and no ambient global tooling.

## Applicable cross-language disciplines

- `validation` and `testing`: command tiers, required-suite lists, sanitizer evidence.
- `design-patterns`: the C structural patterns below are realizations of its lexicon; name the pattern
  when you introduce one.
- `security-privacy` and `dependency-governance`: untrusted input, subprocesses, vendored code, pins.
- `service-api`: HTTP clients and FFI boundaries (idempotency, unknown outcomes, error codes).
- `accessibility` and `design-system`: native UIs.
- `observability`, `performance`, `documentation`, `release-package` when they apply.

## Core toolchain and defaults

- **Language:** ISO **C11** (`CMAKE_C_STANDARD 11`, `C_STANDARD_REQUIRED ON`). C17 when the repo records
  it; C23 only with recorded compiler support. Upstream libraries may require less (CUI builds as C99 and
  defers to a parent's standard).
- **Extensions off:** `CMAKE_C_EXTENSIONS OFF`. With it on, `C_STANDARD 11` silently means `gnu11`, and
  GNU-only code compiles until another compiler or `-Wpedantic` meets it (most of our C repos had it on;
  planner design review, 2026-11).
- **Compilers:** platform GCC or Clang. Code must compile with both; CI uses one, a second compiler is a
  recommended extra job (CUI runs a separate Clang + sanitizer job).
- **Build:** CMake (≥ 3.25, required by presets v6) + Ninja; presets below. **Tests:** CTest. **Format:** clang-format.
  **Lint:** clang-tidy from `compile_commands.json`. **Sanitizers:** ASan+UBSan always; TSan for code
  that creates threads.

## Warnings

- Baseline: `-Wall -Wextra -Wpedantic` on **owned targets**, as errors in CI. Put them on an INTERFACE
  target that owned libraries, executables and tests link `PRIVATE`, with `-Werror` behind
  `OWNED_WARNINGS_AS_ERRORS` (set by the `ci` preset). Do not put warnings in `CMAKE_C_FLAGS` or set
  `CMAKE_COMPILE_WARNING_AS_ERROR`: both reach every `add_subdirectory` dependency. With them, the
  planner + cui-kit + CUI build failed on a CUI warning (`cui_treetable.c`) that is not ours to fix:

  ```cmake
  option(OWNED_WARNINGS_AS_ERRORS "Treat warnings in owned targets as errors" OFF)
  add_library(owned_warnings INTERFACE)
  target_compile_options(owned_warnings INTERFACE -Wall -Wextra -Wpedantic
    $<$<BOOL:${OWNED_WARNINGS_AS_ERRORS}>:-Werror>)
  add_subdirectory(third_party/cui EXCLUDE_FROM_ALL)
  target_link_libraries(app PRIVATE owned_warnings cui)
  ```
- `-Wpedantic` is what makes `C_EXTENSIONS OFF` bite: it rejected an empty variadic options macro
  (`cui_segmented(ui, ..., &lay)` expanding `CUI__OPTS(type, )`), fixed by calling the `_ex` form with
  `NULL` (planner G1, misegraph-kitchen `1ed4962`).
- Prefer the `_ex` form or explicit options over relaxing warnings. If an exception is unavoidable
  (`-Wno-missing-field-initializers`, `-Wno-unused-parameter` for CUI designated-initializer options
  macros or callback tables), scope it to the UI target, never the core library or tests, and record it
  in `docs/engineering.local.md`.
- The flags apply to the repo's own targets; do not impose them on dependencies built with
  `add_subdirectory` (use `EXCLUDE_FROM_ALL` and target-scoped options).

## Testing

- CTest is the outer runner. Run with `--no-tests=error` (or the preset's `noTestsAction: error`): plain
  `ctest` exits 0 when nothing is registered.
- Keep a **required-suite list** (`tests/required-tests.txt`, one CTest name per line) and fail unless
  every named test actually **ran and passed in every test preset** (ci, asan, tsan): a test registered
  before `find_package(Python3)` shows as "Not Run", a `DISABLED` test (perhaps only under a sanitizer) or
  a renamed one leaves `ctest` green, and an opt-in live test behind an env var silently returns
  (misegraph-kitchen AK9400, AK9403, AK9412). `scripts/required-tests.py` checks that from a fresh JUnit
  report.
- Assertions must survive release builds: use a `CHECK` macro that calls `abort()`, or `#undef NDEBUG`
  before `<assert.h>` in tests.
- Contract tests run against the real server or a hermetic fixture of it, not only against a fake that
  answers `ok` to everything (planner `planner_live_contract`).
- Label what a run proves: compile-only (for example a UI target CI cannot run), test, smoke
  (headless screenshot), sanitizer. A green compile-only job is not test evidence.
- Fake external tools by putting a fixture directory first on `PATH` from CTest (`ENVIRONMENT`), for
  example a fake `wl-paste` that stalls, overflows, or exits 1 (planner `planner_g6_hardening`).
- Untrusted parsers get truncation and seeded-mutation tests under ASan+UBSan (nodecode-scope `6631314`).

## Sanitizers

- ASan + UBSan (`-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all`) on every
  test run in CI.
- **TSan is required for any target that creates threads** (`-fsanitize=thread`, separate build). Worker
  threads with queues, cancellation flags and result handoff are exactly where races hide.
- Do not combine TSan with ASan in one build.
- Sanitizer flags go to compile **and** link. If a runner cannot run a sanitizer (for example TSan on
  a kernel with too much mmap randomization), report the gate as blocked, never as passed.

## C design patterns (realizations of `disciplines/design-patterns.md`)

These are the patterns our C code converged on. Use one when its problem is present, not by default,
and name it in a comment when you introduce it. Pointers are to misegraph-kitchen
`apps/planner-desktop/src` unless stated.

- **Opaque handle + create/destroy** (Facade): `typedef struct kitchen_api kitchen_api;` in the header,
  the struct only in the `.c`; every `*_create` has one `*_destroy` that joins threads and frees all owned
  memory. Callers never see fields they could misuse.
- **Worker thread + bounded queue + result handoff** (Active Object / Producer-Consumer): one mutex,
  one condition variable, a fixed-capacity command ring and a result ring (`kitchen_api.c`); the UI thread
  only enqueues and polls. A queue that is full refuses (returns `false`) instead of blocking;
  shutdown signals, joins, then frees. Coalesce reads (one refresh pending), never writes. Reserve a
  result slot when a command is accepted (queued + executing + unread ≤ capacity): without it the planner
  silently dropped completions once results piled up (fixed in misegraph-kitchen `51132ee`, AK9421).
- **Event loop + wakeup, never block the frame** (Event Loop / Reactor): long or uncertain calls (HTTP,
  subprocesses such as `wl-paste`, file I/O) run on a worker; the UI polls results each frame and asks for
  a wakeup while work is in flight (`cui_request_wakeup`). A 1–3 s clipboard read on the UI thread froze
  the window (AK9407).
- **Cooperative cancellation**: an `atomic_bool` read by the transfer's progress callback; reset at the
  start of each job so a cancel never leaks into the next one; a job not yet started is dropped with a
  "cancelled" result (`planner_inbox.c`).
- **Command as data** (Command): build an `api_cmd` value, then execute it elsewhere; the builder is pure.
- **Functional core, thin UI shell**: every decision (what to send, whether to refuse, which state to keep)
  lives in pure functions in a core library that tests link without the UI (`planner_actions.c`,
  `planner_inbox_apply_result`); `main.c` only wires keys and buttons. CI then tests the decisions even
  when it cannot build the UI.
- **Result struct with an outcome taxonomy**: return `ok` plus a machine code and a human reason; for I/O
  distinguish *done*, *rejected* (the server answered no), *not sent* (nothing left the process: no
  connection, or cancelled before sending) and *unknown* (anything after bytes may have left: a timeout,
  a reset, or a cancel after sending). Cancelling does not establish an outcome: a cancel after sending is
  still unknown (`planner_inbox.c`, `do_inbox_submit`). Reporting unknown as failed invited a retry that
  created a duplicate (AK9407). Pair unknown outcomes with an idempotency key the caller keeps.
- **Fail closed, never silently**: set a default refusal message before any early return; every refused
  action surfaces its reason (`execute_cmd`, `dispatch_or_explain`).
- **Fit or refuse** for fixed buffers: copy an identifier only when it fits whole; mark a list that did
  not fit as overflowed and refuse to write it back. Truncating ids or lists and writing them back silently
  dropped people from a plan (AK9403). `snprintf` truncation is a bug unless the text is display-only.
- **Ownership by move**: a struct that carries heap memory has one `*_free`; handing it over is a struct
  copy followed by zeroing the source ("taker owns"); `*_free` on a zeroed struct is a no-op.
- **Precondition guard**: a write that depends on what the user saw carries that revision; the guard is
  in the queue, not only in the UI (`needs_plan_revision`).
- **Modifier-safe input** (CUI): pane action keys read through a helper that requires no modifiers, because
  `cui_key_pressed` also fires for Alt+1, the layout switch (AK9403); enforce it with a source check test.
- **Options-struct macro over an `_ex` function** (CUI idiom): `cui_x(ui, ..., .opt = v)` wraps
  `cui_x_ex(ui, ..., &opts)`; under `-Wpedantic` call the `_ex` form when there are no options.

## Security / untrusted input

- Parse untrusted bytes with explicit caps: input size, depth, string length, element count, before
  recursing. A hand-written parser (for example a minimal JSON reader) needs an owner and fuzz/mutation
  tests; "zero dependency" is not a correctness argument.
- Spawn subprocesses with `posix_spawnp` and an argv array, never through a shell; close or `CLOEXEC`
  pipes, bound runtime and output size, kill and reap on timeout.
- Use `CURLOPT_NOSIGNAL` in threaded libcurl code; bound connect time and stall (`LOW_SPEED_LIMIT/TIME`)
  rather than a total timeout that a large upload can exceed.
- Random keys come from the OS (`/dev/urandom` or `getrandom`), never `rand()`.

## Dependency management

- Prefer libc, POSIX, and platform packages (libcurl, pthreads, SDL2) found with `find_package` /
  `pkg-config`, with minimum versions checked in `just doctor`.
- Pin every source dependency to an immutable commit and **verify** it: a variable that locates a checkout
  (`CUI_DIR`, `CUI_KIT_DIR`, an ambient sibling, `add_subdirectory`) is a locator, not a pin. cui-kit
  records CUI as a short commit in `CUI_PIN`, but neither its CMake nor its `cui-sync` recipe checks or
  updates it; bump the pin in its own commit and verify it in `just doctor`/CI by resolving the short pin
  first and checking each step on its own (two failed resolutions are two empty strings, which compare
  equal):

  ```sh
  pin=$(cat CUI_PIN)
  case "$pin" in ''|*[!0-9a-f]*) echo "CUI_PIN is not a hex commit"; exit 1;; esac
  want=$(git -C "$CUI_DIR" rev-parse --verify --quiet "$pin^{commit}") || { echo "pin $pin not in $CUI_DIR"; exit 1; }
  # CUI_DIR must be the root of its own checkout: a subdirectory inherits an ancestor's git, `.git` is no work tree
  top=$(git -C "$CUI_DIR" rev-parse --show-toplevel) || { echo "$CUI_DIR is not a git work tree"; exit 1; }
  [ "$(cd "$CUI_DIR" && pwd -P)" = "$(cd "$top" && pwd -P)" ] || { echo "$CUI_DIR is inside $top, not its root"; exit 1; }
  have=$(git -C "$CUI_DIR" rev-parse --verify --quiet HEAD) || { echo "$CUI_DIR has no HEAD"; exit 1; }
  [ "$want" = "$have" ] || { echo "CUI at $have, pinned $want"; exit 1; }
  dirty=$(git -C "$CUI_DIR" status --porcelain) || { echo "git status failed in $CUI_DIR"; exit 1; }
  [ -z "$dirty" ] || { echo "CUI checkout has local changes"; exit 1; }
  ```

  A source archive without git metadata is not acceptable unless its digest is pinned and verified.
  Consumers of cui-kit need the same for cui-kit.
- Vendored third-party code lives under `third_party/` with its license and source recorded.
- Before adding a dependency, record the same supply-chain facts the `cpp` lane lists.

## Project skeleton

```text
CMakeLists.txt
CMakePresets.json
include/<project>/        # public headers (libraries)
src/                      # implementation; core library separate from the UI executable
tests/                    # CTest executables; fixtures/bin for fake tools
scripts/required-tests.py # run the test preset and verify required tests
scripts/owned-tidy.py     # classify diagnostics by actual file ownership
docs/engineering.local.md
policy/engineering-lane.json
.clang-format
.clang-tidy
Justfile
```

## Validation commands

Repo-local wrappers come first. The lane's default surface is CMake presets plus pinned tools (the same
pinned CMake, Ninja, LLVM and just wheels as the `cpp` lane); the compiler comes from the platform.
Materialize the labeled script blocks below before the install step. `uv` is the installer and runs the
PEP 723 lint script with its declared parser, rather than relying on `yaml` in the system Python.

**Tool install:**
```bash
set -e
uv tool install cmake==4.4.3
uv tool install ninja==1.13.2
uv tool install clang-format==22.1.8
uv tool install clang-tidy==22.1.8
uv tool install rust-just==1.58.0
uv run --script scripts/owned-tidy.py --check-parser 6.0.3
```

**CMakePresets.json:**
```json
{
  "version": 6,
  "configurePresets": [
    {
      "name": "ci",
      "generator": "Ninja",
      "binaryDir": "${sourceDir}/build-ci",
      "cacheVariables": {
        "CMAKE_BUILD_TYPE": "RelWithDebInfo",
        "CMAKE_C_STANDARD": "11",
        "CMAKE_C_STANDARD_REQUIRED": "ON",
        "CMAKE_C_EXTENSIONS": "OFF",
        "OWNED_WARNINGS_AS_ERRORS": "ON",
        "CMAKE_EXPORT_COMPILE_COMMANDS": "ON"
      }
    },
    {
      "name": "asan",
      "inherits": "ci",
      "binaryDir": "${sourceDir}/build-asan",
      "cacheVariables": {
        "CMAKE_BUILD_TYPE": "Debug",
        "CMAKE_C_FLAGS": "-fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all",
        "CMAKE_EXE_LINKER_FLAGS": "-fsanitize=address,undefined",
        "CMAKE_SHARED_LINKER_FLAGS": "-fsanitize=address,undefined"
      }
    },
    {
      "name": "tsan",
      "inherits": "ci",
      "binaryDir": "${sourceDir}/build-tsan",
      "cacheVariables": {
        "CMAKE_BUILD_TYPE": "Debug",
        "CMAKE_C_FLAGS": "-fsanitize=thread -fno-omit-frame-pointer",
        "CMAKE_EXE_LINKER_FLAGS": "-fsanitize=thread",
        "CMAKE_SHARED_LINKER_FLAGS": "-fsanitize=thread"
      }
    }
  ],
  "buildPresets": [
    { "name": "ci", "configurePreset": "ci" },
    { "name": "asan", "configurePreset": "asan" },
    { "name": "tsan", "configurePreset": "tsan" }
  ],
  "testPresets": [
    {
      "name": "ci",
      "configurePreset": "ci",
      "output": { "outputOnFailure": true },
      "execution": { "noTestsAction": "error" }
    },
    {
      "name": "asan",
      "configurePreset": "asan",
      "output": { "outputOnFailure": true },
      "filter": { "exclude": { "label": "^no-asan$" } },
      "execution": { "noTestsAction": "error" }
    },
    {
      "name": "tsan",
      "configurePreset": "tsan",
      "output": { "outputOnFailure": true },
      "filter": { "exclude": { "label": "^no-tsan$" } },
      "execution": { "noTestsAction": "error" }
    }
  ],
  "workflowPresets": [
    {
      "name": "ci",
      "steps": [
        { "type": "configure", "name": "ci" },
        { "type": "build", "name": "ci" },
        { "type": "test", "name": "ci" }
      ]
    },
    {
      "name": "asan",
      "steps": [
        { "type": "configure", "name": "asan" },
        { "type": "build", "name": "asan" },
        { "type": "test", "name": "asan" }
      ]
    },
    {
      "name": "tsan",
      "steps": [
        { "type": "configure", "name": "tsan" },
        { "type": "build", "name": "tsan" },
        { "type": "test", "name": "tsan" }
      ]
    }
  ]
}
```

Warnings come from the owned-warnings target (see Warnings); the presets only switch them to errors and
add sanitizers, which do belong in `CMAKE_C_FLAGS` so dependencies are instrumented too. The flags assume
GCC or Clang. A repo whose targets set their own `C_STANDARD`/`C_EXTENSIONS` must set the same values
(target properties win over the cache variables).

**.clang-format:**
```yaml
BasedOnStyle: LLVM
IndentWidth: 4
ColumnLimit: 120
```

**.clang-tidy:**
```yaml
Checks: '-*,bugprone-*,clang-analyzer-*,-bugprone-easily-swappable-parameters,-bugprone-assignment-in-if-condition'
WarningsAsErrors: '*'
```

A header's include spelling is not its owner. Select owned translation units from CMake's compilation
database, run clang-tidy with header diagnostics enabled, then classify each primary diagnostic's
resolved path. This also handles macro includes and leaves vendor source encodings alone. Any analyzer
invocation error is fatal, including a compiler error in a vendor header. The only extra dependency is
an exact YAML parser, provisioned by **Tool install** above; lint uses the cached script offline. The
reference gate runs serially per compile command (including repeat compilations with different flags).
On large projects parallelize those invocations with separate reports, not a shared output file.

A label `no-asan` / `no-tsan` excludes a test the sanitizer cannot run from that preset; a required
test so excluded fails the gate, even if a same-named test elsewhere still runs.

**scripts/owned-tidy.py:**
```python
# /// script
# requires-python = ">=3.11"
# dependencies = ["PyYAML==6.0.3"]
# ///
"""Run from the repo root: uv run --offline --script scripts/owned-tidy.py BUILD_DIR."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

if sys.argv[1:2] == ["--check-parser"]:
    sys.exit(0 if sys.argv[2:] == [yaml.__version__] else "unexpected PyYAML version")
if len(sys.argv) != 2:
    sys.exit("usage: owned-tidy.py BUILD_DIR")
root = Path.cwd().resolve()
build = Path(sys.argv[1]).resolve()


def owned(path):
    real = path.resolve()
    return real.is_relative_to(root) and real.relative_to(root).parts[:1] in (("src",), ("include",), ("tests",))


db = json.loads((build / "compile_commands.json").read_text())
commands = [(Path(entry["directory"]) / entry["file"], entry) for entry in db]
commands = [(unit, entry) for unit, entry in commands if owned(unit)]
if not commands:
    sys.exit("no owned translation units")
failed = False
with tempfile.TemporaryDirectory() as tmp:
    for unit, entry in commands:
        # One row per invocation: a file may be compiled by two targets with different
        # definitions. Do not discard either variant or reuse its diagnostics.
        (Path(tmp) / "compile_commands.json").write_text(json.dumps([entry]))
        report = Path(tmp) / "diagnostics.yaml"
        report.unlink(missing_ok=True)
        # Never waive an analyzer/compile failure. Only downgrade lint findings in this
        # invocation so we can apply warnings-as-errors after determining the real owner.
        proc = subprocess.run(["clang-tidy", "--quiet", "--header-filter=.*", "--system-headers",
                               "--warnings-as-errors=-*", f"--export-fixes={report}",
                               "-p", tmp, str(unit)], capture_output=True)
        if proc.returncode:
            sys.stderr.buffer.write(proc.stdout + proc.stderr)
            sys.exit(f"clang-tidy failed on {unit} (exit {proc.returncode})")
        if not report.exists():  # clang-tidy emits no YAML when there are no diagnostics
            if proc.stdout.strip() or proc.stderr.strip():
                sys.stderr.buffer.write(proc.stdout + proc.stderr)
                sys.exit("unclassified clang-tidy output without a diagnostic report")
            continue
        for diag in yaml.safe_load(report.read_bytes())["Diagnostics"]:
            msg = diag["DiagnosticMessage"]
            location = msg["FilePath"]
            path = (Path(diag["BuildDirectory"]) / location).resolve() if location else unit.resolve()
            if not location or diag["Level"] == "Error" or owned(path):
                label = path.relative_to(root) if path.is_relative_to(root) else path
                print(f"{diag['DiagnosticName']}: {label} (byte {msg['FileOffset']}): {msg['Message']}",
                      file=sys.stderr)
                failed = True
sys.exit(int(failed))
```

**scripts/required-tests.py:**
```python
#!/usr/bin/env python3
"""Usage: required-tests.py PRESET BUILD_DIR. Run `ctest --preset PRESET` and fail unless every name in
tests/required-tests.txt ran exactly once and passed.

Each required name must be registered exactly once in BUILD_DIR before any preset filter applies (else a
filtered-out owned test could be replaced by a same-named one elsewhere). Then the named test preset runs (its filters and environment apply), not a bare `ctest --test-dir`. The report
is produced fresh in BUILD_DIR, so a stale JUnit file can never vouch for a run. Names are matched exactly
(parsed XML, no regex), the manifest must not be empty, and a DISABLED, skipped, renamed, missing or
ambiguous (registered twice, e.g. in a subdirectory) test fails. Used by the ci, asan and tsan gates alike.
"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit("usage: required-tests.py PRESET BUILD_DIR")
preset, build = sys.argv[1], Path(sys.argv[2]).resolve()
required = [n.strip() for n in Path("tests/required-tests.txt").read_text().splitlines() if n.strip()]
if not required:
    sys.exit("tests/required-tests.txt names no tests")
listing = subprocess.run(["ctest", "--test-dir", str(build), "--show-only=json-v1"], capture_output=True, text=True)
if listing.returncode != 0:
    sys.exit(f"ctest could not list tests in {build}: {listing.stderr.strip()}")
registered = [t["name"] for t in json.loads(listing.stdout).get("tests", [])]
for name in required:
    if registered.count(name) != 1:
        sys.exit(f"required test {name} is ambiguous in {build}: registered {registered.count(name)} times")
report = build / "required-tests.junit.xml"
report.unlink(missing_ok=True)
run = subprocess.run(["ctest", "--preset", preset, "--no-tests=error", "--output-on-failure",
                      "--output-junit", str(report)])
if run.returncode != 0:
    sys.exit(f"ctest --preset {preset} failed (exit {run.returncode})")
if not report.is_file():
    sys.exit(f"ctest --preset {preset} wrote no report at {report}")
cases: dict[str, list[ET.Element]] = {}
for case in ET.parse(report).getroot().iter("testcase"):
    cases.setdefault(case.get("name"), []).append(case)
for name in required:
    found = cases.get(name, [])
    if len(found) > 1:
        sys.exit(f"required test {name} is ambiguous in preset {preset}: {len(found)} cases")
    bad = not found or found[0].get("status") != "run" or any(
        found[0].find(tag) is not None for tag in ("failure", "error", "skipped"))
    if bad:
        sys.exit(f"required test {name} did not run in preset {preset}")
print(f"{len(required)} required tests ran in preset {preset}")
```

**Quality gates:**
```bash
# toolchain
cmake --version | head -n1 | grep -Fx 'cmake version 4.4.3' && ctest --version | head -n1 | grep -Fx 'ctest version 4.4.3' && [ "$(dirname "$(command -v ctest)")" = "$(dirname "$(command -v cmake)")" ] && ninja --version | grep -Eqx '1\.13\.2(\.git\..*)?' && clang-format --version | grep -Fx 'clang-format version 22.1.8' && clang-tidy --version | grep -Eq '^ *LLVM version 22\.1\.8$' && just --version | grep -Fx 'just 1.58.0'
# build-test
cmake --preset ci && cmake --build --preset ci && python3 scripts/required-tests.py ci build-ci
# sanitizers
cmake --preset asan && cmake --build --preset asan && python3 scripts/required-tests.py asan build-asan
# tsan
cmake --preset tsan && cmake --build --preset tsan && python3 scripts/required-tests.py tsan build-tsan
# fmt
[ "$(git ls-files -z --cached --others --exclude-standard -- 'src/*.[ch]' 'include/*.[ch]' 'tests/*.[ch]' | tr -cd '\0' | wc -c)" -gt 0 ] || { echo 'no owned C sources under src/ include/ tests/'; exit 1; }; git ls-files -z --cached --others --exclude-standard -- 'src/*.[ch]' 'include/*.[ch]' 'tests/*.[ch]' | xargs -0 clang-format --dry-run --Werror
# tidy
cmake --preset ci >/dev/null && uv run --offline --script scripts/owned-tidy.py build-ci
```

Every test gate runs `scripts/required-tests.py` with its own test preset (`ctest --preset`, so the preset's
filters and environment apply), so a test disabled or excluded only under a sanitizer, renamed, skipped,
missing or registered twice fails that preset; the script writes a fresh JUnit report each time
and chains on configure and build succeeding (`&&`), so a failed configure can never pass on an old report.
The toolchain gate matches whole version lines (`4.4.30` or `1.58.01` do not pass), checks that `ctest` comes
from the same pinned install as `cmake`, and the reference
Justfile's `ci` runs the same check first.

Format and lint cover **owned** code only: files under `src/`, `include/` and `tests/` (vendored code under
`third_party/` keeps its upstream style and findings). Both gates fail when they find no owned input, so
"nothing checked" is never reported as clean. The tidy gate reconfigures first so a source added since the
last configure is not skipped. Keep `build-*/` in `.gitignore`. `scripts/lane-conformance.py c` runs these
gates, plus the Justfile addendum's `just ci`, on a fixture project with must-fail probes at every
engineering-core release, under the ambient `CC` only; run it again with `CC=clang` (or `CC=gcc`) before
changing this lane, since the release script does not cover the second compiler.

## Contract surface for repo adoption

- `policy/engineering-lane.json` pins lane `c` and the engineering-core release.
- `docs/engineering.local.md` records the standard, any warning exceptions (CUI options macros), which
  targets are threaded (TSan), the required CTest suites, and dependency pins.
- CI runs the same commands as `just ci`.

## When not to use C

- Not for C++ sources (`cpp` lane), not for new untrusted-input parsers where a memory-safe lane fits.
- Do not write a UI decision in the UI file because the UI is the only caller: CI cannot test it there.

## Conditionally loaded addenda

### Justfile addendum

Read the lane-specific Justfile addendum only when:
- `Justfile` is missing
- the standardized targets are absent or drifting
- you are explicitly establishing or reconciling the repo-local `Justfile`

Otherwise, do not load the addendum by default.

Companion doc:
- `engineering-c.justfile.md`
