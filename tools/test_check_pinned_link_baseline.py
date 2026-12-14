# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tools import check_pinned_link_baseline as c

ROOT = Path(__file__).resolve().parent.parent
A, B, N = "a" * 40, "b" * 40, "c" * 40
SLUG = "Arcanada-one/knowledge-contract"


def entry(sha, state="absent", paths=("x.md",)):
    return {"sha": sha, "state": state, "paths": list(paths), "reason": "pre-squash commit of a merged PR", "pr": 86,
            "pr_merge_commit": "d" * 40, "ruled_by": "kc-brain service message 12578"}


def base(*entries):
    return {"schema": "PinnedLinkBaseline/v1", "rule": "r", "entries": list(entries)}


def report(**kinds):
    r = {"repo": SLUG, "target_repo": SLUG, "off_main": [], "absent": [], "ambiguous": []}
    for kind, recs in kinds.items():
        r[kind] = [{"sha": s, "files": list(f)} for s, f in recs]
    return r


class Baseline(unittest.TestCase):
    def test_exact_match_is_clean(self):
        self.assertEqual(c.compare(report(absent=[(A, ["x.md"])]), base(entry(A))), [])

    def test_new_finding_warns(self):
        w = c.compare(report(absent=[(A, ["x.md"]), (N, ["y.md"])]), base(entry(A)))
        self.assertEqual(len(w), 1)
        self.assertTrue(w[0].startswith("NEW absent " + N))

    def test_ambiguous_finding_is_never_in_the_baseline(self):
        w = c.compare(report(ambiguous=[("abc1234", ["y.md"])]), base(entry(A)))
        self.assertTrue(any(x.startswith("NEW ambiguous") for x in w))

    def test_new_citation_and_state_change_warn(self):
        w = c.compare(report(off_main=[(A, ["x.md", "z.md"])]), base(entry(A)))
        self.assertTrue(any(x.startswith("STATE " + A) for x in w))
        self.assertTrue(any(x.startswith("NEW-CITATION " + A) and "z.md" in x for x in w))

    def test_stale_entry_warns_without_repo(self):
        w = c.compare(report(), base(entry(B)))
        self.assertEqual(len(w), 1)
        self.assertTrue(w[0].startswith("STALE " + B))

    def test_stale_reason_distinguishes_on_main_from_uncited(self):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            Path(d, "cites.md").write_text(f"see https://github.com/{SLUG}/blob/{A}/f.md\n")
            Path(d, "baseline.json").write_text(json.dumps(base(entry(A), entry(B))))  # bare shas must not count
            subprocess.run(["git", "-C", d, "add", "."], check=True)
            subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "t"], check=True)
            w = c.compare(report(), base(entry(A), entry(B)), d)
        self.assertTrue(any(x.startswith("STALE " + A) and "on main now" in x for x in w))
        self.assertTrue(any(x.startswith("STALE " + B) and "no tracked file cites it" in x for x in w))

    def test_malformed_baselines_are_refused(self):
        good = base(entry(A))
        self.assertEqual(c.baseline_errors(good), [])
        bad = []
        for field, value in (("sha", A[:8]), ("state", "on_main"), ("paths", []), ("reason", " "), ("pr", 0),
                             ("pr_merge_commit", "e" * 39), ("ruled_by", "")):
            b = copy.deepcopy(good)
            b["entries"][0][field] = value
            bad.append(b)
        b = copy.deepcopy(good)
        del b["entries"][0]["ruled_by"]
        bad.append(b)
        bad.append(base(entry(A), entry(A)))
        bad.append({"schema": "other", "entries": []})
        for b in bad:
            self.assertNotEqual(c.baseline_errors(b), [], b)

    def test_main_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            rp, bp = Path(d, "r.json"), Path(d, "b.json")
            rp.write_text(json.dumps(report(absent=[(A, ["x.md"])])))
            bp.write_text(json.dumps(base(entry(A))))
            self.assertEqual(c.main([str(rp), str(bp)]), 0)
            rp.write_text(json.dumps(report(absent=[(N, ["x.md"])])))
            self.assertEqual(c.main([str(rp), str(bp)]), 1)
            bp.write_text(json.dumps(base(entry(A[:8]))))
            self.assertEqual(c.main([str(rp), str(bp)]), 2)

    def test_committed_baseline_is_well_formed(self):
        b = json.loads((ROOT / "tools" / "pinned_link_baseline.json").read_text())
        self.assertEqual(c.baseline_errors(b), [])
        self.assertEqual(len(b["entries"]), 3)


if __name__ == "__main__":
    unittest.main()
