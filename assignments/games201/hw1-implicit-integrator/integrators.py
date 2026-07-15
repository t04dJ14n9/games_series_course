"""Forward and backward Euler applied to the same mass-spring state."""

from __future__ import annotations

import numpy as np


def simulate_oscillator(
    *,
    method: str,
    x0: float,
    v0: float,
    stiffness: float,
    mass: float,
    dt: float,
    steps: int,
) -> dict[str, np.ndarray]:
    """Return position, velocity, and mechanical energy at every time boundary."""

    if method not in {"explicit", "backward_euler"}:
        raise ValueError("method must be 'explicit' or 'backward_euler'")
    if mass <= 0.0 or stiffness < 0.0 or dt <= 0.0 or steps < 0:
        raise ValueError("mass/dt must be positive; stiffness/steps nonnegative")

    position = np.empty(steps + 1, dtype=np.float64)
    velocity = np.empty(steps + 1, dtype=np.float64)
    position[0], velocity[0] = x0, v0
    omega_squared = stiffness / mass

    for index in range(steps):
        x, v = position[index], velocity[index]
        if method == "explicit":
            # Forward Euler evaluates both derivatives at the old state.
            position[index + 1] = x + dt * v
            velocity[index + 1] = v - dt * omega_squared * x
        else:
            # x' = x + h v', v' = v - h omega^2 x'. Eliminating v'
            # gives a scalar form of the exact 2x2 backward-Euler solve.
            x_next = (x + dt * v) / (1.0 + dt * dt * omega_squared)
            v_next = v - dt * omega_squared * x_next
            position[index + 1], velocity[index + 1] = x_next, v_next

    energy = 0.5 * mass * velocity * velocity + 0.5 * stiffness * position * position
    return {"position": position, "velocity": velocity, "energy": energy}
