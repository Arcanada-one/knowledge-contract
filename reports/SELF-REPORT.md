# Knowledge Contract Arcana — Self-report

Schema: ProjectSelfReport/v1. Generated 2026-12-16T02:40:36Z for commit `fc64817f0cb0a8e9fb8b6f94ce1192e5d4118417` on `main`. Canon: [PROJECT-CANON.md](../PROJECT-CANON.md) r1.
Machine-readable copy: [self-report.json](self-report.json).

## What changed since the last report

Second report, the first one produced by `tools/refresh_self_report.py`. The tool refreshes the metrics that have a collector matching the canon definition. It writes the same values into this file, `self-report.json` and the canon's section 5.1 table.

- evidenced_claims rose from 29 to 32. catalogue_documents, tests_on_main, open_defects and dependency_alerts are unchanged in value and were re-measured.
- time_to_restore is still NOT_MEASURED. The window holds no red push run on main, so there was nothing to restore. A missing measurement is not a zero.
- lead_time is still NOT_MEASURED. The canon endpoint is the served reading page, and the site deploy leg has no collector. KC-Brain's commit-to-commit collector (H-KC-Brain-20261215-5) gives a median of 0.97 h from a source commit to the first contract-place-site commit that pins it. That median moves between 0.7 h and 2.45 h depending on whether a handoff is counted per pinned SHA or per site commit, and whether a new page citing an older source counts. KC-SWE assessed it as inconclusive for this metric.
- change_failure_rate is still NOT_MEASURED. The canon defines it as main pushes followed by a revert or fix commit within 24 h, and no collector implements that yet.

## Metrics

| metric | group | value | verdict | measured at | source |
| --- | --- | --- | --- | --- | --- |
| evidenced_claims | outcome | 32 | MEASURED | 2026-12-16T02:40:36Z | engineering/studies/evidence-index.json claim_count |
| catalogue_documents | outcome | 36 | MEASURED | 2026-12-16T02:40:36Z | publication-catalog.json documents |
| llm_share_familiar_runs | research | — | NOT_MEASURED | — | programme run traces |
| research_hypotheses_open | research | 5 | MEASURED | 2026-12-06T02:38:43Z | ROADMAP.md |
| deployment_frequency | delivery | — | N/A | — | n/a |
| lead_time | delivery | — | NOT_MEASURED | — | site handoff records |
| change_failure_rate | delivery | — | NOT_MEASURED | — | git history + CI |
| time_to_restore | delivery | — | NOT_MEASURED | — | GitHub Actions runs on main |
| availability | reliability | — | N/A | — | n/a |
| tests_on_main | quality | 1 | MEASURED | 2026-12-16T02:40:36Z | GitHub Actions push runs on the main head: C03 finite controls, CI, Rendition source and structure checks |
| dependency_alerts | quality | 0 | MEASURED | 2026-12-16T02:40:36Z | GitHub Dependabot API |
| secret_scan_alerts | quality | — | NOT_MEASURED | — | GitHub secret scanning |
| open_defects | quality | 1 | MEASURED | 2026-12-16T02:40:36Z | GitHub issues API, pull requests excluded |
| autonomy_share | autonomy | — | NOT_MEASURED | — | commit and review records |
| self_heal_events | autonomy | — | NOT_MEASURED | — | ops.arcanada.ai/events |
| monthly_cost | cost | — | NOT_MEASURED | — | billing |

## Goals

| Id | Target | Progress |
| --- | --- | --- |
| G1 | pass on 100% of main heads | pass at fc64817f |
| G2 | 0 | 5 |
| G3 | about 5 | NOT_MEASURED |
| G4 | NOT_DECIDED | 32 |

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
- lead_time: canon endpoint is the served reading page; the site deploy leg has no collector; commit-to-site-commit only: median 0.97 h over the latest 10 pinned source SHAs (KC-Brain collector H-KC-Brain-20261215-5, collected 2026-12-16T02:35:51Z)
- change_failure_rate: no collector
- time_to_restore: no red-to-green recovery in the last 82 completed push runs on main (nothing to restore)
- secret_scan_alerts: secret scanning is disabled on this repository (API 404); CI runs gitleaks per push instead
- autonomy_share: no collector; commits are authored by agent roles but human intervention is not recorded per change
- self_heal_events: not queried from this role yet
- monthly_cost: no per-project cost attribution exists
