"""Source/reproducibility gate for the original MoltenVK framebuffer lanes."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[3]
COURSE = ROOT / "assignments" / "games106"
VULKAN = COURSE / "vulkan"


def test_vulkan_checkout_contains_pinned_glm_and_no_external_moltenvk_link() -> None:
    assert (VULKAN / "external/glm/glm/glm.hpp").is_file()
    assert (VULKAN / "external/glm/copying.txt").is_file()
    provenance = (VULKAN / "external/glm/README.vendor.md").read_text(encoding="utf-8")
    assert "0.9.9.8" in provenance
    assert "bf71a834948186f4097caa076cd2663c69a10e1e" in provenance
    moltenvk = VULKAN / "xcode/MoltenVK"
    assert not moltenvk.is_symlink(), "publication must not retain a host-local MoltenVK symlink"


def test_base_exposes_deterministic_command_line_swapchain_capture() -> None:
    header = (VULKAN / "base/vulkanexamplebase.h").read_text(encoding="utf-8")
    source = (VULKAN / "base/vulkanexamplebase.cpp").read_text(encoding="utf-8")
    for token in (
        'commandLineParser.add("screenshot"',
        'commandLineParser.add("screenshotframe"',
        "saveSwapchainScreenshot",
        "VK_IMAGE_USAGE_TRANSFER_SRC_BIT",
        "VK_IMAGE_LAYOUT_PRESENT_SRC_KHR",
        "VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL",
        "screenshotFrame",
        "renderedFrameCount",
    ):
        assert token in header + source
    assert "saveSwapchainScreenshot(screenshotFilename)" in source
    assert "vkCmdCopyImageToBuffer" in source
    assert "VkBufferMemoryBarrier" in source
    assert "vkCmdBlitImage" not in source[source.index(
        "void VulkanExampleBase::saveSwapchainScreenshot"
    ) : source.index("std::string VulkanExampleBase::getWindowTitle")]
    submit = source[source.index("void VulkanExampleBase::submitFrame()") : source.index("VulkanExampleBase::VulkanExampleBase")]
    assert submit.index("saveSwapchainScreenshot") < submit.index("swapChain.queuePresent")


def test_macos_verifier_captures_every_original_lane_and_hw5_variant() -> None:
    verifier = COURSE / "verify_macos.sh"
    assert verifier.is_file()
    text = verifier.read_text(encoding="utf-8")
    for token in (
        "homework0",
        "homework1",
        "homework4",
        "homework5",
        "capture hw5-full homework5 2 0",
        "capture hw5-fast10 homework5 2 1",
        "capture hw5-fast20 homework5 2 2",
        "--screenshot",
        "--screenshotframe",
        "original-smoke",
        "hw5-frame-metrics.json",
        'relative_rmse["fast10"] < 0.06',
        'relative_rmse["fast20"] < 0.12',
    ):
        assert token in text


def test_checked_hw5_moltenvk_frames_meet_relative_rgb_rmse_gates() -> None:
    """Use rendered pixels—not a disconnected analytic fixture—as the gate."""

    evidence = COURSE / "original-smoke"
    frames = {
        variant: np.asarray(
            Image.open(evidence / f"hw5-{variant}.png").convert("RGB"),
            dtype=np.float64,
        )
        / 255.0
        for variant in ("full", "fast10", "fast20")
    }
    reference = frames["full"]
    reference_rms = float(np.sqrt(np.mean(reference * reference)))
    assert reference_rms > 0.0
    relative_rmse = {
        variant: float(
            np.sqrt(np.mean((frames[variant] - reference) ** 2)) / reference_rms
        )
        for variant in ("fast10", "fast20")
    }
    assert relative_rmse["fast10"] < 0.06
    assert relative_rmse["fast20"] < 0.12

    recorded = json.loads(
        (evidence / "hw5-frame-metrics.json").read_text(encoding="utf-8")
    )
    assert recorded["quality_model"] == "moltenvk_captured_frame_v1"
    assert recorded["metric"] == "all_pixel_rgb_relative_rmse"
    assert recorded["resolution"] == [1280, 720]
    for variant, value in relative_rmse.items():
        assert recorded["relative_rmse"][variant] == round(value, 8)
    shader_root = VULKAN / "data/homework/shaders/glsl/homework5"
    for variant in ("full", "fast10", "fast20"):
        source = shader_root / f"pbrtexture_{variant}.frag"
        spirv = source.with_suffix(source.suffix + ".spv")
        assert recorded["shader_source_sha256"][variant] == hashlib.sha256(
            source.read_bytes()
        ).hexdigest()
        assert recorded["shader_spirv_sha256"][variant] == hashlib.sha256(
            spirv.read_bytes()
        ).hexdigest()
