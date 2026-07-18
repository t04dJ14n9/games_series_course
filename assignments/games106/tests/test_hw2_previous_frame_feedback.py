"""Source-integration regressions for the original NVIDIA HW2 VRS lane.

The portable oracle proves the tile policy.  These tests prove that the copied
Vulkan example actually feeds that policy with a completed rendered frame,
rather than with a static screen-coordinate illustration.
"""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "assignments" / "games106" / "vulkan" / "homework" / "homework2" / "homework2.cpp"
HEADER = SOURCE.with_suffix(".h")


def _source() -> str:
    return SOURCE.read_text(encoding="utf-8")


def test_hw2_replaces_static_screen_pattern_with_completed_frame_feedback() -> None:
    text = _source()

    # Regression: the rejected implementation generated a radial detail spot
    # and a vertical motion stripe from normalized screen coordinates.
    for rejected in (
        "const float nx",
        "const float ny",
        "sqrt(nx * nx + ny * ny)",
        "abs(nx) <",
    ):
        assert rejected not in text

    for required in (
        "readCompletedFrame",
        "vkCmdCopyImageToBuffer",
        "VK_IMAGE_LAYOUT_PRESENT_SRC_KHR",
        "depthStencil.image",
        "glm::inverse(currentViewProjection)",
        "previousViewProjection",
        "updateShadingRateFromCompletedFrame",
    ):
        assert required in text

    # renderFrame returns only after this framework's submitFrame has waited
    # for the queue, so feedback must happen after it and before the next draw.
    render = text.index("renderFrame();", text.index("void VulkanExample::render()"))
    feedback = text.index("updateShadingRateFromCompletedFrame", render)
    assert render < feedback


def test_hw2_bootstraps_full_rate_then_uploads_feedback_for_next_frame() -> None:
    text = _source()
    header = HEADER.read_text(encoding="utf-8")

    for required in (
        "VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV",
        "uploadShadingRateMap",
        "VK_IMAGE_LAYOUT_SHADING_RATE_OPTIMAL_NV",
        "VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL",
        "VK_ACCESS_SHADING_RATE_IMAGE_READ_BIT_NV",
        "VK_PIPELINE_STAGE_SHADING_RATE_IMAGE_BIT_NV",
    ):
        assert required in text

    # The base depth target is overridden so its actual samples can legally be
    # copied and reconstructed on the CPU after a completed frame.
    assert "VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT" in text
    assert "void setupDepthStencil() override;" in header


def test_hw2_records_readback_before_presenting_the_swapchain_image() -> None:
    text = _source()
    build_start = text.index("void VulkanExample::buildCommandBuffers()")
    render_pass_end = text.index("vkCmdEndRenderPass(drawCmdBuffers[i]);", build_start)
    readback = text.index("recordFeedbackReadback(drawCmdBuffers[i], swapChain.images[i]);", build_start)
    command_buffer_end = text.index("vkEndCommandBuffer(drawCmdBuffers[i])", build_start)

    assert render_pass_end < readback < command_buffer_end

    # The CPU parser runs only after renderFrame/submitFrame has completed; it
    # must not try to submit a fresh copy from an already-presented image.
    read_start = text.index("void VulkanExample::readCompletedFrame")
    read_end = text.index("void VulkanExample::updateShadingRateFromCompletedFrame", read_start)
    assert "createCommandBuffer" not in text[read_start:read_end]


def test_hw2_uses_conservative_tile_maxima_and_one_rung_hysteresis() -> None:
    text = _source()

    for required in (
        "maxLuminanceGradient",
        "maxMotionPixels",
        "std::max",
        "applyOneRungHysteresis",
        "previousRates",
    ):
        assert required in text

    # A newly detected edge or fast motion must refine immediately; only
    # coarsening is delayed by one rung so the conservative choice wins.
    assert "candidateRung <= previousRung" in text
    assert "previousRung + 1" in text
