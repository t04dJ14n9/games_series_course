"""Small CPU rasterizer used to verify the Vulkan triangle assignment."""

from __future__ import annotations

import numpy as np


def rasterize_triangle(
    vertices: np.ndarray,
    colors: np.ndarray,
    *,
    width: int,
    height: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Rasterize one NDC triangle with pixel-center barycentric interpolation."""

    vertices = np.asarray(vertices, dtype=np.float64)
    colors = np.asarray(colors, dtype=np.float64)
    if vertices.shape != (3, 2) or colors.shape[0] != 3:
        raise ValueError("vertices must be (3, 2) and colors must have three rows")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")

    screen = np.empty_like(vertices)
    screen[:, 0] = (vertices[:, 0] * 0.5 + 0.5) * width
    screen[:, 1] = (0.5 - vertices[:, 1] * 0.5) * height

    px, py = np.meshgrid(
        np.arange(width, dtype=np.float64) + 0.5,
        np.arange(height, dtype=np.float64) + 0.5,
    )

    def edge(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return (px - a[0]) * (b[1] - a[1]) - (py - a[1]) * (b[0] - a[0])

    area = float(
        (screen[2, 0] - screen[0, 0]) * (screen[1, 1] - screen[0, 1])
        - (screen[2, 1] - screen[0, 1]) * (screen[1, 0] - screen[0, 0])
    )
    if abs(area) < 1e-14:
        raise ValueError("triangle is degenerate")

    w0 = edge(screen[1], screen[2]) / area
    w1 = edge(screen[2], screen[0]) / area
    w2 = edge(screen[0], screen[1]) / area
    epsilon = 1e-12
    coverage = (w0 >= -epsilon) & (w1 >= -epsilon) & (w2 >= -epsilon)
    image = (
        w0[..., None] * colors[0]
        + w1[..., None] * colors[1]
        + w2[..., None] * colors[2]
    )
    image[~coverage] = 0.0
    return np.clip(image, 0.0, 1.0), coverage
