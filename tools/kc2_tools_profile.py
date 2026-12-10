#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Strict reader and producer for the `tools` member of arcanada-kc2-tools/v1 (CANDIDATE, KCLIVE-11 R1.2b).

Written for this repository from the public KC-Brain decisions on the profile. The canonical form is the
one this repository already checks for contract halves (tools/check_kc_admission_observation.py):
`json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`, no floats, parsed with
`check_book_package.strict_json` (duplicate members, non-finite numbers and isolated surrogates refused).

Scope, and what stays NOT_MEASURED:
- The reader verifies that the body bytes are canonical, then checks the closed `tools` member and an
  optional outer dispatch marker. It does not validate the other body members, the closure manifest or
  the contract digest: they follow the contract owner's schema, which is not published here
  (`body_members: NOT_MEASURED`).
- The producer emits only the `tools` member. In `live` mode a non-empty allow-list is always refused with
  CONTRACT_POLICY_SOURCE_UNRESOLVED, because no admitted native Constraint/Policy source exists to derive it
  from. Only `synthetic` mode emits a non-empty allow-list, and such output is labelled synthetic.
- Integers: the canonical domain is unbounded. The reader's integer capability is a separate, declared
  range (default [-2**63, 2**64 - 1]); a canonical body outside it is CONTRACT_READER_UNSUPPORTED, never
  relabelled canonical-invalid and never rounded.
- Reader capacity is declared, not inherited from the interpreter. In order: at most MAX_BODY_BYTES bytes;
  UTF-8; then, on the raw text outside strings, at most MAX_INT_DIGITS consecutive digits in any number
  token (integer, fraction or exponent part; reason number_digits_over_capacity) and at most
  MAX_DEPTH nested arrays/objects. A body over any capacity is CONTRACT_READER_UNSUPPORTED with a reason and
  is not parsed, so whether it is canonical is NOT_MEASURED. MAX_INT_DIGITS is 640, the lowest value Python's
  integer-string limit can be set to, and MAX_DEPTH is far below the parser's recursion depth, so the
  refusal code does not depend on PYTHONINTMAXSTRDIGITS, the recursion limit or the interpreter version.
Refusal codes are the KC-Brain proposed labels; using them here is not a claim that any runtime enforces them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book_package as cbp  # noqa: E402

PROFILE = "arcanada-kc2-tools/v1"
VOCABULARY = ("edit", "grep", "read", "write")
MEMBER_KEYS = frozenset({"allow", "profile"})
DEFAULT_INT_RANGE = (-(2**63), 2**64 - 1)
PROFILE_REQUIRED = "CONTRACT_PROFILE_REQUIRED"
PROFILE_INVALID = "CONTRACT_PROFILE_INVALID"
CANONICAL_INVALID = "CONTRACT_CANONICAL_INVALID"
POLICY_SOURCE_UNRESOLVED = "CONTRACT_POLICY_SOURCE_UNRESOLVED"
READER_UNSUPPORTED = "CONTRACT_READER_UNSUPPORTED"
REFUSAL_CODES = (PROFILE_REQUIRED, PROFILE_INVALID, CANONICAL_INVALID, POLICY_SOURCE_UNRESOLVED, READER_UNSUPPORTED)
MAX_BODY_BYTES = 1 << 20
MAX_INT_DIGITS = 640
MAX_DEPTH = 64


class Refusal(Exception):
    def __init__(self, code: str, detail: str, reason: str | None = None):
        assert code in REFUSAL_CODES, code
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.reason = code, detail, reason

    def as_dict(self) -> dict:
        out = {"code": self.code, "detail": self.detail}
        if self.reason:
            out["reason"] = self.reason
        return out


def _walk(value, path="$"):
    yield path, value
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _walk(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk(item, f"{path}[{index}]")


def canonical_bytes(value) -> bytes:
    """Canonical JSON bytes of a value; floats, non-string keys and isolated surrogates are refused."""
    for path, item in _walk(value):
        if isinstance(item, float):
            raise Refusal(CANONICAL_INVALID, f"float at {path}; canonical JSON has integers only")
        if isinstance(item, dict) and any(not isinstance(k, str) for k in item):
            raise Refusal(CANONICAL_INVALID, f"non-string member name at {path}")
        texts = [item] if isinstance(item, str) else list(item) if isinstance(item, dict) else []
        if any(0xD800 <= ord(c) <= 0xDFFF for t in texts for c in t):
            raise Refusal(CANONICAL_INVALID, f"isolated surrogate in a string at {path}")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")


def _check_capacity(text: str) -> None:
    """Digit runs and nesting depth outside strings, measured on the raw text before any parsing."""
    depth = run = 0
    in_string = escaped = False
    for ch in text:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if "0" <= ch <= "9":
            run += 1
            if run > MAX_INT_DIGITS:
                raise Refusal(READER_UNSUPPORTED, f"a number has a run of more than {MAX_INT_DIGITS} digits; this reader does not read it",
                              reason="number_digits_over_capacity")
            continue
        run = 0
        if ch == '"':
            in_string = True
        elif ch in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                raise Refusal(READER_UNSUPPORTED, f"nesting is deeper than {MAX_DEPTH}; this reader does not read it",
                              reason="depth_over_capacity")
        elif ch in "]}":
            depth -= 1


def _check_int_range(int_range):
    low, high = int_range
    if not all(isinstance(b, int) and len(str(abs(b))) <= MAX_INT_DIGITS for b in (low, high)) or low > high:
        raise ValueError(f"int_range bounds must be integers of at most {MAX_INT_DIGITS} digits with low <= high")
    return low, high


def parse_canonical(raw: bytes, *, int_range=None):
    """Parse bytes that must already be canonical, within the declared reader capacity and integer range."""
    low, high = _check_int_range(DEFAULT_INT_RANGE if int_range is None else int_range)
    if not isinstance(raw, (bytes, bytearray)):
        raise Refusal(CANONICAL_INVALID, "body is not bytes")
    if len(raw) > MAX_BODY_BYTES:
        raise Refusal(READER_UNSUPPORTED, f"body is {len(raw)} bytes; this reader reads at most {MAX_BODY_BYTES}",
                      reason="body_over_capacity")
    try:
        text = bytes(raw).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refusal(CANONICAL_INVALID, f"body is not UTF-8: {exc.reason}") from exc
    _check_capacity(text)
    try:
        value = cbp.strict_json(text, "body")
    except (cbp.PackageError, ValueError, RecursionError) as exc:
        raise Refusal(CANONICAL_INVALID, f"body is not strict JSON: {str(exc)[:120]}") from exc
    if canonical_bytes(value) != bytes(raw):
        raise Refusal(CANONICAL_INVALID, "body bytes are not in canonical form")
    for path, item in _walk(value):
        if isinstance(item, int) and not isinstance(item, bool) and not low <= item <= high:
            raise Refusal(READER_UNSUPPORTED, f"integer at {path} is outside this reader's range [{low}, {high}]",
                          reason="integer_out_of_range")
    return value


def check_member(member) -> list:
    """The closed tools member; returns the allow-list or raises CONTRACT_PROFILE_INVALID."""
    if not isinstance(member, dict):
        raise Refusal(PROFILE_INVALID, "body.tools is not an object")
    if set(member) != MEMBER_KEYS:
        extra, missing = sorted(set(member) - MEMBER_KEYS), sorted(MEMBER_KEYS - set(member))
        raise Refusal(PROFILE_INVALID, f"body.tools members differ: extra {extra}, missing {missing}")
    if member["profile"] != PROFILE:
        raise Refusal(PROFILE_INVALID, f"body.tools.profile is not {PROFILE}")
    allow = member["allow"]
    if not isinstance(allow, list) or not all(isinstance(t, str) for t in allow):
        raise Refusal(PROFILE_INVALID, "body.tools.allow is not a list of strings")
    unknown = sorted(set(allow) - set(VOCABULARY))
    if unknown:
        raise Refusal(PROFILE_INVALID, f"body.tools.allow names tools outside the vocabulary: {unknown}")
    if len(set(allow)) != len(allow):
        raise Refusal(PROFILE_INVALID, "body.tools.allow repeats a tool")
    if allow != sorted(allow):
        raise Refusal(PROFILE_INVALID, "body.tools.allow is not in ascending order")
    return list(allow)


def read_tools(body_raw: bytes, *, envelope=None, int_range=None) -> dict:
    """Read the tools member from verified canonical body bytes; an outer dispatch marker must agree exactly."""
    body = parse_canonical(body_raw, int_range=int_range)
    if not isinstance(body, dict):
        raise Refusal(CANONICAL_INVALID, "body is not a JSON object")
    if "tools" not in body:
        raise Refusal(PROFILE_REQUIRED, "body has no tools member; there is no default policy")
    allow = check_member(body["tools"])
    if envelope is not None and envelope != body["tools"]:
        raise Refusal(PROFILE_INVALID, "the outer dispatch marker disagrees with the verified body.tools")
    return {
        "profile": PROFILE,
        "allow": allow,
        "body_sha256": hashlib.sha256(bytes(body_raw)).hexdigest(),
        "body_members": "NOT_MEASURED",
        "grant": "NOT_MEASURED",
    }


POLICY_REF_KEYS = frozenset({"digest", "revision", "subject"})


class PolicySourceUnavailable(Exception):
    """Raised by a resolver adapter when the policy source cannot be reached or answered too late."""


# Declared adapter boundary: these mean "the source is unavailable" and become a typed refusal. Any other
# exception from a resolver is a programmer defect and propagates unchanged; it is never caught and never
# grants anything.
RESOLVER_UNAVAILABLE = (PolicySourceUnavailable, TimeoutError)


def _check_policy(subject, policy_ref, resolver) -> None:
    """A non-empty allow-list needs a policy reference that resolves to the same subject, digest and current revision.

    Local checks run first, so a missing subject or a reference to another subject never reaches the resolver.
    `resolver(policy_ref)` returns the resolved record `{subject, revision, digest, current_revision}`, or None
    when the reference does not resolve, or raises one of RESOLVER_UNAVAILABLE. Every failure is
    CONTRACT_POLICY_SOURCE_UNRESOLVED; `reason` names which check failed. The detail never carries the
    resolver's own error text.
    """
    def refuse(reason, detail):
        raise Refusal(POLICY_SOURCE_UNRESOLVED, detail, reason=reason)

    if policy_ref is None:
        refuse("policy_missing", "allow is non-empty but no policy reference is given")
    if not isinstance(policy_ref, dict) or set(policy_ref) != POLICY_REF_KEYS or not all(isinstance(v, str) and v for v in policy_ref.values()):
        refuse("policy_reference_invalid", "the policy reference is not {subject, revision, digest} with non-empty strings")
    if not isinstance(subject, str) or not subject:
        refuse("subject_missing", "no subject to bind the policy to")
    if policy_ref["subject"] != subject:
        refuse("policy_foreign", "the policy reference names another subject")
    if resolver is None:
        refuse("policy_reference_unresolved", "no resolver for the policy reference")
    try:
        resolved = resolver(dict(policy_ref))
    except RESOLVER_UNAVAILABLE:
        refuse("policy_reference_unresolved", "the policy source is unavailable")
    if not isinstance(resolved, dict):
        refuse("policy_reference_unresolved", "the policy reference does not resolve")
    if resolved.get("subject") != subject:
        refuse("policy_foreign", "the resolved policy is bound to another subject")
    if resolved.get("digest") != policy_ref["digest"] or resolved.get("revision") != policy_ref["revision"]:
        refuse("policy_digest_mismatch", "the resolved policy revision or digest differs from the reference")
    if resolved.get("current_revision") != policy_ref["revision"]:
        refuse("policy_stale", "the referenced policy revision is not the current one")


def emit_tools_member(allow, closure_revisions, *, mode: str = "live", subject=None, policy_ref=None, resolver=None) -> dict:
    """Produce the canonical tools member, or raise a typed refusal.

    `closure_revisions` is the list of source revisions the caller selected for the closure. A non-empty
    allow-list also needs a policy reference bound to `subject` that `resolver` resolves to the current
    revision. In `live` mode no admitted Constraint/Policy source or resolver exists yet, so any non-empty
    allow-list is refused after those checks. Deny-all `[]` is a ceiling, not an authority: the member says
    nothing about whether any work may run.
    """
    if mode not in ("live", "synthetic"):
        raise ValueError(f"unknown mode {mode!r}")
    if not isinstance(allow, list) or not all(isinstance(t, str) for t in allow):
        raise Refusal(PROFILE_INVALID, "allow is not a list of strings")
    unknown = sorted(set(allow) - set(VOCABULARY))
    if unknown:
        raise Refusal(PROFILE_INVALID, f"allow names tools outside the vocabulary: {unknown}")
    if len(set(allow)) != len(allow):
        raise Refusal(PROFILE_INVALID, "allow repeats a tool")
    if not isinstance(closure_revisions, list) or not all(isinstance(r, str) and r for r in closure_revisions):
        raise Refusal(PROFILE_INVALID, "closure_revisions is not a list of non-empty strings")
    if allow and not closure_revisions:
        raise Refusal(POLICY_SOURCE_UNRESOLVED, "allow is non-empty but the closure has no source revision", reason="closure_empty")
    if allow:
        _check_policy(subject, policy_ref, resolver)
        if policy_ref["revision"] not in closure_revisions:
            raise Refusal(POLICY_SOURCE_UNRESOLVED, "the policy revision is not in the closure", reason="policy_not_in_closure")
    if allow and mode == "live":
        raise Refusal(POLICY_SOURCE_UNRESOLVED, "no admitted native Constraint/Policy source to derive a non-empty allow-list from",
                      reason="no_admitted_policy_source")
    member = {"allow": sorted(allow), "profile": PROFILE}
    raw = canonical_bytes(member)
    return {"member": member, "member_bytes": raw, "member_sha256": hashlib.sha256(raw).hexdigest(),
            "provenance": mode, "authority": "NOT_MEASURED"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("body", type=Path, help="file holding the canonical body bytes")
    parser.add_argument("--envelope", help="outer dispatch marker as JSON text")
    args = parser.parse_args(argv)
    try:
        envelope = None if args.envelope is None else cbp.strict_json(args.envelope, "envelope")
        result = read_tools(args.body.read_bytes(), envelope=envelope)
    except Refusal as exc:
        print(json.dumps({"refusal": exc.as_dict()}, sort_keys=True))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
