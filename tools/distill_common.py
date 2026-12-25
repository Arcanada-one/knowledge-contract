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

DISTILL_TOOL_VERSION = "0.1.0"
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
MAX_QUOTE_WORDS = 25
REQUIRED_STATUS = "candidate"

REPO = Path(__file__).resolve().parents[1]
PIPELINE_RECEIPT_SCHEMA_PATH = REPO / "schemas" / "pipeline-receipt.schema.json"

_WS_RE = re.compile(r"\s+")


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
    objects_sha256: str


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
    for rec in raw_objects:
        if not isinstance(rec, dict) or not isinstance(rec.get("object_id"), str):
            raise DistillError("DISTILL-PACKAGE", "objects.jsonl contains a record without string object_id")
        oid = rec["object_id"]
        if oid in objects_by_id:
            raise DistillError("DISTILL-PACKAGE", f"duplicate object_id {oid!r} in objects.jsonl")
        objects.append(rec)
        objects_by_id[oid] = rec

    return LoadedPackage(
        root=root,
        manifest=manifest,
        manifest_digest=manifest_digest,
        document_id=document_id,
        objects=tuple(objects),
        objects_by_id=objects_by_id,
        objects_sha256=actual_obj_sha,
    )


def redact_evidence_for_public(evidence: dict[str, Any]) -> dict[str, Any]:
    """Replace verbatim `quote` with its sha256 while preserving place anchors."""
    out = dict(evidence)
    quote = out.pop("quote", None)
    if isinstance(quote, str):
        out["quote_sha256"] = sha256_text(quote)
        out["quote_word_count"] = word_count(quote)
    return out
