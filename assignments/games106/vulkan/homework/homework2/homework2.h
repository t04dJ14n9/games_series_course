/*
* Vulkan Example - Variable rate shading
*
* Copyright (C) 2020 by Sascha Willems - www.saschawillems.de
*
* This code is licensed under the MIT license (MIT) (http://opensource.org/licenses/MIT)
*/

#include "vulkanexamplebase.h"
#include "VulkanglTFModel.h"

#define ENABLE_VALIDATION false

class VulkanExample : public VulkanExampleBase
{
public:
	vkglTF::Model scene;

	struct ShadingRateImage {
		VkImage image = VK_NULL_HANDLE;
		VkDeviceMemory memory = VK_NULL_HANDLE;
		VkImageView view = VK_NULL_HANDLE;
	} shadingRateImage;

	struct HostTransferBuffer {
		VkBuffer buffer = VK_NULL_HANDLE;
		VkDeviceMemory memory = VK_NULL_HANDLE;
		VkDeviceSize size = 0;
		void* mapped = nullptr;
	};

	HostTransferBuffer colorReadback;
	HostTransferBuffer depthReadback;
	HostTransferBuffer shadingRateUpload;
	VkExtent3D shadingRateExtent{};
	uint32_t depthBytesPerPixel = 0;
	std::vector<uint8_t> previousRates;
	glm::mat4 previousViewProjection = glm::mat4(1.0f);
	bool hasPreviousViewProjection = false;

	bool enableShadingRate = true;
	bool colorShadingRate = false;

	struct ShaderData {
		vks::Buffer buffer;
		struct Values {
			glm::mat4 projection;
			glm::mat4 view;
			glm::mat4 model = glm::mat4(1.0f);
			glm::vec4 lightPos = glm::vec4(0.0f, 2.5f, 0.0f, 1.0f);
			glm::vec4 viewPos;
			int32_t colorShadingRate;
		} values;
	} shaderData;

	struct Pipelines {
		VkPipeline opaque;
		VkPipeline masked;
	};

	Pipelines basePipelines;
	Pipelines shadingRatePipelines;

	VkPipelineLayout pipelineLayout;
	VkDescriptorSet descriptorSet;
	VkDescriptorSetLayout descriptorSetLayout;

	VkPhysicalDeviceShadingRateImagePropertiesNV physicalDeviceShadingRateImagePropertiesNV{};
	VkPhysicalDeviceShadingRateImageFeaturesNV enabledPhysicalDeviceShadingRateImageFeaturesNV{};
	PFN_vkCmdBindShadingRateImageNV vkCmdBindShadingRateImageNV;

	VulkanExample();
	~VulkanExample();
	virtual void getEnabledFeatures();
	void setupDepthStencil() override;
	void handleResize();
	void buildCommandBuffers();
	void loadglTFFile(std::string filename);
	void loadAssets();
	void createHostTransferBuffer(VkDeviceSize size, VkBufferUsageFlags usage, HostTransferBuffer& target);
	void destroyHostTransferBuffer(HostTransferBuffer& target);
	void createFeedbackBuffers();
	void destroyFeedbackBuffers();
	void recordFeedbackReadback(VkCommandBuffer commandBuffer, VkImage colorImage);
	void readCompletedFrame(std::vector<float>& luminance, std::vector<float>& depth);
	void uploadShadingRateMap(const std::vector<uint8_t>& rates, VkImageLayout oldLayout);
	void updateShadingRateFromCompletedFrame(const glm::mat4& currentViewProjection);
	void prepareShadingRateImage();
	void setupDescriptors();
	void preparePipelines();
	void prepareUniformBuffers();
	void updateUniformBuffers();
	void prepare();
	virtual void render();
	virtual void OnUpdateUIOverlay(vks::UIOverlay* overlay);
};
