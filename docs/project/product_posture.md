---
summary: "Current engineering-core maturity and the evidence-gated convergence contract for semver v1.0."
read_when:
  - "Assessing current product maturity against the v1.0 target."
  - "Selecting product-level convergence work without turning posture into an execution queue."
  - "Evaluating whether engineering-core is ready to declare a stable v1.0 contract."
type: "reference"
---

# Product Posture: engineering-core

## Purpose

This document is the product-maturity bridge between durable vision and live execution.

It records what is real now, what semver `v1.0` is intended to mean, the principal proof gaps, and the evidence required to close them. It is not a roadmap, release schedule, task queue, changelog, or authority-bearing decision record.

## Posture in one sentence

Engineering-core v0.11.0 already ships mechanisms across all four intended v1 pillars; v1.0 is earned when those mechanisms operate as one dependable, federated, evidence-calibrated, and review-governed product under representative AI Society owner-group proof.

## Semver commitment

The target posture binds directly to semantic version `v1.0`.

The four pillars below are cumulative properties of one product, not maturity releases named M1–M4 and not a v1→v4 delivery sequence:

1. **Dependable Adoption**
2. **Federated Interoperation**
3. **Evidence Calibration**
4. **Review-Governed Evolution**

All four require a credible baseline before v1.0. They do not need their terminal, ecosystem-scale form before v1.0. Compatible strengthening can continue through v1.x.

The proposed v1 boundary is a deliberate clean break from pre-v1 package releases: v1.0 does not promise to preserve v0 commands, schemas, content behavior, or executable interoperability. From v1.0 forward, public stable surfaces retain compatible meaning through v1.x; package semver does not reset an existing versioned protocol identifier.

The final v1.0 compatibility/rendering manifest is materialized only after bounded pilot dispositions finish, then becomes the assertion-backed baseline for future v1.x comparison. Exact participants, empirical thresholds, and platform budgets remain prospectively accepted qualification facts; they may change without reopening the constitution only when its owner-independence, public contract, authority, and pillar invariants remain unchanged.

No v2, v3, or v4 product contract is defined here. A future major version should require a genuine compatibility break or a materially different product constitution, not an arbitrary strategy horizon.

## Current observed baseline: v0.11.0

Evidence anchors: [v0.11.0 release record](../releases/2026-09-26-v0.11.0-local-release.md), [support policy](../support-policy.md), [product overview](../../README.md), and [authority map](../authority-map.md).

### Product and distribution

- v0.11.0 is a published, pre-1.0 GitHub Release with wheel, source archive, and checksums.
- The product is a versioned CLI plus engineering content, distributed from source and GitHub Releases rather than a package registry or hosted service.
- Linux is the supported operating-system family; Ubuntu 24.04 with Python 3.13 and 3.14, and rolling Arch, are release-validation environments. macOS and Windows remain best effort.
- Latest stable and current `main` are supported for fixes; older pre-1.0 releases are historical evidence and optional transition inputs, not compatibility promises for v1.

### Shipped product surfaces

- Versioned lanes, addenda, disciplines, templates, profiles, stable catalog metadata, and a separate pilot overlay.
- Deterministic retrieval, recommendation, planning, explanation, and static diagnostics.
- Dry-run-first initialization and migration with structural adoption scans, baselines, and warning-first ratchets.
- Explicit-population capability observation without consumer command execution.
- Provider-neutral advice validation, owner receipts and dispositions, work packets, and evidence reconciliation with explicit authority ceilings.
- Reproducible release-lineage, self-check, package, and platform validation contracts.
- Executable lane conformance: every lane's documented config blocks and Quality gates run with pinned tools against a fixture and must-fail probes at every release, so shipped lane guidance is proven to work, not only written down. The `kotlin-android` addendum's blocks were proven once on a sample app (AK8300) and are not yet run per release, because that needs an Android SDK on every release machine.

### Current authority posture

- Repository owners retain command, validation, deviation, exception, rollout, and landing authority.
- Agent Kernel retains live direction, task, decision, evidence, and lineage authority.
- Scope owners retain repository populations, generated dashboards, remediation, and adoption-wave authority.
- DSPx/Oracle or another explicitly selected empirical owner must own causal or effectiveness analysis.
- Ontology-kernel and ROCS retain canonical shared-semantic ownership and validation boundaries.
- Prompt Vault retains reusable prompt and procedure authority.
- The current AK direction state contains one active strategic frame for trustworthy, adoptable, evidence-bounded engineering guidance. No product-posture statement creates a task or implementation wave.

## Repo-skill/KES first-consumer boundary (2026-09-05)

AK5428 reconciles existing adoption/authority docs only. It adds no CLI, schema,
catalog/scanner behavior, template rollout, provider execution or automatic KES
promotion. Its [adoption design](../adoption.md#opt-in-repo-skills-and-kes-improvement)
prefers opt-in recipient composition and executable enforcement over one mandatory
universal skill per repo. The current method remains source-owned in procesio-cli;
installing that method is not behavioral-improvement evidence.

The first consumer is COMPASS-C AK5424, evidence **8326/8327**, at implementation
`9726d109212d54cea252d5f340cf6494720ff7c2` and posture
`56066fc06ae8358cfa81fe7700be28382bb68ddc`. Those records establish a provisional
repo maintainer skill, eight author-visible development cases and a deterministic
malformed-evaluation validator repair, with 93 tests/17 subtests and native
check/CI/build/strict-audit results. They do not establish fresh-host discovery/use,
A/A or A/B behavioral improvement, a KES runtime/promotion cycle, or fleet adoption.
No such proof is inferred from the design review, source inspection or test count.

The next proof remains separately owner-gated: a recipient accepts an exact
revision with a fixed evaluation contract; KES/AK retain permitted source and
acceptance references; a host owner observes discovery and actual use; an empirical
owner establishes any effectiveness claim; contradiction/withdrawal remains
traceable without erasing prior evidence. These are proof obligations and
[handoff interfaces](../authority-map.md#repo-skill-and-learning-handoffs), not an
activated task sequence. Existing owner-use packets remain derived projections;
the historical canaries' zero real dispositions/receipts are not closed by this
first-consumer evidence. Self-adoption still does not declare `closed_loop`.

The four v1 pillars and their independent-owner proof gates below are unchanged.
AK3351's parked explorer-only gate is not revived as repo-skill adoption authority.

## v1 maturity map

| Pillar | Current v0.10 posture | v1.0 target posture | Main proof gap | Proof of closure |
|---|---|---|---|---|
| **Dependable Adoption** | The CLI supports selection, explanation, initialization, migration, diagnosis, scanning, release pinning, and local removal-compatible ownership boundaries. | A maintainer can pin and understand v1, adopt cleanly or perform an explicitly supported transition, diagnose, recover, roll back, and remove it without hidden workspace knowledge or lost repository authority. | Deterministic mechanics are better proven than complete public operator journeys. | New and existing adopters execute candidate-shipped planning, apply, recovery, rollback, removal, and rendered instructions under independent owner review; pre-v1 starting states create no compatibility claim. |
| **Federated Interoperation** | Explicit populations, portable schemas, owner-local outputs, bounded readers, and generic multi-scope scans exist. | Independently governed scopes exchange canonical v1 observations through bounded adapters while retaining population, interpretation, remediation, and rollout authority. | Interoperation under v1 skew, partial populations, privacy constraints, hostile inputs, and unsupported history is not demonstrated. | Multiple owner groups demonstrate compatible v1 production/consumption, safe negotiation, truthful unsupported/incomplete results, provenance, and no central denominator or required control plane. |
| **Evidence Calibration** | Plans, advice requests, receipts, dispositions, reconciliation, and work packets preserve bindings and authority ceilings. Self-adoption declares planning and advisor capabilities but not `closed_loop`. | Owner-supplied evidence and counterevidence produce explainable, calibrated, falsifiable guidance that improves a predeclared outcome over a static baseline. | Evidence plumbing does not establish recommendation effectiveness, causality, or calibration. | A separately accepted prospective empirical protocol justifies its estimand, owner-balanced weighting, power, thresholds, forecasts, missingness, and harm rules before confirmatory output. |
| **Review-Governed Evolution** | Content lifecycle rules distinguish proposal, pilot, stable, deprecated, and retired guidance; doctrine proposals remain inert. | Independent owners can contribute, contest, pilot, and disposition shared guidance through reversible, historically preserved review. | A complete multi-owner doctrine lifecycle has not been proven as an ordinary operating capability. | Live cycles reach evidence-supported owner decisions without outcome quotas, while deterministic fixtures/replays cover every transition and rollback path without erasing history. |

## Cumulative v1 release rule

A v1.0 claim requires all four pillars at their bounded baseline. Strength in one pillar cannot compensate for failure in another:

- easy adoption cannot excuse centralized authority;
- federation cannot excuse ambiguous or unsafe contracts;
- evidence cannot promote itself into doctrine or governance truth;
- legitimate review cannot make a false effectiveness claim true;
- learning cannot weaken deterministic behavior, privacy, v1 compatibility, reversibility, or owner exit.

The representative population, success thresholds, review owners, evidence forms, counterevidence policy, and rollback expectations must be declared before a v1 release candidate is judged. This document intentionally does not invent those thresholds.

## Initial v1 proof scope

The initial v1 proof population is independently governed **AI Society owner groups**.

External organizations are not required to declare v1.0. Public portability, immutable installation, explicit authority boundaries, and absence of hidden workspace knowledge remain product requirements so external adoption is possible without redesign.

Evidence from one repository, one company, one maintainer, or one model is insufficient for cross-owner maturity claims.

## Target v1 operator experience

1. A maintainer selects an immutable release and receives only applicable guidance.
2. The product explains selections, dependencies, omissions, pilots, and local deviations before any change.
3. Clean adoption or an explicitly supported transition is dry-run-first, inspectable, idempotent where promised, recoverable, and reversible.
4. V1 compatibility, unsupported history, observed execution, supplied evidence, empirical analysis, and authority-bearing decisions remain visibly distinct.
5. Scope owners can combine bounded observations without surrendering population or rollout control.
6. Evidence can improve recommendations while preserving abstention, counterevidence, and falsification.
7. Shared guidance changes only through review-governed lifecycle decisions with compatibility and rollback paths.
8. A consumer can decline or remove engineering-core without losing repository runtime truth or authority.

## Principal current strengths

- Broad deterministic primitives already exist; v1 does not require inventing four new products.
- Authority ceilings are explicit across scanner, advisor, evidence, and owner-use contracts.
- Safe-input, provenance, release-lineage, and compatibility mechanisms provide a strong assurance base.
- Repo-local policy and immutable release pins make adoption inspectable and reversible.
- Stable and pilot catalog surfaces are separated, supporting evidence-gated evolution.

## Principal current gaps

- The breadth of shipped mechanisms has stronger implementation proof than whole-product usability proof.
- Cross-owner federation has not yet demonstrated routine interoperability and truthful failure under realistic skew and incomplete data.
- Evidence records remain bounded claims; representative outcome improvement and calibration are not established.
- Review-governed doctrine evolution is specified more strongly than it is operationally demonstrated across independent owners.
- v1 release thresholds, exact participating owner groups and repositories, review assignments, and evidence protocols still require predeclaration through the owning Agent Kernel decision surface before release candidacy.

## Convergence priorities

The highest-leverage convergence is not indiscriminate feature growth. It is:

1. freeze the coherent v1 public contract and define predeclared release evidence;
2. exercise complete clean-adoption, supported-transition, recovery, rollback, and removal journeys with independent AI Society owners;
3. prove cross-owner interoperability under skew, partial data, privacy limits, and malicious inputs;
4. run bounded prospective calibration studies through the proper empirical owner surface;
5. complete non-coercive review-governed doctrine cycles plus deterministic transition and rollback conformance;
6. declare v1.0 only when the cumulative gate is satisfied.

These are product-level convergence priorities. Concrete sequencing, tasks, decisions, and evidence belong in Agent Kernel and the relevant owner repositories.

## Hard status-language rules

- Describe mechanisms as shipped only when source, tests, release artifacts, or published documentation establish that fact.
- Describe maturity as demonstrated only when the declared evidence gate has passed.
- Never equate structural adoption with effectiveness, a matched receipt with authenticated execution, or empirical superiority with governance authority.
- Never call a target state current merely because its component schemas or commands exist.
- Preserve negative results, omissions, unknowns, abstentions, and counterevidence.

## Authority map

- Durable product direction: `docs/project/vision.md`
- Current product-maturity bridge: this file
- Shipped behavior: source, tests, README, support policy, release records, and published artifacts
- Live direction, tasks, decisions, and evidence: Agent Kernel
- Repo-local selection and deviation: `docs/engineering.local.md` and `policy/engineering-lane.json`
- Empirical effectiveness analysis: DSPx/Oracle or another explicitly designated empirical owner
- Shared semantics: ontology-kernel and ROCS owner surfaces
- Reusable prompts and procedures: Prompt Vault
