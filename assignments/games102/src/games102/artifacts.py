"""Generate deterministic plots, meshes, and metrics for all ten homeworks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .curves import (
    EditableSpline,
    fit_parametric_curve,
    parameterize,
    subdivide_chaikin,
    subdivide_cubic_bspline,
    subdivide_four_point,
)
from .cvt import lloyd_cvt
from .fitting import (
    evaluate_gaussian,
    evaluate_polynomial,
    fit_rbf_network,
    gaussian_interpolate,
    polynomial_fit,
    polynomial_interpolate,
    predict_rbf_network,
)
from .mesh import (
    global_minimal_surface,
    harmonic_parameterization,
    laplacian_energy,
    local_minimal_surface,
    qem_simplify,
)
from .reconstruction import reconstruct_rbf_surface


def _grid_mesh(size: int = 10, bump: float = 0.2) -> tuple[np.ndarray, np.ndarray]:
    xy = np.array(
        [(x / (size - 1), y / (size - 1)) for y in range(size) for x in range(size)],
        dtype=float,
    )
    vertices = np.column_stack((xy, np.zeros(len(xy))))
    vertices[(size // 2) * size + size // 2, 2] = bump
    faces: list[tuple[int, int, int]] = []
    for y in range(size - 1):
        for x in range(size - 1):
            a = y * size + x
            b = a + 1
            c = a + size
            d = c + 1
            faces.extend(((a, b, d), (a, d, c)))
    return vertices, np.asarray(faces, dtype=np.int64)


def _write_obj(path: Path, vertices: np.ndarray, faces: np.ndarray) -> None:
    lines = [f"v {x:.12g} {y:.12g} {z:.12g}" for x, y, z in vertices]
    lines.extend("f " + " ".join(str(int(index) + 1) for index in face) for face in faces)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _save(figure: plt.Figure, output: Path, name: str) -> None:
    figure.tight_layout()
    figure.savefig(output / name, dpi=160, bbox_inches="tight")
    plt.close(figure)


def generate(output: Path) -> dict[str, object]:
    """Generate every representative result and return its metrics."""

    output.mkdir(parents=True, exist_ok=True)
    metrics: dict[str, object] = {}

    # HW1: four requested fitting methods.
    x = np.linspace(-1.0, 1.0, 9)
    exact = 0.5 - 1.2 * x + 0.25 * x**2 + 0.7 * x**3
    noise = np.array([0.02, -0.01, 0.0, 0.01, -0.02, 0.01, 0.0, -0.01, 0.02])
    noisy = exact + noise
    polynomial = polynomial_interpolate(x, exact)
    gaussian = gaussian_interpolate(x, exact, sigma=0.35)
    least_squares = polynomial_fit(x, noisy, degree=3)
    ridge = polynomial_fit(x, noisy, degree=3, ridge=0.1)
    dense = np.linspace(-1.0, 1.0, 401)
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.scatter(x, noisy, color="black", s=25, label="samples")
    axis.plot(dense, evaluate_polynomial(polynomial, dense), label="polynomial interpolation")
    axis.plot(dense, evaluate_gaussian(gaussian, dense, x, 0.35), label="Gaussian interpolation")
    axis.plot(dense, evaluate_polynomial(least_squares, dense), label="least squares")
    axis.plot(dense, evaluate_polynomial(ridge, dense), label="ridge")
    axis.set(title="GAMES102 HW1: four fitting methods", xlabel="x", ylabel="f(x)")
    axis.legend(fontsize=8)
    _save(figure, output, "hw1_fitting_comparison.png")
    metrics["hw1"] = {
        "polynomial_interpolation_max_error": float(
            np.max(np.abs(evaluate_polynomial(polynomial, x) - exact))
        ),
        "gaussian_interpolation_max_error": float(
            np.max(np.abs(evaluate_gaussian(gaussian, x, x, 0.35) - exact))
        ),
        "least_squares_mse": float(np.mean((evaluate_polynomial(least_squares, x) - noisy) ** 2)),
        "ridge_nonconstant_norm": float(np.linalg.norm(ridge[1:])),
    }

    # HW2: one-hidden-layer Gaussian RBF network.
    rbf_x = np.linspace(-1.0, 1.0, 41)
    rbf_y = np.sin(2.5 * rbf_x) + 0.1 * rbf_x
    network = fit_rbf_network(rbf_x, rbf_y, 15, 0.18, 1e-8)
    prediction = predict_rbf_network(network, dense)
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.scatter(rbf_x, rbf_y, color="black", s=16, label="training data")
    axis.plot(dense, prediction, color="#c43c39", label="RBF network")
    axis.vlines(network.centers, -1.2, -1.12, color="#4c78a8", alpha=0.6, label="centers")
    axis.set(title="GAMES102 HW2: RBF regression", xlabel="x", ylabel="f(x)")
    axis.legend(fontsize=8)
    _save(figure, output, "hw2_rbf_network.png")
    metrics["hw2"] = {
        "training_mse": float(np.mean((predict_rbf_network(network, rbf_x) - rbf_y) ** 2)),
        "hidden_units": len(network.centers),
    }

    # HW3: compare parameter choices on one ordered point set.
    theta = np.array([0.0, 0.15, 0.45, 0.8, 1.3]) * np.pi
    curve_points = np.column_stack((np.cos(theta), np.sin(theta)))
    figure, axis = plt.subplots(figsize=(5.5, 5.0))
    parameter_metrics: dict[str, list[float]] = {}
    for method in ("uniform", "chord", "centripetal"):
        knots = parameterize(curve_points, method)
        fitted = fit_parametric_curve(curve_points, method)
        samples = fitted(np.linspace(0.0, 1.0, 300))
        axis.plot(samples[:, 0], samples[:, 1], label=method)
        parameter_metrics[method] = [float(value) for value in knots]
    axis.scatter(curve_points[:, 0], curve_points[:, 1], color="black", zorder=4)
    axis.set_aspect("equal")
    axis.set(title="GAMES102 HW3: parameterization comparison", xlabel="x", ylabel="y")
    axis.legend()
    _save(figure, output, "hw3_parameterizations.png")
    metrics["hw3"] = {"parameters": parameter_metrics}

    # HW4: C2 edit followed by explicit G1 and G0 join edits.
    edit_points = np.array([[0.0, 0.0], [1.0, 1.2], [2.0, -0.3], [3.0, 0.8]])
    spline = EditableSpline(edit_points)
    sample_t = np.linspace(0.0, 3.0, 401)
    before = spline.evaluate(sample_t)
    spline.move_point(1, [1.0, 1.5])
    spline.set_join(1, mode="g1", left_tangent=[1.0, 0.4], scale=2.0)
    spline.set_join(2, mode="g0", left_tangent=[1.0, 1.0], right_tangent=[1.0, -1.0])
    after = spline.evaluate(sample_t)
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.plot(before[:, 0], before[:, 1], linestyle="--", label="initial C2")
    axis.plot(after[:, 0], after[:, 1], label="edited G1 / G0")
    edited_points = spline.at_knots()
    axis.scatter(edited_points[:, 0], edited_points[:, 1], color="black", zorder=4)
    axis.set(title="GAMES102 HW4: editable cubic spline", xlabel="x", ylabel="y")
    axis.legend()
    _save(figure, output, "hw4_editable_spline.png")
    metrics["hw4"] = {
        "g1_tangent_scale": 2.0,
        "g0_tangent_jump": float(
            np.linalg.norm(spline.jet(2, "left")[1] - spline.jet(2, "right")[1])
        ),
    }

    # HW5: one refinement of all three schemes.
    control = np.array([[0.0, 0.0], [1.0, 1.0], [2.0, -0.5], [3.0, 0.5], [4.0, 0.0]])
    schemes = {
        "Chaikin": subdivide_chaikin(control),
        "cubic B-spline": subdivide_cubic_bspline(control),
        "four-point": subdivide_four_point(control),
    }
    figure, axis = plt.subplots(figsize=(7, 4.2))
    axis.plot(control[:, 0], control[:, 1], "k--o", alpha=0.5, label="control")
    for label, refined in schemes.items():
        axis.plot(refined[:, 0], refined[:, 1], marker=".", label=label)
    axis.set(title="GAMES102 HW5: subdivision masks", xlabel="x", ylabel="y")
    axis.legend(fontsize=8)
    _save(figure, output, "hw5_subdivision.png")
    metrics["hw5"] = {label: len(points) for label, points in schemes.items()}

    # HW6 and HW7 share the same bumped disk mesh.
    mesh_vertices, mesh_faces = _grid_mesh(size=10, bump=0.25)
    local, local_history = local_minimal_surface(mesh_vertices, mesh_faces, iterations=100)
    _write_obj(output / "hw6_local_minimal.obj", local, mesh_faces)
    figure, axis = plt.subplots(figsize=(6.5, 4.0))
    axis.semilogy(np.maximum(local_history, 1e-20))
    axis.set(title="GAMES102 HW6: local relaxation", xlabel="iteration", ylabel="Laplacian residual")
    _save(figure, output, "hw6_energy.png")
    metrics["hw6"] = {
        "initial_energy": local_history[0],
        "final_energy": local_history[-1],
        "iterations": len(local_history) - 1,
    }

    global_surface = global_minimal_surface(mesh_vertices, mesh_faces)
    uv = harmonic_parameterization(mesh_vertices, mesh_faces)
    _write_obj(output / "hw7_global_minimal.obj", global_surface, mesh_faces)
    figure, axis = plt.subplots(figsize=(5.5, 5.0))
    axis.triplot(uv[:, 0], uv[:, 1], mesh_faces, linewidth=0.65)
    axis.set_aspect("equal")
    axis.set(title="GAMES102 HW7: harmonic parameterization", xlabel="u", ylabel="v")
    _save(figure, output, "hw7_parameterization.png")
    edge1 = uv[mesh_faces[:, 1]] - uv[mesh_faces[:, 0]]
    edge2 = uv[mesh_faces[:, 2]] - uv[mesh_faces[:, 0]]
    signed_areas = edge1[:, 0] * edge2[:, 1] - edge1[:, 1] * edge2[:, 0]
    metrics["hw7"] = {
        "global_energy": laplacian_energy(global_surface, mesh_faces),
        "max_absolute_height": float(np.max(np.abs(global_surface[:, 2]))),
        "minimum_absolute_uv_double_area": float(np.min(np.abs(signed_areas))),
        "flipped_triangles": int(
            min(np.count_nonzero(signed_areas < 0), np.count_nonzero(signed_areas > 0))
        ),
    }

    # HW8: sampled, clipped Lloyd CVT.
    initial_sites = np.array([[0.1, 0.1], [0.85, 0.12], [0.2, 0.8], [0.78, 0.75], [0.52, 0.48]])
    cvt_sites, cvt_history = lloyd_cvt(initial_sites, iterations=15, resolution=128)
    figure, (domain_axis, energy_axis) = plt.subplots(1, 2, figsize=(9.0, 4.0))
    domain_axis.scatter(initial_sites[:, 0], initial_sites[:, 1], marker="x", s=60, label="initial")
    domain_axis.scatter(cvt_sites[:, 0], cvt_sites[:, 1], s=35, label="Lloyd")
    for start, end in zip(initial_sites, cvt_sites):
        domain_axis.plot([start[0], end[0]], [start[1], end[1]], color="0.7", linewidth=0.8)
    domain_axis.set(xlim=(0, 1), ylim=(0, 1), aspect="equal", title="bounded sites")
    domain_axis.legend(fontsize=8)
    energy_axis.plot(cvt_history, marker=".")
    energy_axis.set(title="sampled CVT energy", xlabel="iteration", ylabel="mean squared distance")
    _save(figure, output, "hw8_lloyd_cvt.png")
    metrics["hw8"] = {
        "initial_energy": cvt_history[0],
        "final_energy": cvt_history[-1],
        "iterations": len(cvt_history) - 1,
    }

    # HW9: topology-checked quadric edge collapses.
    simplified_vertices, simplified_faces, collapse_costs = qem_simplify(
        mesh_vertices, mesh_faces, target_faces=60
    )
    _write_obj(output / "hw9_qem_simplified.obj", simplified_vertices, simplified_faces)
    figure = plt.figure(figsize=(6.0, 5.0))
    axis = figure.add_subplot(111, projection="3d")
    axis.plot_trisurf(
        simplified_vertices[:, 0],
        simplified_vertices[:, 1],
        simplified_vertices[:, 2],
        triangles=simplified_faces,
        linewidth=0.25,
        edgecolor="0.25",
        color="#72b7b2",
    )
    axis.set_box_aspect((1.0, 1.0, 0.25))
    axis.set(title="GAMES102 HW9: QEM simplification")
    _save(figure, output, "hw9_qem_simplified.png")
    metrics["hw9"] = {
        "input_vertices": len(mesh_vertices),
        "input_faces": len(mesh_faces),
        "output_vertices": len(simplified_vertices),
        "output_faces": len(simplified_faces),
        "collapses": len(collapse_costs),
        "maximum_collapse_cost": float(max(collapse_costs, default=0.0)),
    }

    # HW10: synthetic oriented point cloud, implicit RBF, marching cubes.
    phi = np.linspace(0.25, np.pi - 0.25, 8)
    theta = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
    cloud = np.array(
        [
            [np.sin(latitude) * np.cos(longitude), np.sin(latitude) * np.sin(longitude), np.cos(latitude)]
            for latitude in phi
            for longitude in theta
        ]
    )
    reconstructed_vertices, reconstructed_faces, residual = reconstruct_rbf_surface(
        cloud, resolution=28, padding=0.25
    )
    _write_obj(output / "hw10_rbf_surface.obj", reconstructed_vertices, reconstructed_faces)
    figure = plt.figure(figsize=(6.0, 5.0))
    axis = figure.add_subplot(111, projection="3d")
    axis.plot_trisurf(
        reconstructed_vertices[:, 0],
        reconstructed_vertices[:, 1],
        reconstructed_vertices[:, 2],
        triangles=reconstructed_faces,
        linewidth=0.0,
        color="#f2cf5b",
        alpha=0.9,
    )
    axis.scatter(cloud[:, 0], cloud[:, 1], cloud[:, 2], color="black", s=2)
    axis.set_box_aspect((1.0, 1.0, 1.0))
    axis.set(title="GAMES102 HW10: implicit RBF zero set")
    _save(figure, output, "hw10_rbf_surface.png")
    radii = np.linalg.norm(reconstructed_vertices, axis=1)
    metrics["hw10"] = {
        "normalized_surface_residual": residual,
        "vertices": len(reconstructed_vertices),
        "faces": len(reconstructed_faces),
        "median_radius": float(np.median(radii)),
    }

    (output / "metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "results",
        help="result directory (default: assignment results/)",
    )
    arguments = parser.parse_args()
    metrics = generate(arguments.output.resolve())
    print(json.dumps(metrics, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
