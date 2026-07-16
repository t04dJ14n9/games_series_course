#!/usr/bin/env python3
"""Verify the imported GAMES curriculum in a local Zotero library, read-only."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import unquote_to_bytes, urlencode, urlsplit
from urllib.request import Request, urlopen


COURSES = (
    "GAMES001",
    "GAMES002",
    "GAMES003",
    "GAMES101",
    "GAMES102",
    "GAMES103",
    "GAMES104",
    "GAMES105",
    "GAMES106",
    "GAMES201",
    "GAMES202",
    "GAMES203",
    "GAMES204",
    "GAMES301",
    "GAMES302",
    "GAMES401",
)
ROOT_NAME = "Graphics & Games"
CURRICULUM_NAME = "GAMES Series Curriculum"
INDEX_COLLECTION_NAME = "00 - Study Plan and Index"
INDEX_NOTE_TAG = "GAMES Series Study Index"
SHA_TAG_PREFIX = "games-sha256:"
SHA_RE = re.compile(r"^[0-9a-f]{64}$")

PDF_MIME = "application/pdf"
PPTX_MIME = (
    "application/vnd.openxmlformats-officedocument.presentationml.presentation"
)
DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)
REAL_COURSE_COUNTS = {
    course: count
    for course, count in zip(
        COURSES,
        (14, 10, 11, 24, 30, 16, 28, 13, 15, 19, 29, 35, 25, 21, 12, 11),
        strict=True,
    )
}
REAL_MIME_COUNTS = {PDF_MIME: 281, PPTX_MIME: 31, DOCX_MIME: 1}


def _expected_paths() -> tuple[tuple[str, ...], ...]:
    base = (ROOT_NAME, CURRICULUM_NAME)
    return (
        base,
        (*base, INDEX_COLLECTION_NAME),
        *(tuple((*base, course)) for course in COURSES),
    )


EXPECTED_PATHS = _expected_paths()


def _index_note_html() -> str:
    rows = "".join(f"<li>{course}</li>" for course in COURSES)
    return (
        "<h1>GAMES Series Curriculum</h1>"
        "<p>Offline lecture notes, assignments, papers, and course "
        "documentation.</p>"
        f"<ul>{rows}</ul>"
    )


class ErrorCollector:
    """Collect deterministic, machine-readable errors without host paths."""

    def __init__(self) -> None:
        self._rows: list[dict[str, object]] = []
        self._seen: set[str] = set()

    def add(self, code: str, **context: object) -> None:
        row: dict[str, object] = {"code": code}
        for key, value in sorted(context.items()):
            if value is not None:
                row[key] = value
        identity = json.dumps(row, ensure_ascii=False, sort_keys=True)
        if identity not in self._seen:
            self._seen.add(identity)
            self._rows.append(row)

    def rows(self) -> list[dict[str, object]]:
        return sorted(
            self._rows,
            key=lambda row: json.dumps(row, ensure_ascii=False, sort_keys=True),
        )

    def __len__(self) -> int:
        return len(self._rows)


class APIReadError(RuntimeError):
    def __init__(self, code: str, endpoint: str):
        super().__init__(code)
        self.code = code
        self.endpoint = endpoint


def _blank_summary(catalog_documents: int = 0) -> dict[str, int]:
    return {
        "catalog_documents": catalog_documents,
        "expected_collection_descendants": len(EXPECTED_PATHS),
        "verified_collection_descendants": 0,
        "hash_tagged_attachments": 0,
        "matched_catalog_documents": 0,
        "verified_documents": 0,
        "readable_stored_files": 0,
        "sha256_matches": 0,
        "expected_reused_keys": 0,
        "preserved_reused_keys": 0,
        "expected_copied_items": 0,
        "verified_copied_items": 0,
        "index_notes": 0,
        "deleted_games_items": 0,
        "unexpected_games_items": 0,
        "errors": 0,
    }


def _blank_report(catalog_documents: int = 0) -> dict[str, object]:
    return {
        "summary": _blank_summary(catalog_documents),
        "collections": {
            "expected_paths": ["/".join(path) for path in EXPECTED_PATHS],
            "verified_paths": [],
        },
        "documents": [],
        "index_note": {"item_key": None, "verified": False},
        "errors": [],
    }


def _is_nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate_catalog(
    catalog: object, errors: ErrorCollector
) -> list[dict[str, object]] | None:
    if not isinstance(catalog, dict):
        errors.add("invalid_catalog_document")
        return None
    if catalog.get("schema_version") != 1:
        errors.add("invalid_catalog_schema")

    documents = catalog.get("documents")
    if not isinstance(documents, list):
        errors.add("invalid_catalog_documents")
        return None
    summary = catalog.get("summary")
    summary_count = (
        summary.get("unique_documents") if isinstance(summary, dict) else None
    )
    if (
        not isinstance(summary_count, int)
        or isinstance(summary_count, bool)
        or summary_count != len(documents)
    ):
        errors.add("catalog_summary_count_mismatch")

    seen_hashes: dict[str, int] = {}
    seen_existing_keys: dict[str, int] = {}
    required = {
        "sha256",
        "relative_path",
        "alternate_paths",
        "course",
        "content_kind",
        "sequence",
        "title",
        "mime_type",
        "size_bytes",
        "source_url",
        "existing_zotero_key",
    }
    for index, record in enumerate(documents):
        identifier = f"catalog:{index}"
        if not isinstance(record, dict):
            errors.add("invalid_catalog_record", identifier=identifier)
            continue
        if not required.issubset(record):
            errors.add("invalid_catalog_record", identifier=identifier)

        digest = record.get("sha256")
        if not isinstance(digest, str) or SHA_RE.fullmatch(digest) is None:
            errors.add("invalid_catalog_sha", identifier=identifier)
        elif digest in seen_hashes:
            errors.add("duplicate_catalog_sha", identifier=digest)
        else:
            seen_hashes[digest] = index

        existing_key = record.get("existing_zotero_key")
        if existing_key is not None:
            if not _is_nonempty_string(existing_key):
                errors.add("invalid_existing_key", identifier=identifier)
            elif existing_key in seen_existing_keys:
                errors.add("duplicate_existing_key", identifier=existing_key)
            else:
                seen_existing_keys[existing_key] = index

        course = record.get("course")
        if course not in COURSES:
            errors.add("unknown_catalog_course", identifier=identifier)
        if not _is_nonempty_string(record.get("relative_path")):
            errors.add("invalid_catalog_record", identifier=identifier)
        alternates = record.get("alternate_paths")
        if not isinstance(alternates, list) or not all(
            isinstance(value, str) for value in alternates
        ):
            errors.add("invalid_catalog_record", identifier=identifier)
        if not _is_nonempty_string(record.get("content_kind")):
            errors.add("invalid_catalog_record", identifier=identifier)
        sequence = record.get("sequence")
        if sequence is not None and (
            not isinstance(sequence, int) or isinstance(sequence, bool)
        ):
            errors.add("invalid_catalog_record", identifier=identifier)
        if not _is_nonempty_string(record.get("title")):
            errors.add("invalid_catalog_record", identifier=identifier)
        if not _is_nonempty_string(record.get("mime_type")):
            errors.add("invalid_catalog_record", identifier=identifier)
        size = record.get("size_bytes")
        if not isinstance(size, int) or isinstance(size, bool) or size < 0:
            errors.add("invalid_catalog_record", identifier=identifier)
        source_url = record.get("source_url")
        if source_url is not None and not isinstance(source_url, str):
            errors.add("invalid_catalog_record", identifier=identifier)

    if len(documents) == 313 and not len(errors):
        course_counts = Counter(record["course"] for record in documents)
        mime_counts = Counter(record["mime_type"] for record in documents)
        reused = [
            record
            for record in documents
            if record["existing_zotero_key"] is not None
        ]
        if dict(course_counts) != REAL_COURSE_COUNTS:
            errors.add("catalog_course_counts_mismatch")
        if dict(mime_counts) != REAL_MIME_COUNTS:
            errors.add("catalog_mime_counts_mismatch")
        if len(reused) != 22:
            errors.add("catalog_reused_key_count_mismatch")
        else:
            expected_sequences = set(range(1, 23))
            actual_sequences = {
                record.get("sequence")
                for record in reused
                if record.get("course") == "GAMES101"
                and record.get("content_kind") == "lecture"
            }
            if actual_sequences != expected_sequences:
                errors.add("catalog_reused_key_shape_mismatch")

    return documents


def _request_page(url: str, endpoint: str) -> tuple[object, dict[str, str]]:
    request = Request(
        url,
        headers={"Accept": "application/json", "Zotero-API-Version": "3"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            body = response.read()
            headers = {
                name.casefold(): value for name, value in response.headers.items()
            }
    except (HTTPError, URLError, TimeoutError, OSError) as error:
        raise APIReadError("api_request_failed", endpoint) from error
    try:
        return json.loads(body.decode("utf-8")), headers
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise APIReadError("api_invalid_json", endpoint) from error


def _paginate(
    base_url: str,
    route: str,
    parameters: dict[str, str],
    page_size: int,
    endpoint: str,
) -> tuple[list[dict[str, object]], str]:
    rows: list[dict[str, object]] = []
    start = 0
    expected_total: int | None = None
    expected_version: str | None = None
    while True:
        query_parameters = dict(parameters)
        query_parameters.update({"limit": str(page_size), "start": str(start)})
        url = (
            f"{base_url.rstrip('/')}/api/users/0/{route}?"
            f"{urlencode(query_parameters)}"
        )
        payload, headers = _request_page(url, endpoint)
        if not isinstance(payload, list):
            raise APIReadError("api_invalid_payload", endpoint)
        if any(not isinstance(row, dict) for row in payload):
            raise APIReadError("api_invalid_row", endpoint)

        total_header = headers.get("total-results")
        if total_header is None:
            raise APIReadError("api_missing_total", endpoint)
        try:
            total = int(total_header)
        except (TypeError, ValueError) as error:
            raise APIReadError("api_invalid_total", endpoint) from error
        if total < 0:
            raise APIReadError("api_invalid_total", endpoint)
        if expected_total is None:
            expected_total = total
        elif expected_total != total:
            raise APIReadError("api_total_changed", endpoint)

        version = headers.get("last-modified-version")
        if version is None or not version.strip():
            raise APIReadError("api_missing_version", endpoint)
        if expected_version is None:
            expected_version = version
        elif expected_version != version:
            raise APIReadError("api_version_changed", endpoint)

        if len(payload) > page_size or start + len(payload) > total:
            raise APIReadError("api_count_inconsistent", endpoint)
        if not payload and start < total:
            raise APIReadError("api_no_progress", endpoint)
        rows.extend(payload)
        start += len(payload)
        if start == total:
            return rows, expected_version
        if start > total:
            raise APIReadError("api_count_inconsistent", endpoint)


def _item_key(item: dict[str, object], errors: ErrorCollector) -> str | None:
    data = item.get("data")
    top_key = item.get("key")
    data_key = data.get("key") if isinstance(data, dict) else None
    key = top_key or data_key
    if not _is_nonempty_string(key):
        errors.add("malformed_item_key")
        return None
    if top_key and data_key and top_key != data_key:
        errors.add("item_key_mismatch", identifier=str(key))
        return None
    return str(key)


def _tag_values(
    item: dict[str, object], errors: ErrorCollector, identifier: str | None
) -> list[str]:
    data = item.get("data")
    if not isinstance(data, dict):
        errors.add("malformed_item", identifier=identifier)
        return []
    raw_tags = data.get("tags", [])
    if not isinstance(raw_tags, list):
        errors.add("malformed_item_tags", identifier=identifier)
        return []
    values: list[str] = []
    for entry in raw_tags:
        if not isinstance(entry, dict) or not isinstance(entry.get("tag"), str):
            errors.add("malformed_item_tags", identifier=identifier)
            continue
        values.append(entry["tag"])
    return values


def _reconstruct_collections(
    rows: list[dict[str, object]], errors: ErrorCollector
) -> dict[str, object]:
    records: dict[str, dict[str, object]] = {}
    duplicate_keys: set[str] = set()
    for row in rows:
        data = row.get("data")
        if not isinstance(data, dict):
            errors.add("malformed_collection")
            continue
        key_value = row.get("key") or data.get("key")
        if not _is_nonempty_string(key_value):
            errors.add("malformed_collection")
            continue
        key = str(key_value)
        if row.get("key") and data.get("key") and row["key"] != data["key"]:
            errors.add("malformed_collection", identifier=key)
            continue
        if key in records:
            duplicate_keys.add(key)
            errors.add("duplicate_collection_key", identifier=key)
            continue
        name = data.get("name")
        parent = data.get("parentCollection")
        if not _is_nonempty_string(name) or not (
            parent is False or _is_nonempty_string(parent)
        ):
            errors.add("malformed_collection", identifier=key)
            continue
        if data.get("deleted"):
            errors.add("deleted_collection", identifier=key)
            continue
        records[key] = {"key": key, "name": str(name), "parent": parent}

    for key, record in records.items():
        parent = record["parent"]
        if parent is not False and parent not in records:
            errors.add("missing_collection_parent", identifier=key)

    paths_by_key: dict[str, tuple[str, ...] | None] = {}
    visiting: list[str] = []
    reported_cycles: set[tuple[str, ...]] = set()

    def build_path(key: str) -> tuple[str, ...] | None:
        if key in paths_by_key:
            return paths_by_key[key]
        if key in visiting:
            start = visiting.index(key)
            cycle = tuple(sorted(visiting[start:]))
            if cycle not in reported_cycles:
                reported_cycles.add(cycle)
                errors.add("collection_cycle", identifier=",".join(cycle))
            for cycle_key in visiting[start:]:
                paths_by_key[cycle_key] = None
            return None
        visiting.append(key)
        record = records[key]
        parent = record["parent"]
        if parent is False:
            path = (str(record["name"]),)
        elif parent not in records:
            path = None
        else:
            parent_path = build_path(str(parent))
            path = (
                (*parent_path, str(record["name"]))
                if parent_path is not None
                else None
            )
        if visiting and visiting[-1] == key:
            visiting.pop()
        elif key in visiting:
            visiting.remove(key)
        paths_by_key[key] = path
        return path

    for key in records:
        build_path(key)

    path_keys: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for key, path in paths_by_key.items():
        if path is not None:
            path_keys[path].append(key)
    for keys in path_keys.values():
        keys.sort()

    root_keys = [
        key
        for key, record in records.items()
        if record["name"] == ROOT_NAME and record["parent"] is False
    ]
    if not root_keys:
        errors.add("missing_graphics_games_root")
    elif len(root_keys) > 1:
        errors.add("duplicate_graphics_games_root")

    verified_paths: list[str] = []
    expected_keys: dict[tuple[str, ...], str] = {}
    for path in EXPECTED_PATHS:
        keys = path_keys.get(path, [])
        identifier = "/".join(path)
        if not keys:
            errors.add("missing_collection_path", identifier=identifier)
        elif len(keys) > 1:
            errors.add("duplicate_collection_path", identifier=identifier)
        else:
            verified_paths.append(identifier)
            expected_keys[path] = keys[0]

    curriculum_path = (ROOT_NAME, CURRICULUM_NAME)
    curriculum_key = expected_keys.get(curriculum_path)
    if curriculum_key is not None:
        expected_owned = set(expected_keys.values())
        for key, path in paths_by_key.items():
            if path is None or key == curriculum_key:
                continue
            ancestry_key = records[key]["parent"]
            is_descendant = False
            while ancestry_key is not False and ancestry_key in records:
                if ancestry_key == curriculum_key:
                    is_descendant = True
                    break
                ancestry_key = records[str(ancestry_key)]["parent"]
            if is_descendant and key not in expected_owned:
                errors.add("unexpected_collection_descendant", identifier=key)

    course_keys = {
        course: expected_keys[(ROOT_NAME, CURRICULUM_NAME, course)]
        for course in COURSES
        if (ROOT_NAME, CURRICULUM_NAME, course) in expected_keys
    }
    return {
        "verified_paths": sorted(verified_paths),
        "course_keys": course_keys,
        "index_key": expected_keys.get(
            (ROOT_NAME, CURRICULUM_NAME, INDEX_COLLECTION_NAME)
        ),
    }


def _decode_file_url(href: object) -> Path:
    if not isinstance(href, str) or not href:
        raise ValueError("missing href")
    parsed = urlsplit(href)
    if parsed.scheme.casefold() != "file":
        raise ValueError("not file")
    if parsed.query or parsed.fragment:
        raise ValueError("query or fragment")
    try:
        port = parsed.port
    except ValueError as error:
        raise ValueError("invalid port") from error
    if parsed.username is not None or parsed.password is not None or port is not None:
        raise ValueError("userinfo or port")
    if parsed.netloc and parsed.netloc.casefold() != "localhost":
        raise ValueError("remote authority")
    decoded = os.fsdecode(unquote_to_bytes(parsed.path))
    if "\x00" in decoded or not os.path.isabs(decoded):
        raise ValueError("unsafe path")
    return Path(decoded)


def _stream_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _marker_details(tag_values: list[str]) -> tuple[list[str], list[str]]:
    markers = [value for value in tag_values if value.startswith(SHA_TAG_PREFIX)]
    valid = [
        value[len(SHA_TAG_PREFIX) :]
        for value in markers
        if SHA_RE.fullmatch(value[len(SHA_TAG_PREFIX) :]) is not None
    ]
    malformed = [
        value
        for value in markers
        if SHA_RE.fullmatch(value[len(SHA_TAG_PREFIX) :]) is None
    ]
    return valid, malformed


def _identity_scan(
    active_rows: list[dict[str, object]],
    trash_rows: list[dict[str, object]],
    catalog_hashes: set[str],
    errors: ErrorCollector,
) -> dict[str, object]:
    active_by_digest: dict[str, list[tuple[str, dict[str, object]]]] = defaultdict(list)
    trash_by_digest: dict[str, list[tuple[str, dict[str, object]]]] = defaultdict(list)
    seen_active_keys: set[str] = set()
    seen_all_keys: set[str] = set()
    deleted_identifiers: set[str] = set()
    unexpected_identifiers: set[str] = set()
    active_candidates = 0

    def scan_row(item: dict[str, object], *, deleted_context: bool) -> None:
        nonlocal active_candidates
        key = _item_key(item, errors)
        tag_values = _tag_values(item, errors, key)
        markers = [value for value in tag_values if value.startswith(SHA_TAG_PREFIX)]
        if not markers:
            if deleted_context and INDEX_NOTE_TAG in tag_values:
                deleted_identifiers.add(key or "malformed")
            return
        if not deleted_context:
            active_candidates += 1

        identifier = key or "malformed"
        valid, malformed = _marker_details(tag_values)
        if malformed:
            errors.add("malformed_sha_tag", identifier=identifier)
            unexpected_identifiers.add(identifier)
        counts = Counter(valid)
        if any(count > 1 for count in counts.values()):
            errors.add("repeated_sha_tag", identifier=identifier)
            unexpected_identifiers.add(identifier)
        if len(counts) > 1:
            errors.add("multiple_sha_tags", identifier=identifier)
            unexpected_identifiers.add(identifier)

        data = item.get("data")
        item_type = data.get("itemType") if isinstance(data, dict) else None
        if item_type != "attachment":
            errors.add("wrong_item_type", identifier=identifier)
            unexpected_identifiers.add(identifier)

        is_deleted = deleted_context or (
            isinstance(data, dict) and bool(data.get("deleted"))
        )
        if is_deleted:
            errors.add("deleted_item", identifier=identifier)
            deleted_identifiers.add(identifier)

        if len(markers) != 1 or len(valid) != 1:
            return
        digest_value = valid[0]
        if digest_value not in catalog_hashes:
            errors.add("unknown_sha_identity", identifier=digest_value)
            unexpected_identifiers.add(identifier)
        if key is None or item_type != "attachment":
            return
        target = trash_by_digest if is_deleted else active_by_digest
        target[digest_value].append((key, item))

    for item in active_rows:
        key = _item_key(item, errors)
        if key is not None:
            if key in seen_active_keys:
                errors.add("duplicate_item_key", identifier=key)
            seen_active_keys.add(key)
            seen_all_keys.add(key)
        scan_row(item, deleted_context=False)

    for item in trash_rows:
        key = _item_key(item, errors)
        if key is not None:
            if key in seen_all_keys:
                errors.add("duplicate_item_key", identifier=key)
            seen_all_keys.add(key)
        scan_row(item, deleted_context=True)

    for digest_value in sorted(catalog_hashes):
        identities = active_by_digest.get(digest_value, []) + trash_by_digest.get(
            digest_value, []
        )
        if len(identities) > 1:
            errors.add("duplicate_sha_identity", identifier=digest_value)

    return {
        "active_by_digest": active_by_digest,
        "trash_by_digest": trash_by_digest,
        "hash_tagged_attachments": active_candidates,
        "deleted_identifiers": deleted_identifiers,
        "unexpected_identifiers": unexpected_identifiers,
    }


def _validate_document(
    record: dict[str, object],
    item: dict[str, object],
    item_key: str,
    course_keys: dict[str, str],
    preserved_key_set: set[str],
    errors: ErrorCollector,
) -> tuple[bool, bool, bool]:
    """Return verified, readable-file, matching-hash flags."""

    digest_value = str(record["sha256"])
    before = len(errors)
    context = {"identifier": digest_value, "item_key": item_key}
    data = item.get("data")
    if not isinstance(data, dict):
        errors.add("malformed_item", **context)
        return False, False, False

    if data.get("itemType") != "attachment":
        errors.add("wrong_item_type", **context)
    if data.get("linkMode") != "imported_file":
        errors.add("wrong_link_mode", **context)
    links = item.get("links")
    if not isinstance(links, dict):
        links = {}
    if data.get("parentItem") not in (None, False, "") or links.get("up"):
        errors.add("child_attachment", **context)
    if data.get("contentType") != record.get("mime_type"):
        errors.add("wrong_mime_type", **context)
    if data.get("title") != record.get("title"):
        errors.add("wrong_title", **context)
    if (data.get("url") or None) != record.get("source_url"):
        errors.add("wrong_source_url", **context)

    tag_values = _tag_values(item, errors, digest_value)
    required_tags = {
        "GAMES Series": "missing_series_tag",
        str(record["course"]): "missing_course_tag",
        str(record["content_kind"]): "missing_content_kind_tag",
        f"{SHA_TAG_PREFIX}{digest_value}": "missing_hash_tag",
    }
    for tag, code in required_tags.items():
        if tag not in tag_values:
            errors.add(code, **context)
    conflicting_course_tags = sorted(
        course
        for course in COURSES
        if course != record["course"] and course in tag_values
    )
    if conflicting_course_tags:
        errors.add("conflicting_course_tag", **context)

    memberships = data.get("collections", [])
    if not isinstance(memberships, list) or not all(
        isinstance(value, str) for value in memberships
    ):
        errors.add("malformed_item_collections", **context)
        memberships = []
    expected_course_key = course_keys.get(str(record["course"]))
    if expected_course_key is None or expected_course_key not in memberships:
        errors.add("wrong_course_collection", **context)
    conflicting_memberships = sorted(
        key
        for course, key in course_keys.items()
        if course != record["course"] and key in memberships
    )
    if conflicting_memberships:
        errors.add("conflicting_course_collection", **context)

    expected_key = record.get("existing_zotero_key")
    if expected_key is not None and item_key != expected_key:
        errors.add("existing_key_changed", **context)
    if expected_key is None and item_key in preserved_key_set:
        errors.add("copied_key_collides_preserved", **context)

    readable = False
    matching_hash = False
    enclosure = links.get("enclosure")
    if not isinstance(enclosure, dict) or "href" not in enclosure:
        errors.add("missing_enclosure", **context)
    else:
        try:
            path = _decode_file_url(enclosure.get("href"))
        except (TypeError, ValueError):
            errors.add("unsafe_file_url", **context)
        else:
            if not path.exists():
                errors.add("missing_file", **context)
            else:
                try:
                    actual_digest = _stream_sha256(path)
                    readable = True
                except OSError:
                    errors.add("unreadable_file", **context)
                else:
                    if actual_digest != digest_value:
                        errors.add("file_sha256_mismatch", **context)
                    else:
                        matching_hash = True

    return len(errors) == before, readable, matching_hash


def _validate_index_note(
    active_rows: list[dict[str, object]],
    trash_rows: list[dict[str, object]],
    index_key: str | None,
    course_keys: dict[str, str],
    deleted_identifiers: set[str],
    errors: ErrorCollector,
) -> tuple[int, dict[str, object]]:
    active: list[tuple[str, dict[str, object]]] = []
    seen_keys: set[str] = set()
    for item in active_rows:
        key = _item_key(item, errors)
        if key is None:
            continue
        if key in seen_keys:
            errors.add("duplicate_item_key", identifier=key)
        seen_keys.add(key)
        data = item.get("data")
        if isinstance(data, dict) and data.get("deleted"):
            errors.add("deleted_index_note", identifier=key)
            deleted_identifiers.add(key)
            continue
        active.append((key, item))

    for item in trash_rows:
        key = _item_key(item, errors)
        tag_values = _tag_values(item, errors, key)
        if INDEX_NOTE_TAG in tag_values:
            errors.add("deleted_index_note", identifier=key or "malformed")
            deleted_identifiers.add(key or "malformed")

    if not active:
        errors.add("missing_index_note")
        return 0, {"item_key": None, "verified": False}
    if len(active) > 1:
        errors.add("duplicate_index_note")

    valid_count = 0
    chosen_key: str | None = None
    for key, item in active:
        before = len(errors)
        data = item.get("data")
        if not isinstance(data, dict):
            errors.add("malformed_index_note", identifier=key)
            continue
        if data.get("itemType") != "note":
            errors.add("wrong_index_note_type", identifier=key)
        links = item.get("links")
        if not isinstance(links, dict):
            links = {}
        if data.get("parentItem") not in (None, False, "") or links.get("up"):
            errors.add("child_index_note", identifier=key)
        tag_values = _tag_values(item, errors, key)
        if "GAMES Series" not in tag_values:
            errors.add("missing_index_note_series_tag", identifier=key)
        if INDEX_NOTE_TAG not in tag_values:
            errors.add("missing_index_note_marker_tag", identifier=key)
        memberships = data.get("collections", [])
        if not isinstance(memberships, list):
            memberships = []
            errors.add("malformed_item_collections", identifier=key)
        if index_key is None or index_key not in memberships:
            errors.add("wrong_index_note_collection", identifier=key)
        if any(value in memberships for value in course_keys.values()):
            errors.add("course_collection_index_note", identifier=key)
        if data.get("note") != _index_note_html():
            errors.add("wrong_index_note_content", identifier=key)
        if len(errors) == before and len(active) == 1:
            valid_count += 1
            chosen_key = key

    return valid_count, {"item_key": chosen_key, "verified": valid_count == 1}


def verify_catalog(
    catalog: object,
    base_url: str,
    page_size: int = 100,
) -> dict[str, object]:
    """Return a deterministic verification report without mutating Zotero."""

    errors = ErrorCollector()
    document_count = (
        len(catalog.get("documents", []))
        if isinstance(catalog, dict) and isinstance(catalog.get("documents"), list)
        else 0
    )
    report = _blank_report(document_count)
    documents = _validate_catalog(catalog, errors)
    if not isinstance(page_size, int) or isinstance(page_size, bool) or not (1 <= page_size <= 100):
        errors.add("invalid_page_size")
    if documents is None or len(errors):
        report["errors"] = errors.rows()
        report["summary"]["errors"] = len(errors)
        return report

    report["summary"]["expected_reused_keys"] = sum(
        record.get("existing_zotero_key") is not None for record in documents
    )
    report["summary"]["expected_copied_items"] = sum(
        record.get("existing_zotero_key") is None for record in documents
    )

    endpoint_specs = (
        ("collections", "collections", {}),
        ("attachments", "items", {"itemType": "attachment"}),
        ("index", "items", {"tag": INDEX_NOTE_TAG}),
        ("trash", "items/trash", {}),
    )
    fetched: dict[str, list[dict[str, object]]] = {}
    global_version: str | None = None
    for endpoint, route, parameters in endpoint_specs:
        try:
            rows, version = _paginate(
                base_url, route, parameters, page_size, endpoint
            )
        except APIReadError as error:
            errors.add(error.code, endpoint=error.endpoint)
            fetched[endpoint] = []
            continue
        if global_version is None:
            global_version = version
        elif global_version != version:
            errors.add("api_version_changed", endpoint=endpoint)
        fetched[endpoint] = rows

    collection_result = _reconstruct_collections(fetched["collections"], errors)
    report["collections"]["verified_paths"] = collection_result["verified_paths"]
    report["summary"]["verified_collection_descendants"] = len(
        collection_result["verified_paths"]
    )

    catalog_by_hash = {str(record["sha256"]): record for record in documents}
    identity = _identity_scan(
        fetched["attachments"],
        fetched["trash"],
        set(catalog_by_hash),
        errors,
    )
    report["summary"]["hash_tagged_attachments"] = identity[
        "hash_tagged_attachments"
    ]

    preserved_key_set = {
        str(record["existing_zotero_key"])
        for record in documents
        if record.get("existing_zotero_key") is not None
    }
    matched = 0
    verified = 0
    readable = 0
    sha_matches = 0
    preserved = 0
    copied = 0
    document_reports: list[dict[str, object]] = []
    active_by_digest = identity["active_by_digest"]
    trash_by_digest = identity["trash_by_digest"]
    for digest_value in sorted(catalog_by_hash):
        record = catalog_by_hash[digest_value]
        active_matches = active_by_digest.get(digest_value, [])
        trash_matches = trash_by_digest.get(digest_value, [])
        row_report: dict[str, object] = {
            "sha256": digest_value,
            "item_key": None,
            "verified": False,
        }
        if len(active_matches) != 1 or trash_matches:
            if len(active_matches) == 0:
                errors.add("missing_catalog_identity", identifier=digest_value)
            elif len(active_matches) > 1 or trash_matches:
                errors.add("duplicate_sha_identity", identifier=digest_value)
            document_reports.append(row_report)
            continue
        item_key, item = active_matches[0]
        matched += 1
        row_report["item_key"] = item_key
        is_verified, is_readable, is_hash_match = _validate_document(
            record,
            item,
            item_key,
            collection_result["course_keys"],
            preserved_key_set,
            errors,
        )
        readable += int(is_readable)
        sha_matches += int(is_hash_match)
        if is_verified:
            verified += 1
            row_report["verified"] = True
            if record.get("existing_zotero_key") is not None:
                preserved += 1
            else:
                copied += 1
        document_reports.append(row_report)

    index_count, index_report = _validate_index_note(
        fetched["index"],
        fetched["trash"],
        collection_result["index_key"],
        collection_result["course_keys"],
        identity["deleted_identifiers"],
        errors,
    )
    report["documents"] = document_reports
    report["index_note"] = index_report
    summary = report["summary"]
    summary["matched_catalog_documents"] = matched
    summary["verified_documents"] = verified
    summary["readable_stored_files"] = readable
    summary["sha256_matches"] = sha_matches
    summary["preserved_reused_keys"] = preserved
    summary["verified_copied_items"] = copied
    summary["index_notes"] = index_count
    summary["deleted_games_items"] = len(identity["deleted_identifiers"])
    summary["unexpected_games_items"] = len(identity["unexpected_identifiers"])
    report["errors"] = errors.rows()
    summary["errors"] = len(report["errors"])
    return report


def _load_catalog(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _enforce_canonical_cli_shape(report: dict[str, object]) -> None:
    summary = report["summary"]
    errors = report["errors"]
    if summary["catalog_documents"] != 313:
        errors.append({"code": "catalog_document_count_mismatch"})
    else:
        if summary["expected_reused_keys"] != 22:
            errors.append({"code": "catalog_reused_key_count_mismatch"})
        if summary["expected_copied_items"] != 291:
            errors.append({"code": "catalog_copied_item_count_mismatch"})
    report["errors"] = sorted(
        errors, key=lambda row: json.dumps(row, ensure_ascii=False, sort_keys=True)
    )
    summary["errors"] = len(report["errors"])


def _failure_report(code: str) -> dict[str, object]:
    report = _blank_report()
    report["errors"] = [{"code": code}]
    report["summary"]["errors"] = 1
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--zotero", default="http://127.0.0.1:23119")
    parser.add_argument("--page-size", type=int, default=100)
    args = parser.parse_args(argv)

    try:
        catalog = _load_catalog(args.catalog)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        report = _failure_report("invalid_catalog_file")
    else:
        try:
            report = verify_catalog(catalog, args.zotero, args.page_size)
            _enforce_canonical_cli_shape(report)
        except Exception:
            report = _failure_report("verification_failed")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report["summary"], sort_keys=True))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
