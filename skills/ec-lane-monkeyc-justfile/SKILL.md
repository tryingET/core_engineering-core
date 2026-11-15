---
name: ec-lane-monkeyc-justfile
description: "[ec-lane] Monkey C (Garmin Connect IQ) pilot lane standardized Justfile addendum. Load when: A repo using the monkeyc pilot lane is missing, establishing, or reconciling the standardized Justfile surface.; Standard targets are absent, drifting, or need lane-specific command mapping."
---

---
summary: "Monkey C (Garmin Connect IQ) pilot lane standardized Justfile addendum."
read_when:
  - "A repo using the monkeyc pilot lane is missing, establishing, or reconciling the standardized Justfile surface."
  - "Standard targets are absent, drifting, or need lane-specific command mapping."
type: "guide"
---

# Monkey C lane — standardized Justfile addendum (pilot)

Read this addendum only when a repo using the `monkeyc` pilot lane is missing the standardized
Justfile surface, the standard targets are absent or drifting, or you are establishing
`Justfile` behaviour on purpose. Use it with `disciplines/validation.md`.

## Mapping rule

Keep `just` recipes thin and delegate to a checked-in `build.sh` (or similar) that reads the
SDK path from `~/.Garmin/ConnectIQ/current-sdk.cfg` and the key from outside the repo. Secrets
are injected into a staged copy, never into the tree.

## Recommended target mappings

- `just help`
  - prefer: `just --list`
- `just doctor`
  - print the SDK version from `current-sdk.cfg` and `monkeyc --version`, check that the
    device pack under `~/.Garmin/ConnectIQ/Devices/<id>` and the key file exist (never print the key)
- `just check`
  - `monkeyc -d <device> -f monkey.jungle -y <key.der> -o build/<App>.prg -w`, which compiles
    and type-checks; record the size and SHA-256 of the artifact
- `just test`
  - the repo's `node --test` source checks and mock runs; name them as such (they are not
    firmware tests)
- `just build`
  - the same as `check` for every device target the manifest declares
- `just install`
  - include only when the repo sideloads over USB: copy over MTP to `GARMIN/Apps/`, use a
    bounded retry for enumeration, and succeed only when the file is read back at the
    expected size. A device action: run it only on the operator's request
- `just logs`
  - optional: read `GARMIN/APPS/LOGS/CIQ_LOG.YML` (and `.BAK`) back from the watch
- `just ci`
  - `doctor`, `check`, `test`. CI without a Garmin login cannot install device packs, so a
    hosted CI runs `test` only and says so
- `just fmt`, `just lint`
  - omit; there is no pinned Monkey C formatter or linter in this pilot

## Optional repo-loop-validation-v1 mappings

- `loop-verify-fast`: `just test`
- `loop-impact-wide`: `just ci`
- `loop-landing-check`: `just ci`, plus the artifact's hash recorded

Shared loop semantics live in `disciplines/validation.md`.

## Omission rule

Do not invent targets that claim more than the evidence level they reach: no target named
"verify" or "e2e" for a step that does not involve the watch.
