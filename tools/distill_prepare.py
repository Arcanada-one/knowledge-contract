#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Stage 7 (distill) step 1: deterministically cut a book-package/2 into section briefs.

Reads a `book-package/2` package strictly read-only, drops contents pages (TOC),
indexes, and bibliographies, splits the remaining objects into bounded sections
with a fixed size limit, and writes one brief JSON per section plus a prepare
manifest outside the package directory.

Two runs on identical inputs produce byte-identical output.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import distill_common as dc  # noqa: E402

DEFAULT_MAX_CHARS = 12000
DEFAULT_MAX_OBJECTS = 40

_TOC_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:table\s+of\s+contents|contents|brief\s+contents|detailed\s+contents|"
    r"оглавление|содержание|inhaltsverzeichnis|sommaire)\b",
    re.IGNORECASE,
)
_INDEX_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:index|subject\s+index|author\s+index|name\s+index|general\s+index|"
    r"указатель|предметный\s+указатель|именной\s+указатель|sachregister)\b",
    re.IGNORECASE,
)
_BIB_HEADING_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:bibliography|references|works\s+cited|selected\s+bibliography|"
    r"further\s+reading|список\s+литературы|библиография|литература|literaturverzeichnis)\b",
    re.IGNORECASE,
)
_CHAPTER_HEADING_RE = re.compile(
    r"^(?:#{1,3}\s+|chapter\s+\d+\b|part\s+[ivx0-9]+\b|глава\s+\d+\b|раздел\s+\d+\b)",
    re.IGNORECASE,
)
_TOC_DOT_LEADER_RE = re.compile(r"\.{4,}\s*\d+\s*$")
_INDEX_ENTRY_RE = re.compile(r"^[^.?!]{2,60},\s*\d+(?:\s*[-–]\s*\d+)?(?:,\s*\d+(?:\s*[-–]\s*\d+)?)+$")

DEFAULT_BOOK_NOTE_MAX_CHARS = 1600
_BOOK_NOTE_STRONG_PATTERNS = (
    re.compile(r"\bno\s+examples?\b[^.\n]{0,80}\b(?:required|mandatory)\b", re.IGNORECASE),
    re.compile(
        r"\bexamples?\s+(?:are|is)\s+(?:not\s+required|not\s+mandatory|optional|non-normative|illustrative|notional)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\bnotional\s+(?:implementation\s+)?examples?\b", re.IGNORECASE),
    re.compile(r"\border\s+of\b[^.\n]{0,120}\bnot\s+intended\s+to\s+imply\b", re.IGNORECASE),
    re.compile(r"\brfc\s*2119\b", re.IGNORECASE),
    re.compile(r"\bkey\s+words?\b[^.\n]{0,80}\b(?:must|shall|should)\b", re.IGNORECASE),
)
_BOOK_NOTE_MEDIUM_PATTERNS = (
    re.compile(r"\b(?:non-normative|normative|informative)\b", re.IGNORECASE),
    re.compile(r"\bdoes\s+not\s+prescribe\b", re.IGNORECASE),
    re.compile(r"\bnot\s+the\s+only\s+feasible\b", re.IGNORECASE),
    re.compile(r"\bsequence\s+of\s+implementation\b", re.IGNORECASE),
    re.compile(r"\bnot\s+prioritized\b", re.IGNORECASE),
    re.compile(r"\bterms?\s+like\b[^.\n]{0,120}\bnot\s+defined\b", re.IGNORECASE),
    re.compile(r"\bscope\s+and\s+conventions?\b", re.IGNORECASE),
)


def _score_disclaimer_paragraph(para: str) -> int:
    clean = dc.collapse_whitespace(para)
    if len(clean) < 25:
        return 0
    # Skip pipe-table rows and bare markdown headings
    first = para.strip().splitlines()[0].strip() if para.strip() else ""
    if first.startswith("|") or first.startswith("#"):
        return 0
    score = 0
    for pat in _BOOK_NOTE_STRONG_PATTERNS:
        if pat.search(clean):
            score += 4
    for pat in _BOOK_NOTE_MEDIUM_PATTERNS:
        if pat.search(clean):
            score += 2
    return score


def _split_paragraphs_for_note(text: str) -> list[str]:
    """Split page text into paragraphs (splitting on blank lines or bullet boundaries)."""
    chunks: list[str] = []
    cur: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            if cur:
                chunks.append("\n".join(cur))
                cur = []
            continue
        if s.startswith(("•", "- ", "* ")) and cur:
            chunks.append("\n".join(cur))
            cur = [s]
            continue
        cur.append(s)
    if cur:
        chunks.append("\n".join(cur))
    return chunks


def detect_book_note(
    pkg: dc.LoadedPackage,
    max_chars: int = DEFAULT_BOOK_NOTE_MAX_CHARS,
) -> dict[str, Any] | None:
    """Deterministically extract one book-level scope/examples/terminology note with its page."""
    candidates: list[tuple[int, int, Any, str, str]] = []
    # Tuple: (-total_score, order_rank, page, source_label, combined_text)

    def _evaluate_source(order_rank: int, page: Any, source_label: str, text: str) -> None:
        paras = _split_paragraphs_for_note(text)
        scored = [(idx, _score_disclaimer_paragraph(p), dc.collapse_whitespace(p)) for idx, p in enumerate(paras)]
        hits = [(idx, sc, txt) for idx, sc, txt in scored if sc >= 2]
        if not hits:
            return
        total_score = sum(sc for _, sc, _ in hits)
        if total_score < 4:
            return
        selected: list[str] = []
        used = 0
        for _, _, txt in hits:
            extra = len(txt) + (2 if selected else 0)
            if selected and used + extra > max_chars:
                break
            selected.append(txt[:max_chars] if not selected and len(txt) > max_chars else txt)
            used += extra
        passage = "\n\n".join(selected).strip()
        if passage:
            candidates.append((-total_score, order_rank, page, source_label, passage))

    if pkg.document_pages:
        for rank, page_num in enumerate(sorted(pkg.document_pages)):
            _evaluate_source(rank, page_num, "document.md", pkg.document_pages[page_num])
    else:
        for rank, obj in enumerate(pkg.objects):
            int_pages, str_locs = dc.object_anchor_pages(obj)
            page: Any = int_pages[0] if int_pages else (str_locs[0] if str_locs else "unknown")
            _evaluate_source(rank, page, obj["object_id"], str(obj.get("text", "")))

    if not candidates:
        return None
    candidates.sort(key=lambda t: (t[0], t[1]))
    _, _, best_page, best_source, best_text = candidates[0]
    return {
        "page": best_page,
        "source": best_source,
        "text": best_text,
        "selection": "auto_detected",
    }


def _parse_book_note_page(raw: str) -> int | str:
    stripped = raw.strip()
    if not stripped:
        raise dc.DistillError("DISTILL-ARGS", "book-note-page must be non-empty")
    if stripped.isdigit() and int(stripped) >= 1:
        return int(stripped)
    return stripped


def classify_dropped_matter(obj: dict[str, Any]) -> str | None:
    """Return drop reason ('toc', 'index', 'bibliography') or None if substantive."""
    text = str(obj.get("text", "")).strip()
    if not text:
        return "empty"

    first_line = text.splitlines()[0].strip()
    if _TOC_HEADING_RE.match(first_line):
        return "toc"
    if _INDEX_HEADING_RE.match(first_line):
        return "index"
    if _BIB_HEADING_RE.match(first_line):
        return "bibliography"

    # Check anchor section_id hints if present
    for anchor in obj.get("evidence", []):
        if isinstance(anchor, dict) and anchor.get("kind") == "section_block":
            sec = str(anchor.get("section_id", "")).lower()
            if any(tok in sec for tok in ("toc", "contents")):
                return "toc"
            if any(tok in sec for tok in ("bibliography", "references", "works-cited")):
                return "bibliography"
            if re.search(r"(?:^|[._-])index(?:$|[._-])", sec):
                return "index"

    # Dense dotted-leader TOC lines (>= 3 lines matching)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) >= 3:
        dot_hits = sum(1 for ln in lines if _TOC_DOT_LEADER_RE.search(ln))
        if dot_hits >= 3 and dot_hits / len(lines) >= 0.5:
            return "toc"
        idx_hits = sum(1 for ln in lines if _INDEX_ENTRY_RE.match(ln))
        if idx_hits >= 3 and idx_hits / len(lines) >= 0.5:
            return "index"

    return None


def _is_section_boundary(obj: dict[str, Any]) -> bool:
    text = str(obj.get("text", "")).strip()
    first_line = text.splitlines()[0].strip() if text else ""
    if _CHAPTER_HEADING_RE.match(first_line):
        return True
    if obj.get("object_kind") == "other_structure" and first_line.startswith("#"):
        return True
    return False


def _section_title(objects: list[dict[str, Any]], index: int) -> str:
    for obj in objects:
        text = str(obj.get("text", "")).strip()
        if text:
            first_line = text.splitlines()[0].strip().lstrip("#").strip()
            if first_line:
                return first_line[:120]
    return f"Section {index}"


def _page_range(objects: list[dict[str, Any]]) -> dict[str, Any]:
    int_pages: list[int] = []
    str_locs: list[str] = []
    for obj in objects:
        ip, sl = dc.object_anchor_pages(obj)
        int_pages.extend(ip)
        str_locs.extend(sl)
    if int_pages:
        return {"kind": "page", "start": min(int_pages), "end": max(int_pages)}
    if str_locs:
        uniq = sorted(set(str_locs))
        return {"kind": "locator", "start": uniq[0], "end": uniq[-1]}
    return {"kind": "unknown", "start": None, "end": None}


def _brief_object_record(obj: dict[str, Any]) -> dict[str, Any]:
    int_pages, str_locs = dc.object_anchor_pages(obj)
    return {
        "object_id": obj["object_id"],
        "object_kind": obj.get("object_kind", "unknown"),
        "pages": int_pages if int_pages else str_locs,
        "text": obj.get("text", ""),
    }


DEFAULT_NEIGHBOUR_MAX_CHARS = 2000


def _parse_pipe_tables(lines: list[str]) -> list[tuple[int, int, str, str, list[str]]]:
    """Return contiguous pipe-table blocks as (start_idx, end_idx_inclusive, header, sep, data_rows)."""
    blocks: list[tuple[int, int, str, str, list[str]]] = []
    i = 0
    n = len(lines)
    while i < n - 1:
        if "|" in lines[i] and dc._TABLE_SEP_RE.match(lines[i + 1]):
            header = lines[i].strip()
            sep = lines[i + 1].strip()
            data_rows: list[str] = []
            j = i + 2
            while j < n and lines[j].strip() and "|" in lines[j]:
                if not dc._TABLE_SEP_RE.match(lines[j]):
                    data_rows.append(lines[j].strip())
                j += 1
            blocks.append((i, j - 1, header, sep, data_rows))
            i = j
        else:
            i += 1
    return blocks


def _object_boundary_excerpt(obj: dict[str, Any], side: str) -> str:
    text = str(obj.get("text", "")).strip()
    if not text:
        return ""
    lines = text.splitlines()
    non_empty_indices = [idx for idx, ln in enumerate(lines) if ln.strip()]
    if not non_empty_indices:
        return ""
    tables = _parse_pipe_tables(lines)
    if side == "next":
        first_idx = non_empty_indices[0]
        for start_i, end_i, header, sep, data_rows in tables:
            if start_i <= first_idx <= end_i:
                return f"{header}\n{sep}\n{data_rows[0]}" if data_rows else header
        return lines[first_idx].strip()
    last_idx = non_empty_indices[-1]
    for start_i, end_i, header, sep, data_rows in tables:
        if start_i <= last_idx <= end_i:
            return f"{header}\n{sep}\n{data_rows[-1]}" if data_rows else header
    return lines[last_idx].strip()


def _build_neighbour_side(
    sec_objs: list[dict[str, Any]],
    sec_idx: int,
    side: str,
) -> dict[str, Any]:
    """Build a read-only neighbour boundary record (last heading/row of previous or first of next)."""
    if side == "previous":
        primary = sec_objs[-1]
        excerpt = _object_boundary_excerpt(primary, "previous")
        used_objs = [primary]
    else:
        primary = sec_objs[0]
        excerpt = _object_boundary_excerpt(primary, "next")
        used_objs = [primary]
        # If the next section opens with a bare heading line, also show the first row/line after it.
        primary_lines = [ln.strip() for ln in str(primary.get("text", "")).splitlines() if ln.strip()]
        if len(primary_lines) == 1 and primary_lines[0].startswith("#") and len(sec_objs) > 1:
            follow_excerpt = _object_boundary_excerpt(sec_objs[1], "next")
            if follow_excerpt:
                excerpt = f"{excerpt}\n{follow_excerpt}"
                used_objs.append(sec_objs[1])

    if len(excerpt) > DEFAULT_NEIGHBOUR_MAX_CHARS:
        excerpt = excerpt[:DEFAULT_NEIGHBOUR_MAX_CHARS]

    int_pages: list[int] = []
    str_locs: list[str] = []
    for o in used_objs:
        ip, sl = dc.object_anchor_pages(o)
        int_pages.extend(ip)
        str_locs.extend(sl)
    pages: list[Any] = sorted(set(int_pages)) if int_pages else sorted(set(str_locs))

    return {
        "section_index": sec_idx,
        "section_id": f"sec-{sec_idx:04d}",
        "section_title": _section_title(sec_objs, sec_idx),
        "object_id": primary["object_id"],
        "object_ids": [o["object_id"] for o in used_objs],
        "pages": pages,
        "excerpt": excerpt,
    }


def _parse_section_filter(spec: str | None) -> set[int] | None:
    if not spec:
        return None
    selected: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo_s, hi_s = part.split("-", 1)
            lo, hi = int(lo_s), int(hi_s)
            if lo < 1 or hi < lo:
                raise dc.DistillError("DISTILL-ARGS", f"invalid section range {part!r}")
            selected.update(range(lo, hi + 1))
        else:
            val = int(part)
            if val < 1:
                raise dc.DistillError("DISTILL-ARGS", f"invalid section index {part!r}")
            selected.add(val)
    return selected


def prepare_package(
    package_dir: Path,
    out_dir: Path,
    max_chars: int = DEFAULT_MAX_CHARS,
    max_objects: int = DEFAULT_MAX_OBJECTS,
    sections_filter: set[int] | None = None,
    book_note_page: int | str | None = None,
    book_note_text: str | None = None,
) -> dict[str, Any]:
    """Cut `package_dir` into deterministic section briefs in `out_dir`."""
    if max_chars < 200:
        raise dc.DistillError("DISTILL-ARGS", "max_chars must be at least 200")
    if max_objects < 1:
        raise dc.DistillError("DISTILL-ARGS", "max_objects must be at least 1")
    if (book_note_page is None) != (book_note_text is None):
        raise dc.DistillError("DISTILL-ARGS", "book_note_page and book_note_text must be provided together")

    pkg = dc.load_book_package(package_dir)
    dc.assert_out_outside_package(out_dir, pkg.root)
    dc.ensure_private_dir(out_dir)

    if book_note_text is not None and book_note_page is not None:
        if not book_note_text.strip():
            raise dc.DistillError("DISTILL-BOOK-NOTE", "book_note_text must be non-empty")
        if not dc.quote_matches_page_in_package(book_note_text, book_note_page, pkg):
            raise dc.DistillError(
                "DISTILL-BOOK-NOTE",
                f"book_note_text does not stand word-for-word at page {book_note_page!r} in the source package",
            )
        book_note: dict[str, Any] | None = {
            "page": book_note_page,
            "source": "explicit",
            "text": dc.collapse_whitespace(book_note_text),
            "selection": "explicit",
        }
    else:
        book_note = detect_book_note(pkg)

    dropped: list[dict[str, str]] = []
    kept: list[dict[str, Any]] = []
    active_drop_section: str | None = None

    for obj in pkg.objects:
        reason = classify_dropped_matter(obj)
        if reason is not None:
            dropped.append({"object_id": obj["object_id"], "reason": reason})
            if reason in ("toc", "index", "bibliography"):
                active_drop_section = reason
            continue
        # If we are inside a dropped back/front-matter section (e.g. bibliography entries
        # under a Bibliography heading), drop until a new chapter/section boundary appears.
        if active_drop_section is not None:
            if _is_section_boundary(obj):
                active_drop_section = None
            else:
                # Stay dropped if it shares the same page or section_id as a dropped section,
                # or if it is a bibliography/index continuation.
                dropped.append({"object_id": obj["object_id"], "reason": f"{active_drop_section}_continuation"})
                continue
        kept.append(obj)

    # Partition kept objects deterministically into bounded sections
    raw_sections: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    current_chars = 0

    for obj in kept:
        obj_len = len(str(obj.get("text", "")))
        starts_new_chapter = bool(current) and _is_section_boundary(obj)
        exceeds_limit = bool(current) and (
            current_chars + obj_len > max_chars or len(current) >= max_objects
        )
        if starts_new_chapter or exceeds_limit:
            raw_sections.append(current)
            current = []
            current_chars = 0
        current.append(obj)
        current_chars += obj_len
    if current:
        raw_sections.append(current)

    brief_entries: list[dict[str, Any]] = []
    work_title = pkg.manifest.get("work", {}).get("title", "")
    language = pkg.manifest.get("edition", {}).get("language", "unknown")
    rights_class = pkg.manifest.get("rights", {}).get("license_class", "unknown")

    for idx, sec_objs in enumerate(raw_sections, 1):
        if sections_filter is not None and idx not in sections_filter:
            continue
        sec_id = f"sec-{idx:04d}"
        brief_name = f"brief-{idx:04d}.json"
        brief_objs = [_brief_object_record(o) for o in sec_objs]
        char_count = sum(len(o["text"]) for o in brief_objs)
        prev_neighbour = (
            _build_neighbour_side(raw_sections[idx - 2], idx - 1, "previous")
            if idx > 1
            else None
        )
        next_neighbour = (
            _build_neighbour_side(raw_sections[idx], idx + 1, "next")
            if idx < len(raw_sections)
            else None
        )
        brief = {
            "schema": dc.BRIEF_SCHEMA,
            "package_id": pkg.manifest["package_id"],
            "document_id": pkg.document_id,
            "manifest_digest": pkg.manifest_digest,
            "work_title": work_title,
            "language": language,
            "rights_class": rights_class,
            "book_note": book_note,
            "section_index": idx,
            "section_id": sec_id,
            "section_title": _section_title(sec_objs, idx),
            "page_range": _page_range(sec_objs),
            "max_chars": max_chars,
            "max_objects": max_objects,
            "char_count": char_count,
            "object_count": len(brief_objs),
            "neighbour": {
                "role": "neighbour",
                "quotable": False,
                "previous": prev_neighbour,
                "next": next_neighbour,
            },
            "objects": brief_objs,
            "extraction_contract": {
                "artifact_types": list(dc.ARTIFACT_TYPES),
                "source_forces": list(dc.SOURCE_FORCES),
                "steps_complete_values": list(dc.STEPS_COMPLETE_VALUES),
                "required_status": dc.REQUIRED_STATUS,
                "max_quote_words": dc.MAX_QUOTE_WORDS,
                "evidence_fields": ["object_id", "page", "quote"],
                "neighbour_rule": "neighbour context is read-only boundary context and MUST NOT be quoted or cited as evidence",
                "normative_force_rules": {
                    "required_field": "source_force",
                    "disallowed_for_constraint_and_success_criterion": ["example", "description", "unknown"],
                    "recommended_constraint_must_keep": "should",
                    "example_skill_or_step_must_say": "example",
                    "example_place_cannot_claim": ["required", "recommended"],
                },
                "blueprint_steps_rule": (
                    "at least 2 steps, each with its own (object_id, page, quote) anchor, in source order unless "
                    "order_meaning='unordered' with source_order_note; every Blueprint MUST state "
                    "steps_complete ('yes'|'no'|'unknown') and omitted_steps naming each left-out step by number or place"
                ),
                "omitted_fields_rule": "omit any field not supported by the source text and list its name in omitted_fields",
            },
        }
        brief_bytes = dc.canonical_json_bytes(brief)
        (out_dir / brief_name).write_bytes(brief_bytes)
        brief_entries.append(
            {
                "section_index": idx,
                "section_id": sec_id,
                "section_title": brief["section_title"],
                "file": brief_name,
                "sha256": dc.sha256_bytes(brief_bytes),
                "bytes": len(brief_bytes),
                "char_count": char_count,
                "object_count": len(brief_objs),
                "page_range": brief["page_range"],
            }
        )

    prepare_manifest = {
        "schema": dc.PREPARE_MANIFEST_SCHEMA,
        "tool": {"name": "kc-distill-prepare", "version": dc.DISTILL_TOOL_VERSION},
        "package_id": pkg.manifest["package_id"],
        "document_id": pkg.document_id,
        "manifest_digest": pkg.manifest_digest,
        "objects_sha256": pkg.objects_sha256,
        "rights_class": rights_class,
        "book_note": book_note,
        "max_chars": max_chars,
        "max_objects": max_objects,
        "total_objects": len(pkg.objects),
        "kept_objects": len(kept),
        "dropped_objects_count": len(dropped),
        "dropped_objects": dropped,
        "total_sections": len(raw_sections),
        "emitted_sections": len(brief_entries),
        "briefs": brief_entries,
        "kc2_admission": "not_measured",
    }
    manifest_bytes = dc.canonical_json_bytes(prepare_manifest)
    (out_dir / "prepare-manifest.json").write_bytes(manifest_bytes)
    return prepare_manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 7 prepare: deterministically cut a book-package/2 into section briefs."
    )
    parser.add_argument("--package", required=True, type=Path, help="Path to read-only book-package/2 directory")
    parser.add_argument("--out", required=True, type=Path, help="Output directory outside the package and outside Git")
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS, help="Max characters per section brief")
    parser.add_argument("--max-objects", type=int, default=DEFAULT_MAX_OBJECTS, help="Max objects per section brief")
    parser.add_argument(
        "--sections",
        default=None,
        help="Optional 1-based section filter, e.g. '1' or '1-3,5'",
    )
    parser.add_argument(
        "--book-note-page",
        default=None,
        help="Optional explicit page/locator for the book-level scope/examples/terminology note",
    )
    parser.add_argument(
        "--book-note-text",
        default=None,
        help="Optional explicit verbatim book-level scope/examples/terminology passage (verified against package)",
    )
    args = parser.parse_args(argv)
    try:
        sec_filter = _parse_section_filter(args.sections)
        note_page = _parse_book_note_page(args.book_note_page) if args.book_note_page is not None else None
        manifest = prepare_package(
            package_dir=args.package,
            out_dir=args.out,
            max_chars=args.max_chars,
            max_objects=args.max_objects,
            sections_filter=sec_filter,
            book_note_page=note_page,
            book_note_text=args.book_note_text,
        )
    except (dc.DistillError, ValueError) as exc:
        print(f"DISTILL_PREPARE_FAIL {exc}", file=sys.stderr)
        return 1
    print(
        f"DISTILL_PREPARE_PASS sections={manifest['emitted_sections']}/{manifest['total_sections']} "
        f"kept={manifest['kept_objects']} dropped={manifest['dropped_objects_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
