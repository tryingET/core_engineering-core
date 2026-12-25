---
summary: "Advisory Git worktree lifecycle, out-of-tree placement, shared-cache, 3-zone hygiene, and absolute core.hooksPath convention."
read_when:
  - "Deciding whether a task needs a linked Git worktree or can run main-first."
  - "Choosing placement, shared build caches, hook paths, or exit cleanup for ephemeral Git worktrees."
  - "Auditing, pruning, quarantining, or signing off stale Git worktrees across repositories."
type: "reference"
---

# Git worktree lifecycle and placement convention

This document provides shared advisory conventions for Git worktree creation, placement, hook safety,
and lifecycle cleanup across repositories. Workspace-level directives live in `ai-society/AGENTS.md`;
repo-local deviations belong in `docs/engineering.local.md`.

## Problem A vs Problem B

Separate two distinct engineering problems before choosing tooling or creating a linked worktree:

| Problem | What it is | What solves it |
|---|---|---|
| **Problem A — Branching and context-switching overhead** | Stacked changes, dirty-tree swaps, rebase chains, undo history for one active writer. | Standard Git branches/commits in one checkout; fleet policy stays Git-only (no `jj` or GitButler). |
| **Problem B — Concurrent filesystem, build, and test isolation** | Two or more agents (or an operator plus a live service) editing, building, or running tests on the same repository concurrently without corrupting working trees, lockfiles, or build artifacts. | Separate physical working directories via linked Git worktrees, placed out-of-tree under `/scratch` with explicit exit cleanup and 3-zone lifecycle hygiene. |

Worktree sprawl is a **lifecycle, placement, and cleanup problem**, not a VCS-substrate problem.
Neither Jujutsu workspaces nor virtual-branch single-tree tools remove the need for isolated working
directories under concurrent builds and tests, and introducing a second VCS breaks Git-native hooks,
`--git-common-dir` checks, and `contrib.syncMode=integrate` workflows.

## Creation checklist

Run these five checks in order before creating any linked worktree:

1. **Main-first default:** Work directly in the primary checkout on `main` for ordinary, sequential,
   single-writer work (except `contrib.syncMode=integrate` repos, where `main` is generated and work
   belongs on a patch or PR branch). Create a linked worktree only when concurrent writers, live
   service protection, or an explicit upstream PR requires physical directory isolation.
2. **D151 and shared `--git-common-dir` custody check:** Linked worktrees isolate **working-tree
   files and build outputs**, not shared Git authority. Every linked worktree shares `.git/config`,
   `refs/*`, `packed-refs`, hooks, and repo-level custody (`--git-common-dir`). Under D151
   cooperative custody, *"a new worktree is not an escape"* from an active single-custody claim on
   the same repository family.
3. **Out-of-tree `/scratch` placement:** Never place worktrees inside repository trees, lane roots
   (`../.wt-*`, `contrib/.worktrees/`), or `/tmp`. Place them under the dedicated scratch SSD:
   - First-party ephemeral task worktrees:
     `/scratch/ai-society-scratch/worktrees/<lane>/<repo>/<task>`
   - Upstream contrib PR worktrees:
     `/scratch/ai-society-scratch/contrib-pr-worktrees/<repo>-<slug>`
4. **Shared build and package caches:** Avoid multiplying disk footprint across worktrees. Point
   language build and package caches to shared locations (for example `CARGO_TARGET_DIR` under
   `/scratch/cargo-targets/<repo>`, shared `uv`/`pnpm` stores, or read-only `node_modules` links
   where the toolchain permits) instead of duplicating multi-GiB build directories per worktree.
5. **Exit cleanup:** The creator of an ephemeral worktree removes it at task completion with
   `git -C <repo> worktree remove <path>` once clean and converged (or `trap` cleanup for temporary
   rebuild worktrees). Never delete a registered worktree with `rm -rf` — that leaves a dead ghost
   registration in `.git/worktrees/`.

## Three-zone lifecycle and safety invariants

Fleet inspection and cleanup are executed through
`softwareco/infra/workstation/scripts/worktree_hygiene.py` (dry-run by default; `--apply` required
for mutations).

### Mandatory preflight and primary-checkout invariants

- **Host-mount preflight (fail closed):** Before any ghost prune or mutating `--apply` action, verify
  required host mountpoints (`/data`, `/scratch`) with `findmnt --mountpoint`. If any required mount
  is absent or unmounted (for example inside a restricted container or sandbox), refuse the mutation
  and never classify missing paths as dead ghosts (prevents AK10255-class false prunes).
- **Primary checkout protection:** Never remove, prune, or quarantine a primary checkout where
  `git rev-parse --git-dir` resolves to `git rev-parse --git-common-dir`.

### Zone classification

| Zone | Scope | Allowed action |
|---|---|---|
| **Zone 1a — Host-verified dead ghosts** | Registered linked worktrees whose path is confirmed absent on verified mounted host filesystems (and not locked). | `git -C <repo> worktree prune` (`--mode prune-ghosts --apply`). |
| **Zone 1b — Authorized ephemeral roots** | Linked worktrees strictly inside `/scratch/ai-society-scratch/worktrees/`, `/scratch/ai-society-scratch/contrib-pr-worktrees/`, or `~/.local/state/pi-quests/`. | Unattended `git -C <repo> worktree remove <path>` (**never** `rm -rf`, **never** branch deletion) only when **all 6 zero-loss predicates** pass (`--mode reap-ephemeral --apply`). |
| **Zone 2 — Mandatory quarantine** | Dirty worktrees, untracked source files, unmerged or detached commits unreachable from local base or remote-tracking refs, unregistered orphan directories, or legacy unowned worktrees untouched >30 days with no active AK task (2026-09-30 standing directive). | Safe move to `/scratch/ai-society-scratch/quarantine/<date>/<lane>--<repo>--<name>` plus `git worktree repair` for registered worktrees and an AK-ready manifest JSON (`--mode quarantine --apply`). **Never auto-delete.** |
| **Zone 3 — Operator sign-off list** | Clean, converged legacy worktrees outside authorized ephemeral roots (for example `contrib/.worktrees/`, `<lane>/.wt-*`, `/data/agnt/worktrees`, giant build caches). | Read-only sign-off manifest with exact sizes, ages, repositories, and `git worktree remove` commands for explicit operator authorization (`--mode signoff-list`). |

### Six zero-loss predicates (Zone 1b)

A linked worktree is eligible for unattended `git worktree remove` only when every predicate holds
both at census time and immediately before removal:

1. Path resolves strictly inside an authorized ephemeral root.
2. Entry is an unlocked, registered linked worktree (never a primary or bare checkout).
3. `git status --porcelain` reports zero modified, staged, or untracked files (excluding reproducible
   untracked `node_modules/`).
4. `HEAD` is an ancestor of a local base branch (`main`/`master`) or a remote-tracking branch
   (`origin/*`, `fork/*`, `upstream/*`), protecting unpushed local PR branches from loss.
5. No live process has its working directory (`/proc/*/cwd`) inside the worktree (fails closed if
   `/proc` is unreadable).
6. Newest file or directory mtime (excluding `.git` and `node_modules`) exceeds the configured idle
   TTL (default 24 hours).

## Absolute `core.hooksPath` rule

Inside a linked worktree, `.git` is a **regular file** containing `gitdir: <common>/worktrees/<id>`,
not a directory. A repository-local relative setting such as `core.hooksPath=.git/ubs-chain-hooks`
resolves relative to the worktree root and points into that `.git` file, causing Git to silently skip
every pre-commit and pre-push hook (AK7961, AK11320).

- Always configure custom hook directories using an **absolute path** rooted at the repository's
  `--git-common-dir` (for example `<repo>/.git/ubs-chain-hooks`), or a tracked repo-relative path
  outside `.git` that exists in every worktree.
- Verify in a linked worktree that `git -C <worktree> rev-parse --git-path hooks` resolves to an
  existing directory and that hooks execute without assuming `$PWD` equals the primary checkout root
  or leaking inherited `GIT_DIR` into subprocess tests (AK6745, AK11092).
