#!/usr/bin/env python
"""Build an informal ClassicSpeech v2/v04 NVDA add-on package.

Run from the ClassicSpeech project root by default:

    python path/to/this/script.py

Optional arguments:

    python path/to/this/script.py --source v2/v04 --release-dir release-candidate --name ClassicSpeech-2.0-preview-v04

The script stages the scratchpad-shaped v2/v04 tree into NVDA add-on layout:

    manifest.ini
    globalPlugins/classicSpeech.py
    globalPlugins/_speech_core/...
    docs/...

It excludes caches, tests, backups, logs, and source-feedback files, builds a
.nvda-addon archive, writes a sidecar .sha256 file, and verifies required and
forbidden archive entries.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path

DOCS = [
    "ClassicSpeech-user-manual-v2-v04.docx",
    "CHANGELOG-v2.md",
    "v2-v04-current-status-0707.md",
]
REQUIRED_ENTRIES = [
    "manifest.ini",
    "globalPlugins/classicSpeech.py",
    "globalPlugins/_speech_core/__init__.py",
    "globalPlugins/_speech_core/processors/numbers.py",
    "globalPlugins/_speech_core/settings/number_processing_panel.py",
    "docs/CHANGELOG-v2.md",
    "docs/ClassicSpeech-user-manual-v2-v04.docx",
]
FORBIDDEN_NAMES = {"log.txt", "feedback.docx"}
FORBIDDEN_DIRS = {"__pycache__", "backups", "tests"}
FORBIDDEN_SUFFIXES = {".pyc", ".pyo"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="v2/v04", help="ClassicSpeech source folder")
    parser.add_argument("--release-dir", default="release-candidate", help="Output folder")
    parser.add_argument("--name", default="ClassicSpeech-2.0-preview-v04", help="Package/stage basename")
    return parser.parse_args()


def copy_runtime(src: Path, stage: Path) -> None:
    (stage / "globalPlugins").mkdir(parents=True, exist_ok=True)
    (stage / "docs").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "manifest.ini", stage / "manifest.ini")
    shutil.copy2(src / "classicSpeech.py", stage / "globalPlugins" / "classicSpeech.py")
    for p in sorted((src / "_speech_core").rglob("*.py")):
        rel = p.relative_to(src)
        dest = stage / "globalPlugins" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    for name in DOCS:
        p = src / "docs" / name
        if p.exists():
            shutil.copy2(p, stage / "docs" / name)


def assert_stage_clean(stage: Path) -> None:
    for p in stage.rglob("*"):
        if FORBIDDEN_DIRS.intersection(p.parts):
            raise SystemExit(f"unsafe directory in stage: {p}")
        if p.suffix.lower() in FORBIDDEN_SUFFIXES:
            raise SystemExit(f"compiled cache in stage: {p}")
        if p.name.lower() in FORBIDDEN_NAMES:
            raise SystemExit(f"temporary/source-feedback file in stage: {p}")


def build_zip(stage: Path, package: Path) -> None:
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(stage).as_posix())


def verify_archive(package: Path) -> list[str]:
    with zipfile.ZipFile(package) as zf:
        names = zf.namelist()
    bad = [
        n
        for n in names
        if "__pycache__" in n
        or "/backups/" in n
        or n.startswith("tests/")
        or n.endswith((".pyc", ".pyo", "log.txt", "feedback.docx"))
    ]
    missing = [n for n in REQUIRED_ENTRIES if n not in names]
    if bad or missing:
        raise SystemExit(f"archive verification failed; bad={bad!r}; missing={missing!r}")
    return names


def main() -> None:
    args = parse_args()
    src = Path(args.source)
    release_dir = Path(args.release_dir)
    stage = release_dir / args.name
    package = release_dir / f"{args.name}.nvda-addon"
    sha_file = release_dir / f"{args.name}.nvda-addon.sha256"

    if stage.exists():
        shutil.rmtree(stage)
    if package.exists():
        package.unlink()
    release_dir.mkdir(parents=True, exist_ok=True)

    copy_runtime(src, stage)
    assert_stage_clean(stage)
    build_zip(stage, package)
    names = verify_archive(package)
    sha = hashlib.sha256(package.read_bytes()).hexdigest()
    sha_file.write_text(f"{sha}  {package.name}\n", encoding="utf-8")

    print(f"package={package}")
    print(f"sha256={sha}")
    print(f"sha_file={sha_file}")
    print(f"entries={len(names)}")


if __name__ == "__main__":
    main()
