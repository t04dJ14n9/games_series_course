#!/usr/bin/env python3
"""Compute the GAMES002 canonical path-and-content artifact hash.

For every regular file beneath the requested inputs, form this byte record:

    F\0<root-relative POSIX path in UTF-8>\0<lowercase SHA-256 hex of bytes>\n

Sort records by the UTF-8 bytes of their relative paths, concatenate them, and
SHA-256 the resulting stream. Directory metadata, permissions, and timestamps
are excluded. Inputs must stay beneath ``--root``; symlinks are rejected.
"""

from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import stat
import sys


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def _validate_relative_input(root: Path, raw: str) -> Path:
    relative = Path(raw)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError(f"input must be a root-relative path without '..': {raw}")

    candidate = root
    for part in relative.parts:
        if part in ("", "."):
            continue
        candidate /= part
        if candidate.is_symlink():
            raise ValueError(f"symlink inputs are not canonical artifacts: {candidate}")

    resolved = candidate.resolve(strict=True)
    if not resolved.is_relative_to(root):
        raise ValueError(f"input escapes --root: {raw}")
    return resolved


def _regular_files(path: Path) -> list[Path]:
    mode = path.stat(follow_symlinks=False).st_mode
    if stat.S_ISREG(mode):
        return [path]
    if not stat.S_ISDIR(mode):
        raise ValueError(f"artifact input is not a regular file or directory: {path}")

    files: list[Path] = []
    for directory, directory_names, file_names in os.walk(path, followlinks=False):
        directory_path = Path(directory)
        for name in directory_names:
            child = directory_path / name
            if child.is_symlink():
                raise ValueError(
                    f"symlink directories are not canonical artifacts: {child}"
                )
        for name in file_names:
            child = directory_path / name
            if child.is_symlink():
                raise ValueError(f"symlink files are not canonical artifacts: {child}")
            child_mode = child.stat(follow_symlinks=False).st_mode
            if not stat.S_ISREG(child_mode):
                raise ValueError(f"non-regular artifact is not canonical: {child}")
            files.append(child)
    return files


def canonical_artifact_hash(root: Path, inputs: list[str]) -> str:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"--root must be a directory: {root}")

    files: dict[str, Path] = {}
    for raw in inputs:
        for path in _regular_files(_validate_relative_input(root, raw)):
            relative = path.relative_to(root).as_posix()
            files[relative] = path

    aggregate = hashlib.sha256()
    for relative in sorted(files, key=lambda value: value.encode("utf-8")):
        aggregate.update(b"F\0")
        aggregate.update(relative.encode("utf-8"))
        aggregate.update(b"\0")
        aggregate.update(_sha256_file(files[relative]).encode("ascii"))
        aggregate.update(b"\n")
    return aggregate.hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("inputs", nargs="+")
    return parser.parse_args()


def main() -> int:
    arguments = parse_args()
    try:
        digest = canonical_artifact_hash(arguments.root, arguments.inputs)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
