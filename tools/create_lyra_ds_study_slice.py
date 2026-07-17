#!/usr/bin/env python3
"""Build a local-only, read-only Lyra dedicated-server study slice."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path, PurePosixPath


SELECTION_SCHEMA = "lyra-ds-study-slice-selection/v1"
MANIFEST_SCHEMA = "lyra-ds-study-slice-manifest/v1"
OWNER_MARKER = ".generated-lyra-ds-study-slice"
SOURCE_REMOTE = "https://github.com/EpicGames/UnrealEngine.git"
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
SECRET_RE = re.compile(
    rb"(?i)(client[_-]?secret|private[_-]?key|password\s*=|access[_-]?token)"
)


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


def sha256_bytes(data: bytes) -> str:
    """Return a lowercase SHA-256 digest."""
    return hashlib.sha256(data).hexdigest()


def render_study_map(manifest: dict) -> str:
    """Render a local-only reading order without copying source prose."""
    groups: dict[str, list[str]] = {concept: [] for concept in sorted(REQUIRED_CONCEPTS)}
    for record in manifest["records"]:
        for concept in record["concepts"]:
            groups[concept].append(record["slice_path"])

    lines = [
        "# Lyra Dedicated-Server Code Reading Map",
        "",
        "> Local-only Epic source governed by the Unreal Engine EULA.",
        "> This slice is for reading and cannot be built independently.",
        "",
        "## End-to-End Trace",
        "",
        "1. `Source/LyraServer.Target.cs` selects the dedicated-server target.",
        "2. Lyra GameMode chooses the experience and owns server-only match rules.",
        "3. Experience Manager loads the experience and its game-feature actions.",
        "4. Lyra GameState exposes replicated experience and match state.",
        "5. PlayerController and PlayerState establish connection ownership and per-player state.",
        "6. Replication Graph or the selected replication system routes gameplay state.",
        "7. Common Session coordinates the control plane before UE gameplay data plane traffic begins.",
        "",
        "## Files by Concept",
        "",
    ]
    for concept in sorted(groups):
        lines.extend([f"### {concept}", ""])
        lines.extend(f"- `{path}`" for path in groups[concept])
        lines.append("")
    lines.extend(
        [
            "## Wiki Guides",
            "",
            "- [Dedicated-Server Handbook](../../wiki/unreal-engine/ue58-dedicated-server-handbook.md)",
            "- [Authority, Replication, and RPCs](../../wiki/unreal-engine/ue58-authority-replication-rpcs.md)",
            "- [Iris and Replication Graph](../../wiki/unreal-engine/ue58-iris-and-replication-graph.md)",
            "- [Sessions, EOS, Common User, and Lyra](../../wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md)",
            "",
        ]
    )
    return "\n".join(lines)


def render_license_notice(manifest: dict) -> str:
    """Render local provenance and the EULA boundary."""
    return "\n".join(
        [
            "# License and Provenance Notice",
            "",
            "This local-only source slice contains selected bytes from Epic's Unreal Engine/Lyra checkout.",
            "Use is governed by the [Unreal Engine End User License Agreement](https://www.unrealengine.com/eula).",
            "",
            f"- Source remote: `{manifest['source_remote']}`",
            f"- Source commit: `{manifest['source_commit']}`",
            f"- Source root: `{manifest['source_subdir']}`",
            "- Purpose: personal code reading for dedicated-server architecture",
            "- Limitation: this slice cannot be built independently",
            "",
            "Do not commit or redistribute the copied source files from this local-only directory.",
            "",
        ]
    )


def _require_owned_or_absent(path: Path, message: str) -> None:
    if path.exists() and not (path / OWNER_MARKER).is_file():
        raise RuntimeError(message)


def build_slice(source_checkout: Path, destination: Path, selection: dict) -> dict:
    """Copy an allowlisted source slice and replace only an owned destination."""
    issues = validate_selection(selection)
    if issues:
        raise RuntimeError("; ".join(issues))

    source_checkout = source_checkout.resolve()
    destination = destination.resolve()
    source_root = (source_checkout / selection["source_subdir"]).resolve()
    if destination == source_checkout or source_checkout in destination.parents:
        raise RuntimeError("destination must not be inside source checkout")
    if not source_root.is_dir():
        raise RuntimeError(f"missing source root: {source_root}")

    _require_owned_or_absent(destination, "destination is not a generated Lyra slice")
    temp = destination.with_name(destination.name + ".tmp")
    backup = destination.with_name(destination.name + ".previous")
    for generated in (temp, backup):
        if generated.exists():
            _require_owned_or_absent(
                generated,
                f"refusing to replace unowned path: {generated}",
            )
            shutil.rmtree(generated)

    (temp / "source").mkdir(parents=True)
    (temp / OWNER_MARKER).write_text(MANIFEST_SCHEMA + "\n", encoding="utf-8")
    records: list[dict] = []
    total = 0
    for selected in selection["files"]:
        relative = PurePosixPath(selected["path"])
        source = source_root.joinpath(*relative.parts)
        try:
            resolved_source = source.resolve(strict=True)
        except FileNotFoundError:
            raise RuntimeError(f"missing selected source: {relative}") from None
        if source_root not in resolved_source.parents or not source.is_file() or source.is_symlink():
            raise RuntimeError(f"missing selected source: {relative}")
        data = source.read_bytes()
        if SECRET_RE.search(data):
            raise RuntimeError(f"credential-like content: {relative}")
        total += len(data)
        if total > selection["max_bytes"]:
            raise RuntimeError(f"slice exceeds {selection['max_bytes']} bytes")
        target = temp / "source" / Path(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        records.append(
            {
                "source_path": relative.as_posix(),
                "slice_path": f"source/{relative.as_posix()}",
                "sha256": sha256_bytes(data),
                "bytes": len(data),
                "concepts": sorted(selected["concepts"]),
            }
        )

    manifest = {
        "schema": MANIFEST_SCHEMA,
        "source_remote": SOURCE_REMOTE,
        "source_commit": selection["source_commit"],
        "source_subdir": selection["source_subdir"],
        "total_bytes": total,
        "records": records,
    }
    (temp / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    (temp / "STUDY_MAP.md").write_text(render_study_map(manifest), encoding="utf-8")
    (temp / "LICENSE-NOTICE.md").write_text(
        render_license_notice(manifest),
        encoding="utf-8",
    )

    if destination.exists():
        destination.replace(backup)
    try:
        temp.replace(destination)
    except BaseException:
        if backup.exists() and not destination.exists():
            backup.replace(destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)
    return manifest


def verify_slice(destination: Path) -> list[str]:
    """Verify a generated slice without access to the original checkout."""
    destination = destination.resolve()
    manifest_path = destination / "MANIFEST.json"
    if not manifest_path.is_file() or not (destination / OWNER_MARKER).is_file():
        return ["not a generated Lyra DS study slice"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"invalid manifest: {error}"]

    issues: list[str] = []
    if manifest.get("schema") != MANIFEST_SCHEMA:
        issues.append("unsupported manifest schema")
    seen: set[str] = set()
    total = 0
    for record in manifest.get("records", []):
        relative = record.get("slice_path", "")
        relative_path = PurePosixPath(relative)
        if (
            not relative
            or relative_path.is_absolute()
            or ".." in relative_path.parts
            or not relative_path.parts
            or relative_path.parts[0] != "source"
        ):
            issues.append(f"unsafe manifest path: {relative}")
            continue
        if relative in seen:
            issues.append(f"duplicate slice path: {relative}")
            continue
        seen.add(relative)
        path = destination.joinpath(*relative_path.parts)
        if not path.is_file() or path.is_symlink():
            issues.append(f"missing slice file: {relative}")
            continue
        data = path.read_bytes()
        total += len(data)
        if sha256_bytes(data) != record.get("sha256"):
            issues.append(f"hash mismatch: {relative}")
    source_dir = destination / "source"
    actual = {
        path.relative_to(destination).as_posix()
        for path in source_dir.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    for relative in sorted(actual - seen):
        issues.append(f"unexpected slice file: {relative}")
    if total != manifest.get("total_bytes"):
        issues.append("total byte count mismatch")
    for required in ("STUDY_MAP.md", "LICENSE-NOTICE.md"):
        if not (destination / required).is_file():
            issues.append(f"missing generated metadata: {required}")
    return issues


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="build or replace an owned local slice")
    build.add_argument("--source-checkout", type=Path, required=True)
    build.add_argument("--destination", type=Path, required=True)
    build.add_argument("--selection", type=Path, required=True)
    verify = commands.add_parser("verify", help="verify a slice without its source checkout")
    verify.add_argument("--destination", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "build":
            manifest = build_slice(
                args.source_checkout,
                args.destination,
                load_selection(args.selection),
            )
        else:
            issues = verify_slice(args.destination)
            if issues:
                for issue in issues:
                    print(f"ERROR: {issue}", file=sys.stderr)
                return 2
            manifest = json.loads(
                (args.destination / "MANIFEST.json").read_text(encoding="utf-8")
            )
    except (OSError, RuntimeError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2
    print(f"PASS: {len(manifest['records'])} files, {manifest['total_bytes']} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
