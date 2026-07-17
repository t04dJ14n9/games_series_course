import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools" / "create_lyra_ds_study_slice.py"
SELECTION_PATH = ROOT / "docs" / "lyra-ds-study-slice" / "selection.json"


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


if __name__ == "__main__":
    unittest.main()
