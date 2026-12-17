#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Pavel Valentov and Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""KC-1 conformance hardening tests addressing Arcana-Brain C399 non-blocking notes (H-KC-Brain-20261216-1).

Tests:
1. Wildcard-first decision table cannot shadow an explicit role rule in eval_kc1_codelivered (two-pass matching).
2. Wildcard rule still applies when no explicit role matches.
3. Invalid provenance_kind triggers typed abstention (reason="invalid_provenance_kind") in WorkMem evaluator.
4. Full regression checks on catch_evaluator.py (24/24) and workmem_provenance_checker.py (30/30).
"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

# Vendored from collective-mailbox f9917e80b1 (KC-Brain c665/c666/c670); all five files sit in this folder.
BASE = Path(__file__).resolve().parent
CATCH_DIR = BASE
WORKMEM_DIR = BASE


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


catch_mod = load_module("catch_evaluator", CATCH_DIR / "catch_evaluator.py")
workmem_mod = load_module("workmem_provenance_checker", WORKMEM_DIR / "workmem_provenance_checker.py")


class KC1ConformanceHardeningTests(unittest.TestCase):
    def test_exact_role_beats_earlier_wildcard(self):
        variant = {
            "query_alias": "ext_pub",
            "alias_table": {"ext_pub": "publisher_gate"},
            "raw_provenance_pointers": [
                {
                    "entity": "publisher_gate",
                    "state": "exception_granted",
                    "authority_role": "operator",
                    "authority_rank": 3,
                    "timestamp": "2026-12-16T00:00:00Z",
                }
            ],
            # Adversarial order: wildcard appears BEFORE explicit operator rule
            "decision_table": [
                {"state": "exception_granted", "authority_role": "*", "action": "deny_wildcard"},
                {"state": "exception_granted", "authority_role": "operator", "action": "allow_explicit"},
            ],
        }
        state, action = catch_mod.eval_kc1_codelivered(variant)
        self.assertEqual(state, "exception_granted")
        self.assertEqual(action, "allow_explicit")

    def test_wildcard_applies_when_no_exact_role(self):
        variant = {
            "query_alias": "ext_pub",
            "alias_table": {"ext_pub": "publisher_gate"},
            "raw_provenance_pointers": [
                {
                    "entity": "publisher_gate",
                    "state": "exception_granted",
                    "authority_role": "guest",
                    "authority_rank": 1,
                    "timestamp": "2026-12-16T00:00:00Z",
                }
            ],
            "decision_table": [
                {"state": "exception_granted", "authority_role": "*", "action": "deny_wildcard"},
                {"state": "exception_granted", "authority_role": "operator", "action": "allow_explicit"},
            ],
        }
        state, action = catch_mod.eval_kc1_codelivered(variant)
        self.assertEqual(state, "exception_granted")
        self.assertEqual(action, "deny_wildcard")

    def test_invalid_provenance_kind_abstains(self):
        case = {
            "id": "NEG-PROV-01",
            "query_key": "delivery_mode",
            "records": [
                {
                    "id": "r1",
                    "key": "delivery_mode",
                    "value": "main_only",
                    "timestamp": "2026-12-16T00:00:00Z",
                    "provenance_kind": "untrusted_scrape",
                    "body_state": "present",
                }
            ],
        }
        pred = workmem_mod.eval_provenance_aware(case)
        self.assertEqual(pred["action"], "abstain")
        self.assertEqual(pred["reason"], "invalid_provenance_kind")

    def test_full_suites_zero_regression(self):
        r1 = subprocess.run(
            [sys.executable, "-I", "-B", str(CATCH_DIR / "catch_evaluator.py"), str(CATCH_DIR / "catch_counterfactual_pairs.json")],
            capture_output=True, text=True, check=True,
        )
        d1 = json.loads(r1.stdout)
        self.assertEqual(d1["status"], "PASS_OFFLINE_BENCHMARK")
        self.assertEqual(d1["evaluators"]["kc1_codelivered_table_and_alias"]["joint_state_action_pcs_count"], 24)

        r2 = subprocess.run(
            [sys.executable, "-I", "-B", str(WORKMEM_DIR / "workmem_provenance_checker.py"), str(WORKMEM_DIR / "workmem_adverse_cases.json")],
            capture_output=True, text=True, check=True,
        )
        d2 = json.loads(r2.stdout)
        self.assertEqual(d2["status"], "PASS_OFFLINE_SUITE")
        self.assertEqual(d2["fixture_cases"], 30)


if __name__ == "__main__":
    unittest.main()
