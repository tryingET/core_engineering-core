# Handoff: Bend 2 pilot lane, review round 2 fixes (AK9420)

You own AK9420 (keep or renew your claim). Branch `ak-bend2-pilot-lane` in this worktree, head 9952146.
Verifier `#session:s-48AA1DCW` returned **changes-required** (AK review #23755). Full findings, repros and logs:
`/data/ai-society-scratch/review-ak9420-9952146-logs/{review.json,laws,guards,toolchain,compiler,installed,matrix}`.
Read review.json first and reproduce each finding before fixing it. B = lanes/engineering-bend2.md, BJ = its .justfile.md.

## Must fix
1. Law floor (B:85-92, BJ:30-36,52-55,73-74; pilot ledger :52,:92). A zero-law LAWS.bend with a multiline
   string containing a line `law sample:` passes the grep floor and both checkers; an indented or tabbed real
   law fails grep while both checkers pass; MIN_LAWS=0 disables the floor. Count parsed local law
   declarations (not grep), validate MIN_LAWS >= 1. The lawcheck must check the exact TODO count, the rc,
   and that a type error is rejected (`Error: 1 TODO found.` vs `Error: 2 TODOs found.`), not plural wording.
   Fixtures: laws/inventory.ts and repair-results.txt in the logs distinguish all cases incl. import-only.
2. Guard block (BJ:30-36) under bash -eu: `!` is errexit-exempt, so @unsafe prints but rc0; an indented
   foreign import and a missing src/*-core.bend also pass. Reject matches and read errors explicitly; check
   real syntax/files. RTS scan must respect command boundaries/tokens: `echo +RTS; ./app --threads 4` must
   fail; `./app +RTS --threads 4 -RTS` and multiline bracketed argv must pass (or enforce a documented
   wrapper). Keep paired controls: plain bare rejected, proper one-line bracket accepted.
3. Toolchain (B:24-35, BJ:17-22,43-50,60-62): an edited bend2/main.ts with the same pinned HEAD/version
   passes both gates and emits different JS. Require a verified clean tree (`git status --porcelain` empty,
   checked for failure) or an isolated verified extraction, and run that executable. A no-write dry run with
   an old module must not pass `-s`; build in a fresh location before checking/publishing.
4. GPU (B:161-164, BJ:82-86): libnvrtc in ldd + not-off proves neither device compile nor execution (hidden
   devices: CPU result rc0). For a GPU target require device evidence / a forced-on workload, else report
   blocked. No Metal claim.
5. Offline (BJ:47-50 vs 63-65): `just deps` is the only network target, but advisory `bunx bend-lint`
   fetches on a cold offline cache. Provision the pinned advisory tool in `just deps` and use the local
   binary, or qualify the exception explicitly.

Preserve everything the verifier marked closed. Keep the paired CPU controls as pilot fixtures.

## Done means
- Commit on `ak-bend2-pilot-lane`; run the AGENTS validation set (uv sync --locked, unittest, self_check,
  check-release-lineage --mode ci, check-justfile-addenda, sync-skill-assets --check, uv build) green.
- Record AK evidence on AK9420, ask `#session:s-48AA1DCW` for re-review with the SHA (mycel), and send the
  SHA plus a one-paragraph summary to `#session:s-FG7GZQHP` (mycel send). Do not merge, push, tag or bump.
