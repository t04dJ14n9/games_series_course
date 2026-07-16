#!/usr/bin/env python3
"""Build a validated, content-addressed catalog of GAMES course documents."""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import unquote, urlencode, urlparse
from urllib.request import Request, urlopen
import zipfile


DOCUMENT_SUFFIXES = {".pdf", ".pptx", ".docx"}
COURSE_RE = re.compile(r"^games(?P<number>\d{3})$", re.I)
ASSET_SOURCE_RE = re.compile(
    r"\]\((?P<path>assets/[^)\n]+)\)\s+—\s+"
    r"\[(?:original URL|source URL|upstream)\]\((?P<url>https?://[^)\n]+)\)",
    re.I,
)
MIME_TYPES = {
    ".pdf": "application/pdf",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_document(path: Path) -> tuple[bool, str | None]:
    suffix = path.suffix.casefold()
    if suffix == ".pdf":
        result = subprocess.run(
            ["pdfinfo", str(path)], capture_output=True, text=True, check=False
        )
        return (result.returncode == 0, result.stderr.strip() or None)

    required = {
        ".pptx": "ppt/presentation.xml",
        ".docx": "word/document.xml",
    }[suffix]
    try:
        with zipfile.ZipFile(path) as archive:
            bad = archive.testzip()
            names = set(archive.namelist())
        valid = bad is None and "[Content_Types].xml" in names and required in names
        return (valid, None if valid else f"missing or corrupt {required}")
    except zipfile.BadZipFile as error:
        return (False, str(error))


def canonical_score(relative_path: Path) -> tuple[int, int, int, str]:
    parts = tuple(part.casefold() for part in relative_path.parts)
    if "repositories" in parts:
        tier = 4
    elif "recovered" in parts:
        tier = 3
    elif "recovered-validation" in parts:
        tier = 2
    elif "assignments" in parts:
        tier = 1
    else:
        tier = 0
    normalized = unicodedata.normalize("NFC", relative_path.as_posix()).casefold()
    return (tier, len(parts), len(normalized.encode("utf-8")), normalized)


def _course_from_path(relative_path: Path) -> str:
    for part in relative_path.parts:
        match = COURSE_RE.fullmatch(part)
        if match:
            return f"GAMES{match.group('number')}"
    raise ValueError(f"document is not below a GAMES course directory: {relative_path}")


def _content_kind(relative_path: Path) -> str:
    parts = tuple(part.casefold() for part in relative_path.parts)
    stem = relative_path.stem.casefold()
    assignment_pattern = re.compile(
        r"(?:^|[-_\s])(?:assignment|final[-_\s]*project|hw|pa|lab)\s*\d*",
        re.I,
    )
    if "assignments" in parts or assignment_pattern.search(stem):
        return "assignment"
    if re.search(r"(?:supp|supplement)", stem, re.I):
        return "supplement"
    if "repositories" in parts:
        return "documentation"
    if "recovered-validation" in parts:
        return "paper"
    if re.search(r"(?:lecture|week)[-_\s]*\d+", stem, re.I):
        return "lecture"
    if re.match(r"(?:games\d{3}[-_\s]*)?\d{1,2}(?:\D|$)", stem, re.I):
        return "lecture"
    return "paper"


def _sequence(relative_path: Path) -> int | None:
    stem = unicodedata.normalize("NFKC", relative_path.stem)
    patterns = (
        r"(?:lecture|week|assignment|final\s*project|hw|pa|lab)[-_\s:]*(\d{1,3})",
        r"^games\d{3}[-_\s]+(?:lecture[-_\s]*)?(\d{1,3})(?:\D|$)",
        r"^(\d{1,3})(?:\D|$)",
    )
    for pattern in patterns:
        match = re.search(pattern, stem, re.I)
        if match:
            return int(match.group(1))
    return None


def _title(relative_path: Path, course: str) -> str:
    title = unicodedata.normalize("NFC", relative_path.stem)
    title = title.replace("：", ": ")
    title = re.sub(r"[_-]+", " ", title)
    title = re.sub(r"(?i)\bgames\s*(\d{3})\b", r"GAMES\1", title)
    title = re.sub(r"(?i)\blecture\s*(\d+)", r"Lecture \1", title)
    title = re.sub(r"(?i)\bweek\s*(\d+)", r"Week \1", title)
    title = re.sub(r"\s+", " ", title).strip()
    if not re.search(rf"(?i)\b{re.escape(course)}\b", title):
        title = f"{course} {title}"
    return title


def _normalized_relative_path(value: str) -> str:
    return unicodedata.normalize("NFC", value.replace("\\", "/"))


def _load_source_urls(root: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    course_root = root / "raw" / "games-courses"
    exact: dict[str, str] = {}
    prefixes: list[tuple[str, str]] = []
    if not course_root.is_dir():
        return exact, prefixes

    for manifest in sorted(course_root.glob("*.md")):
        try:
            text = manifest.read_text(encoding="utf-8")
        except OSError:
            continue
        for match in ASSET_SOURCE_RE.finditer(text):
            relative = _normalized_relative_path(
                f"raw/games-courses/{unquote(match.group('path'))}"
            )
            url = match.group("url")
            if relative.endswith("/"):
                prefixes.append((relative, url))
            else:
                exact[relative] = url

    records_path = course_root / "metadata" / "assignment-source-records.json"
    try:
        payload = json.loads(records_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        payload = {}
    records = payload.get("records", []) if isinstance(payload, dict) else []
    if isinstance(records, list):
        for record in records:
            if not isinstance(record, dict):
                continue
            path = record.get("expected_path")
            url = record.get("source_url")
            if not isinstance(path, str) or not isinstance(url, str):
                continue
            path = _normalized_relative_path(path)
            if record.get("kind") == "directory":
                prefixes.append((path.rstrip("/") + "/", url))
            else:
                exact[path] = url

    prefixes.sort(key=lambda pair: (-len(pair[0]), pair[0], pair[1]))
    return exact, prefixes


def _source_url(
    relative_paths: list[str],
    exact: dict[str, str],
    prefixes: list[tuple[str, str]],
) -> str | None:
    for relative_path in relative_paths:
        normalized = _normalized_relative_path(relative_path)
        if normalized in exact:
            return exact[normalized]
    for relative_path in relative_paths:
        normalized = _normalized_relative_path(relative_path)
        for prefix, url in prefixes:
            if normalized.startswith(prefix):
                return url
    return None


def _request_json(url: str) -> tuple[object, dict[str, str]]:
    request = Request(
        url,
        headers={"Accept": "application/json", "Zotero-API-Version": "3"},
    )
    with urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
        headers = {name.casefold(): value for name, value in response.headers.items()}
    return payload, headers


def _zotero_page(
    base_url: str, route: str, parameters: dict[str, object] | None = None
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    start = 0
    limit = 100
    while True:
        query_parameters = dict(parameters or {})
        query_parameters.update({"limit": limit, "start": start})
        query = urlencode(query_parameters)
        url = f"{base_url.rstrip('/')}/api/users/0/{route}?{query}"
        payload, _headers = _request_json(url)
        if not isinstance(payload, list):
            raise RuntimeError(f"Zotero {route} endpoint did not return a list")
        page = [item for item in payload if isinstance(item, dict)]
        rows.extend(page)
        if len(page) < limit:
            break
        start += len(page)
    return rows


def _zotero_attachments(base_url: str) -> list[dict[str, object]]:
    collections = _zotero_page(base_url, "collections")
    matches = []
    for collection in collections:
        data = collection.get("data")
        if not isinstance(data, dict) or data.get("name") != "Graphics & Games":
            continue
        key = collection.get("key") or data.get("key")
        if isinstance(key, str):
            matches.append(key)
    if len(matches) != 1:
        raise RuntimeError(
            "expected a unique Graphics & Games collection, "
            f"found {len(matches)}"
        )
    return _zotero_page(
        base_url,
        f"collections/{matches[0]}/items",
        {"itemType": "attachment"},
    )


def _path_from_file_url(url: str) -> Path | None:
    parsed = urlparse(url)
    if parsed.scheme.casefold() != "file":
        return None
    path = unquote(parsed.path)
    if parsed.netloc and parsed.netloc not in {"", "localhost"}:
        path = f"//{parsed.netloc}{path}"
    return Path(path)


def _augment_zotero_matches(
    documents: list[dict[str, object]], base_url: str
) -> dict[str, object]:
    by_size: set[int] = {int(row["size_bytes"]) for row in documents}
    expected_names: dict[str, set[str]] = defaultdict(set)
    for row in documents:
        digest = str(row["sha256"])
        paths = [str(row["relative_path"]), *map(str, row["alternate_paths"])]
        for relative_path in paths:
            expected_names[Path(relative_path).name.casefold()].add(digest)

    exact_items: dict[str, list[str]] = defaultdict(list)
    mismatches: list[dict[str, str]] = []
    catalog_hashes = {str(row["sha256"]) for row in documents}
    for item in _zotero_attachments(base_url):
        data = item.get("data")
        links = item.get("links")
        if not isinstance(data, dict) or not isinstance(links, dict):
            continue
        if data.get("linkMode") != "imported_file":
            continue
        enclosure = links.get("enclosure")
        if not isinstance(enclosure, dict):
            continue
        href = enclosure.get("href")
        if not isinstance(href, str):
            continue
        path = _path_from_file_url(href)
        if path is None or not path.is_file():
            continue
        filename = data.get("filename") or enclosure.get("title") or path.name
        if not isinstance(filename, str):
            filename = path.name
        expected_for_name = expected_names.get(Path(filename).name.casefold(), set())
        length = enclosure.get("length")
        if length not in by_size and not expected_for_name:
            continue
        digest = sha256_file(path)
        key = item.get("key") or data.get("key")
        if digest in catalog_hashes and isinstance(key, str):
            exact_items[digest].append(key)
        if expected_for_name and digest not in expected_for_name:
            mismatches.append({"item_key": str(key or ""), "filename": filename})

    ambiguous: list[dict[str, object]] = []
    existing_matches = 0
    for row in documents:
        keys = sorted(set(exact_items.get(str(row["sha256"]), [])))
        if len(keys) == 1:
            row["existing_zotero_key"] = keys[0]
            existing_matches += 1
        elif len(keys) > 1:
            ambiguous.append({"sha256": row["sha256"], "item_keys": keys})

    return {
        "existing_zotero_matches": existing_matches,
        "new_imports": len(documents) - existing_matches,
        "mismatches": sorted(
            mismatches, key=lambda row: (row["filename"].casefold(), row["item_key"])
        ),
        "ambiguous_matches": ambiguous,
    }


def build_catalog(root: Path, zotero_base_url: str | None = None) -> dict[str, object]:
    root = root.resolve()
    assets = root / "raw" / "games-courses" / "assets"
    if not assets.is_dir():
        raise FileNotFoundError(f"missing GAMES asset directory: {assets}")

    candidates = sorted(
        (
            path
            for path in assets.rglob("*")
            if path.is_file() and path.suffix.casefold() in DOCUMENT_SUFFIXES
        ),
        key=lambda path: unicodedata.normalize(
            "NFC", path.relative_to(root).as_posix()
        ).casefold(),
    )
    invalid_documents: list[dict[str, object]] = []
    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for path in candidates:
        relative_path = path.relative_to(root)
        valid, error = validate_document(path)
        if not valid:
            invalid_documents.append(
                {
                    "relative_path": relative_path.as_posix(),
                    "course": _course_from_path(relative_path),
                    "mime_type": MIME_TYPES[path.suffix.casefold()],
                    "size_bytes": path.stat().st_size,
                    "error": error,
                }
            )
            continue
        digest = sha256_file(path)
        groups[digest].append(
            {
                "path": path,
                "relative_path": relative_path,
                "size_bytes": path.stat().st_size,
            }
        )

    exact_urls, prefix_urls = _load_source_urls(root)
    documents: list[dict[str, object]] = []
    for digest, group in groups.items():
        canonical = min(
            group,
            key=lambda row: canonical_score(row["relative_path"]),
        )
        alternatives = sorted(
            (row for row in group if row is not canonical),
            key=lambda row: canonical_score(row["relative_path"]),
        )
        relative_path = canonical["relative_path"]
        alternate_paths = [row["relative_path"].as_posix() for row in alternatives]
        course = _course_from_path(relative_path)
        source_paths = [relative_path.as_posix(), *alternate_paths]
        documents.append(
            {
                "sha256": digest,
                "relative_path": relative_path.as_posix(),
                "alternate_paths": alternate_paths,
                "course": course,
                "content_kind": _content_kind(relative_path),
                "sequence": _sequence(relative_path),
                "title": _title(relative_path, course),
                "mime_type": MIME_TYPES[relative_path.suffix.casefold()],
                "size_bytes": canonical["size_bytes"],
                "source_url": _source_url(
                    source_paths,
                    exact_urls,
                    prefix_urls,
                ),
                "existing_zotero_key": None,
            }
        )

    documents.sort(
        key=lambda row: (
            str(row["course"]),
            row["sequence"] is None,
            row["sequence"] if row["sequence"] is not None else 0,
            str(row["title"]).casefold(),
            str(row["relative_path"]).casefold(),
        )
    )
    invalid_documents.sort(key=lambda row: str(row["relative_path"]).casefold())
    summary = {
        "candidate_paths": len(candidates),
        "valid_paths": sum(len(group) for group in groups.values()),
        "invalid_paths": len(invalid_documents),
        "duplicate_groups": sum(len(group) > 1 for group in groups.values()),
        "redundant_copies": sum(len(group) - 1 for group in groups.values()),
        "unique_documents": len(documents),
    }
    catalog: dict[str, object] = {
        "schema_version": 1,
        "summary": summary,
        "documents": documents,
        "invalid_documents": invalid_documents,
    }
    if zotero_base_url is not None:
        catalog["zotero"] = _augment_zotero_matches(documents, zotero_base_url)
    return catalog


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--zotero", help="read-only Zotero local API base URL")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    catalog = build_catalog(args.root, args.zotero)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = catalog["summary"]
    fields = [f"{name}={value}" for name, value in summary.items()]
    zotero = catalog.get("zotero")
    if isinstance(zotero, dict):
        fields.extend(
            (
                f"existing_zotero_matches={zotero['existing_zotero_matches']}",
                f"new_imports={zotero['new_imports']}",
                f"mismatches={len(zotero['mismatches'])}",
                f"ambiguous_matches={len(zotero['ambiguous_matches'])}",
            )
        )
    print(" ".join(fields))
    if isinstance(zotero, dict) and (
        zotero["mismatches"] or zotero["ambiguous_matches"]
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
