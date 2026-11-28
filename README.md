---
summary: "Engineering-core overview, model, lane/discipline catalog, CLI usage, and versioning notes."
read_when:
  - "Orienting to engineering-core as the shared engineering lane and discipline source."
  - "Choosing CLI commands, lane docs, discipline docs, or repo-local override locations."
type: "reference"
---

# engineering-core

Shared lane docs, cross-language discipline docs, adoption templates, and adoption scanner mechanics for day-to-day engineering conventions and command surfaces.

Vision: make shared engineering doctrine retrievable, repo-local deviations explicit, and adoption coverage visible across `core`, company, lane, repo, and package scopes without turning engineering-core into the runtime authority for every repo. See `docs/vision.md`.

Canonical validation-tier policy lives in:
`~/ai-society/holdingco/governance-kernel/docs/dev/validation-tier-policy.md`.

## Model

```text
language lane              = ecosystem-specific tooling and commands
discipline                 = cross-language engineering invariant
conditional lane addendum  = narrower guidance loaded only when relevant
repo engineering.local.md   = repo-specific overrides and chosen subset
```

Use broad discipline guidance without forcing every repo to ingest every detail.

Governance references:

- `docs/authority-map.md` defines which owner surface owns shared guidance, repo-local deviations, templates, validation policy, and runtime truth.
- `docs/discipline-lifecycle.md` defines when to add, split, merge, or relocate discipline guidance.

## Why this is a git repo + CLI (not Codex slash commands)

We intentionally keep the “core + divergence” mechanism **outside** Codex prompts:

- **Agent routing (`ai-society-core-repo-router`)** should send engineering lane, discipline, and repo-local override questions here.
- **This repo + git tags** is the right place for *distribution and versioning* of the shared lane and discipline docs.
- **CLI (`engineering-core`)** is the right place for *automation outside Codex* (scripts/CI/quick printing), and can be installed/run via `uv tool …` from a local path or from `git+…@<tag>`.

Slash commands were removed because they duplicated the skill/CLI, increased cognitive overhead (“which entry point do I use?”), and risked drifting out of sync with the canonical workflow.

## Layout

- `lanes/engineering-py.md` — Python lane
- `lanes/engineering-ts.md` — Bun-first general TypeScript lane
- `lanes/engineering-ts.frontend.md` — conditional frontend application addendum
- `lanes/engineering-pi-ts.md` — Node/npm lane for pi extension packages
- `lanes/engineering-go.md` — Go lane
- `lanes/engineering-c.md` — C lane (ISO C11/C17, CUI/cui-kit native UIs, C effects)
- `lanes/engineering-cpp.md` — C++ lane
- `lanes/engineering-rust.md` — Rust lane
- `lanes/engineering-rust.build-graph.md` — conditional Buck2/Bazel/build-graph acceleration addendum for Rust
- `lanes/engineering-elixir.md` — Elixir / OTP / Phoenix lane
- `lanes/engineering-common-lisp.md` — Common Lisp / ASDF lane
- `lanes/engineering-kotlin.md` — Kotlin / Gradle lane
- `lanes/engineering-kotlin.android.md` — conditional Android / Jetpack Compose addendum for Kotlin
- `lanes/engineering-<lane>.justfile.md` — standardized Justfile addenda
- `lanes/engineering-ts.ts-quality.md` / `engineering-pi-ts.ts-quality.md` — TypeScript quality addenda
- `lanes/engineering-cpp.cuda.md` — C++ CUDA/GPU addendum
- `disciplines/` — cross-language discipline docs
- `templates/` — adoption, validation, repo-loop validation, data, observability, security/privacy, and docs-authority templates
- `catalog.json` — stable machine-readable lane/addendum/discipline/template/profile catalog with ids, kind/category, file names, descriptions, and load/use hints
- `catalog.pilots.json` — explicitly opt-in experimental catalog overlay; pilot entries are never silently promoted to stable defaults
- `engineering-core init|migrate` — dry-run-first, idempotent adoption and legacy-migration planners
- `engineering-core pin` — dry-run-first release-pin move that edits only the pin and keeps hand-written policy and docs
- `engineering-core scan-adoption` — generic consumer adoption scanner with versioned diagnostics, baselines, and warning-first ratchets; scope owners keep generated rollout dashboards and JSON snapshots
- `engineering-core sync|check-self` — catalog projection and checkout consistency checks used by CI
- `engineering-core plan --repo …` — deterministic advisory `engineering-plan-v1` compiler over declarative repository facts and catalog dependencies
- `engineering-core explain [id] --repo …` — provenance and dependency explanation for the whole plan or one selection
- `engineering-core receipt|disposition|calibration|patterns|doctrine-propose` — read-only, digest-bound closed-loop evidence and review projections; see `docs/closed-loop.md`
- `engineering-core doctor --repo …` — deterministic static readiness diagnostics; never executes consumer commands or invokes models
- `engineering-core scan-capabilities --repo … [--repo-file …]` — bounded capability observations over an explicit owner-produced population
- `engineering-core reconcile-evidence --repo <id> <path> --receipt …` — explicit, read-only owner-receipt reconciliation with matched/stale/mismatched results; never changes doctor health or authority
- `engineering-core prepare-work|finalize-work|verify-work|summarize-work` — deterministic owner-use glue from explicit task context through optional external advice, owner disposition/receipts, repository drift verification, and concise owner handoff; see `docs/owner-use-workflow.md`

## Which lane?

- `py`: Python lane
- `ts`: general TypeScript lane (Bun-centric)
- `ts + ts-frontend`: general TypeScript lane plus frontend application addendum; do not use `ts-frontend` alone
- `pi-ts`: TypeScript lane for pi extension package repos (Node 22 + npm + release-check/release-please)
- `go`: Go lane
- `c`: C lane: ISO C11 with extensions off, `-Wpedantic` warnings as errors, ASan/UBSan plus TSan for threaded code, verified source pins, and C structural patterns (opaque handles, workers, functional core / thin UI, outcome taxonomy)
- `cpp`: C++ lane; use CUDA addendum only for CUDA/GPU work
- `rust`: Rust lane
- `rust + rust-build-graph`: Rust lane plus evidence-gated Buck2/Bazel/build-graph acceleration addendum; do not use `rust-build-graph` alone
- `elixir`: Elixir / OTP / Phoenix lane
- `common-lisp`: Common Lisp lane for ASDF systems, libraries, CLIs, services, and delivered images
- `kotlin`: Kotlin / Gradle lane: wrapper checksum, dependency verification and locking, caches and outputs on `/data`, JUnit, ktlint, file budgets
- `kotlin + kotlin-android`: Kotlin lane plus the Android addendum (SDK policy, AGP, Jetpack Compose, Robolectric UI and Roborazzi screenshot tests, R8, baseline profiles, signing-key custody, reproducible APKs, permissions review); do not use `kotlin-android` alone

## Cross-language disciplines

Disciplines state what must remain true across programming languages. Lanes map that truth into ecosystem-native tools.

Available disciplines:

- `design-system` — tokens, components, motion, assets, visual consistency.
- `accessibility` — operability and semantics across web, docs, CLI/TUI, native UI, and custom renderers.
- `validation` — validation tiers, command surfaces, and evidence expectations.
- `testing` — test taxonomy and when each test form earns its cost.
- `local-first-data` — local state, persistence, migrations, sync, corruption, and authority.
- `observability` — logs, metrics, traces, profiles, health, and runtime evidence.
- `security-privacy` — secrets, permissions, dependency risk, data classification, privacy posture.
- `documentation` — docs authority, front matter, generated projections, and update discipline.
- `specification-and-dsls` — implicit DSL audits, formalization thresholds, schemas, generators, and executable policy.
- `engineering-reasoning` — lightweight reasoning-mode router for deductive, abductive, inductive, adversarial, and Prompt Vault-supported methods.
- `build-graph-acceleration` — evidence-gated adoption of Buck2, Bazel, Pants, Nx/Turborepo, remote cache, and remote execution.
- `dependency-governance` — dependency addition, pinning, review, upgrades, and removal.
- `service-api` — API boundaries, contracts, auth, errors, idempotency, jobs, health/readiness, migrations, deployment, and rollback.
- `ai-ml` — model assets, inference boundaries, evals, dataset/prompt/model provenance, privacy, safety claims, and reproducibility.
- `performance` — profiling, budgets, benchmark hygiene, regression gates, frontend/backend/GPU measurements, and evidence.
- `release-package` — semantic versions, changelogs, artifact provenance, publishing, compatibility, migration releases, deprecation, and rollback.
- `data-governance` — data authority, schemas, lineage, lifecycle, quality, retention, privacy, migrations, and projections.
- `domain-modeling` — domain vocabulary, invariants, workflows, state transitions, aggregate boundaries, and anti-corruption layers.
- `design-patterns` — shared pattern vocabulary for factory, actor, adapter, repository, saga, state machine, and related recurring solution shapes.

Typical combinations:

```text
browser app       -> ts + ts-frontend + design-system + accessibility + validation + testing + security-privacy + performance
local-first app   -> lane(s) + local-first-data + security-privacy + validation + testing
service/API       -> lane(s) + service-api + validation + testing + observability + security-privacy + dependency-governance + specification-and-dsls
AI/ML feature     -> lane(s) + ai-ml + data-governance + validation + testing + observability + security-privacy + performance
data-heavy system -> lane(s) + data-governance + domain-modeling + validation + testing + security-privacy
native UI (C)     -> c + design-patterns + accessibility + design-system + validation + testing + security-privacy
native/GPU tool   -> cpp/rust + validation + testing + observability + security-privacy + performance (+ ai-ml or the C++ CUDA addendum when relevant)
released package  -> lane(s) + release-package + validation + testing + dependency-governance + security-privacy
docs/generated UI -> lane(s) + documentation + accessibility + design-system + specification-and-dsls
agent interaction -> no preset lane + validation + testing + security-privacy + observability + local-first-data + specification-and-dsls + documentation
```

The `agent-interaction` profile is a reversible advisory catalog selection admitted through the Agent Kernel task 4667 membrane after bounded cross-owner G3 read-only canary evidence received an independent PASS. That evidence gates only this catalog recommendation; it does not establish consumer adoption, runtime effectiveness, publication, ontology, or mandatory policy.

## Conditional addenda

Some lane guidance is intentionally split so the main lane docs stay lean.

Current pattern:

- main lane doc = always-safe baseline for language tooling and commands
- companion addendum = read only when a narrower concern actually applies
- discipline doc = read when a cross-language concern applies

Examples:

- `engineering-<lane>.justfile.md` is read only when a repo is missing or reconciling the standardized Justfile surface.
- `engineering-<lane>.ts-quality.md` is read only when a TypeScript repo is adopting deterministic screening with `ts-quality`.
- `engineering-cpp.cuda.md` is read only when a repo builds CUDA code, PyTorch C++/CUDA extensions, GPU kernels, PTX/SASS inspection, or GPU benchmark evidence.
- `engineering-rust.build-graph.md` is read only when a Rust repo has measured build/test-time pain and is evaluating Buck2, Bazel, remote cache/execution, or another build graph accelerator.
- `engineering-ts.frontend.md` is read only for browser apps, SPAs, interactive UIs, local-first frontend user data, camera/media UI, or design-heavy frontends.
- React/Svelte/Vue/etc. framework addenda are intentionally deferred; add one only after repos prove recurring framework-specific guidance that does not belong in the general frontend addendum or a repo-local override.

## Cross-lane quality-tool characteristics

Each lane should choose ecosystem-native quality tools, but the desirable characteristics are shared:

- deterministic CLI invocation, not editor-only enforcement
- checked-in configuration where the tool supports it
- separate write/fix mode and CI-safe check mode
- generated, vendored, and build-output paths excluded explicitly
- local/package-manager/toolchain invocation instead of global-install assumptions
- pinned or toolchain-governed versions when dependencies are introduced
- minimal baseline tooling; optional tools stay conditional until a repo proves the need

Examples: `prek` is the preferred cross-lane Git hook runner when a repo needs one; hook definitions and normalization/check commands remain repo/lane-owned. TypeScript uses Biome for the format/lint realization; frontend state/interaction guidance lives in `ts-frontend` and the design/accessibility disciplines. Python uses Ruff; Go uses `gofmt`, `go vet`, and `go test` with optional pinned lint tools; Rust uses rustfmt/clippy; C++ uses clang-format/clang-tidy when configured. Kotlin uses ktlint (run as a locked, verified Gradle task) with compiler warnings as errors, plus Android Lint for Android. Common Lisp uses repo-owned non-interactive ASDF load/test operations as its portable baseline and pins any repo-selected formatter or analyzer because the ecosystem has no universal equivalent to `gofmt`.

## Per-repo overrides

Add repo-specific adjustments in one of:

- `.codex/engineering.local.md`
- `.claude/docs/engineering.local.md`
- `docs/engineering.local.md`

Treat the override as higher priority than the lane and discipline docs.

A good repo-local override states:

- selected lane(s)
- selected discipline(s)
- deliberate deviations
- canonical local commands
- validation evidence expected before handoff

## Versioning, CI, and release

The release line is monotonic from the newest stable tag. CI rejects a package version below an existing stable tag, a branch that does not contain the newest prior release, mismatched version surfaces, missing release documentation, or catalog-history drift.

Use the local proof commands in `docs/releases/release-workflow.md` when preparing a version:

```bash
uv run python scripts/check-release-lineage.py --mode ci
uv run python scripts/release-local.py plan --version <next-version>
uv run python scripts/release-local.py verify --version <next-version>
```

A validated version merged to `main` is tagged and published as a GitHub Release by `.github/workflows/auto-release.yml`; a manually pushed tag is independently checked by `.github/workflows/release.yml`. `dist/` remains generated proof output and is attached to the GitHub Release rather than committed. See `docs/releases/artifact-policy.md` and `docs/repository-automation.md`.

Package-visible changes should choose one coherent semantic version for the integrated release, not one pseudo-release version per PR in a stack. New docs and automation should use the `engineering-core` CLI and `engineering_core` import package; do not recreate legacy `tech-stack-core`/`tech_stack_core` aliases unless explicitly requested.

## Capability observation

Repositories may optionally declare exact `engineering-core-capabilities-v1` metadata under `engineering_core.capability_contract` in `policy/engineering-lane.json`. `doctor` reports declaration, static observation, and evidence separately. `scan-capabilities` accepts only repeated explicit `--repo` paths and bounded newline-delimited `--repo-file` inputs; engineering-core does not invent a society-wide denominator. V1 never executes declared commands, invokes models, mutates consumer repositories, consumes receipts, or labels static results adopted/verified. See `docs/adoption.md` and the capability-observation RFC.

```bash
engineering-core doctor --repo . --prefer-repo --pretty
engineering-core scan-capabilities --repo . --repo-file owner-population.txt --pretty
```

## Bounded advisory protocol

`engineering-core advise --repo . --request-out /tmp/advice-request.json` exports a versioned, provider-neutral request downstream of `engineering-plan-v1`. The request contains only digest-verified evidence under fixed file/byte budgets, with secret/email redaction and an explicit advisory-only authority statement. Send that JSON through an owner-selected model adapter, then validate its JSON response:

```bash
engineering-core advise --repo . --response /tmp/advice-response.json --pretty
```

Validation fails closed on malformed fields, unknown catalog IDs, uncaptured paths or spans, budget excess, provenance mismatch, and unsafe patch paths. Responses must expose confidence, unknowns, counterevidence, falsification, competing recommendations, and critique. `abstain` and `unknown` are first-class outcomes. Patch proposals are returned for owner review and are **never applied**; the advisor never executes repository commands, decides compliance, or creates exceptions. No provider or credentials are built in.

Protocol ceilings are 12 files, 64 KiB per file, and 256 KiB total. Lower them with `--max-files`, `--max-file-bytes`, and `--max-total-bytes`.

## Closed-loop evidence

Owner-produced evidence receipts and recommendation dispositions can be validated and summarized without promoting them to CI, release, AK, compliance, or doctrine authority. Calibration separates model confidence from owner acceptance and evidence verification. Pattern synthesis consumes only explicitly supplied records, and doctrine proposals always remain unapplied. Run `python scripts/dogfood-closed-loop.py` for the deterministic end-to-end fixture. See `docs/closed-loop.md` for schemas, states, controlled reason codes, bounds, and commands.

## Adoption scanner

`engineering-core scan-adoption` is the reusable scanner for engineering-core adoption across single repos, lane roots, company roots, and workspace scopes. It reports current adoption, legacy surfaces, invalid policy JSON, doc-only/policy-only partials, catalog id issues, advisory semantic review flags, and optional `repo-loop-validation-v1` status counts when a repo declares that contract.

Engineering-core owns the scanner semantics. The scanned scope owns generated outputs and rollout interpretation.

Typical multi-scope audit:

```bash
engineering-core scan-adoption \
  --scope ~/ai-society/core \
  --scope ~/ai-society/softwareco/owned \
  --scope ~/ai-society/softwareco/infra \
  --scope ~/ai-society/holdingco \
  --scope ~/ai-society/teachingco \
  --scope ~/ai-society/healthco \
  --repo-discovery recursive \
  --include-scope-root \
  --include-packages \
  --format json
```

## CLI

### Run from this repo (no install)

- List lanes: `uv tool run --from . engineering-core list`
- List disciplines: `uv tool run --from . engineering-core list-disciplines`
- List templates: `uv tool run --from . engineering-core list-templates`
- List recommendation profiles: `uv tool run --from . engineering-core list-profiles --prefer-repo`
- Check or refresh catalog projections: `uv tool run --from . engineering-core sync --check --repo-root .`
- Validate this checkout: `uv tool run --from . engineering-core check-self --repo-root .`
- Plan safe adoption: `uv tool run --from . engineering-core init --repo /path/to/repo --profile service-api --format json --prefer-repo`
- Plan legacy migration: `uv tool run --from . engineering-core migrate --repo /path/to/repo --remove-legacy --format json --prefer-repo`
- Plan a release-pin move: `uv tool run --from . engineering-core pin --repo /path/to/repo --ref v0.12.1 --ref-commit <sha>`
- Print catalog JSON: `uv tool run --from . engineering-core catalog --pretty --prefer-repo`
- Print discipline overview: `uv tool run --from . engineering-core overview --prefer-repo` or `uv tool run --from . engineering-core show-discipline README --prefer-repo`
- Print a template: `uv tool run --from . engineering-core show-template validation-tier-map --prefer-repo`
- Print the loop validation contract template: `uv tool run --from . engineering-core show-template repo-loop-validation --prefer-repo`
- Recommend a profile: `uv tool run --from . engineering-core recommend browser-app --prefer-repo`
- Recommend the lane-neutral agent-interaction profile: `uv tool run --from . engineering-core recommend agent-interaction --prefer-repo`
- Recommend from repo metadata: `uv tool run --from . engineering-core recommend --repo /path/to/repo --prefer-repo`
- Compile an advisory plan: `uv tool run --from . engineering-core plan --repo /path/to/repo --repo-root . --prefer-repo --pretty`
- Explain a selection: `uv tool run --from . engineering-core explain validation --repo /path/to/repo --repo-root . --prefer-repo --pretty`
- Scan adoption coverage: `uv tool run --from . engineering-core scan-adoption --scope /path/to/root --include-packages --format json --prefer-repo`
- Scan multiple scopes recursively: `uv tool run --from . engineering-core scan-adoption --scope ~/ai-society/core --scope ~/ai-society/softwareco/infra --repo-discovery recursive --include-scope-root --include-packages --prefer-repo`
- Print a lane: `uv tool run --from . engineering-core show ts --prefer-repo`
- Print frontend addendum: `uv tool run --from . engineering-core show ts-frontend --prefer-repo`
- Print a lane plus selected disciplines: `uv tool run --from . engineering-core show-all-for ts --with validation testing --prefer-repo`
- Print a discipline: `uv tool run --from . engineering-core show-discipline design-system --prefer-repo`
- Print service/API discipline: `uv tool run --from . engineering-core show-discipline service-api --prefer-repo`
- Get a lane path: `uv tool run --from . engineering-core path py --prefer-repo`
- Get a discipline path: `uv tool run --from . engineering-core discipline-path validation --prefer-repo`

If you’re iterating locally without bumping the version, add `-n` to avoid uv cache surprises:

- `uv tool -n run --from . engineering-core show ts --prefer-repo`

### Install once, then run

- Install: `uv tool install --from . engineering-core`
- Then: `engineering-core list`, `engineering-core catalog --pretty`, `engineering-core recommend browser-app`, `engineering-core show-template engineering-local`, `engineering-core show ts`, or `engineering-core show-discipline validation`.

Note: `uv tool run engineering-core ...` only works if `engineering-core` is already installed or published to a registry.
