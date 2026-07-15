"""Tests for the immutable GAMES assignment-source audit.

The tests deliberately cover behavior rather than network access.  Upstream
downloads are performed once, recorded in the raw layer, and then audited
offline so the archive remains reproducible.
"""

from __future__ import annotations

import hashlib
import io
import importlib.util
import json
import os
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest
from unittest import mock
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = Path(__file__).with_name("acquire_games_assignments.py")

EXPECTED_SOURCE_ORACLE = {
    "raw/games-courses/assets/games002/assignments/bunny.tar.gz": ("https://graphics.stanford.edu/pub/3Dscanrep/bunny.tar.gz", "file"),
    "raw/games-courses/assets/games101/assignments/pa0.zip": ("https://games-cn.org/wp-content/uploads/2020/02/pa0.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Assignment1.zip": ("https://games-cn.org/wp-content/uploads/2020/02/Assignment1.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Assignment2.zip": ("https://games-cn.org/wp-content/uploads/2020/03/Assignment2.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Assignment3.zip": ("https://games-cn.org/wp-content/uploads/2020/03/Assignment3.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Assignment4.zip": ("https://games-cn.org/wp-content/uploads/2020/03/Assignment4.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Assignment5.zip": ("https://games-cn.org/wp-content/uploads/2020/03/Assignment5.zip", "file"),
    "raw/games-courses/assets/games101/assignments/PA6.zip": ("https://games-cn.org/wp-content/uploads/2020/03/PA6.zip", "file"),
    "raw/games-courses/assets/games101/assignments/PA7-1.zip": ("https://games-cn.org/wp-content/uploads/2020/04/PA7-1.zip", "file"),
    "raw/games-courses/assets/games101/assignments/assignment8.zip": ("https://games-cn.org/wp-content/uploads/2020/04/assignment8.zip", "file"),
    "raw/games-courses/assets/games101/assignments/Final_Project.pdf": ("https://games-cn.org/wp-content/uploads/2020/04/Final_Project.pdf", "file"),
    "raw/games-courses/assets/games103/repositories/GAMES103/HW2/cloth.unitypackage": ("https://community-1252524126.file.myqcloud.com/file/ecommunity-50569124.unitypackage", "file"),
    "raw/games-courses/assets/games103/repositories/GAMES103/HW3/house.unitypackage": ("https://community-1252524126.file.myqcloud.com/file/ecommunity-83572220.unitypackage", "file"),
    "raw/games-courses/assets/games104/assignments/PA01：Build and Run Pilot Engine.pdf": ("https://cdn.boomingtech.com/games104_static/upload/PA01%EF%BC%9ABuild%20and%20Run%20Pilot%20Engine.pdf", "file"),
    "raw/games-courses/assets/games104/assignments/PA02：Rendering.pdf": ("https://cdn.boomingtech.com/games104_static/upload/PA02%EF%BC%9ARendering.pdf", "file"),
    "raw/games-courses/assets/games104/assignments/PA03：Animation and Physics.pdf": ("https://cdn.boomingtech.com/games104_static/upload/PA03%EF%BC%9AAnimation%20and%20Physics.pdf", "file"),
    "raw/games-courses/assets/games104/assignments/PA04：Tool Chains.pdf": ("https://cdn.boomingtech.com/games104_static/upload/PA04%EF%BC%9ATool%20Chains.pdf", "file"),
    "raw/games-courses/assets/games104/repositories/Piccolo": ("https://github.com/BoomingTech/Piccolo.git", "directory"),
    "raw/games-courses/assets/games105/repositories/GAMES-105": ("https://github.com/GAMES-105/GAMES-105.git", "directory"),
    "raw/games-courses/assets/games106/repositories/games106": ("https://github.com/dodoleon/games106.git", "directory"),
    "raw/games-courses/assets/games106/repositories/GAMES106-HW5": ("https://github.com/Chaphlagical/GAMES106-HW5.git", "directory"),
    "raw/games-courses/assets/games202/assignments/HW0.zip": ("https://games-cn.org/wp-content/uploads/2021/03/HW0.zip", "file"),
    "raw/games-courses/assets/games202/assignments/hw1.zip": ("https://games-cn.org/wp-content/uploads/2021/03/hw1.zip", "file"),
    "raw/games-courses/assets/games202/assignments/GAMES202_Assignment2.zip": ("https://games-cn.org/wp-content/uploads/2021/04/GAMES202_Assignment2.zip", "file"),
    "raw/games-courses/assets/games202/assignments/GAMES202_homework3.zip": ("https://games-cn.org/wp-content/uploads/2021/05/GAMES202_homework3.zip", "file"),
    "raw/games-courses/assets/games202/assignments/GAMES202-homework4.zip": ("https://games-cn.org/wp-content/uploads/2021/06/GAMES202-homework4.zip", "file"),
    "raw/games-courses/assets/games202/assignments/GAMES202-homework5.zip": ("https://games-cn.org/wp-content/uploads/2021/08/GAMES202-homework5.zip", "file"),
    "raw/games-courses/assets/games401/repositories/peridyno-homework1": ("https://github.com/peridyno/peridyno.git", "directory"),
}

SUPPLEMENTAL_PICCOLO_ORACLE = {
    "raw/games-courses/assets/games104/repositories/Piccolo-homework01-build": {
        "assignment": "PA01",
        "ref": "games104/homework01-build",
        "commit": "ffa910856f9f9869d1d02bde7f22362d8a50b312",
        "git_tree": "bedc46e650caf404eedd3cc45e01605a67fe4251",
        "sha256": "30ad6104fd65480e279942075caf06ad236c3a636fc0af2c3ade94221ca23c29",
    },
    "raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering": {
        "assignment": "PA02",
        "ref": "games104/homework02-rendering",
        "commit": "381c55486ccec3c50e1adca6cdeb08405fc2d816",
        "git_tree": "d977889aa5d945b5e20d6f0a37b3cdd5bf3ed3b2",
        "sha256": "6b89a88a43be019bd795c87bf65c2db0be028ce1eb430b9ac65930b47b9d9501",
    },
    "raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics": {
        "assignment": "PA03",
        "ref": "games104/homework03-animation-physics",
        "commit": "b46af1a2b998b5976063b7a6b091cdd1bb62ccca",
        "git_tree": "c315e102a362e9d035837d11e45932600d7a8b6e",
        "sha256": "11a8f99fd5e71929f0f25119b74bf14b3cd8a6075921d076ff58abc1b6acd22c",
    },
}

GAMES106_ASSET_ALLOWLIST_ORACLE = {
    "data/Roboto-Medium.ttf",
    "data/models/sponza/10381718147657362067.ktx",
    "data/models/sponza/10388182081421875623.ktx",
    "data/models/sponza/11474523244911310074.ktx",
    "data/models/sponza/11490520546946913238.ktx",
    "data/models/sponza/12501374198249454378.ktx",
    "data/models/sponza/13982482287905699490.ktx",
    "data/models/sponza/14118779221266351425.ktx",
    "data/models/sponza/14170708867020035030.ktx",
    "data/models/sponza/14267839433702832875.ktx",
    "data/models/sponza/14650633544276105767.ktx",
    "data/models/sponza/15295713303328085182.ktx",
    "data/models/sponza/15722799267630235092.ktx",
    "data/models/sponza/16275776544635328252.ktx",
    "data/models/sponza/16299174074766089871.ktx",
    "data/models/sponza/17876391417123941155.ktx",
    "data/models/sponza/2051777328469649772.ktx",
    "data/models/sponza/2185409758123873465.ktx",
    "data/models/sponza/2299742237651021498.ktx",
    "data/models/sponza/2374361008830720677.ktx",
    "data/models/sponza/2775690330959970771.ktx",
    "data/models/sponza/2969916736137545357.ktx",
    "data/models/sponza/332936164838540657.ktx",
    "data/models/sponza/3628158980083700836.ktx",
    "data/models/sponza/3827035219084910048.ktx",
    "data/models/sponza/4477655471536070370.ktx",
    "data/models/sponza/4601176305987539675.ktx",
    "data/models/sponza/4675343432951571524.ktx",
    "data/models/sponza/4910669866631290573.ktx",
    "data/models/sponza/4975155472559461469.ktx",
    "data/models/sponza/5061699253647017043.ktx",
    "data/models/sponza/5792855332885324923.ktx",
    "data/models/sponza/5823059166183034438.ktx",
    "data/models/sponza/6047387724914829168.ktx",
    "data/models/sponza/6151467286084645207.ktx",
    "data/models/sponza/6593109234861095314.ktx",
    "data/models/sponza/6667038893015345571.ktx",
    "data/models/sponza/6772804448157695701.ktx",
    "data/models/sponza/7056944414013900257.ktx",
    "data/models/sponza/7268504077753552595.ktx",
    "data/models/sponza/7441062115984513793.ktx",
    "data/models/sponza/755318871556304029.ktx",
    "data/models/sponza/759203620573749278.ktx",
    "data/models/sponza/7645212358685992005.ktx",
    "data/models/sponza/8006627369776289000.ktx",
    "data/models/sponza/8481240838833932244.ktx",
    "data/models/sponza/8750083169368950601.ktx",
    "data/models/sponza/8773302468495022225.ktx",
    "data/models/sponza/9288698199695299068.ktx",
    "data/models/sponza/README.md",
    "data/models/sponza/sponza.bin",
    "data/models/sponza/sponza.gltf",
    "data/models/sponza/white.ktx",
    "data/models/cube.gltf",
    "data/models/sphere.gltf",
    "data/models/teapot.gltf",
    "data/models/torusknot.gltf",
    "data/models/venus.gltf",
    "data/textures/cubemap_yokohama_rgba.ktx",
    "data/models/cerberus/albedo.ktx",
    "data/models/cerberus/ao.ktx",
    "data/models/cerberus/ao_b.ktx",
    "data/models/cerberus/cerberus.gltf",
    "data/models/cerberus/metallic.ktx",
    "data/models/cerberus/normal.ktx",
    "data/models/cerberus/roughness.ktx",
    "data/textures/hdr/gcanyon_cube.ktx",
}
GAMES106_GLTF_ENTRYPOINTS_ORACLE = {
    "data/models/sponza/sponza.gltf",
    "data/models/cerberus/cerberus.gltf",
    "data/models/cube.gltf",
    "data/models/sphere.gltf",
    "data/models/teapot.gltf",
    "data/models/torusknot.gltf",
    "data/models/venus.gltf",
    "data/buster_drone/busterDrone.gltf",
}


def load_module():
    if not MODULE_PATH.is_file():
        raise AssertionError(f"missing acquisition auditor: {MODULE_PATH}")
    spec = importlib.util.spec_from_file_location(
        "acquire_games_assignments", MODULE_PATH
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def minimal_one_page_pdf() -> bytes:
    """Build a tiny, structurally valid classic-xref PDF test fixture."""

    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>",
    )
    payload = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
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


class AcquisitionUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()

    def test_only_audited_upstreams_are_allowed(self):
        allowed = (
            "https://games-cn.org/wp-content/uploads/2020/02/pa0.zip",
            "https://github.com/BoomingTech/Piccolo.git",
            "https://community-1252524126.file.myqcloud.com/file/"
            "ecommunity-50569124.unitypackage",
        )
        for url in allowed:
            with self.subTest(url=url):
                self.assertTrue(self.module.is_allowed_url(url))

        self.assertFalse(self.module.is_allowed_url("https://example.com/answer.zip"))
        self.assertFalse(self.module.is_allowed_url("file:///tmp/untrusted.zip"))

    def test_sha256_is_recorded_exactly(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture.bin"
            path.write_bytes(b"immutable-upstream\n")
            expected = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(self.module.sha256_file(path), expected)

    def test_tree_digest_records_executable_mode(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            script = root / "run.sh"
            script.write_text("#!/bin/sh\n", encoding="utf-8")
            script.chmod(0o644)
            before = self.module.sha256_tree(root)
            script.chmod(0o755)
            after = self.module.sha256_tree(root)
            self.assertNotEqual(before, after)

    def test_zip_crc_validation_rejects_corruption(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "fixture.zip"
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as handle:
                handle.writestr("spec/readme.txt", "assignment")
            self.assertEqual(self.module.validate_zip(archive), [])

            payload = bytearray(archive.read_bytes())
            filename_length, extra_length = struct.unpack_from("<HH", payload, 26)
            data_offset = 30 + filename_length + extra_length
            payload[data_offset] ^= 0xFF
            archive.write_bytes(payload)
            self.assertTrue(self.module.validate_zip(archive))

    def test_zip_validation_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "unsafe.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("../../escape.txt", "no")
            self.assertTrue(self.module.validate_zip(archive))

            drive = Path(temporary) / "drive.zip"
            with zipfile.ZipFile(drive, "w") as handle:
                handle.writestr(r"C:\\outside.txt", "no")
            self.assertTrue(self.module.validate_zip(drive))

    def test_zip_validation_requires_the_embedded_specification(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "no-spec.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("src/main.cpp", "int main() {}")
            issues = self.module.validate_zip(archive, ("*assignment.pdf",))
            self.assertTrue(any("missing required member" in issue for issue in issues))

    def test_zip_validation_ignores_appledouble_pdf_resource_forks(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "mac-origin.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("spec/assignment.pdf", minimal_one_page_pdf())
                handle.writestr("__MACOSX/spec/._assignment.pdf", b"\x00\x05\x16\x07AppleDouble")
            with mock.patch.object(self.module.shutil, "which", return_value=None):
                self.assertEqual(
                    self.module.validate_zip(archive, ("*assignment.pdf",)), []
                )

            metadata_only = Path(temporary) / "metadata-only.zip"
            with zipfile.ZipFile(metadata_only, "w") as handle:
                handle.writestr("__MACOSX/spec/._assignment.pdf", b"AppleDouble")
            with mock.patch.object(self.module.shutil, "which", return_value=None):
                issues = self.module.validate_zip(metadata_only, ("*assignment.pdf",))
            self.assertTrue(any("missing required member" in issue for issue in issues))

    def test_in_process_pdf_fallback_requires_real_structure_and_a_page(self):
        valid = minimal_one_page_pdf()
        fake = b"%PDF-1.4\nthis is not a PDF object graph\n%%EOF\n"
        page_less = valid.replace(b"/Type /Page ", b"/Type /Paga ", 1)
        compressed_prompt_archive = (
            ROOT
            / "raw/games-courses/assets/games101/assignments/assignment8.zip"
        )
        with zipfile.ZipFile(compressed_prompt_archive) as archive:
            compressed_prompt = archive.read("assignment8/assignment8.pdf")

        with mock.patch.object(self.module.shutil, "which", return_value=None):
            self.assertEqual(
                self.module._validate_pdf_payload(valid, "valid.pdf"), []
            )
            self.assertEqual(
                self.module._validate_pdf_payload(
                    compressed_prompt, "assignment8/assignment8.pdf"
                ),
                [],
            )
            fake_issues = self.module._validate_pdf_payload(fake, "fake.pdf")
            page_issues = self.module._validate_pdf_payload(
                page_less, "page-less.pdf"
            )

            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "fake.pdf"
                path.write_bytes(fake)
                direct_issues = self.module.validate_pdf(path)

        self.assertTrue(any("structure" in issue for issue in fake_issues), fake_issues)
        self.assertTrue(any("page" in issue for issue in page_issues), page_issues)
        self.assertTrue(any("structure" in issue for issue in direct_issues), direct_issues)

    def test_unitypackage_validation_rejects_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "unsafe.unitypackage"
            with tarfile.open(archive, "w:gz") as handle:
                data = b"Assets/Safe.cs"
                member = tarfile.TarInfo("../../outside/pathname")
                member.size = len(data)
                handle.addfile(member, io.BytesIO(data))
            self.assertTrue(self.module.validate_unitypackage(archive))

    def test_unitypackage_validation_accepts_a_root_directory_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "valid.unitypackage"
            with tarfile.open(archive, "w:gz") as handle:
                root = tarfile.TarInfo(".")
                root.type = tarfile.DIRTYPE
                handle.addfile(root)
                payload = b"Assets/Test.cs"
                pathname = tarfile.TarInfo("0123456789abcdef/pathname")
                pathname.size = len(payload)
                handle.addfile(pathname, io.BytesIO(payload))
            self.assertEqual(self.module.validate_unitypackage(archive), [])

    def test_tar_and_unitypackage_enforce_compression_ratio_cap(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, validator in (
                ("bomb.tar.gz", self.module.validate_tar_gz),
                ("bomb.unitypackage", self.module.validate_unitypackage),
            ):
                archive = root / name
                with tarfile.open(archive, "w:gz") as handle:
                    payload = b"\0" * (2 * 1024 * 1024)
                    member_name = (
                        "payload.bin"
                        if name.endswith("tar.gz")
                        else "0123456789abcdef/pathname"
                    )
                    member = tarfile.TarInfo(member_name)
                    member.size = len(payload)
                    handle.addfile(member, io.BytesIO(payload))
                with self.subTest(archive=name), mock.patch.object(
                    self.module, "MAX_COMPRESSION_RATIO", 10
                ):
                    issues = validator(archive)
                    self.assertTrue(
                        any("compression ratio" in issue for issue in issues), issues
                    )

    def test_required_embedded_pdf_over_128_mib_is_not_skipped(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "large-prompt.zip"
            with zipfile.ZipFile(
                archive, "w", compression=zipfile.ZIP_DEFLATED
            ) as handle:
                with handle.open("Assignment2/assignment2.pdf", "w") as member:
                    member.write(b"%PDF-1.4\n")
                    block = b"\0" * (1024 * 1024)
                    for _ in range(129):
                        member.write(block)
                    member.write(b"missing EOF")
            with mock.patch.object(self.module.shutil, "which", return_value=None):
                issues = self.module.validate_zip(
                    archive, ("Assignment2/assignment2.pdf",)
                )
            self.assertTrue(any("end marker" in issue for issue in issues), issues)

    def test_pdf_parser_rejects_non_pdf_payload(self):
        with tempfile.TemporaryDirectory() as temporary:
            fake = Path(temporary) / "prompt.pdf"
            fake.write_text("<html>login required</html>", encoding="utf-8")
            self.assertTrue(self.module.validate_pdf(fake))

    def test_nested_git_metadata_is_detected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "snapshot" / ".git").mkdir(parents=True)
            self.assertEqual(
                self.module.find_nested_git(root), [root / "snapshot" / ".git"]
            )

    def test_free_space_guard_uses_a_40_gib_floor(self):
        floor = 40 * 1024**3
        self.assertEqual(self.module.MIN_FREE_BYTES, floor)
        self.module.require_free_space(floor)
        with self.assertRaisesRegex(RuntimeError, "40 GiB"):
            self.module.require_free_space(floor - 1)

    def test_expected_source_paths_cover_every_recovery_group(self):
        paths = set(self.module.EXPECTED_PATHS)
        self.assertEqual(len(paths), len(self.module.EXPECTED_PATHS))
        self.assertEqual(
            {course for course in self.module.EXPECTED_COUNTS},
            {"002", "101", "103", "104", "105", "106", "202", "401"},
        )
        for course, expected in self.module.EXPECTED_COUNTS.items():
            actual = sum(
                path.startswith(f"raw/games-courses/assets/games{course}/")
                for path in paths
            )
            self.assertEqual(actual, expected, course)

    def test_exact_games202_prompt_members_are_owned_by_the_contract(self):
        expected = {
            "raw/games-courses/assets/games202/assignments/GAMES202_Assignment2.zip": (
                "Assignment2/assignment2.pdf",
            ),
            "raw/games-courses/assets/games202/assignments/GAMES202_homework3.zip": (
                "homework3/assignment3.pdf",
            ),
            "raw/games-courses/assets/games202/assignments/GAMES202-homework4.zip": (
                "homework4/assignment4.pdf",
            ),
        }
        for path, members in expected.items():
            with self.subTest(path=path):
                self.assertEqual(
                    self.module.SOURCE_SPECS[path]["required_members"], members
                )

        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "wrong-prompt.zip"
            with zipfile.ZipFile(archive, "w") as handle:
                handle.writestr("third_party/unrelated.pdf", b"%PDF-1.4\n%%EOF\n")
            issues = self.module.validate_zip(
                archive, ("Assignment2/assignment2.pdf",)
            )
            self.assertTrue(any("missing required member" in issue for issue in issues))

    def test_supplemental_piccolo_ledger_is_an_exact_machine_audited_contract(self):
        self.assertEqual(
            set(self.module.SUPPLEMENTAL_PICCOLO_SPECS),
            set(SUPPLEMENTAL_PICCOLO_ORACLE),
        )
        self.assertEqual(len(self.module.EXPECTED_PATHS), 31)
        self.assertEqual(self.module.EXPECTED_COUNTS["104"], 8)
        for path, oracle in SUPPLEMENTAL_PICCOLO_ORACLE.items():
            with self.subTest(path=path):
                spec = self.module.SUPPLEMENTAL_PICCOLO_SPECS[path]
                for field, expected in oracle.items():
                    self.assertEqual(spec[field], expected)

        entries, issues = self.module._load_supplemental_ledger(
            ROOT / self.module.SUPPLEMENTAL_LEDGER_PATH
        )
        self.assertEqual(issues, [])
        self.assertEqual(set(entries), set(SUPPLEMENTAL_PICCOLO_ORACLE))

        payload = json.loads(
            (ROOT / self.module.SUPPLEMENTAL_LEDGER_PATH).read_text(encoding="utf-8")
        )
        payload["artifacts"][0]["commit"] = "0" * 40
        with tempfile.TemporaryDirectory() as temporary:
            altered = Path(temporary) / "supplemental.json"
            altered.write_text(json.dumps(payload), encoding="utf-8")
            _, issues = self.module._load_supplemental_ledger(altered)
        self.assertTrue(any("commit mismatch" in issue for issue in issues), issues)

    def test_pinned_identifiers_reject_each_well_formed_false_value(self):
        cases = (
            (
                "raw/games-courses/assets/games105/repositories/GAMES-105",
                ("commit",),
                "442b13ad9c50544889236d6541358c9c752f8458",
                "0" * 40,
            ),
            (
                "raw/games-courses/assets/games105/repositories/GAMES-105",
                ("additional_sources", 0, "sha256"),
                "6a4ff2cb6c7e447076a24496c9b25d64f1f21ff61280e488d8fa10bb63f052a6",
                "1" * 64,
            ),
            (
                "raw/games-courses/assets/games106/repositories/games106",
                ("commit",),
                "3893e571fbb2f55590d17e15eb80e4c032ecd9b8",
                "2" * 40,
            ),
            (
                "raw/games-courses/assets/games106/repositories/games106",
                ("additional_sources", 0, "commit"),
                "a27c0e584434d59b7c7a714e9180eefca6f0ec4b",
                "3" * 40,
            ),
            (
                "raw/games-courses/assets/games106/repositories/GAMES106-HW5",
                ("commit",),
                "0cbd80a2f7b40d041553fd5629e37af5c8bc8102",
                "4" * 40,
            ),
        )
        ledger, issues = self.module._load_ledger(ROOT / self.module.LEDGER_PATH)
        self.assertEqual(issues, [])
        for relative, field_path, expected, replacement in cases:
            with self.subTest(relative=relative, field_path=field_path):
                spec = self.module.SOURCE_SPECS[relative]
                if field_path == ("commit",):
                    self.assertEqual(spec["commit"], expected)
                else:
                    component_source = ledger[relative]["additional_sources"][0]["source"]
                    expected_component = spec["additional_source_metadata"][component_source]
                    self.assertEqual(expected_component[field_path[-1]], expected)
                entry = json.loads(json.dumps(ledger[relative]))
                target = entry
                for part in field_path[:-1]:
                    target = target[part]
                target[field_path[-1]] = replacement
                identifier_issues = self.module._validate_pinned_identifiers(
                    relative, entry, spec
                )
                self.assertTrue(
                    any("mismatch" in issue for issue in identifier_issues),
                    identifier_issues,
                )

    def test_duplicate_pinned_component_records_never_use_last_write_wins(self):
        ledger, issues = self.module._load_ledger(ROOT / self.module.LEDGER_PATH)
        self.assertEqual(issues, [])

        games105_path = "raw/games-courses/assets/games105/repositories/GAMES-105"
        games105 = json.loads(json.dumps(ledger[games105_path]))
        correct_pku = games105["additional_sources"][0]
        false_pku = dict(correct_pku, sha256="1" * 64)
        games105["additional_sources"] = [false_pku, correct_pku]
        pku_issues = self.module._validate_pinned_identifiers(
            games105_path, games105, self.module.SOURCE_SPECS[games105_path]
        )
        self.assertTrue(any("duplicate" in issue for issue in pku_issues), pku_issues)
        self.assertTrue(any("sha256 mismatch" in issue for issue in pku_issues), pku_issues)

        games106_path = "raw/games-courses/assets/games106/repositories/games106"
        games106 = json.loads(json.dumps(ledger[games106_path]))
        correct_assets = games106["additional_sources"][0]
        games106["additional_sources"] = [correct_assets, dict(correct_assets)]
        asset_issues = self.module._validate_pinned_identifiers(
            games106_path, games106, self.module.SOURCE_SPECS[games106_path]
        )
        self.assertTrue(
            any("duplicate" in issue for issue in asset_issues), asset_issues
        )

    def test_games106_allowlist_gltf_closure_and_asset_magic(self):
        self.assertEqual(
            set(self.module.GAMES106_ASSET_ALLOWLIST),
            GAMES106_ASSET_ALLOWLIST_ORACLE,
        )
        self.assertEqual(len(self.module.GAMES106_ASSET_ALLOWLIST), 67)
        self.assertEqual(
            set(self.module.GAMES106_GLTF_ENTRYPOINTS),
            GAMES106_GLTF_ENTRYPOINTS_ORACLE,
        )
        self.assertEqual(self.module.GAMES106_ASSET_TOTAL_BYTES, 427_504_709)
        self.assertEqual(self.module.GAMES106_EXPECTED_KTX_FILES, 57)
        self.assertEqual(self.module.GAMES106_EXPECTED_EXTERNAL_URIS, 63)
        root = ROOT / "raw/games-courses/assets/games106/repositories/games106"
        self.assertEqual(self.module._validate_games106_assets(root), [])

        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary)
            model = fixture / "data/models/demo.gltf"
            model.parent.mkdir(parents=True)
            model.write_text(
                json.dumps({"buffers": [{"uri": "missing.bin"}]}),
                encoding="utf-8",
            )
            texture = fixture / "data/textures/bad.ktx"
            texture.parent.mkdir(parents=True)
            texture.write_bytes(b"not a KTX file")
            font = fixture / "data/Roboto-Medium.ttf"
            font.parent.mkdir(parents=True, exist_ok=True)
            font.write_bytes(b"not a TTF")
            with mock.patch.object(
                self.module,
                "GAMES106_ASSET_ALLOWLIST",
                (
                    "data/models/demo.gltf",
                    "data/textures/bad.ktx",
                    "data/Roboto-Medium.ttf",
                ),
            ), mock.patch.object(
                self.module,
                "GAMES106_GLTF_ENTRYPOINTS",
                ("data/models/demo.gltf",),
            ):
                issues = self.module._validate_games106_assets(fixture)
            self.assertTrue(any("missing glTF URI" in issue for issue in issues), issues)
            self.assertTrue(any("KTX magic" in issue for issue in issues), issues)
            self.assertTrue(any("TrueType magic" in issue for issue in issues), issues)

    def test_games106_gltf_dependency_symlink_is_rejected_before_resolution(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary)
            model = fixture / "data/models/demo.gltf"
            model.parent.mkdir(parents=True)
            model.write_text(
                json.dumps({"buffers": [{"uri": "dependency.bin"}]}),
                encoding="utf-8",
            )
            (model.parent / "target.bin").write_bytes(b"gltf payload")
            (model.parent / "dependency.bin").symlink_to("target.bin")
            with mock.patch.object(
                self.module, "GAMES106_ASSET_ALLOWLIST", ("data/models/demo.gltf",)
            ), mock.patch.object(
                self.module, "GAMES106_GLTF_ENTRYPOINTS", ("data/models/demo.gltf",)
            ), mock.patch.object(
                self.module, "GAMES106_ASSET_TOTAL_BYTES", model.stat().st_size
            ), mock.patch.object(
                self.module, "GAMES106_EXPECTED_KTX_FILES", 0
            ), mock.patch.object(
                self.module, "GAMES106_EXPECTED_EXTERNAL_URIS", 1
            ):
                issues = self.module._validate_games106_assets(fixture)
        self.assertTrue(any("symlink" in issue for issue in issues), issues)

    def test_directory_size_has_target_independent_symlink_semantics(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "regular.bin").write_bytes(b"abc")
            internal_target = "missing-inside.bin"
            (root / "inside-link").symlink_to(internal_target)
            (root / "outside-link").symlink_to("../../outside.bin")
            self.assertEqual(
                self.module._source_size(root),
                3 + len(os.fsencode(internal_target)),
            )

    def test_human_record_date_table_and_baidu_evidence_are_semantic(self):
        ledger, ledger_issues = self.module._load_ledger(ROOT / self.module.LEDGER_PATH)
        self.assertEqual(ledger_issues, [])
        record = ROOT / self.module.RECORD_PATH
        self.assertEqual(
            self.module._validate_record(record, ledger, "2026-07-15"), []
        )
        original = record.read_text(encoding="utf-8")
        mutations = (
            ("Collected: 2026-07-15", "Collected: 2026-99-99", "valid YYYY-MM-DD"),
            (
                "a5720bd96d158df403d153381b8411a727a1d73cff2f33dc9b212d6f75455b84",
                "0" * 64,
                "resolved table hash mismatch",
            ),
            ("errno=2", "error code omitted", "Baidu evidence"),
        )
        with tempfile.TemporaryDirectory() as temporary:
            for index, (old, new, expected_issue) in enumerate(mutations):
                altered = Path(temporary) / f"record-{index}.md"
                altered.write_text(original.replace(old, new, 1), encoding="utf-8")
                issues = self.module._validate_record(
                    altered, ledger, "2026-07-15"
                )
                self.assertTrue(
                    any(expected_issue in issue for issue in issues), issues
                )

    def test_each_expected_path_has_one_exact_upstream_and_kind(self):
        oracle = dict(EXPECTED_SOURCE_ORACLE)
        oracle.update(
            {
                path: ("https://github.com/BoomingTech/Piccolo.git", "directory")
                for path in SUPPLEMENTAL_PICCOLO_ORACLE
            }
        )
        self.assertEqual(set(self.module.SOURCE_BY_PATH), set(oracle))
        self.assertEqual(set(self.module.KIND_BY_PATH), set(oracle))
        for path, (source, kind) in oracle.items():
            with self.subTest(path=path):
                self.assertEqual(self.module.SOURCE_BY_PATH[path], source)
                self.assertEqual(self.module.KIND_BY_PATH[path], kind)

    def test_ledger_rejects_unsafe_and_unknown_paths(self):
        with tempfile.TemporaryDirectory() as temporary:
            ledger = Path(temporary) / "ledger.json"
            ledger.write_text(
                json.dumps(
                    {
                        "artifacts": [
                            {
                                "path": "../escape.zip",
                                "source": "https://games-cn.org/wp-content/uploads/2020/02/pa0.zip",
                                "sha256": "0" * 64,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            _, issues = self.module._load_ledger(ledger)
            self.assertTrue(issues)

    def test_primary_ledger_rejects_boolean_schema_version(self):
        payload = json.loads((ROOT / self.module.LEDGER_PATH).read_text(encoding="utf-8"))
        payload["schema_version"] = True
        with tempfile.TemporaryDirectory() as temporary:
            ledger = Path(temporary) / "ledger.json"
            ledger.write_text(json.dumps(payload), encoding="utf-8")
            _, issues = self.module._load_ledger(ledger)
        self.assertTrue(any("schema_version" in issue for issue in issues), issues)

    def test_audit_rejects_wrong_source_kind_metadata_and_commit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            record = root / self.module.RECORD_PATH
            record.parent.mkdir(parents=True)
            record.write_text(
                "Source: official upstreams\nCollected: 2026-07-15\n"
                "Published: mixed\n\n## Resolved sources\n\n"
                "## Unresolved and gated sources\n",
                encoding="utf-8",
            )

            wrong_kind = root / "raw/games-courses/assets/games101/assignments/pa0.zip"
            wrong_kind.mkdir(parents=True)
            wrong_source = root / "raw/games-courses/assets/games101/assignments/Assignment1.zip"
            wrong_source.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(wrong_source, "w") as archive:
                archive.writestr("Assignment1.pdf", b"%PDF-1.4\n%%EOF\n")
            peridyno = root / "raw/games-courses/assets/games401/repositories/peridyno-homework1"
            peridyno.mkdir(parents=True)

            ledger = {
                "schema_version": 1,
                "collected": "2026-07-15",
                "artifacts": [
                    {
                        "path": wrong_kind.relative_to(root).as_posix(),
                        "source": EXPECTED_SOURCE_ORACLE[wrong_kind.relative_to(root).as_posix()][0],
                        "size_bytes": 0,
                        "sha256": self.module.sha256_tree(wrong_kind),
                        "collected": "2026-07-15",
                        "published": {"reason": "unknown"},
                    },
                    {
                        "path": wrong_source.relative_to(root).as_posix(),
                        "source": "https://github.com/BoomingTech/Piccolo.git",
                        "sha256": self.module.sha256_file(wrong_source)
                    },
                    {
                        "path": peridyno.relative_to(root).as_posix(),
                        "source": EXPECTED_SOURCE_ORACLE[peridyno.relative_to(root).as_posix()][0],
                        "size_bytes": 0,
                        "sha256": self.module.sha256_tree(peridyno),
                        "collected": "2026-07-15",
                        "published": {"reason": "unknown"},
                        "commit": "0" * 40,
                    },
                ],
            }
            provenance = root / self.module.LEDGER_PATH
            provenance.write_text(json.dumps(ledger), encoding="utf-8")
            issues = self.module.audit(root)["issues"]
            self.assertTrue(any("expected a file source" in issue for issue in issues), issues)
            self.assertTrue(any("wrong source URL" in issue for issue in issues), issues)
            self.assertTrue(any("missing collection date" in issue for issue in issues), issues)
            self.assertTrue(any("size mismatch" in issue for issue in issues), issues)
            self.assertTrue(any("repository commit mismatch" in issue for issue in issues), issues)


class AcquisitionArchiveIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = load_module()

    def test_complete_raw_source_archive_passes_offline_audit(self):
        report = self.module.audit(ROOT)
        self.assertEqual(report["issues"], [], "\n".join(report["issues"]))
        self.assertEqual(
            report["checked_paths"], len(self.module.EXPECTED_PATHS)
        )
        self.assertGreaterEqual(report["free_bytes"], self.module.MIN_FREE_BYTES)


if __name__ == "__main__":
    unittest.main()
