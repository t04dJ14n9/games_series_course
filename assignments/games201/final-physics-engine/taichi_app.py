"""Headless modern-Taichi MLS-MPM execution lane for macOS Metal or CPU."""

from __future__ import annotations

import argparse
import hashlib
import json

import numpy as np
import taichi as ti


N = 256
GRID = 32
DX = 1.0 / GRID
INV_DX = float(GRID)
DT = 2.0e-4
PARTICLE_VOLUME = (0.5 * DX) ** 2
PARTICLE_MASS = PARTICLE_VOLUME
ELASTICITY = 60.0


def run(arch_name: str, steps: int) -> dict[str, object]:
    desired = ti.cpu if arch_name == "cpu" else ti.gpu
    try:
        ti.init(arch=desired, offline_cache=False, random_seed=201)
    except Exception:
        if arch_name != "auto":
            raise
        ti.init(arch=ti.cpu, offline_cache=False, random_seed=201)

    x = ti.Vector.field(2, dtype=ti.f32, shape=N)
    v = ti.Vector.field(2, dtype=ti.f32, shape=N)
    c = ti.Matrix.field(2, 2, dtype=ti.f32, shape=N)
    f = ti.Matrix.field(2, 2, dtype=ti.f32, shape=N)
    grid_v = ti.Vector.field(2, dtype=ti.f32, shape=(GRID, GRID))
    grid_m = ti.field(dtype=ti.f32, shape=(GRID, GRID))

    @ti.kernel
    def initialize():
        for p in range(N):
            px = 0.3 + 0.4 * ti.cast((p * 37) % N, ti.f32) / (N - 1)
            py = 0.3 + 0.4 * ti.cast((p * 151) % N, ti.f32) / (N - 1)
            x[p] = ti.Vector([px, py])
            v[p] = ti.Vector([0.45 - 0.7 * (py - 0.5), -0.25 + 0.7 * (px - 0.5)])
            c[p] = ti.Matrix.zero(ti.f32, 2, 2)
            f[p] = ti.Matrix.identity(ti.f32, 2)

    @ti.kernel
    def p2g():
        for p in range(N):
            base = ti.cast(x[p] * INV_DX - 0.5, ti.i32)
            fx = x[p] * INV_DX - ti.cast(base, ti.f32)
            w = [
                0.5 * (1.5 - fx) ** 2,
                0.75 - (fx - 1.0) ** 2,
                0.5 * (fx - 0.5) ** 2,
            ]
            j = f[p].determinant()
            stress = -DT * PARTICLE_VOLUME * 4.0 * INV_DX * INV_DX * ELASTICITY * (j - 1.0)
            affine = stress * ti.Matrix.identity(ti.f32, 2) + PARTICLE_MASS * c[p]
            for i, k in ti.static(ti.ndrange(3, 3)):
                offset = ti.Vector([i, k])
                dpos = (ti.cast(offset, ti.f32) - fx) * DX
                weight = w[i][0] * w[k][1]
                grid_v[base + offset] += weight * (PARTICLE_MASS * v[p] + affine @ dpos)
                grid_m[base + offset] += weight * PARTICLE_MASS

    @ti.kernel
    def grid_update():
        for i, j in grid_m:
            if grid_m[i, j] > 0.0:
                grid_v[i, j] /= grid_m[i, j]
                grid_v[i, j][1] -= DT * 9.81
                if i < 3 and grid_v[i, j][0] < 0.0:
                    grid_v[i, j][0] = 0.0
                if i > GRID - 3 and grid_v[i, j][0] > 0.0:
                    grid_v[i, j][0] = 0.0
                if j < 3 and grid_v[i, j][1] < 0.0:
                    grid_v[i, j][1] = 0.0
                if j > GRID - 3 and grid_v[i, j][1] > 0.0:
                    grid_v[i, j][1] = 0.0

    @ti.kernel
    def g2p():
        for p in range(N):
            base = ti.cast(x[p] * INV_DX - 0.5, ti.i32)
            fx = x[p] * INV_DX - ti.cast(base, ti.f32)
            w = [
                0.5 * (1.5 - fx) ** 2,
                0.75 - (fx - 1.0) ** 2,
                0.5 * (fx - 0.5) ** 2,
            ]
            new_v = ti.Vector.zero(ti.f32, 2)
            new_c = ti.Matrix.zero(ti.f32, 2, 2)
            for i, k in ti.static(ti.ndrange(3, 3)):
                offset = ti.Vector([i, k])
                dgrid = ti.cast(offset, ti.f32) - fx
                node_v = grid_v[base + offset]
                weight = w[i][0] * w[k][1]
                new_v += weight * node_v
                new_c += 4.0 * INV_DX * weight * node_v.outer_product(dgrid)
            v[p] = new_v
            c[p] = new_c
            f[p] = (ti.Matrix.identity(ti.f32, 2) + DT * new_c) @ f[p]
            x[p] += DT * new_v

    initialize()
    initial = x.to_numpy()
    for _ in range(steps):
        grid_v.fill(0.0)
        grid_m.fill(0.0)
        p2g()
        grid_update()
        g2p()
    final = x.to_numpy()
    final_f = f.to_numpy()
    return {
        "arch": str(ti.cfg.arch),
        "taichi_version": ".".join(str(part) for part in ti.__version__),
        "particles": N,
        "steps": steps,
        "mean_displacement": float(np.mean(np.linalg.norm(final - initial, axis=1))),
        "max_volume_change": float(np.max(np.abs(np.linalg.det(final_f) - 1.0))),
        "frame_sha256": hashlib.sha256(final.tobytes()).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=("auto", "gpu", "cpu"), default="auto")
    parser.add_argument("--steps", type=int, default=36)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--output")
    args = parser.parse_args()
    metrics = run(args.arch, args.steps)
    payload = json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    if args.output:
        with open(args.output, "x", encoding="utf-8") as stream:
            stream.write(payload)
    else:
        print(payload, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
