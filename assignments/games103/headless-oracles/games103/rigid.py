"""Rigid-body integration and impulse contact in the course's wxyz convention."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _normalized(value: np.ndarray) -> np.ndarray:
    value = np.asarray(value, dtype=float)
    length = float(np.linalg.norm(value))
    if length <= 1e-15:
        raise ValueError("cannot normalize a zero vector")
    return value / length


def _quaternion_multiply(left: np.ndarray, right: np.ndarray) -> np.ndarray:
    w1, x1, y1, z1 = left
    w2, x2, y2, z2 = right
    return np.array(
        [
            w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
            w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
            w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
        ],
        dtype=float,
    )


def _rotation_matrix(quaternion: np.ndarray) -> np.ndarray:
    w, x, y, z = _normalized(quaternion)
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ],
        dtype=float,
    )


def _orientation_step(orientation: np.ndarray, omega: np.ndarray, dt: float) -> np.ndarray:
    speed = float(np.linalg.norm(omega))
    if speed <= 1e-15:
        return _normalized(orientation)
    half_angle = 0.5 * speed * dt
    delta = np.concatenate(([np.cos(half_angle)], np.sin(half_angle) * omega / speed))
    return _normalized(_quaternion_multiply(delta, orientation))


def integrate(
    position: np.ndarray,
    orientation: np.ndarray,
    linear_velocity: np.ndarray,
    angular_velocity: np.ndarray,
    *,
    dt: float,
    gravity: np.ndarray,
    linear_decay: float,
    angular_decay: float,
    launched: bool,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Advance one fixed step using velocity-first (semi-implicit) translation.

    The starter spins the model before launch, so orientation is advanced even while
    translation is waiting for the launch input.
    """

    position = np.asarray(position, dtype=float).copy()
    orientation = np.asarray(orientation, dtype=float).copy()
    velocity = np.asarray(linear_velocity, dtype=float).copy()
    omega = np.asarray(angular_velocity, dtype=float).copy()
    gravity = np.asarray(gravity, dtype=float)
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    if launched:
        velocity = (velocity + gravity * dt) * float(linear_decay)
        position += velocity * dt
    orientation = _orientation_step(orientation, omega, dt)
    omega *= float(angular_decay)
    return position, orientation, velocity, omega


@dataclass(frozen=True)
class CollisionResponse:
    linear_velocity: np.ndarray
    angular_velocity: np.ndarray
    contact_count: int
    contact_point: np.ndarray
    normal_impulse: float
    friction_impulse: float


def resolve_plane_collision(
    *,
    body_vertices: np.ndarray,
    position: np.ndarray,
    orientation: np.ndarray,
    linear_velocity: np.ndarray,
    angular_velocity: np.ndarray,
    mass: float,
    inertia_body: np.ndarray,
    plane_normal: np.ndarray,
    plane_offset: float,
    restitution: float,
    friction: float,
) -> CollisionResponse:
    """Apply one averaged contact impulse for vertices behind a plane."""

    if mass <= 0.0:
        raise ValueError("mass must be positive")
    normal = _normalized(plane_normal)
    rotation = _rotation_matrix(orientation)
    position = np.asarray(position, dtype=float)
    world_vertices = np.asarray(body_vertices, dtype=float) @ rotation.T + position
    signed_distance = world_vertices @ normal - float(plane_offset)
    contacts = world_vertices[signed_distance < 0.0]
    velocity = np.asarray(linear_velocity, dtype=float).copy()
    omega = np.asarray(angular_velocity, dtype=float).copy()
    if len(contacts) == 0:
        return CollisionResponse(velocity, omega, 0, np.zeros(3), 0.0, 0.0)

    contact = np.mean(contacts, axis=0)
    arm = contact - position
    inertia_world = rotation @ np.asarray(inertia_body, dtype=float) @ rotation.T
    inverse_inertia = np.linalg.inv(inertia_world)
    contact_velocity = velocity + np.cross(omega, arm)
    normal_speed = float(np.dot(contact_velocity, normal))
    normal_impulse = 0.0
    friction_impulse = 0.0
    if normal_speed < 0.0:
        rotational = np.cross(inverse_inertia @ np.cross(arm, normal), arm)
        denominator = 1.0 / mass + float(np.dot(normal, rotational))
        normal_impulse = -(1.0 + float(restitution)) * normal_speed / denominator
        impulse = normal_impulse * normal
        velocity += impulse / mass
        omega += inverse_inertia @ np.cross(arm, impulse)

        post_contact_velocity = velocity + np.cross(omega, arm)
        tangent_velocity = post_contact_velocity - np.dot(post_contact_velocity, normal) * normal
        tangent_speed = float(np.linalg.norm(tangent_velocity))
        if friction > 0.0 and tangent_speed > 1e-15:
            tangent = tangent_velocity / tangent_speed
            rotational_tangent = np.cross(
                inverse_inertia @ np.cross(arm, tangent), arm
            )
            tangent_denominator = 1.0 / mass + float(
                np.dot(tangent, rotational_tangent)
            )
            unconstrained = tangent_speed / tangent_denominator
            friction_impulse = min(unconstrained, float(friction) * normal_impulse)
            tangent_impulse = -friction_impulse * tangent
            velocity += tangent_impulse / mass
            omega += inverse_inertia @ np.cross(arm, tangent_impulse)

    return CollisionResponse(
        velocity,
        omega,
        int(len(contacts)),
        contact,
        float(normal_impulse),
        float(friction_impulse),
    )
