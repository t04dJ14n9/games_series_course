"""Curve fitting, editing, and subdivision for homeworks 3--5."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import CubicSpline


FloatArray = NDArray[np.float64]


def _points(points: ArrayLike, minimum: int = 2) -> FloatArray:
    values = np.asarray(points, dtype=float)
    if values.ndim != 2 or len(values) < minimum:
        raise ValueError(f"points must be an (n, d) array with n >= {minimum}")
    if values.shape[1] < 1 or not np.isfinite(values).all():
        raise ValueError("point coordinates must be finite")
    return values


def parameterize(points: ArrayLike, method: str = "chord") -> FloatArray:
    """Assign increasing parameters using uniform, chord, or centripetal spacing."""

    values = _points(points)
    method = method.lower()
    if method == "uniform":
        increments = np.ones(len(values) - 1)
    else:
        lengths = np.linalg.norm(np.diff(values, axis=0), axis=1)
        if np.any(lengths <= np.finfo(float).eps):
            raise ValueError("consecutive interpolation points must be distinct")
        if method == "chord":
            increments = lengths
        elif method == "centripetal":
            increments = np.sqrt(lengths)
        else:
            raise ValueError("method must be 'uniform', 'chord', or 'centripetal'")
    parameters = np.concatenate(([0.0], np.cumsum(increments)))
    return parameters / parameters[-1]


def fit_parametric_curve(points: ArrayLike, method: str = "chord") -> CubicSpline:
    """Return a natural parametric cubic interpolant through ordered points."""

    values = _points(points)
    parameters = parameterize(values, method)
    return CubicSpline(parameters, values, axis=0, bc_type="natural")


class EditableSpline:
    """Piecewise cubic Hermite model with editable continuity at each join.

    Initially the segment tangents come from a natural cubic spline, giving C2
    joins.  A join can be changed to G1 (parallel but independently scaled
    tangents) or G0 (independent one-sided tangents), matching the curve-editor
    assignment.  Every edit is solved together with the other declared join
    modes so changing one knot cannot silently invalidate or reset another.
    """

    def __init__(self, points: ArrayLike):
        self._points = _points(points).copy()
        self._knots = np.arange(len(self._points), dtype=float)
        self._join_modes = ["c2"] * len(self._points)
        self._explicit_tangents: list[tuple[FloatArray, FloatArray] | None] = [
            None
        ] * len(self._points)
        self._solve_join_constraints()

    def _solve_join_constraints(self) -> None:
        """Solve all active endpoint and join constraints simultaneously.

        The unknowns are the two active endpoint tangents of every Hermite
        segment: ``R_i`` leaves point ``i`` and ``L_(i+1)`` enters point
        ``i+1``.  Natural endpoint conditions contribute two equations.  Each
        interior C2 join contributes equality of its first and second
        derivatives, while G1/G0 joins contribute the two user-edited tangent
        values.  This gives a square linear system with ``2 * (n - 1)`` vector
        unknowns and preserves every join's declared state.
        """

        point_count, dimension = self._points.shape
        segment_count = point_count - 1
        variable_count = 2 * segment_count
        matrix = np.zeros((variable_count, variable_count), dtype=float)
        values = np.zeros((variable_count, dimension), dtype=float)

        def right(point: int) -> int:
            return point

        def left(point: int) -> int:
            return segment_count + point - 1

        row = 0

        # Natural boundary at the first point:
        # -6P0 - 4R0 + 6P1 - 2L1 = 0.
        matrix[row, right(0)] = -4.0
        matrix[row, left(1)] = -2.0
        values[row] = 6.0 * (self._points[0] - self._points[1])
        row += 1

        for knot in range(1, point_count - 1):
            if self._join_modes[knot] == "c2":
                # C1 is part of C2: the incoming and outgoing tangents agree.
                matrix[row, left(knot)] = 1.0
                matrix[row, right(knot)] = -1.0
                row += 1

                # Equality of the two one-sided second derivatives.  Unit knot
                # spacing reduces the Hermite endpoint formulas to this row.
                matrix[row, right(knot - 1)] = 2.0
                matrix[row, left(knot)] = 4.0
                matrix[row, right(knot)] = 4.0
                matrix[row, left(knot + 1)] = 2.0
                values[row] = 6.0 * (
                    self._points[knot + 1] - self._points[knot - 1]
                )
                row += 1
            else:
                edited = self._explicit_tangents[knot]
                if edited is None:  # pragma: no cover - internal invariant
                    raise RuntimeError("an edited join is missing its tangent data")
                matrix[row, left(knot)] = 1.0
                values[row] = edited[0]
                row += 1
                matrix[row, right(knot)] = 1.0
                values[row] = edited[1]
                row += 1

        # Natural boundary at the final point:
        # 6P(n-2) + 2R(n-2) - 6P(n-1) + 4L(n-1) = 0.
        matrix[row, right(point_count - 2)] = 2.0
        matrix[row, left(point_count - 1)] = 4.0
        values[row] = 6.0 * (
            self._points[point_count - 1] - self._points[point_count - 2]
        )
        row += 1
        if row != variable_count:  # pragma: no cover - construction invariant
            raise RuntimeError("join constraint system has the wrong size")

        tangents = np.linalg.solve(matrix, values)
        self._left_tangents = np.zeros_like(self._points)
        self._right_tangents = np.zeros_like(self._points)
        for point in range(segment_count):
            self._right_tangents[point] = tangents[right(point)]
        for point in range(1, point_count):
            self._left_tangents[point] = tangents[left(point)]
        # The unused endpoint slots mirror their active tangent for a complete,
        # unsurprising internal representation.
        self._left_tangents[0] = self._right_tangents[0]
        self._right_tangents[-1] = self._left_tangents[-1]

    def at_knots(self) -> FloatArray:
        """Return a copy of the editable interpolation points."""

        return self._points.copy()

    def move_point(self, index: int, position: ArrayLike) -> None:
        """Move one interpolation point while preserving every join mode."""

        if not 0 <= index < len(self._points):
            raise IndexError("point index is out of range")
        value = np.asarray(position, dtype=float)
        if value.shape != self._points[index].shape or not np.isfinite(value).all():
            raise ValueError("position has the wrong dimension or is not finite")
        self._points[index] = value
        self._solve_join_constraints()

    def set_join(
        self,
        knot: int,
        mode: str,
        *,
        left_tangent: ArrayLike | None = None,
        right_tangent: ArrayLike | None = None,
        scale: float = 1.0,
    ) -> None:
        """Set an interior join to C2, G1, or G0 continuity."""

        if not 0 < knot < len(self._points) - 1:
            raise IndexError("only interior knots have two-sided joins")
        mode = mode.lower()
        if mode == "c2":
            self._join_modes[knot] = mode
            self._explicit_tangents[knot] = None
            self._solve_join_constraints()
            return

        def tangent(value: ArrayLike | None, name: str) -> FloatArray:
            if value is None:
                raise ValueError(f"{name} is required for {mode} continuity")
            result = np.asarray(value, dtype=float)
            if result.shape != self._points[knot].shape:
                raise ValueError(f"{name} has the wrong dimension")
            if not np.isfinite(result).all() or np.linalg.norm(result) <= 1e-14:
                raise ValueError(f"{name} must be finite and nonzero")
            return result

        if mode == "g1":
            left = tangent(left_tangent, "left_tangent")
            if scale <= 0 or not np.isfinite(scale):
                raise ValueError("G1 scale must be positive and finite")
            right = float(scale) * left
        elif mode == "g0":
            left = tangent(left_tangent, "left_tangent")
            right = tangent(right_tangent, "right_tangent")
        else:
            raise ValueError("mode must be 'c2', 'g1', or 'g0'")
        self._join_modes[knot] = mode
        self._explicit_tangents[knot] = (left.copy(), right.copy())
        self._solve_join_constraints()

    def _segment_jet(self, segment: int, u: float) -> FloatArray:
        p0, p1 = self._points[segment : segment + 2]
        m0 = self._right_tangents[segment]
        m1 = self._left_tangents[segment + 1]
        u2 = u * u
        u3 = u2 * u
        position = (
            (2 * u3 - 3 * u2 + 1) * p0
            + (u3 - 2 * u2 + u) * m0
            + (-2 * u3 + 3 * u2) * p1
            + (u3 - u2) * m1
        )
        first = (
            (6 * u2 - 6 * u) * p0
            + (3 * u2 - 4 * u + 1) * m0
            + (-6 * u2 + 6 * u) * p1
            + (3 * u2 - 2 * u) * m1
        )
        second = (
            (12 * u - 6) * p0
            + (6 * u - 4) * m0
            + (-12 * u + 6) * p1
            + (6 * u - 2) * m1
        )
        return np.stack((position, first, second))

    def jet(self, knot: int, side: str = "right") -> FloatArray:
        """Return position, first derivative, and second derivative at a knot."""

        if not 0 <= knot < len(self._points):
            raise IndexError("knot index is out of range")
        side = side.lower()
        if side == "left":
            if knot == 0:
                raise ValueError("the first knot has no left segment")
            return self._segment_jet(knot - 1, 1.0)
        if side == "right":
            if knot == len(self._points) - 1:
                raise ValueError("the last knot has no right segment")
            return self._segment_jet(knot, 0.0)
        raise ValueError("side must be 'left' or 'right'")

    def evaluate(self, parameters: ArrayLike) -> FloatArray:
        """Evaluate the edited spline at parameters in ``[0, n - 1]``."""

        query = np.asarray(parameters, dtype=float)
        flat = query.reshape(-1)
        if np.any((flat < 0) | (flat > self._knots[-1])):
            raise ValueError("parameters lie outside the spline domain")
        output = np.empty((len(flat), self._points.shape[1]), dtype=float)
        for row, value in enumerate(flat):
            segment = min(int(np.floor(value)), len(self._points) - 2)
            output[row] = self._segment_jet(segment, value - segment)[0]
        return output.reshape(query.shape + (self._points.shape[1],))


def subdivide_chaikin(points: ArrayLike, iterations: int = 1) -> FloatArray:
    """Refine an open control polygon with endpoint-preserving Chaikin cuts."""

    result = _points(points).copy()
    if iterations < 0:
        raise ValueError("iterations must be non-negative")
    for _ in range(iterations):
        refined = [result[0]]
        for left, right in zip(result[:-1], result[1:]):
            refined.extend((0.75 * left + 0.25 * right, 0.25 * left + 0.75 * right))
        refined.append(result[-1])
        result = np.asarray(refined)
    return result


def subdivide_cubic_bspline(points: ArrayLike, iterations: int = 1) -> FloatArray:
    """Apply open uniform cubic B-spline knot insertion/refinement masks."""

    result = _points(points, minimum=3).copy()
    if iterations < 0:
        raise ValueError("iterations must be non-negative")
    for _ in range(iterations):
        refined = [result[0]]
        for index in range(len(result) - 1):
            refined.append(0.5 * (result[index] + result[index + 1]))
            if index + 1 < len(result) - 1:
                refined.append(
                    0.125 * result[index]
                    + 0.75 * result[index + 1]
                    + 0.125 * result[index + 2]
                )
        refined.append(result[-1])
        result = np.asarray(refined)
    return result


def subdivide_four_point(points: ArrayLike, iterations: int = 1) -> FloatArray:
    """Apply the interpolating four-point scheme to an open polygon."""

    result = _points(points, minimum=2).copy()
    if iterations < 0:
        raise ValueError("iterations must be non-negative")
    for _ in range(iterations):
        refined = np.empty((2 * len(result) - 1, result.shape[1]), dtype=float)
        refined[::2] = result
        for index in range(len(result) - 1):
            if index == 0 or index == len(result) - 2:
                inserted = 0.5 * (result[index] + result[index + 1])
            else:
                inserted = (
                    -result[index - 1]
                    + 9.0 * result[index]
                    + 9.0 * result[index + 1]
                    - result[index + 2]
                ) / 16.0
            refined[2 * index + 1] = inserted
        result = refined
    return result
