/*
* Vulkan Example - Variable rate shading
*
* Copyright (C) 2020-2022 by Sascha Willems - www.saschawillems.de
*
* This code is licensed under the MIT license (MIT) (http://opensource.org/licenses/MIT)
*/

#include "homework2.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>

namespace {
constexpr const char* kRequiredShadingRateExtension = "VK_NV_shading_rate_image";

int rateRung(uint8_t rate)
{
	if (rate == VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV) {
		return 0;
	}
	if (rate == VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X2_PIXELS_NV) {
		return 1;
	}
	return 2;
}

uint8_t rateForRung(int rung)
{
	static const uint8_t rates[] = {
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X2_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_4X4_PIXELS_NV,
	};
	return rates[std::max(0, std::min(2, rung))];
}

// Refine immediately when new detail or motion appears. Coarsening is limited
// to one rung per completed frame, avoiding flicker without ever overriding a
// conservative high-detail decision.
uint8_t applyOneRungHysteresis(uint8_t candidate, uint8_t previous)
{
	const int candidateRung = rateRung(candidate);
	const int previousRung = rateRung(previous);
	if (candidateRung <= previousRung) {
		return candidate;
	}
	return rateForRung(std::min(candidateRung, previousRung + 1));
}

// Convert per-tile content contrast and motion magnitude into the palette
// indices uploaded to shadingRateImage. Max-based thresholds are conservative:
// a small edge or fast object keeps the entire tile at 1x1.
std::vector<uint8_t> buildContentMotionRateMap(
	const std::vector<float>& content,
	const std::vector<float>& motion,
	const std::vector<uint8_t>& previousRates)
{
	assert(content.size() == motion.size() && content.size() == previousRates.size());
	std::vector<uint8_t> rates(content.size(), VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_4X4_PIXELS_NV);
	for (size_t tile = 0; tile < rates.size(); tile++) {
		uint8_t candidate = VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_4X4_PIXELS_NV;
		if (content[tile] >= 0.12f || motion[tile] >= 5.0f) {
			candidate = VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV;
		} else if (content[tile] >= 0.03f || motion[tile] >= 1.0f) {
			candidate = VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X2_PIXELS_NV;
		}
		rates[tile] = applyOneRungHysteresis(candidate, previousRates[tile]);
	}
	return rates;
}

bool isSupportedFeedbackColorFormat(VkFormat format)
{
	return format == VK_FORMAT_R8G8B8A8_UNORM ||
		format == VK_FORMAT_R8G8B8A8_SRGB ||
		format == VK_FORMAT_B8G8R8A8_UNORM ||
		format == VK_FORMAT_B8G8R8A8_SRGB;
}
}

VulkanExample::VulkanExample() : VulkanExampleBase(ENABLE_VALIDATION)
{
	title = "Variable rate shading";
	apiVersion = VK_API_VERSION_1_1;
	camera.type = Camera::CameraType::firstperson;
	camera.flipY = true;
	camera.setPosition(glm::vec3(0.0f, 1.0f, 0.0f));
	camera.setRotation(glm::vec3(0.0f, -90.0f, 0.0f));
	camera.setPerspective(60.0f, (float)width / (float)height, 0.1f, 256.0f);
	camera.setRotationSpeed(0.25f);
	enabledInstanceExtensions.push_back(VK_KHR_GET_PHYSICAL_DEVICE_PROPERTIES_2_EXTENSION_NAME);
	enabledDeviceExtensions.push_back(VK_NV_SHADING_RATE_IMAGE_EXTENSION_NAME);
}

VulkanExample::~VulkanExample()
{
	vkDeviceWaitIdle(device);
	vkDestroyPipeline(device, basePipelines.masked, nullptr);
	vkDestroyPipeline(device, basePipelines.opaque, nullptr);
	vkDestroyPipeline(device, shadingRatePipelines.masked, nullptr);
	vkDestroyPipeline(device, shadingRatePipelines.opaque, nullptr);
	vkDestroyPipelineLayout(device, pipelineLayout, nullptr);
	vkDestroyDescriptorSetLayout(device, descriptorSetLayout, nullptr);
	vkDestroyImageView(device, shadingRateImage.view, nullptr);
	vkDestroyImage(device, shadingRateImage.image, nullptr);
	vkFreeMemory(device, shadingRateImage.memory, nullptr);
	destroyFeedbackBuffers();
	shaderData.buffer.destroy();
}

void VulkanExample::getEnabledFeatures()
{
	enabledFeatures.samplerAnisotropy = deviceFeatures.samplerAnisotropy;
	// POI
	enabledPhysicalDeviceShadingRateImageFeaturesNV = {};
	enabledPhysicalDeviceShadingRateImageFeaturesNV.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADING_RATE_IMAGE_FEATURES_NV;
	enabledPhysicalDeviceShadingRateImageFeaturesNV.shadingRateImage = VK_TRUE;
	deviceCreatepNextChain = &enabledPhysicalDeviceShadingRateImageFeaturesNV;
}

// The stock framework depth target is attachment-only. HW2 reconstructs world
// positions from the completed depth buffer, so this override preserves the
// stock target while adding the transfer-source usage required for readback.
void VulkanExample::setupDepthStencil()
{
	VkImageCreateInfo imageCI{};
	imageCI.sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO;
	imageCI.imageType = VK_IMAGE_TYPE_2D;
	imageCI.format = depthFormat;
	imageCI.extent = { width, height, 1 };
	imageCI.mipLevels = 1;
	imageCI.arrayLayers = 1;
	imageCI.samples = VK_SAMPLE_COUNT_1_BIT;
	imageCI.tiling = VK_IMAGE_TILING_OPTIMAL;
	imageCI.usage = VK_IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
	VK_CHECK_RESULT(vkCreateImage(device, &imageCI, nullptr, &depthStencil.image));

	VkMemoryRequirements memReqs{};
	vkGetImageMemoryRequirements(device, depthStencil.image, &memReqs);
	VkMemoryAllocateInfo memoryAI{};
	memoryAI.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO;
	memoryAI.allocationSize = memReqs.size;
	memoryAI.memoryTypeIndex = vulkanDevice->getMemoryType(memReqs.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
	VK_CHECK_RESULT(vkAllocateMemory(device, &memoryAI, nullptr, &depthStencil.mem));
	VK_CHECK_RESULT(vkBindImageMemory(device, depthStencil.image, depthStencil.mem, 0));

	VkImageViewCreateInfo imageViewCI{};
	imageViewCI.sType = VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO;
	imageViewCI.viewType = VK_IMAGE_VIEW_TYPE_2D;
	imageViewCI.image = depthStencil.image;
	imageViewCI.format = depthFormat;
	imageViewCI.subresourceRange.aspectMask = VK_IMAGE_ASPECT_DEPTH_BIT;
	if (depthFormat >= VK_FORMAT_D16_UNORM_S8_UINT) {
		imageViewCI.subresourceRange.aspectMask |= VK_IMAGE_ASPECT_STENCIL_BIT;
	}
	imageViewCI.subresourceRange.levelCount = 1;
	imageViewCI.subresourceRange.layerCount = 1;
	VK_CHECK_RESULT(vkCreateImageView(device, &imageViewCI, nullptr, &depthStencil.view));
}

/*
	If the window has been resized, we need to recreate the shading rate image
*/
void VulkanExample::handleResize()
{
	destroyFeedbackBuffers();
	// Delete allocated resources
	vkDestroyImageView(device, shadingRateImage.view, nullptr);
	vkDestroyImage(device, shadingRateImage.image, nullptr);
	vkFreeMemory(device, shadingRateImage.memory, nullptr);
	shadingRateImage = {};
	// Recreate image
	prepareShadingRateImage();
	hasPreviousViewProjection = false;
	resized = false;
}

void VulkanExample::buildCommandBuffers()
{
	if (resized)
	{
		handleResize();
	}

	VkCommandBufferBeginInfo cmdBufInfo = vks::initializers::commandBufferBeginInfo();

	VkClearValue clearValues[2];
	clearValues[0].color = defaultClearColor;
	clearValues[0].color = { { 0.25f, 0.25f, 0.25f, 1.0f } };;
	clearValues[1].depthStencil = { 1.0f, 0 };

	VkRenderPassBeginInfo renderPassBeginInfo = vks::initializers::renderPassBeginInfo();
	renderPassBeginInfo.renderPass = renderPass;
	renderPassBeginInfo.renderArea.offset.x = 0;
	renderPassBeginInfo.renderArea.offset.y = 0;
	renderPassBeginInfo.renderArea.extent.width = width;
	renderPassBeginInfo.renderArea.extent.height = height;
	renderPassBeginInfo.clearValueCount = 2;
	renderPassBeginInfo.pClearValues = clearValues;

	const VkViewport viewport = vks::initializers::viewport((float)width, (float)height, 0.0f, 1.0f);
	const VkRect2D scissor = vks::initializers::rect2D(width, height, 0, 0);

	for (int32_t i = 0; i < drawCmdBuffers.size(); ++i)
	{
		renderPassBeginInfo.framebuffer = frameBuffers[i];
		VK_CHECK_RESULT(vkBeginCommandBuffer(drawCmdBuffers[i], &cmdBufInfo));
		vkCmdBeginRenderPass(drawCmdBuffers[i], &renderPassBeginInfo, VK_SUBPASS_CONTENTS_INLINE);
		vkCmdSetViewport(drawCmdBuffers[i], 0, 1, &viewport);
		vkCmdSetScissor(drawCmdBuffers[i], 0, 1, &scissor);
		vkCmdBindDescriptorSets(drawCmdBuffers[i], VK_PIPELINE_BIND_POINT_GRAPHICS, pipelineLayout, 0, 1, &descriptorSet, 0, nullptr);

		// POI: Bind the image that contains the shading rate patterns
		if (enableShadingRate) {
			vkCmdBindShadingRateImageNV(drawCmdBuffers[i], shadingRateImage.view, VK_IMAGE_LAYOUT_SHADING_RATE_OPTIMAL_NV);
		};

		// Render the scene
		Pipelines& pipelines = enableShadingRate ? shadingRatePipelines : basePipelines;
		vkCmdBindPipeline(drawCmdBuffers[i], VK_PIPELINE_BIND_POINT_GRAPHICS, pipelines.opaque);
		scene.draw(drawCmdBuffers[i], vkglTF::RenderFlags::BindImages | vkglTF::RenderFlags::RenderOpaqueNodes, pipelineLayout);
		vkCmdBindPipeline(drawCmdBuffers[i], VK_PIPELINE_BIND_POINT_GRAPHICS, pipelines.masked);
		scene.draw(drawCmdBuffers[i], vkglTF::RenderFlags::BindImages | vkglTF::RenderFlags::RenderAlphaMaskedNodes, pipelineLayout);

		drawUI(drawCmdBuffers[i]);
		vkCmdEndRenderPass(drawCmdBuffers[i]);
		recordFeedbackReadback(drawCmdBuffers[i], swapChain.images[i]);
		VK_CHECK_RESULT(vkEndCommandBuffer(drawCmdBuffers[i]));
	}
}

void VulkanExample::loadAssets()
{
	vkglTF::descriptorBindingFlags = vkglTF::DescriptorBindingFlags::ImageBaseColor | vkglTF::DescriptorBindingFlags::ImageNormalMap;
	scene.loadFromFile(getAssetPath() + "models/sponza/sponza.gltf", vulkanDevice, queue, vkglTF::FileLoadingFlags::PreTransformVertices);
}

void VulkanExample::setupDescriptors()
{
	// Pool
	const std::vector<VkDescriptorPoolSize> poolSizes = {
		vks::initializers::descriptorPoolSize(VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, 1),
	};
	VkDescriptorPoolCreateInfo descriptorPoolInfo = vks::initializers::descriptorPoolCreateInfo(poolSizes, 1);
	VK_CHECK_RESULT(vkCreateDescriptorPool(device, &descriptorPoolInfo, nullptr, &descriptorPool));

	// Descriptor set layout
	const std::vector<VkDescriptorSetLayoutBinding> setLayoutBindings = {
		vks::initializers::descriptorSetLayoutBinding(VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, VK_SHADER_STAGE_VERTEX_BIT | VK_SHADER_STAGE_FRAGMENT_BIT, 0),
	};
	VkDescriptorSetLayoutCreateInfo descriptorLayout = vks::initializers::descriptorSetLayoutCreateInfo(setLayoutBindings);
	VK_CHECK_RESULT(vkCreateDescriptorSetLayout(device, &descriptorLayout, nullptr, &descriptorSetLayout));

	// Pipeline layout
	const std::vector<VkDescriptorSetLayout> setLayouts = {
		descriptorSetLayout,
		vkglTF::descriptorSetLayoutImage,
	};
	VkPipelineLayoutCreateInfo pPipelineLayoutCreateInfo = vks::initializers::pipelineLayoutCreateInfo(setLayouts.data(), 2);
	VK_CHECK_RESULT(vkCreatePipelineLayout(device, &pPipelineLayoutCreateInfo, nullptr, &pipelineLayout));

	// Descriptor set
	VkDescriptorSetAllocateInfo allocInfo = vks::initializers::descriptorSetAllocateInfo(descriptorPool, &descriptorSetLayout, 1);
	VK_CHECK_RESULT(vkAllocateDescriptorSets(device, &allocInfo, &descriptorSet));
	std::vector<VkWriteDescriptorSet> writeDescriptorSets = {
		vks::initializers::writeDescriptorSet(descriptorSet, VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER, 0, &shaderData.buffer.descriptor),
	};
	vkUpdateDescriptorSets(device, static_cast<uint32_t>(writeDescriptorSets.size()), writeDescriptorSets.data(), 0, nullptr);
}

void VulkanExample::createHostTransferBuffer(
	VkDeviceSize size,
	VkBufferUsageFlags usage,
	HostTransferBuffer& target)
{
	target.size = size;
	VkBufferCreateInfo bufferCI{};
	bufferCI.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO;
	bufferCI.size = size;
	bufferCI.usage = usage;
	bufferCI.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
	VK_CHECK_RESULT(vkCreateBuffer(device, &bufferCI, nullptr, &target.buffer));

	VkMemoryRequirements requirements{};
	vkGetBufferMemoryRequirements(device, target.buffer, &requirements);
	VkMemoryAllocateInfo memoryAI{};
	memoryAI.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO;
	memoryAI.allocationSize = requirements.size;
	memoryAI.memoryTypeIndex = vulkanDevice->getMemoryType(
		requirements.memoryTypeBits,
		VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
	VK_CHECK_RESULT(vkAllocateMemory(device, &memoryAI, nullptr, &target.memory));
	VK_CHECK_RESULT(vkBindBufferMemory(device, target.buffer, target.memory, 0));
	VK_CHECK_RESULT(vkMapMemory(device, target.memory, 0, size, 0, &target.mapped));
}

void VulkanExample::destroyHostTransferBuffer(HostTransferBuffer& target)
{
	if (target.mapped != nullptr) {
		vkUnmapMemory(device, target.memory);
	}
	if (target.buffer != VK_NULL_HANDLE) {
		vkDestroyBuffer(device, target.buffer, nullptr);
	}
	if (target.memory != VK_NULL_HANDLE) {
		vkFreeMemory(device, target.memory, nullptr);
	}
	target = {};
}

void VulkanExample::createFeedbackBuffers()
{
	if (!isSupportedFeedbackColorFormat(swapChain.colorFormat)) {
		throw std::runtime_error("HW2 feedback requires an RGBA8 or BGRA8 swapchain format");
	}

	switch (depthFormat) {
	case VK_FORMAT_D16_UNORM:
	case VK_FORMAT_D16_UNORM_S8_UINT:
		depthBytesPerPixel = 2;
		break;
	case VK_FORMAT_X8_D24_UNORM_PACK32:
	case VK_FORMAT_D24_UNORM_S8_UINT:
	case VK_FORMAT_D32_SFLOAT:
	case VK_FORMAT_D32_SFLOAT_S8_UINT:
		depthBytesPerPixel = 4;
		break;
	default:
		throw std::runtime_error("HW2 feedback does not support the selected depth format");
	}

	createHostTransferBuffer(
		static_cast<VkDeviceSize>(width) * height * 4,
		VK_BUFFER_USAGE_TRANSFER_DST_BIT,
		colorReadback);
	createHostTransferBuffer(
		static_cast<VkDeviceSize>(width) * height * depthBytesPerPixel,
		VK_BUFFER_USAGE_TRANSFER_DST_BIT,
		depthReadback);
	createHostTransferBuffer(
		static_cast<VkDeviceSize>(shadingRateExtent.width) * shadingRateExtent.height,
		VK_BUFFER_USAGE_TRANSFER_SRC_BIT,
		shadingRateUpload);
}

void VulkanExample::destroyFeedbackBuffers()
{
	destroyHostTransferBuffer(colorReadback);
	destroyHostTransferBuffer(depthReadback);
	destroyHostTransferBuffer(shadingRateUpload);
	previousRates.clear();
}

void VulkanExample::uploadShadingRateMap(const std::vector<uint8_t>& rates, VkImageLayout oldLayout)
{
	assert(rates.size() == shadingRateExtent.width * shadingRateExtent.height);
	assert(rates.size() <= shadingRateUpload.size);
	std::memcpy(shadingRateUpload.mapped, rates.data(), rates.size());

	VkCommandBuffer copyCmd = vulkanDevice->createCommandBuffer(VK_COMMAND_BUFFER_LEVEL_PRIMARY, true);
	VkImageSubresourceRange subresourceRange{};
	subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
	subresourceRange.levelCount = 1;
	subresourceRange.layerCount = 1;

	VkImageMemoryBarrier toTransfer{};
	toTransfer.sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;
	toTransfer.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
	toTransfer.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
	toTransfer.oldLayout = oldLayout;
	toTransfer.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
	toTransfer.srcAccessMask = oldLayout == VK_IMAGE_LAYOUT_UNDEFINED ? 0 : VK_ACCESS_SHADING_RATE_IMAGE_READ_BIT_NV;
	toTransfer.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
	toTransfer.image = shadingRateImage.image;
	toTransfer.subresourceRange = subresourceRange;
	const VkPipelineStageFlags sourceStage = oldLayout == VK_IMAGE_LAYOUT_UNDEFINED
		? VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT
		: VK_PIPELINE_STAGE_SHADING_RATE_IMAGE_BIT_NV;
	vkCmdPipelineBarrier(
		copyCmd,
		sourceStage,
		VK_PIPELINE_STAGE_TRANSFER_BIT,
		0,
		0, nullptr,
		0, nullptr,
		1, &toTransfer);

	VkBufferImageCopy copyRegion{};
	copyRegion.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
	copyRegion.imageSubresource.layerCount = 1;
	copyRegion.imageExtent = shadingRateExtent;
	vkCmdCopyBufferToImage(
		copyCmd,
		shadingRateUpload.buffer,
		shadingRateImage.image,
		VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
		1,
		&copyRegion);

	VkImageMemoryBarrier toShadingRate = toTransfer;
	toShadingRate.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
	toShadingRate.newLayout = VK_IMAGE_LAYOUT_SHADING_RATE_OPTIMAL_NV;
	toShadingRate.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
	toShadingRate.dstAccessMask = VK_ACCESS_SHADING_RATE_IMAGE_READ_BIT_NV;
	vkCmdPipelineBarrier(
		copyCmd,
		VK_PIPELINE_STAGE_TRANSFER_BIT,
		VK_PIPELINE_STAGE_SHADING_RATE_IMAGE_BIT_NV,
		0,
		0, nullptr,
		0, nullptr,
		1, &toShadingRate);
	vulkanDevice->flushCommandBuffer(copyCmd, queue, true);
}

// Record color/depth copies after the render pass and restore the color image
// to PRESENT before the semaphore consumed by vkQueuePresentKHR is signaled.
// This avoids accessing a swapchain image after it has been presented.
void VulkanExample::recordFeedbackReadback(VkCommandBuffer commandBuffer, VkImage colorImage)
{
	VkImageMemoryBarrier toTransfer[2]{};
	for (VkImageMemoryBarrier& barrier : toTransfer) {
		barrier.sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER;
		barrier.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
		barrier.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
		barrier.subresourceRange.levelCount = 1;
		barrier.subresourceRange.layerCount = 1;
	}
	toTransfer[0].srcAccessMask = VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
	toTransfer[0].dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
	toTransfer[0].oldLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
	toTransfer[0].newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
	toTransfer[0].image = colorImage;
	toTransfer[0].subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
	toTransfer[1].srcAccessMask = VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT;
	toTransfer[1].dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
	toTransfer[1].oldLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
	toTransfer[1].newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
	toTransfer[1].image = depthStencil.image;
	toTransfer[1].subresourceRange.aspectMask = VK_IMAGE_ASPECT_DEPTH_BIT;
	if (depthFormat == VK_FORMAT_D16_UNORM_S8_UINT ||
		depthFormat == VK_FORMAT_D24_UNORM_S8_UINT ||
		depthFormat == VK_FORMAT_D32_SFLOAT_S8_UINT) {
		toTransfer[1].subresourceRange.aspectMask |= VK_IMAGE_ASPECT_STENCIL_BIT;
	}
	vkCmdPipelineBarrier(
		commandBuffer,
		VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT | VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT,
		VK_PIPELINE_STAGE_TRANSFER_BIT,
		0,
		0, nullptr,
		0, nullptr,
		2, toTransfer);

	VkBufferImageCopy colorCopy{};
	colorCopy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
	colorCopy.imageSubresource.layerCount = 1;
	colorCopy.imageExtent = { width, height, 1 };
	vkCmdCopyImageToBuffer(
		commandBuffer,
		colorImage,
		VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
		colorReadback.buffer,
		1,
		&colorCopy);

	VkBufferImageCopy depthCopy{};
	depthCopy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_DEPTH_BIT;
	depthCopy.imageSubresource.layerCount = 1;
	depthCopy.imageExtent = { width, height, 1 };
	vkCmdCopyImageToBuffer(
		commandBuffer,
		depthStencil.image,
		VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
		depthReadback.buffer,
		1,
		&depthCopy);

	VkBufferMemoryBarrier hostBarriers[2]{};
	for (VkBufferMemoryBarrier& barrier : hostBarriers) {
		barrier.sType = VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER;
		barrier.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
		barrier.dstAccessMask = VK_ACCESS_HOST_READ_BIT;
		barrier.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
		barrier.dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED;
		barrier.offset = 0;
	}
	hostBarriers[0].buffer = colorReadback.buffer;
	hostBarriers[0].size = colorReadback.size;
	hostBarriers[1].buffer = depthReadback.buffer;
	hostBarriers[1].size = depthReadback.size;

	VkImageMemoryBarrier restore[2] = { toTransfer[0], toTransfer[1] };
	restore[0].srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
	restore[0].dstAccessMask = VK_ACCESS_MEMORY_READ_BIT;
	restore[0].oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
	restore[0].newLayout = VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
	restore[1].srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
	restore[1].dstAccessMask = VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_READ_BIT | VK_ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT;
	restore[1].oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
	restore[1].newLayout = VK_IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL;
	vkCmdPipelineBarrier(
		commandBuffer,
		VK_PIPELINE_STAGE_TRANSFER_BIT,
		VK_PIPELINE_STAGE_HOST_BIT | VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT |
			VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT | VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT,
		0,
		0, nullptr,
		2, hostBarriers,
		2, restore);
}

// renderFrame returns only after the recorded transfer above has completed.
// Decode those actual pixels and depth samples into the CPU feedback domain.
void VulkanExample::readCompletedFrame(
	std::vector<float>& luminance,
	std::vector<float>& depth)
{
	const size_t pixelCount = static_cast<size_t>(width) * height;
	luminance.resize(pixelCount);
	depth.resize(pixelCount);

	const uint8_t* color = static_cast<const uint8_t*>(colorReadback.mapped);
	const uint8_t* depthBytes = static_cast<const uint8_t*>(depthReadback.mapped);
	const bool bgra = swapChain.colorFormat == VK_FORMAT_B8G8R8A8_UNORM ||
		swapChain.colorFormat == VK_FORMAT_B8G8R8A8_SRGB;
	for (size_t pixel = 0; pixel < pixelCount; pixel++) {
		const uint8_t* rgba = color + pixel * 4;
		const float red = rgba[bgra ? 2 : 0] / 255.0f;
		const float green = rgba[1] / 255.0f;
		const float blue = rgba[bgra ? 0 : 2] / 255.0f;
		luminance[pixel] = 0.2126f * red + 0.7152f * green + 0.0722f * blue;

		if (depthFormat == VK_FORMAT_D32_SFLOAT || depthFormat == VK_FORMAT_D32_SFLOAT_S8_UINT) {
			std::memcpy(&depth[pixel], depthBytes + pixel * depthBytesPerPixel, sizeof(float));
		} else if (depthFormat == VK_FORMAT_X8_D24_UNORM_PACK32 || depthFormat == VK_FORMAT_D24_UNORM_S8_UINT) {
			uint32_t packed = 0;
			std::memcpy(&packed, depthBytes + pixel * depthBytesPerPixel, sizeof(packed));
			depth[pixel] = static_cast<float>(packed & 0x00ffffffu) / 16777215.0f;
		} else {
			uint16_t packed = 0;
			std::memcpy(&packed, depthBytes + pixel * depthBytesPerPixel, sizeof(packed));
			depth[pixel] = static_cast<float>(packed) / 65535.0f;
		}
		depth[pixel] = std::max(0.0f, std::min(1.0f, depth[pixel]));
	}
}

void VulkanExample::updateShadingRateFromCompletedFrame(const glm::mat4& currentViewProjection)
{
	std::vector<float> luminance;
	std::vector<float> depth;
	readCompletedFrame(luminance, depth);

	const size_t tileCount = static_cast<size_t>(shadingRateExtent.width) * shadingRateExtent.height;
	std::vector<float> maxLuminanceGradient(tileCount, 0.0f);
	std::vector<float> maxMotionPixels(tileCount, 0.0f);
	const uint32_t tileWidth = physicalDeviceShadingRateImagePropertiesNV.shadingRateTexelSize.width;
	const uint32_t tileHeight = physicalDeviceShadingRateImagePropertiesNV.shadingRateTexelSize.height;
	const glm::mat4 inverseCurrentViewProjection = glm::inverse(currentViewProjection);

	for (uint32_t y = 0; y < height; y++) {
		for (uint32_t x = 0; x < width; x++) {
			const size_t pixel = static_cast<size_t>(y) * width + x;
			const size_t left = static_cast<size_t>(y) * width + (x == 0 ? x : x - 1);
			const size_t right = static_cast<size_t>(y) * width + std::min(x + 1, width - 1);
			const size_t up = static_cast<size_t>(y == 0 ? y : y - 1) * width + x;
			const size_t down = static_cast<size_t>(std::min(y + 1, height - 1)) * width + x;
			const float horizontal = std::max(
				std::abs(luminance[pixel] - luminance[left]),
				std::abs(luminance[pixel] - luminance[right]));
			const float vertical = std::max(
				std::abs(luminance[pixel] - luminance[up]),
				std::abs(luminance[pixel] - luminance[down]));
			const uint32_t tileX = std::min(x / tileWidth, shadingRateExtent.width - 1);
			const uint32_t tileY = std::min(y / tileHeight, shadingRateExtent.height - 1);
			const size_t tile = static_cast<size_t>(tileY) * shadingRateExtent.width + tileX;
			maxLuminanceGradient[tile] = std::max(maxLuminanceGradient[tile], std::max(horizontal, vertical));

			if (hasPreviousViewProjection && depth[pixel] < 0.999999f) {
				const float ndcX = (2.0f * (static_cast<float>(x) + 0.5f) / width) - 1.0f;
				const float ndcY = (2.0f * (static_cast<float>(y) + 0.5f) / height) - 1.0f;
				glm::vec4 world = inverseCurrentViewProjection * glm::vec4(ndcX, ndcY, depth[pixel], 1.0f);
				if (std::abs(world.w) > 1e-6f) {
					world /= world.w;
					const glm::vec4 previousClip = previousViewProjection * world;
					if (std::abs(previousClip.w) > 1e-6f) {
						const glm::vec2 previousNdc = glm::vec2(previousClip) / previousClip.w;
						const float previousX = (previousNdc.x * 0.5f + 0.5f) * width - 0.5f;
						const float previousY = (previousNdc.y * 0.5f + 0.5f) * height - 0.5f;
						const float dx = static_cast<float>(x) - previousX;
						const float dy = static_cast<float>(y) - previousY;
						const float speed = std::sqrt(dx * dx + dy * dy);
						if (std::isfinite(speed)) {
							maxMotionPixels[tile] = std::max(maxMotionPixels[tile], speed);
						}
					}
				}
			}
		}
	}

	const std::vector<uint8_t> rates = buildContentMotionRateMap(
		maxLuminanceGradient,
		maxMotionPixels,
		previousRates);
	uploadShadingRateMap(rates, VK_IMAGE_LAYOUT_SHADING_RATE_OPTIMAL_NV);
	previousRates = rates;
	previousViewProjection = currentViewProjection;
	hasPreviousViewProjection = true;
}

// [POI]
void VulkanExample::prepareShadingRateImage()
{
	assert(std::string(kRequiredShadingRateExtension) == VK_NV_SHADING_RATE_IMAGE_EXTENSION_NAME);
	shadingRateExtent.width = static_cast<uint32_t>(std::ceil(
		width / static_cast<float>(physicalDeviceShadingRateImagePropertiesNV.shadingRateTexelSize.width)));
	shadingRateExtent.height = static_cast<uint32_t>(std::ceil(
		height / static_cast<float>(physicalDeviceShadingRateImagePropertiesNV.shadingRateTexelSize.height)));
	shadingRateExtent.depth = 1;

	VkImageCreateInfo imageCI{};
	imageCI.sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO;
	imageCI.imageType = VK_IMAGE_TYPE_2D;
	imageCI.format = VK_FORMAT_R8_UINT;
	imageCI.extent = shadingRateExtent;
	imageCI.mipLevels = 1;
	imageCI.arrayLayers = 1;
	imageCI.samples = VK_SAMPLE_COUNT_1_BIT;
	imageCI.tiling = VK_IMAGE_TILING_OPTIMAL;
	imageCI.initialLayout = VK_IMAGE_LAYOUT_UNDEFINED;
	imageCI.sharingMode = VK_SHARING_MODE_EXCLUSIVE;
	imageCI.usage = VK_IMAGE_USAGE_SHADING_RATE_IMAGE_BIT_NV | VK_IMAGE_USAGE_TRANSFER_DST_BIT;
	VK_CHECK_RESULT(vkCreateImage(device, &imageCI, nullptr, &shadingRateImage.image));

	VkMemoryRequirements requirements{};
	vkGetImageMemoryRequirements(device, shadingRateImage.image, &requirements);
	VkMemoryAllocateInfo memoryAI{};
	memoryAI.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO;
	memoryAI.allocationSize = requirements.size;
	memoryAI.memoryTypeIndex = vulkanDevice->getMemoryType(requirements.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
	VK_CHECK_RESULT(vkAllocateMemory(device, &memoryAI, nullptr, &shadingRateImage.memory));
	VK_CHECK_RESULT(vkBindImageMemory(device, shadingRateImage.image, shadingRateImage.memory, 0));

	VkImageViewCreateInfo imageViewCI{};
	imageViewCI.sType = VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO;
	imageViewCI.viewType = VK_IMAGE_VIEW_TYPE_2D;
	imageViewCI.image = shadingRateImage.image;
	imageViewCI.format = VK_FORMAT_R8_UINT;
	imageViewCI.subresourceRange.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
	imageViewCI.subresourceRange.levelCount = 1;
	imageViewCI.subresourceRange.layerCount = 1;
	VK_CHECK_RESULT(vkCreateImageView(device, &imageViewCI, nullptr, &shadingRateImage.view));

	createFeedbackBuffers();
	const size_t tileCount = static_cast<size_t>(shadingRateExtent.width) * shadingRateExtent.height;
	// The first frame is intentionally full-rate. Only a completed real frame
	// may choose a coarser rate for the following frame.
	previousRates.assign(tileCount, VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV);
	uploadShadingRateMap(previousRates, VK_IMAGE_LAYOUT_UNDEFINED);
	hasPreviousViewProjection = false;
}

void VulkanExample::preparePipelines()
{
	VkPipelineInputAssemblyStateCreateInfo inputAssemblyStateCI = vks::initializers::pipelineInputAssemblyStateCreateInfo(VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST, 0, VK_FALSE);
	VkPipelineRasterizationStateCreateInfo rasterizationStateCI = vks::initializers::pipelineRasterizationStateCreateInfo(VK_POLYGON_MODE_FILL, VK_CULL_MODE_BACK_BIT, VK_FRONT_FACE_COUNTER_CLOCKWISE, 0);
	VkPipelineColorBlendAttachmentState blendAttachmentStateCI = vks::initializers::pipelineColorBlendAttachmentState(0xf, VK_FALSE);
	VkPipelineColorBlendStateCreateInfo colorBlendStateCI = vks::initializers::pipelineColorBlendStateCreateInfo(1, &blendAttachmentStateCI);
	VkPipelineDepthStencilStateCreateInfo depthStencilStateCI = vks::initializers::pipelineDepthStencilStateCreateInfo(VK_TRUE, VK_TRUE, VK_COMPARE_OP_LESS_OR_EQUAL);
	VkPipelineViewportStateCreateInfo viewportStateCI = vks::initializers::pipelineViewportStateCreateInfo(1, 1, 0);
	VkPipelineMultisampleStateCreateInfo multisampleStateCI = vks::initializers::pipelineMultisampleStateCreateInfo(VK_SAMPLE_COUNT_1_BIT, 0);
	const std::vector<VkDynamicState> dynamicStateEnables = { VK_DYNAMIC_STATE_VIEWPORT, VK_DYNAMIC_STATE_SCISSOR };
	VkPipelineDynamicStateCreateInfo dynamicStateCI = vks::initializers::pipelineDynamicStateCreateInfo(dynamicStateEnables.data(), static_cast<uint32_t>(dynamicStateEnables.size()), 0);
	std::array<VkPipelineShaderStageCreateInfo, 2> shaderStages;

	VkGraphicsPipelineCreateInfo pipelineCI = vks::initializers::pipelineCreateInfo(pipelineLayout, renderPass, 0);
	pipelineCI.pInputAssemblyState = &inputAssemblyStateCI;
	pipelineCI.pRasterizationState = &rasterizationStateCI;
	pipelineCI.pColorBlendState = &colorBlendStateCI;
	pipelineCI.pMultisampleState = &multisampleStateCI;
	pipelineCI.pViewportState = &viewportStateCI;
	pipelineCI.pDepthStencilState = &depthStencilStateCI;
	pipelineCI.pDynamicState = &dynamicStateCI;
	pipelineCI.stageCount = static_cast<uint32_t>(shaderStages.size());
	pipelineCI.pStages = shaderStages.data();
	pipelineCI.pVertexInputState = vkglTF::Vertex::getPipelineVertexInputState({ vkglTF::VertexComponent::Position, vkglTF::VertexComponent::Normal, vkglTF::VertexComponent::UV, vkglTF::VertexComponent::Color, vkglTF::VertexComponent::Tangent });

    shaderStages[0] = loadShader(getHomeworkShadersPath() + "homework2/scene.vert.spv", VK_SHADER_STAGE_VERTEX_BIT);
	shaderStages[1] = loadShader(getHomeworkShadersPath() + "homework2/scene.frag.spv", VK_SHADER_STAGE_FRAGMENT_BIT);

	// Properties for alpha masked materials will be passed via specialization constants
	struct SpecializationData {
		VkBool32 alphaMask;
		float alphaMaskCutoff;
	} specializationData;
	specializationData.alphaMask = false;
	specializationData.alphaMaskCutoff = 0.5f;
	const std::vector<VkSpecializationMapEntry> specializationMapEntries = {
		vks::initializers::specializationMapEntry(0, offsetof(SpecializationData, alphaMask), sizeof(SpecializationData::alphaMask)),
		vks::initializers::specializationMapEntry(1, offsetof(SpecializationData, alphaMaskCutoff), sizeof(SpecializationData::alphaMaskCutoff)),
	};
	VkSpecializationInfo specializationInfo = vks::initializers::specializationInfo(specializationMapEntries, sizeof(specializationData), &specializationData);
	shaderStages[1].pSpecializationInfo = &specializationInfo;

	// Create pipeline without shading rate 
	VK_CHECK_RESULT(vkCreateGraphicsPipelines(device, pipelineCache, 1, &pipelineCI, nullptr, &basePipelines.opaque));
	specializationData.alphaMask = true;
	rasterizationStateCI.cullMode = VK_CULL_MODE_NONE;
	VK_CHECK_RESULT(vkCreateGraphicsPipelines(device, pipelineCache, 1, &pipelineCI, nullptr, &basePipelines.masked));
	rasterizationStateCI.cullMode = VK_CULL_MODE_BACK_BIT;
	specializationData.alphaMask = false;

	// Create pipeline with shading rate enabled
	// [POI] Possible per-Viewport shading rate palette entries
	const std::vector<VkShadingRatePaletteEntryNV> shadingRatePaletteEntries = {
		VK_SHADING_RATE_PALETTE_ENTRY_NO_INVOCATIONS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_16_INVOCATIONS_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_8_INVOCATIONS_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_4_INVOCATIONS_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_2_INVOCATIONS_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_PIXEL_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X1_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_1X2_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X2_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_4X2_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_2X4_PIXELS_NV,
		VK_SHADING_RATE_PALETTE_ENTRY_1_INVOCATION_PER_4X4_PIXELS_NV,
	};
	VkShadingRatePaletteNV shadingRatePalette{};
	shadingRatePalette.shadingRatePaletteEntryCount = static_cast<uint32_t>(shadingRatePaletteEntries.size());
	shadingRatePalette.pShadingRatePaletteEntries = shadingRatePaletteEntries.data();
	VkPipelineViewportShadingRateImageStateCreateInfoNV pipelineViewportShadingRateImageStateCI{};
	pipelineViewportShadingRateImageStateCI.sType = VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_SHADING_RATE_IMAGE_STATE_CREATE_INFO_NV;
	pipelineViewportShadingRateImageStateCI.shadingRateImageEnable = VK_TRUE;
	pipelineViewportShadingRateImageStateCI.viewportCount = 1;
	pipelineViewportShadingRateImageStateCI.pShadingRatePalettes = &shadingRatePalette;
	viewportStateCI.pNext = &pipelineViewportShadingRateImageStateCI;
	VK_CHECK_RESULT(vkCreateGraphicsPipelines(device, pipelineCache, 1, &pipelineCI, nullptr, &shadingRatePipelines.opaque));
	specializationData.alphaMask = true;
	rasterizationStateCI.cullMode = VK_CULL_MODE_NONE;
	VK_CHECK_RESULT(vkCreateGraphicsPipelines(device, pipelineCache, 1, &pipelineCI, nullptr, &shadingRatePipelines.masked));
}

void VulkanExample::prepareUniformBuffers()
{
	VK_CHECK_RESULT(vulkanDevice->createBuffer(
		VK_BUFFER_USAGE_UNIFORM_BUFFER_BIT,
		VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT,
		&shaderData.buffer,
		sizeof(shaderData.values)));
	VK_CHECK_RESULT(shaderData.buffer.map());
	updateUniformBuffers();
}

void VulkanExample::updateUniformBuffers()
{
	shaderData.values.projection = camera.matrices.perspective;
	shaderData.values.view = camera.matrices.view;
	shaderData.values.viewPos = camera.viewPos;
	shaderData.values.colorShadingRate = colorShadingRate;
	memcpy(shaderData.buffer.mapped, &shaderData.values, sizeof(shaderData.values));
}

void VulkanExample::prepare()
{
	VulkanExampleBase::prepare();
	loadAssets();
	
	// [POI]
	vkCmdBindShadingRateImageNV = reinterpret_cast<PFN_vkCmdBindShadingRateImageNV>(vkGetDeviceProcAddr(device, "vkCmdBindShadingRateImageNV"));
	physicalDeviceShadingRateImagePropertiesNV.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADING_RATE_IMAGE_PROPERTIES_NV;
	VkPhysicalDeviceProperties2 deviceProperties2{};
	deviceProperties2.sType = VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2;
	deviceProperties2.pNext = &physicalDeviceShadingRateImagePropertiesNV;
	vkGetPhysicalDeviceProperties2(physicalDevice, &deviceProperties2);

	prepareShadingRateImage();
	prepareUniformBuffers();
	setupDescriptors();
	preparePipelines();
	buildCommandBuffers();
	prepared = true;
}

void VulkanExample::render()
{
	// shaderData contains the transforms used by the command buffer about to be
	// submitted. renderFrame returns after submitFrame's queue wait, making both
	// color and depth safe to read as the preceding-frame feedback source.
	const glm::mat4 renderedViewProjection = shaderData.values.projection * shaderData.values.view;
	renderFrame();
	updateShadingRateFromCompletedFrame(renderedViewProjection);
	if (camera.updated) {
		updateUniformBuffers();
	}
}

void VulkanExample::OnUpdateUIOverlay(vks::UIOverlay* overlay)
{
	if (overlay->checkBox("Enable shading rate", &enableShadingRate)) {
		buildCommandBuffers();
	}
	if (overlay->checkBox("Color shading rates", &colorShadingRate)) {
		updateUniformBuffers();
	}
}

VULKAN_EXAMPLE_MAIN()
