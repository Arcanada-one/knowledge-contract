"""Run the preregistered deterministic scenarios; exit 1 on any mismatch."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import sys

from recovery_model import EffectState, Fault, Intent, Ledger, Permission, Profile, Recovery, SimulatedTarget


ROOT = Path(__file__).resolve().parent


def setup(profile=Profile.NON_IDEMPOTENT, **target_options):
    target = SimulatedTarget(profile=profile, **target_options)
    ledger, permission = Ledger(), Permission()
    owner = Recovery(ledger, target, permission)
    intent = Intent.create("request-1", target.target_id, "increment", {"amount": 1})
    rid = owner.create(intent, key="key-1" if profile == Profile.IDEMPOTENT else None,
                       scope=target.scope)
    return owner, target, permission, rid


def state(owner, rid):
    return owner.ledger.records[rid].state.value


def run_case(name):
    if name == "successful_run":
        o, t, p, rid = setup()
        o.dispatch(rid, 0)
        release, _ = o.redeliver(rid)
        return {"state": state(o, rid), "effects": len(t.effects), "release": release}
    if name == "pre_dispatch_safe_retry":
        o, t, p, rid = setup()
        o.dispatch(rid, 0, Fault.PRE_DISPATCH)
        initial = state(o, rid)
        o.dispatch(rid, 1)
        return {"initial": initial, "state": state(o, rid), "effects": len(t.effects), "attempts": o.ledger.records[rid].attempts}
    if name in {"lost_before_effect", "lost_after_effect"}:
        o, t, p, rid = setup()
        o.dispatch(rid, 0, Fault.LOST_BEFORE_EFFECT if name == "lost_before_effect" else Fault.LOST_AFTER_EFFECT)
        retry = o.dispatch(rid, 1)
        return {"state": state(o, rid), "effects": len(t.effects), "retry": retry}
    if name == "indistinguishable_histories":
        histories = []
        counts = []
        for fault in (Fault.LOST_BEFORE_EFFECT, Fault.LOST_AFTER_EFFECT):
            o, t, p, rid = setup()
            o.dispatch(rid, 0, fault)
            histories.append(o.observer_evidence(rid))
            counts.append(len(t.effects))
        return {"observer_evidence_equal": histories[0] == histories[1], "effect_counts": counts}
    if name == "naive_unsafe_replay":
        # Deliberately bypass the recovery owner to exhibit the unsafe baseline.
        o, t, p, rid = setup()
        o.dispatch(rid, 0, Fault.LOST_AFTER_EFFECT)
        t.execute(o.ledger.records[rid].intent, None, None, 1, 2, Fault.NONE)
        return {"effects": len(t.effects), "duplicate_effect_demonstrated": len(t.effects) == 2}
    if name in {"same_key_dedup", "changed_intent_refused", "changed_scope_refused", "expired_key_refused"}:
        o, t, p, rid = setup(Profile.IDEMPOTENT, scope="tenant-A/increment", retention=10)
        o.dispatch(rid, 0, Fault.LOST_AFTER_EFFECT)
        if name == "changed_intent_refused":
            changed = Intent.create(rid, t.target_id, "increment", {"amount": 2})
            retry = o.dispatch(rid, 1, intent=changed)
        elif name == "changed_scope_refused":
            retry = o.dispatch(rid, 1, scope="tenant-B/increment")
        else:
            retry = o.dispatch(rid, 10 if name == "expired_key_refused" else 1)
        result = {"state": state(o, rid), "effects": len(t.effects)}
        result["attempts" if name == "same_key_dedup" else "retry"] = o.ledger.records[rid].attempts if name == "same_key_dedup" else retry
        return result
    if name in {"lookup_positive", "weak_negative_no_retry", "definitive_negative_retry", "non_authoritative_lookup"}:
        o, t, p, rid = setup(Profile.RECONCILABLE,
                             definitive_negative=name == "definitive_negative_retry",
                             authoritative=name != "non_authoritative_lookup")
        o.dispatch(rid, 0, Fault.LOST_AFTER_EFFECT if name == "lookup_positive" else Fault.LOST_BEFORE_EFFECT)
        lookup = o.reconcile(rid)
        if name == "definitive_negative_retry":
            intermediate = state(o, rid)
            o.dispatch(rid, 1)
            return {"intermediate": intermediate, "state": state(o, rid), "effects": len(t.effects), "attempts": o.ledger.records[rid].attempts}
        result = {"state": state(o, rid), "effects": len(t.effects), "lookup": lookup}
        if name == "weak_negative_no_retry":
            result["retry"] = o.dispatch(rid, 1)
        return result
    if name == "result_redelivery":
        o, t, p, rid = setup()
        o.dispatch(rid, 0)
        first = o.redeliver(rid)[1]
        second = o.redeliver(rid)[1]
        r = o.ledger.records[rid]
        return {"state": state(o, rid), "effects": len(t.effects), "attempts": r.attempts, "releases": r.releases, "same_result": first == second}
    if name == "revoked_before_dispatch":
        o, t, p, rid = setup()
        p.effect_allowed = False
        dispatch = o.dispatch(rid, 0)
        return {"state": state(o, rid), "effects": len(t.effects), "dispatch": dispatch}
    if name == "revoked_before_release":
        o, t, p, rid = setup()
        o.dispatch(rid, 0)
        p.release_allowed = False
        release, result = o.redeliver(rid)
        return {"state": state(o, rid), "effects": len(t.effects), "release": release, "result_exposed": result is not None}
    if name == "partial_multistep_no_full_replay":
        o, t, p, first = setup()
        second = o.create(Intent.create("request-2", t.target_id, "increment", {"amount": 2}))
        o.dispatch(first, 0)
        o.dispatch(second, 1, Fault.LOST_AFTER_EFFECT)
        first_replay, second_replay = o.dispatch(first, 2), o.dispatch(second, 2)
        return {"step1": state(o, first), "step2": state(o, second), "effects": len(t.effects), "step1_replay": first_replay, "step2_replay": second_replay}
    if name == "composed_restart_reconcile_revoke_resume":
        # Two ordered effects, response loss, process restart, authoritative
        # closure, fresh effect permission, and independent release permission.
        o, t, p, first = setup(Profile.RECONCILABLE, definitive_negative=True)
        second = o.create(Intent.create("request-2", t.target_id, "increment", {"amount": 2}))
        o.dispatch(first, 0)
        o.dispatch(second, 1, Fault.LOST_BEFORE_EFFECT)
        o = Recovery(Ledger.restore(o.ledger.snapshot()), t, p)
        preserved = state(o, second) == "dispatched-unknown"
        lookup = o.reconcile(second)
        p.effect_allowed = False
        blocked = o.dispatch(second, 2)
        p.effect_allowed = True
        o.dispatch(second, 3)
        p.release_allowed = False
        withheld = o.redeliver(second)[0]
        p.release_allowed = True
        release = o.redeliver(second)[0]
        return {"step1": state(o, first), "step2": state(o, second), "effects": len(t.effects), "attempts": [o.ledger.records[first].attempts, o.ledger.records[second].attempts], "lookup": lookup, "blocked_retry": blocked, "withheld": withheld, "release": release, "restart_preserved_unknown": preserved}
    if name == "commit_failure_blocks_effect":
        o, t, p, rid = setup()
        durable_snapshot = o.ledger.snapshot()
        def fail_commit(snapshot):
            raise OSError("injected durable commit failure")
        o.ledger.durable_commit = fail_commit
        exception = None
        try:
            o.dispatch(rid, 0)
        except OSError as exc:
            exception = type(exc).__name__
        restored = Recovery(Ledger.restore(durable_snapshot), t, p)
        return {"effects": len(t.effects), "state_after_restore": state(restored, rid), "exception": exception}
    raise ValueError(f"unknown scenario: {name}")


def main():
    plan = json.loads((ROOT / "scenarios.json").read_text())
    results = []
    for scenario in plan["scenarios"]:
        try:
            observed = run_case(scenario["id"])
            passed = observed == scenario["expected"]
            entry = {**scenario, "observed": observed, "passed": passed}
        except Exception as exc:
            entry = {**scenario, "observed": None, "passed": False,
                     "error": f"{type(exc).__name__}: {exc}"}
        results.append(entry)
    output = {
        "schema": 1,
        "experiment_type": "deterministic reference-model fault injection",
        "python": platform.python_version(),
        "scenario_count": len(results),
        "matching_scenarios": sum(r["passed"] for r in results),
        "statistical_trials": None,
        "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in ("recovery_model.py", "run_experiments.py", "scenarios.json")},
        "results": results,
    }
    (ROOT / "model-results.json").write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"scenario_count": output["scenario_count"], "matching_scenarios": output["matching_scenarios"], "output": "model-results.json"}, sort_keys=True))
    for result in results:
        if not result["passed"]:
            print(json.dumps(result, sort_keys=True))
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
