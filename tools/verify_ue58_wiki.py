#!/usr/bin/env python3
"""Deterministically validate the UE 5.8 dedicated-server source-to-wiki graph."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Iterable


MANIFEST_PATH = Path("raw/unreal-engine/ue58-dedicated-server-source-manifest.json")
RAW_DIRECTORY = Path("raw/unreal-engine/ue58-dedicated-server")
WIKI_DIRECTORY = Path("wiki/unreal-engine")
UPDATED = "2026-07-17"
LIVE_INGESTED_RECORDS = 36
REQUIRED_CATEGORIES = (
    "Basics",
    "Managing Sessions",
    "Network Multiplayer Programming",
    "Iris Replication System",
    "Replication Graph",
    "Replay System",
    "Deploying Multiplayer Games",
    "Debugging and Optimization",
    "Tutorials and Examples",
)
ARTICLES = (
    "wiki/unreal-engine/ue58-dedicated-server-handbook.md",
    "wiki/unreal-engine/ue58-authority-replication-rpcs.md",
    "wiki/unreal-engine/ue58-iris-and-replication-graph.md",
    "wiki/unreal-engine/ue58-sessions-eos-common-user-lyra.md",
    "wiki/unreal-engine/ue58-build-cook-package-run.md",
    "wiki/unreal-engine/ue58-network-testing-debugging-profiling.md",
    "wiki/unreal-engine/ue58-deployment-operations-replays-security.md",
)
ALLOWED_SCOPE_REASONS = {"taxonomy", "required_prerequisite", "explicit_companion"}
ALLOWED_STATUSES = {"ingested", "excluded", "unavailable", "version_mismatch"}
FORBIDDEN_CONTENT = (
    "client_secret",
    "access_token",
    "authorization: bearer",
    "set-cookie",
    "/users/",
    "/home/",
    "c:\\users\\",
    "tmp/ue58-docs",
    "data:image",
)
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
URL = re.compile(r"https?://[^\s<>)\]]+", re.IGNORECASE)
CANONICAL_EPIC_DOCUMENTATION_URL = re.compile(
    r"https://dev\.epicgames\.com/documentation/en-us/unreal-engine/"
    r"[a-z0-9]+(?:-[a-z0-9]+)*"
)


def _read_json(path: Path) -> tuple[dict[str, object] | None, list[str]]:
    if not path.is_file():
        return None, [f"missing source manifest: {MANIFEST_PATH}"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, [f"invalid source manifest: {exc}"]
    if not isinstance(payload, dict):
        return None, ["source manifest root must be an object"]
    return payload, []


def _manifest(root: Path) -> tuple[dict[str, object] | None, list[str]]:
    return _read_json(root / MANIFEST_PATH)


def _records(payload: dict[str, object]) -> list[dict[str, object]]:
    records = payload.get("records")
    return [record for record in records if isinstance(record, dict)] if isinstance(records, list) else []


def ingested_record_count(payload: dict[str, object]) -> int:
    """Count accepted source records without trusting manifest summary fields."""
    return sum(record.get("status") == "ingested" for record in _records(payload))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _is_epic_documentation_url(value: object) -> bool:
    return isinstance(value, str) and CANONICAL_EPIC_DOCUMENTATION_URL.fullmatch(value) is not None


def _safe_relative(value: object) -> bool:
    if not isinstance(value, str) or not value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def _metadata(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(r"^> ([A-Za-z ]+):\s*(.*)$", line)
        if match:
            result[match.group(1).casefold()] = match.group(2).strip()
    return result


def _link_destinations(text: str) -> list[str]:
    result = []
    for match in MARKDOWN_LINK.finditer(text):
        destination = match.group(1).strip()
        if destination.startswith("<") and destination.endswith(">"):
            destination = destination[1:-1]
        result.append(destination.split(maxsplit=1)[0])
    return result


def _resolve(root: Path, source: Path, destination: str) -> Path | None:
    destination = destination.split("#", 1)[0].split("?", 1)[0]
    if not destination or destination.startswith(("http://", "https://", "mailto:", "#")):
        return None
    candidate = (source.parent / destination).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def _is_relative_destination(destination: str) -> bool:
    value = destination.split("#", 1)[0].split("?", 1)[0]
    return bool(value) and not value.startswith("#") and not re.match(r"^[a-z][a-z0-9+.-]*:", value, re.IGNORECASE)


def _escapes_root(root: Path, source: Path, destination: str) -> bool:
    if not _is_relative_destination(destination):
        return False
    candidate = (source.parent / destination.split("#", 1)[0].split("?", 1)[0]).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return True
    return False


def _escaped_link_issues(root: Path, source: Path, text: str, label: str) -> list[str]:
    return [
        f"{label} link escapes repository root: {source.relative_to(root).as_posix()} -> {destination}"
        for destination in _link_destinations(text)
        if _escapes_root(root, source, destination)
    ]


def _raw_links(root: Path, article_path: Path, text: str) -> set[str]:
    links: set[str] = set()
    for destination in _link_destinations(text):
        target = _resolve(root, article_path, destination)
        if target is not None:
            try:
                relative = target.relative_to(root.resolve()).as_posix()
            except ValueError:
                continue
            if relative.startswith(f"{RAW_DIRECTORY.as_posix()}/"):
                links.add(relative)
    return links


def _validate_manifest(root: Path, expected_ingested_records: int) -> list[str]:
    """Validate the immutable manifest shape and its declared source boundary."""
    payload, issues = _manifest(root)
    if payload is None:
        return issues
    if payload.get("schema_version") != 1:
        issues.append("source manifest schema_version must be 1")
    if payload.get("ue_version") != "5.8":
        issues.append("source manifest ue_version must be 5.8")
    if payload.get("collected") != UPDATED:
        issues.append(f"source manifest collected date must be {UPDATED}")
    categories = payload.get("required_categories")
    if categories != list(REQUIRED_CATEGORIES):
        issues.append("source manifest required_categories must match the nine-category UE taxonomy")
    records_value = payload.get("records")
    if not isinstance(records_value, list):
        return issues + ["source manifest records must be a list"]
    records = _records(payload)
    if len(records) != len(records_value):
        issues.append("source manifest records must contain only objects")
    actual_ingested = ingested_record_count(payload)
    if actual_ingested != expected_ingested_records:
        issues.append(
            "source manifest ingested record count must be "
            f"{expected_ingested_records}, found {actual_ingested}"
        )
    ids: list[str] = []
    for number, record in enumerate(records, start=1):
        identifier = record.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            issues.append(f"manifest record {number} has invalid id")
        else:
            ids.append(identifier)
    if len(ids) != len(set(ids)):
        issues.append("duplicate id in source manifest")
    for field in ("canonical_url", "raw_path"):
        values = [record[field] for record in records if isinstance(record.get(field), str) and record.get(field)]
        if values and len(values) != len(set(values)):
            issues.append(f"duplicate {field} in source manifest")
    actual_categories = {record.get("category") for record in records if record.get("status") == "ingested"}
    for category in REQUIRED_CATEGORIES:
        if category not in actual_categories:
            issues.append(f"missing category: {category}")
    for number, record in enumerate(records, start=1):
        label = f"manifest record {number}"
        canonical_url = record.get("canonical_url")
        if not _is_epic_documentation_url(canonical_url):
            issues.append(f"{label} has non-Epic canonical_url")
        elif record.get("id") != str(canonical_url).rsplit("/", 1)[-1]:
            issues.append(f"{label} id must match canonical slug")
        if record.get("scope_reason") not in ALLOWED_SCOPE_REASONS:
            issues.append(f"{label} has invalid scope_reason")
        status = record.get("status")
        if status not in ALLOWED_STATUSES:
            issues.append(f"{label} has invalid status")
        if status == "ingested":
            if not _safe_relative(record.get("raw_path")):
                issues.append(f"{label} has invalid raw_path")
            if not re.fullmatch(r"[0-9a-f]{64}", str(record.get("raw_sha256", ""))):
                issues.append(f"{label} has invalid raw_sha256")
            if not isinstance(record.get("version_evidence"), str) or not record["version_evidence"].strip():
                issues.append(f"{label} has empty version evidence")
        elif status in ALLOWED_STATUSES:
            forbidden = tuple(
                field for field in ("raw_path", "raw_sha256", "content_sha256")
                if field in record
            )
            if forbidden:
                issues.append(
                    f"{label} non-ingested record contains forbidden source fields: "
                    f"{', '.join(forbidden)}"
                )
    return issues


def validate_manifest(root: Path) -> list[str]:
    """Validate the canonical live manifest against the pinned corpus count."""
    return _validate_manifest(root, LIVE_INGESTED_RECORDS)


def validate_raw_records(root: Path) -> list[str]:
    """Validate raw records, hashes, source metadata, and reciprocal consumers."""
    payload, issues = _manifest(root)
    if payload is None:
        return issues
    for record in _records(payload):
        if record.get("status") != "ingested":
            continue
        raw_path = record.get("raw_path")
        if not _safe_relative(raw_path):
            continue
        path = root / str(raw_path)
        label = str(raw_path)
        if not path.is_file():
            issues.append(f"missing raw record: {label}")
            continue
        text = path.read_text(encoding="utf-8")
        issues.extend(_escaped_link_issues(root, path, text, "raw record"))
        if record.get("raw_sha256") != _sha256(path):
            issues.append(f"raw_sha256 mismatch: {label}")
        title = re.search(r"^#\s+(.+?)\s*$", text, re.MULTILINE)
        if not title or title.group(1) != record.get("title"):
            issues.append(f"raw metadata mismatch (title): {label}")
        metadata = _metadata(text)
        expected = {
            "source": record.get("canonical_url"),
            "unreal engine": record.get("ue_version"),
        }
        for field, value in expected.items():
            if metadata.get(field) != value:
                issues.append(f"raw metadata mismatch ({field}): {label}")
        category = record.get("category")
        expected_category = category
        if record.get("scope_reason") == "required_prerequisite":
            topic = record.get("companion_topic")
            if isinstance(topic, str) and topic:
                expected_category = f"Prerequisite: {topic}"
        if expected_category and metadata.get("category") != expected_category:
            issues.append(f"raw metadata mismatch (category): {label}")
        if metadata.get("scope") != record.get("scope_reason"):
            issues.append(f"raw metadata mismatch (scope): {label}")
        raw_consumers = {
            target.relative_to(root.resolve()).as_posix()
            for destination in _link_destinations(metadata.get("consumed by", ""))
            if (target := _resolve(root, path, destination)) is not None
        }
        expected_consumers = set(record.get("wiki_consumers", [])) if isinstance(record.get("wiki_consumers"), list) else set()
        if raw_consumers != expected_consumers:
            issues.append(f"consumer mismatch: {label}")
        for url in URL.findall(text):
            if not _is_epic_documentation_url(url.rstrip(".,;")):
                issues.append(f"non-Epic external URL in raw record: {label}")
                break
    return issues


def _article_requirements(root: Path, article: str) -> tuple[list[str], set[str]]:
    path = root / article
    if not path.is_file():
        return [f"missing wiki article: {article}"], set()
    text = path.read_text(encoding="utf-8")
    issues: list[str] = []
    issues.extend(_escaped_link_issues(root, path, text, "wiki"))
    if len(re.findall(r"^# (?!#)", text, re.MULTILINE)) != 1:
        issues.append(f"wiki article must contain one H1: {article}")
    if f"Updated: {UPDATED}" not in text:
        issues.append(f"wiki article missing Updated: {UPDATED}: {article}")
    metadata = _metadata(text)
    if not metadata.get("sources"):
        issues.append(f"wiki article missing Sources metadata: {article}")
    if not metadata.get("raw"):
        issues.append(f"wiki article missing Raw metadata: {article}")
    for heading in ("Backend lens", "Lyra trace", "Verification exercise"):
        if not re.search(rf"^##+\s+{re.escape(heading)}\s*$", text, re.IGNORECASE | re.MULTILINE):
            issues.append(f"wiki article missing {heading} heading: {article}")
    if "```mermaid" not in text:
        issues.append(f"wiki article missing Mermaid diagram: {article}")
    see_also = re.search(r"^##+\s+See Also\s*$([\s\S]*?)(?=^##|\Z)", text, re.IGNORECASE | re.MULTILINE)
    valid_see_also = 0
    if see_also:
        for destination in _link_destinations(see_also.group(1)):
            target = _resolve(root, path, destination)
            if target is not None and target.is_file() and target.suffix == ".md":
                valid_see_also += 1
    if valid_see_also < 2:
        issues.append(f"wiki article requires two valid See Also links: {article}")
    for destination in _link_destinations(text):
        target = _resolve(root, path, destination)
        if target is None:
            continue
        if not target.is_file():
            issues.append(f"broken wiki link: {article} -> {destination}")
    return issues, _raw_links(root, path, metadata.get("raw", ""))


def _validate_index(
    root: Path,
    manifest_source_counts: dict[str, int],
    article_source_counts: dict[str, int],
) -> list[str]:
    path = root / "wiki/index.md"
    if not path.is_file():
        return ["missing index entry: wiki/index.md"]
    text = path.read_text(encoding="utf-8")
    issues = _escaped_link_issues(root, path, text, "index")
    rows: Counter[str] = Counter()
    dates: dict[str, str] = {}
    source_counts: dict[str, int | None] = {}
    for line in text.splitlines():
        match = re.match(
            r"^\|\s*\[[^]]+\]\(([^)]+)\)\s*\|\s*[^|]*\|\s*([^|]*)\|\s*([^|]+)\|\s*$",
            line,
        )
        if match:
            target = _resolve(root, path, match.group(1))
            if target is not None:
                relative = target.relative_to(root.resolve()).as_posix()
                rows[relative] += 1
                source_count = match.group(2).strip()
                source_counts[relative] = int(source_count) if source_count.isdigit() else None
                dates[relative] = match.group(3).strip()
    for article in ARTICLES:
        if rows[article] == 0:
            issues.append(f"missing index entry: {article}")
        elif rows[article] > 1:
            issues.append(f"duplicate index entry: {article}")
        else:
            if dates[article] != UPDATED:
                issues.append(f"index entry date must be {UPDATED}: {article}")
            index_count = source_counts.get(article)
            manifest_count = manifest_source_counts.get(article)
            article_count = article_source_counts.get(article)
            if (
                index_count is None
                or manifest_count is None
                or article_count is None
                or index_count != manifest_count
                or index_count != article_count
            ):
                issues.append(
                    f"index source count mismatch: {article} "
                    f"(index={index_count}, manifest={manifest_count}, article={article_count})"
                )
    return issues


def _validate_log(root: Path) -> list[str]:
    path = root / "wiki/log.md"
    if not path.is_file():
        return ["missing ingest log entry: wiki/log.md"]
    text = path.read_text(encoding="utf-8")
    issues = _escaped_link_issues(root, path, text, "log")
    subject = "UE 5.8 Dedicated-Server Handbook"
    added = (
        "Build, Cook, Package, and Run",
        "Authority, Replication, RPCs, Ownership, and Movement",
        "Iris and Replication Graph",
        "Sessions, EOS, Common User, and Lyra",
        "Testing, Network Emulation, Debugging, and Profiling",
        "Deployment, Operations, Replays, and Security",
    )
    updated = (
        "Backend to Game-Backend Learning Path",
        "GAMES104 Game-Engine Study Guide",
    )
    header = f"## [{UPDATED}] ingest | {subject}"
    start = text.find(header)
    if start < 0:
        return issues + ["missing ingest log entry for UE 5.8 handbook"]
    end = text.find("\n## ", start + len(header))
    entry = text[start:] if end < 0 else text[start:end]
    for title in added:
        if f"- Added: {title}" not in entry:
            issues.append(f"missing exact Added log entry: {title}")
    for title in updated:
        if f"- Updated: {title}" not in entry:
            issues.append(f"missing exact Updated log entry: {title}")
    later = text[start + len(entry):]
    if f"## [{UPDATED}] lint | 0 issues found, 0 auto-fixed" not in later:
        issues.append(f"missing exact lint log entry after {subject}")
    return issues


def validate_wiki(root: Path) -> list[str]:
    """Validate article structure, the raw-consumption graph, index, and log."""
    issues: list[str] = []
    article_raw_links: dict[str, set[str]] = {}
    missing_articles = False
    for article in ARTICLES:
        article_issues, raw_links = _article_requirements(root, article)
        issues.extend(article_issues)
        article_raw_links[article] = raw_links
        missing_articles = missing_articles or not (root / article).is_file()
    payload, manifest_issues = _manifest(root)
    manifest_source_counts: Counter[str] = Counter()
    if payload is not None and not missing_articles:
        expected_by_article = {article: set() for article in ARTICLES}
        for record in _records(payload):
            if record.get("status") != "ingested" or not isinstance(record.get("raw_path"), str):
                continue
            raw_path = record["raw_path"]
            consumers = record.get("wiki_consumers") if isinstance(record.get("wiki_consumers"), list) else []
            for consumer in consumers:
                if consumer in expected_by_article:
                    expected_by_article[consumer].add(raw_path)
                    manifest_source_counts[consumer] += 1
            actual = {article for article, links in article_raw_links.items() if raw_path in links}
            expected = set(consumers)
            if not actual:
                issues.append(f"raw record not consumed by a wiki article: {raw_path}")
            if actual != expected:
                issues.append(f"consumer mismatch: {raw_path}")
        for article, expected in expected_by_article.items():
            actual = article_raw_links[article]
            for raw_path in sorted(expected - actual):
                issues.append(f"missing raw link in article: {article} -> {raw_path}")
            for raw_path in sorted(actual - expected):
                issues.append(f"unexpected raw link in article: {article} -> {raw_path}")
    issues.extend(_validate_index(
        root,
        dict(manifest_source_counts),
        {article: len(raw_links) for article, raw_links in article_raw_links.items()},
    ))
    issues.extend(_validate_log(root))
    return issues


def _files_for_publication_scan(root: Path) -> Iterable[Path]:
    candidates = [root / MANIFEST_PATH, root / "wiki/index.md", root / "wiki/log.md"]
    candidates.extend(root / article for article in ARTICLES)
    raw_directory = root / RAW_DIRECTORY
    if raw_directory.is_dir():
        candidates.extend(item for item in raw_directory.rglob("*") if item.is_file())
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate.is_file() and candidate not in seen:
            seen.add(candidate)
            yield candidate


def validate_publication_boundary(root: Path) -> list[str]:
    """Reject credentials, local paths, data images, assets, and external raw URLs."""
    issues: list[str] = []
    raw_root = root / "raw/unreal-engine"
    if raw_root.is_dir():
        for path in raw_root.rglob("*"):
            if path.is_file() and path.suffix.casefold() in {".html", ".css", ".js", ".png", ".jpg", ".webp"}:
                issues.append(f"forbidden committed raw asset: {path.relative_to(root).as_posix()}")
    for path in _files_for_publication_scan(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        lowered = text.casefold()
        if any(token in lowered for token in FORBIDDEN_CONTENT):
            issues.append(f"forbidden publication content: {path.relative_to(root).as_posix()}")
    return issues


def _validate(root: Path, expected_ingested_records: int) -> list[str]:
    return sorted(set(
        _validate_manifest(root, expected_ingested_records)
        + validate_raw_records(root)
        + validate_wiki(root)
        + validate_publication_boundary(root)
    ))


def validate(root: Path) -> list[str]:
    """Return stable, human-readable contract failures for ``root``."""
    return _validate(root, LIVE_INGESTED_RECORDS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    issues = validate(args.root)
    if issues:
        print("UE 5.8 dedicated-server wiki: FAIL")
        for issue in issues:
            print(f"- {issue}")
        return 1
    payload, _ = _manifest(args.root)
    assert payload is not None
    print(
        "UE 5.8 dedicated-server wiki: PASS "
        f"({ingested_record_count(payload)} "
        "ingested sources, 9 categories, 7 articles)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
