# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""arcanada-kc2-tools/v1 tools member (CANDIDATE): reader, producer, schema and committed vectors.

The expected outcome of every vector is written out below by hand, so a change in the reader or producer
cannot silently rewrite its own expectations. Each reader guard is also switched off once to show a vector turns
red. Each policy refusal has a vector that only that check refuses; a single-guard removal sweep over the policy
and capacity checks is recorded with the review evidence, not run here.
"""
from __future__ import annotations

import base64
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc2_tools_profile as k  # noqa: E402
import kc2_tools_profile_fixture as fx  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schemas/arcanada-kc2-tools-v1.schema.json"

RW, U = ["read", "write"], k.POLICY_SOURCE_UNRESOLVED
PRODUCER_EXPECT = {
    # name: (provenance, allow-list or refusal code, refusal reason)
    "live_deny_all": ("live", [], None),
    "synthetic_deny_all": ("synthetic", [], None),
    "synthetic_rw_closure_entry_null": ("synthetic", k.PROFILE_INVALID, None),
    "synthetic_rw_policy_revision_mismatch": ("synthetic", U, "policy_digest_mismatch"),
    "live_deny_all_with_revisions": ("live", [], None),
    "live_rw_no_revisions": ("live", U, "closure_empty"),
    "live_rw_policy_missing": ("live", U, "policy_missing"),
    "live_rw_no_resolver": ("live", U, "policy_reference_unresolved"),
    "live_rw_synthetic_resolver": ("live", U, "no_admitted_policy_source"),
    "synthetic_all_four": ("synthetic", ["edit", "grep", "read", "write"], None),
    "synthetic_rw": ("synthetic", RW, None),
    "synthetic_rw_unsorted_input": ("synthetic", RW, None),
    "synthetic_rw_no_revisions": ("synthetic", U, "closure_empty"),
    "synthetic_rw_policy_missing": ("synthetic", U, "policy_missing"),
    "synthetic_rw_policy_reference_invalid": ("synthetic", U, "policy_reference_invalid"),
    "synthetic_rw_policy_unresolved": ("synthetic", U, "policy_reference_unresolved"),
    "synthetic_rw_policy_foreign_reference": ("synthetic", U, "policy_foreign"),
    "synthetic_rw_policy_foreign_record": ("synthetic", U, "policy_foreign"),
    "synthetic_rw_policy_digest_mismatch": ("synthetic", U, "policy_digest_mismatch"),
    "synthetic_rw_policy_stale": ("synthetic", U, "policy_stale"),
    "synthetic_rw_policy_not_in_closure": ("synthetic", U, "policy_not_in_closure"),
    "synthetic_shell": ("synthetic", k.PROFILE_INVALID, None),
    "synthetic_alias_case": ("synthetic", k.PROFILE_INVALID, None),
    "synthetic_duplicate": ("synthetic", k.PROFILE_INVALID, None),
}

READER_EXPECT = {
    "deny_all": [],
    "rw": ["read", "write"],
    "all_four": ["edit", "grep", "read", "write"],
    "rw_envelope_agrees": ["read", "write"],
    "rw_envelope_disagrees": k.PROFILE_INVALID,
    "int_i64_min": ["read", "write"],
    "int_u64_max": ["read", "write"],
    "int_i64_min_minus_1": k.READER_UNSUPPORTED,
    "int_u64_max_plus_1": k.READER_UNSUPPORTED,
    "int_pow2_200": k.READER_UNSUPPORTED,
    "unicode_bmp_escaped": ["read", "write"],
    "unicode_pair_escaped": ["read", "write"],
    "unicode_controls_escaped": ["read", "write"],
    "unicode_raw_utf8": k.CANONICAL_INVALID,
    "unicode_lone_surrogate": k.CANONICAL_INVALID,
    "not_utf8": k.CANONICAL_INVALID,
    "utf8_bom": k.CANONICAL_INVALID,
    "whitespace": k.CANONICAL_INVALID,
    "members_unsorted": k.CANONICAL_INVALID,
    "member_repeated": k.CANONICAL_INVALID,
    "float": k.CANONICAL_INVALID,
    "body_is_array": k.CANONICAL_INVALID,
    "tools_missing": k.PROFILE_REQUIRED,
    "tools_null": k.PROFILE_INVALID,
    "tools_extra_member": k.PROFILE_INVALID,
    "tools_profile_missing": k.PROFILE_INVALID,
    "tools_profile_other": k.PROFILE_INVALID,
    "tools_allow_string": k.PROFILE_INVALID,
    "tools_allow_shell": k.PROFILE_INVALID,
    "tools_allow_alias_case": k.PROFILE_INVALID,
    "tools_allow_duplicate": k.PROFILE_INVALID,
    "tools_allow_unsorted": k.PROFILE_INVALID,
    "int_640_digits": k.READER_UNSUPPORTED,
    "int_641_digits": k.READER_UNSUPPORTED,
    "int_5000_digits": k.READER_UNSUPPORTED,
    "int_641_digits_not_canonical": k.READER_UNSUPPORTED,
    "string_5000_digits": ["read", "write"],
    "depth_64": ["read", "write"],
    "depth_65": k.READER_UNSUPPORTED,
    "depth_3000": k.READER_UNSUPPORTED,
    "brackets_and_escapes_in_string": ["read", "write"],
    "many_short_numbers_700_digits": ["read", "write"],
    "fraction_641_digits": k.READER_UNSUPPORTED,
    "escape_then_641_digits": k.READER_UNSUPPORTED,
}
READER_REASON = {
    "int_i64_min_minus_1": "integer_out_of_range",
    "int_u64_max_plus_1": "integer_out_of_range",
    "int_pow2_200": "integer_out_of_range",
    "int_640_digits": "integer_out_of_range",
    "int_641_digits": "number_digits_over_capacity",
    "int_5000_digits": "number_digits_over_capacity",
    "int_641_digits_not_canonical": "number_digits_over_capacity",
    "depth_65": "depth_over_capacity",
    "depth_3000": "depth_over_capacity",
    "fraction_641_digits": "number_digits_over_capacity",
    "escape_then_641_digits": "number_digits_over_capacity",
}


def outcome(vector):
    expect = vector["expect"]
    if "refusal" in expect:
        return expect["refusal"]
    if vector["kind"] == "producer":
        return json.loads(expect["member"])["allow"]
    return expect["allow"]


class VectorTests(unittest.TestCase):
    def setUp(self):
        self.vectors = {v["name"]: v for v in fx.build()["vectors"]}

    def test_committed_vectors_equal_regenerated(self):
        self.assertEqual(fx.OUT.read_bytes(), fx.render())

    def test_every_vector_has_a_hand_written_expectation(self):
        names = {n for n, v in self.vectors.items() if v["kind"] == "producer"}
        self.assertEqual(names, set(PRODUCER_EXPECT))
        names = {n for n, v in self.vectors.items() if v["kind"] == "reader"}
        self.assertEqual(names, set(READER_EXPECT))

    def test_producer_outcomes_and_provenance(self):
        for name, (provenance, expected, reason) in PRODUCER_EXPECT.items():
            with self.subTest(name):
                self.assertEqual(self.vectors[name]["provenance"], provenance)
                self.assertEqual(outcome(self.vectors[name]), expected)
                self.assertEqual(self.vectors[name]["expect"].get("reason"), reason)

    def test_reader_outcomes(self):
        for name, expected in READER_EXPECT.items():
            with self.subTest(name):
                self.assertEqual(outcome(self.vectors[name]), expected)
                self.assertEqual(self.vectors[name]["expect"].get("reason"), READER_REASON.get(name))

    def test_non_empty_allow_is_never_live(self):
        for v in self.vectors.values():
            if v["kind"] == "producer" and "member" in v["expect"]:
                allow = json.loads(v["expect"]["member"])["allow"]
                self.assertEqual(v["provenance"], v["input"]["mode"], v["name"])
                self.assertTrue(v["provenance"] == "synthetic" or not allow, v["name"])

    def test_produced_members_are_read_back(self):
        for v in self.vectors.values():
            if v["kind"] == "producer" and "member" in v["expect"]:
                member = json.loads(v["expect"]["member"])
                body = fx._canon({"other": 0, "tools": member})
                self.assertEqual(k.read_tools(body)["allow"], member["allow"])
                self.assertEqual(k.canonical_bytes(member).decode("ascii"), v["expect"]["member"])


class SchemaAgreementTests(unittest.TestCase):
    def test_schema_and_reader_agree_on_every_tools_member(self):
        import jsonschema
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        validator = jsonschema.Draft202012Validator(schema)
        for name, body, _ in fx.reader_cases():
            try:
                tools = json.loads(body.decode("utf-8"))["tools"]
            except (UnicodeDecodeError, ValueError, KeyError, TypeError):
                continue
            with self.subTest(name):
                try:
                    k.check_member(tools)
                    reader_ok = True
                except k.Refusal:
                    reader_ok = False
                schema_ok = validator.is_valid(tools)
                # Ascending order is the one rule JSON Schema cannot state; there the schema is weaker.
                if name == "tools_allow_unsorted":
                    self.assertEqual((schema_ok, reader_ok), (True, False))
                else:
                    self.assertEqual(schema_ok, reader_ok)

    def test_schema_vocabulary_is_the_module_vocabulary(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(tuple(schema["properties"]["allow"]["items"]["enum"]), k.VOCABULARY)
        self.assertEqual(schema["properties"]["profile"]["const"], k.PROFILE)


class GuardTests(unittest.TestCase):
    """Switch one guard off; the named vector must change outcome."""

    def body(self, name):
        return dict((n, (b, e)) for n, b, e in fx.reader_cases())[name]

    def assert_turns(self, name, patch_target, replacement):
        body, envelope = self.body(name)
        with self.assertRaises(k.Refusal):
            k.read_tools(body, envelope=envelope)
        with mock.patch.object(k, patch_target, replacement):
            try:
                k.read_tools(body, envelope=envelope)
            except k.Refusal as exc:
                self.fail(f"{name} still refused with the guard off: {exc}")

    def test_capacity_guard(self):
        body, _ = self.body("int_641_digits")
        with mock.patch.object(k, "_check_capacity", lambda text: None), self.assertRaises(k.Refusal) as ctx:
            k.read_tools(body)
        self.assertEqual(ctx.exception.reason, "integer_out_of_range")
        self.assert_turns("depth_65", "_check_capacity", lambda text: None)

    def test_body_size_guard(self):
        body, _ = self.body("rw")
        self.assertEqual(k.read_tools(body)["allow"], ["read", "write"])
        with mock.patch.object(k, "MAX_BODY_BYTES", len(body) - 1), self.assertRaises(k.Refusal) as ctx:
            k.read_tools(body)
        self.assertEqual((ctx.exception.code, ctx.exception.reason), (k.READER_UNSUPPORTED, "body_over_capacity"))
        with mock.patch.object(k, "MAX_BODY_BYTES", len(body)):
            self.assertEqual(k.read_tools(body)["allow"], ["read", "write"])

    def test_digit_capacity_at_the_cap_with_a_wide_range(self):
        wide = (-(10**k.MAX_INT_DIGITS - 1), 10**k.MAX_INT_DIGITS - 1)
        body, _ = self.body("int_640_digits")
        self.assertEqual(k.read_tools(body, int_range=wide)["allow"], ["read", "write"])
        with self.assertRaises(ValueError):
            k.read_tools(body, int_range=(0, 10**k.MAX_INT_DIGITS))

    def test_capacity_codes_do_not_depend_on_the_runtime(self):
        """Same codes with the lowest integer-string limit and a low recursion limit, in a separate interpreter."""
        import os
        import subprocess
        names = ["int_640_digits", "int_641_digits", "int_5000_digits", "depth_64", "depth_65", "depth_3000", "string_5000_digits"]
        probe = (
            "import base64,json,sys; sys.setrecursionlimit(250); sys.path.insert(0, sys.argv[1])\n"
            "import kc2_tools_profile as k\n"
            "out = {}\n"
            "for name, body in json.load(sys.stdin).items():\n"
            "    try:\n"
            "        out[name] = k.read_tools(base64.b64decode(body))['allow']\n"
            "    except k.Refusal as exc:\n"
            "        out[name] = [exc.code, exc.reason]\n"
            "print(json.dumps(out))\n"
        )
        env = dict(os.environ, PYTHONINTMAXSTRDIGITS="640")
        bodies = {n: base64.b64encode(b).decode("ascii") for n, b, e in fx.reader_cases() if n in names}
        run = subprocess.run([sys.executable, "-B", "-c", probe, str(Path(__file__).resolve().parent)], input=json.dumps(bodies),
                             capture_output=True, text=True, env=env, check=True)
        here, vectors = {}, {v["name"]: v for v in fx.build()["vectors"]}
        for name in names:
            vector = vectors[name]["expect"]
            here[name] = vector["allow"] if "allow" in vector else [vector["refusal"], vector.get("reason")]
        self.assertEqual(json.loads(run.stdout), here)

    def test_canonical_form_guard(self):
        self.assert_turns("whitespace", "canonical_bytes", lambda v: self.body("whitespace")[0])

    def test_integer_capability_guard(self):
        self.assert_turns("int_pow2_200", "DEFAULT_INT_RANGE", (-(2**300), 2**300))

    def test_order_and_vocabulary_guards(self):
        self.assert_turns("tools_allow_unsorted", "check_member", lambda m: list(m["allow"]))
        self.assert_turns("tools_allow_shell", "VOCABULARY", ("edit", "grep", "read", "shell", "write"))

    def test_envelope_guard(self):
        body, _ = self.body("rw")
        self.assertEqual(k.read_tools(body, envelope=None)["allow"], ["read", "write"])
        with self.assertRaises(k.Refusal) as ctx:
            k.read_tools(body, envelope={"allow": ["read", "write"], "profile": k.PROFILE, "x": 1})
        self.assertEqual(ctx.exception.code, k.PROFILE_INVALID)

    def test_live_mode_guard(self):
        args = dict(subject=fx.SUBJECT, policy_ref=fx.GOOD, resolver=fx.synthetic_resolver)
        with self.assertRaises(k.Refusal) as ctx:
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="live", **args)
        self.assertEqual((ctx.exception.code, ctx.exception.reason), (k.POLICY_SOURCE_UNRESOLVED, "no_admitted_policy_source"))
        out = k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", **args)
        self.assertEqual((out["provenance"], out["authority"]), ("synthetic", "NOT_MEASURED"))

    def test_policy_guards(self):
        """Each policy check, switched off, lets its vector through."""
        good = dict(subject=fx.SUBJECT, resolver=fx.synthetic_resolver)
        stale = {"digest": fx.D1, "revision": "synthetic-policy@r1", "subject": fx.SUBJECT}
        with self.assertRaises(k.Refusal):
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS + ["synthetic-policy@r1"], mode="synthetic", policy_ref=stale, **good)
        stale_ok = dict(fx.SYNTHETIC_POLICIES["synthetic-policy@r1"], current_revision="synthetic-policy@r1")
        out = k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS + ["synthetic-policy@r1"], mode="synthetic", policy_ref=stale,
                                  subject=fx.SUBJECT, resolver=lambda ref: stale_ok)
        self.assertEqual(out["member"]["allow"], ["read"])
        with self.assertRaises(k.Refusal) as ctx:
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", policy_ref=fx.GOOD, subject=fx.SUBJECT,
                                resolver=lambda ref: "not a record")
        self.assertEqual(ctx.exception.reason, "policy_reference_unresolved")
        with self.assertRaises(k.Refusal) as ctx:
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", policy_ref=fx.GOOD, subject=None,
                                resolver=fx.synthetic_resolver)
        self.assertEqual(ctx.exception.reason, "subject_missing")

    def test_local_checks_precede_lookup(self):
        """A missing subject, a foreign or invalid reference and a missing reference never reach the resolver."""
        calls = []
        spy = lambda ref: calls.append(ref) or fx.synthetic_resolver(ref)  # noqa: E731
        cases = [
            (fx.GOOD, None, "subject_missing"),
            (fx.GOOD, "", "subject_missing"),
            (dict(fx.GOOD, subject="foreign-subject"), fx.SUBJECT, "policy_foreign"),
            (dict(fx.GOOD, scope="all"), fx.SUBJECT, "policy_reference_invalid"),
            (None, fx.SUBJECT, "policy_missing"),
        ]
        for ref, subject, reason in cases:
            with self.subTest(reason), self.assertRaises(k.Refusal) as ctx:
                k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", subject=subject, policy_ref=ref, resolver=spy)
            self.assertEqual((ctx.exception.code, ctx.exception.reason), (k.POLICY_SOURCE_UNRESOLVED, reason))
        self.assertEqual(calls, [])
        out = k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", subject=fx.SUBJECT, policy_ref=fx.GOOD, resolver=spy)
        self.assertEqual((out["member"]["allow"], len(calls)), (["read"], 1))

    def test_unavailable_resolver_is_a_typed_refusal(self):
        """Declared unavailability maps to policy_reference_unresolved without the error text; defects propagate."""
        for exc in (k.PolicySourceUnavailable("secret-host:5432 refused"), TimeoutError("secret-host timed out")):
            def resolver(ref, exc=exc):
                raise exc
            with self.subTest(type(exc).__name__), self.assertRaises(k.Refusal) as ctx:
                k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", subject=fx.SUBJECT, policy_ref=fx.GOOD,
                                    resolver=resolver)
            self.assertEqual((ctx.exception.code, ctx.exception.reason), (k.POLICY_SOURCE_UNRESOLVED, "policy_reference_unresolved"))
            self.assertNotIn("secret-host", str(ctx.exception))
            self.assertNotIn("secret-host", json.dumps(ctx.exception.as_dict()))

        def defect(ref):
            raise RuntimeError("programmer defect")
        with self.assertRaises(RuntimeError):
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="synthetic", subject=fx.SUBJECT, policy_ref=fx.GOOD, resolver=defect)
        with self.assertRaises(k.Refusal) as ctx:
            k.emit_tools_member(["read"], fx.SYNTHETIC_REVISIONS, mode="live", subject=fx.SUBJECT, policy_ref=fx.GOOD,
                                resolver=fx.synthetic_resolver)
        self.assertEqual(ctx.exception.reason, "no_admitted_policy_source")

    def test_input_type_guards(self):
        """Programmer-API inputs of the wrong type are refused, not coerced."""
        for value in ({1: 0}, {"a": "x\ud800"}):
            with self.subTest(value=repr(value)), self.assertRaises(k.Refusal) as ctx:
                k.canonical_bytes(value)
            self.assertEqual(ctx.exception.code, k.CANONICAL_INVALID)
        with self.assertRaises(k.Refusal) as ctx:
            k.read_tools('{"tools":{"allow":[],"profile":"arcanada-kc2-tools/v1"}}')
        self.assertEqual(ctx.exception.code, k.CANONICAL_INVALID)
        with self.assertRaises(k.Refusal) as ctx:
            k.check_member({"allow": {"read": 1}, "profile": k.PROFILE})
        self.assertIn("not a list of strings", ctx.exception.detail)
        good = dict(subject=fx.SUBJECT, policy_ref=fx.GOOD, resolver=fx.synthetic_resolver)
        with self.assertRaises(k.Refusal) as ctx:
            k.emit_tools_member(("read",), fx.SYNTHETIC_REVISIONS, mode="synthetic", **good)
        self.assertEqual(ctx.exception.code, k.PROFILE_INVALID)
        with self.assertRaises(ValueError):
            k.emit_tools_member([], [], mode="production")

    def test_deny_all_needs_no_policy_and_grants_nothing(self):
        out = k.emit_tools_member([], [], mode="live")
        self.assertEqual((out["member"]["allow"], out["provenance"], out["authority"]), ([], "live", "NOT_MEASURED"))


class ResultScopeTests(unittest.TestCase):
    def test_reader_result_keeps_unmeasured_parts_unmeasured(self):
        body, _ = dict((n, (b, e)) for n, b, e in fx.reader_cases())["rw"]
        result = k.read_tools(body)
        self.assertEqual(result["body_members"], "NOT_MEASURED")
        self.assertEqual(result["grant"], "NOT_MEASURED")

    def test_cli_exit_codes(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        with tempfile.TemporaryDirectory() as tmp:
            good, bad = Path(tmp, "good"), Path(tmp, "bad")
            good.write_bytes(fx._canon({"tools": {"allow": [], "profile": k.PROFILE}}))
            bad.write_bytes(b'{"tools": {}}')
            with redirect_stdout(io.StringIO()):
                self.assertEqual(k.main([str(good)]), 0)
                self.assertEqual(k.main([str(bad)]), 1)


if __name__ == "__main__":
    unittest.main()
