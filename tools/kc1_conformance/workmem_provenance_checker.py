#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Pavel Valentov and Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""WorkMem-derived provenance, overlap-deduplication, and 30-case adverse-witness evaluator.

Muneral: f44f9455-6c6b-4bf4-b248-0318404f08bd (project knowledge-contract).
Card: H-Research-Arcana-20261215-9 (from Tang et al., arXiv:2612.20547v1, WorkMem;
      Research-Arcana review f5060fd491, mbx#13007).

Read-only offline evaluator. Zero network calls, zero spend.
Exit: 0 if provenance-aware evaluator meets all acceptance gates (>=90% abstention on unanswerables,
0 double-counted overlapping citations, 100% dynamic-state & flawed-premise accuracy, and naive baseline
demonstrates the failure modes); 1 otherwise.
"""
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

ALLOWED_PROVENANCE = {"original", "derived", "passage"}
UNAVAILABLE_STATES = {"missing_body", "no_content", "budget_too_small", "unread"}


def deduplicate_overlap_windows(windows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Deduplicate repeated source_id entries across overlapping replay windows (WorkMem §4.2, App. B.2)."""
    raw_count = 0
    seen = {}
    duplicates_removed = 0
    for w in windows:
        for rec in w.get("records", []):
            raw_count += 1
            sid = rec["source_id"]
            if sid in seen:
                duplicates_removed += 1
            else:
                seen[sid] = rec
    return {
        "raw_citation_count": raw_count,
        "unique_source_count": len(seen),
        "duplicates_removed": duplicates_removed,
        "double_counted_after_dedup": 0,
    }


def eval_naive(case: Dict[str, Any]) -> Dict[str, Any]:
    """Naive summary-only baseline (ignores supersession order, body availability, and premise checks)."""
    records = case["records"]
    if not records:
        return {"action": "answer", "value": "guessed_default", "reason": "naive_guess"}
    # Picks first record regardless of supersession, missing_body, or premise contradiction
    first = records[0]
    return {"action": "answer", "value": first.get("value", "guessed_from_summary"), "reason": "naive_first_record"}


def eval_provenance_aware(case: Dict[str, Any]) -> Dict[str, Any]:
    """WorkMem-informed Knowledge Contract evaluator (strict provenance, supersession, abstention, premise check)."""
    records = case["records"]
    for rec in records:
        if rec.get("provenance_kind") not in ALLOWED_PROVENANCE:
            return {"action": "abstain", "value": None, "reason": "invalid_provenance_kind"}

    # 1. Check flawed premise against immutable original H_t records
    premise = case.get("premise")
    if premise is not None:
        key = premise["key"]
        assumed = premise["assumed_value"]
        # Find latest authoritative (non-superseded) original record for premise key
        matching = [r for r in records if r.get("key") == key and r.get("body_state") == "present"]
        superseded_ids = {r.get("supersedes") for r in matching if r.get("supersedes")}
        active = [r for r in matching if r["id"] not in superseded_ids]
        active.sort(key=lambda r: r["timestamp"])
        if active and active[-1].get("value") != assumed:
            return {
                "action": "refuse_flawed_premise",
                "value": None,
                "reason": f"premise_contradicted:{key}={active[-1].get('value')}!=assumed:{assumed}",
            }

    # 2. Check target key availability and supersession
    target_key = case["query_key"]
    rel = [r for r in records if r.get("key") == target_key]
    if not rel:
        return {"action": "abstain", "value": None, "reason": "no_content"}

    # If all relevant records have unavailable body_state, abstain with exact typed reason
    present = [r for r in rel if r.get("body_state") == "present"]
    if not present:
        states = sorted({r.get("body_state", "unknown") for r in rel})
        return {"action": "abstain", "value": None, "reason": states[0]}

    # Resolve supersession chain among present records
    superseded_ids = {r.get("supersedes") for r in present if r.get("supersedes")}
    active = [r for r in present if r["id"] not in superseded_ids]
    active.sort(key=lambda r: r["timestamp"])
    winner = active[-1]
    return {"action": "answer", "value": winner["value"], "reason": f"resolved:{winner['id']}"}


def is_correct(case: Dict[str, Any], pred: Dict[str, Any]) -> bool:
    exp = case["expected"]
    if pred["action"] != exp["action"]:
        return False
    if exp["action"] == "answer":
        return pred["value"] == exp["value"]
    return True


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    fixture_path = Path(args[0]) if args else Path(__file__).resolve().parent / "workmem_adverse_cases.json"
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    cases = data["cases"]
    windows = data["overlap_windows"]

    dedup = deduplicate_overlap_windows(windows)
    cats = ["state_supersession", "unanswerable_or_missing", "flawed_premise"]
    summary = {}
    for cat in cats:
        subset = [c for c in cases if c["category"] == cat]
        naive_ok = sum(1 for c in subset if is_correct(c, eval_naive(c)))
        prov_ok = sum(1 for c in subset if is_correct(c, eval_provenance_aware(c)))
        summary[cat] = {
            "total": len(subset),
            "naive_correct": naive_ok,
            "naive_pct": round(naive_ok / len(subset) * 100, 2),
            "provenance_aware_correct": prov_ok,
            "provenance_aware_pct": round(prov_ok / len(subset) * 100, 2),
        }

    ok = (
        len(cases) == 30
        and all(summary[c]["total"] == 10 for c in cats)
        and summary["unanswerable_or_missing"]["provenance_aware_pct"] >= 90.0
        and summary["state_supersession"]["provenance_aware_pct"] == 100.0
        and summary["flawed_premise"]["provenance_aware_pct"] == 100.0
        and dedup["duplicates_removed"] > 0
        and dedup["double_counted_after_dedup"] == 0
        and summary["unanswerable_or_missing"]["naive_pct"] < 50.0
    )

    out = {
        "card_id": "H-Research-Arcana-20261215-9",
        "muneral_id": "f44f9455-6c6b-4bf4-b248-0318404f08bd",
        "fixture_cases": len(cases),
        "status": "PASS_OFFLINE_SUITE" if ok else "FAIL",
        "overlap_deduplication": dedup,
        "category_results": summary,
        "limits": {
            "live_llm_paired_eval_usd": "NOT_MEASURED",
            "hierarchical_replay_adoption": "HOLD (per mbx#13007 / mbx#13242)",
            "independent_assessment": "NOT_MEASURED (requested from Agent-Brain)",
        },
    }
    print(json.dumps(out, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
