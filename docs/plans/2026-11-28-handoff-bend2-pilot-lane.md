# Handoff: Bend 2 pilot lane for engineering-core (AK9420)

From: nodecode session s-FG7GZQHP (misegraph-kitchen), operator-requested 2026-11-28.
You work ONLY in this worktree: `/data/ai-society-scratch/wt-engineering-core-bend2`
(branch `ak-bend2-pilot-lane`, from engineering-core main `8696a7c`). Do not touch
`~/ai-society/core/engineering-core` itself: its tree has another session's uncommitted edits.
A sibling session (s-FG7GZQHP) is adding a C lane on branch `ak-c-bend-lanes` in
`/data/ai-society-scratch/wt-engineering-core-c-lane`; expect a merge conflict only in
`CHANGELOG.md`, `skills/profiles.json`, README lane lists. Keep your edits there minimal.

## Start
1. Read `AGENTS.md` (change discipline, validation list) in this worktree.
2. `ak task claim 9420 --agent agy-session-<your conversation id> --lease 14400`; release it when you stop.
3. Study the precedent commit `fc2f45c` (monkeyc pilot lane): every file it touched is a file you touch.

## Deliverable: a PILOT lane, not a full lane
Evidence (read-only survey, 2026-11-28) says: enough shared practice for a pilot, not for a
full lane (no conformance fixture can run in engineering-core CI without bun + pinned Bend +
Lean; no repo declares a lane yet; three different install mechanics).

Files (mirror `fc2f45c`):
- `src/engineering_core/lanes/engineering-bend2.md` (+ `.justfile.md` addendum)
- `src/engineering_core/catalog.pilots.json` and root `catalog.pilots.json` entry `id: bend2`, `category: language-lane-pilot`
- `skills/ec-lane-bend2/SKILL.md`, `skills/ec-lane-bend2-justfile/SKILL.md`, `skills/profiles.json`
  (use `scripts/sync-skill-assets.py`; check with `--check`)
- `docs/evidence/2026-11-28-bend2-lane-pilot.md`: decision record, sources, review trigger,
  and the list of evidence still missing before promotion
- `CHANGELOG.md` Unreleased line

Read the sources yourself and cite paths/commits for every rule:
`~/ai-society/softwareco/contrib/bend-kit` (AGENTS.md, scripts/check.sh, verdict.sh,
install-bend.sh, pins*.sh), `~/ai-society/softwareco/contrib/BendTorch` (CLAUDE.md pitfalls,
Makefile, scripts/check_rts.py, bend-lint.json), `~/ai-society/softwareco/contrib/bend-cli`
(AGENTS.md, tools/lawcheck.sh, perlaw.sh), `~/ai-society/softwareco/owned/bend-native`
(tools/deps.sh), `~/ai-society/softwareco/owned/paradee-bend`,
`~/ai-society/softwareco/owned/misegraph-kitchen/packages/nutrition-core/scripts/build-bend.sh`.

Rules the survey found (verify each before stating it):
- Pin Bend 2.0.40 at commit `624dd9f4...`, run on bun; `--verdict` needs Lean v4.34.0.
- Checking ladder: `LAWS.bend --check-only` -> `PROOF.bend` -> `PROOF.bend --verdict` (cost each).
- `LAWS.bend` is human-owned; never weaken a law to pass; one def per law in `PROOF.bend`.
- `+RTS ... -RTS` for runtime flags (since 2.0.38): bare `--threads` silently does nothing.
- Termination: shrinking/matched argument first; no mutual recursion.
- Keep `main.bend`, `@unsafe`, C/JS effects out of the LAWS/PROOF import graph.
- C effects guarded by `#ifdef CID(Name)`; C/JS effect twins under `effs/`.
- U32 does not reduce under `{==}`; state laws over `U32.to_nat`; avoid F32.read / huge Nat in laws.
- Performance: tail-recursive helpers under parallel lets; GPU 2048-word stack; IO.fork is concurrency; byte/crypto/OS work in a C effect (~100x).
- Pure core / effect shell design (link `disciplines/design-patterns.md`).

## Validation (from AGENTS.md; all must pass in this worktree)
`uv sync --locked`, unittest discover, `engineering_core.self_check`, `check-release-lineage.py --mode ci`,
`check-justfile-addenda.py`, `sync-skill-assets.py --check`, `uv build`. No lane-conformance
fixture (state why in the evidence doc, as monkeyc does).

## Guardrails
- Commit on `ak-bend2-pilot-lane` only. Do NOT merge to main, push, tag or bump the version.
- No secrets; scratch under `$TMPDIR` or `/data/ai-society-scratch`, never `/tmp`.
- Record AK evidence on 9420 (`ak evidence record -t 9420 -c validation -r pass --details '{...}'`).

## Return path (required)
When done (or blocked), send ONE mycel message to session `s-FG7GZQHP` (`@left` / misegraph-kitchen
nodecode) with: branch head commit, files changed, validation results, open evidence gaps,
and anything you could not verify. Then release the AK claim.
