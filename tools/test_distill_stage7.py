#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for Stage 7 distillation (`distill_prepare`, `distill_extract`, `distill_check`).

All fixtures are invented for this repository (synthetic harbor-beacon manual).
No external book text, real package IDs, or private ontology schemas appear here.
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book_package as cbp  # noqa: E402
import distill_check as dchk  # noqa: E402
import distill_common as dc  # noqa: E402
import distill_extract as dext  # noqa: E402
import distill_prepare as dprep  # noqa: E402

PKG_ID = "synthetic-harbor-manual"
WORK_ID = "work.synthetic-harbor-manual"
EDN_ID = "ed.synthetic-harbor-manual.en"
REP_ID = "rep.synthetic-harbor-manual.pdf"
SRC_BYTES = b"%PDF-1.4\n% Synthetic harbor manual invented for Stage 7 unit tests.\n"
SRC_SHA = hashlib.sha256(SRC_BYTES).hexdigest()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _page_anchor(page: int) -> dict:
    return {
        "kind": "page_bbox",
        "representation_id": REP_ID,
        "source_sha256": SRC_SHA,
        "page": page,
        "bbox": [10, 20, 400, 120],
        "bbox_origin": "top_left",
        "bbox_unit": "pt",
    }


def _facets(kind: str) -> dict:
    unk = lambda: {"state": "unknown", "reason": "not annotated in synthetic fixture"}  # noqa: E731
    return {
        "representation_modes": {"state": "known", "value": ["text"]},
        "content_kinds": {"state": "known", "value": [kind]},
        "discourse_functions": unk(),
        "aboutness": {"state": "known", "value": ["harbor beacon operations"]},
        "source_position": {"state": "known", "value": "asserts"},
        "semantic_operators": {"state": "not_applicable", "reason": "no operators"},
        "assessment_refs": {"state": "known", "value": ["review.synthetic.harbor"]},
        "governance_refs": {"state": "known", "value": []},
    }


def _obj(oid: str, kind: str, page: int, text: str, content_kind: str = "procedure") -> dict:
    return {
        "schema": "KCBookObject/v2",
        "object_id": oid,
        "package_id": PKG_ID,
        "work_id": WORK_ID,
        "edition_id": EDN_ID,
        "object_kind": kind,
        "text": text,
        "text_language": "en",
        "origin": "author_statement",
        "presented_as_author": True,
        "evidence": [_page_anchor(page)],
        "semantic_facets": _facets(content_kind),
        "status": "reviewed",
        "kc2_admission": "not_measured",
    }


def build_synthetic_package(root: Path) -> tuple[Path, str]:
    """Write a valid synthetic `book-package/2` with TOC, two chapters, bibliography, and index."""
    root.mkdir(parents=True, exist_ok=True)
    objects = [
        _obj(
            "obj.toc.1",
            "other_structure",
            1,
            "Table of Contents\nChapter 1 Watch Duties ........ 2\nChapter 2 Lamp Maintenance ........ 4\n",
            "structure_configuration",
        ),
        _obj(
            "obj.ch1.head",
            "other_structure",
            2,
            "# Chapter 1 Watch Duties",
            "structure_configuration",
        ),
        _obj(
            "obj.ch1.role",
            "concept",
            2,
            "The Beacon Warden holds responsibility for night signal continuity across the outer channel.",
            "definition",
        ),
        _obj(
            "obj.ch1.comp",
            "claim",
            2,
            "A qualified watch operator demonstrates fault isolation under zero-visibility fog within five minutes.",
            "constraint_norm",
        ),
        _obj(
            "obj.ch1.skill",
            "procedure",
            3,
            "Measure battery terminal voltage with a calibrated meter before switching the auxiliary relay.",
            "procedure",
        ),
        _obj(
            "obj.ch1.constraint",
            "claim",
            3,
            "Never energize the main xenon lamp while the housing latch remains open.",
            "constraint_norm",
        ),
        _obj(
            "obj.ch2.head",
            "other_structure",
            4,
            "# Chapter 2 Lamp Maintenance",
            "structure_configuration",
        ),
        _obj(
            "obj.ch2.blueprint",
            "procedure",
            4,
            "Lamp swap procedure: isolate breaker, verify cold glass, replace cartridge, close latch, and log test flash.",
            "procedure",
        ),
        _obj(
            "obj.ch2.criterion",
            "claim",
            5,
            "The swap succeeds only when the beacon emits three consecutive flashes at the nominal four-second cadence.",
            "observation_measurement",
        ),
        _obj(
            "obj.ch2.role.dup",
            "concept",
            5,
            "During lamp swap, the Beacon Warden signs the maintenance log after verifying signal continuity.",
            "definition",
        ),
        _obj(
            "obj.bib.1",
            "other_structure",
            6,
            "Bibliography\nA. Mariner, Synthetic Signal Optics, 1998.",
            "structure_configuration",
        ),
        _obj(
            "obj.bib.2",
            "other_structure",
            6,
            "B. Keeper, Harbor Relay Handbooks, 2004.",
            "structure_configuration",
        ),
        _obj(
            "obj.idx.1",
            "other_structure",
            7,
            "Index\nBeacon Warden, 2, 5\nLamp swap, 4, 5\nXenon lamp, 3\n",
            "structure_configuration",
        ),
    ]

    doc_bytes = b"# Synthetic Harbor Beacon Manual\n\nInvented text for Stage 7 tests.\n"
    readable_bytes = doc_bytes
    jl = lambda rows: ("\n".join(json.dumps(r, sort_keys=True, separators=(",", ":")) for r in rows) + "\n").encode("utf-8")  # noqa: E731
    objects_bytes = jl(objects)
    relations_bytes = b""
    edits_bytes = b""
    quality = {
        "schema": "KCBookQuality/v2",
        "package_id": PKG_ID,
        "extraction": {
            "status": "pass",
            "units_expected": 7,
            "units_seen": 7,
            "checks": [{"check_id": "chk.pages", "result": "pass", "method": "synthetic page count check"}],
            "cer": {"metric_status": "not_measured", "value": None},
        },
        "semantics": {
            "status": "reviewed",
            "objects_count": len(objects),
            "relations_count": 0,
            "review": {
                "review_id": "review.synthetic.harbor",
                "reviewer_type": "blind_agent",
                "reviewer_id": "synthetic.reviewer",
                "producer_id": "synthetic.producer",
                "independence_basis": "synthetic identity separation for unit tests",
                "reviewed_at": "2026-12-01T00:00:00Z",
                "sample_size": len(objects),
                "result": "supported",
                "object_ids": [o["object_id"] for o in objects],
                "relation_ids": [],
                "objects_sha256": _sha(objects_bytes),
                "relations_sha256": _sha(relations_bytes),
                "readable_sha256": _sha(readable_bytes),
            },
        },
        "kc2_admission": "not_measured",
    }
    quality_bytes = json.dumps(quality, indent=1, sort_keys=True).encode("utf-8") + b"\n"
    manifest = {
        "schema": "KCBookPackageManifest/v2",
        "validation_profile": "book-package/2",
        "package_id": PKG_ID,
        "release_id": "r1",
        "created_at": "2026-12-01T00:00:00Z",
        "work": {"work_id": WORK_ID, "title": "Synthetic Harbor Beacon Manual"},
        "edition": {"edition_id": EDN_ID, "language": "en", "kind": "original"},
        "representation": {
            "representation_id": REP_ID,
            "format": "pdf",
            "source_sha256": SRC_SHA,
            "size_bytes": len(SRC_BYTES),
            "integrity": "verified",
            "completeness": "full",
            "integrity_check": {
                "method": "synthetic digest check",
                "observer": "synthetic.observer",
                "checked_at": "2026-12-01T00:00:00Z",
                "expected_sha256": SRC_SHA,
                "observed_sha256": SRC_SHA,
            },
        },
        "related_works": [],
        "rights": {
            "license_class": "author_open",
            "holder": "Knowledge Contract Arcana contributors",
            "license": "CC-BY-4.0",
            "publishable_layers": ["document_md", "readable_md", "knowledge", "quality"],
        },
        "components": {
            "document_md": {
                "path": "document.md",
                "sha256": _sha(doc_bytes),
                "input_sha256": SRC_SHA,
                "tool": "synthetic-ocr",
                "tool_version": "0.0.0",
                "contains_generated_text": False,
            },
            "readable_md": {
                "path": "readable.md",
                "sha256": _sha(readable_bytes),
                "contains_generated_text": False,
            },
            "edits": {"path": "edits.jsonl", "sha256": _sha(edits_bytes), "count": 0},
            "objects": {"path": "objects.jsonl", "sha256": _sha(objects_bytes), "count": len(objects)},
            "relations": {"path": "relations.jsonl", "sha256": _sha(relations_bytes), "count": 0},
            "quality": {"path": "quality.json", "sha256": _sha(quality_bytes)},
        },
        "tooling": [{"tool": "synthetic-ocr", "tool_version": "0.0.0"}],
        "package_status": "knowledge_ready",
        "kc2_admission": "not_measured",
    }
    manifest_bytes = json.dumps(manifest, indent=1, sort_keys=True).encode("utf-8") + b"\n"

    for name, data in {
        "document.md": doc_bytes,
        "readable.md": readable_bytes,
        "edits.jsonl": edits_bytes,
        "objects.jsonl": objects_bytes,
        "relations.jsonl": relations_bytes,
        "quality.json": quality_bytes,
        "manifest.json": manifest_bytes,
    }.items():
        (root / name).write_bytes(data)

    return root, _sha(manifest_bytes)


def valid_items_for_ch1_and_ch2() -> tuple[list[dict], list[dict]]:
    """Invented valid candidate items covering all 6 artifact types plus one duplicate Role."""
    ch1_items = [
        {
            "artifact_type": "Role",
            "name": "Beacon Warden",
            "status": "candidate",
            "source_force": "description",
            "summary": "Holds responsibility for night signal continuity across the outer channel.",
            "omitted_fields": ["escalation_target"],
            "evidence": [
                {
                    "object_id": "obj.ch1.role",
                    "page": 2,
                    "quote": "The Beacon Warden holds responsibility for night signal continuity across the outer channel.",
                }
            ],
        },
        {
            "artifact_type": "Competency",
            "name": "Fog Fault Isolation",
            "status": "candidate",
            "source_force": "required",
            "summary": "Fault isolation under zero-visibility fog within five minutes.",
            "omitted_fields": ["certification_level"],
            "evidence": [
                {
                    "object_id": "obj.ch1.comp",
                    "page": 2,
                    "quote": "demonstrates fault isolation under zero-visibility fog within five minutes.",
                }
            ],
        },
        {
            "artifact_type": "Skill",
            "name": "Measure Battery Terminal Voltage",
            "status": "candidate",
            "source_force": "required",
            "summary": "Measure battery terminal voltage with a calibrated meter before switching the auxiliary relay.",
            "omitted_fields": [],
            "evidence": [
                {
                    "object_id": "obj.ch1.skill",
                    "page": 3,
                    "quote": "Measure battery terminal voltage with a calibrated meter before switching the auxiliary relay.",
                }
            ],
        },
        {
            "artifact_type": "Constraint",
            "name": "Closed Latch Before Lamp Energization",
            "status": "candidate",
            "source_force": "required",
            "summary": "Never energize the main xenon lamp while the housing latch remains open.",
            "omitted_fields": ["exception_authority"],
            "evidence": [
                {
                    "object_id": "obj.ch1.constraint",
                    "page": 3,
                    "quote": "Never energize the main xenon lamp while the housing latch remains open.",
                }
            ],
        },
    ]
    ch2_items = [
        {
            "artifact_type": "Blueprint",
            "name": "Lamp Swap Procedure",
            "status": "candidate",
            "source_force": "required",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Isolate breaker, verify cold glass, replace cartridge, close latch, and log test flash.",
            "omitted_fields": ["rollback_branch"],
            "steps": [
                {
                    "step_id": "step-1",
                    "text": "Isolate breaker before servicing the lamp housing.",
                    "evidence": {
                        "object_id": "obj.ch2.blueprint",
                        "page": 4,
                        "quote": "isolate breaker",
                    },
                },
                {
                    "step_id": "step-2",
                    "text": "Verify cold glass and replace the cartridge.",
                    "evidence": {
                        "object_id": "obj.ch2.blueprint",
                        "page": 4,
                        "quote": "verify cold glass, replace cartridge",
                    },
                },
                {
                    "step_id": "step-3",
                    "text": "Close the latch and log the test flash.",
                    "evidence": {
                        "object_id": "obj.ch2.blueprint",
                        "page": 4,
                        "quote": "close latch, and log test flash.",
                    },
                },
            ],
            "evidence": [
                {
                    "object_id": "obj.ch2.blueprint",
                    "page": 4,
                    "quote": "isolate breaker, verify cold glass, replace cartridge, close latch, and log test flash.",
                }
            ],
        },
        {
            "artifact_type": "SuccessCriterion",
            "name": "Three Consecutive Nominal Flashes",
            "status": "candidate",
            "source_force": "required",
            "summary": "Beacon emits three consecutive flashes at the nominal four-second cadence.",
            "omitted_fields": [],
            "evidence": [
                {
                    "object_id": "obj.ch2.criterion",
                    "page": 5,
                    "quote": "beacon emits three consecutive flashes at the nominal four-second cadence.",
                }
            ],
        },
        {
            # True duplicate Role (different case + extra whitespace, identical summary) to test within-book deduplication
            "artifact_type": "Role",
            "name": "  beacon   warden ",
            "status": "candidate",
            "source_force": "description",
            "summary": "Holds responsibility for night signal continuity across the outer channel.",
            "omitted_fields": ["backup_role"],
            "evidence": [
                {
                    "object_id": "obj.ch2.role.dup",
                    "page": 5,
                    "quote": "the Beacon Warden signs the maintenance log after verifying signal continuity.",
                }
            ],
        },
    ]
    return ch1_items, ch2_items


def _snapshot_dir(directory: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(directory.iterdir()) if p.is_file()}


class DistillStage7Tests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="distill-s7-test-"))
        self.pkg_dir, self.manifest_digest = build_synthetic_package(self.tmp / "pkg")

    def test_synthetic_fixture_is_valid_book_package_v2(self) -> None:
        self.assertEqual(cbp.check_package(self.pkg_dir), [])

    def test_prepare_drops_front_back_matter_and_is_byte_identical_twice(self) -> None:
        out1 = self.tmp / "prep1"
        out2 = self.tmp / "prep2"
        m1 = dprep.prepare_package(self.pkg_dir, out1, max_chars=500, max_objects=10)
        m2 = dprep.prepare_package(self.pkg_dir, out2, max_chars=500, max_objects=10)

        self.assertEqual(m1, m2)
        self.assertEqual(_snapshot_dir(out1), _snapshot_dir(out2))

        dropped_ids = {d["object_id"]: d["reason"] for d in m1["dropped_objects"]}
        self.assertEqual(dropped_ids["obj.toc.1"], "toc")
        self.assertEqual(dropped_ids["obj.bib.1"], "bibliography")
        self.assertEqual(dropped_ids["obj.bib.2"], "bibliography_continuation")
        self.assertEqual(dropped_ids["obj.idx.1"], "index")
        self.assertEqual(m1["emitted_sections"], 2)

        # Ensure dropped objects do not appear in any brief
        for brief_info in m1["briefs"]:
            brief = json.loads((out1 / brief_info["file"]).read_text(encoding="utf-8"))
            brief_oids = {o["object_id"] for o in brief["objects"]}
            self.assertFalse(brief_oids & set(dropped_ids))

    def test_prepare_refuses_writing_inside_source_package(self) -> None:
        with self.assertRaises(dc.DistillError) as ctx:
            dprep.prepare_package(self.pkg_dir, self.pkg_dir / "out")
        self.assertEqual(ctx.exception.code, "DISTILL-OUTPUT-PATH")

    def test_prepare_sections_filter(self) -> None:
        out = self.tmp / "prep-sec1"
        m = dprep.prepare_package(self.pkg_dir, out, sections_filter={1})
        self.assertEqual(m["total_sections"], 2)
        self.assertEqual(m["emitted_sections"], 1)
        self.assertTrue((out / "brief-0001.json").exists())
        self.assertFalse((out / "brief-0002.json").exists())

    def _build_valid_extracts(self, prep_dir: Path, ext_dir: Path, tokens_measured: bool = False) -> None:
        dprep.prepare_package(self.pkg_dir, prep_dir)
        ch1_items, ch2_items = valid_items_for_ch1_and_ch2()
        ext_dir.mkdir(parents=True, exist_ok=True)
        for idx, items in enumerate((ch1_items, ch2_items), 1):
            brief = json.loads((prep_dir / f"brief-{idx:04d}.json").read_text(encoding="utf-8"))
            raw_resp = json.dumps({"items": items}, sort_keys=True).encode("utf-8")
            env = dext.build_extract_envelope(
                brief=brief,
                raw_response_bytes=raw_resp,
                model_id="synthetic-helper",
                input_tokens=400 if tokens_measured else "NOT_MEASURED",
                output_tokens=200 if tokens_measured else "NOT_MEASURED",
            )
            (ext_dir / f"extract-{idx:04d}.json").write_bytes(dc.canonical_json_bytes(env))

    def test_extract_batch_stats_and_whole_book_estimate(self) -> None:
        prep_dir = self.tmp / "prep-stats"
        ext_dir = self.tmp / "ext-stats"
        self._build_valid_extracts(prep_dir, ext_dir, tokens_measured=True)
        stats = dext.aggregate_extract_stats([ext_dir / "extract-0001.json"], total_book_sections=10)
        self.assertEqual(stats["sections_run"], 1)
        self.assertEqual(stats["input_tokens"], 400)
        self.assertEqual(stats["output_tokens"], 200)
        self.assertEqual(stats["whole_book_estimate"]["estimated_input_tokens"], 4000)
        self.assertEqual(stats["whole_book_estimate"]["estimated_output_tokens"], 2000)

        ext_nm = self.tmp / "ext-nm"
        self._build_valid_extracts(self.tmp / "prep-nm", ext_nm, tokens_measured=False)
        stats_nm = dext.aggregate_extract_stats([ext_nm / "extract-0001.json"], total_book_sections=10)
        self.assertEqual(stats_nm["input_tokens"], "NOT_MEASURED")
        self.assertEqual(stats_nm["whole_book_estimate"]["estimated_input_tokens"], "NOT_MEASURED")
        self.assertGreater(stats_nm["input_bytes"], 0)
        self.assertGreater(stats_nm["output_bytes"], 0)

    def test_check_valid_deduplicates_receipts_and_is_byte_identical_twice(self) -> None:
        prep_dir = self.tmp / "prep-ok"
        ext_dir = self.tmp / "ext-ok"
        self._build_valid_extracts(prep_dir, ext_dir, tokens_measured=False)

        out1 = self.tmp / "chk1"
        out2 = self.tmp / "chk2"
        rc1, rep1 = dchk.check_distillation(self.pkg_dir, ext_dir, out1)
        rc2, rep2 = dchk.check_distillation(self.pkg_dir, ext_dir, out2)

        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        self.assertEqual(rep1, rep2)
        self.assertEqual(_snapshot_dir(out1), _snapshot_dir(out2))

        self.assertEqual(rep1["items_raw"], 7)
        self.assertEqual(rep1["items_deduplicated"], 6)
        self.assertEqual(rep1["duplicates_joined"], 1)
        self.assertEqual(rep1["omitted_fields_total"], 5)
        self.assertEqual(rep1["items_by_type"], {t: 1 for t in dc.ARTIFACT_TYPES})

        # Verify Beacon Warden merged both evidence anchors
        cands = [json.loads(line) for line in (out1 / "candidates.jsonl").read_text(encoding="utf-8").splitlines()]
        warden = next(c for c in cands if c["artifact_type"] == "Role")
        self.assertEqual({e["object_id"] for e in warden["evidence"]}, {"obj.ch1.role", "obj.ch2.role.dup"})
        self.assertEqual(warden["omitted_fields"], ["backup_role", "escalation_target"])

        # Verify stage-receipt.json validates strictly against schemas/pipeline-receipt.schema.json
        receipt = json.loads((out1 / "stage-receipt.json").read_text(encoding="utf-8"))
        schema = json.loads(dc.PIPELINE_RECEIPT_SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator(schema, format_checker=dchk._RECEIPT_FORMAT_CHECKER).validate(receipt)
        self.assertEqual(receipt["outcome"], "done")
        self.assertEqual(receipt["kc2_admission"], "not_measured")

    def _mutate_first_item_and_check(self, mutate_fn) -> tuple[int, dict, Path]:
        prep_dir = self.tmp / "prep-mut"
        ext_dir = self.tmp / "ext-mut"
        self._build_valid_extracts(prep_dir, ext_dir)
        p = ext_dir / "extract-0001.json"
        env = json.loads(p.read_text(encoding="utf-8"))
        mutate_fn(env)
        p.write_bytes(dc.canonical_json_bytes(env))
        out_dir = self.tmp / f"chk-mut-{abs(hash(str(mutate_fn))) % 100000}"
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, out_dir)
        return rc, rep, out_dir

    def test_refuses_invented_quote(self) -> None:
        rc, rep, out_dir = self._mutate_first_item_and_check(
            lambda env: env["items"][0]["evidence"][0].__setitem__(
                "quote", "The Beacon Warden commands every vessel entering the southern estuary."
            )
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-QUOTE-MISMATCH:") for p in rep["problems"]), rep["problems"])
        self.assertFalse((out_dir / "candidates.jsonl").exists())
        receipt = json.loads((out_dir / "stage-receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["outcome"], "refused")
        self.assertEqual(receipt["outputs"], [])

    def test_refuses_quote_over_25_words(self) -> None:
        long_quote = " ".join(["word"] * 26)
        rc, rep, _ = self._mutate_first_item_and_check(
            lambda env: env["items"][0]["evidence"][0].__setitem__("quote", long_quote)
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-QUOTE-LEN:") for p in rep["problems"]), rep["problems"])

    def test_refuses_wrong_page(self) -> None:
        rc, rep, out_dir = self._mutate_first_item_and_check(
            lambda env: env["items"][0]["evidence"][0].__setitem__("page", 99)
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-PAGE:") for p in rep["problems"]), rep["problems"])
        self.assertFalse((out_dir / "candidates.jsonl").exists())

    def test_refuses_unknown_object_id(self) -> None:
        rc, rep, _ = self._mutate_first_item_and_check(
            lambda env: env["items"][0]["evidence"][0].__setitem__("object_id", "obj.nonexistent")
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-OBJECT:") for p in rep["problems"]), rep["problems"])

    def test_refuses_wrong_digest(self) -> None:
        rc, rep, out_dir = self._mutate_first_item_and_check(
            lambda env: env.__setitem__("manifest_digest", "0" * 64)
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-DIGEST:") for p in rep["problems"]), rep["problems"])
        self.assertFalse((out_dir / "candidates.jsonl").exists())

        # Also test --manifest-digest mismatch
        prep_dir = self.tmp / "prep-dig"
        ext_dir = self.tmp / "ext-dig"
        self._build_valid_extracts(prep_dir, ext_dir)
        rc2, rep2 = dchk.check_distillation(
            self.pkg_dir, ext_dir, self.tmp / "chk-dig", expected_manifest_digest="f" * 64
        )
        self.assertEqual(rc2, 1)
        self.assertTrue(any(p.startswith("DISTILL-DIGEST:") for p in rep2["problems"]))

    def test_refuses_status_approved(self) -> None:
        rc, rep, out_dir = self._mutate_first_item_and_check(
            lambda env: env["items"][0].__setitem__("status", "approved")
        )
        self.assertEqual(rc, 1)
        self.assertTrue(any(p.startswith("DISTILL-STATUS:") for p in rep["problems"]), rep["problems"])
        self.assertFalse((out_dir / "candidates.jsonl").exists())

    def test_refuses_tampered_objects_file(self) -> None:
        tampered_pkg = self.tmp / "pkg-tampered"
        build_synthetic_package(tampered_pkg)
        (tampered_pkg / "objects.jsonl").write_bytes(b'{"tampered": true}\n')
        with self.assertRaises(dc.DistillError) as ctx:
            dc.load_book_package(tampered_pkg)
        self.assertEqual(ctx.exception.code, "DISTILL-DIGEST")

    def test_external_schema_file_and_dir_binding(self) -> None:
        prep_dir = self.tmp / "prep-sch"
        ext_dir = self.tmp / "ext-sch"
        self._build_valid_extracts(prep_dir, ext_dir)

        # Single external schema file requiring `summary` string
        single_schema = self.tmp / "external-v2.schema.json"
        single_schema.write_text(
            json.dumps(
                {
                    "$schema": "https://json-schema.org/draft/2020-12/schema",
                    "type": "object",
                    "required": ["artifact_type", "name", "status", "summary", "evidence"],
                    "properties": {
                        "summary": {"type": "string", "minLength": 5},
                    },
                }
            ),
            encoding="utf-8",
        )
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, self.tmp / "chk-sch-ok", schema_path=single_schema)
        self.assertEqual(rc, 0, rep["problems"])
        self.assertTrue(rep["external_schema_checked"])

        # Schema directory with per-type schemas where Role requires `required_extra_field`
        schema_dir = self.tmp / "external-schemas-dir"
        schema_dir.mkdir()
        for atype in dc.ARTIFACT_TYPES:
            req = ["artifact_type", "name", "status", "evidence"]
            if atype == "Role":
                req.append("required_extra_field")
            (schema_dir / f"{atype.lower()}.schema.json").write_text(
                json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "required": req}),
                encoding="utf-8",
            )
        rc_bad, rep_bad = dchk.check_distillation(
            self.pkg_dir, ext_dir, self.tmp / "chk-sch-fail", schema_path=schema_dir
        )
        self.assertEqual(rc_bad, 1)
        self.assertTrue(any(p.startswith("DISTILL-SCHEMA:") for p in rep_bad["problems"]), rep_bad["problems"])

    def test_redact_quotes_replaces_quote_with_sha256(self) -> None:
        prep_dir = self.tmp / "prep-red"
        ext_dir = self.tmp / "ext-red"
        self._build_valid_extracts(prep_dir, ext_dir)
        out_dir = self.tmp / "chk-red"
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, out_dir, redact_quotes=True)
        self.assertEqual(rc, 0)
        self.assertTrue(rep["quotes_redacted"])
        cands = [json.loads(line) for line in (out_dir / "candidates.jsonl").read_text(encoding="utf-8").splitlines()]
        for cand in cands:
            for ev in cand["evidence"]:
                self.assertNotIn("quote", ev)
                self.assertRegex(ev["quote_sha256"], r"^[0-9a-f]{64}$")
                self.assertIn("object_id", ev)
                self.assertIn("page", ev)

    def test_cli_entrypoints_end_to_end(self) -> None:
        prep_dir = self.tmp / "cli-prep"
        ext_dir = self.tmp / "cli-ext"
        out_dir = self.tmp / "cli-chk"
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(dprep.main(["--package", str(self.pkg_dir), "--out", str(prep_dir)]), 0)
        self.assertIn("DISTILL_PREPARE_PASS", buf.getvalue())

        # Render prompt and record extract via CLI
        prompt_path = self.tmp / "cli-prompt.txt"
        raw_resp = self.tmp / "cli-resp.json"
        ch1_items, _ = valid_items_for_ch1_and_ch2()
        raw_resp.write_text(json.dumps({"items": ch1_items}), encoding="utf-8")
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            self.assertEqual(
                dext.main(["render", "--brief", str(prep_dir / "brief-0001.json"), "--out", str(prompt_path)]), 0
            )
            self.assertEqual(
                dext.main(
                    [
                        "record",
                        "--brief",
                        str(prep_dir / "brief-0001.json"),
                        "--response",
                        str(raw_resp),
                        "--out",
                        str(ext_dir / "extract-0001.json"),
                    ]
                ),
                0,
            )
            self.assertEqual(
                dchk.main(["--package", str(self.pkg_dir), "--extracts", str(ext_dir), "--out", str(out_dir)]),
                0,
            )
        self.assertIn("DISTILL_CHECK_PASS", buf2.getvalue())


def build_synthetic_normative_package(root: Path) -> tuple[Path, str]:
    """Write a valid synthetic `book-package/2` with book-level disclaimer, table columns, and steps."""
    root.mkdir(parents=True, exist_ok=True)
    doc_md = (
        '<a id="p0001"></a>\n\n'
        "# Synthetic Harbor Watch Handbook\n\n"
        "## Scope and Conventions\n\n"
        "This handbook describes recommended harbor watch practices. "
        "Station illustrations are purely advisory: examples are not mandatory for compliance, and crews may adopt alternative local methods. "
        "Row placement inside station tables carries no prescribed execution sequence.\n\n"
        '<a id="p0002"></a>\n\n'
        "## Chapter 1 Watch Rules\n\n"
        "Watch operators should inspect the horn compressor before fog watch begins.\n\n"
        '<a id="p0003"></a>\n\n'
        "## Chapter 2 Reference Table\n\n"
        "See Table 1 for tasks and notional implementation examples.\n\n"
        '<a id="p0004"></a>\n\n'
        "## Chapter 3 Shutdown Sequence\n\n"
        "First cut auxiliary power. Second bleed the ballast valve.\n"
    )
    doc_bytes = doc_md.encode("utf-8")
    readable_bytes = doc_bytes

    table_text = (
        "| Practice | Task | Notional Implementation Examples | Notes |\n"
        "|---|---|---|---|\n"
        "| Maintain Fog Horn (FH.1) | FH.1.1: Inspect the horn compressor before fog watch begins. "
        "| Example 1: Log compressor oil pressure at the start of every shift. "
        "Example 2: Inspect the bronze switch contacts. "
        "| Standard logbook entry. |\n"
        "| Maintain Lantern (LT.1) | LT.1.1: Verify lens alignment on watch handover. "
        "| Example 1: Check prism clamping screws with a torque gauge. "
        "| Example 3: Polish the outer brass bezel with dry cloth. |\n"
    )
    prose_with_example_heading = (
        "## Relay Checks\n\n"
        "Watch operators should check the relay hourly before midnight.\n\n"
        "### Examples\n\n"
        "Record relay coil temperature in the blue binder at the top of the hour.\n"
    )
    objects = [
        _obj(
            "obj.norm.head1",
            "other_structure",
            2,
            "# Chapter 1 Watch Rules",
            "structure_configuration",
        ),
        _obj(
            "obj.norm.prose",
            "claim",
            2,
            prose_with_example_heading,
            "constraint_norm",
        ),
        _obj(
            "obj.norm.table",
            "table",
            3,
            table_text,
            "structure_configuration",
        ),
        _obj(
            "obj.norm.head3",
            "other_structure",
            4,
            "# Chapter 3 Shutdown Sequence",
            "structure_configuration",
        ),
        _obj(
            "obj.norm.step1",
            "procedure",
            4,
            "Step 1: Cut auxiliary power at the main breaker panel before opening the cabinet.",
            "procedure",
        ),
        _obj(
            "obj.norm.step2",
            "procedure",
            4,
            "Step 2: Bleed the ballast valve until the pressure dial reads zero.",
            "procedure",
        ),
        _obj(
            "obj.norm.desc",
            "concept",
            4,
            "The harbor tower uses a twin-filament lantern housing mounted on a cast-iron pedestal.",
            "definition",
        ),
    ]

    jl = lambda rows: ("\n".join(json.dumps(r, sort_keys=True, separators=(",", ":")) for r in rows) + "\n").encode("utf-8")  # noqa: E731
    objects_bytes = jl(objects)
    relations_bytes = b""
    edits_bytes = b""
    quality = {
        "schema": "KCBookQuality/v2",
        "package_id": PKG_ID,
        "extraction": {
            "status": "pass",
            "units_expected": 4,
            "units_seen": 4,
            "checks": [{"check_id": "chk.pages", "result": "pass", "method": "synthetic page count check"}],
            "cer": {"metric_status": "not_measured", "value": None},
        },
        "semantics": {
            "status": "reviewed",
            "objects_count": len(objects),
            "relations_count": 0,
            "review": {
                "review_id": "review.synthetic.harbor",
                "reviewer_type": "blind_agent",
                "reviewer_id": "synthetic.reviewer",
                "producer_id": "synthetic.producer",
                "independence_basis": "synthetic identity separation for unit tests",
                "reviewed_at": "2026-12-01T00:00:00Z",
                "sample_size": len(objects),
                "result": "supported",
                "object_ids": [o["object_id"] for o in objects],
                "relation_ids": [],
                "objects_sha256": _sha(objects_bytes),
                "relations_sha256": _sha(relations_bytes),
                "readable_sha256": _sha(readable_bytes),
            },
        },
        "kc2_admission": "not_measured",
    }
    quality_bytes = json.dumps(quality, indent=1, sort_keys=True).encode("utf-8") + b"\n"
    manifest = {
        "schema": "KCBookPackageManifest/v2",
        "validation_profile": "book-package/2",
        "package_id": PKG_ID,
        "release_id": "r1",
        "created_at": "2026-12-01T00:00:00Z",
        "work": {"work_id": WORK_ID, "title": "Synthetic Harbor Watch Handbook"},
        "edition": {"edition_id": EDN_ID, "language": "en", "kind": "original"},
        "representation": {
            "representation_id": REP_ID,
            "format": "pdf",
            "source_sha256": SRC_SHA,
            "size_bytes": len(SRC_BYTES),
            "integrity": "verified",
            "completeness": "full",
            "integrity_check": {
                "method": "synthetic digest check",
                "observer": "synthetic.observer",
                "checked_at": "2026-12-01T00:00:00Z",
                "expected_sha256": SRC_SHA,
                "observed_sha256": SRC_SHA,
            },
        },
        "related_works": [],
        "rights": {
            "license_class": "author_open",
            "holder": "Knowledge Contract Arcana contributors",
            "license": "CC-BY-4.0",
            "publishable_layers": ["document_md", "readable_md", "knowledge", "quality"],
        },
        "components": {
            "document_md": {
                "path": "document.md",
                "sha256": _sha(doc_bytes),
                "input_sha256": SRC_SHA,
                "tool": "synthetic-ocr",
                "tool_version": "0.0.0",
                "contains_generated_text": False,
            },
            "readable_md": {
                "path": "readable.md",
                "sha256": _sha(readable_bytes),
                "contains_generated_text": False,
            },
            "edits": {"path": "edits.jsonl", "sha256": _sha(edits_bytes), "count": 0},
            "objects": {"path": "objects.jsonl", "sha256": _sha(objects_bytes), "count": len(objects)},
            "relations": {"path": "relations.jsonl", "sha256": _sha(relations_bytes), "count": 0},
            "quality": {"path": "quality.json", "sha256": _sha(quality_bytes)},
        },
        "tooling": [{"tool": "synthetic-ocr", "tool_version": "0.0.0"}],
        "package_status": "knowledge_ready",
        "kc2_admission": "not_measured",
    }
    manifest_bytes = json.dumps(manifest, indent=1, sort_keys=True).encode("utf-8") + b"\n"
    for name, data in {
        "document.md": doc_bytes,
        "readable.md": readable_bytes,
        "edits.jsonl": edits_bytes,
        "objects.jsonl": objects_bytes,
        "relations.jsonl": relations_bytes,
        "quality.json": quality_bytes,
        "manifest.json": manifest_bytes,
    }.items():
        (root / name).write_bytes(data)
    return root, _sha(manifest_bytes)


class DistillStage7NormativeForceTests(unittest.TestCase):
    """Tests for normative-force, place-vs-force, Blueprint steps/order, name conflicts, and book notes."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="distill-s7b-test-"))
        self.pkg_dir, self.manifest_digest = build_synthetic_normative_package(self.tmp / "pkg")
        self.prep_dir = self.tmp / "prep"
        self.prep_manifest = dprep.prepare_package(self.pkg_dir, self.prep_dir)
        self.briefs = [
            json.loads((self.prep_dir / entry["file"]).read_text(encoding="utf-8"))
            for entry in self.prep_manifest["briefs"]
        ]
        self.brief1 = self.briefs[0]

    def _brief_for_items(self, items: list[dict]) -> dict:
        wanted: set[str] = set()
        for item in items:
            for ev in item.get("evidence", []):
                if isinstance(ev, dict) and isinstance(ev.get("object_id"), str):
                    wanted.add(ev["object_id"])
            for st in item.get("steps", []):
                if isinstance(st, dict) and isinstance(st.get("evidence"), dict):
                    oid = st["evidence"].get("object_id")
                    if isinstance(oid, str):
                        wanted.add(oid)
        for brief in self.briefs:
            oids = {o["object_id"] for o in brief["objects"]}
            if wanted and wanted <= oids:
                return brief
        return self.brief1

    def _run_check(self, items: list[dict], tag: str) -> tuple[int, dict, Path]:
        ext_dir = self.tmp / f"ext-{tag}"
        ext_dir.mkdir(parents=True, exist_ok=True)
        raw_resp = json.dumps({"items": items}, sort_keys=True).encode("utf-8")
        env = dext.build_extract_envelope(
            brief=self._brief_for_items(items),
            raw_response_bytes=raw_resp,
            model_id="synthetic-helper",
        )
        (ext_dir / "extract-0001.json").write_bytes(dc.canonical_json_bytes(env))
        out_dir = self.tmp / f"chk-{tag}"
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, out_dir)
        return rc, rep, out_dir

    def test_synthetic_normative_fixture_is_valid_book_package_v2(self) -> None:
        self.assertEqual(cbp.check_package(self.pkg_dir), [])

    def test_refuses_missing_or_invalid_source_force(self) -> None:
        base_item = {
            "artifact_type": "Skill",
            "name": "Inspect Horn Compressor",
            "status": "candidate",
            "summary": "Inspect the horn compressor before fog watch begins.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Inspect the horn compressor before fog watch begins.",
                }
            ],
        }
        rc_missing, rep_missing, _ = self._run_check([base_item], "missing-force")
        self.assertEqual(rc_missing, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_missing["problems"]), rep_missing["problems"])

        bad_item = dict(base_item, source_force="mandatory")
        rc_bad, rep_bad, _ = self._run_check([bad_item], "bad-force")
        self.assertEqual(rc_bad, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_bad["problems"]), rep_bad["problems"])

    def test_refuses_constraint_and_success_criterion_with_non_normative_force(self) -> None:
        for atype in ("Constraint", "SuccessCriterion"):
            for force in ("example", "description", "unknown"):
                item = {
                    "artifact_type": atype,
                    "name": f"Test {atype} {force}",
                    "status": "candidate",
                    "source_force": force,
                    "summary": "Twin-filament lantern housing mounted on a cast-iron pedestal.",
                    "evidence": [
                        {
                            "object_id": "obj.norm.desc",
                            "page": 4,
                            "quote": "twin-filament lantern housing mounted on a cast-iron pedestal.",
                        }
                    ],
                }
                rc, rep, _ = self._run_check([item], f"forbid-{atype}-{force}")
                self.assertEqual(rc, 1, f"{atype} with {force} should be refused")
                self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep["problems"]), rep["problems"])

    def test_recommended_constraint_must_keep_should(self) -> None:
        ev = [
            {
                "object_id": "obj.norm.prose",
                "page": 2,
                "quote": "Watch operators should check the relay hourly before midnight.",
            }
        ]
        # Upgraded to "must" -> refused
        item_must = {
            "artifact_type": "Constraint",
            "name": "Hourly Relay Check",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Watch operators must check the relay hourly before midnight.",
            "evidence": ev,
        }
        rc_must, rep_must, _ = self._run_check([item_must], "rec-must")
        self.assertEqual(rc_must, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_must["problems"]), rep_must["problems"])

        # Bare imperative without "should" -> refused
        item_imp = {
            "artifact_type": "Constraint",
            "name": "Hourly Relay Check",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Check the relay hourly before midnight.",
            "evidence": ev,
        }
        rc_imp, rep_imp, _ = self._run_check([item_imp], "rec-imp")
        self.assertEqual(rc_imp, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_imp["problems"]), rep_imp["problems"])

        # Keeps "should" -> accepted
        item_ok = {
            "artifact_type": "Constraint",
            "name": "Hourly Relay Check",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Watch operators should check the relay hourly before midnight.",
            "evidence": ev,
        }
        rc_ok, rep_ok, _ = self._run_check([item_ok], "rec-ok")
        self.assertEqual(rc_ok, 0, rep_ok["problems"])

    def test_example_skill_or_step_requires_word_example_in_text(self) -> None:
        ev = [
            {
                "object_id": "obj.norm.table",
                "page": 3,
                "quote": "Inspect the bronze switch contacts.",
            }
        ]
        skill_bad = {
            "artifact_type": "Skill",
            "name": "Inspect Bronze Switch Contacts",
            "status": "candidate",
            "source_force": "example",
            "summary": "Inspect the bronze switch contacts.",
            "evidence": ev,
        }
        rc_bad, rep_bad, _ = self._run_check([skill_bad], "ex-skill-bad")
        self.assertEqual(rc_bad, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_bad["problems"]), rep_bad["problems"])

        skill_ok = dict(skill_bad, summary="Example: inspect the bronze switch contacts.")
        rc_ok, rep_ok, _ = self._run_check([skill_ok], "ex-skill-ok")
        self.assertEqual(rc_ok, 0, rep_ok["problems"])

        # Blueprint step with source_force: example must also say "example"
        bp_bad_step = {
            "artifact_type": "Blueprint",
            "name": "Example Watch Maintenance",
            "status": "candidate",
            "source_force": "example",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Example watch maintenance sequence.",
            "steps": [
                {
                    "step_id": "step-1",
                    "text": "Example: log compressor oil pressure at the start of every shift.",
                    "source_force": "example",
                    "evidence": {
                        "object_id": "obj.norm.table",
                        "page": 3,
                        "quote": "Log compressor oil pressure at the start of every shift.",
                    },
                },
                {
                    "step_id": "step-2",
                    "text": "Inspect the bronze switch contacts.",
                    "source_force": "example",
                    "evidence": {
                        "object_id": "obj.norm.table",
                        "page": 3,
                        "quote": "Inspect the bronze switch contacts.",
                    },
                },
            ],
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Log compressor oil pressure at the start of every shift.",
                }
            ],
        }
        rc_bp_bad, rep_bp_bad, _ = self._run_check([bp_bad_step], "ex-step-bad")
        self.assertEqual(rc_bp_bad, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE:") for p in rep_bp_bad["problems"]), rep_bp_bad["problems"])

        bp_ok_step = json.loads(json.dumps(bp_bad_step))
        bp_ok_step["steps"][1]["text"] = "Example: inspect the bronze switch contacts."
        rc_bp_ok, rep_bp_ok, _ = self._run_check([bp_ok_step], "ex-step-ok")
        self.assertEqual(rc_bp_ok, 0, rep_bp_ok["problems"])

    def test_place_vs_force_refuses_example_column_or_mark_claiming_required_or_recommended(self) -> None:
        # 1. Table "Notional Implementation Examples" column claiming required
        col_req = {
            "artifact_type": "Skill",
            "name": "Log Compressor Oil Pressure",
            "status": "candidate",
            "source_force": "required",
            "summary": "Log compressor oil pressure at the start of every shift.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Log compressor oil pressure at the start of every shift.",
                }
            ],
        }
        rc1, rep1, _ = self._run_check([col_req], "place-col-req")
        self.assertEqual(rc1, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE-PLACE:") for p in rep1["problems"]), rep1["problems"])

        # 2. Table "Notional Implementation Examples" column claiming recommended
        col_rec = dict(col_req, source_force="recommended")
        rc2, rep2, _ = self._run_check([col_rec], "place-col-rec")
        self.assertEqual(rc2, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE-PLACE:") for p in rep2["problems"]), rep2["problems"])

        # 3. Inline "Example 3:" mark inside another column ("Notes") claiming required
        inline_req = {
            "artifact_type": "Skill",
            "name": "Polish Outer Brass Bezel",
            "status": "candidate",
            "source_force": "required",
            "summary": "Polish the outer brass bezel with dry cloth.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Polish the outer brass bezel with dry cloth.",
                }
            ],
        }
        rc3, rep3, _ = self._run_check([inline_req], "place-inline-req")
        self.assertEqual(rc3, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE-PLACE:") for p in rep3["problems"]), rep3["problems"])

        # 4. Prose under "### Examples" heading claiming required
        heading_req = {
            "artifact_type": "Skill",
            "name": "Record Relay Coil Temperature",
            "status": "candidate",
            "source_force": "required",
            "summary": "Record relay coil temperature in the blue binder.",
            "evidence": [
                {
                    "object_id": "obj.norm.prose",
                    "page": 2,
                    "quote": "Record relay coil temperature in the blue binder at the top of the hour.",
                }
            ],
        }
        rc4, rep4, _ = self._run_check([heading_req], "place-heading-req")
        self.assertEqual(rc4, 1)
        self.assertTrue(any(p.startswith("DISTILL-FORCE-PLACE:") for p in rep4["problems"]), rep4["problems"])

        # 5. Control: quote in Task column of the SAME table claiming recommended -> PASS
        task_ok = {
            "artifact_type": "Skill",
            "name": "Inspect Horn Compressor",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Inspect the horn compressor before fog watch begins.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Inspect the horn compressor before fog watch begins.",
                }
            ],
        }
        rc5, rep5, _ = self._run_check([task_ok], "place-task-ok")
        self.assertEqual(rc5, 0, rep5["problems"])

    def test_blueprint_requires_two_anchored_steps_and_source_order(self) -> None:
        step1 = {
            "step_id": "step-1",
            "text": "Cut auxiliary power at the main breaker panel.",
            "evidence": {
                "object_id": "obj.norm.step1",
                "page": 4,
                "quote": "Cut auxiliary power at the main breaker panel before opening the cabinet.",
            },
        }
        step2 = {
            "step_id": "step-2",
            "text": "Bleed the ballast valve until the pressure dial reads zero.",
            "evidence": {
                "object_id": "obj.norm.step2",
                "page": 4,
                "quote": "Bleed the ballast valve until the pressure dial reads zero.",
            },
        }
        bp_base = {
            "artifact_type": "Blueprint",
            "name": "Cabinet Shutdown Sequence",
            "status": "candidate",
            "source_force": "required",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Cut auxiliary power and bleed the ballast valve.",
            "evidence": [step1["evidence"]],
        }

        # Stepless -> refused
        rc0, rep0, _ = self._run_check([bp_base], "bp-stepless")
        self.assertEqual(rc0, 1)
        self.assertTrue(any(p.startswith("DISTILL-BLUEPRINT:") for p in rep0["problems"]), rep0["problems"])

        # 1-step -> refused
        rc1, rep1, _ = self._run_check([dict(bp_base, steps=[step1])], "bp-1step")
        self.assertEqual(rc1, 1)
        self.assertTrue(any(p.startswith("DISTILL-BLUEPRINT:") for p in rep1["problems"]), rep1["problems"])

        # Missing step anchor -> refused
        bad_step2 = {"step_id": "step-2", "text": "Bleed the ballast valve."}
        rc_no_ev, rep_no_ev, _ = self._run_check([dict(bp_base, steps=[step1, bad_step2])], "bp-no-step-ev")
        self.assertEqual(rc_no_ev, 1)
        self.assertTrue(any(p.startswith("DISTILL-BLUEPRINT:") for p in rep_no_ev["problems"]), rep_no_ev["problems"])

        # Reversed source order without unordered declaration -> refused
        rc_rev, rep_rev, _ = self._run_check([dict(bp_base, steps=[step2, step1])], "bp-rev")
        self.assertEqual(rc_rev, 1)
        self.assertTrue(any(p.startswith("DISTILL-BLUEPRINT-ORDER:") for p in rep_rev["problems"]), rep_rev["problems"])

        # Unordered without source_order_note -> refused
        rc_un_no_note, rep_un_no_note, _ = self._run_check(
            [dict(bp_base, steps=[step2, step1], order_meaning="unordered")], "bp-un-no-note"
        )
        self.assertEqual(rc_un_no_note, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-BLUEPRINT:") for p in rep_un_no_note["problems"]), rep_un_no_note["problems"]
        )

        # Ordered in source order -> PASS
        rc_ok, rep_ok, _ = self._run_check([dict(bp_base, steps=[step1, step2])], "bp-ok")
        self.assertEqual(rc_ok, 0, rep_ok["problems"])

        # Reversed WITH order_meaning="unordered" AND source_order_note -> PASS
        rc_un_ok, rep_un_ok, _ = self._run_check(
            [
                dict(
                    bp_base,
                    steps=[step2, step1],
                    order_meaning="unordered",
                    source_order_note={
                        "page": 1,
                        "quote": "Row placement inside station tables carries no prescribed execution sequence.",
                    },
                )
            ],
            "bp-un-ok",
        )
        self.assertEqual(rc_un_ok, 0, rep_un_ok["problems"])

    def test_same_name_different_summary_reported_not_silently_joined(self) -> None:
        item_a = {
            "artifact_type": "Skill",
            "name": "Watch Handover Check",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Inspect the horn compressor before fog watch begins.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Inspect the horn compressor before fog watch begins.",
                }
            ],
        }
        item_b = {
            "artifact_type": "Skill",
            "name": "  watch   handover check ",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Verify lens alignment on watch handover.",
            "evidence": [
                {
                    "object_id": "obj.norm.table",
                    "page": 3,
                    "quote": "Verify lens alignment on watch handover.",
                }
            ],
        }
        rc, rep, out_dir = self._run_check([item_a, item_b], "name-conflict")
        self.assertEqual(rc, 0, rep["problems"])
        self.assertEqual(rep["duplicates_joined"], 0)
        self.assertEqual(rep["items_deduplicated"], 2)
        self.assertEqual(rep["name_conflicts_count"], 1)
        self.assertEqual(len(rep["name_conflicts"]), 1)
        self.assertEqual(rep["name_conflicts"][0]["normalized_name"], "watch handover check")
        cands = [json.loads(line) for line in (out_dir / "candidates.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(cands), 2)

    def test_prepare_includes_book_note_in_every_brief_and_prompt(self) -> None:
        self.assertIsNotNone(self.prep_manifest.get("book_note"))
        self.assertEqual(self.prep_manifest["book_note"]["page"], 1)
        self.assertIn("examples are not mandatory for compliance", self.prep_manifest["book_note"]["text"])
        for entry in self.prep_manifest["briefs"]:
            brief = json.loads((self.prep_dir / entry["file"]).read_text(encoding="utf-8"))
            self.assertEqual(brief.get("book_note"), self.prep_manifest["book_note"])
            prompt = dext.render_prompt(brief)
            self.assertIn("examples are not mandatory for compliance", prompt)
            self.assertIn("page 1", prompt.lower())

        # Explicit --book-note-page / --book-note-text override (verified against package)
        out_exp = self.tmp / "prep-explicit-note"
        explicit_text = "Station illustrations are purely advisory: examples are not mandatory for compliance, and crews may adopt alternative local methods."
        m_exp = dprep.prepare_package(
            self.pkg_dir,
            out_exp,
            book_note_page=1,
            book_note_text=explicit_text,
        )
        self.assertEqual(m_exp["book_note"]["selection"], "explicit")
        self.assertEqual(m_exp["book_note"]["text"], explicit_text)

        # Fabricated book note must be refused
        with self.assertRaises(dc.DistillError) as ctx:
            dprep.prepare_package(
                self.pkg_dir,
                self.tmp / "prep-bad-note",
                book_note_page=1,
                book_note_text="This disclaimer text does not exist anywhere on page 1.",
            )
        self.assertEqual(ctx.exception.code, "DISTILL-BOOK-NOTE")

    def test_redact_quotes_also_redacts_blueprint_steps_and_order_note(self) -> None:
        item = {
            "artifact_type": "Blueprint",
            "name": "Unordered Shutdown",
            "status": "candidate",
            "source_force": "required",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Shutdown steps whose order is stated as non-binding.",
            "order_meaning": "unordered",
            "source_order_note": {
                "page": 1,
                "quote": "Row placement inside station tables carries no prescribed execution sequence.",
            },
            "steps": [
                {
                    "step_id": "step-1",
                    "text": "Bleed the ballast valve.",
                    "evidence": {
                        "object_id": "obj.norm.step2",
                        "page": 4,
                        "quote": "Bleed the ballast valve until the pressure dial reads zero.",
                    },
                },
                {
                    "step_id": "step-2",
                    "text": "Cut auxiliary power.",
                    "evidence": {
                        "object_id": "obj.norm.step1",
                        "page": 4,
                        "quote": "Cut auxiliary power at the main breaker panel before opening the cabinet.",
                    },
                },
            ],
            "evidence": [
                {
                    "object_id": "obj.norm.step1",
                    "page": 4,
                    "quote": "Cut auxiliary power at the main breaker panel before opening the cabinet.",
                }
            ],
        }
        ext_dir = self.tmp / "ext-red-bp"
        ext_dir.mkdir(parents=True, exist_ok=True)
        env = dext.build_extract_envelope(
            brief=self._brief_for_items([item]),
            raw_response_bytes=json.dumps({"items": [item]}, sort_keys=True).encode("utf-8"),
        )
        (ext_dir / "extract-0001.json").write_bytes(dc.canonical_json_bytes(env))
        out_dir = self.tmp / "chk-red-bp"
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, out_dir, redact_quotes=True)
        self.assertEqual(rc, 0, rep["problems"])
        cand = json.loads((out_dir / "candidates.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertNotIn("quote", cand["source_order_note"])
        self.assertRegex(cand["source_order_note"]["quote_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(cand["steps_complete"], "yes")
        for st in cand["steps"]:
            self.assertNotIn("quote", st["evidence"])
            self.assertRegex(st["evidence"]["quote_sha256"], r"^[0-9a-f]{64}$")


def build_synthetic_cross_section_package(root: Path) -> tuple[Path, str]:
    """Write a valid synthetic `book-package/2` with cross-page continuation tables and numbered steps."""
    root.mkdir(parents=True, exist_ok=True)
    doc_md = (
        '<a id="p0001"></a>\n\n'
        "# Synthetic Harbor Signal Procedures Manual\n\n"
        "## Scope and Conventions\n\n"
        "Examples are not mandatory for compliance. Row arrangement inside harbor tables carries no prescribed execution order.\n\n"
        '<a id="p0002"></a>\n\n'
        "## Table 1 Part A\n\n"
        "Fog horn practice FH.1 begins on page 2 and continues on page 3.\n\n"
        '<a id="p0003"></a>\n\n'
        "## Table 1 Part B\n\n"
        "FH.1 concludes here; lantern practice LT.2 and buoy practice BR.3 follow.\n\n"
        '<a id="p0004"></a>\n\n'
        "## Chapter 3 Calibration Walk\n\n"
        "Step 1 through Step 3 govern seasonal compass calibration.\n"
    )
    doc_bytes = doc_md.encode("utf-8")
    readable_bytes = doc_bytes

    tbl_page2 = (
        "| Practice | Task | Notes |\n"
        "|---|---|---|\n"
        "| Maintain Fog Horn (FH.1) | FH.1.1: Inspect the horn compressor intake filter before fog watch. | Daily check. |\n"
        "| | FH.1.2: Verify air receiver pressure gauge reads nominal bar. | Record reading. |\n"
    )
    tbl_page3 = (
        "| Practice | Task | Notes |\n"
        "|---|---|---|\n"
        "| | FH.1.3: Confirm watch officer signs off compressor readiness log. | Continuation row. |\n"
        "| Maintain Lantern (LT.2) | LT.2.1: Test primary filament continuity with multimeter. | Pre-dusk check. |\n"
        "| | LT.2.2: Inspect prism locking ring for salt corrosion. | Visual check. |\n"
        "| | | LT.2.3: Log spare bulb inventory count in harbor ledger. |\n"
        "| Maintain Buoy (BR.3) | BR.3.1: Check mooring shackle pin retention. | Monthly check. |\n"
        "| | BR.3.2: Confirm solar regulator charge indicator is green. | Monthly check. |\n"
    )
    objects = [
        _obj(
            "obj.cross.tbl1",
            "table",
            2,
            tbl_page2,
            "structure_configuration",
        ),
        _obj(
            "obj.cross.tbl2",
            "table",
            3,
            tbl_page3,
            "structure_configuration",
        ),
        _obj(
            "obj.cross.ch3.head",
            "other_structure",
            4,
            "# Chapter 3 Calibration Walk",
            "structure_configuration",
        ),
        _obj(
            "obj.cross.ch3.s1",
            "procedure",
            4,
            "Step 1: Align the pelorus sight with the eastern range mark.",
            "procedure",
        ),
        _obj(
            "obj.cross.ch3.s2",
            "procedure",
            4,
            "Step 2: Record magnetic bearing error across four cardinal headings.",
            "procedure",
        ),
        _obj(
            "obj.cross.ch3.s3",
            "procedure",
            4,
            "Step 3: Post the updated deviation card inside the wheelhouse.",
            "procedure",
        ),
    ]

    jl = lambda rows: ("\n".join(json.dumps(r, sort_keys=True, separators=(",", ":")) for r in rows) + "\n").encode("utf-8")  # noqa: E731
    objects_bytes = jl(objects)
    relations_bytes = b""
    edits_bytes = b""
    quality = {
        "schema": "KCBookQuality/v2",
        "package_id": PKG_ID,
        "extraction": {
            "status": "pass",
            "units_expected": 4,
            "units_seen": 4,
            "checks": [{"check_id": "chk.pages", "result": "pass", "method": "synthetic page count check"}],
            "cer": {"metric_status": "not_measured", "value": None},
        },
        "semantics": {
            "status": "reviewed",
            "objects_count": len(objects),
            "relations_count": 0,
            "review": {
                "review_id": "review.synthetic.harbor",
                "reviewer_type": "blind_agent",
                "reviewer_id": "synthetic.reviewer",
                "producer_id": "synthetic.producer",
                "independence_basis": "synthetic identity separation for unit tests",
                "reviewed_at": "2026-12-01T00:00:00Z",
                "sample_size": len(objects),
                "result": "supported",
                "object_ids": [o["object_id"] for o in objects],
                "relation_ids": [],
                "objects_sha256": _sha(objects_bytes),
                "relations_sha256": _sha(relations_bytes),
                "readable_sha256": _sha(readable_bytes),
            },
        },
        "kc2_admission": "not_measured",
    }
    quality_bytes = json.dumps(quality, indent=1, sort_keys=True).encode("utf-8") + b"\n"
    manifest = {
        "schema": "KCBookPackageManifest/v2",
        "validation_profile": "book-package/2",
        "package_id": PKG_ID,
        "release_id": "r1",
        "created_at": "2026-12-01T00:00:00Z",
        "work": {"work_id": WORK_ID, "title": "Synthetic Harbor Signal Procedures Manual"},
        "edition": {"edition_id": EDN_ID, "language": "en", "kind": "original"},
        "representation": {
            "representation_id": REP_ID,
            "format": "pdf",
            "source_sha256": SRC_SHA,
            "size_bytes": len(SRC_BYTES),
            "integrity": "verified",
            "completeness": "full",
            "integrity_check": {
                "method": "synthetic digest check",
                "observer": "synthetic.observer",
                "checked_at": "2026-12-01T00:00:00Z",
                "expected_sha256": SRC_SHA,
                "observed_sha256": SRC_SHA,
            },
        },
        "related_works": [],
        "rights": {
            "license_class": "author_open",
            "holder": "Knowledge Contract Arcana contributors",
            "license": "CC-BY-4.0",
            "publishable_layers": ["document_md", "readable_md", "knowledge", "quality"],
        },
        "components": {
            "document_md": {
                "path": "document.md",
                "sha256": _sha(doc_bytes),
                "input_sha256": SRC_SHA,
                "tool": "synthetic-ocr",
                "tool_version": "0.0.0",
                "contains_generated_text": False,
            },
            "readable_md": {
                "path": "readable.md",
                "sha256": _sha(readable_bytes),
                "contains_generated_text": False,
            },
            "edits": {"path": "edits.jsonl", "sha256": _sha(edits_bytes), "count": 0},
            "objects": {"path": "objects.jsonl", "sha256": _sha(objects_bytes), "count": len(objects)},
            "relations": {"path": "relations.jsonl", "sha256": _sha(relations_bytes), "count": 0},
            "quality": {"path": "quality.json", "sha256": _sha(quality_bytes)},
        },
        "tooling": [{"tool": "synthetic-ocr", "tool_version": "0.0.0"}],
        "package_status": "knowledge_ready",
        "kc2_admission": "not_measured",
    }
    manifest_bytes = json.dumps(manifest, indent=1, sort_keys=True).encode("utf-8") + b"\n"
    for name, data in {
        "document.md": doc_bytes,
        "readable.md": readable_bytes,
        "edits.jsonl": edits_bytes,
        "objects.jsonl": objects_bytes,
        "relations.jsonl": relations_bytes,
        "quality.json": quality_bytes,
        "manifest.json": manifest_bytes,
    }.items():
        (root / name).write_bytes(data)
    return root, _sha(manifest_bytes)


class DistillStage7CrossSectionBlueprintTests(unittest.TestCase):
    """Tests for neighbour context in briefs, neighbour non-quotability, and Blueprint steps_complete."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="distill-s7c-test-"))
        self.pkg_dir, self.manifest_digest = build_synthetic_cross_section_package(self.tmp / "pkg")
        # max_objects=1 forces tbl1 into sec-0001, tbl2 into sec-0002; use max_chars=700 to keep ch3 together or split cleanly
        self.prep_dir = self.tmp / "prep"
        self.prep_manifest = dprep.prepare_package(self.pkg_dir, self.prep_dir, max_chars=700, max_objects=4)
        self.brief1 = json.loads((self.prep_dir / "brief-0001.json").read_text(encoding="utf-8"))
        self.brief2 = json.loads((self.prep_dir / "brief-0002.json").read_text(encoding="utf-8"))
        self.brief3 = json.loads((self.prep_dir / "brief-0003.json").read_text(encoding="utf-8"))

    def _run_check_for_brief(self, brief: dict, items: list[dict], tag: str) -> tuple[int, dict, Path]:
        ext_dir = self.tmp / f"ext-{tag}"
        ext_dir.mkdir(parents=True, exist_ok=True)
        raw_resp = json.dumps({"items": items}, sort_keys=True).encode("utf-8")
        env = dext.build_extract_envelope(
            brief=brief,
            raw_response_bytes=raw_resp,
            model_id="synthetic-helper",
        )
        (ext_dir / "extract-0001.json").write_bytes(dc.canonical_json_bytes(env))
        out_dir = self.tmp / f"chk-{tag}"
        rc, rep = dchk.check_distillation(self.pkg_dir, ext_dir, out_dir)
        return rc, rep, out_dir

    def test_synthetic_cross_section_fixture_is_valid_book_package_v2(self) -> None:
        self.assertEqual(cbp.check_package(self.pkg_dir), [])
        self.assertEqual(self.prep_manifest["total_sections"], 3)

    def test_prepare_emits_neighbour_context_and_prompt_marks_not_to_be_quoted(self) -> None:
        # Section 1 has no previous neighbour, next neighbour exposes FH.1.3 from tbl2
        n1 = self.brief1.get("neighbour")
        self.assertIsInstance(n1, dict)
        self.assertEqual(n1["role"], "neighbour")
        self.assertIs(n1["quotable"], False)
        self.assertIsNone(n1["previous"])
        self.assertIsInstance(n1["next"], dict)
        self.assertEqual(n1["next"]["object_id"], "obj.cross.tbl2")
        self.assertIn("FH.1.3", n1["next"]["excerpt"])

        # Section 2 has previous (FH.1.2 from tbl1) and next (Chapter 3 heading/Step 1)
        n2 = self.brief2.get("neighbour")
        self.assertIsInstance(n2, dict)
        self.assertIs(n2["quotable"], False)
        self.assertEqual(n2["previous"]["object_id"], "obj.cross.tbl1")
        self.assertIn("FH.1.2", n2["previous"]["excerpt"])
        self.assertIn("Chapter 3 Calibration Walk", n2["next"]["excerpt"])

        # Section 3 has previous (BR.3.2 from tbl2) and no next
        n3 = self.brief3.get("neighbour")
        self.assertIsInstance(n3, dict)
        self.assertEqual(n3["previous"]["object_id"], "obj.cross.tbl2")
        self.assertIn("BR.3.2", n3["previous"]["excerpt"])
        self.assertIsNone(n3["next"])

        # Rendered prompt explicitly marks neighbour as read-only / do not quote and mentions steps_complete
        prompt1 = dext.render_prompt(self.brief1)
        self.assertIn("NEIGHBOUR", prompt1)
        self.assertIn("DO NOT QUOTE", prompt1)
        self.assertIn("FH.1.3", prompt1)
        self.assertIn("steps_complete", prompt1)
        self.assertIn("omitted_steps", prompt1)

        # Byte-identical across two prepare runs
        prep2 = self.tmp / "prep2"
        dprep.prepare_package(self.pkg_dir, prep2, max_chars=700, max_objects=4)
        self.assertEqual(_snapshot_dir(self.prep_dir), _snapshot_dir(prep2))

    def test_checker_refuses_quotes_from_neighbour_object_or_excerpt(self) -> None:
        # 1. Citing neighbour object_id directly from brief1 (obj.cross.tbl2 is neighbour.next)
        bad_neighbour_oid = {
            "artifact_type": "Skill",
            "name": "Confirm Compressor Readiness Signoff",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Confirm watch officer signs off compressor readiness log.",
            "evidence": [
                {
                    "object_id": "obj.cross.tbl2",
                    "page": 3,
                    "quote": "Confirm watch officer signs off compressor readiness log.",
                }
            ],
        }
        rc1, rep1, _ = self._run_check_for_brief(self.brief1, [bad_neighbour_oid], "neigh-oid-next")
        self.assertEqual(rc1, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-NEIGHBOUR-QUOTE:") for p in rep1["problems"]),
            rep1["problems"],
        )

        # 2. Citing previous neighbour object_id from brief2 (obj.cross.tbl1 is neighbour.previous)
        bad_prev_oid = {
            "artifact_type": "Skill",
            "name": "Verify Air Receiver Pressure",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Verify air receiver pressure gauge reads nominal bar.",
            "evidence": [
                {
                    "object_id": "obj.cross.tbl1",
                    "page": 2,
                    "quote": "Verify air receiver pressure gauge reads nominal bar.",
                }
            ],
        }
        rc2, rep2, _ = self._run_check_for_brief(self.brief2, [bad_prev_oid], "neigh-oid-prev")
        self.assertEqual(rc2, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-NEIGHBOUR-QUOTE:") for p in rep2["problems"]),
            rep2["problems"],
        )

        # 3. Citing section object_id (obj.cross.tbl1) with a quote copied from neighbour excerpt
        bad_copied_quote = {
            "artifact_type": "Skill",
            "name": "Confirm Compressor Readiness Signoff",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Confirm watch officer signs off compressor readiness log.",
            "evidence": [
                {
                    "object_id": "obj.cross.tbl1",
                    "page": 2,
                    "quote": "Confirm watch officer signs off compressor readiness log.",
                }
            ],
        }
        rc3, rep3, _ = self._run_check_for_brief(self.brief1, [bad_copied_quote], "neigh-copied-quote")
        self.assertEqual(rc3, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-NEIGHBOUR-QUOTE:") for p in rep3["problems"]),
            rep3["problems"],
        )

    def _fh1_partial_blueprint(self, **extra) -> dict:
        item = {
            "artifact_type": "Blueprint",
            "name": "Maintain Fog Horn (FH.1)",
            "status": "candidate",
            "source_force": "recommended",
            "summary": "Fog horn maintenance tasks FH.1.1 and FH.1.2 (continues on next page).",
            "steps": [
                {
                    "step_id": "fh-1-1",
                    "text": "FH.1.1: Inspect the horn compressor intake filter before fog watch.",
                    "evidence": {
                        "object_id": "obj.cross.tbl1",
                        "page": 2,
                        "quote": "FH.1.1: Inspect the horn compressor intake filter before fog watch.",
                    },
                },
                {
                    "step_id": "fh-1-2",
                    "text": "FH.1.2: Verify air receiver pressure gauge reads nominal bar.",
                    "evidence": {
                        "object_id": "obj.cross.tbl1",
                        "page": 2,
                        "quote": "FH.1.2: Verify air receiver pressure gauge reads nominal bar.",
                    },
                },
            ],
            "evidence": [
                {
                    "object_id": "obj.cross.tbl1",
                    "page": 2,
                    "quote": "Maintain Fog Horn (FH.1)",
                }
            ],
        }
        item.update(extra)
        return item

    def test_blueprint_requires_steps_complete_and_omitted_steps_consistency(self) -> None:
        # Missing steps_complete -> refused
        rc0, rep0, _ = self._run_check_for_brief(self.brief1, [self._fh1_partial_blueprint()], "bp-no-sc")
        self.assertEqual(rc0, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-BLUEPRINT-COMPLETE:") for p in rep0["problems"]),
            rep0["problems"],
        )

        # Invalid steps_complete -> refused
        rc_inv, rep_inv, _ = self._run_check_for_brief(
            self.brief1, [self._fh1_partial_blueprint(steps_complete="partial")], "bp-inv-sc"
        )
        self.assertEqual(rc_inv, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-BLUEPRINT-COMPLETE:") for p in rep_inv["problems"]),
            rep_inv["problems"],
        )

        # steps_complete="no" without omitted_steps -> refused
        rc_no_omit, rep_no_omit, _ = self._run_check_for_brief(
            self.brief1, [self._fh1_partial_blueprint(steps_complete="no", omitted_steps=[])], "bp-no-omit"
        )
        self.assertEqual(rc_no_omit, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-BLUEPRINT-COMPLETE:") for p in rep_no_omit["problems"]),
            rep_no_omit["problems"],
        )

        # steps_complete="yes" with non-empty omitted_steps -> refused
        br3_bad = {
            "artifact_type": "Blueprint",
            "name": "Maintain Buoy (BR.3)",
            "status": "candidate",
            "source_force": "recommended",
            "steps_complete": "yes",
            "omitted_steps": ["BR.3.9"],
            "summary": "Buoy maintenance tasks BR.3.1 and BR.3.2.",
            "steps": [
                {
                    "step_id": "br-3-1",
                    "text": "BR.3.1: Check mooring shackle pin retention.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "BR.3.1: Check mooring shackle pin retention.",
                    },
                },
                {
                    "step_id": "br-3-2",
                    "text": "BR.3.2: Confirm solar regulator charge indicator is green.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "BR.3.2: Confirm solar regulator charge indicator is green.",
                    },
                },
            ],
            "evidence": [{"object_id": "obj.cross.tbl2", "page": 3, "quote": "Maintain Buoy (BR.3)"}],
        }
        rc_contra, rep_contra, _ = self._run_check_for_brief(self.brief2, [br3_bad], "bp-yes-with-omit")
        self.assertEqual(rc_contra, 1)
        self.assertTrue(
            any(p.startswith("DISTILL-BLUEPRINT-COMPLETE:") for p in rep_contra["problems"]),
            rep_contra["problems"],
        )

    def test_blueprint_refuses_steps_complete_yes_when_numbered_sibling_in_neighbour_section(self) -> None:
        # FH.1.1 and FH.1.2 in brief1, FH.1.3 stands in neighbour.next (obj.cross.tbl2)
        rc_yes, rep_yes, _ = self._run_check_for_brief(
            self.brief1, [self._fh1_partial_blueprint(steps_complete="yes", omitted_steps=[])], "bp-neigh-yes"
        )
        self.assertEqual(rc_yes, 1)
        self.assertTrue(
            any("DISTILL-BLUEPRINT-COMPLETE:" in p and "FH.1.3" in p for p in rep_yes["problems"]),
            rep_yes["problems"],
        )

        # Declared steps_complete="no" with omitted_steps=["FH.1.3"] -> PASS
        rc_no, rep_no, _ = self._run_check_for_brief(
            self.brief1,
            [self._fh1_partial_blueprint(steps_complete="no", omitted_steps=["FH.1.3"])],
            "bp-neigh-no-ok",
        )
        self.assertEqual(rc_no, 0, rep_no["problems"])

        # Declared steps_complete="unknown" -> PASS
        rc_unk, rep_unk, _ = self._run_check_for_brief(
            self.brief1,
            [self._fh1_partial_blueprint(steps_complete="unknown", omitted_steps=[])],
            "bp-neigh-unk-ok",
        )
        self.assertEqual(rc_unk, 0, rep_unk["problems"])

    def test_blueprint_refuses_steps_complete_yes_when_numbered_sibling_in_same_section(self) -> None:
        # LT.2.1 and LT.2.2 in Task column, LT.2.3 shifted into Notes column of the SAME table obj.cross.tbl2
        lt2_bp = {
            "artifact_type": "Blueprint",
            "name": "Maintain Lantern (LT.2)",
            "status": "candidate",
            "source_force": "recommended",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Lantern maintenance tasks LT.2.1 and LT.2.2.",
            "steps": [
                {
                    "step_id": "lt-2-1",
                    "text": "Test primary filament continuity with multimeter.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "Test primary filament continuity with multimeter.",
                    },
                },
                {
                    "step_id": "lt-2-2",
                    "text": "Inspect prism locking ring for salt corrosion.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "Inspect prism locking ring for salt corrosion.",
                    },
                },
            ],
            "evidence": [{"object_id": "obj.cross.tbl2", "page": 3, "quote": "Maintain Lantern (LT.2)"}],
        }
        rc_same, rep_same, _ = self._run_check_for_brief(self.brief2, [lt2_bp], "bp-same-yes")
        self.assertEqual(rc_same, 1)
        self.assertTrue(
            any("DISTILL-BLUEPRINT-COMPLETE:" in p and "LT.2.3" in p for p in rep_same["problems"]),
            rep_same["problems"],
        )

        # Declared steps_complete="no" with omitted_steps=["LT.2.3"] -> PASS
        lt2_ok = dict(lt2_bp, steps_complete="no", omitted_steps=["LT.2.3"])
        rc_same_ok, rep_same_ok, _ = self._run_check_for_brief(self.brief2, [lt2_ok], "bp-same-no-ok")
        self.assertEqual(rc_same_ok, 0, rep_same_ok["problems"])

        # Control: BR.3 has ONLY BR.3.1 and BR.3.2 (no BR.3.3) -> steps_complete="yes" PASSES
        br3_ok = {
            "artifact_type": "Blueprint",
            "name": "Maintain Buoy (BR.3)",
            "status": "candidate",
            "source_force": "recommended",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Buoy maintenance tasks BR.3.1 and BR.3.2.",
            "steps": [
                {
                    "step_id": "br-3-1",
                    "text": "BR.3.1: Check mooring shackle pin retention.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "BR.3.1: Check mooring shackle pin retention.",
                    },
                },
                {
                    "step_id": "br-3-2",
                    "text": "BR.3.2: Confirm solar regulator charge indicator is green.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "BR.3.2: Confirm solar regulator charge indicator is green.",
                    },
                },
            ],
            "evidence": [{"object_id": "obj.cross.tbl2", "page": 3, "quote": "Maintain Buoy (BR.3)"}],
        }
        rc_br3, rep_br3, _ = self._run_check_for_brief(self.brief2, [br3_ok], "bp-br3-ok")
        self.assertEqual(rc_br3, 0, rep_br3["problems"])

    def test_blueprint_refuses_missing_labeled_step_in_same_section(self) -> None:
        # Chapter 3 has Step 1, Step 2, Step 3; Blueprint covering only Step 1 & Step 2 cannot claim steps_complete="yes"
        ch3_partial = {
            "artifact_type": "Blueprint",
            "name": "Calibration Walk",
            "status": "candidate",
            "source_force": "required",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Align pelorus sight and record magnetic bearing error.",
            "steps": [
                {
                    "step_id": "s1",
                    "text": "Step 1: Align the pelorus sight with the eastern range mark.",
                    "evidence": {
                        "object_id": "obj.cross.ch3.s1",
                        "page": 4,
                        "quote": "Step 1: Align the pelorus sight with the eastern range mark.",
                    },
                },
                {
                    "step_id": "s2",
                    "text": "Step 2: Record magnetic bearing error across four cardinal headings.",
                    "evidence": {
                        "object_id": "obj.cross.ch3.s2",
                        "page": 4,
                        "quote": "Step 2: Record magnetic bearing error across four cardinal headings.",
                    },
                },
            ],
            "evidence": [
                {
                    "object_id": "obj.cross.ch3.s1",
                    "page": 4,
                    "quote": "Step 1: Align the pelorus sight with the eastern range mark.",
                }
            ],
        }
        rc_s, rep_s, _ = self._run_check_for_brief(self.brief3, [ch3_partial], "bp-step3-missing")
        self.assertEqual(rc_s, 1)
        self.assertTrue(
            any("DISTILL-BLUEPRINT-COMPLETE:" in p and "Step 3" in p for p in rep_s["problems"]),
            rep_s["problems"],
        )

        # Including Step 3 -> PASS
        ch3_full = json.loads(json.dumps(ch3_partial))
        ch3_full["steps"].append(
            {
                "step_id": "s3",
                "text": "Step 3: Post the updated deviation card inside the wheelhouse.",
                "evidence": {
                    "object_id": "obj.cross.ch3.s3",
                    "page": 4,
                    "quote": "Step 3: Post the updated deviation card inside the wheelhouse.",
                },
            }
        )
        rc_full, rep_full, _ = self._run_check_for_brief(self.brief3, [ch3_full], "bp-step3-full")
        self.assertEqual(rc_full, 0, rep_full["problems"])

        # Backward scan: Blueprint covering Step 2 & Step 3 while omitting Step 1 -> refused
        ch3_missing_s1 = {
            "artifact_type": "Blueprint",
            "name": "Calibration Walk Tail",
            "status": "candidate",
            "source_force": "required",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Record bearing error and post updated deviation card.",
            "steps": [
                ch3_full["steps"][1],
                ch3_full["steps"][2],
            ],
            "evidence": [ch3_full["steps"][1]["evidence"]],
        }
        rc_back, rep_back, _ = self._run_check_for_brief(self.brief3, [ch3_missing_s1], "bp-step1-missing")
        self.assertEqual(rc_back, 1)
        self.assertTrue(
            any("DISTILL-BLUEPRINT-COMPLETE:" in p and "Step 1" in p for p in rep_back["problems"]),
            rep_back["problems"],
        )

    def test_step_text_prefix_does_not_mask_source_table_sibling(self) -> None:
        # Model writes "Step 1:" / "Step 2:" in step text while quoting LT.2.1 / LT.2.2 descriptions without IDs
        lt2_masked = {
            "artifact_type": "Blueprint",
            "name": "Maintain Lantern (LT.2)",
            "status": "candidate",
            "source_force": "recommended",
            "steps_complete": "yes",
            "omitted_steps": [],
            "summary": "Lantern maintenance tasks.",
            "steps": [
                {
                    "step_id": "s1",
                    "text": "Step 1: Test primary filament continuity with multimeter.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "Test primary filament continuity with multimeter.",
                    },
                },
                {
                    "step_id": "s2",
                    "text": "Step 2: Inspect prism locking ring for salt corrosion.",
                    "evidence": {
                        "object_id": "obj.cross.tbl2",
                        "page": 3,
                        "quote": "Inspect prism locking ring for salt corrosion.",
                    },
                },
            ],
            "evidence": [{"object_id": "obj.cross.tbl2", "page": 3, "quote": "Maintain Lantern (LT.2)"}],
        }
        rc, rep, _ = self._run_check_for_brief(self.brief2, [lt2_masked], "bp-masked-lt2")
        self.assertEqual(rc, 1)
        self.assertTrue(
            any("DISTILL-BLUEPRINT-COMPLETE:" in p and "LT.2.3" in p for p in rep["problems"]),
            rep["problems"],
        )

    def test_dotted_alpha_regex_does_not_leak_into_dotted_num_sibling_match(self) -> None:
        # AA.1.2.1 / AA.1.2.2 must NOT match unrelated BB.1.2.3 via numeric suffix "1.2."
        toks = dchk._extract_numbered_tokens("AA.1.2.1 inspect valve; AA.1.2.2 check dial; BB.1.2.3 paint hull")
        families = {(fam, pref, num) for fam, pref, num, _ in toks}
        self.assertIn(("dotted_alpha", "aa.1.2.", 1), families)
        self.assertIn(("dotted_alpha", "aa.1.2.", 2), families)
        self.assertIn(("dotted_alpha", "bb.1.2.", 3), families)
        self.assertFalse(any(fam == "dotted_num" for fam, _, _ in families), families)

    def test_boundary_excerpt_handles_two_tables_and_trailing_prose(self) -> None:
        two_tables = _obj(
            "obj.two.tbl",
            "table",
            2,
            (
                "| H1 | H2 |\n|---|---|\n| R1A | R1B |\n\n"
                "| K1 | K2 |\n|---|---|\n| R2A | R2B |\n"
            ),
        )
        prev_ex = dprep._object_boundary_excerpt(two_tables, "previous")
        self.assertIn("| K1 | K2 |", prev_ex)
        self.assertIn("| R2A | R2B |", prev_ex)
        self.assertNotIn("| H1 | H2 |", prev_ex)

        next_ex = dprep._object_boundary_excerpt(two_tables, "next")
        self.assertIn("| H1 | H2 |", next_ex)
        self.assertIn("| R1A | R1B |", next_ex)
        self.assertNotIn("| K1 | K2 |", next_ex)

        table_then_prose = _obj(
            "obj.tbl.prose",
            "table",
            2,
            "| H1 | H2 |\n|---|---|\n| R1A | R1B |\n\nFinal trailing summary sentence.\n",
        )
        self.assertEqual(
            dprep._object_boundary_excerpt(table_then_prose, "previous"),
            "Final trailing summary sentence.",
        )

    def test_next_neighbour_catches_step3_even_before_step1_reset_in_same_object(self) -> None:
        # Verify line/token-level scan catches Step 3 preceding a new Step 1 inside a neighbour object
        pkg_dir = self.tmp / "pkg-reset"
        build_synthetic_cross_section_package(pkg_dir)
        # Replace obj.cross.ch3.s3 text in objects.jsonl isn't needed; call helper directly on synthetic LoadedPackage
        o1 = _obj("obj.r.1", "procedure", 2, "Step 1: Open hatch.\nStep 2: Check seal.")
        o2 = _obj("obj.r.2", "procedure", 3, "Step 3: Latch hatch.\nStep 1: Start new pump test.")
        pkg = dc.LoadedPackage(
            root=pkg_dir,
            manifest={},
            manifest_digest="0" * 64,
            document_id="d_" + "0" * 64,
            objects=(o1, o2),
            objects_by_id={"obj.r.1": o1, "obj.r.2": o2},
            object_index_by_id={"obj.r.1": 0, "obj.r.2": 1},
            objects_sha256="0" * 64,
            document_md_text=None,
            document_pages={},
        )
        steps = [
            {"text": "Step 1: Open hatch.", "evidence": {"object_id": "obj.r.1", "page": 2, "quote": "Step 1: Open hatch."}},
            {"text": "Step 2: Check seal.", "evidence": {"object_id": "obj.r.1", "page": 2, "quote": "Step 2: Check seal."}},
        ]
        missing = dchk._find_missing_numbered_siblings(
            steps=steps,
            pkg=pkg,
            section_object_ids=("obj.r.1",),
            neighbour_object_ids=("obj.r.2",),
            neighbour_excerpts=(),
        )
        self.assertEqual(missing, ["Step 3"])


if __name__ == "__main__":
    unittest.main()
