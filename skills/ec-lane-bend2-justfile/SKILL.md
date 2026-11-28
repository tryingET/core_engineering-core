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

Keep `just` recipes thin and delegate to checked-in scripts. Every gate runs the compiler through
`tools/bend.sh`, which **verifies** the pinned Bend `2.0.40` source tree before each use: a path
(`BEND_V2_0_40_DIR`, a sibling, `PATH`) only locates it. Export `BEND_NO_TELEMETRY=1`, keep build
and scratch outputs under `build/` or `$TMPDIR` (never `/tmp`, never dot-prefixed paths that `.bend`
files import through), run `check`/`test`/`build`/`lint` offline after `just deps`, and compile heavy
native targets sequentially.

**tools/bend.sh:**
```bash
#!/usr/bin/env bash
# Run the pinned Bend 2.0.40 only from a clean checkout at the pinned commit (an edited main.ts with the
# same HEAD emits different code). Release-archive installs instead re-extract the SHA-256-verified
# archive into a fresh build/ directory and run that binary.
set -euo pipefail
pin=624dd9f4607cd29b0871a9b96d413bfb11e92f52
dir=${BEND_V2_0_40_DIR:?set by tools/deps.sh}
top=$(git -C "$dir" rev-parse --show-toplevel) || { echo "bend: $dir is not a git work tree" >&2; exit 1; }
[ "$(cd "$dir" && pwd -P)" = "$(cd "$top" && pwd -P)" ] || { echo "bend: $dir is inside $top" >&2; exit 1; }
[ "$(git -C "$dir" rev-parse HEAD)" = "$pin" ] || { echo "bend: $dir is not at $pin" >&2; exit 1; }
dirty=$(git -C "$dir" status --porcelain --untracked-files=all) || { echo "bend: git status failed in $dir" >&2; exit 1; }
[ -z "$dirty" ] || { printf 'bend: compiler tree modified:\n%s\n' "$dirty" >&2; exit 1; }
exec bun "$dir/bend2/main.ts" "$@"
```

Build into a fresh path, so a compiler that writes nothing cannot pass on an old artifact:
`rm -f build/app && tools/bend.sh app.bend -o build/app && [ -s build/app ]`.

## Non-empty laws, purity, and `+RTS` guards

Zero laws vacuously print `ALL PROOFS CHECK`, and `grep '^law '` both counts a `law x:` line inside a
multiline string and misses an indented or tab-separated law. Count the laws the pinned parser finds:

**tools/laws.ts:**
```ts
// Print how many laws FILE itself declares, parsed by the pinned compiler (run after tools/bend.sh verified it).
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [dir, file] = process.argv.slice(2);
const Bend = await import(pathToFileURL(resolve(dir, "bend2/bend.ts")).href);
const book = Bend.book_nil();
const start = await Bend.book_load(book, file, "", new Map());
const laws = book.order.slice(start).filter((k: string) => book.tlds[k].$ === "Def" && book.tlds[k].l === true);
console.log(laws.length);
```

**tools/check.sh:**
```bash
#!/usr/bin/env bash
# Law floor and lawcheck. Standalone LAWS.bend leaves every law open: rc=1 with exactly one TODO per law
# and no other error, so a type error or a lost law fails even when the TODO wording looks right.
set -euo pipefail
min=${MIN_LAWS:-1}
case "$min" in ''|*[!0-9]*) echo "MIN_LAWS must be a positive integer" >&2; exit 1;; esac
[ "$min" -ge 1 ] || { echo "MIN_LAWS must be >= 1" >&2; exit 1; }
tools/bend.sh version >/dev/null
laws=$(bun tools/laws.ts "$BEND_V2_0_40_DIR" LAWS.bend)
case "$laws" in ''|*[!0-9]*) echo "law inventory failed: $laws" >&2; exit 1;; esac
[ "$laws" -ge "$min" ] || { echo "LAWS.bend declares $laws laws, need >= $min" >&2; exit 1; }
rc=0; out=$(tools/bend.sh LAWS.bend --check-only 2>&1) || rc=$?
want="Error: $laws TODOs found."; [ "$laws" -ne 1 ] || want="Error: 1 TODO found."
if [ "$rc" -ne 1 ] || ! grep -Fxq "$want" <<<"$out" || [ "$(grep -c 'Error' <<<"$out")" -ne 1 ]; then
  printf 'lawcheck: want rc=1 and only %s, got rc=%s:\n%s\n' "$want" "$rc" "$out" >&2; exit 1
fi
out=$(tools/bend.sh PROOF.bend --check-only 2>&1) || { printf '%s\n' "$out" >&2; exit 1; }
grep -Fq 'ALL PROOFS CHECK' <<<"$out" || { printf '%s\n' "$out" >&2; exit 1; }
python3 tools/guards.py
```

**tools/guards.py:**
```python
#!/usr/bin/env python3
"""Purity and +RTS guards; fail closed (missing core, unreadable file, unparsable flagged line).

Purity is judged on Bend code with comments and string contents removed (a comment may say `@unsafe`),
while a quoted `import "x.c"` stays visible as a foreign import.

+RTS scan: shell-ish automation (Justfile, Makefile, *.sh, *.mk, *.yml/*.yaml under scripts/ tools/ tests/
.github/), tokenized per command with backslash continuations joined; Make recipe prefixes (@ + -) and YAML
`run:` / `- ` step prefixes are stripped first. Only Bend app invocations are
judged: a program under build/ or dist/ (the lane's output dirs), directly or via bun/node. There
--threads/--gpu must sit between +RTS and -RTS; after --RTS they are the program's own arguments.
"""
import re
import shlex
import sys
from pathlib import Path


def code_only(text: str) -> str:
    """Drop `#` comments and string contents (strings become \"\"), keeping line structure."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if c == "#":
            while i < n and text[i] != "\n":
                i += 1
        elif c == '"':
            i += 1
            while i < n and text[i] != '"':
                if text[i] == "\n":
                    out.append("\n")
                i += 2 if text[i] == "\\" else 1
            out.append('""')
            i += 1
        elif c == "'" and text.startswith("\\", i + 1) and "'" in text[i + 3:i + 12]:
            i = text.index("'", i + 3) + 1  # escaped char literal, e.g. '\"'
        elif c == "'" and i + 2 < n and text[i + 2] == "'":
            i += 3  # char literal, e.g. '"' or '#'
        else:
            out.append(c)
            i += 1
    return "".join(out)


bad = []
cores = sorted(Path("src").glob("*-core.bend"))
if not cores:
    sys.exit("no src/*-core.bend: the pure core is missing")
IMPURE = re.compile(r'\bimport\s*""|@unsafe|\?TODO')
for path in [*cores, Path("LAWS.bend"), Path("PROOF.bend")]:
    for n, line in enumerate(code_only(path.read_text(encoding="utf-8")).splitlines(), 1):
        if IMPURE.search(line):
            bad.append(f"{path}:{n}: not pure: {line.strip()}")

FLAG = re.compile(r"^--(threads|gpu)(=|$)")
APP = re.compile(r"^(\./)?(build|dist)/")
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", ";;"}


def commands(tokens: list[str]):
    cmd: list[str] = []
    for token in tokens:
        if token in SEPARATORS:
            yield cmd
            cmd = []
        else:
            cmd.append(token)
    yield cmd


files = [p for p in (Path("Justfile"), Path("justfile"), Path("Makefile")) if p.is_file()]
for root in ("scripts", "tools", "tests", ".github"):
    files += [p for p in Path(root).rglob("*") if p.is_file() and p.suffix in (".sh", ".mk", ".yml", ".yaml")]
for path in files:
    for n, line in enumerate(path.read_text(encoding="utf-8").replace("\\\n", " ").splitlines(), 1):
        if not re.search(r"--(threads|gpu)\b", line):
            continue
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        try:
            tokens = list(lex)
        except ValueError as err:
            bad.append(f"{path}:{n}: cannot parse ({err}): {line.strip()}")
            continue
        for cmd in commands(tokens):
            words = [w for w in cmd if not re.match(r"^\w+=", w)] or [""]
            while words[0] in ("-", "run:", "-run:") and len(words) > 1:
                words = words[1:]  # YAML list item / `run:` step
            words[0] = words[0].lstrip("@+-")  # Make recipe prefixes @ + -
            args = words[2:] if words[0] in ("bun", "node") and len(words) > 1 and APP.match(words[1]) else (
                words[1:] if APP.match(words[0]) else None)
            if args is None:
                continue  # not a Bend app (rg --threads, make, ...)
            inside = after_end = False
            for token in args:
                if token == "+RTS":
                    inside = True
                elif token == "-RTS":
                    inside = False
                elif token == "--RTS":
                    after_end = True
                elif FLAG.match(token) and not inside and not after_end:
                    bad.append(f"{path}:{n}: {token} outside +RTS ... -RTS: {line.strip()}")
if bad:
    sys.exit("\n".join(bad))
```

## Recommended target mappings

- `just help`
  - prefer: `just --list`
- `just doctor`
  - `tools/bend.sh version` (== `bend 2.0.40`, clean pinned tree), `bun --version`, `lean --version`
    (`4.34.0`) when `--verdict` is used, `python3 tools/guards.py`
- `just deps`
  - the **only** network-touching target (`tools/deps.sh`): provision pinned Bend, Lean,
    SHA-256-verified native libraries, the advisory linter (`bend-lint` pinned in `package.json` +
    `bun.lock`, `bun install --frozen-lockfile`), **and** prefetch or vendor the entire transitive
    BendHub `name@a.b.c.d` import closure so every other target succeeds with network disabled
- `just check`
  - offline: `tools/check.sh` (parsed law floor, lawcheck, `PROOF.bend --check-only`, guards)
- `just test`
  - offline: compiled native and/or Bun JS harnesses (`bun out.js -- <args>`), planted-mutant
    checks, and (when parallel lets exist) `+RTS --threads 1 -RTS` versus `+RTS --threads 4 -RTS`
    parity checks, one heavy `bend` build/run at a time
- `just build`
  - offline: remove, then compile every entry point through `tools/bend.sh` natively (`-o build/<app>`)
    or to JS/ESM (`-o dist/<mod>.mjs`), and assert `[ -s <artifact> ]` on each fresh output
- `just lint`
  - optional advisory performance report from the locally installed linter
    (`./node_modules/.bin/bend-lint --jobs max`, never `bunx`, which fetches on a cold cache); keep it
    out of blocking `ci` unless individual rules are measured and promoted locally
- `just fmt`
  - omit; there is no pinned Bend 2 formatter in this pilot
- `just ci`
  - `doctor`, `check`, `test`, then `tools/bend.sh PROOF.bend --verdict` requiring `ALL PROOFS CHECK`

## Optional repo-loop-validation-v1 mappings

- `loop-verify-fast`: `tools/check.sh` plus fast unit probes
- `loop-impact-wide`: `just check` and affected native/JS test harnesses
- `loop-landing-check`: `just ci` (including `PROOF.bend --verdict`)

Shared loop semantics live in `disciplines/validation.md`.

## Omission rule

Do not name a target `prove` or `verdict` if it allows zero laws, skips `--verdict`, or filters
out `@unsafe` / foreign-code errors without saying so. Do not name a target `gpu` unless it runs a
workload with a bang known to execute, forces the device backend (`+RTS --gpu on -RTS`), and checks
fresh device output; a linked `libnvrtc` or a run without `--gpu off` proves neither device compile
nor execution (hidden devices run on the CPU, rc=0). Without a device, report the target blocked.
