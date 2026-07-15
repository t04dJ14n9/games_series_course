"""Contract tests for the authoritative GAMES assignment manifest."""

from __future__ import annotations

from collections import Counter
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "assignments" / "manifest.json"
SOURCE_RECORDS_PATH = (
    ROOT
    / "raw"
    / "games-courses"
    / "metadata"
    / "assignment-source-records.json"
)
MODULE_PATH = Path(__file__).with_name("verify_games_assignments.py")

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
GATED_COURSES = {"GAMES001", "GAMES003", "GAMES203", "GAMES204", "GAMES302"}
GATED_IDS = {
    "games001-assignment-set",
    "games003-assignment-set",
    "games203-assignment-set",
    "games204-assignment-set",
    "games302-preview-task",
}


def load_verifier():
    if not MODULE_PATH.is_file():
        raise AssertionError(f"missing verifier: {MODULE_PATH}")
    spec = importlib.util.spec_from_file_location("verify_games_assignments", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class AssignmentManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verifier = load_verifier()
        if not MANIFEST_PATH.is_file():
            raise AssertionError(f"missing manifest: {MANIFEST_PATH}")
        cls.payload = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.artifacts = cls.payload["artifacts"]
        cls.public = [
            artifact
            for artifact in cls.artifacts
            if artifact["classification"] == "public"
        ]

    def test_exactly_58_public_artifacts_with_audited_course_counts(self):
        self.assertEqual(len(self.public), 58)
        self.assertEqual(
            Counter(artifact["course"] for artifact in self.public),
            Counter(EXPECTED_PUBLIC_COUNTS),
        )

    def test_ids_are_unique_and_stable(self):
        ids = [artifact["id"] for artifact in self.artifacts]
        self.assertEqual(len(ids), len(set(ids)))
        for artifact_id in ids:
            self.assertRegex(artifact_id, r"^games(?:00[123]|10[1-6]|20[1-4]|30[12]|401)-[a-z0-9-]+$")

    def test_every_source_reference_is_present_or_has_a_publication_record(self):
        self.assertTrue(SOURCE_RECORDS_PATH.is_file(), SOURCE_RECORDS_PATH)
        source_records = json.loads(SOURCE_RECORDS_PATH.read_text(encoding="utf-8"))
        recorded_paths = {
            record["expected_path"] for record in source_records["records"]
        }
        for artifact in self.artifacts:
            with self.subTest(artifact=artifact["id"]):
                self.assertTrue(artifact["source_refs"])
                for reference in artifact["source_refs"]:
                    self.assertFalse(reference.endswith(".part"), reference)
                    if reference.startswith("raw/games-courses/assets/"):
                        self.assertIn(reference, recorded_paths)
                    else:
                        self.assertTrue((ROOT / reference).exists(), reference)

    def test_source_record_inventory_exactly_covers_referenced_assets(self):
        source_records = json.loads(SOURCE_RECORDS_PATH.read_text(encoding="utf-8"))
        expected_paths = {
            reference
            for artifact in self.artifacts
            for reference in artifact["source_refs"]
            if reference.startswith("raw/games-courses/assets/")
        }
        records = source_records["records"]
        self.assertEqual(source_records["schema_version"], 1)
        self.assertEqual(
            {record["expected_path"] for record in records}, expected_paths
        )
        self.assertEqual(len(records), len(expected_paths))
        for record in records:
            with self.subTest(path=record["expected_path"]):
                self.assertRegex(record["source_url"], r"^https?://")
                self.assertRegex(record["sha256"], r"^[0-9a-f]{64}$")
                self.assertIn(record["kind"], {"file", "directory"})
                self.assertGreaterEqual(record["size_bytes"], 0)
                self.assertEqual(
                    record["redistribution_status"],
                    "metadata_only",
                )
                if "commit" in record:
                    self.assertRegex(record["commit"], r"^[0-9a-f]{40}$")

    def _make_publication_clone(self, destination: Path) -> None:
        (destination / "assignments").mkdir(parents=True)
        shutil.copy2(MANIFEST_PATH, destination / "assignments" / "manifest.json")
        records_destination = destination / SOURCE_RECORDS_PATH.relative_to(ROOT)
        records_destination.parent.mkdir(parents=True)
        shutil.copy2(SOURCE_RECORDS_PATH, records_destination)

        for artifact in self.artifacts:
            if artifact["classification"] == "public":
                (destination / artifact["solution"]).mkdir(parents=True, exist_ok=True)
            for reference in artifact["source_refs"]:
                if reference.startswith("raw/games-courses/assets/"):
                    continue
                source = ROOT / reference
                target = destination / reference
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)

    def test_default_validation_accepts_published_clone_without_raw_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            clone = Path(temporary)
            self._make_publication_clone(clone)
            self.assertFalse((clone / "raw/games-courses/assets").exists())
            self.assertEqual(self.verifier.validate_manifest(clone), [])

    def test_strict_validation_requires_raw_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            clone = Path(temporary)
            self._make_publication_clone(clone)
            issues = self.verifier.validate_manifest(clone, require_assets=True)
            self.assertTrue(
                any("missing source asset" in issue for issue in issues), issues
            )

    def test_strict_validation_rejects_tampered_asset_checksum(self):
        with tempfile.TemporaryDirectory() as temporary:
            clone = Path(temporary)
            self._make_publication_clone(clone)

            source_records = json.loads(SOURCE_RECORDS_PATH.read_text(encoding="utf-8"))
            target_record = next(
                record for record in source_records["records"] if record["kind"] == "file"
            )
            target = clone / target_record["expected_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            # The published repository intentionally omits the raw archive. A
            # synthetic payload keeps this checksum regression self-contained
            # while still exercising strict verification against the recorded
            # digest.
            target.write_bytes(b"deliberately tampered publication fixture")

            issues = self.verifier.validate_manifest(clone, require_assets=True)
            self.assertTrue(
                any(
                    target_record["expected_path"] in issue and "sha256 mismatch" in issue
                    for issue in issues
                ),
                issues,
            )

    def test_states_and_verification_lanes_are_explicit(self):
        allowed_states = self.verifier.ALLOWED_STATES
        allowed_verification = self.verifier.ALLOWED_VERIFICATION_STATUSES
        for artifact in self.artifacts:
            with self.subTest(artifact=artifact["id"]):
                self.assertIn(artifact["state"], allowed_states)
                self.assertEqual(
                    set(artifact["verification"]), {"portable", "original"}
                )
                for lane in artifact["verification"].values():
                    self.assertIn(lane["status"], allowed_verification)
                    self.assertIsInstance(lane["command"], str)
                    if lane["status"] == "external_platform_required":
                        self.assertEqual(lane["command"], "")
                        self.assertIsInstance(lane.get("instructions"), str)
                        self.assertTrue(lane["instructions"].strip())

    def test_titles_ids_courses_sources_and_states_are_semantically_consistent(self):
        self.assertTrue(hasattr(self.verifier, "validate_payload"))
        baseline = self.verifier.validate_payload(ROOT, self.payload)
        self.assertEqual(baseline, [])

        mutations = []

        mismatch = copy.deepcopy(self.payload)
        mismatch["artifacts"][0]["course"] = "GAMES101"
        mutations.append(("id/course mismatch", mismatch, "id/course mismatch"))

        missing_title = copy.deepcopy(self.payload)
        missing_title["artifacts"][0]["title"] = ""
        mutations.append(("missing title", missing_title, "title must be"))

        non_raw_source = copy.deepcopy(self.payload)
        non_raw_source["artifacts"][0]["source_refs"] = ["assignments/README.md"]
        mutations.append(("non-raw source", non_raw_source, "outside raw"))

        impossible_original = copy.deepcopy(self.payload)
        unverified_original = next(
            artifact
            for artifact in impossible_original["artifacts"]
            if artifact["classification"] == "public"
        )
        unverified_original["verification"]["original"]["status"] = "not_run"
        unverified_original["state"] = "original_verified"
        mutations.append(("unverified original state", impossible_original, "original_verified requires"))

        impossible_portable = copy.deepcopy(self.payload)
        unverified_portable = next(
            artifact
            for artifact in impossible_portable["artifacts"]
            if artifact["classification"] == "public"
        )
        unverified_portable["verification"]["portable"]["status"] = "not_run"
        unverified_portable["state"] = "portable_verified"
        mutations.append(("unverified portable state", impossible_portable, "portable_verified requires"))

        unknown_gated = copy.deepcopy(self.payload)
        unknown_gated["artifacts"][-1]["course"] = "GAMES999"
        mutations.append(("unknown gated course", unknown_gated, "unexpected gated course"))

        for label, payload, expected_issue in mutations:
            with self.subTest(case=label):
                issues = self.verifier.validate_payload(ROOT, payload)
                self.assertTrue(any(expected_issue in issue for issue in issues), issues)

    def test_public_artifacts_have_solution_paths(self):
        for artifact in self.public:
            with self.subTest(artifact=artifact["id"]):
                solution = artifact["solution"]
                self.assertTrue(solution.startswith("assignments/games"), solution)
                self.assertNotEqual(artifact["state"], "prompt_unavailable")

    def test_framework_backed_rows_reference_the_recovered_framework(self):
        required = {
            "GAMES105": "raw/games-courses/assets/games105/repositories/GAMES-105",
            "GAMES401": "raw/games-courses/assets/games401/repositories/peridyno-homework1",
        }
        games104_branches = {
            "games104-pa01": "raw/games-courses/assets/games104/repositories/Piccolo-homework01-build",
            "games104-pa02": "raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering",
            "games104-pa03": "raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics",
            "games104-pa04": "raw/games-courses/assets/games104/repositories/Piccolo",
        }
        for artifact in self.public:
            framework = games104_branches.get(artifact["id"], required.get(artifact["course"]))
            if framework:
                with self.subTest(artifact=artifact["id"]):
                    self.assertIn(framework, artifact["source_refs"])

    def test_gated_courses_remain_evidence_backed(self):
        gated = [
            artifact
            for artifact in self.artifacts
            if artifact["classification"] == "gated"
        ]
        self.assertEqual({artifact["course"] for artifact in gated}, GATED_COURSES)
        self.assertEqual({artifact["id"] for artifact in gated}, GATED_IDS)
        for artifact in gated:
            with self.subTest(artifact=artifact["id"]):
                self.assertEqual(artifact["state"], "prompt_unavailable")
                self.assertIsNone(artifact["solution"])

    def test_rejects_symlink_escape_and_impossible_transition_details(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / "raw" / "games-courses"
            raw.mkdir(parents=True)
            outside = root / "outside.md"
            outside.write_text("outside", encoding="utf-8")
            (raw / "escape.md").symlink_to(outside)
            payload = copy.deepcopy(self.payload)
            payload["artifacts"][0]["source_refs"] = [
                "raw/games-courses/escape.md"
            ]
            issues = self.verifier.validate_payload(root, payload)
            self.assertTrue(any("resolves outside" in issue for issue in issues), issues)

        external = copy.deepcopy(self.payload)
        target = next(item for item in external["artifacts"] if item["id"] == "games101-hw0")
        target["state"] = "external_platform_required"
        target["solution"] = "assignments/games101/definitely-missing-solution"
        target["verification"]["portable"] = {
            "status": "not_run",
            "command": "",
        }
        target["verification"]["original"] = {
            "status": "external_platform_required",
            "command": "",
            "instructions": "Run on the required external platform.",
        }
        issues = self.verifier.validate_payload(ROOT, external)
        self.assertTrue(any("requires a portable pass" in issue for issue in issues), issues)
        self.assertTrue(any("requires an existing solution" in issue for issue in issues), issues)

        bad_portable_lane = copy.deepcopy(self.payload)
        bad_portable_lane["artifacts"][0]["verification"]["portable"]["status"] = (
            "external_platform_required"
        )
        issues = self.verifier.validate_payload(ROOT, bad_portable_lane)
        self.assertTrue(any("portable lane cannot" in issue for issue in issues), issues)

        bad_external_instruction = copy.deepcopy(self.payload)
        external_lane = next(
            item for item in bad_external_instruction["artifacts"] if item["id"] == "games102-hw1"
        )["verification"]["original"]
        external_lane["command"] = "Run this manually"
        external_lane.pop("instructions", None)
        issues = self.verifier.validate_payload(ROOT, bad_external_instruction)
        self.assertTrue(any("external verification must use instructions" in issue for issue in issues), issues)

        bad_gated = copy.deepcopy(self.payload)
        gated = bad_gated["artifacts"][-1]
        gated["verification"]["portable"] = {
            "status": "not_run",
            "command": "invent work",
        }
        issues = self.verifier.validate_payload(ROOT, bad_gated)
        self.assertTrue(any("gated verification lanes" in issue for issue in issues), issues)

        wrong_gated_id = copy.deepcopy(self.payload)
        wrong_gated_id["artifacts"][-1]["id"] = "games302-another-preview"
        issues = self.verifier.validate_payload(ROOT, wrong_gated_id)
        self.assertTrue(any("gated id set differs" in issue for issue in issues), issues)

        missing_top_level = copy.deepcopy(self.payload)
        del missing_top_level["strategy"]
        issues = self.verifier.validate_payload(ROOT, missing_top_level)
        self.assertTrue(any("missing top-level field" in issue for issue in issues), issues)

    def test_rejects_invalid_top_level_types_and_impossible_dates(self):
        mutations = (
            (
                "schema version type",
                "schema_version",
                True,
                "schema_version must be integer 1",
            ),
            ("as_of type", "as_of", 123, "as_of must be a valid YYYY-MM-DD date"),
            (
                "as_of calendar date",
                "as_of",
                "2026-99-99",
                "as_of must be a valid YYYY-MM-DD date",
            ),
            (
                "strategy type",
                "strategy",
                [],
                "strategy must be a non-empty string",
            ),
            (
                "strategy empty",
                "strategy",
                "   ",
                "strategy must be a non-empty string",
            ),
        )
        for label, field, value, expected in mutations:
            with self.subTest(case=label):
                payload = copy.deepcopy(self.payload)
                payload[field] = value
                issues = self.verifier.validate_payload(ROOT, payload)
                self.assertTrue(any(expected in issue for issue in issues), issues)

    def test_passed_lanes_require_non_empty_commands(self):
        for lane_name in ("portable", "original"):
            with self.subTest(lane=lane_name):
                payload = copy.deepcopy(self.payload)
                target = next(
                    artifact
                    for artifact in payload["artifacts"]
                    if artifact["verification"][lane_name]["status"] == "passed"
                )
                target["verification"][lane_name]["command"] = "   "
                issues = self.verifier.validate_payload(ROOT, payload)
                self.assertTrue(
                    any(
                        f"{lane_name} passed verification requires a non-empty command"
                        in issue
                        for issue in issues
                    ),
                    issues,
                )

    def test_implemented_solution_must_not_symlink_or_resolve_outside_course(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            course_root = root / "assignments/games002"
            course_root.mkdir(parents=True)
            raw = root / "raw/games-courses"
            raw.mkdir(parents=True)
            source = raw / "source.md"
            source.write_text("source", encoding="utf-8")
            outside = root / "outside"
            outside.mkdir()
            escaped = course_root / "escaped"
            escaped.symlink_to(outside, target_is_directory=True)

            payload = copy.deepcopy(self.payload)
            target = next(
                artifact
                for artifact in payload["artifacts"]
                if artifact["id"] == "games002-hw1"
            )
            target["source_refs"] = ["raw/games-courses/source.md"]
            target["solution"] = "assignments/games002/escaped"
            issues = self.verifier.validate_payload(root, payload)
            self.assertTrue(
                any("solution path must not be a symlink" in issue for issue in issues),
                issues,
            )
            self.assertTrue(
                any("solution resolves outside GAMES002" in issue for issue in issues),
                issues,
            )

    def test_library_validation_returns_no_issues(self):
        self.assertEqual(self.verifier.validate_manifest(ROOT), [])

    def test_cli_validation_succeeds(self):
        completed = subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "--root",
                str(ROOT),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_cli_exposes_strict_asset_mode(self):
        args = self.verifier.build_parser().parse_args(["--require-assets"])
        self.assertTrue(args.require_assets)


if __name__ == "__main__":
    unittest.main()
