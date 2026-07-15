"""Small deterministic bond-based elastic reference for the final scene."""

from __future__ import annotations

import math

import numpy as np


def _points(values, name: str) -> np.ndarray:
    array = np.asarray(values, dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 3:
        raise ValueError(f"{name} must have shape [particle, 3]")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} contains non-finite values")
    return array.copy()


def radius_bonds(rest_positions, horizon: float) -> np.ndarray:
    """Build undirected bonds `[i, j, rest_length]` within a horizon."""

    points = _points(rest_positions, "rest_positions")
    if not math.isfinite(horizon) or horizon <= 0.0:
        raise ValueError("horizon must be finite and positive")
    bonds: list[tuple[float, float, float]] = []
    for first in range(len(points)):
        for second in range(first + 1, len(points)):
            length = float(np.linalg.norm(points[second] - points[first]))
            if 1e-15 < length <= horizon + 1e-12:
                bonds.append((float(first), float(second), length))
    if not bonds:
        return np.empty((0, 3), dtype=np.float64)
    return np.asarray(bonds, dtype=np.float64)


def _checked_bonds(bonds, particle_count: int) -> np.ndarray:
    array = np.asarray(bonds, dtype=np.float64)
    if array.size == 0:
        return np.empty((0, 3), dtype=np.float64)
    if array.ndim != 2 or array.shape[1] != 3 or not np.isfinite(array).all():
        raise ValueError("bonds must have shape [bond, 3]")
    indices = array[:, :2]
    if np.any(indices != np.floor(indices)) or np.any(indices < 0) or np.any(indices >= particle_count):
        raise ValueError("bond particle index is out of range")
    if np.any(indices[:, 0] >= indices[:, 1]) or np.any(array[:, 2] <= 0.0):
        raise ValueError("bonds must be ordered, non-self pairs with positive rest length")
    return array.copy()


def _elastic_forces(positions: np.ndarray, bonds: np.ndarray, stiffness: float):
    forces = np.zeros_like(positions)
    energy = 0.0
    for first_value, second_value, rest_length in bonds:
        first = int(first_value)
        second = int(second_value)
        delta = positions[second] - positions[first]
        length = float(np.linalg.norm(delta))
        if length <= 1e-15:
            continue
        extension = length - rest_length
        pair_force = stiffness * extension * (delta / length)
        # Equal and opposite updates make internal linear momentum exactly pairwise.
        forces[first] += pair_force
        forces[second] -= pair_force
        energy += 0.5 * stiffness * extension * extension
    return forces, energy


def _floor_response(
    positions: np.ndarray,
    velocities: np.ndarray,
    floor_y: float,
    restitution: float,
    friction: float,
) -> np.ndarray:
    penetrating = positions[:, 1] < floor_y
    if not np.any(penetrating):
        return penetrating
    positions[penetrating, 1] = floor_y
    _impact_response(velocities, penetrating, restitution, friction)
    return penetrating


def _impact_response(
    velocities: np.ndarray,
    impacted: np.ndarray,
    restitution: float,
    friction: float,
) -> None:
    """Apply normal restitution and tangential friction once to an impact."""

    falling = impacted & (velocities[:, 1] < 0.0)
    velocities[falling, 1] *= -restitution
    tangent_factor = max(0.0, 1.0 - friction)
    velocities[impacted, 0] *= tangent_factor
    velocities[impacted, 2] *= tangent_factor


def simulate(
    positions,
    velocities,
    *,
    rest_positions,
    bonds,
    steps: int,
    dt: float,
    stiffness: float,
    damping: float,
    gravity,
    floor_y: float,
    restitution: float = 0.0,
    friction: float = 0.0,
):
    """Integrate unit-mass central bonds with velocity Verlet.

    The undamped, collision-free path is symplectic and uses pairwise equal and
    opposite forces. Damping is an exponential velocity decay. Floor response
    performs projection, normal restitution, and tangential friction.
    """

    current = _points(positions, "positions")
    velocity = _points(velocities, "velocities")
    rest = _points(rest_positions, "rest_positions")
    if current.shape != velocity.shape or current.shape != rest.shape:
        raise ValueError("positions, velocities, and rest_positions must match")
    links = _checked_bonds(bonds, len(current))
    gravity_vector = np.asarray(gravity, dtype=np.float64)
    if gravity_vector.shape != (3,) or not np.isfinite(gravity_vector).all():
        raise ValueError("gravity must be a finite three-vector")
    if isinstance(steps, bool) or int(steps) != steps or steps < 0:
        raise ValueError("steps must be a non-negative integer")
    for name, value, lower in (
        ("dt", dt, 0.0),
        ("stiffness", stiffness, 0.0),
        ("damping", damping, 0.0),
        ("restitution", restitution, 0.0),
        ("friction", friction, 0.0),
    ):
        if not math.isfinite(value) or value < lower:
            raise ValueError(f"{name} must be finite and non-negative")
    if dt <= 0.0 or restitution > 1.0 or friction > 1.0 or not math.isfinite(floor_y):
        raise ValueError("invalid timestep or contact coefficient")

    position_history = [current.copy()]
    velocity_history = [velocity.copy()]
    initial_forces, initial_elastic = _elastic_forces(current, links, stiffness)
    del initial_forces
    kinetic_history = [0.5 * float(np.sum(velocity * velocity))]
    elastic_history = [initial_elastic]
    gravitational_history = [float(-np.sum(current * gravity_vector))]
    center_history = [current.mean(axis=0)]
    decay = math.exp(-damping * dt)

    for _ in range(int(steps)):
        forces, _ = _elastic_forces(current, links, stiffness)
        acceleration = forces + gravity_vector
        half_velocity = velocity + 0.5 * dt * acceleration
        next_positions = current + dt * half_velocity

        # Position projection happens before evaluating the new elastic force.
        active_contact = _floor_response(
            next_positions,
            half_velocity,
            floor_y,
            restitution,
            friction,
        )
        next_forces, elastic_energy = _elastic_forces(next_positions, links, stiffness)
        next_velocity = half_velocity + 0.5 * dt * (next_forces + gravity_vector)
        if damping:
            next_velocity *= decay
        # Restitution and friction were applied once at projection. The second
        # force half-step may point an active contact back into the floor, so
        # enforce the final unilateral normal-velocity constraint without
        # applying either impact response a second time.
        inward_contact = active_contact & (next_velocity[:, 1] < 0.0)
        next_velocity[inward_contact, 1] = 0.0
        # A free-flight endpoint can equal the floor without penetrating it.
        # If the completed velocity is inward, that is a new impact which did
        # not receive the projection response above. Apply restitution and
        # friction exactly once; projected impacts are deliberately excluded.
        endpoint_impact = (
            ~active_contact
            & (next_positions[:, 1] <= floor_y)
            & (next_velocity[:, 1] < 0.0)
        )
        _impact_response(next_velocity, endpoint_impact, restitution, friction)

        current = next_positions
        velocity = next_velocity
        position_history.append(current.copy())
        velocity_history.append(velocity.copy())
        kinetic_history.append(0.5 * float(np.sum(velocity * velocity)))
        # Re-evaluate after any contact projection to keep reported energy honest.
        _, elastic_energy = _elastic_forces(current, links, stiffness)
        elastic_history.append(elastic_energy)
        gravitational_history.append(float(-np.sum(current * gravity_vector)))
        center_history.append(current.mean(axis=0))

    return {
        "positions": np.asarray(position_history),
        "velocities": np.asarray(velocity_history),
        "kinetic_energy": np.asarray(kinetic_history),
        "elastic_energy": np.asarray(elastic_history),
        "gravitational_energy": np.asarray(gravitational_history),
        "center_of_mass": np.asarray(center_history),
    }


class SimulationController:
    """Deterministic pause/reset/time-scale state used by the teaching scene."""

    def __init__(self, seed: int = 401):
        rng = np.random.default_rng(seed)
        self._rest = np.asarray(
            [
                [-0.5, 0.35, -0.5],
                [0.5, 0.35, -0.5],
                [-0.5, 1.35, -0.5],
                [0.5, 1.35, -0.5],
                [-0.5, 0.35, 0.5],
                [0.5, 0.35, 0.5],
                [-0.5, 1.35, 0.5],
                [0.5, 1.35, 0.5],
            ],
            dtype=np.float64,
        )
        self._initial_positions = self._rest.copy()
        self._initial_positions[7] += rng.normal(0.0, 0.025, size=3)
        self._initial_velocities = np.zeros_like(self._rest)
        self._bonds = radius_bonds(self._rest, 1.05)
        self.paused = False
        self.time_scale = 1.0
        self.reset()

    def snapshot(self):
        # Controls are deliberately excluded: a paused step must not mutate the
        # physical snapshot used for deterministic reset comparisons.
        return {
            "time": float(self.time),
            "positions": self.positions.tolist(),
            "velocities": self.velocities.tolist(),
        }

    def set_paused(self, paused: bool) -> None:
        self.paused = bool(paused)

    def set_time_scale(self, scale: float) -> None:
        if not math.isfinite(scale) or scale <= 0.0:
            raise ValueError("time scale must be finite and positive")
        self.time_scale = float(scale)

    def step(self, frame_dt: float) -> None:
        if self.paused:
            return
        if not math.isfinite(frame_dt) or frame_dt <= 0.0:
            raise ValueError("frame_dt must be finite and positive")
        elapsed = frame_dt * self.time_scale
        substeps = 8
        result = simulate(
            self.positions,
            self.velocities,
            rest_positions=self._rest,
            bonds=self._bonds,
            steps=substeps,
            dt=elapsed / substeps,
            stiffness=55.0,
            damping=0.6,
            gravity=np.array([0.0, -9.81, 0.0]),
            floor_y=0.0,
            restitution=0.2,
            friction=0.15,
        )
        self.positions = np.asarray(result["positions"][-1]).copy()
        self.velocities = np.asarray(result["velocities"][-1]).copy()
        self.time += elapsed

    def reset(self) -> None:
        self.positions = self._initial_positions.copy()
        self.velocities = self._initial_velocities.copy()
        self.time = 0.0
