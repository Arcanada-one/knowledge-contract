#!/usr/bin/env python3
"""Refresh the ProjectSelfReport/v1 of this repository in place, keeping every other field.

Writes three copies of the same values, so they cannot drift:
  reports/self-report.json   (machine-readable, the report of record)
  reports/SELF-REPORT.md     (header line, metrics table, goals table, NOT_MEASURED list, "What changed")
  PROJECT-CANON.md           (section 5.1 columns "latest value" and "measured at")

Only metrics whose canon definition this tool implements are refreshed:
  evidenced_claims, catalogue_documents   read from files at HEAD
  tests_on_main                           push workflows on the HEAD commit (canon: "all push workflows on the main head")
  time_to_restore                         red push run on main -> next green run of the same workflow, minutes
  open_defects, dependency_alerts         GitHub API
  lead_time                               from --lead-time-json: collector v2 gives the served-leg median over
                                          forward repins; a v1 file (commit-to-site-commit only) stays NOT_MEASURED
change_failure_rate is never written here: the canon defines it as main pushes followed by a revert or fix commit
within 24 h, which no collector implements yet. Every other metric, goal, incident, link and the autonomy block is
copied unchanged; the tool refuses to write if any of them would change.

A failed GitHub call keeps the previous value of that metric (with its old measured_at) instead of erasing it.

Usage (repository root):
  python3 tools/refresh_self_report.py --changed changed.md [--runs-json runs.json] [--lead-time-json lt.json] --write
Without --write it prints the refreshed JSON and touches nothing.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

REPO = "Arcanada-one/knowledge-contract"
RED = {"failure", "timed_out", "startup_failure"}
REFRESHED = (
    "evidenced_claims", "catalogue_documents", "tests_on_main", "time_to_restore",
    "open_defects", "dependency_alerts", "lead_time",
)
METRIC_FIELDS_SET = ("value", "verdict", "measured_at", "reason", "source")


class RefreshError(Exception):
    pass


def parse_ts(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def measured(value: Any, source: str) -> Dict[str, Any]:
    return {"value": value, "verdict": "MEASURED", "source": source}


def not_measured(reason: str) -> Dict[str, Any]:
    return {"value": None, "verdict": "NOT_MEASURED", "reason": reason}


def tests_on_main(runs: List[Dict[str, Any]], head: str) -> Dict[str, Any]:
    push = [r for r in runs if r.get("event") == "push"]
    expected = sorted({r.get("workflowName", "") for r in push})
    if not expected:
        return not_measured("no push workflow runs on main in the queried window")
    on_head = {}
    for r in push:
        if r.get("headSha") == head:
            name = r.get("workflowName", "")
            if name not in on_head or r.get("createdAt", "") > on_head[name].get("createdAt", ""):
                on_head[name] = r
    missing = [w for w in expected if w not in on_head]
    pending = [w for w, r in on_head.items() if r.get("status") != "completed"]
    if missing or pending:
        return not_measured(
            f"HEAD {head[:8]}: push workflows not finished (missing {missing or 'none'}, running {pending or 'none'})"
        )
    failed = sorted(w for w, r in on_head.items() if r.get("conclusion") != "success")
    rec = measured(0 if failed else 1, "GitHub Actions push runs on the main head: " + ", ".join(expected))
    if failed:
        rec["reason"] = f"not green on HEAD {head[:8]}: {', '.join(failed)}"
    return rec


def time_to_restore(runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    push = [r for r in runs if r.get("event") == "push" and r.get("status") == "completed"]
    by_wf: Dict[str, List[Dict[str, Any]]] = {}
    for r in push:
        by_wf.setdefault(r.get("workflowName", ""), []).append(r)
    minutes: List[float] = []
    for wf_runs in by_wf.values():
        wf_runs.sort(key=lambda r: r.get("createdAt", ""))
        red_at: Optional[dt.datetime] = None
        for r in wf_runs:
            conclusion = r.get("conclusion")
            if conclusion in RED and red_at is None:
                red_at = parse_ts(r["updatedAt"])
            elif conclusion == "success" and red_at is not None:
                minutes.append((parse_ts(r["updatedAt"]) - red_at).total_seconds() / 60.0)
                red_at = None
    window = f"{len(push)} completed push runs on main"
    if not minutes:
        return not_measured(f"no red-to-green recovery in the last {window} (nothing to restore)")
    rec = measured(round(sum(minutes) / len(minutes), 1), "GitHub Actions push runs on main")
    rec["reason"] = f"mean of {len(minutes)} red-to-green recoveries in the last {window}"
    return rec


def lead_time_v2(lead_json: Dict[str, Any]) -> Dict[str, Any]:
    """Served-leg median over forward repins (KC-SWE assessment of H-KC-Brain-20261216-2).

    A forward repin is a pin-changing site commit whose newest source commit is newer than every source commit
    pinned before it. Other rows are first citations of an older source by a new page, not a handoff delay.
    Rows without a successful Deploy run stay out of the median (published outside Actions, not slow).
    """
    rows = sorted((lead_json.get("kc_source_to_served_deploy") or {}).get("handoffs") or [],
                  key=lambda r: parse_ts(r["site_committed_at"]))
    forward, first_citation, newest = [], 0, None
    for r in rows:
        kc_at = parse_ts(r["kc_committed_at"])
        if newest is None or kc_at > newest:
            forward.append(r)
            newest = kc_at
        else:
            first_citation += 1
    served = sorted(r["commit_to_deploy_hours"] for r in forward if r.get("commit_to_deploy_hours") is not None)
    collected = lead_json.get("collected_at", "NOT_MEASURED")
    if not served:
        return not_measured(f"no forward repin has a successful Deploy run (collector v2, collected {collected})")
    mid = len(served) // 2
    median = served[mid] if len(served) % 2 else (served[mid - 1] + served[mid]) / 2.0
    rec = measured(round(median, 2), "lead_time collector v2: source commit on main to contract-place-site Deploy run")
    rec["reason"] = (f"median served lead time, n={len(served)} of {len(forward)} forward repins with a Deploy run; "
                     f"{first_citation} first-citation rows excluded; collected {collected}")
    return rec


def lead_time(lead_json: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    base = "canon endpoint is the served reading page; the site deploy leg has no collector"
    if not lead_json:
        return not_measured(base)
    if lead_json.get("schema") == "kc-lead-time-collector/v2":
        return lead_time_v2(lead_json)
    series = lead_json.get("kc_source_to_site_pin") or {}
    median = series.get("median_lead_time_hours")
    n = series.get("sample_size")
    if median is None:
        return not_measured(base)
    return not_measured(
        f"{base}; commit-to-site-commit only: median {median} h over the latest {n} pinned source SHAs "
        f"(KC-Brain collector H-KC-Brain-20261215-5, collected {lead_json.get('collected_at', 'NOT_MEASURED')})"
    )


def apply_updates(base: Dict[str, Any], updates: Dict[str, Dict[str, Any]], head: str, now: str) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    out["generated_at"] = now
    out["commit"] = head
    for metric in out["metrics"]:
        upd = updates.get(metric["id"])
        if upd is None:
            continue
        if metric["id"] not in REFRESHED:
            raise RefreshError(f"refusing to refresh {metric['id']}: no collector implements its canon definition")
        metric["value"] = upd["value"]
        metric["verdict"] = upd["verdict"]
        metric["measured_at"] = now if upd["verdict"] == "MEASURED" else None
        if "source" in upd:
            metric["source"] = upd["source"]
        if upd.get("reason"):
            metric["reason"] = upd["reason"]
        else:
            metric.pop("reason", None)
    values = {m["id"]: m for m in out["metrics"]}
    for goal in out["goals"]:
        m = values.get(goal.get("metric"))
        if not m or m["id"] not in updates:
            continue
        if m["id"] == "tests_on_main":
            goal["progress"] = "NOT_MEASURED" if m["verdict"] != "MEASURED" else (
                f"{'pass' if m['value'] == 1 else 'fail'} at {head[:8]}")
        else:
            goal["progress"] = m["value"] if m["verdict"] == "MEASURED" else "NOT_MEASURED"
    out["not_measured"] = [f"{m['id']}: {m['reason']}" for m in out["metrics"] if m["verdict"] == "NOT_MEASURED"]
    check_preserved(base, out)
    return out


def check_preserved(base: Dict[str, Any], out: Dict[str, Any]) -> None:
    for key in base:
        if key in ("generated_at", "commit", "metrics", "goals", "not_measured"):
            continue
        if out.get(key) != base[key]:
            raise RefreshError(f"top-level {key!r} changed")
    if set(out) != set(base):
        raise RefreshError(f"top-level keys changed: {sorted(set(base) ^ set(out))}")
    if [m["id"] for m in out["metrics"]] != [m["id"] for m in base["metrics"]]:
        raise RefreshError("metric ids or order changed")
    for old, new in zip(base["metrics"], out["metrics"]):
        for field in set(old) | set(new):
            if field in METRIC_FIELDS_SET and old["id"] in REFRESHED:
                continue
            if old.get(field) != new.get(field):
                raise RefreshError(f"metric {old['id']} field {field!r} changed")
    if len(out["goals"]) != len(base["goals"]):
        raise RefreshError("goal count changed")
    for old, new in zip(base["goals"], out["goals"]):
        if {k: v for k, v in old.items() if k != "progress"} != {k: v for k, v in new.items() if k != "progress"}:
            raise RefreshError(f"goal {old.get('id')} changed outside progress")


def cell(value: Any) -> str:
    return "—" if value is None else str(value)


def render_markdown(md: str, report: Dict[str, Any], changed: str) -> str:
    md, n = re.subn(
        r"Generated \S+ for commit `[0-9a-f]{40}` on `main`\.",
        f"Generated {report['generated_at']} for commit `{report['commit']}` on `main`.", md, count=1)
    if n != 1:
        raise RefreshError("SELF-REPORT.md header line not found")

    def replace_section(text: str, title: str, body: str) -> str:
        pattern = re.compile(rf"(^## {re.escape(title)}\n\n)(.*?)(?=^## |\Z)", re.M | re.S)
        new, count = pattern.subn(lambda m: m.group(1) + body.rstrip("\n") + "\n\n", text, count=1)
        if count != 1:
            raise RefreshError(f"SELF-REPORT.md section {title!r} not found")
        return new

    rows = ["| metric | group | value | verdict | measured at | source |", "| --- | --- | --- | --- | --- | --- |"]
    for m in report["metrics"]:
        rows.append(f"| {m['id']} | {m['group']} | {cell(m['value'])} | {m['verdict']} | "
                    f"{cell(m.get('measured_at'))} | {m['source']} |")
    goals = ["| Id | Target | Progress |", "| --- | --- | --- |"]
    for g in report["goals"]:
        goals.append(f"| {g['id']} | {g['target']} | {g['progress']} |")
    md = replace_section(md, "What changed since the last report", changed)
    md = replace_section(md, "Metrics", "\n".join(rows))
    md = replace_section(md, "Goals", "\n".join(goals))
    md = replace_section(md, "NOT_MEASURED", "\n".join(f"- {line}" for line in report["not_measured"]))
    return md.rstrip("\n") + "\n"


def render_canon(canon: str, report: Dict[str, Any]) -> str:
    lines = canon.split("\n")
    ids = {m["id"]: m for m in report["metrics"]}
    seen = set()
    for i, line in enumerate(lines):
        cells = line.split(" | ")
        if not line.startswith("| ") or len(cells) != 9:
            continue
        mid = cells[0][2:].strip()
        if mid not in ids or mid in seen:
            continue
        m = ids[mid]
        seen.add(mid)
        if m["verdict"] == "MEASURED":
            latest, when = cell(m["value"]), m["measured_at"]
        elif m["verdict"] == "N/A":
            continue
        else:
            latest, when = f"NOT_MEASURED ({m['reason']})", "—"
        cells[7], cells[8] = latest, f"{when} |"
        lines[i] = " | ".join(cells)
    missing = [mid for mid, m in ids.items() if m["verdict"] != "N/A" and mid not in seen]
    if missing:
        raise RefreshError(f"PROJECT-CANON.md 5.1 rows not found: {missing}")
    return "\n".join(lines)


def gh_json(args: List[str]) -> Optional[Any]:
    proc = subprocess.run(["gh", *args], capture_output=True, text=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return None


def collect(root: Path, runs: Optional[List[Dict[str, Any]]], lead_json: Optional[Dict[str, Any]],
            gh: Callable[[List[str]], Optional[Any]]) -> Dict[str, Dict[str, Any]]:
    updates: Dict[str, Dict[str, Any]] = {}
    claims = json.loads((root / "engineering/studies/evidence-index.json").read_text(encoding="utf-8")).get("claim_count")
    if isinstance(claims, int):
        updates["evidenced_claims"] = measured(claims, "engineering/studies/evidence-index.json claim_count")
    docs = json.loads((root / "publication-catalog.json").read_text(encoding="utf-8")).get("documents")
    if isinstance(docs, list):
        updates["catalogue_documents"] = measured(len(docs), "publication-catalog.json documents")
    if runs is None:
        runs = gh(["run", "list", "--repo", REPO, "--branch", "main", "--limit", "100", "--json",
                   "databaseId,workflowName,headSha,status,conclusion,createdAt,updatedAt,event"])
    if isinstance(runs, list):
        head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
        updates["tests_on_main"] = tests_on_main(runs, head)
        updates["time_to_restore"] = time_to_restore(runs)
    issues = gh(["api", f"repos/{REPO}/issues?state=open&per_page=100"])
    if isinstance(issues, list):
        updates["open_defects"] = measured(sum(1 for i in issues if "pull_request" not in i),
                                           "GitHub issues API, pull requests excluded")
    alerts = gh(["api", f"repos/{REPO}/dependabot/alerts?state=open&per_page=100"])
    if isinstance(alerts, list):
        updates["dependency_alerts"] = measured(len(alerts), "GitHub Dependabot API")
    updates["lead_time"] = lead_time(lead_json)
    kept = [m for m in REFRESHED if m not in updates]
    if kept:
        print(f"kept previous values (source unavailable): {', '.join(kept)}", file=sys.stderr)
    return updates


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--root", default=".")
    p.add_argument("--runs-json")
    p.add_argument("--lead-time-json")
    p.add_argument("--changed", help="Markdown body for 'What changed since the last report'")
    p.add_argument("--write", action="store_true")
    ns = p.parse_args(argv)
    root = Path(ns.root)
    report_path = root / "reports/self-report.json"
    base = json.loads(report_path.read_text(encoding="utf-8"))
    runs = json.loads(Path(ns.runs_json).read_text(encoding="utf-8")) if ns.runs_json else None
    lead_json = json.loads(Path(ns.lead_time_json).read_text(encoding="utf-8")) if ns.lead_time_json else None
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        report = apply_updates(base, collect(root, runs, lead_json, gh_json), head, now)
        if not ns.write:
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0
        if not ns.changed:
            raise RefreshError("--write needs --changed")
        changed = Path(ns.changed).read_text(encoding="utf-8")
        md_path, canon_path = root / "reports/SELF-REPORT.md", root / "PROJECT-CANON.md"
        md = render_markdown(md_path.read_text(encoding="utf-8"), report, changed)
        canon = render_canon(canon_path.read_text(encoding="utf-8"), report)
    except RefreshError as exc:
        print(f"refresh_self_report: {exc}", file=sys.stderr)
        return 1
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(md, encoding="utf-8")
    canon_path.write_text(canon, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
