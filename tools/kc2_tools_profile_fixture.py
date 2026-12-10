#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Vectors for the arcanada-kc2-tools/v1 tools member (CANDIDATE, KCLIVE-11 R1.2b).

`python3 tools/kc2_tools_profile_fixture.py write` regenerates schemas/fixtures/kc2-tools-profile/vectors.json;
`check` exits 1 when the committed bytes differ. Every vector is produced by tools/kc2_tools_profile.py.

Provenance labels:
- `live`: the producer's live path (deny-all and refusals). A live vector is still not a statement that any
  runtime admitted a contract.
- `synthetic`: a non-empty allow-list, or a refusal reached on the synthetic path. A synthetic allow-list exists
  only because the producer was given the synthetic resolver below; no admitted Constraint/Policy source stands
  behind it. The policy refusals (missing, invalid, unresolved, foreign, digest mismatch, stale, not in closure)
  are exercised on that path.
- `reader`: a body given to the reader. Bodies carry the `tools` member and one neutral member `other`; they are
  not contract bodies, since the owner's body shape is not published here.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc2_tools_profile as k  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "schemas/fixtures/kc2-tools-profile/vectors.json"
SUBJECT = "synthetic-subject"
D1, D2, D9 = ("sha256:" + c * 64 for c in "129")
SYNTHETIC_REVISIONS = ["synthetic-policy@r2", "synthetic-source@r1"]
# The synthetic resolver: revision -> resolved policy record. Nothing here is an admitted policy source.
SYNTHETIC_POLICIES = {
    "synthetic-policy@r1": {"subject": SUBJECT, "revision": "synthetic-policy@r1", "digest": D1, "current_revision": "synthetic-policy@r2"},
    "synthetic-policy@r2": {"subject": SUBJECT, "revision": "synthetic-policy@r2", "digest": D2, "current_revision": "synthetic-policy@r2"},
    # Resolves to the r2 record under another revision name: only the revision half of the mismatch check refuses it.
    "synthetic-policy@alias": {"subject": SUBJECT, "revision": "synthetic-policy@r2", "digest": D2, "current_revision": "synthetic-policy@r2"},
    "foreign-policy@r9": {"subject": "foreign-subject", "revision": "foreign-policy@r9", "digest": D9, "current_revision": "foreign-policy@r9"},
}
GOOD = {"digest": D2, "revision": "synthetic-policy@r2", "subject": SUBJECT}


def synthetic_resolver(ref):
    return SYNTHETIC_POLICIES.get(ref.get("revision"))


PRODUCER_CASES = [
    # name, allow, closure_revisions, mode, policy_ref, use the synthetic resolver
    ("live_deny_all", [], [], "live", None, False),
    ("live_deny_all_with_revisions", [], SYNTHETIC_REVISIONS, "live", None, False),
    ("live_rw_no_revisions", ["read", "write"], [], "live", None, False),
    ("live_rw_policy_missing", ["read", "write"], SYNTHETIC_REVISIONS, "live", None, False),
    ("live_rw_no_resolver", ["read", "write"], SYNTHETIC_REVISIONS, "live", GOOD, False),
    ("live_rw_synthetic_resolver", ["read", "write"], SYNTHETIC_REVISIONS, "live", GOOD, True),
    ("synthetic_deny_all", [], [], "synthetic", None, False),
    ("synthetic_rw_closure_entry_null", ["read", "write"], [None, "synthetic-policy@r2"], "synthetic", GOOD, True),
    ("synthetic_rw_policy_revision_mismatch", ["read", "write"], SYNTHETIC_REVISIONS + ["synthetic-policy@alias"], "synthetic",
     dict(GOOD, revision="synthetic-policy@alias"), True),
    ("synthetic_all_four", ["edit", "grep", "read", "write"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
    ("synthetic_rw", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
    ("synthetic_rw_unsorted_input", ["write", "read"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
    ("synthetic_rw_no_revisions", ["read", "write"], [], "synthetic", GOOD, True),
    ("synthetic_rw_policy_missing", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", None, True),
    ("synthetic_rw_policy_reference_invalid", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", dict(GOOD, scope="all"), True),
    ("synthetic_rw_policy_unresolved", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", dict(GOOD, revision="synthetic-policy@r7"), True),
    ("synthetic_rw_policy_foreign_reference", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", dict(GOOD, subject="foreign-subject"), True),
    ("synthetic_rw_policy_foreign_record", ["read", "write"], SYNTHETIC_REVISIONS + ["foreign-policy@r9"], "synthetic",
     {"digest": D9, "revision": "foreign-policy@r9", "subject": SUBJECT}, True),
    ("synthetic_rw_policy_digest_mismatch", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic", dict(GOOD, digest=D1), True),
    ("synthetic_rw_policy_stale", ["read", "write"], SYNTHETIC_REVISIONS + ["synthetic-policy@r1"], "synthetic",
     {"digest": D1, "revision": "synthetic-policy@r1", "subject": SUBJECT}, True),
    ("synthetic_rw_policy_not_in_closure", ["read", "write"], ["synthetic-source@r1"], "synthetic", GOOD, True),
    ("synthetic_shell", ["read", "shell"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
    ("synthetic_alias_case", ["Read"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
    ("synthetic_duplicate", ["read", "read"], SYNTHETIC_REVISIONS, "synthetic", GOOD, True),
]


def _tools(allow):
    return {"allow": allow, "profile": k.PROFILE}


def _canon(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def reader_cases():
    deny, rw = _tools([]), _tools(["read", "write"])
    c = lambda other, tools=rw: _canon({"other": other, "tools": tools})  # noqa: E731
    return [
        # name, body bytes, envelope (None = no outer marker)
        ("deny_all", c(0, deny), None),
        ("rw", c(0), None),
        ("all_four", c(0, _tools(list(k.VOCABULARY))), None),
        ("rw_envelope_agrees", c(0), rw),
        ("rw_envelope_disagrees", c(0), _tools(["read"])),
        ("int_i64_min", c(-(2**63)), None),
        ("int_u64_max", c(2**64 - 1), None),
        ("int_i64_min_minus_1", c(-(2**63) - 1), None),
        ("int_u64_max_plus_1", c(2**64), None),
        ("int_pow2_200", c(2**200), None),
        ("unicode_bmp_escaped", c("café знач"), None),
        ("unicode_pair_escaped", c("\U0001F600 \U0001D11E"), None),
        ("unicode_controls_escaped", c("a\x01\x7f\"\\\n\t z\x00"), None),
        ("unicode_raw_utf8", '{"other":"café","tools":{"allow":["read","write"],"profile":"arcanada-kc2-tools/v1"}}'.encode("utf-8"), None),
        ("unicode_lone_surrogate", b'{"other":"x\\ud800y","tools":{"allow":["read","write"],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("not_utf8", b'{"other":"\xff","tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("utf8_bom", b"\xef\xbb\xbf" + c(0), None),
        ("whitespace", c(0).replace(b",", b", ", 1), None),
        ("members_unsorted", b'{"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"},"other":0}', None),
        ("member_repeated", b'{"other":0,"other":1,"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("float", c(1.5), None),
        ("body_is_array", b"[]", None),
        ("tools_missing", _canon({"other": 0}), None),
        ("tools_null", c(0, None), None),
        ("tools_extra_member", c(0, {"allow": [], "default": "no-shell", "profile": k.PROFILE}), None),
        ("tools_profile_missing", c(0, {"allow": []}), None),
        ("tools_profile_other", c(0, {"allow": [], "profile": "arcanada-kc2-tools/v2"}), None),
        ("tools_allow_string", c(0, {"allow": "read", "profile": k.PROFILE}), None),
        ("tools_allow_shell", c(0, _tools(["read", "shell"])), None),
        ("tools_allow_alias_case", c(0, _tools(["Read"])), None),
        ("tools_allow_duplicate", c(0, _tools(["read", "read"])), None),
        ("tools_allow_unsorted", c(0, _tools(["write", "read"])), None),
        # Declared reader capacity (MAX_INT_DIGITS, MAX_DEPTH), measured before parsing.
        ("int_640_digits", c(int("9" * k.MAX_INT_DIGITS)), None),
        ("int_641_digits", c(int("9" * (k.MAX_INT_DIGITS + 1))), None),
        ("int_5000_digits", b'{"other":' + b"9" * 5000 + b',"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("int_641_digits_not_canonical", b'{"other": ' + b"9" * 641 + b',"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("string_5000_digits", c("9" * 5000), None),
        ("depth_64", c(_nest(k.MAX_DEPTH - 1)), None),
        ("depth_65", c(_nest(k.MAX_DEPTH)), None),
        ("depth_3000", c(_nest(2999)), None),
        ("many_short_numbers_700_digits", c([7] * 700), None),
        ("fraction_641_digits", b'{"other":0.' + b"1" * 641 + b',"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("escape_then_641_digits", b'{"a":"\\n","other":' + b"9" * 641 + b',"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}', None),
        ("brackets_and_escapes_in_string", c('[[[{{{"\\' * 100 + "9" * 700), None),
    ]


def _nest(levels):
    value = 0
    for _ in range(levels):
        value = [value]
    return value


def build() -> dict:
    vectors = []
    for name, allow, revisions, mode, policy_ref, use_resolver in PRODUCER_CASES:
        entry = {"name": name, "kind": "producer", "input": {"allow": allow, "closure_revisions": revisions, "mode": mode, "subject": SUBJECT,
                                                             "policy_ref": policy_ref, "resolver": "synthetic" if use_resolver else None}}
        try:
            out = k.emit_tools_member(allow, revisions, mode=mode, subject=SUBJECT, policy_ref=policy_ref,
                                      resolver=synthetic_resolver if use_resolver else None)
            entry.update(provenance=out["provenance"], expect={"member": out["member_bytes"].decode("ascii"), "member_sha256": out["member_sha256"]})
        except k.Refusal as exc:
            expect = {"refusal": exc.code}
            if exc.reason:
                expect["reason"] = exc.reason
            entry.update(provenance="live" if mode == "live" else "synthetic", expect=expect)
        vectors.append(entry)
    for name, body, envelope in reader_cases():
        entry = {"name": name, "kind": "reader", "provenance": "reader",
                 "input": {"body_b64": base64.b64encode(body).decode("ascii"), "envelope": envelope}}
        try:
            out = k.read_tools(body, envelope=envelope)
            entry["expect"] = {"allow": out["allow"], "body_sha256": out["body_sha256"]}
        except k.Refusal as exc:
            entry["expect"] = {"refusal": exc.code}
            if exc.reason:
                entry["expect"]["reason"] = exc.reason
        vectors.append(entry)
    return {
        "profile": k.PROFILE,
        "status": "CANDIDATE",
        "canonical_rule": "json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True); integers only",
        "reader_int_range": list(k.DEFAULT_INT_RANGE),
        "reader_capacity": {"max_body_bytes": k.MAX_BODY_BYTES, "max_depth": k.MAX_DEPTH, "max_int_digits": k.MAX_INT_DIGITS},
        "synthetic_policies": SYNTHETIC_POLICIES,
        "not_measured": ["body members other than tools", "closure manifest", "contract digest", "admitted Constraint/Policy source", "grant"],
        "vectors": vectors,
    }


def render() -> bytes:
    return (json.dumps(build(), indent=1, sort_keys=True, ensure_ascii=True) + "\n").encode("ascii")


def main(argv) -> int:
    if argv[1:] == ["write"]:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_bytes(render())
        return 0
    if argv[1:] == ["check"]:
        same = OUT.is_file() and OUT.read_bytes() == render()
        print("kc2-tools-profile vectors " + ("match" if same else "DIFFER") + f" sha256={hashlib.sha256(render()).hexdigest()}")
        return 0 if same else 1
    print("usage: kc2_tools_profile_fixture.py write|check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
