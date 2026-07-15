#!/usr/bin/env python3
"""Validate and summarize the authoritative GAMES assignment manifest."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys


MANIFEST = Path("assignments/manifest.json")
SOURCE_RECORDS = Path(
    "raw/games-courses/metadata/assignment-source-records.json"
)
SOURCE_ASSET_PREFIX = "raw/games-courses/assets/"
ALLOWED_REDISTRIBUTION_STATUSES = {"metadata_only"}
ALLOWED_STATES = {
    "source_missing",
    "ready",
    "implemented",
    "portable_verified",
    "original_verified",
    "external_platform_required",
    "prompt_unavailable",
}
ALLOWED_VERIFICATION_STATUSES = {
    "not_run",
    "passed",
    "failed",
    "blocked",
    "external_platform_required",
}
EXPECTED_PUBLIC_COUNTS = {
    "GAMES002": 4,
    "GAMES101": 10,
    "GAMES102": 10,
    "GAMES103": 4,
    "GAMES104": 4,
    "GAMES105": 4,
    "GAMES106": 6,
    "GAMES201": 4,
    "GAMES202": 6,
    "GAMES301": 4,
    "GAMES401": 2,
}
EXPECTED_GATED_COURSES = {
    "GAMES001",
    "GAMES003",
    "GAMES203",
    "GAMES204",
    "GAMES302",
}
EXPECTED_GATED_IDS = {
    "games001-assignment-set",
    "games003-assignment-set",
    "games203-assignment-set",
    "games204-assignment-set",
    "games302-preview-task",
}
ID_PATTERN = re.compile(
    r"^games(?:00[123]|10[1-6]|20[1-4]|30[12]|401)-[a-z0-9-]+$"
)


def _safe_relative_path(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def _has_symlink_component(root: Path, relative: str) -> bool:
    candidate = root
    for part in PurePosixPath(relative).parts:
        candidate = candidate / part
        if candidate.is_symlink():
            return True
    return False


def _sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_tree(path: Path) -> str:
    """Hash a source tree using the acquisition ledger's stable format."""

    digest = hashlib.sha256()
    for item in sorted(path.rglob("*"), key=lambda candidate: candidate.as_posix()):
        relative = item.relative_to(path).as_posix().encode("utf-8")
        mode = item.lstat().st_mode & 0o7777
        mode_bytes = f"{mode:04o}".encode("ascii")
        if item.is_symlink():
            digest.update(b"L\0" + mode_bytes + b"\0" + relative + b"\0")
            digest.update(item.readlink().as_posix().encode("utf-8") + b"\0")
        elif item.is_file():
            digest.update(b"F\0" + mode_bytes + b"\0" + relative + b"\0")
            digest.update(bytes.fromhex(_sha256_file(item)))
        elif item.is_dir():
            digest.update(b"D\0" + mode_bytes + b"\0" + relative + b"\0")
    return digest.hexdigest()


def _lexical_symlink_target_is_internal(root: Path, link: Path) -> bool:
    target = link.readlink()
    if target.is_absolute():
        return False
    stack = list(link.parent.relative_to(root).parts)
    for part in target.parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if not stack:
                return False
            stack.pop()
        else:
            stack.append(part)
    return True


def _source_size(path: Path) -> int:
    """Match the acquisition ledger's logical byte accounting."""

    if path.is_file() and not path.is_symlink():
        return path.stat().st_size
    total = 0
    for item in path.rglob("*"):
        if item.is_symlink():
            if _lexical_symlink_target_is_internal(path, item):
                total += item.lstat().st_size
        elif item.is_file():
            total += item.stat().st_size
    return total


def _load_source_records(root: Path) -> tuple[dict[str, dict], list[str]]:
    path = root / SOURCE_RECORDS
    if not path.is_file():
        return {}, [f"missing source record inventory: {SOURCE_RECORDS}"]
    if path.is_symlink():
        return {}, [f"source record inventory must not be a symlink: {SOURCE_RECORDS}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {}, [f"invalid source record inventory: {exc}"]
    if not isinstance(payload, dict):
        return {}, ["source record inventory root must be an object"]

    issues: list[str] = []
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        issues.append("source record inventory schema_version must be integer 1")
    as_of = payload.get("as_of")
    try:
        valid_as_of = isinstance(as_of, str) and date.fromisoformat(as_of) is not None
    except ValueError:
        valid_as_of = False
    if not valid_as_of or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(as_of)):
        issues.append("source record inventory as_of must be a valid YYYY-MM-DD date")
    policy = payload.get("redistribution_policy")
    if not isinstance(policy, str) or not policy.strip():
        issues.append("source record inventory requires a redistribution_policy")
    raw_records = payload.get("records")
    if not isinstance(raw_records, list):
        return {}, issues + ["source record inventory records must be a list"]

    records: dict[str, dict] = {}
    for index, record in enumerate(raw_records):
        label = f"source records[{index}]"
        if not isinstance(record, dict):
            issues.append(f"{label} must be an object")
            continue
        expected_path = record.get("expected_path")
        if not _safe_relative_path(expected_path) or not str(expected_path).startswith(
            SOURCE_ASSET_PREFIX
        ):
            issues.append(f"{label}: invalid expected_path {expected_path!r}")
        elif expected_path in records:
            issues.append(f"{label}: duplicate expected_path {expected_path}")
        else:
            records[expected_path] = record
            label = expected_path
        if record.get("kind") not in {"file", "directory"}:
            issues.append(f"{label}: kind must be file or directory")
        source_url = record.get("source_url")
        if not isinstance(source_url, str) or not re.fullmatch(
            r"https?://\S+", source_url
        ):
            issues.append(f"{label}: source_url must be an HTTP(S) URL")
        size_bytes = record.get("size_bytes")
        if type(size_bytes) is not int or size_bytes < 0:
            issues.append(f"{label}: size_bytes must be a non-negative integer")
        if not isinstance(record.get("sha256"), str) or not re.fullmatch(
            r"[0-9a-f]{64}", record["sha256"]
        ):
            issues.append(f"{label}: sha256 must be 64 lowercase hex characters")
        if record.get("redistribution_status") not in ALLOWED_REDISTRIBUTION_STATUSES:
            issues.append(f"{label}: invalid redistribution_status")
        commit = record.get("commit")
        if commit is not None and (
            not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)
        ):
            issues.append(f"{label}: commit must be 40 lowercase hex characters")
        source_subpath = record.get("source_subpath")
        if source_subpath is not None and not _safe_relative_path(source_subpath):
            issues.append(f"{label}: invalid source_subpath {source_subpath!r}")
    return records, issues


def validate_manifest(root: Path, *, require_assets: bool = False) -> list[str]:
    root = root.resolve()
    path = root / MANIFEST
    if not path.is_file():
        return [f"missing manifest: {MANIFEST}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"invalid manifest: {exc}"]

    return validate_payload(root, payload, require_assets=require_assets)


def validate_payload(
    root: Path, payload: object, *, require_assets: bool = False
) -> list[str]:
    """Validate an already parsed manifest payload against *root*."""

    issues: list[str] = []
    if not isinstance(payload, dict):
        return ["manifest root must be an object"]
    source_records, source_record_issues = _load_source_records(root)
    issues.extend(source_record_issues)
    for field in ("schema_version", "as_of", "strategy", "artifacts"):
        if field not in payload:
            issues.append(f"missing top-level field: {field}")
    if type(payload.get("schema_version")) is not int or payload["schema_version"] != 1:
        issues.append("schema_version must be integer 1")
    as_of = payload.get("as_of")
    valid_as_of = isinstance(as_of, str) and bool(
        re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of)
    )
    if valid_as_of:
        try:
            date.fromisoformat(as_of)
        except ValueError:
            valid_as_of = False
    if not valid_as_of:
        issues.append("as_of must be a valid YYYY-MM-DD date")
    strategy = payload.get("strategy")
    if not isinstance(strategy, str) or not strategy.strip():
        issues.append("strategy must be a non-empty string")
    artifacts = payload.get("artifacts")
    if not isinstance(artifacts, list):
        return issues + ["artifacts must be a list"]

    seen: set[str] = set()
    public_counts: Counter[str] = Counter()
    gated_courses: set[str] = set()
    gated_ids: set[str] = set()
    referenced_assets: set[str] = set()
    verified_assets: set[str] = set()
    raw_root = (root / "raw/games-courses").resolve()
    for index, artifact in enumerate(artifacts):
        label = f"artifacts[{index}]"
        if not isinstance(artifact, dict):
            issues.append(f"{label} must be an object")
            continue
        artifact_id = artifact.get("id")
        label = artifact_id if isinstance(artifact_id, str) else label
        if not isinstance(artifact_id, str) or not ID_PATTERN.fullmatch(artifact_id):
            issues.append(f"{label}: invalid id")
        elif artifact_id in seen:
            issues.append(f"{label}: duplicate id")
        else:
            seen.add(artifact_id)

        title = artifact.get("title")
        if not isinstance(title, str) or not title.strip():
            issues.append(f"{label}: title must be a non-empty string")

        classification = artifact.get("classification")
        if classification not in {"public", "gated"}:
            issues.append(f"{label}: classification must be public or gated")
        course = artifact.get("course")
        if not isinstance(course, str):
            issues.append(f"{label}: course must be a string")
        else:
            if isinstance(artifact_id, str) and ID_PATTERN.fullmatch(artifact_id):
                id_course = artifact_id.split("-", 1)[0].upper()
                if id_course != course:
                    issues.append(
                        f"{label}: id/course mismatch ({id_course} != {course})"
                    )
            if classification == "public":
                public_counts[course] += 1
                if course not in EXPECTED_PUBLIC_COUNTS:
                    issues.append(f"{label}: unexpected public course {course}")
            elif classification == "gated":
                gated_courses.add(course)
                if isinstance(artifact_id, str):
                    gated_ids.add(artifact_id)
                if course not in EXPECTED_GATED_COURSES:
                    issues.append(f"{label}: unexpected gated course {course}")

        state = artifact.get("state")
        if state not in ALLOWED_STATES:
            issues.append(f"{label}: invalid state {state!r}")

        source_refs = artifact.get("source_refs")
        if not isinstance(source_refs, list) or not source_refs:
            issues.append(f"{label}: source_refs must be a non-empty list")
        else:
            for reference in source_refs:
                if not _safe_relative_path(reference):
                    issues.append(f"{label}: unsafe source reference {reference!r}")
                elif not reference.startswith("raw/"):
                    issues.append(f"{label}: source reference is outside raw/: {reference}")
                elif reference.endswith(".part"):
                    issues.append(f"{label}: partial source reference {reference}")
                else:
                    reference_path = root / reference
                    is_asset = reference.startswith(SOURCE_ASSET_PREFIX)
                    record = source_records.get(reference) if is_asset else None
                    if is_asset:
                        referenced_assets.add(reference)
                        if record is None:
                            issues.append(
                                f"{label}: source asset has no publication record: {reference}"
                            )
                    if not reference_path.exists():
                        if not is_asset:
                            issues.append(f"{label}: missing source reference {reference}")
                        elif require_assets:
                            issues.append(f"{label}: missing source asset {reference}")
                        continue
                    if reference_path.is_symlink():
                        issues.append(f"{label}: source reference must not be a symlink: {reference}")
                    try:
                        reference_path.resolve().relative_to(raw_root)
                    except ValueError:
                        issues.append(f"{label}: source reference resolves outside raw/: {reference}")
                    if not (reference_path.is_file() or reference_path.is_dir()):
                        issues.append(f"{label}: source reference has unsupported type: {reference}")
                    if record is not None:
                        actual_kind = "directory" if reference_path.is_dir() else "file"
                        if record.get("kind") != actual_kind:
                            issues.append(
                                f"{label}: source asset kind mismatch for {reference}: "
                                f"recorded {record.get('kind')!r}, actual {actual_kind}"
                            )
                        if require_assets and reference not in verified_assets:
                            verified_assets.add(reference)
                            actual_size = _source_size(reference_path)
                            if record.get("size_bytes") != actual_size:
                                issues.append(
                                    f"{label}: source asset size mismatch for {reference}: "
                                    f"recorded {record.get('size_bytes')!r}, actual {actual_size}"
                                )
                            actual_hash = (
                                _sha256_tree(reference_path)
                                if reference_path.is_dir()
                                else _sha256_file(reference_path)
                            )
                            if record.get("sha256") != actual_hash:
                                issues.append(
                                    f"{label}: source asset sha256 mismatch for {reference}: "
                                    f"recorded {record.get('sha256')!r}, actual {actual_hash}"
                                )

        solution = artifact.get("solution")
        if classification == "public":
            if not _safe_relative_path(solution) or not solution.startswith(
                "assignments/games"
            ):
                issues.append(f"{label}: invalid solution path {solution!r}")
            elif isinstance(course, str) and not solution.startswith(
                f"assignments/{course.lower()}/"
            ):
                issues.append(f"{label}: solution path does not match {course}")
            if state == "prompt_unavailable":
                issues.append(f"{label}: public artifact cannot be prompt_unavailable")
            if state in {
                "implemented",
                "portable_verified",
                "original_verified",
                "external_platform_required",
            } and (
                not isinstance(solution, str) or not (root / solution).is_dir()
            ):
                issues.append(f"{label}: state {state} requires an existing solution directory")
            if state in {
                "implemented",
                "portable_verified",
                "original_verified",
                "external_platform_required",
            } and isinstance(solution, str) and _safe_relative_path(solution):
                solution_path = root / solution
                course_path = root / "assignments" / str(course).lower()
                if _has_symlink_component(root, solution):
                    issues.append(f"{label}: solution path must not be a symlink")
                try:
                    solution_path.resolve().relative_to(course_path.resolve())
                except ValueError:
                    issues.append(f"{label}: solution resolves outside {course}")
        elif classification == "gated":
            if solution is not None:
                issues.append(f"{label}: gated artifact solution must be null")
            if state != "prompt_unavailable":
                issues.append(f"{label}: gated artifact must be prompt_unavailable")

        verification = artifact.get("verification")
        if not isinstance(verification, dict) or set(verification) != {
            "portable",
            "original",
        }:
            issues.append(f"{label}: verification must have portable and original lanes")
            continue
        for lane_name, lane in verification.items():
            if not isinstance(lane, dict):
                issues.append(f"{label}: {lane_name} lane must be an object")
                continue
            if lane.get("status") not in ALLOWED_VERIFICATION_STATUSES:
                issues.append(f"{label}: invalid {lane_name} verification status")
            if not isinstance(lane.get("command"), str):
                issues.append(f"{label}: {lane_name} command must be a string")
            elif lane.get("status") == "passed" and not lane["command"].strip():
                issues.append(
                    f"{label}: {lane_name} passed verification requires a non-empty command"
                )
            if lane.get("status") == "external_platform_required" and (
                lane.get("command") != ""
                or not isinstance(lane.get("instructions"), str)
                or not lane.get("instructions", "").strip()
            ):
                issues.append(
                    f"{label}: external verification must use instructions, not a command"
                )

        if not all(isinstance(lane, dict) for lane in verification.values()):
            continue
        portable_status = verification["portable"].get("status")
        original_status = verification["original"].get("status")
        if state == "portable_verified" and portable_status != "passed":
            issues.append(f"{label}: portable_verified requires a portable pass")
        if state == "original_verified" and (
            portable_status != "passed" or original_status != "passed"
        ):
            issues.append(f"{label}: original_verified requires both lanes to pass")
        if state == "external_platform_required" and (
            original_status != "external_platform_required"
        ):
            issues.append(
                f"{label}: external_platform_required state requires that original lane"
            )
        if state == "external_platform_required" and portable_status != "passed":
            issues.append(f"{label}: external_platform_required requires a portable pass")
        if portable_status == "external_platform_required":
            issues.append(f"{label}: portable lane cannot require an external platform")
        if original_status == "passed" and portable_status != "passed":
            issues.append(f"{label}: original pass requires a portable pass")
        if classification == "gated" and (
            portable_status != "blocked"
            or original_status != "blocked"
            or verification["portable"].get("command") != ""
            or verification["original"].get("command") != ""
        ):
            issues.append(f"{label}: gated verification lanes must be blocked with empty commands")

    if public_counts != Counter(EXPECTED_PUBLIC_COUNTS):
        issues.append(
            "public course counts differ: "
            f"expected {dict(EXPECTED_PUBLIC_COUNTS)}, got {dict(public_counts)}"
        )
    if sum(public_counts.values()) != 58:
        issues.append(f"public artifact total must be 58, got {sum(public_counts.values())}")
    if gated_courses != EXPECTED_GATED_COURSES:
        issues.append(
            "gated course set differs: "
            f"expected {sorted(EXPECTED_GATED_COURSES)}, got {sorted(gated_courses)}"
        )
    if gated_ids != EXPECTED_GATED_IDS:
        issues.append(
            "gated id set differs: "
            f"expected {sorted(EXPECTED_GATED_IDS)}, got {sorted(gated_ids)}"
        )
    stale_source_records = set(source_records) - referenced_assets
    if stale_source_records:
        issues.append(
            "source record inventory contains unreferenced assets: "
            f"{sorted(stale_source_records)}"
        )
    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--require-assets",
        action="store_true",
        help="require every raw source asset and verify its recorded size and SHA-256",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    issues = validate_manifest(args.root, require_assets=args.require_assets)
    if issues:
        print("Assignment manifest: FAIL")
        for issue in issues:
            print(f"- {issue}")
        return 1

    payload = json.loads((args.root / MANIFEST).read_text(encoding="utf-8"))
    public = [
        artifact
        for artifact in payload["artifacts"]
        if artifact["classification"] == "public"
    ]
    states = Counter(artifact["state"] for artifact in public)
    print(f"Assignment manifest: PASS ({len(public)} public artifacts)")
    if args.require_assets:
        print("Source assets: present and checksum-verified")
    else:
        print("Source assets: metadata-backed (archive optional; use --require-assets for strict verification)")
    print("States: " + ", ".join(f"{key}={value}" for key, value in sorted(states.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
