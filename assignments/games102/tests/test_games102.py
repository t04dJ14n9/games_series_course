"""Analytical contracts for all ten GAMES102 assignments."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from games102.curves import (
    EditableSpline,
    fit_parametric_curve,
    parameterize,
    subdivide_chaikin,
    subdivide_cubic_bspline,
    subdivide_four_point,
)
from games102.cvt import lloyd_cvt
from games102.fitting import (
    evaluate_gaussian,
    evaluate_polynomial,
    fit_rbf_network,
    gaussian_interpolate,
    polynomial_fit,
    polynomial_interpolate,
    predict_rbf_network,
)
from games102.mesh import (
    boundary_vertices,
    global_minimal_surface,
    harmonic_parameterization,
    laplacian_energy,
    local_minimal_surface,
    qem_simplify,
)
from games102.reconstruction import reconstruct_rbf_surface


def grid_mesh(size: int = 5, bump: float = 1.0):
    xy = np.array(
        [(x / (size - 1), y / (size - 1)) for y in range(size) for x in range(size)],
        dtype=float,
    )
    vertices = np.column_stack((xy, np.zeros(len(xy))))
    vertices[(size // 2) * size + size // 2, 2] = bump
    faces = []
    for y in range(size - 1):
        for x in range(size - 1):
            a = y * size + x
            b = a + 1
            c = a + size
            d = c + 1
            faces.extend(((a, b, d), (a, d, c)))
    return vertices, np.asarray(faces, dtype=np.int64)


def signed_uv_areas(uv: np.ndarray, faces: np.ndarray) -> np.ndarray:
    edge1 = uv[faces[:, 1]] - uv[faces[:, 0]]
    edge2 = uv[faces[:, 2]] - uv[faces[:, 0]]
    return edge1[:, 0] * edge2[:, 1] - edge1[:, 1] * edge2[:, 0]


def test_hw1_four_fitting_methods_interpolate_or_reduce_the_objective():
    x = np.linspace(-1.0, 1.0, 9)
    y = 0.5 - 1.2 * x + 0.25 * x**2 + 0.7 * x**3

    interpolant = polynomial_interpolate(x, y)
    np.testing.assert_allclose(evaluate_polynomial(interpolant, x), y, atol=1e-10)

    gaussian = gaussian_interpolate(x, y, sigma=0.35)
    np.testing.assert_allclose(
        evaluate_gaussian(gaussian, x, x, sigma=0.35), y, atol=1e-8
    )

    noisy = y + np.array([0.02, -0.01, 0.0, 0.01, -0.02, 0.01, 0.0, -0.01, 0.02])
    least_squares = polynomial_fit(x, noisy, degree=3, ridge=0.0)
    ridge = polynomial_fit(x, noisy, degree=3, ridge=0.1)
    baseline = np.sum((noisy - noisy.mean()) ** 2)
    residual = np.sum((evaluate_polynomial(least_squares, x) - noisy) ** 2)
    assert residual < 0.02 * baseline
    assert np.linalg.norm(ridge[1:]) < np.linalg.norm(least_squares[1:])


def test_hw2_rbf_network_fits_a_smooth_function():
    x = np.linspace(-1.0, 1.0, 41)
    y = np.sin(2.5 * x) + 0.1 * x
    model = fit_rbf_network(x, y, centers=15, width=0.18, regularization=1e-8)
    prediction = predict_rbf_network(model, x)
    assert np.mean((prediction - y) ** 2) < 2e-4


def test_hw3_parametric_curve_interpolates_ordered_points_for_three_parameterizations():
    theta = np.array([0.0, 0.15, 0.45, 0.8, 1.3]) * np.pi
    points = np.column_stack((np.cos(theta), np.sin(theta)))
    for method in ("uniform", "chord", "centripetal"):
        knots = parameterize(points, method)
        curve = fit_parametric_curve(points, method)
        np.testing.assert_allclose(curve(knots), points, atol=1e-9)
        assert np.all(np.diff(knots) > 0)


def test_hw4_editable_cubic_spline_supports_c2_g1_and_g0_joins():
    points = np.array([[0.0, 0.0], [1.0, 1.2], [2.0, -0.3], [3.0, 0.8]])
    spline = EditableSpline(points)
    np.testing.assert_allclose(spline.at_knots(), points, atol=1e-10)
    for knot in (1, 2):
        left = spline.jet(knot, side="left")
        right = spline.jet(knot, side="right")
        np.testing.assert_allclose(left[:3], right[:3], atol=1e-7)

    spline.move_point(1, np.array([1.0, 1.5]))
    np.testing.assert_allclose(spline.at_knots()[1], [1.0, 1.5], atol=1e-10)
    spline.set_join(1, mode="g1", left_tangent=np.array([1.0, 0.4]), scale=2.0)
    left = spline.jet(1, side="left")[1]
    right = spline.jet(1, side="right")[1]
    assert abs(np.cross(left, right)) < 1e-8
    assert not np.isclose(np.linalg.norm(left), np.linalg.norm(right))

    spline.set_join(2, mode="g0", left_tangent=np.array([1.0, 1.0]), right_tangent=np.array([1.0, -1.0]))
    left = spline.jet(2, side="left")
    right = spline.jet(2, side="right")
    np.testing.assert_allclose(left[0], right[0], atol=1e-10)
    assert np.linalg.norm(left[1] - right[1]) > 0.5


def test_hw4_editing_one_join_preserves_every_untouched_c2_constraint():
    points = np.array([[0.0, 0.0], [1.0, 1.2], [2.0, -0.3], [3.0, 0.8]])
    spline = EditableSpline(points)

    spline.set_join(1, mode="g1", left_tangent=np.array([1.0, 0.4]), scale=2.0)

    # Knot 2 was never edited, so its declared C2 state must remain true after
    # the neighbouring knot changes to G1.  Checking all three jets prevents a
    # stale "c2" label from masking a discontinuous second derivative.
    np.testing.assert_allclose(
        spline.jet(2, side="left"), spline.jet(2, side="right"), atol=1e-9
    )


def test_hw4_restoring_one_c2_join_does_not_erase_another_join_edit():
    points = np.array([[0.0, 0.0], [1.0, 1.2], [2.0, -0.3], [3.0, 0.8]])
    spline = EditableSpline(points)
    g0_left = np.array([1.0, 1.0])
    g0_right = np.array([1.0, -1.0])

    spline.set_join(2, mode="g0", left_tangent=g0_left, right_tangent=g0_right)
    spline.set_join(1, mode="g1", left_tangent=np.array([0.8, 0.3]), scale=1.5)
    spline.set_join(1, mode="c2")

    # Restoring knot 1 is a local state change solved together with the already
    # configured G0 constraint at knot 2; it must not globally reset knot 2.
    np.testing.assert_allclose(
        spline.jet(1, side="left"), spline.jet(1, side="right"), atol=1e-9
    )
    np.testing.assert_allclose(spline.jet(2, side="left")[1], g0_left, atol=1e-12)
    np.testing.assert_allclose(spline.jet(2, side="right")[1], g0_right, atol=1e-12)

    # A later value-point drag re-solves the curve under the same simultaneous
    # constraints instead of treating the join modes as disposable UI state.
    spline.move_point(0, np.array([-0.2, 0.1]))
    np.testing.assert_allclose(
        spline.jet(1, side="left"), spline.jet(1, side="right"), atol=1e-9
    )
    np.testing.assert_allclose(spline.jet(2, side="left")[1], g0_left, atol=1e-12)
    np.testing.assert_allclose(spline.jet(2, side="right")[1], g0_right, atol=1e-12)


def test_hw5_three_subdivision_schemes_have_their_defining_properties():
    control = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, -0.5], [3.0, 0.5], [4.0, 0.0]])
    chaikin = subdivide_chaikin(control, iterations=1)
    cubic = subdivide_cubic_bspline(control, iterations=1)
    four_point = subdivide_four_point(control, iterations=1)
    assert len(chaikin) == 2 * len(control)
    assert len(cubic) > len(control)
    np.testing.assert_allclose(four_point[::2], control, atol=1e-12)

    shift = np.array([3.0, -2.0])
    np.testing.assert_allclose(
        subdivide_chaikin(control + shift, 2), subdivide_chaikin(control, 2) + shift
    )


def test_hw6_local_minimal_surface_keeps_boundary_and_decreases_energy():
    vertices, faces = grid_mesh()
    boundary = boundary_vertices(faces)
    result, history = local_minimal_surface(vertices, faces, iterations=80, tolerance=1e-10)
    np.testing.assert_allclose(result[boundary], vertices[boundary])
    assert history[-1] < 0.01 * history[0]
    assert laplacian_energy(result, faces) <= laplacian_energy(vertices, faces)


def test_hw7_global_minimal_surface_and_harmonic_parameterization_are_valid():
    vertices, faces = grid_mesh()
    boundary = boundary_vertices(faces)
    minimal = global_minimal_surface(vertices, faces)
    np.testing.assert_allclose(minimal[boundary], vertices[boundary], atol=1e-10)
    assert np.max(np.abs(minimal[:, 2])) < 1e-9

    uv = harmonic_parameterization(vertices, faces)
    assert uv.shape == (len(vertices), 2)
    assert np.isfinite(uv).all()
    areas = signed_uv_areas(uv, faces)
    assert np.all(areas > 1e-10) or np.all(areas < -1e-10)


def test_hw8_lloyd_cvt_stays_in_domain_and_decreases_sampled_energy():
    points = np.array([[0.1, 0.1], [0.85, 0.12], [0.2, 0.8], [0.78, 0.75], [0.52, 0.48]])
    result, history = lloyd_cvt(points, iterations=15, resolution=128)
    assert np.all((result >= 0.0) & (result <= 1.0))
    assert history[-1] < history[0]
    assert np.count_nonzero(np.diff(history) > 1e-12) == 0


def test_hw9_qem_reaches_target_with_finite_manifold_indices():
    vertices, faces = grid_mesh(size=10, bump=0.2)
    simplified_vertices, simplified_faces, history = qem_simplify(
        vertices, faces, target_faces=60
    )
    assert 40 <= len(simplified_faces) <= 60
    assert len(history) > 0
    assert np.isfinite(simplified_vertices).all()
    assert simplified_faces.min() >= 0
    assert simplified_faces.max() < len(simplified_vertices)
    assert len({tuple(sorted(face)) for face in simplified_faces}) == len(simplified_faces)


def test_hw10_rbf_reconstruction_extracts_a_near_spherical_surface():
    phi = np.linspace(0.25, np.pi - 0.25, 8)
    theta = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
    points = np.array(
        [
            [np.sin(p) * np.cos(t), np.sin(p) * np.sin(t), np.cos(p)]
            for p in phi
            for t in theta
        ]
    )
    vertices, faces, residual = reconstruct_rbf_surface(points, resolution=28, padding=0.25)
    assert residual < 0.08
    assert len(vertices) > 100
    assert len(faces) > 100
    radii = np.linalg.norm(vertices, axis=1)
    assert abs(np.median(radii) - 1.0) < 0.12
    assert np.isfinite(vertices).all()


def test_original_lanes_match_the_frameworks_published_for_each_homework():
    root = Path(__file__).resolve().parents[3]
    payload = json.loads((root / "assignments/manifest.json").read_text(encoding="utf-8"))
    rows = {
        row["id"]: row
        for row in payload["artifacts"]
        if row["course"] == "GAMES102"
    }

    for number in (1, 3, 4, 5, 6, 7):
        lane = rows[f"games102-hw{number}"]["verification"]["original"]
        assert lane["status"] == "external_platform_required"
        assert lane["command"] == ""
        assert "Utopia" in lane["instructions"]

    expected_evidence = {
        2: ("TensorFlow", "no official Utopia target"),
        8: ("Triangle", "CGAL", "no official Utopia target"),
        9: ("algorithm prompt", "no official Utopia target"),
        10: ("algorithm prompt", "no official Utopia target"),
    }
    for number, phrases in expected_evidence.items():
        lane = rows[f"games102-hw{number}"]["verification"]["original"]
        assert lane["status"] == "not_run"
        assert lane["command"] == ""
        for phrase in phrases:
            assert phrase in lane["instructions"]
