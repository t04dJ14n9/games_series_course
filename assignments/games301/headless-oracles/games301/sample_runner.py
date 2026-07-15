"""Run all four portable assignments on a recovered official OBJ sample."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from . import parameterization as p


def read_obj(path: Path):
    vertices = []
    faces = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split()
        if not fields or fields[0].startswith("#"):
            continue
        if fields[0] == "v":
            if len(fields) < 4:
                raise ValueError(f"{path}:{line_number}: malformed vertex")
            vertices.append(tuple(float(value) for value in fields[1:4]))
        elif fields[0] == "f":
            indices = [int(value.split("/", 1)[0]) for value in fields[1:]]
            if len(indices) < 3 or any(index == 0 for index in indices):
                raise ValueError(f"{path}:{line_number}: malformed face")
            resolved = [index - 1 if index > 0 else len(vertices) + index for index in indices]
            for offset in range(1, len(resolved) - 1):
                faces.append((resolved[0], resolved[offset], resolved[offset + 1]))
    if not vertices or not faces:
        raise ValueError(f"{path}: OBJ has no triangle mesh")
    return np.asarray(vertices, dtype=np.float64), np.asarray(faces, dtype=np.int64)


def _signed_areas(uv, faces):
    first = uv[faces[:, 1]] - uv[faces[:, 0]]
    second = uv[faces[:, 2]] - uv[faces[:, 0]]
    return 0.5 * (first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0])


def evaluate(mesh_path: Path):
    vertices, faces = read_obj(mesh_path)
    boundary = np.asarray(p.boundary_loop(faces), dtype=int)
    uniform = p.tutte_parameterize(vertices, faces, weights="uniform")
    floater = p.tutte_parameterize(vertices, faces, weights="floater")

    optimized = p.optimize_symmetric_dirichlet(
        vertices, faces, uniform, max_iterations=12, gradient_tolerance=1e-9
    )
    free = p.free_boundary_parameterize(vertices, faces)
    bff = {
        shape: p.boundary_first_flattening(vertices, faces, boundary_shape=shape)
        for shape in ("circle", "rectangle")
    }
    metrics = {
        "source": {
            "name": mesh_path.name,
            "sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest(),
        },
        "mesh": {
            "vertices": int(len(vertices)),
            "faces": int(len(faces)),
            "boundary_vertices": int(len(boundary)),
        },
        "hw1": {
            "uniform_min_area": float(np.min(_signed_areas(uniform, faces))),
            "floater_min_area": float(np.min(_signed_areas(floater, faces))),
            "uniform_residual": float(p.harmonic_residual(vertices, faces, uniform, boundary)),
            "floater_residual": float(p.harmonic_residual(vertices, faces, floater, boundary)),
        },
        "hw2": {
            "method": str(optimized["method"]),
            "initial_energy": float(optimized["energy_history"][0]),
            "final_energy": float(optimized["energy_history"][-1]),
            "accepted_steps": int(len(optimized["energy_history"]) - 1),
            "newton_steps": int(optimized["newton_steps"]),
            "minimum_area": float(np.min(_signed_areas(optimized["uv"], faces))),
        },
        "hw3": {
            "lscm_optimality_residual": float(free["lscm_residual"]),
            "mvc_residual": float(free["mvc_residual"]),
            "minimum_area": float(np.min(_signed_areas(free["uv"], faces))),
        },
        "hw4": {},
    }
    for shape, result in bff.items():
        metrics["hw4"][shape] = {
            "extension_method": str(result["extension_method"]),
            "yamabe_residual": float(result["yamabe_residual"]),
            "closure_residual": float(result["closure_residual"]),
            "conjugate_energy": float(result["conjugate_energy"]),
            "minimum_area": float(np.min(_signed_areas(result["uv"], faces))),
        }
    return metrics


def generate(mesh_path: Path, output: Path):
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"refusing non-empty output directory: {output}")
    output.mkdir(parents=True, exist_ok=True)
    metrics = evaluate(mesh_path)
    (output / "cathead-metrics.json").write_text(
        json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    generate(arguments.mesh.resolve(), arguments.output.resolve())


if __name__ == "__main__":
    main()
