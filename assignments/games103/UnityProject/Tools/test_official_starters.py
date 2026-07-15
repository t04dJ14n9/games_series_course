"""Static regression tests for the imported official GAMES103 Unity starters.

These tests intentionally live inside the Unity project so they travel with an
exported submission.  They do not pretend to replace Unity's compiler or scene
runner; they catch the incomplete method bodies and asset-link breakage that
made the untouched packages look importable while doing no simulation work.
"""

from __future__ import annotations

from pathlib import Path
import re
import unittest


PROJECT = Path(__file__).resolve().parents[1]
ASSETS = PROJECT / "Assets" / "GAMES103"

OFFICIAL_SCRIPTS = {
    "rigid": ASSETS / "HW1" / "Rigid_Bunny.cs",
    "shape": ASSETS / "HW1" / "Rigid_Bunny_by_Shape_Matching.cs",
    "pbd": ASSETS / "HW2" / "PBD_model.cs",
    "implicit": ASSETS / "HW2" / "implicit_model.cs",
    "fem": ASSETS / "HW3" / "FVM.cs",
    "waves": ASSETS / "HW4" / "wave_motion.cs",
}

EXPECTED_GUIDS = {
    "HW1/Rigid_Bunny.cs": "bfc2715a9b5854dd6abcd97c5de4f837",
    "HW1/Rigid_Bunny_by_Shape_Matching.cs": "4a206a17ab354461d9109c257bb47bf2",
    "HW2/PBD_model.cs": "3019e017b60b74b97b4df868a0e692f6",
    "HW2/implicit_model.cs": "d599baa99a3b54ce4a1fbf1d45da3284",
    "HW2/sphere_motion.cs": "2c1f43eee3b3345fc940b5d9f69e8b54",
    "HW3/FVM.cs": "484a865385b854effb23c94d2c294cb8",
    "HW4/wave_motion.cs": "2443059e1ece64765ad3ed8174df30c6",
    "HW4/cube_motion.cs": "898588f4264e24e748c3c8ed443a276d",
    "HW4/block_motion.cs": "9310e8b2c038348fa807cc8f4d180525",
}

SCENE_BINDINGS = {
    "HW1/bunny.unity": (
        "bfc2715a9b5854dd6abcd97c5de4f837",
        "4a206a17ab354461d9109c257bb47bf2",
    ),
    "HW2/cloth.unity": (
        "3019e017b60b74b97b4df868a0e692f6",
        "d599baa99a3b54ce4a1fbf1d45da3284",
    ),
    "HW3/Scenes/SampleScene.unity": ("484a865385b854effb23c94d2c294cb8",),
    "HW4/Scenes/SampleScene.unity": (
        "2443059e1ece64765ad3ed8174df30c6",
        "898588f4264e24e748c3c8ed443a276d",
        "9310e8b2c038348fa807cc8f4d180525",
    ),
}


def _source(name: str) -> str:
    path = OFFICIAL_SCRIPTS[name]
    if not path.is_file():
        raise AssertionError(f"missing official starter copy: {path}")
    return path.read_text(encoding="utf-8-sig")


def _guid(path: Path) -> str:
    match = re.search(r"(?m)^guid:\s*([0-9a-f]{32})\s*$", path.read_text())
    if match is None:
        raise AssertionError(f"missing Unity GUID: {path}")
    return match.group(1)


class OfficialStarterCompletionTests(unittest.TestCase):
    def test_every_official_placeholder_is_resolved(self) -> None:
        placeholder = re.compile(
            r"\bTODO\b|//\s*\.{3}\s*$|//\s*More\s+TODO|"
            r"//\s*Apply\s+PBD\s+here|//\s*Handle\s+coll+ision|"
            r"//\s*Initial\s+Setup\.\s*$",
            re.IGNORECASE | re.MULTILINE,
        )
        for name in OFFICIAL_SCRIPTS:
            with self.subTest(script=name):
                source = _source(name)
                self.assertIsNone(placeholder.search(source), name)

        method_contracts = {
            "rigid": ("Collision_Impulse", "Update"),
            "shape": ("Collision", "Update"),
            "pbd": ("Strain_Limiting", "Collision_Handling", "Update"),
            "implicit": ("Collision_Handling", "Get_Gradient", "Update"),
            "fem": ("Build_Edge_Matrix", "_Update"),
            "waves": ("Shallow_Wave", "Update"),
        }
        for script, methods in method_contracts.items():
            source = _source(script)
            for method in methods:
                with self.subTest(script=script, method=method):
                    empty = re.search(
                        rf"\b{re.escape(method)}\s*\([^)]*\)\s*\{{\s*\}}",
                        source,
                        flags=re.DOTALL,
                    )
                    self.assertIsNone(empty, f"empty starter method: {script}.{method}")

    def test_no_imported_csharp_method_is_an_empty_boilerplate(self) -> None:
        for path in sorted(ASSETS.glob("HW*/*.cs")):
            source = path.read_text(encoding="utf-8-sig")
            empty = re.search(
                r"\b(?:void|float|int|Vector3|Matrix4x4)\s+(\w+)\s*"
                r"\([^)]*\)\s*\{\s*\}",
                source,
                flags=re.DOTALL,
            )
            with self.subTest(script=path.relative_to(ASSETS).as_posix()):
                self.assertIsNone(
                    empty,
                    None if empty is None else f"empty method {empty.group(1)}",
                )

    def test_scripts_are_wired_to_real_assignment_equations(self) -> None:
        required_tokens = {
            "rigid": (
                "Games103Physics.IntegrateRigid",
                "Games103Physics.ResolvePlaneContact",
                "transform.position = state.Position",
            ),
            "shape": (
                "Games103Physics.ShapeMatchPose",
                "Update_Mesh(center, Matrix4x4.Rotate(rotation), 1.0f / dt)",
                "ResolveParticlePlane",
            ),
            "pbd": (
                "Games103Physics.ProjectDistanceConstraints",
                "Games103Physics.ProjectSphere",
                "pinned[0] = true",
                "pinned[20] = true",
            ),
            "implicit": (
                "Games103Physics.ClothGradient",
                "Games103Physics.ProjectSphere",
                "rho * rho",
                "mass / (t * t) + 4.0f * spring_k",
                "previousIteration",
                "V[index] += (positions[index] - predicted[index]) / t",
                "pinned[0] = true",
                "pinned[20] = true",
            ),
            "fem": (
                "Application.dataPath",
                "deformationGradient",
                "greenStrain",
                "secondPiola",
                "V_sum",
            ),
            "waves": (
                "Games103Physics.ShallowWave",
                "Games103Physics.CoupleBlockToWater",
                "Games103Physics.AddZeroVolumeDrop",
                "ApplyWaterForceToCube",
            ),
        }
        for script, tokens in required_tokens.items():
            source = _source(script)
            for token in tokens:
                with self.subTest(script=script, token=token):
                    self.assertIn(token, source)
        self.assertNotIn('File.ReadAllText("Assets/', _source("fem"))

    def test_shared_core_exposes_shape_and_water_coupling_oracles(self) -> None:
        core = (ASSETS / "Core" / "Games103Physics.cs").read_text()
        for token in (
            "ShapeMatchPose(",
            "SolveMaskedPoisson(",
            "CoupleBlockToWater(",
            "WaveCouplingResult",
        ):
            with self.subTest(token=token):
                self.assertIn(token, core)
        # Keep the engine-facing core on the same exact algorithms as the
        # portable handout oracle.  A legacy conventional PBD overload would
        # make it too easy for a scene or future test to silently select the
        # wrong strain-limiting semantics.
        self.assertEqual(
            core.count("public static void ProjectDistanceConstraints("),
            1,
            "only the prompt-faithful PBD overload may remain",
        )
        for token in (
            "selfWeight * oldPosition + sums[index]",
            "velocities[index] += (projected - oldPosition) / dt",
            "ApplyMaskedLaplacian(mask, p, ap)",
            "if (mask[row, column])",
        ):
            with self.subTest(exact_semantics=token):
                self.assertIn(token, core)

    def test_official_script_meta_guids_are_preserved(self) -> None:
        for relative, expected in EXPECTED_GUIDS.items():
            path = ASSETS / relative
            with self.subTest(asset=relative):
                self.assertTrue(path.is_file(), path)
                self.assertEqual(_guid(path.with_name(path.name + ".meta")), expected)

    def test_scene_bindings_when_official_scenes_are_materialized(self) -> None:
        scenes = {relative: ASSETS / relative for relative in SCENE_BINDINGS}
        present = {relative for relative, scene in scenes.items() if scene.is_file()}
        if not present:
            self.skipTest(
                "official Unity scenes are optional publication assets; "
                "materialize them to enable the binding audit"
            )
        self.assertEqual(
            present,
            set(SCENE_BINDINGS),
            "partial scene materialization is not a valid Unity project",
        )
        for relative, guids in SCENE_BINDINGS.items():
            scene = scenes[relative]
            content = scene.read_text(encoding="utf-8")
            for guid in guids:
                with self.subTest(scene=relative, guid=guid):
                    self.assertIn(f"guid: {guid}", content)

    def test_csharp_delimiters_are_balanced(self) -> None:
        paths = list(OFFICIAL_SCRIPTS.values()) + [
            ASSETS / "Core" / "Games103Physics.cs",
            PROJECT / "Assets" / "Tests" / "EditMode" / "Games103PhysicsTests.cs",
        ]
        string_or_comment = re.compile(
            r'@"(?:[^"]|"")*"|"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/',
            re.DOTALL,
        )
        for path in paths:
            source = string_or_comment.sub("", path.read_text(encoding="utf-8-sig"))
            for opening, closing in (("{", "}"), ("(", ")"), ("[", "]")):
                depth = 0
                for character in source:
                    if character == opening:
                        depth += 1
                    elif character == closing:
                        depth -= 1
                        self.assertGreaterEqual(depth, 0, f"early {closing} in {path}")
                self.assertEqual(depth, 0, f"unbalanced {opening}{closing} in {path}")


if __name__ == "__main__":
    unittest.main()
