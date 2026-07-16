"""Adversarial fixture tests for the read-only GAMES Zotero verifier."""

from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.parse import parse_qs, urlsplit


MODULE_PATH = Path(__file__).with_name("verify_games_zotero.py")
SPEC = importlib.util.spec_from_file_location("verify_games_zotero", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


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
ROOT_KEY = "ROOTKEY1"
CURRICULUM_KEY = "CURRKEY1"
INDEX_KEY = "INDEXKEY"
INDEX_TAG = "GAMES Series Study Index"
SHA_PREFIX = "games-sha256:"
PDF_MIME = "application/pdf"
PPTX_MIME = (
    "application/vnd.openxmlformats-officedocument.presentationml.presentation"
)


def digest(payload: bytes) -> str:
    return sha256(payload).hexdigest()


def tags(*values: str) -> list[dict[str, str]]:
    return [{"tag": value} for value in values]


def course_key(course: str) -> str:
    return f"C{course[5:]}"


def collection(key: str, name: str, parent: str | bool) -> dict[str, object]:
    return {
        "key": key,
        "data": {
            "key": key,
            "name": name,
            "parentCollection": parent,
        },
    }


def expected_index_html() -> str:
    rows = "".join(f"<li>{course}</li>" for course in COURSES)
    return (
        "<h1>GAMES Series Curriculum</h1>"
        "<p>Offline lecture notes, assignments, papers, and course "
        "documentation.</p>"
        f"<ul>{rows}</ul>"
    )


def make_record(
    payload: bytes,
    *,
    course: str,
    title: str,
    content_kind: str,
    mime_type: str,
    source_url: str | None,
    existing_key: str | None,
) -> dict[str, object]:
    value = digest(payload)
    suffix = ".pptx" if mime_type == PPTX_MIME else ".pdf"
    return {
        "sha256": value,
        "relative_path": f"raw/games-courses/assets/{course.lower()}/{value}{suffix}",
        "alternate_paths": [],
        "course": course,
        "content_kind": content_kind,
        "sequence": 1,
        "title": title,
        "mime_type": mime_type,
        "size_bytes": len(payload),
        "source_url": source_url,
        "existing_zotero_key": existing_key,
    }


def make_attachment(
    record: dict[str, object],
    key: str,
    stored_file: Path,
) -> dict[str, object]:
    marker = f"{SHA_PREFIX}{record['sha256']}"
    return {
        "key": key,
        "data": {
            "key": key,
            "itemType": "attachment",
            "parentItem": False,
            "linkMode": "imported_file",
            "contentType": record["mime_type"],
            "title": record["title"],
            "url": record["source_url"],
            "tags": tags(
                "GAMES Series",
                str(record["course"]),
                str(record["content_kind"]),
                marker,
                "unrelated preserved tag",
            ),
            "collections": [course_key(str(record["course"])), "UNRELATED"],
        },
        "links": {
            "enclosure": {
                "href": stored_file.absolute().as_uri(),
                "length": 1,
            }
        },
    }


def make_note(key: str = "NOTEKEY1") -> dict[str, object]:
    return {
        "key": key,
        "data": {
            "key": key,
            "itemType": "note",
            "parentItem": False,
            "tags": tags("GAMES Series", INDEX_TAG),
            "collections": [INDEX_KEY, "UNRELATED"],
            "note": expected_index_html(),
        },
        "links": {},
    }


def clean_fixture(root: Path) -> dict[str, object]:
    first_payload = b"preserved GAMES101 lecture bytes\n"
    second_payload = b"new GAMES102 presentation bytes\n"
    first = make_record(
        first_payload,
        course="GAMES101",
        title="GAMES101 Lecture 1",
        content_kind="lecture",
        mime_type=PDF_MIME,
        source_url="https://example.invalid/games101/lecture-1.pdf",
        existing_key="OLDKEY01",
    )
    second = make_record(
        second_payload,
        course="GAMES102",
        title="GAMES102 Assignment 1",
        content_kind="assignment",
        mime_type=PPTX_MIME,
        source_url=None,
        existing_key=None,
    )

    stored = root / "Zotero storage" / "课程 material"
    first_file = stored / "lecture one ü.pdf"
    second_file = stored / "deck two.pptx"
    first_file.parent.mkdir(parents=True)
    first_file.write_bytes(first_payload)
    second_file.write_bytes(second_payload)

    collections = [
        collection(ROOT_KEY, "Graphics & Games", False),
        collection(CURRICULUM_KEY, "GAMES Series Curriculum", ROOT_KEY),
        collection(INDEX_KEY, "00 - Study Plan and Index", CURRICULUM_KEY),
        *(
            collection(course_key(course), course, CURRICULUM_KEY)
            for course in COURSES
        ),
        collection("UNRELATED", "Unrelated Reading", False),
    ]
    attachments = [
        make_attachment(first, "OLDKEY01", first_file),
        make_attachment(second, "NEWKEY01", second_file),
        {
            "key": "UNRELATED1",
            "data": {
                "key": "UNRELATED1",
                "itemType": "attachment",
                "tags": tags("unrelated"),
                "collections": ["UNRELATED"],
            },
            "links": {},
        },
    ]
    trash = [
        {
            "key": f"TRASH{i}",
            "data": {
                "key": f"TRASH{i}",
                "itemType": "note",
                "deleted": True,
                "tags": tags("unrelated"),
            },
            "links": {},
        }
        for i in range(3)
    ]
    return {
        "catalog": {
            "schema_version": 1,
            "summary": {"unique_documents": 2},
            "documents": [first, second],
        },
        "responses": {
            "collections": collections,
            "attachments": attachments,
            "index": [make_note()],
            "trash": trash,
        },
        "files": {first["sha256"]: first_file, second["sha256"]: second_file},
    }


def find_attachment(fixture: dict[str, object], digest_value: str) -> dict[str, object]:
    marker = f"{SHA_PREFIX}{digest_value}"
    for item in fixture["responses"]["attachments"]:
        raw_tags = item.get("data", {}).get("tags", [])
        if any(entry.get("tag") == marker for entry in raw_tags):
            return item
    raise AssertionError(f"fixture attachment not found for {digest_value}")


@contextmanager
def serve_api(
    responses: dict[str, object],
    settings: dict[str, dict[str, object]] | None = None,
):
    requests: list[dict[str, object]] = []
    settings = settings or {}

    def response_for(path: str, request_headers: dict[str, str]):
        parsed = urlsplit(path)
        query = parse_qs(parsed.query)
        if parsed.path == "/api/users/0/collections":
            endpoint = "collections"
        elif parsed.path == "/api/users/0/items/trash":
            endpoint = "trash"
        elif parsed.path == "/api/users/0/items" and query.get("itemType") == [
            "attachment"
        ]:
            endpoint = "attachments"
        elif parsed.path == "/api/users/0/items" and query.get("tag") == [
            INDEX_TAG
        ]:
            endpoint = "index"
        else:
            raise AssertionError(f"unexpected fixture route: {parsed.path}")

        start = int(query.get("start", ["0"])[0])
        limit = int(query.get("limit", ["100"])[0])
        endpoint_settings = settings.get(endpoint, {})
        source = responses[endpoint]
        payload_by_start = endpoint_settings.get("payload_by_start", {})
        if start in payload_by_start:
            payload = payload_by_start[start]
        elif isinstance(source, list):
            payload = source[start : start + limit]
        else:
            payload = source

        total_by_start = endpoint_settings.get("total_by_start", {})
        default_total = len(source) if isinstance(source, list) else 0
        total = total_by_start.get(start, endpoint_settings.get("total", default_total))
        version_by_start = endpoint_settings.get("version_by_start", {})
        version = version_by_start.get(start, endpoint_settings.get("version", "900"))
        normalized_headers = {key.casefold(): value for key, value in request_headers.items()}
        requests.append(
            {
                "endpoint": endpoint,
                "start": start,
                "limit": limit,
                "accept": normalized_headers.get("accept"),
                "api_version": normalized_headers.get("zotero-api-version"),
            }
        )

        response_headers = {"Content-Type": "application/json"}
        if not endpoint_settings.get("omit_total"):
            response_headers["Total-Results"] = str(total)
        if not endpoint_settings.get("omit_version"):
            response_headers["Last-Modified-Version"] = str(version)
        return json.dumps(payload).encode("utf-8"), response_headers

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            try:
                body, response_headers = response_for(
                    self.path, dict(self.headers.items())
                )
            except AssertionError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            for name, value in response_headers.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format, *_args):
            pass

    try:
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    except PermissionError:
        class InProcessResponse:
            def __init__(self, body: bytes, headers: dict[str, str]):
                self._body = body
                self.headers = headers

            def read(self):
                return self._body

            def __enter__(self):
                return self

            def __exit__(self, _exc_type, _exc, _traceback):
                return False

        original_urlopen = MODULE.urlopen

        def in_process_urlopen(request, timeout):
            del timeout
            body, headers = response_for(
                request.full_url, dict(request.header_items())
            )
            return InProcessResponse(body, headers)

        MODULE.urlopen = in_process_urlopen
        try:
            yield "http://fixture.invalid", requests
        finally:
            MODULE.urlopen = original_urlopen
        return

    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def run_fixture(mutator=None, *, page_size: int = 100, settings=None):
    with tempfile.TemporaryDirectory() as directory:
        fixture = clean_fixture(Path(directory))
        if mutator is not None:
            mutator(fixture)
        with serve_api(fixture["responses"], settings) as (base_url, requests):
            report = MODULE.verify_catalog(
                fixture["catalog"], base_url, page_size=page_size
            )
        return report, requests


def error_codes(report: dict[str, object]) -> list[str]:
    return [error["code"] for error in report["errors"]]


class VerifierTests(unittest.TestCase):
    maxDiff = None

    def test_clean_fixture_has_exact_success_summary_and_excludes_unrelated_rows(self):
        report, _requests = run_fixture()

        self.assertEqual(report["errors"], [])
        self.assertEqual(
            report["summary"],
            {
                "catalog_documents": 2,
                "expected_collection_descendants": 18,
                "verified_collection_descendants": 18,
                "hash_tagged_attachments": 2,
                "matched_catalog_documents": 2,
                "verified_documents": 2,
                "readable_stored_files": 2,
                "sha256_matches": 2,
                "expected_reused_keys": 1,
                "preserved_reused_keys": 1,
                "expected_copied_items": 1,
                "verified_copied_items": 1,
                "index_notes": 1,
                "deleted_games_items": 0,
                "unexpected_games_items": 0,
                "errors": 0,
            },
        )
        self.assertEqual(len(report["documents"]), 2)
        self.assertTrue(all(row["verified"] for row in report["documents"]))

    def test_pagination_uses_actual_page_lengths_api_headers_and_all_endpoints(self):
        report, requests = run_fixture(page_size=2)
        self.assertEqual(report["errors"], [])
        starts = {
            endpoint: [
                request["start"]
                for request in requests
                if request["endpoint"] == endpoint
            ]
            for endpoint in ("collections", "attachments", "index", "trash")
        }
        self.assertEqual(starts["collections"], list(range(0, 20, 2)))
        self.assertEqual(starts["attachments"], [0, 2])
        self.assertEqual(starts["index"], [0])
        self.assertEqual(starts["trash"], [0, 2])
        self.assertTrue(all(row["limit"] == 2 for row in requests))
        self.assertTrue(all(row["accept"] == "application/json" for row in requests))
        self.assertTrue(all(row["api_version"] == "3" for row in requests))

    def test_pagination_rejects_malformed_or_inconsistent_responses(self):
        cases = {
            "non_list": (
                {"attachments": {"payload_by_start": {0: {"bad": True}}}},
                "api_invalid_payload",
            ),
            "missing_total": (
                {"attachments": {"omit_total": True}},
                "api_missing_total",
            ),
            "invalid_total": (
                {"attachments": {"total": "not-an-int"}},
                "api_invalid_total",
            ),
            "changing_total": (
                {"attachments": {"total_by_start": {0: 3, 2: 4}}},
                "api_total_changed",
            ),
            "missing_version": (
                {"attachments": {"omit_version": True}},
                "api_missing_version",
            ),
            "changing_version": (
                {
                    "attachments": {
                        "version_by_start": {0: "900", 2: "901"}
                    }
                },
                "api_version_changed",
            ),
            "no_progress": (
                {"attachments": {"total": 4}},
                "api_no_progress",
            ),
        }
        for label, (settings, code) in cases.items():
            with self.subTest(label=label):
                report, _ = run_fixture(page_size=2, settings=settings)
                self.assertIn(code, error_codes(report))

    def test_catalog_is_validated_before_any_api_read(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = clean_fixture(Path(directory))
            fixture["catalog"]["schema_version"] = 2
            report = MODULE.verify_catalog(
                fixture["catalog"], "http://127.0.0.1:1", page_size=2
            )
        self.assertIn("invalid_catalog_schema", error_codes(report))

    def test_catalog_rejects_duplicate_hashes_keys_and_unknown_courses(self):
        def mutate(fixture):
            first, second = fixture["catalog"]["documents"]
            second["sha256"] = first["sha256"]
            second["existing_zotero_key"] = first["existing_zotero_key"]
            second["course"] = "GAMES999"

        with tempfile.TemporaryDirectory() as directory:
            fixture = clean_fixture(Path(directory))
            mutate(fixture)
            report = MODULE.verify_catalog(
                fixture["catalog"], "http://127.0.0.1:1"
            )
        self.assertIn("duplicate_catalog_sha", error_codes(report))
        self.assertIn("duplicate_existing_key", error_codes(report))
        self.assertIn("unknown_catalog_course", error_codes(report))

    def test_catalog_summary_count_must_match_document_list(self):
        def mutate(fixture):
            fixture["catalog"]["summary"]["unique_documents"] = 1

        report, _ = run_fixture(mutate)
        self.assertIn("catalog_summary_count_mismatch", error_codes(report))

    def test_real_sized_catalog_requires_canonical_course_mime_and_key_counts(self):
        documents = []
        for index in range(313):
            payload = f"document-{index}".encode()
            row = make_record(
                payload,
                course="GAMES101",
                title=f"GAMES101 Lecture {index + 1}",
                content_kind="lecture",
                mime_type=PDF_MIME,
                source_url=None,
                existing_key=None,
            )
            documents.append(row)
        catalog = {
            "schema_version": 1,
            "summary": {"unique_documents": 313},
            "documents": documents,
        }
        report = MODULE.verify_catalog(catalog, "http://127.0.0.1:1")
        codes = error_codes(report)
        self.assertIn("catalog_course_counts_mismatch", codes)
        self.assertIn("catalog_mime_counts_mismatch", codes)
        self.assertIn("catalog_reused_key_count_mismatch", codes)

    def test_missing_and_duplicate_required_collection_paths_are_rejected(self):
        cases = []

        def missing_root(fixture):
            fixture["responses"]["collections"] = [
                row
                for row in fixture["responses"]["collections"]
                if row["key"] != ROOT_KEY
            ]

        cases.append(("missing root", missing_root, "missing_graphics_games_root"))

        def duplicate_root(fixture):
            fixture["responses"]["collections"].append(
                collection("ROOTKEY2", "Graphics & Games", False)
            )

        cases.append(("duplicate root", duplicate_root, "duplicate_graphics_games_root"))

        for key, label in (
            (CURRICULUM_KEY, "curriculum"),
            (INDEX_KEY, "index"),
            (course_key("GAMES101"), "course"),
        ):
            def remove(fixture, target=key):
                fixture["responses"]["collections"] = [
                    row
                    for row in fixture["responses"]["collections"]
                    if row["key"] != target
                ]

            cases.append((f"missing {label}", remove, "missing_collection_path"))

            def duplicate(fixture, target=key):
                original = next(
                    row
                    for row in fixture["responses"]["collections"]
                    if row["key"] == target
                )
                clone = deepcopy(original)
                clone["key"] = f"DUP{target}"
                clone["data"]["key"] = clone["key"]
                fixture["responses"]["collections"].append(clone)

            cases.append((f"duplicate {label}", duplicate, "duplicate_collection_path"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_collection_graph_rejects_missing_parent_cycle_duplicate_key_and_deleted(self):
        def missing_parent(fixture):
            row = next(
                row
                for row in fixture["responses"]["collections"]
                if row["key"] == course_key("GAMES101")
            )
            row["data"]["parentCollection"] = "MISSING"

        def cycle(fixture):
            row = next(
                row
                for row in fixture["responses"]["collections"]
                if row["key"] == CURRICULUM_KEY
            )
            row["data"]["parentCollection"] = course_key("GAMES101")

        def duplicate_key(fixture):
            fixture["responses"]["collections"].append(
                collection(INDEX_KEY, "Other Name", False)
            )

        def deleted(fixture):
            row = next(
                row
                for row in fixture["responses"]["collections"]
                if row["key"] == INDEX_KEY
            )
            row["data"]["deleted"] = True

        for label, mutator, code in (
            ("missing parent", missing_parent, "missing_collection_parent"),
            ("cycle", cycle, "collection_cycle"),
            ("duplicate key", duplicate_key, "duplicate_collection_key"),
            ("deleted", deleted, "deleted_collection"),
        ):
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_extra_descendant_inside_owned_tree_is_rejected_but_unrelated_roots_are_ignored(self):
        def mutate(fixture):
            fixture["responses"]["collections"].append(
                collection("EXTRA001", "Surprise", CURRICULUM_KEY)
            )

        report, _ = run_fixture(mutate)
        self.assertIn("unexpected_collection_descendant", error_codes(report))
        self.assertEqual(report["summary"]["verified_collection_descendants"], 18)

    def test_repeated_multiple_duplicate_malformed_and_unknown_hash_identities_fail(self):
        cases = []

        def repeated(fixture):
            item = fixture["responses"]["attachments"][0]
            marker = next(
                tag for tag in item["data"]["tags"] if tag["tag"].startswith(SHA_PREFIX)
            )
            item["data"]["tags"].append(deepcopy(marker))

        cases.append(("repeated", repeated, "repeated_sha_tag"))

        def multiple(fixture):
            item = fixture["responses"]["attachments"][0]
            item["data"]["tags"].append({"tag": SHA_PREFIX + "f" * 64})

        cases.append(("multiple", multiple, "multiple_sha_tags"))

        def duplicate_identity(fixture):
            clone = deepcopy(fixture["responses"]["attachments"][0])
            clone["key"] = "DUPIDENT"
            clone["data"]["key"] = "DUPIDENT"
            fixture["responses"]["attachments"].append(clone)

        cases.append(("duplicate identity", duplicate_identity, "duplicate_sha_identity"))

        def malformed(fixture):
            item = fixture["responses"]["attachments"][0]
            marker = next(
                tag for tag in item["data"]["tags"] if tag["tag"].startswith(SHA_PREFIX)
            )
            marker["tag"] = SHA_PREFIX + "ABC"

        cases.append(("malformed", malformed, "malformed_sha_tag"))

        def unknown(fixture):
            clone = deepcopy(fixture["responses"]["attachments"][2])
            clone["key"] = "UNKNOWN1"
            clone["data"]["key"] = "UNKNOWN1"
            clone["data"]["tags"] = tags(SHA_PREFIX + "f" * 64)
            fixture["responses"]["attachments"].append(clone)

        cases.append(("unknown", unknown, "unknown_sha_identity"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_repeated_attachment_api_key_is_rejected(self):
        def mutate(fixture):
            fixture["responses"]["attachments"].append(
                deepcopy(fixture["responses"]["attachments"][0])
            )

        report, _ = run_fixture(mutate)
        self.assertIn("duplicate_item_key", error_codes(report))

    def test_matching_identity_in_trash_or_deleted_active_item_is_rejected(self):
        def trash_only(fixture):
            item = fixture["responses"]["attachments"].pop(0)
            item["data"]["deleted"] = True
            fixture["responses"]["trash"].append(item)

        report, _ = run_fixture(trash_only)
        self.assertIn("deleted_item", error_codes(report))
        self.assertIn("missing_catalog_identity", error_codes(report))
        self.assertEqual(report["summary"]["deleted_games_items"], 1)

        def deleted_active(fixture):
            fixture["responses"]["attachments"][0]["data"]["deleted"] = True

        report, _ = run_fixture(deleted_active)
        self.assertIn("deleted_item", error_codes(report))

    def test_wrong_link_modes_types_and_child_attachments_are_rejected(self):
        cases = []
        for mode in ("linked_file", "imported_url"):
            def set_mode(fixture, value=mode):
                fixture["responses"]["attachments"][0]["data"]["linkMode"] = value

            cases.append((mode, set_mode, "wrong_link_mode"))

        def wrong_type(fixture):
            fixture["responses"]["attachments"][0]["data"]["itemType"] = "note"

        cases.append(("wrong type", wrong_type, "wrong_item_type"))

        def parent_item(fixture):
            fixture["responses"]["attachments"][0]["data"]["parentItem"] = "PARENT1"

        cases.append(("parentItem", parent_item, "child_attachment"))

        def up_link(fixture):
            fixture["responses"]["attachments"][0]["links"]["up"] = {
                "href": "http://example.invalid/up"
            }

        cases.append(("links.up", up_link, "child_attachment"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_required_metadata_is_compared_exactly(self):
        def mutate_field(field, value):
            def mutate(fixture):
                fixture["responses"]["attachments"][0]["data"][field] = value

            return mutate

        cases = (
            ("title", mutate_field("title", "Wrong"), "wrong_title"),
            (
                "url",
                mutate_field("url", "https://example.invalid/wrong"),
                "wrong_source_url",
            ),
            ("mime", mutate_field("contentType", "text/plain"), "wrong_mime_type"),
        )
        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_required_series_course_kind_and_hash_tags_are_enforced(self):
        cases = []
        for tag_value, code in (
            ("GAMES Series", "missing_series_tag"),
            ("GAMES101", "missing_course_tag"),
            ("lecture", "missing_content_kind_tag"),
        ):
            def remove_tag(fixture, value=tag_value):
                item = fixture["responses"]["attachments"][0]
                item["data"]["tags"] = [
                    entry for entry in item["data"]["tags"] if entry["tag"] != value
                ]

            cases.append((tag_value, remove_tag, code))

        def remove_hash(fixture):
            item = fixture["responses"]["attachments"][0]
            item["data"]["tags"] = [
                entry
                for entry in item["data"]["tags"]
                if not entry["tag"].startswith(SHA_PREFIX)
            ]

        cases.append(("hash", remove_hash, "missing_catalog_identity"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_wrong_or_conflicting_course_tags_and_collections_are_rejected(self):
        def missing_collection(fixture):
            fixture["responses"]["attachments"][0]["data"]["collections"] = [
                "UNRELATED"
            ]

        def two_collections(fixture):
            fixture["responses"]["attachments"][0]["data"]["collections"].append(
                course_key("GAMES102")
            )

        def conflicting_tag(fixture):
            fixture["responses"]["attachments"][0]["data"]["tags"].append(
                {"tag": "GAMES102"}
            )

        for label, mutator, code in (
            ("missing course collection", missing_collection, "wrong_course_collection"),
            ("two course collections", two_collections, "conflicting_course_collection"),
            ("conflicting course tag", conflicting_tag, "conflicting_course_tag"),
        ):
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_enclosure_and_file_failures_are_safe_and_do_not_leak_host_paths(self):
        cases = []

        def missing_enclosure(fixture):
            fixture["responses"]["attachments"][0]["links"].pop("enclosure")

        cases.append(("missing enclosure", missing_enclosure, "missing_enclosure"))

        def non_file(fixture):
            fixture["responses"]["attachments"][0]["links"]["enclosure"][
                "href"
            ] = "https://example.invalid/file.pdf"

        cases.append(("non file", non_file, "unsafe_file_url"))

        def remote(fixture):
            fixture["responses"]["attachments"][0]["links"]["enclosure"][
                "href"
            ] = "file://server.example/private/file.pdf"

        cases.append(("remote", remote, "unsafe_file_url"))

        def missing_file(fixture):
            path = fixture["files"][fixture["catalog"]["documents"][0]["sha256"]]
            path.unlink()

        cases.append(("missing file", missing_file, "missing_file"))

        def unreadable(fixture):
            item = fixture["responses"]["attachments"][0]
            item["links"]["enclosure"]["href"] = Path(
                fixture["files"][fixture["catalog"]["documents"][0]["sha256"]]
            ).parent.as_uri()

        cases.append(("unreadable", unreadable, "unreadable_file"))

        def mismatch(fixture):
            path = fixture["files"][fixture["catalog"]["documents"][0]["sha256"]]
            path.write_bytes(b"tampered bytes with a different digest")

        cases.append(("hash mismatch", mismatch, "file_sha256_mismatch"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                with tempfile.TemporaryDirectory() as directory:
                    fixture = clean_fixture(Path(directory))
                    mutator(fixture)
                    with serve_api(fixture["responses"]) as (base_url, _):
                        report = MODULE.verify_catalog(fixture["catalog"], base_url)
                    serialized = json.dumps(report, sort_keys=True)
                    self.assertIn(code, error_codes(report))
                    self.assertNotIn(directory, serialized)

    def test_safe_file_url_decoding_accepts_localhost_unicode_and_spaces(self):
        variants = ("uri", "localhost")
        for variant in variants:
            def mutate(fixture, value=variant):
                item = fixture["responses"]["attachments"][0]
                uri = fixture["files"][fixture["catalog"]["documents"][0]["sha256"]].as_uri()
                if value == "localhost":
                    uri = uri.replace("file:///", "file://localhost/", 1)
                item["links"]["enclosure"]["href"] = uri

            with self.subTest(variant=variant):
                report, _ = run_fixture(mutate)
                self.assertEqual(report["errors"], [])

    def test_safe_file_url_decoding_rejects_nul_query_fragment_authority_and_relative(self):
        unsafe = (
            "file:///tmp/name%00.pdf",
            "file:///tmp/name.pdf?download=1",
            "file:///tmp/name.pdf#fragment",
            "file://user@localhost/tmp/name.pdf",
            "file://localhost:99/tmp/name.pdf",
            "file:relative/name.pdf",
        )
        for href in unsafe:
            def mutate(fixture, value=href):
                fixture["responses"]["attachments"][0]["links"]["enclosure"][
                    "href"
                ] = value

            with self.subTest(href=href):
                report, _ = run_fixture(mutate)
                self.assertIn("unsafe_file_url", error_codes(report))

    def test_existing_key_changes_and_new_key_collision_are_rejected(self):
        def changed_existing(fixture):
            item = fixture["responses"]["attachments"][0]
            item["key"] = "CHANGED1"
            item["data"]["key"] = "CHANGED1"

        report, _ = run_fixture(changed_existing)
        self.assertIn("existing_key_changed", error_codes(report))

        def colliding_new(fixture):
            item = fixture["responses"]["attachments"][1]
            item["key"] = "OLDKEY01"
            item["data"]["key"] = "OLDKEY01"
            fixture["responses"]["attachments"][0]["key"] = "CHANGED1"
            fixture["responses"]["attachments"][0]["data"]["key"] = "CHANGED1"

        report, _ = run_fixture(colliding_new)
        self.assertIn("copied_key_collides_preserved", error_codes(report))

    def test_unknown_extra_marker_and_non_attachment_marker_owner_are_unexpected(self):
        def extra(fixture):
            item = deepcopy(fixture["responses"]["attachments"][2])
            item["key"] = "EXTRAKEY"
            item["data"]["key"] = "EXTRAKEY"
            item["data"]["itemType"] = "note"
            item["data"]["tags"] = tags(SHA_PREFIX + "e" * 64)
            fixture["responses"]["attachments"].append(item)

        report, _ = run_fixture(extra)
        self.assertIn("unknown_sha_identity", error_codes(report))
        self.assertIn("wrong_item_type", error_codes(report))
        self.assertEqual(report["summary"]["unexpected_games_items"], 1)

    def test_study_index_note_missing_duplicate_deleted_child_wrong_type_and_placement(self):
        cases = []

        def missing(fixture):
            fixture["responses"]["index"] = []

        cases.append(("missing", missing, "missing_index_note"))

        def duplicate(fixture):
            fixture["responses"]["index"].append(make_note("NOTEKEY2"))

        cases.append(("duplicate", duplicate, "duplicate_index_note"))

        def deleted(fixture):
            fixture["responses"]["index"][0]["data"]["deleted"] = True

        cases.append(("deleted", deleted, "deleted_index_note"))

        def trash(fixture):
            note = fixture["responses"]["index"].pop()
            note["data"]["deleted"] = True
            fixture["responses"]["trash"].append(note)

        cases.append(("trash", trash, "deleted_index_note"))

        def child(fixture):
            fixture["responses"]["index"][0]["data"]["parentItem"] = "PARENT1"

        cases.append(("child", child, "child_index_note"))

        def wrong_type(fixture):
            fixture["responses"]["index"][0]["data"]["itemType"] = "attachment"

        cases.append(("wrong type", wrong_type, "wrong_index_note_type"))

        def missing_index_collection(fixture):
            fixture["responses"]["index"][0]["data"]["collections"] = [
                "UNRELATED"
            ]

        cases.append(
            ("missing index collection", missing_index_collection, "wrong_index_note_collection")
        )

        def in_course(fixture):
            fixture["responses"]["index"][0]["data"]["collections"].append(
                course_key("GAMES101")
            )

        cases.append(("in course", in_course, "course_collection_index_note"))

        for label, mutator, code in cases:
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_study_index_note_requires_both_tags_and_complete_deterministic_content(self):
        def missing_series(fixture):
            note = fixture["responses"]["index"][0]
            note["data"]["tags"] = tags(INDEX_TAG)

        def missing_marker(fixture):
            note = fixture["responses"]["index"][0]
            note["data"]["tags"] = tags("GAMES Series")

        def incomplete(fixture):
            fixture["responses"]["index"][0]["data"]["note"] = (
                "<h1>GAMES Series Curriculum</h1><ul><li>GAMES101</li></ul>"
            )

        for label, mutator, code in (
            ("missing series", missing_series, "missing_index_note_series_tag"),
            ("missing marker", missing_marker, "missing_index_note_marker_tag"),
            ("incomplete", incomplete, "wrong_index_note_content"),
        ):
            with self.subTest(label=label):
                report, _ = run_fixture(mutator)
                self.assertIn(code, error_codes(report))

    def test_cli_rejects_noncanonical_two_document_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = clean_fixture(root)
            catalog_path = root / "catalog.json"
            out_path = root / "report.json"
            catalog_path.write_text(json.dumps(fixture["catalog"]), encoding="utf-8")
            with serve_api(fixture["responses"]) as (base_url, _):
                status = MODULE.main(
                    [
                        "--catalog",
                        str(catalog_path),
                        "--out",
                        str(out_path),
                        "--zotero",
                        base_url,
                        "--page-size",
                        "2",
                    ]
                )
            self.assertEqual(status, 1)
            self.assertIn(
                "catalog_document_count_mismatch",
                [row["code"] for row in json.loads(out_path.read_text())["errors"]],
            )

            fixture["catalog"]["schema_version"] = 999
            catalog_path.write_text(json.dumps(fixture["catalog"]), encoding="utf-8")
            status = MODULE.main(
                [
                    "--catalog",
                    str(catalog_path),
                    "--out",
                    str(out_path),
                    "--zotero",
                    "http://127.0.0.1:1",
                ]
            )
            self.assertEqual(status, 1)
            self.assertIn(
                "invalid_catalog_schema",
                [row["code"] for row in json.loads(out_path.read_text())["errors"]],
            )

    def test_cli_writes_json_for_unhashable_field_in_313_row_catalog(self):
        documents = []
        for index in range(313):
            row = make_record(
                f"malformed-{index}".encode(),
                course="GAMES101",
                title=f"GAMES101 Lecture {index + 1}",
                content_kind="lecture",
                mime_type=PDF_MIME,
                source_url=None,
                existing_key=f"OLD{index:05d}" if index < 22 else None,
            )
            documents.append(row)
        documents[0]["course"] = []
        catalog = {
            "schema_version": 1,
            "summary": {"unique_documents": 313},
            "documents": documents,
        }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            catalog_path = root / "catalog.json"
            out_path = root / "report.json"
            catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

            status = MODULE.main(
                [
                    "--catalog",
                    str(catalog_path),
                    "--out",
                    str(out_path),
                    "--zotero",
                    "http://127.0.0.1:1",
                ]
            )

            self.assertEqual(status, 1)
            report_text = out_path.read_text(encoding="utf-8")
            report = json.loads(report_text)
            self.assertIn("unknown_catalog_course", error_codes(report))
            self.assertNotIn(directory, report_text)

    def test_cli_writes_sanitized_json_when_verification_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture = clean_fixture(root)
            catalog_path = root / "catalog.json"
            out_path = root / "report.json"
            catalog_path.write_text(json.dumps(fixture["catalog"]), encoding="utf-8")
            original_verify_catalog = MODULE.verify_catalog

            def fail_verification(*_args, **_kwargs):
                raise RuntimeError(f"private failure at {root}")

            MODULE.verify_catalog = fail_verification
            try:
                status = MODULE.main(
                    [
                        "--catalog",
                        str(catalog_path),
                        "--out",
                        str(out_path),
                        "--zotero",
                        "http://127.0.0.1:1",
                    ]
                )
            finally:
                MODULE.verify_catalog = original_verify_catalog

            self.assertEqual(status, 1)
            report_text = out_path.read_text(encoding="utf-8")
            self.assertEqual(
                json.loads(report_text)["errors"],
                [{"code": "verification_failed"}],
            )
            self.assertNotIn(directory, report_text)


if __name__ == "__main__":
    unittest.main()
