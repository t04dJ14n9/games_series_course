import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "create_lyra_ds_study_slice.py"
SELECTION_PATH = ROOT / "docs" / "lyra-ds-study-slice" / "selection.json"
README_PATH = ROOT / "docs" / "lyra-ds-study-slice" / "README.md"


def load_module():
    if not MODULE_PATH.is_file():
        return None
    spec = importlib.util.spec_from_file_location("create_lyra_ds_study_slice", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SelectionContractTests(unittest.TestCase):
    def test_repository_selection_and_module_exist(self):
        self.assertTrue(MODULE_PATH.is_file(), MODULE_PATH)
        self.assertTrue(SELECTION_PATH.is_file(), SELECTION_PATH)

    def test_repository_selection_has_exact_identity_and_required_groups(self):
        module = load_module()
        self.assertIsNotNone(module)
        self.assertTrue(SELECTION_PATH.is_file(), SELECTION_PATH)
        selection = module.load_selection(SELECTION_PATH)
        self.assertEqual(selection["schema"], "lyra-ds-study-slice-selection/v1")
        self.assertEqual(
            selection["source_commit"],
            "6673776aad735f49a5ce3bbed474ffcc701e7a8e",
        )
        self.assertEqual(selection["source_subdir"], "Samples/Games/Lyra")
        self.assertEqual(selection["max_bytes"], 10 * 1024 * 1024)
        self.assertEqual(
            set(selection["required_concepts"]),
            {
                "build-target",
                "authority-lifecycle",
                "ownership-player-state",
                "replication",
                "sessions-control-plane",
                "network-configuration",
            },
        )
        self.assertEqual(len(selection["files"]), 61)

    def test_repository_selection_paths_are_unique_relative_and_allowlisted(self):
        module = load_module()
        self.assertIsNotNone(module)
        selection = module.load_selection(SELECTION_PATH)
        self.assertEqual(module.validate_selection(selection), [])


class SliceBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.module = load_module()
        self.assertIsNotNone(self.module)

    def tearDown(self):
        self.temp.cleanup()

    def fixture_checkout(self, label: str = "fixture") -> tuple[Path, dict]:
        checkout = self.root / f"{label}-checkout"
        source_root = checkout / "Samples" / "Games" / "Lyra"
        records = [
            ("Source/Server.Target.cs", "build-target"),
            ("Source/GameMode.cpp", "authority-lifecycle"),
            ("Source/PlayerState.h", "ownership-player-state"),
            ("Source/Replication.cpp", "replication"),
            ("Plugins/CommonUser/Session.cpp", "sessions-control-plane"),
            ("Config/DefaultEngine.ini", "network-configuration"),
        ]
        files = []
        for index, (relative, concept) in enumerate(records):
            path = source_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"fixture {index}: {relative}\n".encode())
            files.append({"path": relative, "concepts": [concept]})
        selection = {
            "schema": "lyra-ds-study-slice-selection/v1",
            "source_commit": "a" * 40,
            "source_subdir": "Samples/Games/Lyra",
            "max_bytes": 10 * 1024 * 1024,
            "required_concepts": sorted(self.module.REQUIRED_CONCEPTS),
            "files": files,
        }
        return checkout, selection

    def test_build_copies_exact_bytes_and_emits_deterministic_manifest(self):
        source, selection = self.fixture_checkout()
        destination = self.root / "slice"

        first = self.module.build_slice(source, destination, selection)
        first_bytes = (destination / "MANIFEST.json").read_bytes()
        second = self.module.build_slice(source, destination, selection)

        self.assertEqual(first, second)
        self.assertEqual(first_bytes, (destination / "MANIFEST.json").read_bytes())
        self.assertEqual(self.module.verify_slice(destination), [])
        self.assertEqual(len(first["records"]), 6)
        for record in first["records"]:
            original = source / selection["source_subdir"] / record["source_path"]
            copied = destination / record["slice_path"]
            self.assertEqual(copied.read_bytes(), original.read_bytes())
            self.assertEqual(record["sha256"], hashlib.sha256(copied.read_bytes()).hexdigest())
        self.assertTrue((destination / "STUDY_MAP.md").is_file())
        self.assertTrue((destination / "LICENSE-NOTICE.md").is_file())

    def test_verify_detects_tampered_source_bytes(self):
        source, selection = self.fixture_checkout()
        destination = self.root / "slice"
        self.module.build_slice(source, destination, selection)
        copied = next((destination / "source").rglob("*.cpp"))

        copied.write_text("tampered", encoding="utf-8")

        self.assertIn("hash mismatch", "\n".join(self.module.verify_slice(destination)))

    def test_verify_rejects_manifest_path_escape(self):
        source, selection = self.fixture_checkout()
        destination = self.root / "slice"
        self.module.build_slice(source, destination, selection)
        manifest_path = destination / "MANIFEST.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["records"][0]["slice_path"] = "../outside.cpp"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        self.assertIn("unsafe manifest path", "\n".join(self.module.verify_slice(destination)))

    def test_verify_rejects_unmanifested_source_file(self):
        source, selection = self.fixture_checkout("extra")
        destination = self.root / "slice"
        self.module.build_slice(source, destination, selection)
        extra = destination / "source" / "unmanifested.cpp"
        extra.write_text("not in manifest", encoding="utf-8")

        self.assertIn("unexpected slice file", "\n".join(self.module.verify_slice(destination)))

    def test_build_rejects_missing_selected_source(self):
        source, selection = self.fixture_checkout("missing")
        selected = source / selection["source_subdir"] / selection["files"][0]["path"]
        selected.unlink()

        with self.assertRaisesRegex(RuntimeError, "missing selected source"):
            self.module.build_slice(source, self.root / "missing-slice", selection)

    def test_build_rejects_oversize_slice(self):
        source, selection = self.fixture_checkout("oversize")
        selection["max_bytes"] = 1

        with self.assertRaisesRegex(RuntimeError, "slice exceeds 1 bytes"):
            self.module.build_slice(source, self.root / "oversize-slice", selection)

    def test_build_rejects_credential_like_content(self):
        source, selection = self.fixture_checkout("secret")
        selected = source / selection["source_subdir"] / selection["files"][0]["path"]
        selected.write_bytes(b"client_secret = do-not-copy")

        with self.assertRaisesRegex(RuntimeError, "credential-like content"):
            self.module.build_slice(source, self.root / "secret-slice", selection)

    def test_build_rejects_unowned_destination(self):
        source, selection = self.fixture_checkout("destination")
        destination = self.root / "unowned-slice"
        destination.mkdir()

        with self.assertRaisesRegex(RuntimeError, "destination is not a generated Lyra slice"):
            self.module.build_slice(source, destination, selection)

    def test_build_rejects_unowned_temporary_sibling(self):
        source, selection = self.fixture_checkout("temp")
        destination = self.root / "temp-slice"
        destination.with_name(destination.name + ".tmp").mkdir()

        with self.assertRaisesRegex(RuntimeError, "refusing to replace unowned path"):
            self.module.build_slice(source, destination, selection)

    def test_build_rejects_destination_inside_source_checkout(self):
        source, selection = self.fixture_checkout("nested")

        with self.assertRaisesRegex(RuntimeError, "destination must not be inside source checkout"):
            self.module.build_slice(source, source / "local-slice", selection)

    def test_study_map_has_seven_ordered_reading_steps_and_license_boundary(self):
        source, selection = self.fixture_checkout("study")
        destination = self.root / "study-slice"
        self.module.build_slice(source, destination, selection)
        study = (destination / "STUDY_MAP.md").read_text(encoding="utf-8")
        notice = (destination / "LICENSE-NOTICE.md").read_text(encoding="utf-8")

        positions = [study.index(f"{number}.") for number in range(1, 8)]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("control plane", study)
        self.assertIn("gameplay data plane", study)
        self.assertIn("Unreal Engine End User License Agreement", notice)
        self.assertIn("local-only", notice)
        self.assertIn("cannot be built independently", notice)

    def test_cli_build_and_verify_exit_successfully(self):
        source, selection = self.fixture_checkout("cli")
        selection_path = self.root / "selection.json"
        selection_path.write_text(json.dumps(selection), encoding="utf-8")
        destination = self.root / "cli-slice"
        build = subprocess.run(
            [
                sys.executable,
                str(MODULE_PATH),
                "build",
                "--source-checkout",
                str(source),
                "--destination",
                str(destination),
                "--selection",
                str(selection_path),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        verify = subprocess.run(
            [sys.executable, str(MODULE_PATH), "verify", "--destination", str(destination)],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(build.returncode, 0, build.stderr)
        self.assertIn("PASS: 6 files", build.stdout)
        self.assertEqual(verify.returncode, 0, verify.stderr)
        self.assertIn("PASS: 6 files", verify.stdout)


class PublicationBoundaryTests(unittest.TestCase):
    def test_local_slice_is_ignored_and_untracked(self):
        ignored = subprocess.run(
            ["git", "check-ignore", "local/lyra-ds-study-slice/source/example.cpp"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        tracked = subprocess.run(
            ["git", "ls-files", "local"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(ignored.returncode, 0, ignored.stderr)
        self.assertEqual(tracked.stdout.strip(), "")

    def test_tracked_readme_states_license_limitations_recovery_and_reading_order(self):
        self.assertTrue(README_PATH.is_file(), README_PATH)
        text = README_PATH.read_text(encoding="utf-8")
        self.assertIn("Unreal Engine End User License Agreement", text)
        self.assertIn("local-only", text)
        self.assertIn("non-runnable", text)
        self.assertIn("6673776aad735f49a5ce3bbed474ffcc701e7a8e", text)
        self.assertIn("create_lyra_ds_study_slice.py build", text)
        self.assertIn("create_lyra_ds_study_slice.py verify", text)
        self.assertIn("## Seven-Step Reading Order", text)
        self.assertIn("ue58-dedicated-server-handbook.md", text)
        self.assertNotIn("/Users/", text)


if __name__ == "__main__":
    unittest.main()
