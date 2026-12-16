import json
import unittest
from pathlib import Path

from tools import refresh_self_report as rsr

ROOT = Path(__file__).resolve().parent.parent
HEAD = "a" * 40
NOW = "2026-12-16T03:00:00Z"


def run(workflow, sha, conclusion, created, updated=None, event="push", status="completed"):
    return {"workflowName": workflow, "headSha": sha, "conclusion": conclusion, "status": status,
            "event": event, "createdAt": created, "updatedAt": updated or created}


def base_report():
    return json.loads((ROOT / "reports/self-report.json").read_text(encoding="utf-8"))


class TestsOnMain(unittest.TestCase):
    def test_all_push_workflows_green_on_head(self):
        runs = [run("CI", HEAD, "success", "2026-12-16T01:00:00Z"),
                run("C03", HEAD, "success", "2026-12-16T01:00:00Z"),
                run("CI", "b" * 40, "failure", "2026-12-15T01:00:00Z")]
        rec = rsr.tests_on_main(runs, HEAD)
        self.assertEqual((rec["value"], rec["verdict"]), (1, "MEASURED"))

    def test_running_workflow_is_not_measured_not_a_pass(self):
        runs = [run("CI", HEAD, "success", "2026-12-16T01:00:00Z"),
                run("C03", HEAD, None, "2026-12-16T01:00:00Z", status="in_progress")]
        rec = rsr.tests_on_main(runs, HEAD)
        self.assertEqual(rec["verdict"], "NOT_MEASURED")
        self.assertIsNone(rec["value"])

    def test_non_push_events_are_ignored(self):
        runs = [run("CI", HEAD, "success", "2026-12-16T01:00:00Z"),
                run("Dependabot", HEAD, "failure", "2026-12-16T01:00:00Z", event="dynamic")]
        self.assertEqual(rsr.tests_on_main(runs, HEAD)["value"], 1)

    def test_red_workflow_on_head_is_zero(self):
        runs = [run("CI", HEAD, "failure", "2026-12-16T01:00:00Z")]
        rec = rsr.tests_on_main(runs, HEAD)
        self.assertEqual((rec["value"], rec["verdict"]), (0, "MEASURED"))


class TimeToRestore(unittest.TestCase):
    def test_no_red_run_is_not_measured_never_zero(self):
        runs = [run("CI", HEAD, "success", "2026-12-16T01:00:00Z"),
                run("CI", "b" * 40, "cancelled", "2026-12-15T01:00:00Z")]
        rec = rsr.time_to_restore(runs)
        self.assertEqual(rec["verdict"], "NOT_MEASURED")
        self.assertIsNone(rec["value"])

    def test_red_to_green_minutes(self):
        runs = [run("CI", "b" * 40, "failure", "2026-12-15T01:00:00Z", "2026-12-15T01:10:00Z"),
                run("CI", "c" * 40, "failure", "2026-12-15T01:20:00Z", "2026-12-15T01:30:00Z"),
                run("CI", HEAD, "success", "2026-12-15T01:40:00Z", "2026-12-15T01:50:00Z")]
        rec = rsr.time_to_restore(runs)
        self.assertEqual((rec["value"], rec["verdict"]), (40.0, "MEASURED"))


class LeadTime(unittest.TestCase):
    def test_commit_to_commit_figure_stays_in_reason(self):
        rec = rsr.lead_time({"collected_at": "2026-12-16T02:26:42Z",
                             "kc_source_to_site_pin": {"median_lead_time_hours": 0.97, "sample_size": 10}})
        self.assertEqual(rec["verdict"], "NOT_MEASURED")
        self.assertIsNone(rec["value"])
        self.assertIn("0.97", rec["reason"])


    def test_v2_served_median_over_forward_repins(self):
        def h(site, site_at, kc_at, served):
            return {"site_commit": site, "site_committed_at": site_at, "kc_committed_at": kc_at,
                    "commit_to_deploy_hours": served}
        lead = {"schema": "kc-lead-time-collector/v2", "collected_at": "2026-12-16T10:40:00Z",
                "kc_source_to_served_deploy": {"handoffs": [
                    h("a", "2026-11-04T16:00:00Z", "2026-11-04T15:00:00Z", 1.0),
                    h("b", "2026-11-05T16:00:00Z", "2026-11-05T15:00:00Z", None),
                    h("c", "2026-12-03T23:00:00Z", "2026-12-03T21:00:00Z", 3.0),
                    # first citation: its pin is older than one already published; excluded
                    h("d", "2026-12-14T10:00:00Z", "2026-11-20T10:00:00Z", 500.0),
                ]}}
        rec = rsr.lead_time(lead)
        self.assertEqual((rec["value"], rec["verdict"]), (2.0, "MEASURED"))
        self.assertIn("n=2 of 3 forward repins", rec["reason"])
        self.assertIn("1 first-citation", rec["reason"])

    def test_v2_without_any_served_leg_stays_not_measured(self):
        lead = {"schema": "kc-lead-time-collector/v2", "kc_source_to_served_deploy": {"handoffs": [
            {"site_commit": "a", "site_committed_at": "2026-11-04T16:00:00Z",
             "kc_committed_at": "2026-11-04T15:00:00Z", "commit_to_deploy_hours": None}]}}
        rec = rsr.lead_time(lead)
        self.assertEqual((rec["value"], rec["verdict"]), (None, "NOT_MEASURED"))


class Merge(unittest.TestCase):
    def test_everything_outside_refreshed_fields_is_preserved(self):
        base = base_report()
        updates = {"evidenced_claims": rsr.measured(30, "engineering/studies/evidence-index.json claim_count"),
                   "time_to_restore": rsr.not_measured("no red-to-green recovery")}
        out = rsr.apply_updates(base, updates, HEAD, NOW)
        for key in ("schema", "project", "canon_revision", "status", "autonomy", "incidents", "links"):
            self.assertEqual(out[key], base[key])
        self.assertEqual([m["id"] for m in out["metrics"]], [m["id"] for m in base["metrics"]])
        untouched = [m for m in base["metrics"] if m["id"] not in updates]
        self.assertEqual([m for m in out["metrics"] if m["id"] not in updates], untouched)
        self.assertEqual(out["commit"], HEAD)
        g4 = next(g for g in out["goals"] if g["id"] == "G4")
        self.assertEqual(g4["progress"], 30)

    def test_change_failure_rate_is_refused(self):
        with self.assertRaises(rsr.RefreshError):
            rsr.apply_updates(base_report(), {"change_failure_rate": rsr.measured(5.0, "x")}, HEAD, NOW)

    def test_failed_source_keeps_previous_value(self):
        base = base_report()
        old = next(m for m in base["metrics"] if m["id"] == "open_defects")
        out = rsr.apply_updates(base, {}, HEAD, NOW)
        self.assertEqual(next(m for m in out["metrics"] if m["id"] == "open_defects"), old)


class Render(unittest.TestCase):
    def test_three_copies_agree(self):
        base = base_report()
        updates = {"evidenced_claims": rsr.measured(31, "engineering/studies/evidence-index.json claim_count"),
                   "lead_time": rsr.lead_time(None)}
        out = rsr.apply_updates(base, updates, HEAD, NOW)
        md = rsr.render_markdown((ROOT / "reports/SELF-REPORT.md").read_text(encoding="utf-8"), out, "Test body.\n")
        canon = rsr.render_canon((ROOT / "PROJECT-CANON.md").read_text(encoding="utf-8"), out)
        self.assertIn(f"Generated {NOW} for commit `{HEAD}` on `main`.", md)
        self.assertIn("| evidenced_claims | outcome | 31 | MEASURED | 2026-12-16T03:00:00Z |", md)
        self.assertIn("Test body.", md)
        row = next(line for line in canon.split("\n") if line.startswith("| evidenced_claims |"))
        self.assertTrue(row.endswith(f"| 31 | {NOW} |"))
        lead = next(line for line in canon.split("\n") if line.startswith("| lead_time |"))
        self.assertIn("NOT_MEASURED (canon endpoint is the served reading page", lead)


if __name__ == "__main__":
    unittest.main()
