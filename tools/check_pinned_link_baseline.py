#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Compare a pinned_link_reachability.py report with the ruled baseline (KC-Brain ruling, service message 12578).

Usage: check_pinned_link_baseline.py REPORT.json BASELINE.json [REPO_DIR]

Warns on:
- NEW: a finding (off_main, absent or ambiguous) whose sha is not in the baseline;
- NEW-CITATION: a baseline sha now cited from a path the entry does not list;
- STATE: a baseline sha found in a different state than the entry says;
- STALE: a baseline entry not among the findings. Either its commit is on main now or no tracked
  file in REPO_DIR cites it any more. The note says which.

Refuses (exit 2) a malformed baseline: an entry needs a full 40-hex sha, state off_main|absent,
non-empty paths, a reason, a pr number, a 40-hex pr_merge_commit and ruled_by. Duplicate shas are refused.
Exit 0 when there is no warning, 1 when there is any, 2 on a malformed input.
"""
import json
import re
import subprocess
import sys

HEX40 = re.compile(r"[0-9a-f]{40}")
FIELDS = ("sha", "state", "paths", "reason", "pr", "pr_merge_commit", "ruled_by")


def baseline_errors(base):
    errs, seen = [], set()
    entries = base.get("entries") if isinstance(base, dict) else None
    if base.get("schema") != "PinnedLinkBaseline/v1" or not isinstance(entries, list):
        return ["baseline: schema must be PinnedLinkBaseline/v1 with an entries list"]
    for i, e in enumerate(entries):
        missing = [f for f in FIELDS if f not in e]
        if missing:
            errs.append(f"entry {i}: missing {missing}")
            continue
        if not (isinstance(e["sha"], str) and HEX40.fullmatch(e["sha"])):
            errs.append(f"entry {i}: sha must be 40 lowercase hex")
        if e["sha"] in seen:
            errs.append(f"entry {i}: duplicate sha {e['sha']}")
        seen.add(e["sha"])
        if e["state"] not in ("off_main", "absent"):
            errs.append(f"entry {i}: state must be off_main or absent")
        if not (isinstance(e["paths"], list) and e["paths"] and all(isinstance(p, str) and p for p in e["paths"])):
            errs.append(f"entry {i}: paths must be a non-empty list of strings")
        if not (isinstance(e["reason"], str) and e["reason"].strip()):
            errs.append(f"entry {i}: reason is empty")
        if not (isinstance(e["pr"], int) and e["pr"] > 0):
            errs.append(f"entry {i}: pr must be a positive integer")
        if not (isinstance(e["pr_merge_commit"], str) and HEX40.fullmatch(e["pr_merge_commit"])):
            errs.append(f"entry {i}: pr_merge_commit must be 40 lowercase hex")
        if not (isinstance(e["ruled_by"], str) and e["ruled_by"].strip()):
            errs.append(f"entry {i}: ruled_by is empty")
    return errs


def findings(report):
    out = {}
    for state in ("off_main", "absent", "ambiguous"):
        for rec in report.get(state, []):
            sha = rec.get("resolved_sha") or rec["sha"]
            out[sha] = (state, set(rec.get("files", [])))
    return out


def cited(repo_dir, slug, sha):
    """True when a tracked file at HEAD links to the commit (a bare sha, e.g. in the baseline, does not count)."""
    if repo_dir is None or not slug:
        return None
    pattern = r"https://github\.com/" + re.escape(slug) + r"/(blob|tree|commit)/" + sha
    r = subprocess.run(["git", "-C", repo_dir, "grep", "-I", "-q", "-E", pattern, "HEAD", "--"], capture_output=True)
    return r.returncode == 0


def compare(report, base, repo_dir=None):
    found, warnings = findings(report), []
    entries = {e["sha"]: e for e in base["entries"]}
    for sha, (state, files) in sorted(found.items()):
        e = entries.get(sha)
        if e is None:
            warnings.append(f"NEW {state} {sha} cited from {sorted(files)}")
            continue
        if state != e["state"]:
            warnings.append(f"STATE {sha}: found {state}, baseline says {e['state']}")
        extra = sorted(files - set(e["paths"]))
        if extra:
            warnings.append(f"NEW-CITATION {sha}: also cited from {extra}")
    for sha, e in sorted(entries.items()):
        if sha in found:
            continue
        c = cited(repo_dir, report.get("target_repo") or report.get("repo"), sha)
        why = "commit is on main now" if c else ("no tracked file cites it" if c is False else "not among the findings")
        warnings.append(f"STALE {sha} (pr #{e['pr']}): {why}; remove the entry")
    return warnings


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        report = json.load(open(argv[0]))
        base = json.load(open(argv[1]))
    except (OSError, ValueError) as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 2
    errs = baseline_errors(base)
    if errs:
        for e in errs:
            print(f"ERROR {e}")
        return 2
    warnings = compare(report, base, argv[2] if len(argv) == 3 else None)
    for w in warnings:
        print(w)
    print(f"baseline entries {len(base['entries'])}, findings {len(findings(report))}, warnings {len(warnings)}")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
