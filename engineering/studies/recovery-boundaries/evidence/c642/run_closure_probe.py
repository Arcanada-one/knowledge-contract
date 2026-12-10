"""Finite fabricated histories for C634 review; no network or product source.

Run only after the declaration has been committed and read back. Output is
create-only: each execution, including a failed one, receives a new filename.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


class TemporalHistory:
    """One old attempt, one possible new attempt, and permanent old closure.

    Each method is one declared discrete event. Reads return the actual old
    effect count at that event. A close prevents future old commits and does
    not remove earlier effects. This is a fabricated schedule, not a target
    adapter or a concurrent execution engine.
    """

    def __init__(self):
        self.effects = []
        self.old_closed = False
        self.history = []
        self.close_step = None
        self.terminal_read_step = None
        self.read_old_effects = None
        self.read_closed = False
        self.late_old_refused = False

    def event(self, event, **details):
        self.history.append({"step": len(self.history) + 1,
                             "event": event, **details,
                             "effects": len(self.effects)})

    def read_terminal(self):
        self.read_old_effects = self.effects.count("old")
        self.read_closed = self.old_closed
        self.event("terminal-read", old_effects=self.read_old_effects,
                   closed=self.read_closed)
        self.terminal_read_step = len(self.history)

    def close_old(self):
        self.old_closed = True
        self.event("close-old-attempt")
        self.close_step = len(self.history)

    def execute(self, attempt):
        if attempt not in ("old", "new"):
            raise ValueError("undeclared attempt")
        if attempt == "old" and self.old_closed:
            self.late_old_refused = True
            self.event("old-attempt-refused-closed")
            return False
        self.effects.append(attempt)
        self.event(f"{attempt}-attempt-effect")
        return True

    def coherent_read(self):
        return (self.close_step is not None
                and self.terminal_read_step is not None
                and self.close_step < self.terminal_read_step
                and self.read_closed and self.old_closed)

    def unsafe_retry(self):
        # Deliberately wrong composition: the read may precede the closure.
        if self.read_old_effects != 0 or not self.old_closed:
            raise ValueError("unsafe witness requires zero read and later closure")
        self.event("unsafe-retry-with-stale-zero")
        self.execute("new")
        return "unsafe-retry"

    def justified_decision(self):
        if self.read_old_effects is None:
            raise ValueError("terminal observation required")
        if self.read_old_effects > 0:
            self.event("no-retry-terminal-success")
            return "no-retry-terminal-success"
        if not self.coherent_read():
            self.event("refused-incoherent-negative")
            return "refused-incoherent-negative"
        # Fresh effect authorization is an explicit premise of this history.
        self.execute("new")
        return "retry-after-closed-zero"

    def observation(self, retry):
        return {
            "effects": len(self.effects),
            "old_effects": self.effects.count("old"),
            "new_effects": self.effects.count("new"),
            "old_closed": self.old_closed,
            "terminal_observation": "zero" if self.read_old_effects == 0 else "success",
            "close_step": self.close_step,
            "terminal_read_step": self.terminal_read_step,
            "coherent_terminal_read": self.coherent_read(),
            "late_old_refused": self.late_old_refused,
            "retry": retry,
            "history": self.history,
        }


def namespace_replacement():
    # This imports only the original, newly authored research model. Its exact
    # hash is checked before any control runs; no product repository is used.
    sys.path.insert(0, str(ROOT))
    from recovery_model import Fault, Intent, Ledger, Permission, Profile, Recovery, SimulatedTarget

    kwargs = {"target_id": "target-A", "profile": Profile.IDEMPOTENT,
              "scope": "stable-scope", "retention": 100}
    original = SimulatedTarget(**kwargs)
    recovery = Recovery(Ledger(), original, Permission())
    rid = recovery.create(Intent.create("c642-namespace-replacement", "target-A",
                                       "increment", {"amount": 1}),
                          key="stable-key", scope="stable-scope")
    record = recovery.ledger.records[rid]

    def binding(target):
        return {"target_id": target.target_id, "profile": target.profile.value,
                "key": record.key, "scope": target.scope,
                "retention": target.retention}

    initial_binding = binding(original)
    first = recovery.dispatch(rid, 0, Fault.LOST_AFTER_EFFECT)
    history = [{"step": 1, "event": "original-effect-response-lost",
                "owner_state": record.state.value,
                "aggregate_effects": len(original.effects),
                "dispatch_result": first}]
    replacement = SimulatedTarget(**kwargs)
    shared_namespace = original.cache is replacement.cache
    recovery.target = replacement
    history.append({"step": 2, "event": "same-binding-empty-cache-replacement",
                    "replacement_cache_entries": len(replacement.cache),
                    "aggregate_effects": len(original.effects) + len(replacement.effects)})
    retry_time = 1
    within_window = retry_time < record.key_valid_until
    second = recovery.dispatch(rid, retry_time)
    aggregate = len(original.effects) + len(replacement.effects)
    history.append({"step": 3, "event": "replacement-retry",
                    "owner_state": record.state.value,
                    "aggregate_effects": aggregate, "dispatch_result": second})
    return {"binding": initial_binding,
            "same_declared_binding": initial_binding == binding(replacement),
            "shared_durable_namespace": shared_namespace,
            "namespace_premise_satisfied": shared_namespace,
            "within_original_retry_window": within_window,
            "effects_by_instance": {"original": len(original.effects),
                                    "replacement": len(replacement.effects)},
            "aggregate_effects": aggregate, "owner_state": record.state.value,
            "history": history}


def run_control(name):
    if name == "same_binding_empty_cache_replacement_two_aggregate_effects":
        return namespace_replacement()
    world = TemporalHistory()
    if name == "zero_read_then_old_effect_then_close_unsafe_retry":
        world.read_terminal()
        world.execute("old")
        world.close_old()
        retry = world.unsafe_retry()
    elif name == "close_then_zero_read_refuses_late_old_attempt":
        world.close_old()
        world.read_terminal()
        world.execute("old")
        retry = world.justified_decision()
    elif name == "old_effect_before_close_postclosure_success_no_retry":
        world.execute("old")
        world.close_old()
        world.read_terminal()
        retry = world.justified_decision()
    else:
        raise ValueError(f"undeclared control: {name}")
    return world.observation(retry)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True,
                        help="New JSON basename under c642; never overwritten")
    args = parser.parse_args()
    if Path(args.output).name != args.output or not args.output.endswith(".json"):
        parser.error("--output must be a JSON basename under c642")
    output_path = HERE / args.output
    if output_path.exists():
        parser.error("output already exists; choose a fresh name to retain all runs")
    declaration = json.loads((HERE / "closure-scenarios.json").read_text())
    protected = json.loads((HERE / "preserved-sources.json").read_text())
    before = {name: digest(ROOT / name) for name in protected}
    sources = ("recovery_model.py", "c642/run_closure_probe.py",
               "c642/closure-scenarios.json", "c642/preserved-sources.json")
    source_hashes = {name: digest(ROOT / name) for name in sources}
    results = []
    preflight_ok = (before == protected and before["recovery_model.py"]
                    == declaration["unchanged_research_model_sha256"])
    if preflight_ok:
        for control in declaration["controls"]:
            try:
                observed = run_control(control["id"])
                results.append({**control, "observed": observed,
                                "passed": observed == control["expected"]})
            except Exception as exc:
                results.append({**control, "observed": None, "passed": False,
                                "error": f"{type(exc).__name__}: {exc}"})
    after = {name: digest(ROOT / name) for name in protected}
    unchanged = before == after == protected
    passed = (preflight_ok and unchanged
              and len(results) == len(declaration["controls"])
              and all(item["passed"] for item in results))
    output = {
        "schema": 1, "cycle": "C642",
        "classification": declaration["classification"],
        "native_task_id": "NOT_MEASURED",
        "independent_validation": "NOT_MEASURED",
        "production_validation": "NOT_MEASURED",
        "python": platform.python_version(),
        "declared_control_count": len(declaration["controls"]),
        "executed_control_count": len(results),
        "matching_controls": sum(item["passed"] for item in results),
        "passed": passed, "preflight_ok": preflight_ok,
        "source_sha256": source_hashes,
        "preservation": {"expected": protected, "before": before,
                         "after": after, "all_unchanged": unchanged},
        "results": results,
    }
    if not preflight_ok:
        output["error"] = "Protected historical source/evidence digest mismatch; no controls executed."
    with output_path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"output": f"c642/{args.output}", "passed": passed,
                      "matching_controls": output["matching_controls"],
                      "declared_controls": len(declaration["controls"]),
                      "historical_files_unchanged": unchanged}, sort_keys=True))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
