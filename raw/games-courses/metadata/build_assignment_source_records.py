#!/usr/bin/env python3
"""Build the publishable assignment-source inventory from audited local records."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MANIFEST = ROOT / "assignments/manifest.json"
RECOVERY = ROOT / "raw/games-courses/2026-07-15-games-assignment-source-recovery.json"
GAMES104_BRANCHES = ROOT / "raw/games-courses/2026-07-15-games104-homework-branch-recovery.json"
OUTPUT = Path(__file__).with_name("assignment-source-records.json")

GAMES102_COMMIT = "d26146cba6bdff436c0e8ae9b1848d188d3c3cb8"
GAMES103_COMMIT = "a4e7e8a586568149cc75be1fc36baa8f216106ad"


def _repo_file_records(
    prefix: str, source_url: str, commit: str, relative_paths: list[str]
) -> dict[str, dict[str, str]]:
    return {
        f"{prefix}/{relative}": {
            "source_url": source_url,
            "commit": commit,
            "source_subpath": relative,
        }
        for relative in relative_paths
    }


EXTRA_SOURCES: dict[str, dict[str, str]] = {
    "raw/games-courses/assets/games001/GAMES001-Lecture01.pptx": {
        "source_url": "https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES001/GAMES001-Lecture01.pptx"
    },
    "raw/games-courses/assets/games001/GAMES001-Lecture04.pdf": {
        "source_url": "https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES001/GAMES001-Lecture04.pdf"
    },
    **_repo_file_records(
        "raw/games-courses/assets/games102/repositories/GAMES102",
        "https://github.com/Ubpa/GAMES102.git",
        GAMES102_COMMIT,
        [f"homeworks/hw{number}/README.md" for number in range(1, 11)],
    ),
    **_repo_file_records(
        "raw/games-courses/assets/games103/repositories/GAMES103",
        "https://github.com/games-webinar/GAMES103.git",
        GAMES103_COMMIT,
        [
            "HW1/lab1.pdf",
            "HW1/作业1：bunny.unitypackage",
            "HW2/lab2.pdf",
            "HW3/lab3.pdf",
            "HW4/lab4.pdf",
            "HW4/wave.unitypackage",
        ],
    ),
    "raw/games-courses/assets/games201/topopt.zip": {
        "source_url": "https://github.com/taichi-dev/games201/releases/download/lec6/topopt.zip"
    },
    **{
        f"raw/games-courses/assets/games301/homework{number}.pdf": {
            "source_url": f"http://staff.ustc.edu.cn/~renjiec/GAMES301/homework{number}.pdf"
        }
        for number in range(1, 5)
    },
    "raw/games-courses/assets/games302/GAMES302-01.pdf": {
        "source_url": "https://games-1312234642.cos.ap-guangzhou.myqcloud.com/course/GAMES302/GAMES302-01.pdf"
    },
}


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_tree(path: Path) -> str:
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
            digest.update(bytes.fromhex(sha256_file(item)))
        elif item.is_dir():
            digest.update(b"D\0" + mode_bytes + b"\0" + relative + b"\0")
    return digest.hexdigest()


def _normalize_existing(entry: dict, source_url: str | None = None) -> dict:
    record = {
        "expected_path": entry["path"],
        "kind": "directory" if (ROOT / entry["path"]).is_dir() else "file",
        "source_url": source_url or entry["source"],
        "size_bytes": entry["size_bytes"],
        "sha256": entry["sha256"],
        "redistribution_status": "metadata_only",
    }
    for field in ("commit", "ref", "git_tree"):
        if field in entry:
            record[field] = entry[field]
    if entry.get("additional_sources"):
        record["alternate_sources"] = entry["additional_sources"]
    return record


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected_paths = {
        reference
        for artifact in manifest["artifacts"]
        for reference in artifact["source_refs"]
        if reference.startswith("raw/games-courses/assets/")
    }

    recovery = json.loads(RECOVERY.read_text(encoding="utf-8"))
    records = {
        entry["path"]: _normalize_existing(entry)
        for entry in recovery["artifacts"]
    }
    games104 = json.loads(GAMES104_BRANCHES.read_text(encoding="utf-8"))
    records.update(
        {
            entry["path"]: _normalize_existing(entry, games104["source"])
            for entry in games104["artifacts"]
        }
    )

    missing = expected_paths - records.keys()
    if missing != EXTRA_SOURCES.keys():
        raise RuntimeError(
            "extra-source definitions differ from manifest: "
            f"missing definitions={sorted(missing - EXTRA_SOURCES.keys())}, "
            f"stale definitions={sorted(EXTRA_SOURCES.keys() - missing)}"
        )
    for expected_path, provenance in EXTRA_SOURCES.items():
        path = ROOT / expected_path
        if not path.exists():
            raise FileNotFoundError(path)
        is_directory = path.is_dir()
        record = {
            "expected_path": expected_path,
            "kind": "directory" if is_directory else "file",
            **provenance,
            "size_bytes": (
                sum(item.stat().st_size for item in path.rglob("*") if item.is_file())
                if is_directory
                else path.stat().st_size
            ),
            "sha256": sha256_tree(path) if is_directory else sha256_file(path),
            "redistribution_status": "metadata_only",
        }
        records[expected_path] = record

    if records.keys() != expected_paths:
        raise RuntimeError("source records do not exactly cover manifest asset references")
    payload = {
        "schema_version": 1,
        "as_of": "2026-07-16",
        "redistribution_policy": (
            "Raw third-party source snapshots and course binaries are omitted from the "
            "public repository. This inventory preserves audited upstream locations and "
            "checksums; acquisition remains subject to each upstream's terms."
        ),
        "records": [records[path] for path in sorted(records)],
    }
    OUTPUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
