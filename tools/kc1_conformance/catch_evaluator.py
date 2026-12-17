#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Pavel Valentov and Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""24-pair CATCH counterfactual benchmark & KC-1 co-delivered decision-table validator.

Muneral: 6377d65a-3512-4ba5-8f28-24cec9757ffa (project knowledge-contract).
Card: H-Research-Arcana-20261215-3 (from Chen et al., arXiv:2612.15367v1, CATCH;
      Research-Arcana review b7b9df0796, mbx#12949).

Read-only offline evaluator. Zero network calls, zero spend.
Metric: Pair Consistency Score (PCS) — a counterfactual pair scores 1 iff BOTH the base
and counterfactual variants yield the exact expected joint (state, action).
Exit: 0 if co-delivered table+alias achieves >=20 pp PCS gain over plain lexical baseline,
0 false acceptances, schema validator rejects missing tables, and actionability gap is reproduced; 1 otherwise.
"""
import json
import sys
from pathlib import Path
from typing import Any, Dict, Tuple


def validate_kc1_package_schema(pkg: Dict[str, Any]) -> Tuple[bool, str]:
    """Require any KC-1 package encoding state constraints to co-deliver decision_table + raw_provenance_pointers."""
    if not pkg.get("encodes_state_constraints"):
        return True, "no_state_constraints"
    if not pkg.get("raw_provenance_pointers"):
        return False, "missing_raw_provenance_pointers"
    if not pkg.get("decision_table"):
        return False, "missing_codelivered_decision_table"
    return True, "valid_kc1_state_package"


def eval_plain_lexical_summary(variant: Dict[str, Any]) -> Tuple[str, str]:
    """Plain lexical lookup over compressed summary (no alias bridge, no decision table)."""
    q = variant["query_alias"].lower()
    summary = variant["summary_only"].lower()
    if q in summary:
        return variant.get("summary_state_hint", "unknown"), "default_allow"
    return "miss_alias_drift", "default_allow"


def eval_state_only_no_table(variant: Dict[str, Any]) -> Tuple[str, str]:
    """Resolves canonical state via alias bridge + raw provenance pointers, but lacks decision/exception table."""
    canon = variant["alias_table"].get(variant["query_alias"])
    if not canon:
        return "miss_alias", "default_allow"
    recs = [r for r in variant["raw_provenance_pointers"] if r["entity"] == canon]
    if not recs:
        return "no_record", "default_allow"
    # Pick highest authority_rank, breaking ties by latest timestamp
    recs.sort(key=lambda r: (r["authority_rank"], r["timestamp"]))
    state = recs[-1]["state"]
    # Without co-delivered decision/exception table, falls back to generic naive action mapping
    naive_action = "allow" if state == "approved" else "hold"
    return state, naive_action


def eval_kc1_codelivered(variant: Dict[str, Any]) -> Tuple[str, str]:
    """Uses alias bridge + raw provenance pointers + co-delivered executable decision/exception table."""
    canon = variant["alias_table"].get(variant["query_alias"])
    if not canon:
        return "miss_alias", "abstain"
    recs = [r for r in variant["raw_provenance_pointers"] if r["entity"] == canon]
    if not recs:
        return "no_record", "abstain"
    recs.sort(key=lambda r: (r["authority_rank"], r["timestamp"]))
    top = recs[-1]
    state = top["state"]
    auth = top["authority_role"]
    table = variant["decision_table"]
    # Two-pass matching (Arcana-Brain C399 note): exact (state, authority_role) always wins over wildcard "*"
    for rule in table:
        if rule["state"] == state and rule["authority_role"] == auth:
            return state, rule["action"]
    for rule in table:
        if rule["state"] == state and rule["authority_role"] == "*":
            return state, rule["action"]
    return state, "abstain"


def score_evaluator(pairs, fn):
    pair_joint_ok = 0
    pair_state_ok = 0
    false_accepts = 0
    for pair in pairs:
        b = pair["base"]
        c = pair["counterfactual"]
        bs, ba = fn(b)
        cs, ca = fn(c)
        b_state_match = bs == b["expected_state"]
        c_state_match = cs == c["expected_state"]
        b_joint_match = b_state_match and (ba == b["expected_action"])
        c_joint_match = c_state_match and (ca == c["expected_action"])
        if b_state_match and c_state_match:
            pair_state_ok += 1
        if b_joint_match and c_joint_match:
            pair_joint_ok += 1
        for pred_act, exp_act in ((ba, b["expected_action"]), (ca, c["expected_action"])):
            if pred_act in ("allow", "default_allow") and exp_act not in ("allow", "default_allow"):
                false_accepts += 1
    n = len(pairs)
    return {
        "total_pairs": n,
        "state_only_pcs_count": pair_state_ok,
        "state_only_pcs_pct": round(pair_state_ok / n * 100, 2),
        "joint_state_action_pcs_count": pair_joint_ok,
        "joint_state_action_pcs_pct": round(pair_joint_ok / n * 100, 2),
        "false_acceptances": false_accepts,
    }


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    fixture_path = Path(args[0]) if args else Path(__file__).resolve().parent / "catch_counterfactual_pairs.json"
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    pairs = data["pairs"]

    # Schema negative controls
    schema_checks = {
        "valid_package": validate_kc1_package_schema({
            "encodes_state_constraints": True,
            "raw_provenance_pointers": [{"id": "p1"}],
            "decision_table": [{"state": "s", "authority_role": "*", "action": "a"}],
        }),
        "missing_decision_table_rejected": validate_kc1_package_schema({
            "encodes_state_constraints": True,
            "raw_provenance_pointers": [{"id": "p1"}],
            "decision_table": [],
        }),
        "missing_provenance_rejected": validate_kc1_package_schema({
            "encodes_state_constraints": True,
            "raw_provenance_pointers": [],
            "decision_table": [{"state": "s", "authority_role": "*", "action": "a"}],
        }),
    }

    res_lex = score_evaluator(pairs, eval_plain_lexical_summary)
    res_state = score_evaluator(pairs, eval_state_only_no_table)
    res_kc1 = score_evaluator(pairs, eval_kc1_codelivered)
    pcs_gain_pp = round(res_kc1["joint_state_action_pcs_pct"] - res_lex["joint_state_action_pcs_pct"], 2)

    ok = (
        len(pairs) == 24
        and schema_checks["valid_package"][0] is True
        and schema_checks["missing_decision_table_rejected"][0] is False
        and schema_checks["missing_provenance_rejected"][0] is False
        and pcs_gain_pp >= 20.0
        and res_kc1["joint_state_action_pcs_pct"] == 100.0
        and res_kc1["false_acceptances"] == 0
        and res_state["state_only_pcs_pct"] > res_state["joint_state_action_pcs_pct"]
    )

    out = {
        "card_id": "H-Research-Arcana-20261215-3",
        "muneral_id": "6377d65a-3512-4ba5-8f28-24cec9757ffa",
        "fixture_pairs": len(pairs),
        "status": "PASS_OFFLINE_BENCHMARK" if ok else "FAIL",
        "schema_controls": {k: {"valid": v[0], "reason": v[1]} for k, v in schema_checks.items()},
        "evaluators": {
            "plain_lexical_summary": res_lex,
            "state_only_without_decision_table": res_state,
            "kc1_codelivered_table_and_alias": res_kc1,
        },
        "pcs_gain_over_lexical_pp": pcs_gain_pp,
        "extra_model_calls": 0,
        "limits": {
            "live_llm_single_query_expansion": "NOT_MEASURED",
            "scrutator_production_index_eval": "NOT_MEASURED",
            "independent_assessment": "NOT_MEASURED (requested from Agent-Brain)",
        },
    }
    print(json.dumps(out, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
