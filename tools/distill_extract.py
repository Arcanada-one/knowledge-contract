#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Stage 7 (distill) step 2: extraction prompt renderer and helper response envelope driver.

Renders a deterministic extraction prompt from a `KCDistillBrief/v1` file,
wraps a model helper's JSON output into a `KCDistillExtract/v1` envelope with
exact byte counts, token counts (or `NOT_MEASURED`), and omitted-field counts,
and aggregates batch statistics (including whole-book token/byte extrapolation).

This tool makes no network calls and never sets `status: "approved"`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book_package as cbp  # noqa: E402
import distill_common as dc  # noqa: E402


def render_prompt(brief: dict[str, Any]) -> str:
    """Render a deterministic extraction prompt for a model helper from one section brief."""
    lines = [
        "Extract operational knowledge candidate items from the source section below.",
        "",
        "Rules (every rule is mandatory):",
        f"1. Allowed artifact_type values: {', '.join(dc.ARTIFACT_TYPES)}.",
        f"2. Every item MUST set \"status\": \"{dc.REQUIRED_STATUS}\". Never set \"approved\".",
        f"3. Every item MUST set \"source_force\" to one of: {', '.join(dc.SOURCE_FORCES)}.",
        "   Determine source_force from BOTH the wording AND the heading/column/book note, never wording alone.",
        "   - Never emit a Constraint or SuccessCriterion with source_force in {example, description, unknown}.",
        "   - A Constraint with source_force=\"recommended\" MUST keep \"should\" in its summary (never \"must\" or bare imperative).",
        "   - An example may become a Skill or Blueprint step ONLY if its text explicitly says \"example\".",
        "   - A quote standing behind an Example/Examples heading, column, or mark MUST NOT claim required or recommended.",
        "4. Every Blueprint MUST have \"steps\" with at least 2 steps, EACH with its own (object_id, page, quote) anchor,",
        "   in source order; if the source states order means nothing, set \"order_meaning\": \"unordered\" and include",
        "   \"source_order_note\" citing the source passage (page + quote). Otherwise emit a Skill or record it in \"omitted_items\".",
        f"   Every Blueprint MUST also set \"steps_complete\" to one of: {', '.join(dc.STEPS_COMPLETE_VALUES)},",
        "   and \"omitted_steps\" (array of strings naming each left-out step by its number or place when steps_complete=\"no\",",
        "   or [] when steps_complete=\"yes\"). Never set steps_complete=\"yes\" if a numbered sibling of its steps appears",
        "   in the same section or in a NEIGHBOUR block.",
        "5. Every item MUST include \"evidence\": a non-empty list of anchors, each with:",
        "   - \"object_id\": exact object_id from the Source objects below (NEVER from a NEIGHBOUR block)",
        "   - \"page\": exact page number (or locator) listed for that object_id",
        f"   - \"quote\": verbatim word-for-word excerpt from that object's text, at most {dc.MAX_QUOTE_WORDS} words",
        "   Blocks marked NEIGHBOUR are read-only boundary context ONLY (DO NOT QUOTE and DO NOT cite neighbour object_ids).",
        "6. Omit any field not stated in the source text; list omitted field names in \"omitted_fields\".",
        "   Never fill missing fields from background knowledge.",
        "7. Return ONLY a JSON object with top-level key \"items\" (array of candidate items) and optional \"omitted_items\".",
        "",
        f"Package: {brief['package_id']} | Section: {brief['section_id']} ({brief['section_title']})",
        f"Manifest digest: {brief['manifest_digest']}",
        "",
    ]
    book_note = brief.get("book_note")
    if isinstance(book_note, dict) and isinstance(book_note.get("text"), str) and book_note["text"].strip():
        lines.append(f"Book scope / examples / terminology note (page {book_note.get('page', 'unknown')}):")
        lines.append(book_note["text"])
        lines.append("")
    neighbour = brief.get("neighbour")
    prev_n = neighbour.get("previous") if isinstance(neighbour, dict) else None
    next_n = neighbour.get("next") if isinstance(neighbour, dict) else None
    if isinstance(prev_n, dict) and isinstance(prev_n.get("excerpt"), str) and prev_n["excerpt"].strip():
        pages_str = ", ".join(str(p) for p in prev_n.get("pages", []))
        lines.append(
            f"NEIGHBOUR PREVIOUS SECTION (read-only context — DO NOT QUOTE; "
            f"section={prev_n.get('section_id', 'unknown')} | object_id={prev_n.get('object_id', 'unknown')} | pages=[{pages_str}]):"
        )
        lines.append(prev_n["excerpt"])
        lines.append("")
    lines.append("Source objects:")
    for obj in brief.get("objects", []):
        pages_str = ", ".join(str(p) for p in obj.get("pages", []))
        lines.append(f"--- object_id={obj['object_id']} | kind={obj.get('object_kind', 'unknown')} | pages=[{pages_str}] ---")
        lines.append(str(obj.get("text", "")))
    if isinstance(next_n, dict) and isinstance(next_n.get("excerpt"), str) and next_n["excerpt"].strip():
        pages_str = ", ".join(str(p) for p in next_n.get("pages", []))
        lines.append("")
        lines.append(
            f"NEIGHBOUR NEXT SECTION (read-only context — DO NOT QUOTE; "
            f"section={next_n.get('section_id', 'unknown')} | object_id={next_n.get('object_id', 'unknown')} | pages=[{pages_str}]):"
        )
        lines.append(next_n["excerpt"])
    return "\n".join(lines) + "\n"


def _parse_token_arg(raw: str) -> int | str:
    if raw == "NOT_MEASURED":
        return "NOT_MEASURED"
    try:
        val = int(raw)
    except ValueError as exc:
        raise dc.DistillError("DISTILL-ARGS", f"token count must be a non-negative integer or NOT_MEASURED, got {raw!r}") from exc
    if val < 0:
        raise dc.DistillError("DISTILL-ARGS", f"token count must be >= 0, got {val}")
    return val


def build_extract_envelope(
    brief: dict[str, Any],
    raw_response_bytes: bytes,
    model_id: str = "unspecified",
    input_tokens: int | str = "NOT_MEASURED",
    output_tokens: int | str = "NOT_MEASURED",
) -> dict[str, Any]:
    """Parse a helper's raw JSON response and wrap it in a deterministic KCDistillExtract/v1 envelope."""
    if brief.get("schema") != dc.BRIEF_SCHEMA:
        raise dc.DistillError("DISTILL-BRIEF", f"expected brief schema {dc.BRIEF_SCHEMA}")

    try:
        parsed = cbp.strict_json(raw_response_bytes.decode("utf-8"), "extract-response")
    except (cbp.PackageError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise dc.DistillError("DISTILL-EXTRACT-JSON", f"invalid helper JSON response: {exc}") from exc

    omitted_items: list[Any] = []
    if isinstance(parsed, dict) and isinstance(parsed.get("items"), list):
        items = parsed["items"]
        raw_omitted_items = parsed.get("omitted_items", [])
        if raw_omitted_items is not None:
            if not isinstance(raw_omitted_items, list):
                raise dc.DistillError("DISTILL-EXTRACT-JSON", "omitted_items must be a JSON array")
            omitted_items = raw_omitted_items
    elif isinstance(parsed, list):
        items = parsed
    else:
        raise dc.DistillError("DISTILL-EXTRACT-JSON", "response must be a JSON object with 'items' list or a JSON array")

    omitted_total = 0
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            raise dc.DistillError("DISTILL-EXTRACT-JSON", f"item[{idx}] is not a JSON object")
        omitted = item.get("omitted_fields", [])
        if omitted is not None:
            if not isinstance(omitted, list) or not all(isinstance(f, str) for f in omitted):
                raise dc.DistillError("DISTILL-EXTRACT-JSON", f"item[{idx}].omitted_fields must be a list of strings")
            omitted_total += len(omitted)

    section_object_ids = [
        o["object_id"]
        for o in brief.get("objects", [])
        if isinstance(o, dict) and isinstance(o.get("object_id"), str)
    ]
    section_oid_set = set(section_object_ids)
    neighbour_oids: list[str] = []
    neighbour_excerpts: list[str] = []
    neighbour = brief.get("neighbour")
    if isinstance(neighbour, dict):
        for side_key in ("previous", "next"):
            side = neighbour.get(side_key)
            if not isinstance(side, dict):
                continue
            cand_oids: list[str] = []
            if isinstance(side.get("object_ids"), list):
                cand_oids.extend(x for x in side["object_ids"] if isinstance(x, str))
            if isinstance(side.get("object_id"), str):
                cand_oids.append(side["object_id"])
            for oid in cand_oids:
                if oid not in section_oid_set and oid not in neighbour_oids:
                    neighbour_oids.append(oid)
            ex = side.get("excerpt")
            if isinstance(ex, str) and ex.strip():
                neighbour_excerpts.append(ex)

    prompt_bytes = render_prompt(brief).encode("utf-8")
    return {
        "schema": dc.EXTRACT_SCHEMA,
        "tool": {"name": "kc-distill-extract", "version": dc.DISTILL_TOOL_VERSION},
        "model_id": model_id,
        "package_id": brief["package_id"],
        "document_id": brief["document_id"],
        "manifest_digest": brief["manifest_digest"],
        "section_index": brief["section_index"],
        "section_id": brief["section_id"],
        "brief_sha256": dc.sha256_bytes(dc.canonical_json_bytes(brief)),
        "section_object_ids": section_object_ids,
        "neighbour_object_ids": neighbour_oids,
        "neighbour_excerpts": neighbour_excerpts,
        "usage": {
            "input_bytes": len(prompt_bytes),
            "output_bytes": len(raw_response_bytes),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        },
        "item_count": len(items),
        "omitted_fields_count": omitted_total,
        "omitted_items_count": len(omitted_items),
        "omitted_items": omitted_items,
        "items": items,
        "kc2_admission": "not_measured",
    }


def aggregate_extract_stats(
    extract_paths: list[Path],
    total_book_sections: int | None = None,
) -> dict[str, Any]:
    """Compute aggregate byte/token/item stats across extract envelopes, with optional whole-book estimate."""
    total_in_bytes = 0
    total_out_bytes = 0
    in_tokens_sum = 0
    out_tokens_sum = 0
    in_tokens_measured = True
    out_tokens_measured = True
    total_items = 0
    total_omitted = 0
    total_omitted_items = 0
    by_type: dict[str, int] = {t: 0 for t in dc.ARTIFACT_TYPES}
    by_force: dict[str, int] = {f: 0 for f in dc.SOURCE_FORCES}

    for path in sorted(extract_paths):
        env = cbp.strict_json(cbp.read_text_strict(path), path.name)
        if not isinstance(env, dict) or env.get("schema") != dc.EXTRACT_SCHEMA:
            raise dc.DistillError("DISTILL-EXTRACT-JSON", f"{path.name}: not a {dc.EXTRACT_SCHEMA} record")
        usage = env.get("usage", {})
        total_in_bytes += int(usage.get("input_bytes", 0))
        total_out_bytes += int(usage.get("output_bytes", 0))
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
        items = env.get("items", [])
        total_items += len(items)
        total_omitted += int(env.get("omitted_fields_count", 0))
        total_omitted_items += int(env.get("omitted_items_count", len(env.get("omitted_items", []))))
        for item in items:
            if not isinstance(item, dict):
                continue
            atype = item.get("artifact_type")
            if atype in by_type:
                by_type[atype] += 1
            sforce = item.get("source_force")
            if sforce in by_force:
                by_force[sforce] += 1

    sections_run = len(extract_paths)
    estimate: dict[str, Any] | None = None
    if total_book_sections is not None and sections_run > 0:
        scale = total_book_sections / sections_run
        estimate = {
            "total_book_sections": total_book_sections,
            "sections_measured": sections_run,
            "estimated_input_bytes": round(total_in_bytes * scale),
            "estimated_output_bytes": round(total_out_bytes * scale),
            "estimated_input_tokens": round(in_tokens_sum * scale) if in_tokens_measured else "NOT_MEASURED",
            "estimated_output_tokens": round(out_tokens_sum * scale) if out_tokens_measured else "NOT_MEASURED",
        }

    return {
        "sections_run": sections_run,
        "total_items": total_items,
        "items_by_type": by_type,
        "items_by_source_force": by_force,
        "omitted_fields_total": total_omitted,
        "omitted_items_total": total_omitted_items,
        "input_bytes": total_in_bytes,
        "output_bytes": total_out_bytes,
        "input_tokens": in_tokens_sum if in_tokens_measured and sections_run > 0 else "NOT_MEASURED",
        "output_tokens": out_tokens_sum if out_tokens_measured and sections_run > 0 else "NOT_MEASURED",
        "whole_book_estimate": estimate,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage 7 extract prompt renderer and response envelope driver.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_render = sub.add_parser("render", help="Render extraction prompt from a brief JSON file")
    p_render.add_argument("--brief", required=True, type=Path)
    p_render.add_argument("--out", type=Path, default=None)

    p_record = sub.add_parser("record", help="Wrap helper JSON response into a KCDistillExtract/v1 envelope")
    p_record.add_argument("--brief", required=True, type=Path)
    p_record.add_argument("--response", required=True, type=Path)
    p_record.add_argument("--out", required=True, type=Path)
    p_record.add_argument("--model-id", default="unspecified")
    p_record.add_argument("--input-tokens", default="NOT_MEASURED")
    p_record.add_argument("--output-tokens", default="NOT_MEASURED")

    p_stats = sub.add_parser("batch-stats", help="Aggregate usage and item stats across extract envelopes")
    p_stats.add_argument("--extract-dir", required=True, type=Path)
    p_stats.add_argument("--total-book-sections", type=int, default=None)

    args = parser.parse_args(argv)
    try:
        if args.cmd == "render":
            brief = cbp.strict_json(cbp.read_text_strict(args.brief), args.brief.name)
            prompt = render_prompt(brief)
            if args.out is not None:
                dc.ensure_private_dir(args.out.parent)
                args.out.write_text(prompt, encoding="utf-8")
                print(f"DISTILL_PROMPT_WRITTEN bytes={len(prompt.encode('utf-8'))}")
            else:
                sys.stdout.write(prompt)
            return 0

        if args.cmd == "record":
            brief = cbp.strict_json(cbp.read_text_strict(args.brief), args.brief.name)
            raw_bytes = args.response.read_bytes()
            env = build_extract_envelope(
                brief=brief,
                raw_response_bytes=raw_bytes,
                model_id=args.model_id,
                input_tokens=_parse_token_arg(args.input_tokens),
                output_tokens=_parse_token_arg(args.output_tokens),
            )
            dc.ensure_private_dir(args.out.parent)
            args.out.write_bytes(dc.canonical_json_bytes(env))
            print(
                f"DISTILL_EXTRACT_RECORDED items={env['item_count']} "
                f"omitted={env['omitted_fields_count']} in_bytes={env['usage']['input_bytes']} "
                f"out_bytes={env['usage']['output_bytes']}"
            )
            return 0

        if args.cmd == "batch-stats":
            files = sorted(args.extract_dir.glob("extract-*.json"))
            stats = aggregate_extract_stats(files, total_book_sections=args.total_book_sections)
            sys.stdout.write(dc.canonical_json_bytes(stats).decode("utf-8"))
            return 0
    except (dc.DistillError, cbp.PackageError, OSError, json.JSONDecodeError) as exc:
        print(f"DISTILL_EXTRACT_FAIL {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
