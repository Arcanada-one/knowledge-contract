#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Stage 7 (distill) step 3: verify, deduplicate, and receipt distilled candidates.

Validates extracted operational knowledge candidates against:
  1. Optional external JSON Schema (`--schema <file-or-dir>`), so private
     ontology schemas stay outside this public repository.
  2. Built-in structural rules (allowed artifact types, required fields,
     `status == "candidate"` strictly — `"approved"` is refused).
  3. Cryptographic digest binding to the source `book-package/2` manifest and
     objects file (`manifest_digest`, `objects.jsonl` sha256).
  4. Exact source-place verification: every evidence anchor's `object_id` and
     `page` must exist in the package, and its `quote` (<= 25 words) must stand
     word-for-word in that object's text.
  5. Deterministic within-book deduplication.
  6. Deterministic `PipelineStageReceipt/v1` stage receipt validated against
     `schemas/pipeline-receipt.schema.json`.

Two runs on identical inputs produce byte-identical output.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book_package as cbp  # noqa: E402
import distill_common as dc  # noqa: E402

_RECEIPT_FORMAT_CHECKER = jsonschema.FormatChecker()


@_RECEIPT_FORMAT_CHECKER.checks("date-time", raises=(ValueError, TypeError))
def _utc_seconds(value: Any) -> bool:
    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    return True


def _pipeline_receipt_validator() -> jsonschema.Draft202012Validator:
    schema = json.loads(dc.PIPELINE_RECEIPT_SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    return jsonschema.Draft202012Validator(schema, format_checker=_RECEIPT_FORMAT_CHECKER)


class ExternalSchemaBinder:
    """Loads an external JSON Schema file or directory of per-type schema files."""

    def __init__(self, schema_path: Path) -> None:
        self.path = Path(schema_path)
        self.single_validator: jsonschema.Draft202012Validator | None = None
        self.defs_validators: dict[str, jsonschema.Draft202012Validator] = {}
        self.dir_validators: dict[str, jsonschema.Draft202012Validator] = {}
        self.digest: str = ""
        self._load()

    def _load(self) -> None:
        if self.path.is_file():
            raw = self.path.read_bytes()
            self.digest = dc.sha256_bytes(raw)
            schema = cbp.strict_json(raw.decode("utf-8"), self.path.name)
            if not isinstance(schema, dict):
                raise dc.DistillError("DISTILL-SCHEMA", "external schema file is not a JSON object")
            jsonschema.Draft202012Validator.check_schema(schema)
            defs = schema.get("$defs")
            if isinstance(defs, dict) and any(t in defs for t in dc.ARTIFACT_TYPES):
                for atype in dc.ARTIFACT_TYPES:
                    if atype in defs:
                        sub = {
                            "$schema": schema.get("$schema", "https://json-schema.org/draft/2020-12/schema"),
                            "$ref": f"#/$defs/{atype}",
                            "$defs": defs,
                        }
                        self.defs_validators[atype] = jsonschema.Draft202012Validator(
                            sub, format_checker=_RECEIPT_FORMAT_CHECKER
                        )
            else:
                self.single_validator = jsonschema.Draft202012Validator(
                    schema, format_checker=_RECEIPT_FORMAT_CHECKER
                )
        elif self.path.is_dir():
            parts: list[bytes] = []
            for p in sorted(self.path.glob("*.schema.json")):
                raw = p.read_bytes()
                parts.append(p.name.encode("utf-8") + b"\0" + raw)
                schema = cbp.strict_json(raw.decode("utf-8"), p.name)
                if not isinstance(schema, dict):
                    raise dc.DistillError("DISTILL-SCHEMA", f"{p.name}: not a JSON object")
                jsonschema.Draft202012Validator.check_schema(schema)
                stem = p.name[: -len(".schema.json")].lower().replace("-", "").replace("_", "")
                for atype in dc.ARTIFACT_TYPES:
                    if atype.lower() == stem:
                        self.dir_validators[atype] = jsonschema.Draft202012Validator(
                            schema, format_checker=_RECEIPT_FORMAT_CHECKER
                        )
            if not self.dir_validators:
                raise dc.DistillError("DISTILL-SCHEMA", "schema directory contains no matching *.schema.json files")
            self.digest = dc.sha256_bytes(b"\n".join(parts))
        else:
            raise dc.DistillError("DISTILL-SCHEMA", f"schema path not found: {self.path}")

    def validate_item(self, item: dict[str, Any]) -> list[str]:
        atype = item.get("artifact_type")
        validator = None
        if self.dir_validators:
            validator = self.dir_validators.get(atype)
            if validator is None:
                return [f"no schema file in {self.path.name} for artifact_type {atype!r}"]
        elif self.defs_validators:
            validator = self.defs_validators.get(atype)
            if validator is None:
                return [f"no $defs entry in {self.path.name} for artifact_type {atype!r}"]
        else:
            validator = self.single_validator
        if validator is None:
            return ["external schema validator not initialized"]
        errors = sorted(validator.iter_errors(item), key=lambda e: list(map(str, e.absolute_path)))
        return [
            f"{'/'.join(map(str, err.absolute_path)) or '<root>'}: {err.message[:160]}"
            for err in errors[:5]
        ]


def _collect_extract_files(extracts_path: Path) -> list[Path]:
    if extracts_path.is_file():
        return [extracts_path]
    if extracts_path.is_dir():
        files = sorted(p for p in extracts_path.iterdir() if p.is_file() and p.suffix == ".json")
        if not files:
            raise dc.DistillError("DISTILL-EXTRACT", "extracts directory contains no .json files")
        return files
    raise dc.DistillError("DISTILL-EXTRACT", f"extracts path not found: {extracts_path}")


_SHOULD_RE = re.compile(r"\bshould\b", re.IGNORECASE)
_EXAMPLE_WORD_RE = re.compile(r"\bexample\b", re.IGNORECASE)
_DOTTED_ALPHA_STEP_RE = re.compile(r"(?<![A-Za-z0-9_.-])([A-Za-z]{1,6}(?:\.\d+)+\.)(\d+)(?!\.\d)\b")
_DOTTED_NUM_STEP_RE = re.compile(r"(?<![A-Za-z0-9_.-])(\d+(?:\.\d+)+\.)(\d+)(?!\.\d)\b")
_HYPHEN_STEP_RE = re.compile(r"(?<![A-Za-z0-9_.-])([A-Za-z]{1,6}(?:-\d+)+-)(\d+)(?!-\d)\b")
_LABEL_STEP_RE = re.compile(r"\b(Step|Task|Stage|Phase)\s+(\d+)\b", re.IGNORECASE)
_HEADING_LINE_RE = re.compile(r"^\s*#{1,6}\s+\S")


def _extract_numbered_tokens(text: str) -> list[tuple[str, str, int, str]]:
    """Return list of (family, normalized_prefix, number, raw_token) found in `text`."""
    tokens: list[tuple[str, str, int, str]] = []
    for fam, pat in (
        ("dotted_alpha", _DOTTED_ALPHA_STEP_RE),
        ("dotted_num", _DOTTED_NUM_STEP_RE),
        ("hyphen", _HYPHEN_STEP_RE),
    ):
        for m in pat.finditer(text):
            prefix = m.group(1).casefold()
            num = int(m.group(2))
            tokens.append((fam, prefix, num, m.group(0)))
    for m in _LABEL_STEP_RE.finditer(text):
        prefix = m.group(1).casefold() + " "
        num = int(m.group(2))
        tokens.append(("label", prefix, num, f"{m.group(1).title()} {num}"))
    return tokens


def _local_source_segment_for_quote(quote: str, src_text: str) -> str:
    """Return the pipe-table cell or single line in `src_text` containing `quote`."""
    norm_quote = dc.collapse_whitespace(quote)
    if not norm_quote:
        return ""
    for line in src_text.splitlines():
        if "|" in line and not dc._TABLE_SEP_RE.match(line):
            for cell in dc._split_md_table_row(line):
                if dc.quote_matches_verbatim(quote, cell):
                    return cell
        if dc.quote_matches_verbatim(quote, line):
            return line
    return ""


def _find_missing_numbered_siblings(
    steps: list[dict[str, Any]],
    pkg: dc.LoadedPackage,
    section_object_ids: tuple[str, ...] | None,
    neighbour_object_ids: tuple[str, ...],
    neighbour_excerpts: tuple[str, ...],
) -> list[str]:
    """Return sorted list of numbered sibling step IDs present in same or neighbouring section but missing from `steps`."""
    family_nums: dict[tuple[str, str], set[int]] = {}
    step_obj_indices: list[int] = []

    for step in steps:
        if not isinstance(step, dict):
            continue
        step_text = _primary_text(step, ("text", "action", "description", "summary"))
        anchors = _extract_step_anchors(step) or []
        found: list[tuple[str, str, int, str]] = []
        if step_text:
            found.extend(_extract_numbered_tokens(step_text))
        for anc in anchors:
            if not isinstance(anc, dict):
                continue
            q = anc.get("quote")
            oid = anc.get("object_id")
            if isinstance(oid, str) and oid in pkg.object_index_by_id:
                step_obj_indices.append(pkg.object_index_by_id[oid])
            if isinstance(q, str) and q.strip():
                q_toks = _extract_numbered_tokens(q)
                if q_toks:
                    found.extend(q_toks)
                elif isinstance(oid, str) and oid in pkg.objects_by_id:
                    seg = _local_source_segment_for_quote(q, str(pkg.objects_by_id[oid].get("text", "")))
                    if seg:
                        found.extend(_extract_numbered_tokens(seg))
        for fam, prefix, num, _ in found:
            family_nums.setdefault((fam, prefix), set()).add(num)

    # Require at least 2 distinct step numbers sharing the same family/prefix to avoid stray version/date false positives.
    active_families = {k: v for k, v in family_nums.items() if len(v) >= 2}
    if not active_families or not step_obj_indices:
        return []

    # Build ordered scan objects for same section + neighbouring sections
    same_oids: list[str] = []
    if section_object_ids:
        same_oids = [oid for oid in section_object_ids if oid in pkg.objects_by_id]
    else:
        lo_i = min(step_obj_indices)
        hi_i = max(step_obj_indices)
        same_oids = [pkg.objects[i]["object_id"] for i in range(lo_i, hi_i + 1)]

    same_oid_set = set(same_oids)
    neigh_oids: list[str] = [oid for oid in neighbour_object_ids if oid in pkg.objects_by_id and oid not in same_oid_set]
    if not neigh_oids and same_oids:
        sec_indices = [pkg.object_index_by_id[oid] for oid in same_oids]
        lo_sec, hi_sec = min(sec_indices), max(sec_indices)
        if lo_sec > 0:
            neigh_oids.append(pkg.objects[lo_sec - 1]["object_id"])
        if hi_sec + 1 < len(pkg.objects):
            neigh_oids.append(pkg.objects[hi_sec + 1]["object_id"])

    missing: dict[tuple[str, int], str] = {}

    # 1. Scoped hierarchical families (dotted_alpha, dotted_num, hyphen): unique to parent prefix across same + neighbour
    scoped_texts: list[str] = [str(pkg.objects_by_id[oid].get("text", "")) for oid in same_oids]
    scoped_texts.extend(str(pkg.objects_by_id[oid].get("text", "")) for oid in neigh_oids)
    scoped_texts.extend(neighbour_excerpts)

    for (fam, prefix), covered in active_families.items():
        if fam == "label":
            continue
        for txt in scoped_texts:
            for tfam, tpref, tnum, traw in _extract_numbered_tokens(txt):
                if tfam == fam and tpref == prefix and tnum not in covered:
                    missing.setdefault((tpref, tnum), traw)

    # 2. Unscoped label families (Step 1 / Task 1 / ...): scan forward and backward without crossing heading/reset
    label_families = {k: v for k, v in active_families.items() if k[0] == "label"}
    if label_families:
        sec_indices = sorted(pkg.object_index_by_id[oid] for oid in same_oids)
        min_step_idx = min(step_obj_indices)
        max_step_idx = max(step_obj_indices)

        forward_same = [pkg.objects[i] for i in sec_indices if i >= min_step_idx]
        backward_same = [pkg.objects[i] for i in reversed(sec_indices) if i < min_step_idx]

        next_neigh_objs = [
            pkg.objects_by_id[oid]
            for oid in neigh_oids
            if pkg.object_index_by_id[oid] > max_step_idx
        ]
        next_neigh_objs.sort(key=lambda o: pkg.object_index_by_id[o["object_id"]])

        prev_neigh_objs = [
            pkg.objects_by_id[oid]
            for oid in neigh_oids
            if pkg.object_index_by_id[oid] < min_step_idx
        ]
        prev_neigh_objs.sort(key=lambda o: pkg.object_index_by_id[o["object_id"]], reverse=True)

        for (fam, prefix), covered in label_families.items():
            # Forward scan through same section and contiguous next neighbour, line-by-line / token-by-token
            stopped_forward = False
            for is_neigh, obj_list in ((False, forward_same), (True, next_neigh_objs)):
                if stopped_forward:
                    break
                for obj in obj_list:
                    oidx = pkg.object_index_by_id[obj["object_id"]]
                    past_steps = is_neigh or (oidx > max_step_idx)
                    for line in str(obj.get("text", "")).splitlines():
                        if past_steps and _HEADING_LINE_RE.match(line):
                            stopped_forward = True
                            break
                        for tfam, tpref, tnum, traw in _extract_numbered_tokens(line):
                            if tfam != "label" or tpref != prefix:
                                continue
                            if past_steps and tnum == 1:
                                stopped_forward = True
                                break
                            if tnum not in covered:
                                missing.setdefault((tpref, tnum), traw)
                        if stopped_forward:
                            break
                    if stopped_forward:
                        break

            # Backward scan through earlier same-section objects and contiguous previous neighbour
            if min(covered) > 1:
                stopped_backward = False
                for obj_list in (backward_same, prev_neigh_objs):
                    if stopped_backward:
                        break
                    for obj in obj_list:
                        for line in reversed(str(obj.get("text", "")).splitlines()):
                            if _HEADING_LINE_RE.match(line):
                                stopped_backward = True
                                break
                            for tfam, tpref, tnum, traw in reversed(_extract_numbered_tokens(line)):
                                if tfam != "label" or tpref != prefix:
                                    continue
                                if tnum not in covered:
                                    missing.setdefault((tpref, tnum), traw)
                                if tnum == 1:
                                    stopped_backward = True
                                    break
                            if stopped_backward:
                                break
                        if stopped_backward:
                            break

    return [missing[k] for k in sorted(missing)]


def _primary_text(record: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        val = record.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def _validate_evidence_anchor(
    ev: Any,
    ewhere: str,
    pkg: dc.LoadedPackage,
    effective_force: str | None,
    section_object_ids: frozenset[str] | None = None,
    neighbour_object_ids: frozenset[str] = frozenset(),
    neighbour_excerpts: tuple[str, ...] = (),
) -> tuple[list[str], tuple[int, int] | None, str | None]:
    """Validate one (object_id, page, quote) anchor; return (problems, source_pos, example_place)."""
    problems: list[str] = []
    if not isinstance(ev, dict):
        return [f"DISTILL-STRUCT: {ewhere}: evidence entry must be a JSON object"], None, None

    if ev.get("neighbour") is True or ev.get("role") == "neighbour":
        problems.append(
            f"DISTILL-NEIGHBOUR-QUOTE: {ewhere}: neighbour context entries are read-only and must not be quoted"
        )

    ev_digest = ev.get("manifest_digest")
    if ev_digest is not None and ev_digest != pkg.manifest_digest:
        problems.append(
            f"DISTILL-DIGEST: {ewhere}: manifest_digest {ev_digest!r} differs from package manifest {pkg.manifest_digest!r}"
        )
    oid = ev.get("object_id")
    if not isinstance(oid, str) or oid not in pkg.objects_by_id:
        problems.append(f"DISTILL-OBJECT: {ewhere}: object_id {oid!r} not found in package objects.jsonl")
        return problems, None, None

    if oid in neighbour_object_ids and (section_object_ids is None or oid not in section_object_ids):
        problems.append(
            f"DISTILL-NEIGHBOUR-QUOTE: {ewhere}: object_id {oid!r} comes from neighbour context and must not be quoted"
        )

    src_obj = pkg.objects_by_id[oid]
    page = ev.get("page")
    if not dc.page_matches_object(page, src_obj):
        int_pages, str_locs = dc.object_anchor_pages(src_obj)
        expected_desc = int_pages if int_pages else str_locs
        problems.append(
            f"DISTILL-PAGE: {ewhere}: page {page!r} does not match anchors {expected_desc!r} of {oid!r}"
        )

    quote = ev.get("quote")
    source_pos: tuple[int, int] | None = None
    ex_place: str | None = None
    if not isinstance(quote, str) or not quote.strip():
        problems.append(f"DISTILL-QUOTE-LEN: {ewhere}: quote must be a non-empty string")
    else:
        wc = dc.word_count(quote)
        if wc > dc.MAX_QUOTE_WORDS:
            problems.append(
                f"DISTILL-QUOTE-LEN: {ewhere}: quote has {wc} words, exceeds limit {dc.MAX_QUOTE_WORDS}"
            )
        src_text = str(src_obj.get("text", ""))
        if not dc.quote_matches_verbatim(quote, src_text):
            if any(dc.quote_matches_verbatim(quote, ex) for ex in neighbour_excerpts):
                problems.append(
                    f"DISTILL-NEIGHBOUR-QUOTE: {ewhere}: quote comes only from neighbour context and must not be quoted"
                )
            else:
                problems.append(
                    f"DISTILL-QUOTE-MISMATCH: {ewhere}: quote does not stand word-for-word in {oid!r}"
                )
        else:
            offset = dc.quote_offset_in_text(quote, src_text)
            if offset is not None:
                source_pos = (pkg.object_index_by_id[oid], offset)
            ex_place = dc.detect_example_place(quote, src_text)
            if ex_place is not None:
                if effective_force in dc.NORMATIVE_RULE_FORCES:
                    problems.append(
                        f"DISTILL-FORCE-PLACE: {ewhere}: quote stands behind {ex_place} in {oid!r} "
                        f"but claims source_force={effective_force!r}"
                    )
                elif effective_force is None:
                    problems.append(
                        f"DISTILL-FORCE-PLACE: {ewhere}: quote stands behind {ex_place} in {oid!r} "
                        "without source_force='example'"
                    )

    return problems, source_pos, ex_place


def _extract_step_anchors(step: dict[str, Any]) -> list[Any] | None:
    if "evidence" in step:
        ev = step["evidence"]
        if isinstance(ev, dict):
            return [ev]
        if isinstance(ev, list) and ev:
            return ev
        return None
    if any(k in step for k in ("object_id", "page", "quote")):
        return [{"object_id": step.get("object_id"), "page": step.get("page"), "quote": step.get("quote")}]
    return None


def _validate_blueprint(
    item: dict[str, Any],
    where: str,
    pkg: dc.LoadedPackage,
    item_force: str | None,
    section_object_ids: tuple[str, ...] | None = None,
    neighbour_object_ids: tuple[str, ...] = (),
    neighbour_excerpts: tuple[str, ...] = (),
) -> list[str]:
    problems: list[str] = []

    steps_complete = item.get("steps_complete")
    if not isinstance(steps_complete, str) or steps_complete not in dc.STEPS_COMPLETE_SET:
        problems.append(
            f"DISTILL-BLUEPRINT-COMPLETE: {where}: Blueprint requires steps_complete in "
            f"{list(dc.STEPS_COMPLETE_VALUES)}, got {steps_complete!r}"
        )
        steps_complete = None

    omitted_steps = item.get("omitted_steps")
    omitted_steps_valid = True
    if omitted_steps is not None:
        if not isinstance(omitted_steps, list) or not all(isinstance(s, str) and s.strip() for s in omitted_steps):
            problems.append(
                f"DISTILL-BLUEPRINT-COMPLETE: {where}: omitted_steps must be a list of non-empty strings"
            )
            omitted_steps_valid = False
    if steps_complete == "no":
        if not omitted_steps_valid or not isinstance(omitted_steps, list) or not omitted_steps:
            problems.append(
                f"DISTILL-BLUEPRINT-COMPLETE: {where}: steps_complete='no' requires non-empty omitted_steps "
                "naming each left-out step by its number or place"
            )
    elif steps_complete == "yes":
        if isinstance(omitted_steps, list) and omitted_steps:
            problems.append(
                f"DISTILL-BLUEPRINT-COMPLETE: {where}: steps_complete='yes' cannot list non-empty omitted_steps"
            )

    order_meaning = item.get("order_meaning", "ordered")
    if order_meaning not in dc.ORDER_MEANING_SET:
        problems.append(
            f"DISTILL-BLUEPRINT: {where}: order_meaning must be one of {list(dc.ORDER_MEANINGS)}, got {order_meaning!r}"
        )
    elif order_meaning == "unordered":
        note = item.get("source_order_note")
        if isinstance(note, str):
            if len(note.strip()) < 10:
                problems.append(
                    f"DISTILL-BLUEPRINT: {where}: order_meaning='unordered' requires a non-empty source_order_note"
                )
        elif isinstance(note, dict):
            note_quote = note.get("quote")
            note_page = note.get("page")
            note_oid = note.get("object_id")
            if not isinstance(note_quote, str) or not note_quote.strip():
                problems.append(
                    f"DISTILL-BLUEPRINT: {where}.source_order_note: quote must be a non-empty string"
                )
            else:
                wc = dc.word_count(note_quote)
                if wc > dc.MAX_QUOTE_WORDS:
                    problems.append(
                        f"DISTILL-QUOTE-LEN: {where}.source_order_note: quote has {wc} words, exceeds limit {dc.MAX_QUOTE_WORDS}"
                    )
                if note_oid is not None:
                    if not isinstance(note_oid, str) or note_oid not in pkg.objects_by_id:
                        problems.append(
                            f"DISTILL-OBJECT: {where}.source_order_note: object_id {note_oid!r} not found in package"
                        )
                    else:
                        src_obj = pkg.objects_by_id[note_oid]
                        if not dc.page_matches_object(note_page, src_obj):
                            problems.append(
                                f"DISTILL-PAGE: {where}.source_order_note: page {note_page!r} does not match {note_oid!r}"
                            )
                        if not dc.quote_matches_verbatim(note_quote, str(src_obj.get("text", ""))):
                            problems.append(
                                f"DISTILL-QUOTE-MISMATCH: {where}.source_order_note: quote does not match {note_oid!r}"
                            )
                elif note_page is None or not dc.quote_matches_page_in_package(note_quote, note_page, pkg):
                    problems.append(
                        f"DISTILL-BLUEPRINT: {where}.source_order_note: quote does not match page {note_page!r} in package"
                    )
        else:
            problems.append(
                f"DISTILL-BLUEPRINT: {where}: order_meaning='unordered' requires source_order_note citing the source"
            )

    steps = item.get("steps")
    if not isinstance(steps, list) or len(steps) < 2:
        count_desc = len(steps) if isinstance(steps, list) else 0
        problems.append(
            f"DISTILL-BLUEPRINT: {where}: Blueprint requires at least 2 sourced steps, got {count_desc}"
        )
        return problems

    step_positions: list[tuple[int, int]] = []
    all_positions_known = True

    for s_idx, step in enumerate(steps):
        swhere = f"{where}.steps[{s_idx}]"
        if not isinstance(step, dict):
            problems.append(f"DISTILL-BLUEPRINT: {swhere}: step must be a JSON object")
            all_positions_known = False
            continue

        step_text = _primary_text(step, ("text", "action", "description", "summary"))
        if not step_text:
            problems.append(f"DISTILL-BLUEPRINT: {swhere}: step must include non-empty text/action/description")

        step_force_raw = step.get("source_force")
        if step_force_raw is not None:
            if not isinstance(step_force_raw, str) or step_force_raw not in dc.SOURCE_FORCE_SET:
                problems.append(
                    f"DISTILL-FORCE: {swhere}: source_force must be one of {list(dc.SOURCE_FORCES)}, got {step_force_raw!r}"
                )
                effective_step_force = None
            else:
                effective_step_force = step_force_raw
        else:
            effective_step_force = item_force

        anchors = _extract_step_anchors(step)
        if not anchors:
            problems.append(
                f"DISTILL-BLUEPRINT: {swhere}: each Blueprint step must carry its own (object_id, page, quote) anchor"
            )
            all_positions_known = False
            continue

        first_pos: tuple[int, int] | None = None
        any_example_place = False
        sec_oid_set = frozenset(section_object_ids) if section_object_ids is not None else None
        neigh_oid_set = frozenset(neighbour_object_ids)
        for a_idx, anc in enumerate(anchors):
            awhere = f"{swhere}.evidence[{a_idx}]" if len(anchors) > 1 else f"{swhere}.evidence"
            a_probs, pos, ex_place = _validate_evidence_anchor(
                anc,
                awhere,
                pkg,
                effective_step_force,
                section_object_ids=sec_oid_set,
                neighbour_object_ids=neigh_oid_set,
                neighbour_excerpts=neighbour_excerpts,
            )
            problems.extend(a_probs)
            if first_pos is None and pos is not None:
                first_pos = pos
            if ex_place is not None:
                any_example_place = True

        if first_pos is None:
            all_positions_known = False
        else:
            step_positions.append(first_pos)

        if (effective_step_force == "example" or any_example_place) and step_text:
            if not _EXAMPLE_WORD_RE.search(step_text):
                problems.append(
                    f"DISTILL-FORCE: {swhere}: example Blueprint step text must explicitly say 'example'"
                )

    if all_positions_known and len(step_positions) == len(steps):
        if len(set(step_positions)) < len(step_positions):
            problems.append(
                f"DISTILL-BLUEPRINT: {where}: each Blueprint step must anchor its own distinct place in the source"
            )
        elif order_meaning == "ordered":
            for i in range(len(step_positions) - 1):
                if step_positions[i] >= step_positions[i + 1]:
                    problems.append(
                        f"DISTILL-BLUEPRINT-ORDER: {where}: step[{i}] position {step_positions[i]} does not precede "
                        f"step[{i + 1}] position {step_positions[i + 1]} in source order (set order_meaning='unordered' "
                        "with source_order_note if the source states order is not significant)"
                    )
                    break

    if steps_complete == "yes":
        missing_siblings = _find_missing_numbered_siblings(
            steps=steps,
            pkg=pkg,
            section_object_ids=section_object_ids,
            neighbour_object_ids=neighbour_object_ids,
            neighbour_excerpts=neighbour_excerpts,
        )
        if missing_siblings:
            problems.append(
                f"DISTILL-BLUEPRINT-COMPLETE: {where}: Blueprint claims steps_complete='yes', "
                f"but numbered sibling(s) {missing_siblings!r} exist in the same or neighbouring section"
            )

    return problems


def _validate_item(
    item: Any,
    where: str,
    pkg: dc.LoadedPackage,
    external_schema: ExternalSchemaBinder | None,
    section_object_ids: tuple[str, ...] | None = None,
    neighbour_object_ids: tuple[str, ...] = (),
    neighbour_excerpts: tuple[str, ...] = (),
) -> list[str]:
    problems: list[str] = []
    if not isinstance(item, dict):
        return [f"DISTILL-STRUCT: {where}: item must be a JSON object"]

    atype = item.get("artifact_type")
    if atype not in dc.ARTIFACT_TYPE_SET:
        problems.append(f"DISTILL-STRUCT: {where}: unknown or missing artifact_type {atype!r}")

    name = item.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"DISTILL-STRUCT: {where}: name must be a non-empty string")

    status = item.get("status")
    if status != dc.REQUIRED_STATUS:
        problems.append(
            f"DISTILL-STATUS: {where}: status must be {dc.REQUIRED_STATUS!r}, got {status!r} (INVALID_AUTHORITY_FROM_SOURCE)"
        )

    raw_force = item.get("source_force")
    source_force: str | None = None
    if not isinstance(raw_force, str) or raw_force not in dc.SOURCE_FORCE_SET:
        problems.append(
            f"DISTILL-FORCE: {where}: source_force is required and must be one of {list(dc.SOURCE_FORCES)}, got {raw_force!r}"
        )
    else:
        source_force = raw_force

    if source_force is not None:
        if atype in ("Constraint", "SuccessCriterion") and source_force not in dc.NORMATIVE_RULE_FORCES:
            problems.append(
                f"DISTILL-FORCE: {where}: {atype} cannot have source_force={source_force!r} "
                "(only 'required' or 'recommended' allowed)"
            )
        if atype == "Constraint" and source_force == "recommended":
            ctext = _primary_text(item, ("summary", "statement", "text", "description"))
            if not ctext or not _SHOULD_RE.search(ctext):
                problems.append(
                    f"DISTILL-FORCE: {where}: Constraint with source_force='recommended' must keep 'should' in its text"
                )
        if atype == "Skill" and source_force == "example":
            stext = _primary_text(item, ("summary", "text", "description"))
            if not stext or not _EXAMPLE_WORD_RE.search(stext):
                problems.append(
                    f"DISTILL-FORCE: {where}: Skill with source_force='example' must explicitly say 'example' in its text"
                )
        if atype == "Blueprint" and source_force == "example":
            btext = _primary_text(item, ("summary", "text", "description"))
            if btext and not _EXAMPLE_WORD_RE.search(btext):
                problems.append(
                    f"DISTILL-FORCE: {where}: Blueprint with source_force='example' must explicitly say 'example' in its summary"
                )

    item_pkg = item.get("package_id")
    if item_pkg is not None and item_pkg != pkg.manifest["package_id"]:
        problems.append(
            f"DISTILL-DIGEST: {where}: item package_id {item_pkg!r} differs from manifest {pkg.manifest['package_id']!r}"
        )

    item_digest = item.get("manifest_digest")
    if item_digest is not None and item_digest != pkg.manifest_digest:
        problems.append(
            f"DISTILL-DIGEST: {where}: item manifest_digest {item_digest!r} differs from package manifest {pkg.manifest_digest!r}"
        )

    omitted = item.get("omitted_fields")
    if omitted is not None:
        if not isinstance(omitted, list) or not all(isinstance(f, str) and f.strip() for f in omitted):
            problems.append(f"DISTILL-STRUCT: {where}: omitted_fields must be a list of non-empty strings")

    evidence = item.get("evidence")
    sec_oid_set = frozenset(section_object_ids) if section_object_ids is not None else None
    neigh_oid_set = frozenset(neighbour_object_ids)
    if not isinstance(evidence, list) or not evidence:
        problems.append(f"DISTILL-STRUCT: {where}: evidence must be a non-empty list")
    else:
        for e_idx, ev in enumerate(evidence):
            ewhere = f"{where}.evidence[{e_idx}]"
            ev_probs, _, _ = _validate_evidence_anchor(
                ev,
                ewhere,
                pkg,
                source_force,
                section_object_ids=sec_oid_set,
                neighbour_object_ids=neigh_oid_set,
                neighbour_excerpts=neighbour_excerpts,
            )
            problems.extend(ev_probs)

    if atype == "Blueprint":
        problems.extend(
            _validate_blueprint(
                item,
                where,
                pkg,
                source_force,
                section_object_ids=section_object_ids,
                neighbour_object_ids=neighbour_object_ids,
                neighbour_excerpts=neighbour_excerpts,
            )
        )

    if external_schema is not None:
        for err in external_schema.validate_item(item):
            problems.append(f"DISTILL-SCHEMA: {where}: {err}")

    return problems


def _evidence_sort_key(ev: dict[str, Any]) -> tuple[str, str, str]:
    quote_str = str(ev.get("quote", ""))
    qhash = ev.get("quote_sha256") or dc.sha256_text(quote_str)
    return (str(ev.get("object_id", "")), str(ev.get("page", "")), str(qhash))


def _redact_item_quotes(item: dict[str, Any]) -> None:
    if isinstance(item.get("steps"), list):
        for step in item["steps"]:
            if not isinstance(step, dict):
                continue
            if isinstance(step.get("evidence"), dict):
                step["evidence"] = dc.redact_evidence_for_public(step["evidence"])
            elif isinstance(step.get("evidence"), list):
                step["evidence"] = [
                    dc.redact_evidence_for_public(e) if isinstance(e, dict) else e
                    for e in step["evidence"]
                ]
            elif "quote" in step and isinstance(step["quote"], str):
                q = step.pop("quote")
                step["quote_sha256"] = dc.sha256_text(q)
                step["quote_word_count"] = dc.word_count(q)
    note = item.get("source_order_note")
    if isinstance(note, dict) and isinstance(note.get("quote"), str):
        item["source_order_note"] = dc.redact_evidence_for_public(note)


def deduplicate_items(
    items: list[dict[str, Any]],
    redact_quotes: bool = False,
) -> tuple[list[dict[str, Any]], int, list[dict[str, Any]]]:
    """Deterministically deduplicate identical candidates and report same-name different-summary conflicts."""
    merged_by_key: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    duplicates_joined = 0

    for raw in items:
        item = copy.deepcopy(raw)
        norm_name = dc.normalize_name(str(item["name"]))
        norm_summary = dc.collapse_whitespace(str(item.get("summary", ""))).casefold()
        sforce = str(item.get("source_force", ""))
        key = (str(item["artifact_type"]), norm_name, norm_summary, sforce)
        if key not in merged_by_key:
            merged_by_key[key] = item
        else:
            duplicates_joined += 1
            existing = merged_by_key[key]
            existing["evidence"] = list(existing.get("evidence", [])) + list(item.get("evidence", []))
            if "omitted_fields" in existing or "omitted_fields" in item:
                omitted = sorted(set(existing.get("omitted_fields", [])) | set(item.get("omitted_fields", [])))
                existing["omitted_fields"] = omitted

    result: list[dict[str, Any]] = []
    for key in sorted(merged_by_key):
        item = merged_by_key[key]
        seen_ev: dict[tuple[str, str, str], dict[str, Any]] = {}
        for ev in item.get("evidence", []):
            ev_copy = dc.redact_evidence_for_public(ev) if redact_quotes else dict(ev)
            ev_key = _evidence_sort_key(ev_copy)
            if ev_key not in seen_ev:
                seen_ev[ev_key] = ev_copy
        item["evidence"] = [seen_ev[k] for k in sorted(seen_ev)]
        if redact_quotes:
            _redact_item_quotes(item)
        if "omitted_fields" in item:
            item["omitted_fields"] = sorted(set(item["omitted_fields"]))
        result.append(item)

    # Detect same normalized name with different summaries (never silently joined)
    by_norm_name: dict[str, list[dict[str, Any]]] = {}
    for item in result:
        nn = dc.normalize_name(str(item["name"]))
        by_norm_name.setdefault(nn, []).append(item)

    name_conflicts: list[dict[str, Any]] = []
    for nn in sorted(by_norm_name):
        group = by_norm_name[nn]
        distinct_summaries = {dc.collapse_whitespace(str(it.get("summary", ""))).casefold() for it in group}
        if len(group) >= 2 and len(distinct_summaries) >= 2:
            atypes = sorted({str(it["artifact_type"]) for it in group})
            name_conflicts.append(
                {
                    "normalized_name": nn,
                    "artifact_types": atypes,
                    "same_type": len(atypes) == 1,
                    "candidate_count": len(group),
                    "candidates": [
                        {
                            "artifact_type": it["artifact_type"],
                            "name": it["name"],
                            "source_force": it.get("source_force"),
                            "summary": it.get("summary", ""),
                            "anchors": [
                                {"object_id": e.get("object_id"), "page": e.get("page")}
                                for e in it.get("evidence", [])
                            ],
                        }
                        for it in group
                    ],
                }
            )

    return result, duplicates_joined, name_conflicts


def _build_stage_receipt(
    pkg: dc.LoadedPackage,
    run_id: str,
    timestamp: str,
    previous_receipt_sha256: str | None,
    outcome: str,
    reason: str | None,
    inputs: list[dict[str, str]],
    outputs: list[dict[str, str]],
    measurements: list[dict[str, Any]],
) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "schema": "PipelineStageReceipt/v1",
        "document_id": pkg.document_id,
        "stage": "library",
        "run_id": run_id,
        "previous_receipt_sha256": previous_receipt_sha256,
        "tool": {"name": "kc-distill-check", "version": dc.DISTILL_TOOL_VERSION},
        "started_at": timestamp,
        "finished_at": timestamp,
        "outcome": outcome,
        "rights_class": pkg.manifest["rights"]["license_class"],
        "inputs": sorted(inputs, key=lambda x: (x["role"], x["sha256"])),
        "outputs": sorted(outputs, key=lambda x: (x["role"], x["sha256"])),
        "measurements": sorted(measurements, key=lambda x: x["name"]),
        "kc2_admission": "not_measured",
    }
    if reason is not None:
        receipt["reason"] = reason[:1000]
    errors = list(_pipeline_receipt_validator().iter_errors(receipt))
    if errors:
        raise dc.DistillError(
            "DISTILL-RECEIPT",
            f"generated receipt violates pipeline-receipt.schema.json: {errors[0].message}",
        )
    return receipt


def check_distillation(
    package_dir: Path,
    extracts_path: Path,
    out_dir: Path,
    schema_path: Path | None = None,
    expected_manifest_digest: str | None = None,
    previous_receipt_sha256: str | None = None,
    run_id: str | None = None,
    timestamp: str | None = None,
    redact_quotes: bool = False,
) -> tuple[int, dict[str, Any]]:
    """Run all Stage 7 checks, write deterministic outputs + receipt, and return (exit_code, report)."""
    pkg = dc.load_book_package(package_dir)
    dc.assert_out_outside_package(out_dir, pkg.root)
    dc.ensure_private_dir(out_dir)

    problems: list[str] = []
    if expected_manifest_digest is not None and expected_manifest_digest != pkg.manifest_digest:
        problems.append(
            f"DISTILL-DIGEST: expected manifest_digest {expected_manifest_digest} differs from actual {pkg.manifest_digest}"
        )

    external_schema: ExternalSchemaBinder | None = None
    if schema_path is not None:
        external_schema = ExternalSchemaBinder(schema_path)

    extract_files = _collect_extract_files(extracts_path)
    extract_digests: list[bytes] = []
    all_raw_items: list[dict[str, Any]] = []
    total_items_seen = 0
    items_refused_count = 0
    refused_items_by_reason: dict[str, int] = {}
    total_in_bytes = 0
    total_out_bytes = 0
    in_tokens_sum = 0
    out_tokens_sum = 0
    in_tokens_measured = True
    out_tokens_measured = True
    omitted_fields_total = 0
    omitted_items_count = 0

    for ef in extract_files:
        raw_bytes = ef.read_bytes()
        extract_digests.append(ef.name.encode("utf-8") + b"\0" + raw_bytes)
        try:
            env = cbp.strict_json(raw_bytes.decode("utf-8"), ef.name)
        except (cbp.PackageError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            problems.append(f"DISTILL-EXTRACT: {ef.name}: unreadable JSON ({exc})")
            continue
        if not isinstance(env, dict):
            problems.append(f"DISTILL-EXTRACT: {ef.name}: root must be a JSON object")
            continue

        if env.get("package_id") is not None and env.get("package_id") != pkg.manifest["package_id"]:
            problems.append(
                f"DISTILL-DIGEST: {ef.name}: package_id {env.get('package_id')!r} differs from manifest {pkg.manifest['package_id']!r}"
            )
        if env.get("manifest_digest") != pkg.manifest_digest:
            problems.append(
                f"DISTILL-DIGEST: {ef.name}: manifest_digest {env.get('manifest_digest')!r} differs from package manifest {pkg.manifest_digest!r}"
            )

        usage = env.get("usage", {})
        if isinstance(usage, dict):
            total_in_bytes += int(usage.get("input_bytes", 0)) if isinstance(usage.get("input_bytes"), int) else 0
            total_out_bytes += int(usage.get("output_bytes", 0)) if isinstance(usage.get("output_bytes"), int) else 0
            itok = usage.get("input_tokens", "NOT_MEASURED")
            otok = usage.get("output_tokens", "NOT_MEASURED")
            if isinstance(itok, int) and not isinstance(itok, bool):
                in_tokens_sum += itok
            else:
                in_tokens_measured = False
            if isinstance(otok, int) and not isinstance(otok, bool):
                out_tokens_sum += otok
            else:
                out_tokens_measured = False
        else:
            in_tokens_measured = False
            out_tokens_measured = False

        raw_omitted_items = env.get("omitted_items")
        if isinstance(raw_omitted_items, list):
            omitted_items_count += len(raw_omitted_items)
        elif isinstance(env.get("omitted_items_count"), int):
            omitted_items_count += env["omitted_items_count"]

        raw_sec_oids = env.get("section_object_ids")
        section_object_ids: tuple[str, ...] | None = (
            tuple(x for x in raw_sec_oids if isinstance(x, str))
            if isinstance(raw_sec_oids, list)
            else None
        )
        raw_neigh_oids = env.get("neighbour_object_ids")
        neighbour_object_ids: tuple[str, ...] = (
            tuple(x for x in raw_neigh_oids if isinstance(x, str))
            if isinstance(raw_neigh_oids, list)
            else ()
        )
        raw_neigh_ex = env.get("neighbour_excerpts")
        neighbour_excerpts: tuple[str, ...] = (
            tuple(x for x in raw_neigh_ex if isinstance(x, str) and x.strip())
            if isinstance(raw_neigh_ex, list)
            else ()
        )

        items = env.get("items")
        if not isinstance(items, list):
            problems.append(f"DISTILL-EXTRACT: {ef.name}: missing 'items' array")
            continue

        for idx, item in enumerate(items):
            total_items_seen += 1
            where = f"{ef.name}:items[{idx}]"
            item_problems = _validate_item(
                item,
                where,
                pkg,
                external_schema,
                section_object_ids=section_object_ids,
                neighbour_object_ids=neighbour_object_ids,
                neighbour_excerpts=neighbour_excerpts,
            )
            problems.extend(item_problems)
            if item_problems:
                items_refused_count += 1
                for code in sorted({p.split(":", 1)[0] for p in item_problems}):
                    refused_items_by_reason[code] = refused_items_by_reason.get(code, 0) + 1
            else:
                all_raw_items.append(item)
                omitted = item.get("omitted_fields", [])
                if isinstance(omitted, list):
                    omitted_fields_total += len(omitted)

    extract_bundle_sha = dc.sha256_bytes(b"\n".join(extract_digests))
    inputs: list[dict[str, str]] = [
        {"role": "book_package_manifest", "sha256": pkg.manifest_digest},
        {"role": "book_package_objects", "sha256": pkg.objects_sha256},
        {"role": "extract_bundle", "sha256": extract_bundle_sha},
    ]
    if external_schema is not None:
        inputs.append({"role": "external_schema", "sha256": external_schema.digest})

    eff_run_id = run_id or f"distill.{pkg.manifest_digest[:12]}"
    eff_ts = timestamp or pkg.manifest["created_at"]
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,95}$", eff_run_id):
        raise dc.DistillError("DISTILL-ARGS", f"invalid run_id {eff_run_id!r}")

    candidates_path = out_dir / "candidates.jsonl"
    report_path = out_dir / "check-report.json"
    receipt_path = out_dir / "stage-receipt.json"

    refused_by_reason: dict[str, int] = {}
    for p in problems:
        code = p.split(":", 1)[0]
        refused_by_reason[code] = refused_by_reason.get(code, 0) + 1
    refused_by_reason = dict(sorted(refused_by_reason.items()))
    refused_items_by_reason = dict(sorted(refused_items_by_reason.items()))

    by_force: dict[str, int] = {f: 0 for f in dc.SOURCE_FORCES}
    by_type_and_force: dict[str, dict[str, int]] = {
        t: {f: 0 for f in dc.SOURCE_FORCES} for t in dc.ARTIFACT_TYPES
    }
    name_conflicts: list[dict[str, Any]] = []

    if problems:
        if candidates_path.exists():
            candidates_path.unlink()
        dedup_count = 0
        duplicates_joined = 0
        by_type = {t: 0 for t in dc.ARTIFACT_TYPES}
        outcome = "refused"
        codes = sorted(refused_by_reason)
        reason = f"distill check refused ({len(problems)} problem(s): {', '.join(codes)})"
        outputs: list[dict[str, str]] = []
    else:
        deduped, duplicates_joined, name_conflicts = deduplicate_items(
            all_raw_items, redact_quotes=redact_quotes
        )
        dedup_count = len(deduped)
        by_type = {t: 0 for t in dc.ARTIFACT_TYPES}
        for item in deduped:
            atype = item["artifact_type"]
            sforce = item["source_force"]
            by_type[atype] += 1
            by_force[sforce] += 1
            by_type_and_force[atype][sforce] += 1
        candidates_bytes = dc.canonical_jsonl_bytes(deduped)
        candidates_path.write_bytes(candidates_bytes)
        outcome = "done"
        reason = None
        outputs = [{"role": "distill_candidates", "sha256": dc.sha256_bytes(candidates_bytes)}]

    report: dict[str, Any] = {
        "schema": dc.CHECK_REPORT_SCHEMA,
        "tool": {"name": "kc-distill-check", "version": dc.DISTILL_TOOL_VERSION},
        "package_id": pkg.manifest["package_id"],
        "document_id": pkg.document_id,
        "manifest_digest": pkg.manifest_digest,
        "outcome": outcome,
        "external_schema_checked": external_schema is not None,
        "quotes_redacted": redact_quotes,
        "items_total_seen": total_items_seen,
        "items_raw": len(all_raw_items),
        "items_refused": items_refused_count,
        "items_deduplicated": dedup_count,
        "duplicates_joined": duplicates_joined,
        "name_conflicts_count": len(name_conflicts),
        "name_conflicts": name_conflicts,
        "items_by_type": by_type,
        "items_by_source_force": by_force,
        "items_by_type_and_force": by_type_and_force,
        "refused_by_reason": refused_by_reason,
        "refused_items_by_reason": refused_items_by_reason,
        "omitted_fields_total": omitted_fields_total,
        "omitted_items_count": omitted_items_count,
        "usage": {
            "input_bytes": total_in_bytes,
            "output_bytes": total_out_bytes,
            "input_tokens": in_tokens_sum if in_tokens_measured and extract_files else "NOT_MEASURED",
            "output_tokens": out_tokens_sum if out_tokens_measured and extract_files else "NOT_MEASURED",
        },
        "problems": problems,
        "kc2_admission": "not_measured",
    }
    report_bytes = dc.canonical_json_bytes(report)
    report_path.write_bytes(report_bytes)
    if outcome == "done":
        outputs.append({"role": "distill_report", "sha256": dc.sha256_bytes(report_bytes)})

    measurements: list[dict[str, Any]] = [
        {"name": "distill_stage", "status": "measured", "value": "distill"},
        {"name": "external_schema_checked", "status": "measured", "value": external_schema is not None},
        {"name": "items_raw", "status": "measured", "value": len(all_raw_items)},
        {"name": "items_refused", "status": "measured", "value": items_refused_count},
        {"name": "items_deduplicated", "status": "measured", "value": dedup_count},
        {"name": "duplicates_joined", "status": "measured", "value": duplicates_joined},
        {"name": "name_conflicts_count", "status": "measured", "value": len(name_conflicts)},
        {"name": "omitted_fields_total", "status": "measured", "value": omitted_fields_total},
        {"name": "omitted_items_count", "status": "measured", "value": omitted_items_count},
        {"name": "input_bytes", "status": "measured", "value": total_in_bytes},
        {"name": "output_bytes", "status": "measured", "value": total_out_bytes},
    ]
    if in_tokens_measured and extract_files:
        measurements.append({"name": "input_tokens", "status": "measured", "value": in_tokens_sum})
    else:
        measurements.append(
            {"name": "input_tokens", "status": "not_measured", "reason": "runtime did not report input token counts"}
        )
    if out_tokens_measured and extract_files:
        measurements.append({"name": "output_tokens", "status": "measured", "value": out_tokens_sum})
    else:
        measurements.append(
            {"name": "output_tokens", "status": "not_measured", "reason": "runtime did not report output token counts"}
        )

    receipt = _build_stage_receipt(
        pkg=pkg,
        run_id=eff_run_id,
        timestamp=eff_ts,
        previous_receipt_sha256=previous_receipt_sha256,
        outcome=outcome,
        reason=reason,
        inputs=inputs,
        outputs=outputs,
        measurements=measurements,
    )
    receipt_path.write_bytes(dc.canonical_json_bytes(receipt))
    return (0 if outcome == "done" else 1), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 7 check: verify schema, quotes, places, digests, candidate-only status, deduplicate, and write receipt."
    )
    parser.add_argument("--package", required=True, type=Path, help="Path to read-only book-package/2 directory")
    parser.add_argument("--extracts", required=True, type=Path, help="Extract JSON file or directory of extract JSON files")
    parser.add_argument("--out", required=True, type=Path, help="Output directory outside the package and outside Git")
    parser.add_argument("--schema", type=Path, default=None, help="Optional external JSON Schema file or directory")
    parser.add_argument("--manifest-digest", default=None, help="Optional expected manifest.json SHA-256")
    parser.add_argument("--previous-receipt-sha256", default=None, help="Optional previous stage receipt SHA-256")
    parser.add_argument("--run-id", default=None, help="Optional deterministic run_id")
    parser.add_argument("--timestamp", default=None, help="Optional deterministic UTC ISO-8601 timestamp (YYYY-MM-DDTHH:MM:SSZ)")
    parser.add_argument("--redact-quotes", action="store_true", help="Replace verbatim quotes with quote_sha256 in candidates.jsonl")
    args = parser.parse_args(argv)

    try:
        rc, report = check_distillation(
            package_dir=args.package,
            extracts_path=args.extracts,
            out_dir=args.out,
            schema_path=args.schema,
            expected_manifest_digest=args.manifest_digest,
            previous_receipt_sha256=args.previous_receipt_sha256,
            run_id=args.run_id,
            timestamp=args.timestamp,
            redact_quotes=args.redact_quotes,
        )
    except dc.DistillError as exc:
        print(f"DISTILL_CHECK_FAIL {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"DISTILL_CHECK_ERROR {exc}", file=sys.stderr)
        return 2

    if rc == 0:
        print(
            f"DISTILL_CHECK_PASS raw={report['items_raw']} dedup={report['items_deduplicated']} "
            f"joined={report['duplicates_joined']} conflicts={report['name_conflicts_count']} "
            "(candidates only; no KC2 admission)"
        )
    else:
        for problem in report["problems"]:
            print(f"DISTILL_CHECK_FAIL {problem}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
