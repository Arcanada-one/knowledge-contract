#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Vectors for the arcanada-kc2-tools/v1 tools member (CANDIDATE, KCLIVE-11 R1.2b).

`python3 tools/kc2_tools_profile_fixture.py write` regenerates schemas/fixtures/kc2-tools-profile/vectors.json;
`check` exits 1 when the committed bytes differ. Every vector is produced by tools/kc2_tools_profile.py.

Provenance labels:
- `live`: the producer's live path (deny-all and refusals). A live vector is still not a statement that any
  runtime admitted a contract.
- `synthetic`: a non-empty allow-list. It exists only because the producer was told to use synthetic source
  revisions; no admitted Constraint/Policy source stands behind it.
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
SYNTHETIC_REVISIONS = ["synthetic-source@r1", "synthetic-source@r2"]

PRODUCER_CASES = [
    # name, allow, closure_revisions, mode
    ("live_deny_all", [], [], "live"),
    ("live_deny_all_with_revisions", [], SYNTHETIC_REVISIONS, "live"),
    ("live_rw_no_revisions", ["read", "write"], [], "live"),
    ("live_rw_with_revisions", ["read", "write"], SYNTHETIC_REVISIONS, "live"),
    ("synthetic_all_four", ["edit", "grep", "read", "write"], SYNTHETIC_REVISIONS, "synthetic"),
    ("synthetic_rw", ["read", "write"], SYNTHETIC_REVISIONS, "synthetic"),
    ("synthetic_rw_unsorted_input", ["write", "read"], SYNTHETIC_REVISIONS, "synthetic"),
    ("synthetic_rw_no_revisions", ["read", "write"], [], "synthetic"),
    ("synthetic_shell", ["read", "shell"], SYNTHETIC_REVISIONS, "synthetic"),
    ("synthetic_alias_case", ["Read"], SYNTHETIC_REVISIONS, "synthetic"),
    ("synthetic_duplicate", ["read", "read"], SYNTHETIC_REVISIONS, "synthetic"),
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
    ]


def build() -> dict:
    vectors = []
    for name, allow, revisions, mode in PRODUCER_CASES:
        entry = {"name": name, "kind": "producer", "input": {"allow": allow, "closure_revisions": revisions, "mode": mode}}
        try:
            out = k.emit_tools_member(allow, revisions, mode=mode)
            entry.update(provenance=out["provenance"], expect={"member": out["member_bytes"].decode("ascii"), "member_sha256": out["member_sha256"]})
        except k.Refusal as exc:
            entry.update(provenance="live" if mode == "live" else "synthetic", expect={"refusal": exc.code})
        vectors.append(entry)
    for name, body, envelope in reader_cases():
        entry = {"name": name, "kind": "reader", "provenance": "reader",
                 "input": {"body_b64": base64.b64encode(body).decode("ascii"), "envelope": envelope}}
        try:
            out = k.read_tools(body, envelope=envelope)
            entry["expect"] = {"allow": out["allow"], "body_sha256": out["body_sha256"]}
        except k.Refusal as exc:
            entry["expect"] = {"refusal": exc.code}
        vectors.append(entry)
    return {
        "profile": k.PROFILE,
        "status": "CANDIDATE",
        "canonical_rule": "json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True); integers only",
        "reader_int_range": list(k.DEFAULT_INT_RANGE),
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
