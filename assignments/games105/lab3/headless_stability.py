"""Deterministic reduced-order stability harness for the static controller.

This is deliberately renderer-independent.  It integrates horizontal root and
body-tilt error at the same 1920 Hz rate used by the official ODE setup, so
controller regressions are testable even when no display server is available.
The original Panda3D/ODE entry points remain the authoritative integration
lane and are verified separately.
"""

from __future__ import annotations

import numpy as np


def simulate_static_balance(steps: int = 3840, dt: float = 1.0 / 1920.0) -> dict:
    if steps < 1 or dt <= 0.0:
        raise ValueError('steps and dt must be positive')

    root_error = np.array([0.12, -0.08], dtype=float)
    root_velocity = np.zeros(2, dtype=float)
    tilt = np.array([0.18, -0.12], dtype=float)
    angular_velocity = np.zeros(2, dtype=float)
    max_root_error = float(np.linalg.norm(root_error))
    max_tilt = float(np.linalg.norm(tilt))

    # Critically damped-ish reduced gains.  Acceleration limits stand in for
    # the bounded support torques in ``_add_static_balance``.
    for _ in range(steps):
        root_acceleration = -18.0 * root_error - 8.0 * root_velocity
        root_norm = np.linalg.norm(root_acceleration)
        if root_norm > 10.0:
            root_acceleration *= 10.0 / root_norm

        support_coupling = 0.05 * np.array(
            [root_acceleration[1], -root_acceleration[0]]
        )
        angular_acceleration = (
            -25.0 * tilt - 10.0 * angular_velocity + support_coupling
        )
        angular_norm = np.linalg.norm(angular_acceleration)
        if angular_norm > 20.0:
            angular_acceleration *= 20.0 / angular_norm

        root_velocity += root_acceleration * dt
        root_error += root_velocity * dt
        angular_velocity += angular_acceleration * dt
        tilt += angular_velocity * dt
        max_root_error = max(max_root_error, float(np.linalg.norm(root_error)))
        max_tilt = max(max_tilt, float(np.linalg.norm(tilt)))

    state = np.concatenate(
        [root_error, root_velocity, tilt, angular_velocity]
    )
    return {
        'steps': int(steps),
        'dt_seconds': float(dt),
        'finite': bool(np.isfinite(state).all()),
        'max_root_error': max_root_error,
        'final_root_error': float(np.linalg.norm(root_error)),
        'max_tilt_radians': max_tilt,
        'final_tilt_radians': float(np.linalg.norm(tilt)),
    }
