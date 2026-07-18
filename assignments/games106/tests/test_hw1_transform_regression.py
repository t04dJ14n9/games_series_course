"""Regression gate for HW1's animated model/view tangent-frame transform."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
VERTEX_SHADER = (
    ROOT
    / "assignments/games106/vulkan/data/homework/shaders/glsl/homework1/mesh.vert"
)


def test_animated_model_transform_moves_position_normal_and_tangent_together() -> None:
    text = VERTEX_SHADER.read_text(encoding="utf-8")
    for token in (
        "worldPosition = primitive.model * vec4(inPos",
        "viewPosition = uboScene.view * worldPosition",
        "transpose(inverse(mat3(modelView)))",
        "mat3(modelView) * inTangent.xyz",
        "lightPositionView - viewPosition.xyz",
        "cameraPositionView - viewPosition.xyz",
    ):
        assert token in text
    assert "uboScene.view * vec4(inPos" not in text
