"""Deterministic numerical references for the four GAMES104 Piccolo tasks."""

from __future__ import annotations

import json
import math

import numpy as np


def identity_lut(size: int) -> np.ndarray:
    if size < 2:
        raise ValueError("a color LUT needs at least two samples per axis")
    values = np.linspace(0.0, 1.0, size, dtype=np.float64)
    cube = np.empty((size, size, size, 3), dtype=np.float64)
    for blue_index, blue in enumerate(values):
        for green_index, green in enumerate(values):
            for red_index, red in enumerate(values):
                cube[blue_index, green_index, red_index] = (red, green, blue)
    return flatten_lut(cube)


def flatten_lut(cube: np.ndarray) -> np.ndarray:
    values = np.asarray(cube, dtype=np.float64)
    if values.ndim != 4 or values.shape[-1] != 3:
        raise ValueError("cube must have shape [blue, green, red, 3]")
    blue, green, red, _ = values.shape
    if blue != green or green != red:
        raise ValueError("color LUT axes must have equal size")
    result = np.empty((green, blue * red, 3), dtype=np.float64)
    for blue_index in range(blue):
        result[:, blue_index * red : (blue_index + 1) * red] = values[blue_index]
    return result


def sample_flattened_lut(lut: np.ndarray, rgb) -> np.ndarray:
    image = np.asarray(lut, dtype=np.float64)
    if image.ndim != 3 or image.shape[-1] != 3:
        raise ValueError("flattened LUT must have three color channels")
    size = image.shape[0]
    if size < 2 or image.shape[1] != size * size:
        raise ValueError("flattened LUT width must equal height squared")
    coordinate = np.clip(np.asarray(rgb, dtype=np.float64), 0.0, 1.0) * (size - 1)
    low = np.floor(coordinate).astype(int)
    high = np.minimum(low + 1, size - 1)
    fraction = coordinate - low

    def fetch(red_index: int, green_index: int, blue_index: int) -> np.ndarray:
        return image[green_index, blue_index * size + red_index]

    result = np.zeros(3, dtype=np.float64)
    for blue_side, blue_index in enumerate((low[2], high[2])):
        blue_weight = (1.0 - fraction[2]) if blue_side == 0 else fraction[2]
        for green_side, green_index in enumerate((low[1], high[1])):
            green_weight = (1.0 - fraction[1]) if green_side == 0 else fraction[1]
            for red_side, red_index in enumerate((low[0], high[0])):
                red_weight = (1.0 - fraction[0]) if red_side == 0 else fraction[0]
                result += (
                    blue_weight
                    * green_weight
                    * red_weight
                    * fetch(red_index, green_index, blue_index)
                )
    return result


def _normalised_shortest_nlerp(first, second, ratio: float) -> np.ndarray:
    left = np.asarray(first, dtype=np.float64)
    right = np.asarray(second, dtype=np.float64)
    if np.dot(left, right) < 0.0:
        right = -right
    value = (1.0 - ratio) * left + ratio * right
    length = np.linalg.norm(value)
    if length <= 1e-15:
        return left / np.linalg.norm(left)
    return value / length


def blend_pose(pose_a, weights_a, pose_b, weights_b):
    if len(pose_a) != len(pose_b):
        raise ValueError("poses have different bone counts")
    first_weights = np.asarray(weights_a, dtype=np.float64)
    second_weights = np.asarray(weights_b, dtype=np.float64)
    if first_weights.shape != second_weights.shape or first_weights.shape != (len(pose_a),):
        raise ValueError("one blend weight is required per bone")
    blended = []
    accumulated = first_weights + second_weights
    for index, (first, second) in enumerate(zip(pose_a, pose_b)):
        total = accumulated[index]
        if total <= 1e-15:
            blended.append(
                {
                    "position": list(first["position"]),
                    "scale": list(first["scale"]),
                    "rotation": list(first["rotation"]),
                }
            )
            continue
        ratio = second_weights[index] / total
        position = (1.0 - ratio) * np.asarray(first["position"]) + ratio * np.asarray(second["position"])
        scale = (1.0 - ratio) * np.asarray(first["scale"]) + ratio * np.asarray(second["scale"])
        rotation = _normalised_shortest_nlerp(first["rotation"], second["rotation"], ratio)
        blended.append(
            {"position": position.tolist(), "scale": scale.tolist(), "rotation": rotation.tolist()}
        )
    return blended, accumulated.tolist()


class AnimationFSM:
    def __init__(self):
        self.state = "idle"

    @property
    def current_clip(self) -> str:
        if self.state in {"idle", "walk_run"}:
            return "idle_walk_run"
        if self.state.startswith("jump_start"):
            return "jump_start"
        if self.state.startswith("jump_loop"):
            return "jump_loop"
        if self.state.startswith("jump_end"):
            return "jump_stop"
        return self.state

    def update(self, signals) -> bool:
        previous = self.state
        moving = float(signals.get("speed", 0.0)) > 0.01
        jumping = bool(signals.get("jumping", False))
        finished = bool(signals.get("clip_finish", False))
        if self.state == "idle":
            if jumping:
                self.state = "jump_start_from_idle"
            elif moving:
                self.state = "walk_start"
        elif self.state == "walk_start":
            if jumping:
                self.state = "jump_start_from_walk_run"
            elif not moving:
                self.state = "walk_stop"
            elif finished:
                self.state = "walk_run"
        elif self.state == "walk_run":
            if jumping:
                self.state = "jump_start_from_walk_run"
            elif not moving:
                self.state = "walk_stop"
        elif self.state == "walk_stop":
            if jumping:
                self.state = "jump_start_from_idle"
            elif moving:
                self.state = "walk_start"
            elif finished:
                self.state = "idle"
        elif self.state == "jump_start_from_idle":
            if not jumping:
                self.state = "jump_end_from_idle"
            elif finished:
                self.state = "jump_loop_from_idle"
        elif self.state == "jump_loop_from_idle":
            if not jumping:
                self.state = "jump_end_from_idle"
        elif self.state == "jump_end_from_idle":
            if jumping:
                self.state = "jump_start_from_idle"
            elif finished:
                self.state = "walk_start" if moving else "idle"
        elif self.state == "jump_start_from_walk_run":
            if not jumping:
                self.state = "jump_end_from_walk_run"
            elif finished:
                self.state = "jump_loop_from_walk_run"
        elif self.state == "jump_loop_from_walk_run":
            if not jumping:
                self.state = "jump_end_from_walk_run"
        elif self.state == "jump_end_from_walk_run":
            if jumping:
                self.state = "jump_start_from_walk_run"
            elif finished:
                self.state = "walk_run" if moving else "idle"
        return self.state != previous


def sweep_and_slide(displacement, hit_distance, hit_normal) -> np.ndarray:
    movement = np.asarray(displacement, dtype=np.float64)
    length = np.linalg.norm(movement)
    if hit_distance is None or length <= 1e-15:
        return movement.copy()
    travel = min(max(float(hit_distance), 0.0), length)
    direction = movement / length
    travelled = direction * travel
    residual = movement - travelled
    normal = np.asarray(hit_normal, dtype=np.float64)
    normal_length = np.linalg.norm(normal)
    if normal_length <= 1e-15:
        return travelled
    normal /= normal_length
    slide = residual - np.dot(residual, normal) * normal
    return travelled + slide


def motor_reflection_schema():
    return {
        "m_move_speed": {"type": "float", "editable": True, "serialized": True},
        "m_jump_initial_speed": {"type": "float", "editable": True, "serialized": True},
        "m_move_acceleration": {"type": "float", "editable": True, "serialized": True},
    }


def serialize_motor(payload) -> str:
    allowed = motor_reflection_schema()
    unknown = set(payload) - set(allowed)
    if unknown:
        raise ValueError(f"unreflected motor fields: {sorted(unknown)}")
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)


def deserialize_motor(encoded: str):
    payload = json.loads(encoded)
    serialize_motor(payload)
    return payload


def calculate_jump_speed(payload, gravity: float) -> float:
    del gravity
    return float(payload["m_jump_initial_speed"])
