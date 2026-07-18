"""Acceptance test for the compiled original GAMES106 HW3 QEM framework."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
import hashlib
import math
import os
from pathlib import Path
import re
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[3]
HW3 = ROOT / "assignments" / "games106" / "mesh-simplification" / "hw3"
FIXTURE = HW3 / "debug-model" / "qem-appearance-grid.obj"


@pytest.fixture(scope="session")
def qem_binary(tmp_path_factory: pytest.TempPathFactory) -> Path:
    override = os.environ.get("GAMES106_QEM_BINARY")
    if override:
        binary = Path(override).resolve()
        assert binary.is_file(), f"GAMES106_QEM_BINARY does not exist: {binary}"
        return binary

    # A per-test-session build directory avoids reusing a CMake cache created
    # from another clone or worktree on the same host.
    build = tmp_path_factory.mktemp("games106-qem-acceptance-build")
    configure = subprocess.run(
        [
            "cmake",
            "-S",
            str(HW3),
            "-B",
            str(build),
            "-DCMAKE_BUILD_TYPE=Release",
            "-DCMAKE_POLICY_VERSION_MINIMUM=3.5",
            "-DASSIMP_WARNINGS_AS_ERRORS=OFF",
        ],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=600,
    )
    assert configure.returncode == 0, configure.stdout
    compile_result = subprocess.run(
        ["cmake", "--build", str(build), "--target", "GAMES106-HW5", "--parallel", "4"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=1200,
    )
    assert compile_result.returncode == 0, compile_result.stdout
    binary = build / "GAMES106-HW5"
    assert binary.is_file(), f"build did not produce {binary}"
    return binary


def _load_obj(path: Path) -> dict[str, object]:
    positions: list[tuple[float, float, float]] = []
    normals: list[tuple[float, float, float]] = []
    uv: list[tuple[float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        fields = raw_line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if fields[0] == "v":
            positions.append(tuple(float(value) for value in fields[1:4]))
        elif fields[0] == "vn":
            normals.append(tuple(float(value) for value in fields[1:4]))
        elif fields[0] == "vt":
            uv.append(tuple(float(value) for value in fields[1:3]))
        elif fields[0] == "f":
            assert len(fields) == 4
            corners = []
            for field in fields[1:]:
                indices = field.split("/")
                assert len(indices) == 3 and indices[0] == indices[1] == indices[2]
                corners.append(int(indices[0]) - 1)
            faces.append(tuple(corners))
    return {"positions": positions, "normals": normals, "uv": uv, "faces": faces}


def _sub(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a: tuple[float, float, float], b: tuple[float, float, float]) -> tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(vector: tuple[float, ...]) -> float:
    return math.sqrt(sum(value * value for value in vector))


def _mesh_metrics(mesh: dict[str, object]) -> dict[str, object]:
    positions = mesh["positions"]
    normals = mesh["normals"]
    uv = mesh["uv"]
    faces = mesh["faces"]
    assert isinstance(positions, list) and isinstance(normals, list)
    assert isinstance(uv, list) and isinstance(faces, list)
    assert positions and faces and len(normals) == len(positions) == len(uv)

    edge_counts: Counter[tuple[int, int]] = Counter()
    areas: list[float] = []
    canonical_triangles = set()
    for face in faces:
        assert len(set(face)) == 3
        assert min(face) >= 0 and max(face) < len(positions)
        triangle = [positions[index] for index in face]
        areas.append(0.5 * _norm(_cross(_sub(triangle[1], triangle[0]), _sub(triangle[2], triangle[0]))))
        canonical_triangles.add(tuple(sorted(tuple(round(value, 12) for value in point) for point in triangle)))
        for first, second in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            edge_counts[tuple(sorted((first, second)))] += 1

    assert len(canonical_triangles) == len(faces)
    assert min(areas) > 1.0e-10
    assert max(edge_counts.values()) <= 2

    boundary_edges = [edge for edge, count in edge_counts.items() if count == 1]
    boundary_graph: dict[int, list[int]] = defaultdict(list)
    for first, second in boundary_edges:
        boundary_graph[first].append(second)
        boundary_graph[second].append(first)
    assert boundary_graph and all(len(neighbors) == 2 for neighbors in boundary_graph.values())
    unvisited = set(boundary_graph)
    boundary_components = 0
    while unvisited:
        boundary_components += 1
        queue = deque([next(iter(unvisited))])
        while queue:
            current = queue.popleft()
            if current not in unvisited:
                continue
            unvisited.remove(current)
            queue.extend(boundary_graph[current])

    for normal in normals:
        assert all(math.isfinite(value) for value in normal)
        assert math.isclose(_norm(normal), 1.0, rel_tol=0.0, abs_tol=2.0e-5)
    for texcoord in uv:
        assert all(math.isfinite(value) for value in texcoord)
        assert all(-1.0e-8 <= value <= 1.0 + 1.0e-8 for value in texcoord)
    assert all(math.isfinite(value) for position in positions for value in position)

    xs = [position[0] for position in positions]
    ys = [position[1] for position in positions]
    zs = [position[2] for position in positions]
    return {
        "vertices": len(positions),
        "faces": len(faces),
        "edges": len(edge_counts),
        "euler": len(positions) - len(edge_counts) + len(faces),
        "boundary_components": boundary_components,
        "bounds": (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)),
        "triangles": canonical_triangles,
    }


def _nearest_source_attribute_rms(
    source: dict[str, object], reduced: dict[str, object]
) -> tuple[float, float]:
    source_positions = source["positions"]
    source_normals = source["normals"]
    source_uv = source["uv"]
    reduced_positions = reduced["positions"]
    reduced_normals = reduced["normals"]
    reduced_uv = reduced["uv"]
    assert all(
        isinstance(values, list)
        for values in (
            source_positions,
            source_normals,
            source_uv,
            reduced_positions,
            reduced_normals,
            reduced_uv,
        )
    )
    normal_squared_error = 0.0
    uv_squared_error = 0.0
    for position, normal, texcoord in zip(reduced_positions, reduced_normals, reduced_uv):
        nearest = min(
            range(len(source_positions)),
            key=lambda index: sum(
                (position[component] - source_positions[index][component]) ** 2
                for component in range(3)
            ),
        )
        normal_squared_error += sum(
            (normal[component] - source_normals[nearest][component]) ** 2
            for component in range(3)
        )
        # Assimp's import flags flip the OBJ V coordinate before simplification.
        imported_source_uv = (source_uv[nearest][0], 1.0 - source_uv[nearest][1])
        uv_squared_error += sum(
            (texcoord[component] - imported_source_uv[component]) ** 2
            for component in range(2)
        )
    count = len(reduced_positions)
    return math.sqrt(normal_squared_error / count), math.sqrt(uv_squared_error / count)


def test_incomplete_headless_request_fails_without_opening_the_viewer(qem_binary: Path) -> None:
    try:
        completed = subprocess.run(
            [str(qem_binary), "--headless"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
            timeout=5,
        )
    except subprocess.TimeoutExpired as error:
        pytest.fail(f"incomplete --headless request opened the interactive viewer: {error}")
    assert completed.returncode != 0
    assert "usage:" in completed.stdout.lower()


def test_compiled_qem_exports_deterministic_valid_and_mode_distinct_meshes(
    qem_binary: Path, tmp_path: Path
) -> None:
    source = _load_obj(FIXTURE)
    source_metrics = _mesh_metrics(source)
    assert source_metrics["faces"] == 128
    outputs: dict[str, dict[str, object]] = {}

    for mode in ("position", "normal", "uv"):
        exported: list[Path] = []
        for run in range(2):
            output = tmp_path / f"{mode}-{run}.obj"
            try:
                completed = subprocess.run(
                    [str(qem_binary), "--headless", str(FIXTURE), mode, "0.5", str(output)],
                    cwd=ROOT,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    check=False,
                    timeout=30,
                )
            except subprocess.TimeoutExpired as error:
                pytest.fail(f"compiled --headless export did not complete: {error}")
            assert completed.returncode == 0, completed.stdout
            assert output.is_file() and output.stat().st_size > 1_000
            assert re.search(r"mesh_hash=[0-9a-f]{16}\b", completed.stdout)
            assert "boundary_loops=1" in completed.stdout
            assert "euler=1" in completed.stdout
            exported.append(output)
        assert exported[0].read_bytes() == exported[1].read_bytes()
        mesh = _load_obj(exported[0])
        metrics = _mesh_metrics(mesh)
        assert 60 <= metrics["faces"] <= 64
        assert metrics["euler"] == source_metrics["euler"] == 1
        assert metrics["boundary_components"] == source_metrics["boundary_components"] == 1
        for actual, expected in zip(metrics["bounds"][:4], source_metrics["bounds"][:4]):
            # The framework uses weighted boundary planes, so boundary vertices
            # may move sub-millimetrically while the loop and disk topology stay fixed.
            assert math.isclose(actual, expected, rel_tol=0.0, abs_tol=1.0e-3)
        normal_rms, uv_rms = _nearest_source_attribute_rms(source, mesh)
        outputs[mode] = {
            "mesh": mesh,
            "metrics": metrics,
            "hash": hashlib.sha256(exported[0].read_bytes()).hexdigest(),
            "normal_rms": normal_rms,
            "uv_rms": uv_rms,
        }

    assert len({result["hash"] for result in outputs.values()}) == 3
    assert outputs["position"]["metrics"]["triangles"] != outputs["normal"]["metrics"]["triangles"]
    assert outputs["normal"]["metrics"]["triangles"] != outputs["uv"]["metrics"]["triangles"]
    assert outputs["normal"]["normal_rms"] < 0.85 * outputs["position"]["normal_rms"]
    assert outputs["uv"]["normal_rms"] <= 1.01 * outputs["normal"]["normal_rms"]
    assert outputs["uv"]["uv_rms"] < 0.90 * outputs["normal"]["uv_rms"]
