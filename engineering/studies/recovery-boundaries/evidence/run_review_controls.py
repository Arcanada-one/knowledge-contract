"""Post-initial-run review controls, separate from the preregistered 20 cases."""
import hashlib
import json
from pathlib import Path
import platform
import sys

sys.dont_write_bytecode = True
from recovery_model import Fault, Intent, Ledger, Permission, Profile, Recovery, Result, SimulatedTarget

ROOT = Path(__file__).resolve().parent


class CountingTarget(SimulatedTarget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.lookup_calls = 0

    def lookup(self, intent, attempt):
        self.lookup_calls += 1
        return super().lookup(intent, attempt)


class FailedEvidenceTarget(SimulatedTarget):
    def execute(self, intent, key, scope, now, attempt, fault):
        if fault == Fault.LOST_BEFORE_EFFECT:
            return None
        return Result(self.target_id, intent.fingerprint, "failed-ref", outcome="failed")

    def lookup(self, intent, attempt):
        return "positive", Result(self.target_id, intent.fingerprint, "failed-ref", outcome="failed")


def owner(target):
    permission = Permission()
    recovery = Recovery(Ledger(), target, permission)
    rid = recovery.create(Intent.create("review-request", target.target_id, "increment", {"amount": 1}))
    return recovery, permission, rid


def state(recovery, rid):
    return recovery.ledger.records[rid].state.value


def run(name):
    if name == "wrong_target_reconciliation_refused":
        a = SimulatedTarget(target_id="target-A", profile=Profile.RECONCILABLE)
        b = CountingTarget(target_id="target-B", profile=Profile.RECONCILABLE, definitive_negative=True)
        r, p, rid = owner(a)
        r.dispatch(rid, 0, Fault.LOST_AFTER_EFFECT)
        r.target = b
        lookup = r.reconcile(rid)
        after = state(r, rid)
        r.target = a
        retry = r.dispatch(rid, 1)
        return {"state_after_lookup": after, "lookup": lookup, "wrong_target_lookup_calls": b.lookup_calls, "retry": retry, "original_target_effects": len(a.effects)}
    if name == "lookup_authorization_refused":
        t = CountingTarget(profile=Profile.RECONCILABLE)
        r, p, rid = owner(t)
        r.dispatch(rid, 0, Fault.LOST_BEFORE_EFFECT)
        p.lookup_allowed = False
        lookup = r.reconcile(rid)
        return {"state": state(r, rid), "lookup": lookup, "lookup_calls": t.lookup_calls, "effects": len(t.effects)}
    if name == "non_success_terminal_evidence_refused":
        t = FailedEvidenceTarget(profile=Profile.RECONCILABLE)
        r, p, rid = owner(t)
        dispatch = r.dispatch(rid, 0)
        dispatch_state = state(r, rid)
        u = FailedEvidenceTarget(profile=Profile.RECONCILABLE)
        q, permission, second = owner(u)
        q.dispatch(second, 0, Fault.LOST_BEFORE_EFFECT)
        lookup = q.reconcile(second)
        return {"dispatch_state": dispatch_state, "dispatch": dispatch, "reconcile_state": state(q, second), "lookup": lookup, "dispatch_effects": len(t.effects), "lookup_effects": len(u.effects)}
    raise ValueError(name)


def main():
    declaration = json.loads((ROOT / "review-controls.json").read_text())
    results = []
    for control in declaration["controls"]:
        try:
            observed = run(control["id"])
            results.append({**control, "observed": observed, "passed": observed == control["expected"]})
        except Exception as exc:
            results.append({**control, "observed": None, "passed": False, "error": f"{type(exc).__name__}: {exc}"})
    output = {"schema": 1, "classification": "post-initial-run source-review controls; not preregistered20", "python": platform.python_version(), "control_count": len(results), "matching_controls": sum(x["passed"] for x in results), "source_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in ("recovery_model.py", "run_review_controls.py", "review-controls.json")}, "results": results}
    (ROOT / "review-results.json").write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"control_count": len(results), "matching_controls": output["matching_controls"], "output": "review-results.json"}, sort_keys=True))
    for result in results:
        if not result["passed"]:
            print(json.dumps(result, sort_keys=True))
    return 0 if all(x["passed"] for x in results) else 1


if __name__ == "__main__":
    sys.exit(main())
