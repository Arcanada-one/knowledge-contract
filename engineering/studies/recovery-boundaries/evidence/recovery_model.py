"""Standalone deterministic reference model; no product integration or network I/O.

A caller must supply a durable commit callback before using this protocol for real
effects. The default ledger is deliberately an in-memory simulation.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
import hashlib
import json
from typing import Callable, Optional


class EffectState(str, Enum):
    NOT_DISPATCHED = "not-dispatched"
    DISPATCHED_UNKNOWN = "dispatched-unknown"
    KNOWN_SUCCESS = "known-success"
    KNOWN_NO_EFFECT = "known-no-effect"


class Profile(str, Enum):
    NON_IDEMPOTENT = "NON_IDEMPOTENT"
    IDEMPOTENT = "IDEMPOTENT"
    RECONCILABLE = "RECONCILABLE"


class Fault(str, Enum):
    NONE = "none"
    PRE_DISPATCH = "pre-dispatch"
    LOST_BEFORE_EFFECT = "lost-before-effect"
    LOST_AFTER_EFFECT = "lost-after-effect"


@dataclass(frozen=True)
class Intent:
    intent_id: str
    target_id: str
    operation: str
    payload_json: str

    @classmethod
    def create(cls, intent_id: str, target_id: str, operation: str, payload: dict) -> "Intent":
        return cls(intent_id, target_id, operation,
                   json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False))

    @property
    def fingerprint(self) -> str:
        # intent_id is included: another logical request cannot borrow this key.
        body = json.dumps(asdict(self), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode()).hexdigest()


@dataclass(frozen=True)
class Result:
    target_id: str
    intent_fingerprint: str
    reference: str
    outcome: str = "success"


@dataclass
class Record:
    intent: Intent
    profile: Profile
    key: Optional[str]
    scope: Optional[str]
    key_valid_until: Optional[int]
    declared_retention: Optional[int] = None
    state: EffectState = EffectState.NOT_DISPATCHED
    attempts: int = 0
    reconciliations: int = 0
    releases: int = 0
    result: Optional[Result] = None
    reason: str = "created"


class Ledger:
    """One logical owner; commit must atomically persist the full snapshot.

    Production ownership, CAS/version checks, and fsync/storage semantics are
    integration obligations, not supplied by this model.
    """
    def __init__(self, durable_commit: Optional[Callable[[str], None]] = None):
        self.records: dict[str, Record] = {}
        self.durable_commit = durable_commit

    def snapshot(self) -> str:
        return json.dumps({"schema": 1, "records": {k: asdict(v) for k, v in self.records.items()}},
                          sort_keys=True, separators=(",", ":"))

    def commit(self) -> None:
        if self.durable_commit is not None:
            self.durable_commit(self.snapshot())

    @classmethod
    def restore(cls, snapshot: str, durable_commit=None) -> "Ledger":
        raw = json.loads(snapshot)
        if raw["schema"] != 1:
            raise ValueError("unsupported ledger schema")
        ledger = cls(durable_commit)
        for rid, item in raw["records"].items():
            item["intent"] = Intent(**item["intent"])
            item["profile"] = Profile(item["profile"])
            item["state"] = EffectState(item["state"])
            if item["result"] is not None:
                item["result"] = Result(**item["result"])
            ledger.records[rid] = Record(**item)
        return ledger


@dataclass
class Permission:
    effect_allowed: bool = True
    release_allowed: bool = True
    lookup_allowed: bool = True


class SimulatedTarget:
    """Ground truth target, hidden from the observer except execute/lookup replies.

    Time is an explicit integer. Retention boundary is exclusive. A definitive
    negative closes the old attempt before replying, prohibiting late execution.
    """
    def __init__(self, target_id="target-A", profile=Profile.NON_IDEMPOTENT,
                 scope=None, retention=100, authoritative=True, definitive_negative=False):
        self.target_id = target_id
        self.profile = profile
        self.scope = scope
        self.retention = retention
        self.authoritative = authoritative
        self.definitive_negative = definitive_negative
        self.effects: list[Result] = []
        self.by_intent: dict[str, Result] = {}
        self.cache: dict[tuple[str, str], tuple[str, int, Result]] = {}
        self.closed_attempts: set[tuple[str, int]] = set()

    def execute(self, intent: Intent, key: Optional[str], scope: Optional[str],
                now: int, attempt: int, fault: Fault) -> Optional[Result]:
        if (intent.fingerprint, attempt) in self.closed_attempts:
            raise ValueError("closed attempt cannot execute late")
        if fault == Fault.LOST_BEFORE_EFFECT:
            return None
        if self.profile == Profile.IDEMPOTENT:
            cached = self.cache.get((scope, key))
            if cached and now < cached[1]:
                if cached[0] != intent.fingerprint:
                    raise ValueError("target key reused with changed intent")
                return None if fault == Fault.LOST_AFTER_EFFECT else cached[2]
        result = Result(self.target_id, intent.fingerprint, f"effect-{len(self.effects) + 1}")
        self.effects.append(result)
        self.by_intent[intent.fingerprint] = result
        if self.profile == Profile.IDEMPOTENT:
            self.cache[(scope, key)] = (intent.fingerprint, now + self.retention, result)
        return None if fault == Fault.LOST_AFTER_EFFECT else result

    def lookup(self, intent: Intent, attempt: int) -> tuple[str, Optional[Result]]:
        if not self.authoritative:
            return "inconclusive", None
        if intent.fingerprint in self.by_intent:
            return "positive", self.by_intent[intent.fingerprint]
        if self.definitive_negative:
            self.closed_attempts.add((intent.fingerprint, attempt))
            return "closed-negative", None
        return "weak-negative", None


class Recovery:
    def __init__(self, ledger: Ledger, target: SimulatedTarget, permission: Permission):
        self.ledger, self.target, self.permission = ledger, target, permission

    def create(self, intent: Intent, key=None, scope=None) -> str:
        if intent.intent_id in self.ledger.records:
            raise ValueError("duplicate intent id; recover existing record")
        if intent.target_id != self.target.target_id:
            raise ValueError("target binding mismatch")
        self.ledger.records[intent.intent_id] = Record(
            intent, self.target.profile, key, scope, None,
            declared_retention=self.target.retention if self.target.profile == Profile.IDEMPOTENT else None)
        self.ledger.commit()
        return intent.intent_id

    def _finish(self, record: Record, reason: str) -> str:
        record.reason = reason
        self.ledger.commit()
        return reason

    def dispatch(self, rid: str, now: int, fault=Fault.NONE, *,
                 intent: Optional[Intent] = None, key: Optional[str] = None,
                 scope: Optional[str] = None) -> str:
        r = self.ledger.records[rid]
        proposed_intent = r.intent if intent is None else intent
        proposed_key = r.key if key is None else key
        proposed_scope = r.scope if scope is None else scope
        if not self.permission.effect_allowed:
            return self._finish(r, "refused-authorization")
        if proposed_intent != r.intent or proposed_key != r.key or proposed_scope != r.scope:
            return self._finish(r, "refused-binding-change")
        if r.profile != self.target.profile or r.intent.target_id != self.target.target_id:
            return self._finish(r, "refused-adapter-change")
        if r.state == EffectState.KNOWN_SUCCESS:
            return self._finish(r, "use-result-redelivery")
        if r.profile == Profile.IDEMPOTENT:
            if not r.key or r.scope != self.target.scope or self.target.retention <= 0:
                return self._finish(r, "refused-key-scope")
            if r.declared_retention != self.target.retention:
                return self._finish(r, "refused-adapter-change")
            if r.key_valid_until is not None and now >= r.key_valid_until:
                return self._finish(r, "refused-expired-key")
        if r.state == EffectState.DISPATCHED_UNKNOWN and r.profile != Profile.IDEMPOTENT:
            return self._finish(r, "refused-ambiguous-replay")
        if fault == Fault.PRE_DISPATCH:
            return self._finish(r, "pre-dispatch-failure")
        if r.profile == Profile.IDEMPOTENT and r.key_valid_until is None:
            # Conservative local bound from first dispatch; retries never extend it.
            r.key_valid_until = now + self.target.retention
        r.attempts += 1
        r.state = EffectState.DISPATCHED_UNKNOWN
        self._finish(r, "dispatched-response-unknown")  # MUST commit before effect.
        result = self.target.execute(r.intent, r.key, r.scope, now, r.attempts, fault)
        if result is None:
            return "dispatched-response-unknown"
        if result.target_id != r.intent.target_id or result.intent_fingerprint != r.intent.fingerprint:
            return self._finish(r, "untrusted-result-binding")
        if result.outcome != "success":
            return self._finish(r, "untrusted-result-outcome")
        r.result = result
        r.state = EffectState.KNOWN_SUCCESS
        return self._finish(r, "effect-known-success")

    def reconcile(self, rid: str) -> str:
        r = self.ledger.records[rid]
        if r.state != EffectState.DISPATCHED_UNKNOWN:
            return self._finish(r, "reconcile-not-needed")
        if not self.permission.lookup_allowed:
            return self._finish(r, "refused-lookup-authorization")
        if r.profile != self.target.profile or r.intent.target_id != self.target.target_id:
            return self._finish(r, "refused-adapter-change")
        if r.profile != Profile.RECONCILABLE:
            return self._finish(r, "reconcile-unsupported")
        r.reconciliations += 1
        evidence, result = self.target.lookup(r.intent, r.attempts)
        if evidence == "positive" and result and result.outcome == "success" and result.target_id == r.intent.target_id and result.intent_fingerprint == r.intent.fingerprint:
            r.result = result
            r.state = EffectState.KNOWN_SUCCESS
            return self._finish(r, "reconciled-success")
        if evidence == "closed-negative":
            r.state = EffectState.KNOWN_NO_EFFECT
            return self._finish(r, "reconciled-closed-no-effect")
        return self._finish(r, "reconcile-inconclusive")

    def redeliver(self, rid: str) -> tuple[str, Optional[Result]]:
        r = self.ledger.records[rid]
        if not self.permission.release_allowed:
            return self._finish(r, "withheld-authorization"), None
        if r.state != EffectState.KNOWN_SUCCESS or r.result is None:
            return self._finish(r, "withheld-no-known-result"), None
        r.releases += 1
        return self._finish(r, "released"), r.result

    def observer_evidence(self, rid: str) -> dict:
        r = self.ledger.records[rid]
        return {"state": r.state.value, "attempts": r.attempts,
                "result": asdict(r.result) if r.result else None, "reason": r.reason}
