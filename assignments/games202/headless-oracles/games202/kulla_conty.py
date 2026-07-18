"""GGX single- and multiple-scattering references for GAMES202 HW4."""

from __future__ import annotations

from functools import lru_cache
import math
from typing import Iterable

import numpy as np


def _unit(vector: Iterable[float]) -> np.ndarray:
    result = np.asarray(vector, dtype=float)
    length = float(np.linalg.norm(result))
    if length <= 1e-15:
        raise ValueError("direction must be non-zero")
    return result / length


def _smith_g1(cosine: np.ndarray | float, alpha: float) -> np.ndarray | float:
    cosine = np.maximum(cosine, 0.0)
    return 2.0 * cosine / np.maximum(
        cosine + np.sqrt(alpha * alpha + (1.0 - alpha * alpha) * cosine * cosine),
        1e-15,
    )


def ggx_brdf(
    wi: Iterable[float], wo: Iterable[float], roughness: float, f0: float = 1.0
) -> float:
    """Reciprocal isotropic GGX microfacet BRDF for a surface normal +Z."""

    incident = _unit(wi)
    outgoing = _unit(wo)
    n_dot_i = max(float(incident[2]), 0.0)
    n_dot_o = max(float(outgoing[2]), 0.0)
    if n_dot_i <= 0.0 or n_dot_o <= 0.0:
        return 0.0
    half_vector = _unit(incident + outgoing)
    n_dot_h = max(float(half_vector[2]), 0.0)
    v_dot_h = max(float(np.dot(outgoing, half_vector)), 0.0)
    alpha = max(float(roughness), 1e-4) ** 2
    alpha2 = alpha * alpha
    denominator = n_dot_h * n_dot_h * (alpha2 - 1.0) + 1.0
    distribution = alpha2 / (math.pi * denominator * denominator)
    geometry = float(_smith_g1(n_dot_i, alpha) * _smith_g1(n_dot_o, alpha))
    fresnel = float(f0) + (1.0 - float(f0)) * (1.0 - v_dot_h) ** 5
    return max(distribution * geometry * fresnel / (4.0 * n_dot_i * n_dot_o), 0.0)


def _directional_samples(sample_count: int, seed: int) -> np.ndarray:
    """Deterministic low-discrepancy uniform-hemisphere samples."""

    count = max(int(sample_count), 1)
    index = np.arange(count, dtype=float)
    shift_u = ((seed * 0.7548776662466927) % 1.0)
    shift_phi = ((seed * 0.5698402909980532) % 1.0)
    z = np.mod((index + 0.5) / count + shift_u, 1.0)
    phi = 2.0 * math.pi * np.mod(index * 0.6180339887498949 + shift_phi, 1.0)
    radius = np.sqrt(np.maximum(0.0, 1.0 - z * z))
    return np.column_stack((radius * np.cos(phi), radius * np.sin(phi), z))


@lru_cache(maxsize=256)
def directional_albedo(
    mu: float,
    roughness: float,
    sample_count: int = 16_384,
    seed: int = 202,
    f0: float = 1.0,
) -> float:
    """Integrate GGX under a unit white furnace for a fixed view cosine."""

    cosine_o = min(max(float(mu), 1e-6), 1.0)
    outgoing = np.array([math.sqrt(max(0.0, 1.0 - cosine_o * cosine_o)), 0.0, cosine_o])
    incident = _directional_samples(sample_count, seed)
    n_dot_i = incident[:, 2]
    half_vector = incident + outgoing[None, :]
    half_vector /= np.linalg.norm(half_vector, axis=1)[:, None]
    n_dot_h = np.maximum(half_vector[:, 2], 0.0)
    v_dot_h = np.maximum(half_vector @ outgoing, 0.0)
    alpha = max(float(roughness), 1e-4) ** 2
    alpha2 = alpha * alpha
    denom = n_dot_h * n_dot_h * (alpha2 - 1.0) + 1.0
    distribution = alpha2 / (math.pi * denom * denom)
    geometry = _smith_g1(n_dot_i, alpha) * _smith_g1(cosine_o, alpha)
    fresnel = float(f0) + (1.0 - float(f0)) * (1.0 - v_dot_h) ** 5
    brdf = distribution * geometry * fresnel / np.maximum(4.0 * n_dot_i * cosine_o, 1e-15)
    # Uniform hemisphere pdf = 1/(2*pi).
    estimate = float(2.0 * math.pi * np.mean(brdf * n_dot_i))
    return min(max(estimate, 1e-12), 1.0 - 1e-12)


@lru_cache(maxsize=128)
def average_albedo(
    roughness: float,
    sample_count: int = 16_384,
    seed: int = 203,
    f0: float = 1.0,
) -> float:
    """Cosine-weighted average of directional GGX albedo."""

    strata = min(64, max(8, int(math.sqrt(max(sample_count, 64)) // 2)))
    per_stratum = max(64, int(sample_count) // strata)
    u = (np.arange(strata, dtype=float) + 0.5) / strata
    # mu=sqrt(u) samples density 2*mu, exactly the E_avg measure.
    mus = np.sqrt(u)
    values = [
        directional_albedo(float(mu), roughness, per_stratum, seed + index * 17, f0)
        for index, mu in enumerate(mus)
    ]
    return min(max(float(np.mean(values)), 1e-12), 1.0 - 1e-12)


def kulla_conty_brdf(
    wi: Iterable[float], wo: Iterable[float], roughness: float, f0: float = 1.0
) -> float:
    """GGX plus Kulla--Conty energy compensation for a scalar Fresnel term."""

    incident = _unit(wi)
    outgoing = _unit(wo)
    if incident[2] <= 0.0 or outgoing[2] <= 0.0:
        return 0.0
    single = ggx_brdf(incident, outgoing, roughness, f0)
    e_i = directional_albedo(float(incident[2]), roughness, 4096, 911, f0)
    e_o = directional_albedo(float(outgoing[2]), roughness, 4096, 911, f0)
    e_avg = average_albedo(roughness, 8192, 919, f0)
    # Integral of Schlick's (1-cos)^5 under the cosine measure is 1/21.
    average_fresnel = float(f0) + (1.0 - float(f0)) / 21.0
    fresnel_scale = (average_fresnel * average_fresnel * e_avg) / max(
        1.0 - average_fresnel * (1.0 - e_avg), 1e-12
    )
    multiple = (1.0 - e_i) * (1.0 - e_o) / max(math.pi * (1.0 - e_avg), 1e-12)
    return max(single + fresnel_scale * multiple, 0.0)


def white_furnace_response(
    mu: float,
    roughness: float,
    f0: float = 1.0,
    compensated: bool = False,
    sample_count: int = 32_768,
    seed: int = 204,
) -> float:
    """Directional reflected energy under constant unit illumination."""

    single = directional_albedo(mu, roughness, sample_count, seed, f0)
    if not compensated:
        return single
    e_avg = average_albedo(roughness, min(sample_count, 16_384), seed + 1, f0)
    average_fresnel = float(f0) + (1.0 - float(f0)) / 21.0
    fresnel_scale = (average_fresnel * average_fresnel * e_avg) / max(
        1.0 - average_fresnel * (1.0 - e_avg), 1e-12
    )
    # The separable multiple-scattering term integrates to (1-E_o)*F_ms.
    return single + (1.0 - single) * fresnel_scale
