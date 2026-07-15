"""Vectorized full and reduced-cost metallic-roughness shader models."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Mapping

import numpy as np


# Abstract scalar-equivalent work units, applied to optimized SPIR-V rather
# than GLSL text. These are deliberately a static comparison model, not GPU
# timestamps: basic scalar arithmetic costs one unit, division costs eight,
# and one texture request costs twenty-four. Extended GLSL instructions are
# expanded below into documented scalar-equivalent formulas.
BASIC_ARITHMETIC_OPS = {
    "OpFAdd",
    "OpFSub",
    "OpFMul",
    "OpFNegate",
    "OpIAdd",
    "OpISub",
    "OpIMul",
}
DIVISION_OPS = {"OpFDiv", "OpSDiv", "OpUDiv"}
CONTROL_FLOW_OPS = {
    "OpBranch",
    "OpBranchConditional",
    "OpLoopMerge",
    "OpSelectionMerge",
    "OpPhi",
}
DIVISION_WEIGHT = 8
TEXTURE_SAMPLE_WEIGHT = 24
CONTRACT_FIELDS = {
    "visibility",
    "fresnel_power",
    "prefilter",
    "tonemap",
    "gamma",
    "normal_frame",
}


def _normalize(vectors: np.ndarray) -> np.ndarray:
    lengths = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.maximum(lengths, 1e-12)


def shade(samples: Mapping[str, np.ndarray], *, variant: str = "full") -> np.ndarray:
    """Evaluate one of three shader variants on a structure-of-arrays batch."""

    if variant not in {"full", "fast10", "fast20"}:
        raise ValueError("variant must be full, fast10, or fast20")
    n = _normalize(np.asarray(samples["normal"], dtype=np.float64))
    v = _normalize(np.asarray(samples["view"], dtype=np.float64))
    l = _normalize(np.asarray(samples["light"], dtype=np.float64))
    base = np.asarray(samples["base_color"], dtype=np.float64)
    metallic = np.clip(np.asarray(samples["metallic"], dtype=np.float64), 0.0, 1.0)
    roughness = np.clip(np.asarray(samples["roughness"], dtype=np.float64), 0.15, 1.0)
    h = _normalize(v + l)
    ndotl = np.clip(np.sum(n * l, axis=1), 0.0, 1.0)
    ndotv = np.clip(np.sum(n * v, axis=1), 0.0, 1.0)
    ndoth = np.clip(np.sum(n * h, axis=1), 0.0, 1.0)
    vdoth = np.clip(np.sum(v * h, axis=1), 0.0, 1.0)
    alpha2 = roughness**4
    d_denom = ndoth * ndoth * (alpha2 - 1.0) + 1.0
    distribution = alpha2 / (math.pi * d_denom * d_denom + 1e-9)
    k = (roughness + 1.0) ** 2 / 8.0
    f0 = 0.04 * (1.0 - metallic[:, None]) + base * metallic[:, None]
    one_minus_h = 1.0 - vdoth

    if variant == "full":
        geometry_v = ndotv / (ndotv * (1.0 - k) + k + 1e-9)
        geometry_l = ndotl / (ndotl * (1.0 - k) + k + 1e-9)
        fresnel = f0 + (1.0 - f0) * (one_minus_h**5)[:, None]
        visibility = geometry_v * geometry_l / np.maximum(4.0 * ndotv * ndotl, 1e-6)
    else:
        # Algebraically cancel NdotV/NdotL in Schlick-GGX. This removes two
        # divides and two multiplies without changing the well-conditioned case.
        gv_denom = ndotv * (1.0 - k) + k
        gl_denom = ndotl * (1.0 - k) + k
        visibility = 1.0 / np.maximum(4.0 * gv_denom * gl_denom, 1e-6)
        visibility = np.where((ndotv > 0.0) & (ndotl > 0.0), visibility, 0.0)
        if variant == "fast10":
            x2 = one_minus_h * one_minus_h
            fresnel = f0 + (1.0 - f0) * (x2 * x2 * one_minus_h)[:, None]
        else:
            # A fourth-power Fresnel is the more aggressive ALU variant.
            x2 = one_minus_h * one_minus_h
            fresnel = f0 + (1.0 - f0) * (x2 * x2)[:, None]

    specular = distribution[:, None] * visibility[:, None] * fresnel
    diffuse = (1.0 - fresnel) * (1.0 - metallic[:, None]) * base / math.pi
    return np.maximum((diffuse + specular) * ndotl[:, None] * 3.0, 0.0)


def shader_contract(shader: str | Path) -> dict[str, object]:
    """Read and verify the machine-readable quality contract in one GLSL file."""

    source = Path(shader)
    text = source.read_text(encoding="utf-8")
    match = re.search(r"^// GAMES106_ORACLE (?P<fields>.+)$", text, re.MULTILINE)
    if match is None:
        raise ValueError(f"missing GAMES106_ORACLE contract: {source}")
    fields = dict(item.split("=", 1) for item in match.group("fields").split())
    if set(fields) != CONTRACT_FIELDS:
        raise ValueError(f"invalid GAMES106_ORACLE fields: {sorted(fields)}")
    contract: dict[str, object] = {
        **fields,
        "fresnel_power": int(fields["fresnel_power"]),
        "source_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }

    def require(field: str, condition: bool) -> None:
        if not condition:
            raise ValueError(f"{field} contract does not match checked GLSL: {source}")

    require(
        "visibility",
        (
            fields["visibility"] == "schlick_product"
            and "float G_SchlicksmithGGX" in text
            and "vec3 spec = D * F * G /" in text
        )
        or (
            fields["visibility"] == "cancelled"
            and "float V_SchlicksmithGGX" in text
            and "vec3 spec = D * F * visibility;" in text
        ),
    )
    require(
        "fresnel_power",
        (
            fields["fresnel_power"] == "5"
            and (text.count(", 5.0)") >= 2 or text.count("x2 * x2 * x") >= 2)
        )
        or (
            fields["fresnel_power"] == "4"
            and text.count("x2 * x2") >= 2
            and "x2 * x2 * x" not in text
        ),
    )
    require(
        "prefilter",
        (
            fields["prefilter"] == "manual_lerp"
            and "floor(lod)" in text
            and "ceil(lod)" in text
            and text.count("textureLod(prefilteredMap") == 2
        )
        or (
            fields["prefilter"] == "hardware_lod"
            and text.count("textureLod(prefilteredMap") == 1
        ),
    )
    require(
        "tonemap",
        (
            fields["tonemap"] == "uncharted2"
            and "Uncharted2Tonemap(color * uboParams.exposure)" in text
        )
        or (
            fields["tonemap"] == "reinhard2"
            and "color = color / (color + vec3(2.0));" in text
        ),
    )
    require(
        "gamma",
        (
            fields["gamma"] == "pow"
            and "pow(color, vec3(1.0f / uboParams.gamma))" in text
        )
        or (fields["gamma"] == "sqrt" and "color = sqrt(color);" in text),
    )
    require(
        "normal_frame",
        (
            fields["normal_frame"] == "normalized_tbn"
            and "vec3 N = normalize(inNormal);" in text
            and "vec3 T = normalize(inTangent.xyz);" in text
            and "vec3 B = normalize(cross(N, T));" in text
        )
        or (
            fields["normal_frame"] == "asset_tbn"
            and "vec3 N = inNormal;" in text
            and "vec3 T = inTangent.xyz;" in text
            and "vec3 B = cross(N, T);" in text
        ),
    )
    require("normal_frame", "return normalize(TBN * tangentNormal);" in text)
    return contract


def _quality_corpus(sample_count: int = 4096) -> dict[str, np.ndarray | float]:
    rng = np.random.default_rng(106)
    unit_normal = _normalize(rng.normal(size=(sample_count, 3)))
    tangent = rng.normal(size=(sample_count, 3))
    tangent -= np.sum(tangent * unit_normal, axis=1, keepdims=True) * unit_normal
    tangent = _normalize(tangent)
    in_normal = unit_normal * rng.uniform(0.97, 1.03, size=(sample_count, 1))
    in_tangent = tangent * rng.uniform(0.97, 1.03, size=(sample_count, 1))
    tangent_normal = np.column_stack(
        (
            rng.normal(0.0, 0.24, size=sample_count),
            rng.normal(0.0, 0.24, size=sample_count),
            rng.uniform(0.55, 1.0, size=sample_count),
        )
    )
    tangent_normal = _normalize(tangent_normal)
    view = _normalize(unit_normal + rng.normal(0.0, 0.42, size=(sample_count, 3)))
    lights = np.stack(
        [
            _normalize(unit_normal + rng.normal(0.0, 0.72, size=(sample_count, 3)))
            for _ in range(4)
        ],
        axis=1,
    )
    sharp_environment = rng.uniform(0.08, 1.6, size=(sample_count, 3))
    diffuse_environment = rng.uniform(0.08, 0.8, size=(sample_count, 3))
    prefiltered_mips = np.empty((sample_count, 10, 3), dtype=np.float64)
    for mip in range(10):
        blend = mip / 9.0
        prefiltered_mips[:, mip] = (
            sharp_environment * (1.0 - blend) + diffuse_environment * blend
        )
    return {
        "in_normal": in_normal,
        "in_tangent": in_tangent,
        "tangent_normal": tangent_normal,
        "view": view,
        "lights": lights,
        "albedo_srgb": rng.uniform(0.08, 0.95, size=(sample_count, 3)),
        "metallic": rng.uniform(0.0, 1.0, size=sample_count),
        "roughness": rng.uniform(0.15, 1.0, size=sample_count),
        "ao": rng.uniform(0.65, 1.0, size=sample_count),
        "irradiance": rng.uniform(0.05, 0.85, size=(sample_count, 3)),
        "brdf_lut": np.column_stack(
            (
                rng.uniform(0.25, 0.95, size=sample_count),
                rng.uniform(0.0, 0.18, size=sample_count),
            )
        ),
        "prefiltered_mips": prefiltered_mips,
        "exposure": 1.15,
        "gamma": 2.2,
    }


def _fresnel(cosine: np.ndarray, f0: np.ndarray, power: int) -> np.ndarray:
    return f0 + (1.0 - f0) * ((1.0 - cosine) ** power)[:, None]


def _evaluate_analytic_stages(
    samples: Mapping[str, np.ndarray | float], contract: Mapping[str, object]
) -> dict[str, np.ndarray]:
    in_normal = np.asarray(samples["in_normal"], dtype=np.float64)
    in_tangent = np.asarray(samples["in_tangent"], dtype=np.float64)
    tangent_normal = np.asarray(samples["tangent_normal"], dtype=np.float64)
    if contract["normal_frame"] == "normalized_tbn":
        frame_normal = _normalize(in_normal)
        frame_tangent = _normalize(in_tangent)
        frame_bitangent = _normalize(np.cross(frame_normal, frame_tangent))
    else:
        frame_normal = in_normal
        frame_tangent = in_tangent
        frame_bitangent = np.cross(frame_normal, frame_tangent)
    normal = _normalize(
        frame_tangent * tangent_normal[:, 0, None]
        + frame_bitangent * tangent_normal[:, 1, None]
        + frame_normal * tangent_normal[:, 2, None]
    )

    view = _normalize(np.asarray(samples["view"], dtype=np.float64))
    lights = np.asarray(samples["lights"], dtype=np.float64)
    albedo = np.asarray(samples["albedo_srgb"], dtype=np.float64) ** 2.2
    metallic = np.asarray(samples["metallic"], dtype=np.float64)
    roughness = np.asarray(samples["roughness"], dtype=np.float64)
    f0 = 0.04 * (1.0 - metallic[:, None]) + albedo * metallic[:, None]
    ndotv = np.clip(np.sum(normal * view, axis=1), 0.0, 1.0)
    direct = np.zeros_like(albedo)
    alpha2 = roughness**4
    k = (roughness + 1.0) ** 2 / 8.0
    power = int(contract["fresnel_power"])
    for light_index in range(lights.shape[1]):
        light = _normalize(lights[:, light_index])
        half_vector = _normalize(view + light)
        ndoth = np.clip(np.sum(normal * half_vector, axis=1), 0.0, 1.0)
        ndotl = np.clip(np.sum(normal * light, axis=1), 0.0, 1.0)
        denominator = ndoth * ndoth * (alpha2 - 1.0) + 1.0
        distribution = alpha2 / (math.pi * denominator * denominator)
        fresnel = _fresnel(ndotv, f0, power)
        if contract["visibility"] == "schlick_product":
            geometry_l = ndotl / np.maximum(ndotl * (1.0 - k) + k, 1.0e-12)
            geometry_v = ndotv / np.maximum(ndotv * (1.0 - k) + k, 1.0e-12)
            specular = (
                distribution[:, None]
                * fresnel
                * (geometry_l * geometry_v)[:, None]
                / (4.0 * ndotl * ndotv + 0.001)[:, None]
            )
        else:
            denominator_l = ndotl * (1.0 - k) + k
            denominator_v = ndotv * (1.0 - k) + k
            visibility = 1.0 / np.maximum(
                4.0 * denominator_l * denominator_v, 0.001
            )
            specular = distribution[:, None] * fresnel * visibility[:, None]
        diffuse_weight = (1.0 - fresnel) * (1.0 - metallic[:, None])
        contribution = (diffuse_weight * albedo / math.pi + specular) * ndotl[:, None]
        direct += np.where((ndotl > 0.0)[:, None], contribution, 0.0)

    lod = roughness * 9.0
    lower = np.floor(lod).astype(int)
    upper = np.ceil(lod).astype(int)
    fraction = lod - lower
    mips = np.asarray(samples["prefiltered_mips"], dtype=np.float64)
    row = np.arange(len(lod))
    if contract["prefilter"] == "manual_lerp":
        first, second = mips[row, lower], mips[row, upper]
        reflection = first * (1.0 - fraction[:, None]) + second * fraction[:, None]
    else:
        # textureLod uses the sampler's linear mip mode, equivalent to the
        # explicit floor/ceil interpolation above for this deterministic fixture.
        reflection = (
            mips[row, lower] * (1.0 - fraction[:, None])
            + mips[row, upper] * fraction[:, None]
        )

    irradiance = np.asarray(samples["irradiance"], dtype=np.float64)
    brdf = np.asarray(samples["brdf_lut"], dtype=np.float64)
    # Keep the equation visibly identical to the GLSL F_SchlickR function.
    ambient_fresnel = f0 + (
        np.maximum(1.0 - roughness[:, None], f0) - f0
    ) * ((1.0 - ndotv) ** power)[:, None]
    diffuse = irradiance * albedo
    specular_ibl = reflection * (
        ambient_fresnel * brdf[:, 0, None] + brdf[:, 1, None]
    )
    diffuse_weight = (1.0 - ambient_fresnel) * (1.0 - metallic[:, None])
    ambient = (diffuse_weight * diffuse + specular_ibl) * np.asarray(samples["ao"])[
        :, None
    ]
    linear_rgb = np.maximum(ambient + direct, 0.0)
    color = linear_rgb
    exposure = float(samples["exposure"])
    if contract["tonemap"] == "uncharted2":
        def uncharted(value: np.ndarray | float) -> np.ndarray:
            value = np.asarray(value, dtype=np.float64)
            return (
                (value * (0.15 * value + 0.10 * 0.50) + 0.20 * 0.02)
                / (value * (0.15 * value + 0.50) + 0.20 * 0.30)
                - 0.02 / 0.30
            )

        color = uncharted(color * exposure) / uncharted(11.2)
    elif contract["tonemap"] == "reinhard2":
        color = color * exposure
        color = color / (color + 2.0)
    else:
        raise ValueError(f"unsupported tone map: {contract['tonemap']}")
    if contract["gamma"] == "pow":
        color = np.maximum(color, 0.0) ** (1.0 / float(samples["gamma"]))
    else:
        color = np.sqrt(np.maximum(color, 0.0))
    return {
        "normal": normal,
        "prefiltered_reflection": reflection,
        "direct_lighting": direct,
        "linear_rgb": linear_rgb,
        "final_rgb": color,
    }


def shader_quality_metrics(
    *, shader_root: str | Path | None = None, sample_count: int = 4096
) -> dict[str, object]:
    """Measure analytic stage sensitivity for behavior read from checked GLSL.

    This source-linked model samples texture results directly. It is useful for
    locating which equations changed, but it is supplemental to the rendered
    framebuffer gate because it cannot reproduce coordinate/filter coupling.
    """

    root = (
        Path(shader_root)
        if shader_root is not None
        else Path(__file__).resolve().parents[2]
        / "vulkan/data/homework/shaders/glsl/homework5"
    )
    contracts = {
        variant: shader_contract(root / f"pbrtexture_{variant}.frag")
        for variant in ("full", "fast10", "fast20")
    }
    samples = _quality_corpus(sample_count)
    evaluated = {
        variant: _evaluate_analytic_stages(samples, contract)
        for variant, contract in contracts.items()
    }
    stage_relative_rmse: dict[str, dict[str, float]] = {}
    for variant, stages in evaluated.items():
        stage_relative_rmse[variant] = {}
        for stage, values in stages.items():
            reference = evaluated["full"][stage]
            scale = max(1.0e-12, float(np.sqrt(np.mean(reference * reference))))
            error = float(np.sqrt(np.mean((values - reference) ** 2)) / scale)
            stage_relative_rmse[variant][stage] = round(error, 8)
    return {
        "quality_model": "checked_glsl_analytic_stage_cpu_v2",
        "sample_count": sample_count,
        "source_sha256": {
            variant: contract["source_sha256"] for variant, contract in contracts.items()
        },
        "stage_relative_rmse": stage_relative_rmse,
    }


def _run_tool(arguments: list[str], *, cwd: Path) -> None:
    completed = subprocess.run(
        arguments,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=60,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"{' '.join(arguments)} failed:\n{completed.stdout}")


def _tool(name: str) -> str:
    executable = shutil.which(name)
    if executable is None:
        raise RuntimeError(
            f"{name} is required to derive HW5 shader costs; install glslang and SPIRV-Tools"
        )
    return executable


def _extended_cost(name: str, lanes: int) -> int:
    """Expand one GLSL.std.450 instruction into scalar-equivalent work."""

    if name == "Pow":
        return 12 * lanes
    if name == "Normalize":
        # dot(v,v), reciprocal square root, then one multiply per component.
        return 3 * lanes + 7
    if name == "Cross":
        return 9  # six multiplies and three subtracts for vec3
    if name == "Reflect":
        return 3 * lanes + 2  # dot, scale, subtract
    if name == "FMix":
        return 3 * lanes
    if name == "Sqrt":
        return 8 * lanes
    if name in {"FClamp", "FMax", "Floor", "Ceil"}:
        return lanes
    raise ValueError(f"unmodelled GLSL.std.450 instruction in HW5 shader: {name}")


def _parse_spirv_cost(assembly: str) -> tuple[dict[str, int], dict[str, int]]:
    """Return category costs and raw opcode counts from SPIR-V assembly."""

    type_lanes: dict[str, int] = {}
    type_shapes: dict[str, tuple[int, ...]] = {}
    value_types: dict[str, str] = {}
    opcode_counts: dict[str, int] = {}
    category_costs = {
        "arithmetic": 0,
        "division": 0,
        "extended_math": 0,
        "texture": 0,
        "control_flow": 0,
    }

    for line in assembly.splitlines():
        tokens = line.split()
        try:
            opcode_index = next(index for index, token in enumerate(tokens) if token.startswith("Op"))
        except StopIteration:
            continue
        opcode = tokens[opcode_index]
        opcode_counts[opcode] = opcode_counts.get(opcode, 0) + 1
        has_result = opcode_index >= 2 and tokens[1] == "="
        result_id = tokens[0] if has_result else None
        result_type = (
            tokens[opcode_index + 1]
            if has_result
            and opcode_index + 1 < len(tokens)
            and tokens[opcode_index + 1].startswith("%")
            else None
        )

        if opcode in {"OpTypeFloat", "OpTypeInt", "OpTypeBool"} and result_id:
            type_lanes[result_id] = 1
        elif opcode == "OpTypeVector" and result_id:
            lanes = int(tokens[opcode_index + 2])
            type_lanes[result_id] = lanes
            type_shapes[result_id] = (lanes,)
        elif opcode == "OpTypeMatrix" and result_id:
            rows = type_lanes[tokens[opcode_index + 1]]
            columns = int(tokens[opcode_index + 2])
            type_lanes[result_id] = rows * columns
            type_shapes[result_id] = (rows, columns)

        if result_id and result_type:
            value_types[result_id] = result_type
        lanes = type_lanes.get(result_type or "", 1)

        if opcode in BASIC_ARITHMETIC_OPS:
            category_costs["arithmetic"] += lanes
        elif opcode in DIVISION_OPS:
            category_costs["division"] += DIVISION_WEIGHT * lanes
        elif opcode == "OpDot":
            operand_id = tokens[opcode_index + 2]
            operand_lanes = type_lanes.get(value_types.get(operand_id, ""), 1)
            category_costs["arithmetic"] += 2 * operand_lanes - 1
        elif opcode == "OpVectorTimesScalar":
            category_costs["arithmetic"] += lanes
        elif opcode == "OpMatrixTimesVector":
            matrix_id = tokens[opcode_index + 2]
            rows, columns = type_shapes[value_types[matrix_id]]
            category_costs["arithmetic"] += rows * (2 * columns - 1)
        elif opcode == "OpExtInst":
            instruction = tokens[opcode_index + 3]
            category_costs["extended_math"] += _extended_cost(instruction, lanes)
        elif opcode.startswith("OpImageSample"):
            category_costs["texture"] += TEXTURE_SAMPLE_WEIGHT
        elif opcode in CONTROL_FLOW_OPS:
            category_costs["control_flow"] += 1

    return category_costs, opcode_counts


def shader_cost_report(shader: str | Path) -> dict[str, object]:
    """Compile, optimize, disassemble, and cost one real GLSL shader.

    The model intentionally measures an optimized SPIR-V module so dead GLSL
    does not earn a reduction. It is suitable for deterministic comparisons of
    these three variants, but it is not a substitute for device timestamps.
    """

    source = Path(shader).resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    with tempfile.TemporaryDirectory(prefix="games106-hw5-cost-") as temporary:
        work = Path(temporary)
        unoptimized = work / "shader.spv"
        optimized = work / "shader.opt.spv"
        disassembly = work / "shader.opt.spvasm"
        _run_tool(
            [_tool("glslangValidator"), "-V", "-Os", str(source), "-o", str(unoptimized)],
            cwd=work,
        )
        _run_tool([_tool("spirv-opt"), "-O", str(unoptimized), "-o", str(optimized)], cwd=work)
        _run_tool(
            [_tool("spirv-dis"), "--no-color", str(optimized), "-o", str(disassembly)],
            cwd=work,
        )
        optimized_bytes = optimized.read_bytes()
        category_costs, opcode_counts = _parse_spirv_cost(
            disassembly.read_text(encoding="utf-8")
        )
    return {
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "optimized_spirv_sha256": hashlib.sha256(optimized_bytes).hexdigest(),
        "weighted_cost": sum(category_costs.values()),
        "category_costs": category_costs,
        "opcode_counts": opcode_counts,
    }


def operation_counts(*, shader_root: str | Path | None = None) -> dict[str, int]:
    """Derive comparable costs from the three actual optimized GLSL modules."""

    root = (
        Path(shader_root)
        if shader_root is not None
        else Path(__file__).resolve().parents[2]
        / "vulkan/data/homework/shaders/glsl/homework5"
    )
    return {
        variant: int(
            shader_cost_report(root / f"pbrtexture_{variant}.frag")["weighted_cost"]
        )
        for variant in ("full", "fast10", "fast20")
    }
