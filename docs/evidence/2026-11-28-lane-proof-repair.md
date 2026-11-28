---
summary: "Why two lanes could falsely pass and one local release environment falsely looked like a source regression."
read_when:
  - "Changing C gate ownership, Bend pilot evidence, or local setup for release verification."
---

# Lane proof repair — C, Bend 2, and local release verification

## Five whys

| Why? | C | Bend 2 pilot | Local release |
|---|---|---|---|
| 1. What was wrong? | `just ci` could pass without running the owned sanitizer test, or miss an owned header finding. | Success could mean zero laws, a stale output, or CPU execution. | `verify` rejected a candidate in five stable lanes. |
| 2. How could that happen? | A test preset filtered out one of two identically named tests. The linter used the spelling, not the identity, of an included file. | The examples counted source lines, checked a nonempty path or linked library, and accepted a normal exit. Negated shell commands could be masked by later success. | The workstation used different Go/BEAM/SBCL/JDK distributions. Python selected the right interpreter but the wrong build frontend; its cache and fixture also occupied different filesystems. |
| 3. Why were those observations insufficient? | A unique JUnit name *after* filtering need not be unique before filtering. Two include spellings can refer to one file. | A multiline string can look like a law, an old file survives a no-output build, and the runtime may silently choose CPU. A resolver on a warm cache can look offline. | Language drivers, companion tools, build frontends and caches select independently. Updating the host PATH or specifying Python 3.13 alone does not make them match CI. |
| 4. Why did ordinary tests miss this? | Visible duplicate names and direct includes behaved as expected; only changing the filter or the route into the header exposed the difference. | The happy-path cases did not discriminate the intended cause from a substitute. Even `--gpu on` with no executed bang can print the right answer. | CI provisions particular runtimes. The local command assumed they were already selected, and the Python lane's own tool installation did not select its build frontend. |
| 5. What allowed recurrence? | **Inference:** the gate contract identified results by convenient labels or paths, without testing preservation of identity across the tool boundary. | **Inference:** a result was specified without a control that would disprove its attribution. | **Inference:** CI bootstrap and local proof were treated as equivalent inputs without an explicit selection contract. |

The counterfactuals in rows 1–4 were observed on this workstation; row 5 is design diagnosis, not a claim about anyone's intent. None of these experiments establishes that a particular consumer shipped a defect.

## Decisions and downstream effects

- Check a required C test's unique registration **before** applying its named preset, then check the fresh execution result **after** filtering. Do not remove the preset: doing so also removes its environment and exclusions. Allow vendor fixtures without losing owned diagnostics or ignoring compiler errors.
- Tie Bend verification to the parsed local laws, a positive minimum and the exact TODO/error outcome. Run the pinned compiler, require fresh artifacts, and distinguish complete dependency provisioning from offline use. A marker in source text is not a parsed declaration or a proof.
- Treat link, compile, execute and numerical agreement as distinct GPU claims. An executed bang forced on a device is different from a result obtained through default fallback. The Linux hidden-device probe is a **negative** control, not a CUDA performance result or a Metal test.
- Keep local runtime selection process-scoped. Moving pins would change consumer contracts; installing system-wide would disturb unrelated projects. Do neither to make a local build go green. See [the release workflow](../releases/release-workflow.md#verify). Preserve warning-sensitive fixtures and their deliberately failing probes.
- These decisions cost a second CTest inventory read, parser work for Bend, and explicit local tool setup. That cost buys a check which rejects the demonstrated bad case; it does not constitute release approval or a guarantee for untested platforms.

## Counterfactuals to keep

- **C:** Run `uv run python scripts/lane-conformance.py c`; repeat with `CC=clang`. The `filter-hidden-duplicate` probe must reject a passing result attached to the wrong test. A source-text ban on `../` was not a safe fix: it rejected an unrelated Latin-1 header yet missed macro-expanded paths. The gate now classifies clang's diagnostics by canonical file, without decoding vendor sources. A vendor-only warning passes, an owned finding reached through the vendor fails, and an error that prevents analysis fails regardless of ownership.
- **Elixir:** An unchanged `Elixir 1.20.2 (compiled with Erlang/OTP 29)` banner accompanied *both* a 29.0.5 and a 29.1.1 running VM. Only the former passes the repaired gate. This tests the runtime patch, not the build label. See `tests/test_lane_conformance.py`.
- **Python:** On this host two independent interventions were necessary: use the lane's pinned `uv` for the project/backend contract, **and** choose `UV_LINK_MODE=copy` for the cross-volume fixture. Either change alone left a warning. No warning filter was loosened; copy mode trades additional fixture I/O for reproducibility.
- **Bend GPU:** `tests/pilot-probes/bend2/cuda-no-device.sh` is the optional Linux **negative** control. On a CUDA toolkit with devices hidden, the linked program and a forced-on program with no executed bang both produced `28`; only a forced-on program with an executed bang exposed the absent device. A machine without the toolkit reports blocked. None of those results is a positive device receipt.
- **Bend offline lint:** A local `node_modules/.bin/bend-lint` and the tool in the pinned Bend checkout are not interchangeable CLIs. For a checkout-based CPU control, first run `tools/bend.sh version` to verify the tree. With networking disabled (`unshare -Urn`) and a fresh `HOME`, `bun "$BEND_V2_0_40_DIR/tools/bend-lint/src/lint.ts" control.bend --bend "$BEND_V2_0_40_DIR" --json` reported `ok: true`, rc 0 for `import Base` plus `def demo() -> Nat: 42n`. Changing only the result to an unbound name gave `bend/check`, rc 1. This exercises the actual bundled checker offline, not installation of a registry package or all of a consumer's optional advisory rules.
