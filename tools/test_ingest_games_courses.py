import importlib.util
from pathlib import Path
import tempfile
import unittest


MODULE_PATH = Path(__file__).with_name("ingest_games_courses.py")
SPEC = importlib.util.spec_from_file_location("ingest_games_courses", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class DownloadAssetTests(unittest.TestCase):
    def test_nonexistent_course_directory_is_created_before_space_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "new-course" / "lecture.pdf"
            result = MODULE.download_asset(
                {
                    "url": "http://127.0.0.1:9/unreachable.pdf",
                    "bytes": 1,
                },
                destination,
            )

        self.assertTrue(result["download"].startswith("failed:"), result)


class IngestIntegrityTests(unittest.TestCase):
    def test_page_collection_errors_block_immutable_manifest_generation(self):
        pages = [
            {
                "course": "001",
                "source_url": "https://example.invalid/games001",
                "final_url": "https://example.invalid/games001",
                "html": "",
                "links": [],
                "error": "temporary source outage",
            }
        ]
        assets = {course: {} for course in MODULE.COURSES}
        external = {course: [] for course in MODULE.COURSES}
        original_repositories = MODULE.REPOSITORIES
        MODULE.REPOSITORIES = {}
        try:
            with tempfile.TemporaryDirectory() as temporary:
                with self.assertRaisesRegex(RuntimeError, "incomplete page collection"):
                    MODULE.ingest(Path(temporary), pages, assets, external)
        finally:
            MODULE.REPOSITORIES = original_repositories


if __name__ == "__main__":
    unittest.main()
