#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Shared deterministic utilities for Stage 7 operational knowledge distillation.

Reads `book-package/2` packages strictly read-only (never writes inside the
package tree), normalizes quotes for verbatim word-for-word verification, and
provides canonical JSON/JSONL serialization.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book_package as cbp  # noqa: E402

DISTILL_TOOL_VERSION = "0.3.0"
BRIEF_SCHEMA = "KCDistillBrief/v1"
PREPARE_MANIFEST_SCHEMA = "KCDistillPrepareManifest/v1"
EXTRACT_SCHEMA = "KCDistillExtract/v1"
CHECK_REPORT_SCHEMA = "KCDistillCheckReport/v1"

ARTIFACT_TYPES = (
    "Role",
    "Competency",
    "Skill",
    "Blueprint",
    "Constraint",
    "SuccessCriterion",
)
ARTIFACT_TYPE_SET = frozenset(ARTIFACT_TYPES)

SOURCE_FORCES = (
    "required",
    "recommended",
    "example",
    "description",
    "unknown",
)
SOURCE_FORCE_SET = frozenset(SOURCE_FORCES)
NORMATIVE_RULE_FORCES = frozenset(("required", "recommended"))

ORDER_MEANINGS = ("ordered", "unordered")
ORDER_MEANING_SET = frozenset(ORDER_MEANINGS)

STEPS_COMPLETE_VALUES = ("yes", "no", "unknown")
STEPS_COMPLETE_SET = frozenset(STEPS_COMPLETE_VALUES)

MAX_QUOTE_WORDS = 25
REQUIRED_STATUS = "candidate"

REPO = Path(__file__).resolve().parents[1]
PIPELINE_RECEIPT_SCHEMA_PATH = REPO / "schemas" / "pipeline-receipt.schema.json"

_WS_RE = re.compile(r"\s+")
_DOC_PAGE_ANCHOR_RE = re.compile(r'<a\s+id=["\']p0*([1-9]\d*)["\']\s*>\s*</a>', re.IGNORECASE)
_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{2,}:?\s*\|)+\s*:?-{2,}:?\s*\|?\s*$")
_EXAMPLE_HEADER_RE = re.compile(r"\b(?:notional\s+implementation\s+)?examples?\b", re.IGNORECASE)
_INLINE_EXAMPLE_MARK_RE = re.compile(
    r"\b(?:notional\s+implementation\s+)?examples?(?:\s+\d+[a-z]?)?\s*[:—–-]",
    re.IGNORECASE,
)
_FOR_EXAMPLE_RE = re.compile(r"\bfor\s+example\b", re.IGNORECASE)
_MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
_STANDALONE_EXAMPLE_HEADING_RE = re.compile(
    r"^(?:notional\s+implementation\s+)?examples?\s*:?\s*$",
    re.IGNORECASE,
)


class DistillError(Exception):
    """Typed error carrying a stable DISTILL-* refusal code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


@dataclass(frozen=True)
class LoadedPackage:
    root: Path
    manifest: dict[str, Any]
    manifest_digest: str
    document_id: str
    objects: tuple[dict[str, Any], ...]
    objects_by_id: dict[str, dict[str, Any]]
    object_index_by_id: dict[str, int]
    objects_sha256: str
    document_md_text: str | None
    document_pages: dict[int, str]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def canonical_json_bytes(obj: Any) -> bytes:
    """Deterministic UTF-8 JSON bytes with sorted keys and trailing newline."""
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def canonical_jsonl_bytes(rows: list[dict[str, Any]]) -> bytes:
    """Deterministic UTF-8 JSONL bytes with sorted keys."""
    if not rows:
        return b""
    lines = [json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) for row in rows]
    return ("\n".join(lines) + "\n").encode("utf-8")


def ensure_private_dir(path: Path) -> Path:
    """Create output directory (if needed) with mode 0700."""
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


def assert_out_outside_package(out_dir: Path, package_dir: Path) -> None:
    """Refuse writing outputs inside the read-only source package directory."""
    resolved_out = out_dir.resolve()
    resolved_pkg = package_dir.resolve()
    if resolved_out == resolved_pkg or resolved_out.is_relative_to(resolved_pkg):
        raise DistillError(
            "DISTILL-OUTPUT-PATH",
            "output directory must be outside the read-only source book package directory",
        )


def collapse_whitespace(text: str) -> str:
    return _WS_RE.sub(" ", text.strip())


def normalize_name(name: str) -> str:
    return collapse_whitespace(name).casefold()


def word_count(text: str) -> int:
    stripped = text.strip()
    if not stripped:
        return 0
    return len(stripped.split())


def quote_matches_verbatim(quote: str, source_text: str) -> bool:
    """True iff `quote` stands word-for-word in `source_text`.

    Exact substring match succeeds immediately; otherwise whitespace runs are
    collapsed to single spaces on both sides so line wraps do not cause false
    negatives, while any word, spelling, or punctuation change is refused.
    """
    if not isinstance(quote, str) or not quote.strip():
        return False
    if quote in source_text:
        return True
    norm_quote = collapse_whitespace(quote)
    norm_source = collapse_whitespace(source_text)
    if not norm_quote:
        return False
    return norm_quote in norm_source


def quote_offset_in_text(quote: str, source_text: str) -> int | None:
    """Return 0-based character offset of whitespace-collapsed `quote` in `source_text`, or None."""
    if not isinstance(quote, str) or not quote.strip():
        return None
    norm_quote = collapse_whitespace(quote)
    norm_source = collapse_whitespace(source_text)
    if not norm_quote:
        return None
    idx = norm_source.find(norm_quote)
    return idx if idx >= 0 else None


def parse_document_md_pages(doc_text: str) -> dict[int, str]:
    """Split a `document.md` with `<a id="pNNNN"></a>` anchors into `{page_int: text}`."""
    matches = list(_DOC_PAGE_ANCHOR_RE.finditer(doc_text))
    if not matches:
        return {}
    pages: dict[int, str] = {}
    for i, m in enumerate(matches):
        page_num = int(m.group(1))
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(doc_text)
        chunk = doc_text[start:end].strip()
        if page_num in pages:
            pages[page_num] = pages[page_num] + "\n\n" + chunk
        else:
            pages[page_num] = chunk
    return pages


def _split_md_table_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _inline_example_reason(quote: str, block_text: str) -> str | None:
    norm_quote = collapse_whitespace(quote)
    norm_block = collapse_whitespace(block_text)
    idx = norm_block.find(norm_quote)
    if idx < 0:
        return None
    prefix = norm_block[:idx]
    if _INLINE_EXAMPLE_MARK_RE.search(prefix):
        return "inline 'Example' mark"
    last_sep = max(prefix.rfind("."), prefix.rfind("!"), prefix.rfind("?"), prefix.rfind(";"))
    sentence_prefix = prefix[last_sep + 1 :] if last_sep >= 0 else prefix
    if _FOR_EXAMPLE_RE.search(sentence_prefix):
        return "inline 'for example' mark"
    return None


def detect_example_place(quote: str, source_text: str) -> str | None:
    """Return a place description if EVERY occurrence of `quote` in `source_text` stands behind an Example column/heading/mark."""
    if not isinstance(quote, str) or not quote.strip() or not isinstance(source_text, str):
        return None

    lines = source_text.splitlines()

    # 1. Markdown pipe-table scan (handles tables preceded by blank/caption lines too)
    table_start: int | None = None
    for idx in range(len(lines) - 1):
        if "|" in lines[idx] and _TABLE_SEP_RE.match(lines[idx + 1]):
            table_start = idx
            break

    if table_start is not None:
        headers = _split_md_table_row(lines[table_start])
        example_cols = {
            ci: hdr
            for ci, hdr in enumerate(headers)
            if _EXAMPLE_HEADER_RE.search(hdr)
        }
        cell_reasons: list[str | None] = []
        for row_line in lines[table_start + 2 :]:
            if "|" not in row_line:
                continue
            cells = _split_md_table_row(row_line)
            for ci, cell in enumerate(cells):
                if quote_matches_verbatim(quote, cell):
                    if ci in example_cols:
                        cell_reasons.append(f"table column {example_cols[ci]!r}")
                    else:
                        cell_reasons.append(_inline_example_reason(quote, cell))
        if cell_reasons:
            if all(r is not None for r in cell_reasons):
                return cell_reasons[0]
            return None

    # 2. Prose / structured text scan with heading stack and paragraph blocks
    heading_stack: list[tuple[int, str, bool]] = []
    blocks: list[tuple[str | None, str]] = []
    buf: list[str] = []

    def _active_example_heading() -> str | None:
        for _, htext, is_ex in reversed(heading_stack):
            if is_ex:
                return htext
        return None

    def _flush() -> None:
        if buf:
            blocks.append((_active_example_heading(), "\n".join(buf)))
            buf.clear()

    for line in lines:
        stripped = line.strip()
        m_head = _MD_HEADING_RE.match(stripped)
        if m_head:
            _flush()
            level = len(m_head.group(1))
            htext = stripped
            while heading_stack and heading_stack[-1][0] >= level:
                heading_stack.pop()
            heading_stack.append((level, htext, bool(_EXAMPLE_HEADER_RE.search(m_head.group(2)))))
            continue
        if _STANDALONE_EXAMPLE_HEADING_RE.match(stripped):
            _flush()
            while heading_stack and heading_stack[-1][0] >= 7:
                heading_stack.pop()
            heading_stack.append((7, stripped, True))
            continue
        if not stripped:
            _flush()
            continue
        buf.append(line)
    _flush()

    block_reasons: list[str | None] = []
    for ex_heading, block_text in blocks:
        if quote_matches_verbatim(quote, block_text):
            if ex_heading is not None:
                block_reasons.append(f"heading {ex_heading!r}")
            else:
                block_reasons.append(_inline_example_reason(quote, block_text))
    if block_reasons:
        if all(r is not None for r in block_reasons):
            return block_reasons[0]
        return None

    # 3. Fallback if quote spans paragraph breaks
    if quote_matches_verbatim(quote, source_text):
        return _inline_example_reason(quote, source_text)
    return None


def quote_matches_page_in_package(quote: str, page: Any, pkg: LoadedPackage) -> bool:
    """True iff `quote` stands word-for-word at `page` in `document.md` or in a matching `objects.jsonl` object."""
    if isinstance(page, int) and not isinstance(page, bool):
        doc_page_text = pkg.document_pages.get(page)
        if doc_page_text is not None and quote_matches_verbatim(quote, doc_page_text):
            return True
    for obj in pkg.objects:
        if page_matches_object(page, obj) and quote_matches_verbatim(quote, str(obj.get("text", ""))):
            return True
    return False


def object_anchor_pages(obj: dict[str, Any]) -> tuple[list[int], list[str]]:
    """Return (integer_pages, string_locators) from a KCBookObject/v2 record."""
    int_pages: list[int] = []
    str_locators: list[str] = []
    for anchor in obj.get("evidence", []):
        if not isinstance(anchor, dict):
            continue
        kind = anchor.get("kind")
        if kind == "page_bbox" and isinstance(anchor.get("page"), int) and not isinstance(anchor.get("page"), bool):
            int_pages.append(anchor["page"])
        elif kind == "slide_block" and isinstance(anchor.get("slide"), int) and not isinstance(anchor.get("slide"), bool):
            int_pages.append(anchor["slide"])
        elif kind == "section_block":
            sec = anchor.get("section_id")
            blk = anchor.get("block_id")
            if isinstance(sec, str):
                str_locators.append(sec)
                if isinstance(blk, str):
                    str_locators.append(f"{sec}:{blk}")
        elif kind == "spine_offset" and isinstance(anchor.get("spine_item"), str):
            str_locators.append(anchor["spine_item"])
        elif kind == "sheet_range" and isinstance(anchor.get("sheet"), str):
            str_locators.append(anchor["sheet"])
        elif kind == "json_pointer" and isinstance(anchor.get("pointer"), str):
            str_locators.append(anchor["pointer"])
    return sorted(set(int_pages)), sorted(set(str_locators))


def page_matches_object(page: Any, obj: dict[str, Any]) -> bool:
    """Verify that `page` matches an actual anchor of `obj`.

    When an object carries integer page anchors (`page_bbox` / `slide_block`),
    `page` MUST be a matching integer (not a bool, not a wrong page number).
    When an object carries only non-paged anchors (`section_block`, etc.),
    `page` must match one of its anchor locators.
    """
    int_pages, str_locators = object_anchor_pages(obj)
    if int_pages:
        if isinstance(page, bool) or not isinstance(page, int):
            return False
        return page in int_pages
    if str_locators:
        if not isinstance(page, str):
            return False
        return page in str_locators
    return False


def load_book_package(package_dir: Path) -> LoadedPackage:
    """Load and digest-verify a `book-package/2` directory strictly read-only."""
    root = Path(package_dir)
    manifest_path = cbp.safe_file(root, "manifest.json")
    if manifest_path is None:
        raise DistillError("DISTILL-PACKAGE", "manifest.json is missing, not a regular file, or a symlink")
    try:
        manifest_bytes = manifest_path.read_bytes()
        manifest = cbp.strict_json(manifest_bytes.decode("utf-8"), "manifest.json")
    except (cbp.PackageError, json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
        raise DistillError("DISTILL-PACKAGE", f"manifest.json unreadable: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("schema") != "KCBookPackageManifest/v2":
        raise DistillError("DISTILL-PACKAGE", "manifest.json is not a KCBookPackageManifest/v2 object")

    manifest_digest = sha256_bytes(manifest_bytes)
    rep = manifest.get("representation")
    if not isinstance(rep, dict) or not isinstance(rep.get("source_sha256"), str):
        raise DistillError("DISTILL-PACKAGE", "manifest.representation.source_sha256 is missing")
    document_id = f"d_{rep['source_sha256']}"

    comps = manifest.get("components")
    if not isinstance(comps, dict) or not isinstance(comps.get("objects"), dict):
        raise DistillError("DISTILL-PACKAGE", "manifest.components.objects is missing")
    obj_meta = comps["objects"]
    obj_rel = obj_meta.get("path")
    expected_obj_sha = obj_meta.get("sha256")
    if not isinstance(obj_rel, str) or not isinstance(expected_obj_sha, str):
        raise DistillError("DISTILL-PACKAGE", "manifest.components.objects path/sha256 missing")
    obj_path = cbp.safe_file(root, obj_rel)
    if obj_path is None:
        raise DistillError("DISTILL-PACKAGE", f"objects file {obj_rel!r} is missing or unsafe")
    actual_obj_sha = cbp.sha256_file(obj_path)
    if actual_obj_sha != expected_obj_sha:
        raise DistillError(
            "DISTILL-DIGEST",
            f"objects file sha256 {actual_obj_sha} differs from manifest {expected_obj_sha}",
        )
    try:
        raw_objects = cbp.read_jsonl(obj_path)
    except cbp.PackageError as exc:
        raise DistillError("DISTILL-PACKAGE", f"objects.jsonl invalid: {exc}") from exc

    objects: list[dict[str, Any]] = []
    objects_by_id: dict[str, dict[str, Any]] = {}
    object_index_by_id: dict[str, int] = {}
    for rec in raw_objects:
        if not isinstance(rec, dict) or not isinstance(rec.get("object_id"), str):
            raise DistillError("DISTILL-PACKAGE", "objects.jsonl contains a record without string object_id")
        oid = rec["object_id"]
        if oid in objects_by_id:
            raise DistillError("DISTILL-PACKAGE", f"duplicate object_id {oid!r} in objects.jsonl")
        object_index_by_id[oid] = len(objects)
        objects.append(rec)
        objects_by_id[oid] = rec

    doc_md_text: str | None = None
    doc_pages: dict[int, str] = {}
    doc_meta = comps.get("document_md")
    if isinstance(doc_meta, dict) and isinstance(doc_meta.get("path"), str) and isinstance(doc_meta.get("sha256"), str):
        doc_path = cbp.safe_file(root, doc_meta["path"])
        if doc_path is not None:
            actual_doc_sha = cbp.sha256_file(doc_path)
            if actual_doc_sha != doc_meta["sha256"]:
                raise DistillError(
                    "DISTILL-DIGEST",
                    f"document_md sha256 {actual_doc_sha} differs from manifest {doc_meta['sha256']}",
                )
            try:
                doc_md_text = doc_path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                raise DistillError("DISTILL-PACKAGE", f"document_md unreadable: {exc}") from exc
            doc_pages = parse_document_md_pages(doc_md_text)

    return LoadedPackage(
        root=root,
        manifest=manifest,
        manifest_digest=manifest_digest,
        document_id=document_id,
        objects=tuple(objects),
        objects_by_id=objects_by_id,
        object_index_by_id=object_index_by_id,
        objects_sha256=actual_obj_sha,
        document_md_text=doc_md_text,
        document_pages=doc_pages,
    )


def redact_evidence_for_public(evidence: dict[str, Any]) -> dict[str, Any]:
    """Replace verbatim `quote` with its sha256 while preserving place anchors."""
    out = dict(evidence)
    quote = out.pop("quote", None)
    if isinstance(quote, str):
        out["quote_sha256"] = sha256_text(quote)
        out["quote_word_count"] = word_count(quote)
    return out
