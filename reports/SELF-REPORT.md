# Knowledge Contract Arcana — Self-report

Schema: ProjectSelfReport/v1. Generated 2026-12-16T10:38:11Z for commit `240dc294c7de8a2883b20dfd703f3213ef8c9650` on `main`. Canon: [PROJECT-CANON.md](../PROJECT-CANON.md) r2.
Machine-readable copy: [self-report.json](self-report.json).

## What changed since the last report

- lead_time is MEASURED for the first time: the served-leg median over forward repins of the lead_time collector v2 (KC-Brain H-KC-Brain-20261216-2, assessed ADOPTED (bounded) by KC-SWE). Rows without a Deploy run and first-citation rows are excluded and counted in the reason.
- lead_time target set by KC-SWE: at most 2 h served median over the latest 10 forward repins.

## Metrics

| metric | group | value | verdict | measured at | source |
| --- | --- | --- | --- | --- | --- |
| evidenced_claims | outcome | 32 | MEASURED | 2026-12-16T10:38:11Z | engineering/studies/evidence-index.json claim_count |
| catalogue_documents | outcome | 36 | MEASURED | 2026-12-16T10:38:11Z | publication-catalog.json documents |
| llm_share_familiar_runs | research | — | NOT_MEASURED | — | programme run traces |
| research_hypotheses_open | research | 5 | MEASURED | 2026-12-06T02:38:43Z | ROADMAP.md |
| fixed_program_share | research | — | NOT_MEASURED | — | frozen step list and case set, intake log, decision receipts, independent check |
| deployment_frequency | delivery | — | N/A | — | n/a |
| lead_time | delivery | 0.99 | MEASURED | 2026-12-16T10:38:11Z | lead_time collector v2: source commit on main to contract-place-site Deploy run |
| change_failure_rate | delivery | — | NOT_MEASURED | — | git history + CI |
| time_to_restore | delivery | — | NOT_MEASURED | — | GitHub Actions runs on main |
| availability | reliability | — | N/A | — | n/a |
| tests_on_main | quality | 1 | MEASURED | 2026-12-16T10:38:11Z | GitHub Actions push runs on the main head: C03 finite controls, CI, Rendition source and structure checks |
| dependency_alerts | quality | 0 | MEASURED | 2026-12-16T10:38:11Z | GitHub Dependabot API |
| secret_scan_alerts | quality | — | NOT_MEASURED | — | GitHub secret scanning |
| open_defects | quality | 1 | MEASURED | 2026-12-16T10:38:11Z | GitHub issues API, pull requests excluded |
| autonomy_share | autonomy | — | NOT_MEASURED | — | commit and review records |
| self_heal_events | autonomy | — | NOT_MEASURED | — | ops.arcanada.ai/events |
| monthly_cost | cost | — | NOT_MEASURED | — | billing |

## Goals

| Id | Target | Progress |
| --- | --- | --- |
| G1 | pass on 100% of main heads | pass at 240dc294 |
| G2 | 0 | 5 |
| G3 | about 5 | NOT_MEASURED |
| G4 | NOT_DECIDED | 32 |
| G5 | NOT_DECIDED | NOT_MEASURED |

## Autonomy

Target L3 is a proposal pending steward review. Demonstrated level: NOT_MEASURED (no certificate). Authorized cap:
NOT_DECIDED.

## Incidents

None recorded in this period.

## Risks

- tests_on_main and time_to_restore now have a collector (`tools/refresh_self_report.py`). lead_time (served-page leg), change_failure_rate, autonomy and cost metrics still have none, so the report cannot show their trends.
- Secret scanning is disabled on GitHub; CI gitleaks covers pushes only.

## NOT_MEASURED

- llm_share_familiar_runs: programme proposed 2026-12-03; no preregistered runs yet
- fixed_program_share: no frozen step list, case set or intake log yet
- change_failure_rate: no collector
- time_to_restore: no red-to-green recovery in the last 85 completed push runs on main (nothing to restore)
- secret_scan_alerts: secret scanning is disabled on this repository (API 404); CI runs gitleaks per push instead
- autonomy_share: no collector; commits are authored by agent roles but human intervention is not recorded per change
- self_heal_events: not queried from this role yet
- monthly_cost: no per-project cost attribution exists
