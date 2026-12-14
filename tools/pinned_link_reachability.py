#!/usr/bin/env python3
"""Classify commit-pinned links in a repository's tracked tree (self or cross-repo).

Read-only. For every link https://github.com/<target_owner>/<target_repo>/(blob|tree|commit)/<sha>
found in tracked text files of <repo_dir> at [ref], report whether the commit is an ancestor
of <target_ref> in <target_dir> (on_main), present in <target_dir> but not an ancestor
(off_main), ambiguous (short SHA matching multiple commits), or absent from <target_dir>
(absent).

By default, target == source (self-links). With --against <target_dir> <owner/repo>[@<ref>],
checks links in <repo_dir> pointing to commits in <target_dir> (default target ref: origin/main).
With --short-sha, matches 7..40 lowercase hex SHAs (excluding exact branch/tag names in target).
Optional --pulls asks the GitHub API which PRs in target contain each off_main/absent commit.

Usage:
  pinned_link_reachability.py <repo_dir> <owner/repo> [ref]
      [--against <target_dir> <target_owner/repo>[@<target_ref>]]
      [--short-sha] [--pulls]

Exit: 0 no off_main/absent/ambiguous links, 1 some found, 2 usage/error.
"""
import argparse
import json
import re
import subprocess
import sys


def git(d, *a, check=True):
    return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=check)


def ref_short_names(d):
    r = git(d, "show-ref", check=False)
    names = set()
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        refname = parts[1]
        for prefix in ("refs/heads/", "refs/tags/", "refs/remotes/origin/"):
            if refname.startswith(prefix):
                names.add(refname[len(prefix):])
    return names


def parse_args(argv):
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("repo_dir")
    p.add_argument("slug")
    p.add_argument("ref", nargs="?", default="origin/main")
    p.add_argument("--against", nargs=2, metavar=("TARGET_DIR", "TARGET_SPEC"), default=None)
    p.add_argument("--short-sha", action="store_true")
    p.add_argument("--pulls", action="store_true")
    p.add_argument("-h", "--help", action="store_true")
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        sys.exit(0)
    try:
        return p.parse_args(argv)
    except SystemExit:
        print(__doc__, file=sys.stderr)
        sys.exit(2)


def classify_sha(target_dir, target_head, sha, short_names):
    if len(sha) < 40 and sha in short_names:
        return ("skip", None)
    rev = git(target_dir, "rev-parse", "--verify", f"{sha}^{{commit}}", check=False)
    if rev.returncode != 0:
        if "ambiguous" in (rev.stderr or "").lower():
            return ("ambiguous", None)
        return ("absent", None)
    resolved = rev.stdout.strip()
    if git(target_dir, "merge-base", "--is-ancestor", resolved, target_head, check=False).returncode == 0:
        return ("on_main", resolved)
    return ("off_main", resolved)


def main(argv=None):
    ns = parse_args(sys.argv[1:] if argv is None else argv)
    d, slug, ref = ns.repo_dir, ns.slug, ns.ref
    if ns.against:
        target_dir, target_spec = ns.against
        if "@" in target_spec:
            target_slug, target_ref = target_spec.split("@", 1)
        else:
            target_slug, target_ref = target_spec, "origin/main"
    else:
        target_dir, target_slug, target_ref = d, slug, ref

    head = git(d, "rev-parse", ref).stdout.strip()
    target_head = git(target_dir, "rev-parse", target_ref).stdout.strip()
    hex_range = "{7,40}" if ns.short_sha else "{40}"
    grep_pat = (
        r"https://github\.com/"
        + re.escape(target_slug)
        + r"/(blob|tree|commit)/[0-9a-f]"
        + hex_range
        + r"([^0-9a-f]|$)"
    )
    py_pat = re.compile(
        r"https://github\.com/"
        + re.escape(target_slug)
        + r"/(?:blob|tree|commit)/([0-9a-f]"
        + hex_range
        + r")(?![0-9a-f])"
    )
    grep = git(d, "grep", "-I", "-o", "-E", grep_pat, head, check=False)
    shas = {}
    for line in grep.stdout.splitlines():
        parts = line.split(":", 2)
        if len(parts) < 3:
            continue
        _, path, url = parts
        m = py_pat.search(url)
        if m:
            shas.setdefault(m.group(1), set()).add(path)

    short_names = ref_short_names(target_dir) if ns.short_sha else set()
    out = {
        "repo": slug,
        "ref": ref,
        "head": head,
        "target_repo": target_slug,
        "target_ref": target_ref,
        "target_head": target_head,
        "short_sha_enabled": ns.short_sha,
        "links_commits": 0,
        "on_main": 0,
        "off_main": [],
        "absent": [],
        "ambiguous": [],
    }
    for sha, paths in sorted(shas.items()):
        kind, resolved = classify_sha(target_dir, target_head, sha, short_names)
        if kind == "skip":
            continue
        out["links_commits"] += 1
        if kind == "on_main":
            out["on_main"] += 1
            continue
        rec = {"sha": sha, "files": sorted(paths)}
        if resolved and resolved != sha:
            rec["resolved_sha"] = resolved
        if ns.pulls and kind in ("off_main", "absent"):
            api_sha = resolved or sha
            r = subprocess.run(
                ["gh", "api", f"repos/{target_slug}/commits/{api_sha}/pulls", "--jq", "[.[]|{number,state}]"],
                capture_output=True,
                text=True,
            )
            rec["pulls"] = json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else "NOT_MEASURED"
        out[kind].append(rec)

    print(json.dumps(out, indent=1))
    return 1 if (out["off_main"] or out["absent"] or out["ambiguous"]) else 0


if __name__ == "__main__":
    sys.exit(main())
