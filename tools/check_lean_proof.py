#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Pavel Valentov and Knowledge Contract Arcana contributors
# SPDX-License-Identifier: Apache-2.0
"""Build the counting-argument proof from its public files alone and check it.

Everything runs in a fresh temporary copy of proofs/counting-argument/. Without --controls the proof must
pass. With --controls each planted change must be refused, for the reason named for it.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROOF = ROOT / "proofs" / "counting-argument"
AUDIT = ROOT / "tools" / "lean_axiom_audit.lean"
VERSION = "4.37.1"
ALLOWED = {"propext", "Classical.choice", "Quot.sound"}
# The reviewed statements and the build description. A change here needs a new review of the statements.
REVIEWED = {
    "Counting.lean": "d16a27e6cfb2965afcc08589bcec20bd64036c879b123aebf409d5b2e8b966b6",
    "Bytes.lean": "f408663042c5e5d00f9dfc758fc2b1a3370c821742955558f08cae86614cef12",
    "MustFail.lean": "557f9fc95934dc8d67b0886e007951e4790c840b179e45f31c239ec089e6379c",
    "MustFailBytes.lean": "a7f170112f8e911ae81be38e3f44f3e0f89278ee3a2c5f7f512a3a1caae64eaf",
    "lakefile.toml": "e42175ee72281f7e9674b14726bb4ee3e7f1960f8a22f766ebb675781ed8bd8d",
    "lake-manifest.json": "e56a893055182797f95b7510c0aeb41b16d49dd030d0607910fc3fc15bc006cb",
    "lean-toolchain": "8fb7c58358b1b6d48fcc33c9b1346e0b3e1e0fca517e1e3c0f8d36860b75c205",
}
LISTED = ["Counting." + name for name in (
    "s5a s5a_task s5b s5b_count s5b_tight s5c s5d s5d_total s5d_share s5d_share_below s5d_share_above "
    "s5d_share_sharp need_injective need_nodup need_short_images s5c_need_injective s5c_need_shortened "
    "s5c_need_all_strings s5a_le_false s5b_sharper_false s5c_words s5c_bytes bytes_need_lossless").split()]
# Line of the first error inside each false theorem.
MUST_FAIL = {"MustFail.lean": {10, 14, 18, 22, 27, 30}, "MustFailBytes.lean": {6, 10}}


class Refused(Exception):
    pass


def run(binaries: Path, folder: Path, *arguments: str) -> tuple[int, str]:
    env = {"PATH": f"{binaries}:/usr/bin:/bin", "HOME": str(folder), "LANG": "C.UTF-8"}
    done = subprocess.run([str(binaries / arguments[0]), *arguments[1:]], cwd=folder, env=env,
                          capture_output=True, text=True, timeout=600)
    return done.returncode, done.stdout + done.stderr


def check_pins(folder: Path) -> None:
    for name, expected in REVIEWED.items():
        if sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise Refused(f"PIN: {name} is not the reviewed file")
    extra = sorted(p.name for p in folder.glob("*.lean") if p.name not in REVIEWED)
    if extra:
        raise Refused(f"PIN: unreviewed Lean files {extra}")


def check_axiom_lines(log: str) -> None:
    found: dict[str, set[str]] = {}
    for name, axioms in re.findall(r"'([^']+)' depends on axioms: \[([^\]]*)\]", log):
        found[name] = {item.strip() for item in axioms.split(",") if item.strip()}
    for name in re.findall(r"'([^']+)' does not depend on any axioms", log):
        found[name] = set()
    missing = [name for name in LISTED if name not in found]
    if missing:
        raise Refused(f"AXIOMS: no line for {missing}")
    for name, axioms in found.items():
        if axioms - ALLOWED:
            raise Refused(f"AXIOMS: {name} uses {sorted(axioms - ALLOWED)}")


def check(binaries: Path, folder: Path, pins: bool = True) -> None:
    code, out = run(binaries, folder, "lean", "--version")
    if code or f"version {VERSION}," not in out:
        raise Refused(f"VERSION: expected {VERSION}, got {out.strip()}")
    if pins:
        check_pins(folder)
    code, log = run(binaries, folder, "lake", "build")
    print(log)
    if code:
        raise Refused("BUILD: lake build failed")
    check_axiom_lines(log)
    code, out = run(binaries, folder, "lake", "env", "lean", str(folder / "audit" / "Audit.lean"))
    print(out)
    if code or "AUDIT OK:" not in out:
        raise Refused("AUDIT: " + out.strip()[:600])
    code, out = run(binaries, folder, "lake", "env", "leanchecker", "Counting", "Bytes")
    print(out)
    if code:
        raise Refused("LEANCHECKER: exit " + str(code))
    for name, lines in MUST_FAIL.items():
        code, out = run(binaries, folder, "lake", "env", "lean", name)
        refused = {int(line) for line in re.findall(rf"{re.escape(name)}:(\d+):\d+: error", out)}
        if code != 1 or refused != lines:
            raise Refused(f"MUSTFAIL: {name} exit {code}, errors on lines {sorted(refused)}, expected {sorted(lines)}")
    print(f"PROOF OK: {len(LISTED)} listed theorems, {len(MUST_FAIL)} false files refused")


def fresh_copy(source: Path) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="lean-proof-"))
    for name in REVIEWED:
        shutil.copyfile(source / name, folder / name)
    (folder / "audit").mkdir()
    shutil.copyfile(AUDIT, folder / "audit" / "Audit.lean")
    return folder


# label, appended to Counting.lean (None: a reviewed statement is edited), pins checked, expected start of refusal
PLANTED = (
    ("sorry", "\ntheorem Counting.planted : 1 = 2 := by sorry\n#print axioms Counting.planted\n", False,
     "AXIOMS: Counting.planted uses ['sorryAx']"),
    ("sorry that is not listed", "\ntheorem Counting.planted : 1 = 2 := by sorry\n", False, "AUDIT:"),
    ("own axiom that is used", "\naxiom Counting.cheat : False\ntheorem Counting.planted : 1 = 2 := Counting.cheat.elim\n"
     "#print axioms Counting.planted\n", False, "AXIOMS: Counting.planted uses ['Counting.cheat']"),
    ("own axiom that is not used", "\naxiom Counting.cheat : False\n", False, "AUDIT:"),
    ("native_decide", "\ntheorem Counting.planted : 2 + 2 = 4 := by native_decide\n", False, "AUDIT:"),
    ("changed statement", None, True, "PIN: Counting.lean"),
)


def controls(binaries: Path) -> None:
    for label, addition, pins, expected in PLANTED:
        folder = fresh_copy(PROOF)
        target = folder / "Counting.lean"
        text = target.read_text(encoding="utf-8")
        if addition is None:
            changed = text.replace("2^(d+1) - 1 := by\n  rw [", "2^(d+1) := by\n  rw [", 1)
            if changed == text:
                raise SystemExit(f"CONTROL BROKEN: {label}: nothing changed")
        else:
            marker = "\nend Counting\n"
            if marker not in text:
                raise SystemExit(f"CONTROL BROKEN: {label}: no marker")
            changed = text + addition
        target.write_text(changed, encoding="utf-8")
        try:
            check(binaries, folder, pins=pins)
        except Refused as reason:
            if not str(reason).startswith(expected):
                raise SystemExit(f"CONTROL WRONG REASON: {label}: {reason}")
            print(f"CONTROL RED as expected: {label}: {str(reason)[:300]}")
        else:
            raise SystemExit(f"CONTROL PASSED THE CHECK: {label}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", required=True, type=Path, help="bin folder of the pinned Lean toolchain")
    parser.add_argument("--controls", action="store_true")
    arguments = parser.parse_args()
    binaries = arguments.bin.resolve()
    if arguments.controls:
        controls(binaries)
        return 0
    try:
        check(binaries, fresh_copy(PROOF))
    except Refused as reason:
        print(f"REFUSED: {reason}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
