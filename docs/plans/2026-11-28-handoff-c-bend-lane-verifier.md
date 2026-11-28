# Handoff: independent verifier for the new C lane and Bend 2 pilot lane (AK9419, AK9420)

From: nodecode session s-FG7GZQHP (misegraph-kitchen), operator-requested 2026-11-28.
You are READ-ONLY on the lane branches. Your job is to break them, not to write them.

## What is being built (in parallel)
- C lane (full lane, catalog.json, conformance fixture): s-FG7GZQHP on branch `ak-c-bend-lanes`,
  worktree `/data/ai-society-scratch/wt-engineering-core-c-lane`.
- Bend 2 pilot lane (catalog.pilots.json): agy on branch `ak-bend2-pilot-lane`,
  worktree `/data/ai-society-scratch/wt-engineering-core-bend2`.
- Do not use `~/ai-society/core/engineering-core` itself: it carries another session's uncommitted edits.

## Phase 1 (start now, no waiting)
Build your own expectations before reading the drafts:
1. Read engineering-core `AGENTS.md`, `lanes/engineering-cpp.md`, `engineering-cpp.justfile.md`,
   `scripts/lane-conformance.py`, `tests/test_lane_gate_contracts.py`, `disciplines/design-patterns.md`,
   and the monkeyc pilot commit `fc2f45c`.
2. Read our C practice: `~/ai-society/softwareco/owned/cui-kit` (CMakeLists.txt, Justfile, CUI_PIN),
   `~/ai-society/softwareco/contrib/CUI` (CMakeLists, .github/workflows/ci.yml),
   `~/ai-society/softwareco/owned/misegraph-kitchen/apps/planner-desktop` (CMakeLists, src/, tests/,
   docs/engineering.local.md, diary/2026-11-27--fix-planner-g3-g5-hardening.md and
   --fix-planner-g6-inbox-hardening.md).
3. Write down (in your reply, not a file) what a C lane MUST say to be correct for this practice:
   standard and extensions, warning flags and the CUI options-macro exception, sanitizers incl. TSan
   for threaded code, `--no-tests=error` / required suites, pinned tools, clang-format/clang-tidy
   checks that work on C, dependency pins (CUI_PIN, cui-kit), and the C design patterns
   (opaque handle, worker + bounded queue + wakeup, command-as-data, pure core / thin UI,
   outcome taxonomy, fit-or-refuse buffers, taker-owns results).

## Phase 2 (when s-FG7GZQHP messages you "C lane ready <commit>" / agy reports Bend ready)
In a scratch copy only (`git worktree add` under `/data/ai-society-scratch`, detached at the given commit):
- Run the AGENTS.md validation list and `uv run python scripts/lane-conformance.py c`.
- Try to make it lie: a probe that should fail but passes, a gate that passes on an empty tree,
  a pin the toolchain gate does not check, a rule that our repos actually violate, a claim with no source.
- For Bend: every rule cites a path/commit that says it; pilot (not default) status is explicit.

## Return path (required)
Reply with ONE mycel message to session `s-FG7GZQHP` per phase:
- Phase 1: `expectations` - your must-say list.
- Phase 2: `verdict: accept | changes-required` with must-fix items (file:line, why, how to reproduce)
  and recommendations separately. Record the verdict as AK evidence on 9419 (and 9420 for Bend):
  `ak evidence record -t 9419 -c review -r pass|fail --details '{...}'`.
You edit nothing in the lane branches. Scratch only under `$TMPDIR` or `/data/ai-society-scratch`.
