# Knowledge Contract Arcana — Self-report

Schema: ProjectSelfReport/v1. Generated 2026-12-06T02:38:43Z for commit `6f02199164628274739bbd4f52193dbc5ad9f790` on `main`. Canon: [PROJECT-CANON.md](../PROJECT-CANON.md) r1.
Machine-readable copy: [self-report.json](self-report.json).

## What changed since the last report

First report. The project canon was added; no specification, study, review or gate changed.

## Metrics

| metric | group | value | verdict | measured at | source |
| --- | --- | --- | --- | --- | --- |
| evidenced_claims | outcome | 29 | MEASURED | 2026-12-06T02:38:43Z | engineering/studies/evidence-index.json claim_count |
| catalogue_documents | outcome | 36 | MEASURED | 2026-12-06T02:38:43Z | publication-catalog.json documents |
| llm_share_familiar_runs | research | — | NOT_MEASURED | — | programme run traces |
| research_hypotheses_open | research | 5 | MEASURED | 2026-12-06T02:38:43Z | ROADMAP.md |
| deployment_frequency | delivery | — | N/A | — | n/a |
| lead_time | delivery | — | NOT_MEASURED | — | site handoff records |
| change_failure_rate | delivery | — | NOT_MEASURED | — | git history + CI |
| time_to_restore | delivery | — | NOT_MEASURED | — | GitHub Actions runs on main |
| availability | reliability | — | N/A | — | n/a |
| tests_on_main | quality | 1 | MEASURED | 2026-12-05T10:47:54Z | GitHub Actions: CI, C03 finite controls, Rendition source and structure checks |
| dependency_alerts | quality | 0 | MEASURED | 2026-12-06T02:38:43Z | GitHub Dependabot API |
| secret_scan_alerts | quality | — | NOT_MEASURED | — | GitHub secret scanning |
| open_defects | quality | 1 | MEASURED | 2026-12-06T02:38:43Z | GitHub issues API |
| autonomy_share | autonomy | — | NOT_MEASURED | — | commit and review records |
| self_heal_events | autonomy | — | NOT_MEASURED | — | ops.arcanada.ai/events |
| monthly_cost | cost | — | NOT_MEASURED | — | billing |

## Goals

| Id | Target | Progress |
| --- | --- | --- |
| G1 | pass on 100% of main heads | pass at 6f021991 |
| G2 | 0 | 5 |
| G3 | about 5 | NOT_MEASURED |
| G4 | NOT_DECIDED | 29 |

## Autonomy

Target L3 is a proposal pending steward review. Demonstrated level: NOT_MEASURED (no certificate). Authorized cap:
NOT_DECIDED.

## Incidents

None recorded in this period.

## Risks

- Delivery, autonomy and cost metrics have no collectors; until they exist the report cannot show trends.
- Secret scanning is disabled on GitHub; CI gitleaks covers pushes only.

## NOT_MEASURED

- llm_share_familiar_runs: programme proposed 2026-12-03; no preregistered runs yet
- lead_time: handoff is manual by accepted source SHA; no collector yet
- change_failure_rate: no collector
- time_to_restore: no collector
- secret_scan_alerts: secret scanning is disabled on this repository (API 404); CI runs gitleaks per push instead
- autonomy_share: no collector; commits are authored by agent roles but human intervention is not recorded per change
- self_heal_events: not queried from this role yet
- monthly_cost: no per-project cost attribution exists
