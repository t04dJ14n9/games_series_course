"""Tests for the deterministic GAMES Zotero document catalog."""

from __future__ import annotations

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import tempfile
import threading
import unittest
import zipfile


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = Path(__file__).with_name("build_games_zotero_catalog.py")
SPEC = importlib.util.spec_from_file_location("build_games_zotero_catalog", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def minimal_one_page_pdf(marker: str) -> bytes:
    """Build a tiny, structurally valid classic-xref PDF fixture."""

    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>",
    )
    payload = bytearray(b"%PDF-1.4\n%" + marker.encode("ascii") + b"\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(payload))
        payload.extend(f"{number} 0 obj\n".encode("ascii"))
        payload.extend(body)
        payload.extend(b"\nendobj\n")
    xref_offset = len(payload)
    payload.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    payload.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        payload.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    payload.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("ascii")
    )
    return bytes(payload)


def write_file(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def write_presentation(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("ppt/presentation.xml", "<p:presentation/>")


def make_fixture(root: Path) -> Path:
    assets = root / "raw" / "games-courses" / "assets"
    duplicate = minimal_one_page_pdf("duplicate")
    write_file(assets / "games101" / "GAMES101_Lecture_01.pdf", duplicate)
    write_file(
        assets
        / "games101"
        / "repositories"
        / "course-copy"
        / "GAMES101_Lecture_01.pdf",
        duplicate,
    )
    write_file(
        assets / "games102" / "GAMES102_Lecture_02.pdf",
        minimal_one_page_pdf("unique"),
    )
    write_presentation(assets / "games103" / "GAMES103-Lecture03.pptx")
    write_file(assets / "games203" / "broken-response.pdf", b"404 Not Found\n")
    manifest = root / "raw" / "games-courses" / "games101-official-course-materials.md"
    manifest.write_text(
        "- [Lecture 1](assets/games101/GAMES101_Lecture_01.pdf) — "
        "[original URL](https://example.invalid/games101/lecture-01.pdf)\n",
        encoding="utf-8",
    )
    (manifest.parent / "games102-official-course-materials.md").write_text(
        "> Source: https://example.invalid/games102/course-page\n",
        encoding="utf-8",
    )
    return root


def fixture_catalog() -> dict[str, object]:
    with tempfile.TemporaryDirectory() as directory:
        return MODULE.build_catalog(make_fixture(Path(directory)))


@contextmanager
def serve_zotero(
    collections: list[dict[str, object]], attachments: list[dict[str, object]]
):
    requests: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            route = self.path.split("?", 1)[0]
            if route == "/api/users/0/collections":
                payload = collections
            elif route == "/api/users/0/collections/GAMES123/items":
                payload = attachments
            elif route == "/api/users/0/items":
                payload = []
            else:
                self.send_error(404)
                return
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, _format, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


class CatalogTests(unittest.TestCase):
    def test_validation_precedes_hash_deduplication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_fixture(Path(directory))
            catalog = MODULE.build_catalog(root)

        self.assertEqual(catalog["summary"]["candidate_paths"], 5)
        self.assertEqual(catalog["summary"]["valid_paths"], 4)
        self.assertEqual(catalog["summary"]["invalid_paths"], 1)
        self.assertEqual(catalog["summary"]["unique_documents"], 3)
        self.assertEqual(catalog["summary"]["redundant_copies"], 1)

    def test_direct_course_path_beats_repository_duplicate(self):
        documents = fixture_catalog()["documents"]
        duplicate = next(row for row in documents if len(row["alternate_paths"]) == 1)
        self.assertNotIn("/repositories/", duplicate["relative_path"])

    def test_document_metadata_is_derived_from_the_canonical_path(self):
        documents = fixture_catalog()["documents"]
        lecture = next(row for row in documents if row["course"] == "GAMES101")

        self.assertEqual(lecture["content_kind"], "lecture")
        self.assertEqual(lecture["sequence"], 1)
        self.assertEqual(lecture["title"], "GAMES101 Lecture 01")
        self.assertEqual(lecture["mime_type"], "application/pdf")
        self.assertGreater(lecture["size_bytes"], 0)
        self.assertRegex(lecture["sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(
            lecture["source_url"],
            "https://example.invalid/games101/lecture-01.pdf",
        )

    def test_course_page_is_not_invented_as_document_provenance(self):
        documents = fixture_catalog()["documents"]
        lecture = next(row for row in documents if row["course"] == "GAMES102")
        self.assertIsNone(lecture["source_url"])

    def test_invalid_document_is_recorded_without_a_hash(self):
        catalog = fixture_catalog()
        self.assertEqual(len(catalog["invalid_documents"]), 1)
        invalid = catalog["invalid_documents"][0]
        self.assertEqual(
            invalid["relative_path"],
            "raw/games-courses/assets/games203/broken-response.pdf",
        )
        self.assertTrue(invalid["error"])
        self.assertNotIn("sha256", invalid)

    def test_zotero_matching_hashes_only_direct_graphics_and_games_attachments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = make_fixture(Path(directory))
            stored_file = (
                root
                / "raw"
                / "games-courses"
                / "assets"
                / "games101"
                / "GAMES101_Lecture_01.pdf"
            )
            collections = [
                {"key": "OTHER123", "data": {"name": "Other"}},
                {"key": "GAMES123", "data": {"name": "Graphics & Games"}},
            ]
            attachments = [
                {
                    "key": "ZOTERO01",
                    "data": {
                        "filename": stored_file.name,
                        "linkMode": "imported_file",
                    },
                    "links": {
                        "enclosure": {
                            "href": stored_file.resolve().as_uri(),
                            "title": stored_file.name,
                            "length": stored_file.stat().st_size,
                        }
                    },
                },
                {
                    "key": "LINKED01",
                    "data": {
                        "filename": stored_file.name,
                        "linkMode": "linked_file",
                    },
                    "links": {
                        "enclosure": {
                            "href": stored_file.resolve().as_uri(),
                            "title": stored_file.name,
                            "length": stored_file.stat().st_size,
                        }
                    },
                },
            ]
            with serve_zotero(collections, attachments) as (base_url, requests):
                catalog = MODULE.build_catalog(root, base_url)

        self.assertEqual(catalog["zotero"]["existing_zotero_matches"], 1)
        self.assertEqual(catalog["zotero"]["new_imports"], 2)
        matched = next(
            row for row in catalog["documents"] if row["course"] == "GAMES101"
        )
        self.assertEqual(matched.get("existing_zotero_key"), "ZOTERO01")
        self.assertNotIn("existing_zotero_item_key", matched)
        self.assertTrue(
            any("/collections/GAMES123/items?" in request for request in requests),
            requests,
        )
        self.assertFalse(
            any(request.startswith("/api/users/0/items?") for request in requests),
            requests,
        )

    def test_zotero_sha_match_ignores_renamed_file_and_unreliable_api_length(self):
        for enclosure_length in (None, 1):
            with self.subTest(enclosure_length=enclosure_length):
                with tempfile.TemporaryDirectory() as directory:
                    root = make_fixture(Path(directory))
                    catalog_file = (
                        root
                        / "raw"
                        / "games-courses"
                        / "assets"
                        / "games101"
                        / "GAMES101_Lecture_01.pdf"
                    )
                    renamed_file = root / "zotero-storage" / "renamed-reading.pdf"
                    write_file(renamed_file, catalog_file.read_bytes())
                    enclosure = {
                        "href": renamed_file.resolve().as_uri(),
                        "title": renamed_file.name,
                    }
                    if enclosure_length is not None:
                        enclosure["length"] = enclosure_length
                    collections = [
                        {
                            "key": "GAMES123",
                            "data": {"name": "Graphics & Games"},
                        }
                    ]
                    attachments = [
                        {
                            "key": "RENAMED1",
                            "data": {
                                "filename": renamed_file.name,
                                "linkMode": "imported_file",
                            },
                            "links": {"enclosure": enclosure},
                        }
                    ]
                    with serve_zotero(collections, attachments) as (
                        base_url,
                        _requests,
                    ):
                        catalog = MODULE.build_catalog(root, base_url)

                self.assertEqual(catalog["zotero"]["existing_zotero_matches"], 1)
                self.assertEqual(catalog["zotero"]["new_imports"], 2)
                matched = next(
                    row
                    for row in catalog["documents"]
                    if row["course"] == "GAMES101"
                )
                self.assertEqual(matched["existing_zotero_key"], "RENAMED1")

    def test_zotero_matching_requires_a_unique_graphics_and_games_collection(self):
        collections = [
            {"key": "GAMES123", "data": {"name": "Graphics & Games"}},
            {"key": "GAMES456", "data": {"name": "Graphics & Games"}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            root = make_fixture(Path(directory))
            with serve_zotero(collections, []) as (base_url, _requests):
                with self.assertRaisesRegex(RuntimeError, "unique Graphics & Games"):
                    MODULE.build_catalog(root, base_url)

    def test_real_archive_contract(self):
        catalog = MODULE.build_catalog(REPOSITORY_ROOT)
        self.assertEqual(
            catalog["summary"],
            {
                "candidate_paths": 333,
                "valid_paths": 329,
                "invalid_paths": 4,
                "duplicate_groups": 14,
                "redundant_copies": 16,
                "unique_documents": 313,
            },
        )


if __name__ == "__main__":
    unittest.main()
