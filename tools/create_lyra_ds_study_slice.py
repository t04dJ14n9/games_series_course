#!/usr/bin/env python3
"""Build a local-only, read-only Lyra dedicated-server study slice."""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


SELECTION_SCHEMA = "lyra-ds-study-slice-selection/v1"
ALLOWED_SUFFIXES = {".h", ".cpp", ".cs", ".ini", ".uproject", ".uplugin"}
FORBIDDEN_PARTS = {
    ".git",
    "Binaries",
    "Build",
    "Content",
    "DerivedDataCache",
    "Intermediate",
    "Saved",
}
REQUIRED_CONCEPTS = {
    "build-target",
    "authority-lifecycle",
    "ownership-player-state",
    "replication",
    "sessions-control-plane",
    "network-configuration",
}


def load_selection(path: Path) -> dict:
    """Load a UTF-8 JSON selection document."""
    return json.loads(path.read_text(encoding="utf-8"))


def validate_selection(selection: dict) -> list[str]:
    """Return deterministic contract violations for a selection document."""
    issues: list[str] = []
    paths: set[str] = set()
    represented: set[str] = set()

    if selection.get("schema") != SELECTION_SCHEMA:
        issues.append("unsupported selection schema")
    if set(selection.get("required_concepts", [])) != REQUIRED_CONCEPTS:
        issues.append("required concept set mismatch")
    if not isinstance(selection.get("max_bytes"), int) or selection.get("max_bytes", 0) <= 0:
        issues.append("max_bytes must be a positive integer")

    for record in selection.get("files", []):
        raw = record.get("path", "")
        path = PurePosixPath(raw)
        if not raw or path.is_absolute() or ".." in path.parts:
            issues.append(f"unsafe relative path: {raw}")
            continue
        if raw in paths:
            issues.append(f"duplicate source path: {raw}")
        paths.add(raw)
        if set(path.parts) & FORBIDDEN_PARTS:
            issues.append(f"forbidden path component: {raw}")
        if path.suffix not in ALLOWED_SUFFIXES:
            issues.append(f"forbidden source suffix: {raw}")
        concepts = set(record.get("concepts", []))
        if not concepts or not concepts <= REQUIRED_CONCEPTS:
            issues.append(f"invalid concept tags: {raw}")
        represented |= concepts

    if represented != REQUIRED_CONCEPTS:
        issues.append("selection does not cover every required concept")
    return issues
