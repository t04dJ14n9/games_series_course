"""Minimal glTF 2.0 animation and metallic-roughness PBR reference."""

from __future__ import annotations

import base64
import json
import math
from pathlib import Path
from typing import Any

import numpy as np


_COMPONENT_TYPES = {
    5120: np.dtype("i1"),
    5121: np.dtype("u1"),
    5122: np.dtype("<i2"),
    5123: np.dtype("<u2"),
    5125: np.dtype("<u4"),
    5126: np.dtype("<f4"),
}
_TYPE_WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _load_uri(root: Path, uri: str) -> bytes:
    if uri.startswith("data:"):
        return base64.b64decode(uri.split(",", 1)[1])
    return (root / uri).read_bytes()


def _accessor(document: dict[str, Any], buffers: list[bytes], index: int) -> np.ndarray:
    accessor = document["accessors"][index]
    view = document["bufferViews"][accessor["bufferView"]]
    dtype = _COMPONENT_TYPES[accessor["componentType"]]
    width = _TYPE_WIDTHS[accessor["type"]]
    offset = int(view.get("byteOffset", 0)) + int(accessor.get("byteOffset", 0))
    stride = int(view.get("byteStride", 0)) or dtype.itemsize * width
    count = int(accessor["count"])
    raw = buffers[int(view["buffer"])]
    if stride == dtype.itemsize * width:
        result = np.frombuffer(raw, dtype=dtype, count=count * width, offset=offset)
        result = result.reshape(count, width)
    else:
        result = np.ndarray(
            (count, width),
            dtype=dtype,
            buffer=raw,
            offset=offset,
            strides=(stride, dtype.itemsize),
        )
    result = np.array(result, copy=True)
    if accessor.get("normalized") and dtype.kind in "iu":
        info = np.iinfo(dtype)
        if dtype.kind == "u":
            result = result.astype(np.float64) / info.max
        else:
            result = np.maximum(result.astype(np.float64) / info.max, -1.0)
    return result[:, 0] if width == 1 else result


def _matrix_rotation(matrix: np.ndarray) -> np.ndarray:
    """Convert a proper 3x3 rotation matrix to an x,y,z,w quaternion."""

    trace = float(np.trace(matrix))
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        q = np.array(
            [
                (matrix[2, 1] - matrix[1, 2]) / s,
                (matrix[0, 2] - matrix[2, 0]) / s,
                (matrix[1, 0] - matrix[0, 1]) / s,
                0.25 * s,
            ]
        )
    else:
        axis = int(np.argmax(np.diag(matrix)))
        nxt = (axis + 1) % 3
        last = (axis + 2) % 3
        s = math.sqrt(max(1e-30, 1.0 + matrix[axis, axis] - matrix[nxt, nxt] - matrix[last, last])) * 2.0
        q = np.zeros(4)
        q[axis] = 0.25 * s
        q[nxt] = (matrix[nxt, axis] + matrix[axis, nxt]) / s
        q[last] = (matrix[last, axis] + matrix[axis, last]) / s
        q[3] = (matrix[last, nxt] - matrix[nxt, last]) / s
    return q / np.linalg.norm(q)


def load_asset(path: str | Path) -> dict[str, Any]:
    """Load the portions of a .gltf asset needed for deterministic animation."""

    path = Path(path)
    document = json.loads(path.read_text(encoding="utf-8"))
    buffers = [_load_uri(path.parent, item["uri"]) for item in document.get("buffers", [])]
    node_count = len(document.get("nodes", []))
    translations = np.zeros((node_count, 3), dtype=np.float64)
    rotations = np.zeros((node_count, 4), dtype=np.float64)
    rotations[:, 3] = 1.0
    scales = np.ones((node_count, 3), dtype=np.float64)
    for index, node in enumerate(document.get("nodes", [])):
        if "translation" in node:
            translations[index] = node["translation"]
        if "rotation" in node:
            rotations[index] = np.asarray(node["rotation"], dtype=np.float64)
            rotations[index] /= np.linalg.norm(rotations[index])
        if "scale" in node:
            scales[index] = node["scale"]
        if "matrix" in node:
            matrix = np.asarray(node["matrix"], dtype=np.float64).reshape(4, 4, order="F")
            translations[index] = matrix[:3, 3]
            scales[index] = np.linalg.norm(matrix[:3, :3], axis=0)
            rotations[index] = _matrix_rotation(matrix[:3, :3] / scales[index])

    animations: list[dict[str, Any]] = []
    duration = 0.0
    for animation in document.get("animations", []):
        samplers = []
        for sampler in animation["samplers"]:
            inputs = np.asarray(_accessor(document, buffers, sampler["input"]), dtype=np.float64)
            outputs = np.asarray(_accessor(document, buffers, sampler["output"]), dtype=np.float64)
            duration = max(duration, float(inputs[-1]))
            samplers.append(
                {
                    "inputs": inputs,
                    "outputs": outputs,
                    "interpolation": sampler.get("interpolation", "LINEAR"),
                }
            )
        animations.append({"samplers": samplers, "channels": animation["channels"]})

    return {
        "document": document,
        "animation_count": len(animations),
        "node_count": node_count,
        "duration": duration,
        "translations": translations,
        "rotations": rotations,
        "scales": scales,
        "animations": animations,
    }


def _slerp(first: np.ndarray, second: np.ndarray, amount: float) -> np.ndarray:
    dot = float(np.dot(first, second))
    if dot < 0.0:
        second = -second
        dot = -dot
    if dot > 0.9995:
        result = first + amount * (second - first)
        return result / np.linalg.norm(result)
    theta = math.acos(np.clip(dot, -1.0, 1.0))
    result = (
        math.sin((1.0 - amount) * theta) * first
        + math.sin(amount * theta) * second
    ) / math.sin(theta)
    return result / np.linalg.norm(result)


def sample_animation(asset: dict[str, Any], *, animation: int, time: float) -> dict[str, np.ndarray]:
    """Sample LINEAR/STEP glTF channels, wrapping exactly at animation end."""

    selected = asset["animations"][animation]
    translations = np.array(asset["translations"], copy=True)
    rotations = np.array(asset["rotations"], copy=True)
    scales = np.array(asset["scales"], copy=True)
    duration = float(asset["duration"])
    sample_time = float(time % duration) if duration > 0.0 else 0.0

    for channel in selected["channels"]:
        sampler = selected["samplers"][channel["sampler"]]
        inputs = sampler["inputs"]
        outputs = sampler["outputs"]
        upper = int(np.searchsorted(inputs, sample_time, side="right"))
        if upper == 0:
            lower = upper = 0
            amount = 0.0
        elif upper >= len(inputs):
            lower = upper = len(inputs) - 1
            amount = 0.0
        else:
            lower = upper - 1
            span = float(inputs[upper] - inputs[lower])
            amount = 0.0 if span == 0.0 else float((sample_time - inputs[lower]) / span)
        if sampler["interpolation"] == "STEP":
            amount = 0.0
        value = outputs[lower]
        path = channel["target"]["path"]
        node = int(channel["target"]["node"])
        if lower != upper:
            if path == "rotation":
                value = _slerp(outputs[lower], outputs[upper], amount)
            else:
                value = outputs[lower] * (1.0 - amount) + outputs[upper] * amount
        if path == "translation":
            translations[node] = value
        elif path == "rotation":
            rotations[node] = value / np.linalg.norm(value)
        elif path == "scale":
            scales[node] = value

    return {"translations": translations, "rotations": rotations, "scales": scales}


def _normal(vector: np.ndarray) -> np.ndarray:
    length = np.linalg.norm(vector)
    if length <= 1e-30:
        raise ValueError("cannot normalize a zero vector")
    return vector / length


def tangent_space_normal(
    *,
    geometric_normal: list[float] | np.ndarray,
    tangent: list[float] | np.ndarray,
    sampled_normal: list[float] | np.ndarray,
) -> np.ndarray:
    normal = _normal(np.asarray(geometric_normal, dtype=np.float64))
    tangent = np.asarray(tangent, dtype=np.float64)
    tangent_xyz = _normal(tangent[:3] - normal * np.dot(normal, tangent[:3]))
    bitangent = _normal(np.cross(normal, tangent_xyz)) * tangent[3]
    mapped = np.asarray(sampled_normal, dtype=np.float64) * 2.0 - 1.0
    return _normal(tangent_xyz * mapped[0] + bitangent * mapped[1] + normal * mapped[2])


def metallic_roughness_pbr(
    *,
    normal: list[float] | np.ndarray,
    view: list[float] | np.ndarray,
    light: list[float] | np.ndarray,
    base_color: list[float] | np.ndarray,
    metallic: float,
    roughness: float,
    radiance: list[float] | np.ndarray,
) -> np.ndarray:
    """Evaluate the glTF metallic-roughness Cook-Torrance direct-light BRDF."""

    n = _normal(np.asarray(normal, dtype=np.float64))
    v = _normal(np.asarray(view, dtype=np.float64))
    l = _normal(np.asarray(light, dtype=np.float64))
    h = _normal(v + l)
    base = np.clip(np.asarray(base_color, dtype=np.float64), 0.0, None)
    metallic = float(np.clip(metallic, 0.0, 1.0))
    roughness = float(np.clip(roughness, 0.04, 1.0))
    ndotl = max(float(np.dot(n, l)), 0.0)
    ndotv = max(float(np.dot(n, v)), 1e-6)
    ndoth = max(float(np.dot(n, h)), 0.0)
    vdoth = max(float(np.dot(v, h)), 0.0)
    alpha2 = roughness**4
    denominator = ndoth * ndoth * (alpha2 - 1.0) + 1.0
    distribution = alpha2 / (math.pi * denominator * denominator + 1e-12)
    k = (roughness + 1.0) ** 2 / 8.0
    geometry_v = ndotv / (ndotv * (1.0 - k) + k)
    geometry_l = ndotl / (ndotl * (1.0 - k) + k + 1e-12)
    f0 = 0.04 * (1.0 - metallic) + base * metallic
    fresnel = f0 + (1.0 - f0) * (1.0 - vdoth) ** 5
    specular = distribution * geometry_v * geometry_l * fresnel / max(4.0 * ndotv * ndotl, 1e-6)
    diffuse = (1.0 - fresnel) * (1.0 - metallic) * base / math.pi
    return np.maximum((diffuse + specular) * np.asarray(radiance) * ndotl, 0.0)
