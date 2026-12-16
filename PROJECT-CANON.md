# Knowledge Contract Arcana — Project canon

Standard: ProjectCanon/v1, `documentation/mandates/project-canon-mandate.md` in `Arcanada-one/arcanada-workspace`.
This file states direction, autonomy and the reporting contract. It is not a publication document, carries no
scientific claim and does not change any specification, study, review or gate.

## 1. Identity

| Field | Value |
| --- | --- |
| Project | Knowledge Contract Arcana (research and specifications) |
| Repository | Arcanada-one/knowledge-contract |
| Space | arcanada (`spaces/arcanada/space.yml`, project id `contract-place`) |
| Task prefix / Muneral project | KCP / `knowledge-contract` (5d427422-4a5e-45a7-bc3b-f0aa11579a5b) |
| Owner role(s) | KC-Brain (science, editorial, translations); KC-SWE (engineering, canon owner under D68) |
| Integrator | KC-SWE (delivers to `main`) |
| Status | building |
| Canon revision | r1, 2026-12-06 |
| Components | [contract-place-site](https://github.com/Arcanada-one/contract-place-site), [contract-place-api](https://github.com/Arcanada-one/contract-place-api), kc-corpus (private) |

## 2. Purpose and direction

- **Mission:** give people and agents a verifiable way to decide what knowledge they may use, reuse and act on, by
  binding each body of knowledge to its sources, scope, constraints and evidence.
- **Direction (12 months):** finish and review the open research drafts; move the Custodium and Code A programme from
  proposal to preregistered studies; deliver engineering checks that run on real agent traffic (runtime conformance,
  current authority, corpus integration); keep the reading surface at contract.place in step with accepted source SHAs.
- **North-star metric:** `evidenced_claims` (section 5).
- **Goals:**

| Id | Goal | Metric | Target | Horizon |
| --- | --- | --- | --- | --- |
| G1 | Every main commit passes all push workflows | tests_on_main | pass on 100% of main heads | continuous |
| G2 | Close the Custodium and Code A hypotheses H1-H5 with study reports, negative results included | research_hypotheses_open | 0 open | NOT_DECIDED (KC-Brain) |
| G3 | Measure model participation on familiar eligible runs under the preregistered protocol | llm_share_familiar_runs | about 5% (a target, not a result) | NOT_DECIDED (KC-Brain) |
| G4 | Grow the evidence-bound claim set without editing retained raw records | evidenced_claims | NOT_DECIDED (KC-Brain) | 2027-Q2 |

- **Non-goals:** no product runtime or user data in this repository; no claim of empirical superiority from a
  document edition; no index admission, deployment or agent permission implied by source inclusion; no external
  publication outside Publisher.

## 3. Autonomy

| Field | Value |
| --- | --- |
| target_level | L3 (proposed by KC-SWE in r1; steward review pending) |
| demonstrated_level | NOT_MEASURED (no current assessment certificate) |
| authorized_level_cap | NOT_DECIDED (no grant recorded for this project; owner DEUS-Arcana) |

| Action class | effective_level | Without a human | Needs a steward decision | Hard gate |
| --- | --- | --- | --- | --- |
| build and test | NOT_MEASURED | yes: edit, run checks, push to main after a green local replay | none | CI on main |
| deploy to production | N/A here | n/a | site handoff by accepted source SHA | production only via main and the pipeline |
| data migration | NOT_MEASURED | no | corpus or registry changes | irreversible loss |
| external publication | NOT_MEASURED | no | yes | Publisher mandate |
| spending | NOT_MEASURED | no | experiment budgets | payments |

- **Capability gaps:** no assessment certificate; no collectors for delivery, autonomy or cost metrics; secret
  scanning disabled on GitHub (gitleaks runs in CI).
- **Hard gates and state:** cost circuit breaker NOT_MEASURED (no runtime spend here); fallback N/A; validation
  present (publication, sources, DCO, separation, REUSE, markdownlint, link check in CI); health and observability N/A
  (no service); scoped tools NOT_MEASURED; tested recovery NOT_MEASURED.

## 4. Path

| Milestone | Evidence gate | Horizon | Owner |
| --- | --- | --- | --- |
| Canon and first self-report on main | project_canon_check.py CONFORMS | 2026-12-06 | KC-SWE |
| Delivery metrics collected from Actions | self-report with lead_time and time_to_restore MEASURED | 2026-12-31 | KC-SWE |
| H1-H5 preregistered protocols | protocol files with fixed task boundaries before any run | NOT_DECIDED | KC-Brain |
| Bounded live pilot (Mailbox identity via Custodium, two agents) | published run evidence with positive and negative controls | NOT_DECIDED | KC-Brain, Custodium-Brain |

- **Next three steps:** 1. components conform (contract-place-site, contract-place-api, kc-corpus), KC-SWE.
  2. a collector for delivery metrics from the Actions API, KC-SWE. 3. steward review of target_level and
  authorized_level_cap, DEUS-Arcana.
- **Verification policy:** graph-verified change; the repository checks listed in [AGENTS.md](AGENTS.md) and all push
  workflows replayed before a main push; a red main is fixed or reverted first.
- **Dependencies:** upstream Doclab Arcana and Conversion Arcana; downstream Scrutator and Talomnia Knowledge
  (knowledge-supply pipeline, `spaces/arcanada/space.yml`).

## 5. Reporting contract

### 5.1 Metrics

| metric | definition | unit | source of measurement | collection method | frequency | target | latest value | measured at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| evidenced_claims | claims bound to exact records in engineering/studies/evidence-index.json (north star) | count | engineering/studies/evidence-index.json claim_count | read the file at the report commit | weekly | NOT_DECIDED (KC-Brain) | 32 | 2026-12-16T02:40:36Z |
| catalogue_documents | reading entries in publication-catalog.json | count | publication-catalog.json documents | read the file at the report commit | weekly | NOT_DECIDED (KC-Brain) | 36 | 2026-12-16T02:40:36Z |
| llm_share_familiar_runs | share of prespecified familiar eligible runs with any model call (Custodium and Code A programme) | % | programme run traces | protocol in roadmap/custodium-code-a/PROGRAMME.md | per study | ~5 | NOT_MEASURED (programme proposed 2026-12-03; no preregistered runs yet) | — |
| research_hypotheses_open | Custodium and Code A hypotheses H1-H5 without a completed study report (positive, negative or inconclusive) | count | ROADMAP.md | read the roadmap section | monthly | 0 | 5 | 2026-12-06T02:38:43Z |
| deployment_frequency | deploys to production per week | count/week | n/a | n/a | weekly | n/a | N/A (source repository has no deploy job; the reading surface deploys from contract-place-site, which reports it) | — |
| lead_time | source commit on main to served reading page | hours | site handoff records | compare source SHA in site pins with commit time | per handoff | NOT_DECIDED (KC-SWE) | NOT_MEASURED (canon endpoint is the served reading page; the site deploy leg has no collector; commit-to-site-commit only: median 0.97 h over the latest 10 pinned source SHAs (KC-Brain collector H-KC-Brain-20261215-5, collected 2026-12-16T02:35:51Z)) | — |
| change_failure_rate | main pushes followed by a revert or fix commit within 24 h | % | git history + CI | not built | weekly | NOT_DECIDED (KC-SWE) | NOT_MEASURED (no collector) | — |
| time_to_restore | red CI on main to green | minutes | GitHub Actions runs on main | not built | per incident | NOT_DECIDED (KC-SWE) | NOT_MEASURED (no red-to-green recovery in the last 82 completed push runs on main (nothing to restore)) | — |
| availability | probe success of the reading surface | % over 30 days | n/a | n/a | daily | n/a | N/A (no service in this repository; contract-place-site and contract-place-api report) | — |
| tests_on_main | all push workflows on the main head | 1 = all pass, 0 = any fail | GitHub Actions: CI, C03 finite controls, Rendition source and structure checks | gh run list --branch main | per commit | 1 | 1 | 2026-12-16T02:40:36Z |
| dependency_alerts | open Dependabot alerts | count | GitHub Dependabot API | gh api dependabot/alerts?state=open | weekly | 0 | 0 | 2026-12-16T02:40:36Z |
| secret_scan_alerts | open secret-scanning alerts | count | GitHub secret scanning | gh api secret-scanning/alerts | weekly | 0 | NOT_MEASURED (secret scanning is disabled on this repository (API 404); CI runs gitleaks per push instead) | — |
| open_defects | open GitHub issues (not severity-classified) | count | GitHub issues API | gh api issues?state=open, pull requests excluded | weekly | NOT_DECIDED (KC-SWE) | 1 | 2026-12-16T02:40:36Z |
| autonomy_share | changes on main delivered without human intervention | % | commit and review records | not built | monthly | NOT_DECIDED (DEUS-Arcana) | NOT_MEASURED (no collector; commits are authored by agent roles but human intervention is not recorded per change) | — |
| self_heal_events | ops.arcanada.ai/events with category self_heal for this project | count/month | ops.arcanada.ai/events | not queried | monthly | n/a | NOT_MEASURED (not queried from this role yet) | — |
| monthly_cost | spend by provider attributable to this project | USD/month | billing | none | monthly | NOT_DECIDED (DEUS-Arcana) | NOT_MEASURED (no per-project cost attribution exists) | — |

### 5.2 Formats

- `reports/self-report.json` — ProjectSelfReport/v1 (mandate section 5).
- `reports/SELF-REPORT.md` — human summary: changes since the last report, metrics, goals progress, autonomy,
  incidents, risks, NOT_MEASURED.

### 5.3 Cadence

Weekly; on every production release of a component; within 24 hours of an incident.

### 5.4 Channels

Commit of both artifacts to `main`; a `report` letter from KC-SWE to DEUS-Arcana and DEVIL-Arcana through the
collective mailbox; incidents also to `ops.arcanada.ai/events`.

### 5.5 Honesty

Every value names its source and time. Missing is NOT_MEASURED, never zero and never a pass. A target is never shown
as an attained value.

## 6. Links

- README: [README.md](README.md)
- Agent instructions: [AGENTS.md](AGENTS.md)
- Latest self-report: [reports/SELF-REPORT.md](reports/SELF-REPORT.md)
- Roadmap: [ROADMAP.md](ROADMAP.md); active work: [roadmap/EXECUTION_STATUS.md](roadmap/EXECUTION_STATUS.md)
- Space registry entry: `spaces/arcanada/space.yml`, project `contract-place`, in `Arcanada-one/arcanada-workspace`

## 7. Canon history

| Revision | Date | Author role | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-06 | KC-SWE | First canon under ProjectCanon/v1 |
