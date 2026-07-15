"""Regression checks for browser-only GAMES202 integration failures.

The numerical acceptance suite exercises each algorithm independently.  These
checks cover the wiring that only becomes visible in the original WebGL lanes:
coordinate spaces, the directional-light camera, and the face-expanded PRT
transport file emitted by the official C++ precomputation tool.
"""

from pathlib import Path


COURSE = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (COURSE / relative).read_text(encoding="utf-8")


def test_hw0_phong_shades_in_world_space() -> None:
    vertex_shader = _read("hw0/webgl/src/shaders/phongShader/vertex.glsl")
    embedded_shaders = _read("hw0/webgl/src/shaders/InternalShader.js")
    material = _read("hw0/webgl/src/materials/Material.js")
    renderer = _read("hw0/webgl/src/renderers/MeshRender.js")

    for source in (vertex_shader, embedded_shaders):
        assert "uniform mat4 uModelMatrix" in source
        assert "uModelMatrix * vec4(aVertexPosition, 1.0)" in source
        assert "uModelMatrix * vec4(aNormalPosition, 0.0)" in source
    assert "'uModelMatrix'" in material
    assert "uniforms.uModelMatrix" in renderer


def test_hw1_directional_light_builds_a_real_light_mvp() -> None:
    light = _read("hw1/webgl/src/lights/DirectionalLight.js")
    fragment_shader = _read("hw1/webgl/src/shaders/phongShader/phongFragment.glsl")

    for operation in ("mat4.translate", "mat4.scale", "mat4.lookAt", "mat4.ortho"):
        assert operation in light
    assert "uLightPos - vFragPos" in fragment_shader
    assert "blinnPhong(float visibility)" in fragment_shader
    assert "ambient + visibility *" in fragment_shader


def test_hw0_and_hw1_wait_for_mtl_texture_images() -> None:
    for loader_path in (
        "hw0/webgl/src/loads/loadOBJ.js",
        "hw1/webgl/src/loads/loadOBJ.js",
    ):
        loader = _read(loader_path)
        assert "waitForTextureImage" in loader
        assert "await waitForTextureImage" in loader
        assert "image.complete" in loader


def test_hw2_accepts_official_face_expanded_transport_records() -> None:
    engine = _read("hw2/viewer/src/engine.js")
    transport = COURSE / "hw2/viewer/assets/cubemap/GraceCathedral/transport.txt"
    values = transport.read_text(encoding="utf-8").split()
    declared_vertices = int(values[0])
    face_expanded_records = (len(values) - 1) // 9

    assert declared_vertices == 1016
    assert face_expanded_records == 6000
    assert "transportValues.length % 9" in engine
    assert "faceExpandedCount" in engine
