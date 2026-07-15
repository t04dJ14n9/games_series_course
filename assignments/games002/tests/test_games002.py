"""Behavior and artifact tests for the four public GAMES002 assignments."""

from __future__ import annotations

import json
import math
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


COURSE = Path(__file__).resolve().parents[1]
ROOT = COURSE.parents[1]


def run(command: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_hw1_creates_and_copies_exactly_100_named_files():
    script = COURSE / "hw1-file-automation" / "run.sh"
    assert script.is_file(), script
    executable_lines = [
        line
        for line in script.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    assert len(executable_lines) <= 20

    with tempfile.TemporaryDirectory() as temporary:
        workspace = Path(temporary)
        completed = run(["bash", str(script)], cwd=workspace)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        expected = [f"file{index:02d}.txt" for index in range(100)]
        assert sorted(path.name for path in workspace.glob("file*.txt")) == expected
        assert sorted(path.name for path in (workspace / "copied").glob("*.txt")) == expected
        for name in expected:
            assert (workspace / name).read_text(encoding="utf-8").strip() == name
            assert (workspace / "copied" / name).read_bytes() == (workspace / name).read_bytes()


def test_hw1_includes_a_powershell_equivalent():
    script = COURSE / "hw1-file-automation" / "run.ps1"
    assert script.is_file(), script
    source = script.read_text(encoding="utf-8")
    assert "copied" in source
    assert "00" in source or "D2" in source
    if executable := shutil.which("pwsh"):
        with tempfile.TemporaryDirectory() as temporary:
            completed = run(
                [executable, "-NoProfile", "-File", str(script)], cwd=Path(temporary)
            )
            assert completed.returncode == 0, completed.stdout + completed.stderr


def test_hw1_documents_the_complete_cmd_diff_filter_pipeline():
    readme = (COURSE / "hw1-file-automation" / "README.md").read_text(encoding="utf-8")
    assert 'fc code1.cpp code2.cpp | findstr /L /C:"std::vector"' in readme


def test_hw2_cmake_benchmark_produces_equal_sorted_results():
    source = COURSE / "hw2-build-and-benchmark"
    assert (source / "CMakeLists.txt").is_file()
    with tempfile.TemporaryDirectory() as temporary:
        build = Path(temporary) / "build"
        configured = run(["cmake", "-S", str(source), "-B", str(build)])
        assert configured.returncode == 0, configured.stdout + configured.stderr
        compiled = run(["cmake", "--build", str(build), "--parallel", "2"])
        assert compiled.returncode == 0, compiled.stdout + compiled.stderr
        binary = build / "sort_benchmark"
        benchmark = run(
            [str(binary), "--size", "20000", "--seed", "20240715", "--json"]
        )
        assert benchmark.returncode == 0, benchmark.stdout + benchmark.stderr
        payload = json.loads(benchmark.stdout)
        assert payload["size"] == 20000
        assert payload["seed"] == 20240715
        assert payload["equal"] is True
        assert payload["custom_sorted"] is True
        assert payload["standard_sorted"] is True
        assert payload["custom_ms"] >= 0
        assert payload["standard_ms"] >= 0


def _mesh_counts(path: Path) -> tuple[int, int]:
    vertices = 0
    faces: list[list[int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            vertices += 1
        elif line.startswith("f "):
            face = [int(token.split("/")[0]) for token in line.split()[1:]]
            assert len(face) == 3
            faces.append(face)
    assert vertices > 0
    assert faces
    assert all(1 <= index <= vertices for face in faces for index in face)
    return vertices, len(faces)


def _assert_rejected_output(completed: subprocess.CompletedProcess) -> None:
    assert completed.returncode != 0
    assert "canonical results directory" in completed.stderr


def test_hw4_rejects_arbitrary_occupied_and_symlink_outputs_without_data_loss():
    source_script = COURSE / "hw4-physics-animation-report" / "simulate.py"
    with tempfile.TemporaryDirectory() as temporary:
        sandbox = Path(temporary)
        copied_project = sandbox / "project"
        copied_project.mkdir()
        copied_script = copied_project / "simulate.py"
        shutil.copy2(source_script, copied_script)

        occupied = sandbox / "occupied"
        occupied.mkdir()
        occupied_sentinel = occupied / "unrelated.txt"
        occupied_sentinel.write_text("preserve occupied data", encoding="utf-8")
        completed = run(["python3", str(copied_script), "--output", str(occupied)])
        _assert_rejected_output(completed)
        assert occupied_sentinel.read_text(encoding="utf-8") == "preserve occupied data"

        target = sandbox / "symlink-target"
        target.mkdir()
        target_sentinel = target / "unrelated.txt"
        target_sentinel.write_text("preserve symlink target", encoding="utf-8")
        linked_output = sandbox / "linked-output"
        linked_output.symlink_to(target, target_is_directory=True)
        completed = run(["python3", str(copied_script), "--output", str(linked_output)])
        _assert_rejected_output(completed)
        assert linked_output.is_symlink()
        assert target_sentinel.read_text(encoding="utf-8") == "preserve symlink target"


def test_hw4_output_validator_rejects_root_and_project_directories():
    source_script = COURSE / "hw4-physics-animation-report" / "simulate.py"
    with tempfile.TemporaryDirectory() as temporary:
        copied_project = Path(temporary) / "project"
        copied_project.mkdir()
        copied_script = copied_project / "simulate.py"
        shutil.copy2(source_script, copied_script)

        project_sentinel = copied_project / "unrelated.txt"
        project_sentinel.write_text("preserve project data", encoding="utf-8")
        completed = run(
            ["python3", str(copied_script), "--output", str(copied_project)]
        )
        _assert_rejected_output(completed)
        assert copied_script.is_file()
        assert project_sentinel.read_text(encoding="utf-8") == "preserve project data"

        namespace = runpy.run_path(str(copied_script))
        validator = namespace.get("validate_output_path")
        assert callable(validator), "simulate.py must expose output-path validation"
        # Exercise the pure boundary for '/' rather than risking a destructive
        # regression test that launches a subprocess against the host root.
        for candidate in (Path(copied_project.anchor), copied_project):
            try:
                validator(candidate)
            except ValueError as error:
                assert "canonical results directory" in str(error)
            else:
                raise AssertionError(f"dangerous output path was accepted: {candidate}")


def test_hw4_canonical_cleanup_preserves_unknown_files_and_symlink_targets():
    source_script = COURSE / "hw4-physics-animation-report" / "simulate.py"
    with tempfile.TemporaryDirectory() as temporary:
        sandbox = Path(temporary)
        copied_project = sandbox / "project"
        copied_project.mkdir()
        copied_script = copied_project / "simulate.py"
        shutil.copy2(source_script, copied_script)

        results = copied_project / "results"
        results.mkdir()
        root_sentinel = results / "unrelated.txt"
        root_sentinel.write_text("preserve results data", encoding="utf-8")
        unknown_directory = results / "unrelated-directory"
        unknown_directory.mkdir()
        nested_sentinel = unknown_directory / "sentinel.txt"
        nested_sentinel.write_text("preserve nested data", encoding="utf-8")

        target = sandbox / "external-frame-target"
        target.mkdir()
        target_sentinel = target / "sentinel.txt"
        target_sentinel.write_text("do not follow generated-child symlink", encoding="utf-8")
        (results / "frames").symlink_to(target, target_is_directory=True)

        completed = run(["python3", str(copied_script)])
        assert completed.returncode == 0, completed.stdout + completed.stderr
        assert root_sentinel.read_text(encoding="utf-8") == "preserve results data"
        assert nested_sentinel.read_text(encoding="utf-8") == "preserve nested data"
        assert target_sentinel.read_text(encoding="utf-8") == "do not follow generated-child symlink"
        assert (results / "frames").is_dir()
        assert not (results / "frames").is_symlink()


def _canonical_artifact_hash(project: Path, *inputs: str) -> str:
    script = COURSE / "artifact_hash.py"
    assert script.is_file(), script
    completed = run(
        ["python3", str(script), "--root", str(project), *inputs], cwd=ROOT
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    digest = completed.stdout.strip()
    assert len(digest) == 64
    assert all(character in "0123456789abcdef" for character in digest)
    return digest


def _validate_pvd(results: Path, vtk_frames: list[Path]) -> None:
    root = ET.parse(results / "sequence.pvd").getroot()
    datasets = root.findall("./Collection/DataSet")
    assert len(datasets) == 72
    times = [float(dataset.attrib["timestep"]) for dataset in datasets]
    assert all(math.isfinite(value) for value in times)
    assert all(first < second for first, second in zip(times, times[1:]))

    result_root = results.resolve()
    references: list[Path] = []
    for dataset in datasets:
        relative = Path(dataset.attrib["file"])
        assert not relative.is_absolute()
        assert relative.parts
        assert all(part not in ("", ".", "..") for part in relative.parts)
        referenced = (results / relative).resolve()
        assert referenced.is_relative_to(result_root)
        assert referenced.is_file()
        references.append(referenced)
    assert references == [path.resolve() for path in vtk_frames]


def _validate_vtk_polydata(path: Path) -> None:
    lines = path.read_text(encoding="ascii").splitlines()
    assert lines[0] == "# vtk DataFile Version 3.0"
    assert lines[2:4] == ["ASCII", "DATASET POLYDATA"]
    cursor = 4

    point_header = lines[cursor].split()
    assert point_header == ["POINTS", "226", "float"]
    point_count = int(point_header[1])
    cursor += 1
    points = []
    for line in lines[cursor : cursor + point_count]:
        point = [float(value) for value in line.split()]
        assert len(point) == 3 and all(math.isfinite(value) for value in point)
        points.append(point)
    cursor += point_count

    polygon_header = lines[cursor].split()
    assert polygon_header == ["POLYGONS", "442", "1768"]
    polygon_count = int(polygon_header[1])
    cursor += 1
    for line in lines[cursor : cursor + polygon_count]:
        fields = [int(value) for value in line.split()]
        assert fields[0] == 3 and len(fields) == 4
        assert all(0 <= index < point_count for index in fields[1:])
    cursor += polygon_count

    assert lines[cursor] == f"POINT_DATA {point_count}"
    assert lines[cursor + 1] == "SCALARS speed float 1"
    assert lines[cursor + 2] == "LOOKUP_TABLE default"
    cursor += 3
    speeds = [float(lines[cursor + index]) for index in range(point_count)]
    assert all(math.isfinite(value) and value >= 0 for value in speeds)
    cursor += point_count

    assert lines[cursor] == "VECTORS velocity float"
    cursor += 1
    for line in lines[cursor : cursor + point_count]:
        vector = [float(value) for value in line.split()]
        assert len(vector) == 3 and all(math.isfinite(value) for value in vector)
    cursor += point_count
    assert cursor == len(lines)


def test_hw3_produces_two_valid_bunny_face_bands_and_renders(tmp_path: Path):
    project = COURSE / "hw3-mesh-simplification"
    script = project / "simplify.py"
    source = project / "results" / "bunny-high.obj"
    output = tmp_path / "bunny-results"
    assert script.is_file(), script
    assert source.is_file(), source
    completed = run(
        [
            "python3",
            str(script),
            "--source",
            str(source),
            "--output",
            str(output),
            "--verify",
        ]
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    low = output / "bunny-low.obj"
    high = output / "bunny-high.obj"
    _, low_faces = _mesh_counts(low)
    _, high_faces = _mesh_counts(high)
    assert 100 <= low_faces <= 1000
    assert 1000 <= high_faces <= 10000
    assert low_faces < high_faces
    for render in ("bunny-low.png", "bunny-high.png"):
        payload = (output / render).read_bytes()
        assert payload.startswith(b"\x89PNG\r\n\x1a\n")
        assert len(payload) > 10_000


def test_hw4_physics_sequence_video_and_report_are_reproducible():
    project = COURSE / "hw4-physics-animation-report"
    build = project / "build.sh"
    assert build.is_file(), build
    results = project / "results"
    results.mkdir(exist_ok=True)
    sentinel = results / "unrelated-test-sentinel.txt"
    sentinel.write_text("preserve build caller data", encoding="utf-8")
    try:
        completed = run(["bash", str(build)], cwd=project)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        assert sentinel.read_text(encoding="utf-8") == "preserve build caller data"
    finally:
        sentinel.unlink(missing_ok=True)

    png_frames = sorted((results / "frames").glob("frame-*.png"))
    vtk_frames = sorted((results / "vtk").glob("frame-*.vtk"))
    assert len(png_frames) == 72
    assert len(vtk_frames) == 72
    _validate_pvd(results, vtk_frames)
    for vtk_frame in vtk_frames:
        _validate_vtk_polydata(vtk_frame)

    metrics = json.loads((results / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["frames"] == len(png_frames)
    assert math.isfinite(metrics["max_energy"])
    assert math.isfinite(metrics["final_energy"])
    assert metrics["max_penetration"] <= 1e-9

    video = results / "physics-animation.mp4"
    assert video.stat().st_size > 20_000
    ffprobe = shutil.which("ffprobe")
    assert ffprobe is not None, "ffprobe is required for authoritative video verification"
    probed = run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=nb_frames,width,height",
            "-of",
            "json",
            str(video),
        ]
    )
    assert probed.returncode == 0, probed.stdout + probed.stderr
    stream = json.loads(probed.stdout)["streams"][0]
    assert int(stream["width"]) == 640
    assert int(stream["height"]) == 360
    assert int(stream["nb_frames"]) == 72

    report = project / "report.pdf"
    assert report.stat().st_size > 20_000
    pdfinfo = shutil.which("pdfinfo")
    assert pdfinfo is not None, "pdfinfo is required for authoritative report verification"
    inspected = run([pdfinfo, str(report)])
    assert inspected.returncode == 0, inspected.stdout + inspected.stderr
    pages = next(
        int(line.split(":", 1)[1])
        for line in inspected.stdout.splitlines()
        if line.startswith("Pages:")
    )
    assert pages >= 3


def test_hw4_two_builds_have_identical_canonical_path_content_hashes():
    project = COURSE / "hw4-physics-animation-report"
    build = project / "build.sh"
    first_build = run(["bash", str(build)], cwd=project)
    assert first_build.returncode == 0, first_build.stdout + first_build.stderr
    first_hash = _canonical_artifact_hash(project, "results", "report.pdf")
    second_build = run(["bash", str(build)], cwd=project)
    assert second_build.returncode == 0, second_build.stdout + second_build.stderr
    second_hash = _canonical_artifact_hash(project, "results", "report.pdf")
    assert first_hash == second_hash
