#include "denoiser.h"

#include <algorithm>
#include <cmath>

Denoiser::Denoiser() : m_useTemportal(false) {}

void Denoiser::Reprojection(const FrameInfo &frameInfo) {
    int height = m_accColor.m_height;
    int width = m_accColor.m_width;
    Matrix4x4 preWorldToScreen =
        m_preFrameInfo.m_matrix[m_preFrameInfo.m_matrix.size() - 1];
    Matrix4x4 preWorldToCamera =
        m_preFrameInfo.m_matrix[m_preFrameInfo.m_matrix.size() - 2];
#pragma omp parallel for
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < width; x++) {
            m_valid(x, y) = false;
            m_misc(x, y) = Float3(0.f);
            const int objectId = static_cast<int>(std::round(frameInfo.m_id(x, y)));
            const int currentObjectCount = static_cast<int>(frameInfo.m_matrix.size()) - 2;
            const int previousObjectCount = static_cast<int>(m_preFrameInfo.m_matrix.size()) - 2;
            if (objectId < 0 || objectId >= currentObjectCount || objectId >= previousObjectCount)
                continue;

            const Matrix4x4 currentWorldToLocal = Inverse(frameInfo.m_matrix[objectId]);
            const Matrix4x4 previousLocalToWorld = m_preFrameInfo.m_matrix[objectId];
            const Float3 localPosition =
                currentWorldToLocal(frameInfo.m_position(x, y), Float3::Point);
            const Float3 previousWorldPosition =
                previousLocalToWorld(localPosition, Float3::Point);
            const Float3 previousScreenPosition =
                preWorldToScreen(previousWorldPosition, Float3::Point);
            const int previousX = static_cast<int>(
                std::round((previousScreenPosition.x * 0.5f + 0.5f) * (width - 1)));
            const int previousY = static_cast<int>(
                std::round((previousScreenPosition.y * 0.5f + 0.5f) * (height - 1)));
            if (previousX < 0 || previousX >= width || previousY < 0 || previousY >= height)
                continue;
            if (static_cast<int>(std::round(m_preFrameInfo.m_id(previousX, previousY))) != objectId)
                continue;

            const Float3 localNormal =
                currentWorldToLocal(frameInfo.m_normal(x, y), Float3::Vector);
            const Float3 previousWorldNormal =
                Normalize(previousLocalToWorld(localNormal, Float3::Vector));
            const Float3 storedPreviousNormal =
                Normalize(m_preFrameInfo.m_normal(previousX, previousY));
            if (Dot(previousWorldNormal, storedPreviousNormal) < 0.9f)
                continue;
            const float previousCameraDepth =
                std::fabs(preWorldToCamera(previousWorldPosition, Float3::Point).z);
            const float storedDepth = std::fabs(m_preFrameInfo.m_depth(previousX, previousY));
            const float depthTolerance = 0.02f * std::max(1.0f, storedDepth);
            if (std::fabs(previousCameraDepth - storedDepth) > depthTolerance)
                continue;

            m_valid(x, y) = true;
            m_misc(x, y) = m_accColor(previousX, previousY);
        }
    }
    std::swap(m_misc, m_accColor);
}

void Denoiser::TemporalAccumulation(const Buffer2D<Float3> &curFilteredColor) {
    int height = m_accColor.m_height;
    int width = m_accColor.m_width;
    int kernelRadius = 3;
#pragma omp parallel for
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < width; x++) {
            if (!m_valid(x, y)) {
                m_misc(x, y) = curFilteredColor(x, y);
                continue;
            }
            Float3 mean(0.0f);
            Float3 squareMean(0.0f);
            int sampleCount = 0;
            for (int dy = -kernelRadius; dy <= kernelRadius; ++dy) {
                for (int dx = -kernelRadius; dx <= kernelRadius; ++dx) {
                    const int sampleX = std::min(std::max(x + dx, 0), width - 1);
                    const int sampleY = std::min(std::max(y + dy, 0), height - 1);
                    const Float3 sample = curFilteredColor(sampleX, sampleY);
                    mean += sample;
                    squareMean += sample * sample;
                    ++sampleCount;
                }
            }
            mean /= static_cast<float>(sampleCount);
            squareMean /= static_cast<float>(sampleCount);
            const Float3 sigma = SafeSqrt(Max(squareMean - mean * mean, Float3(0.0f)));
            const Float3 lower = mean - sigma * m_colorBoxK;
            const Float3 upper = mean + sigma * m_colorBoxK;
            const Float3 clampedHistory = Clamp(m_accColor(x, y), lower, upper);
            m_misc(x, y) = Lerp(clampedHistory, curFilteredColor(x, y), m_alpha);
        }
    }
    std::swap(m_misc, m_accColor);
}

Buffer2D<Float3> Denoiser::Filter(const FrameInfo &frameInfo) {
    int height = frameInfo.m_beauty.m_height;
    int width = frameInfo.m_beauty.m_width;
    Buffer2D<Float3> filteredImage = CreateBuffer2D<Float3>(width, height);
    int kernelRadius = 16;
#pragma omp parallel for
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < width; x++) {
            const Float3 centerColor = frameInfo.m_beauty(x, y);
            const Float3 centerNormal = Normalize(frameInfo.m_normal(x, y));
            const Float3 centerPosition = frameInfo.m_position(x, y);
            Float3 weightedColor(0.0f);
            float weightSum = 0.0f;
            for (int dy = -kernelRadius; dy <= kernelRadius; ++dy) {
                for (int dx = -kernelRadius; dx <= kernelRadius; ++dx) {
                    const int sampleX = x + dx;
                    const int sampleY = y + dy;
                    if (sampleX < 0 || sampleX >= width || sampleY < 0 || sampleY >= height)
                        continue;
                    const Float3 sampleColor = frameInfo.m_beauty(sampleX, sampleY);
                    const Float3 sampleNormal = Normalize(frameInfo.m_normal(sampleX, sampleY));
                    const Float3 samplePosition = frameInfo.m_position(sampleX, sampleY);
                    const float coordinateTerm =
                        static_cast<float>(dx * dx + dy * dy) / Sqr(m_sigmaCoord);
                    const float colorTerm = SqrDistance(centerColor, sampleColor) / Sqr(m_sigmaColor);
                    const float normalTerm =
                        Sqr(SafeAcos(std::min(std::max(Dot(centerNormal, sampleNormal), -1.0f), 1.0f)))
                        / Sqr(m_sigmaNormal);
                    const float planeDistance =
                        std::fabs(Dot(centerNormal, samplePosition - centerPosition));
                    const float planeTerm = Sqr(planeDistance) / Sqr(m_sigmaPlane);
                    const float weight =
                        std::exp(-0.5f * (coordinateTerm + colorTerm + normalTerm + planeTerm));
                    weightedColor += sampleColor * weight;
                    weightSum += weight;
                }
            }
            filteredImage(x, y) =
                weightSum > 0.0f ? weightedColor / weightSum : centerColor;
        }
    }
    return filteredImage;
}

void Denoiser::Init(const FrameInfo &frameInfo, const Buffer2D<Float3> &filteredColor) {
    m_accColor.Copy(filteredColor);
    int height = m_accColor.m_height;
    int width = m_accColor.m_width;
    m_misc = CreateBuffer2D<Float3>(width, height);
    m_valid = CreateBuffer2D<bool>(width, height);
}

void Denoiser::Maintain(const FrameInfo &frameInfo) { m_preFrameInfo = frameInfo; }

Buffer2D<Float3> Denoiser::ProcessFrame(const FrameInfo &frameInfo) {
    // Filter current frame
    Buffer2D<Float3> filteredColor;
    filteredColor = Filter(frameInfo);

    // Reproject previous frame color to current
    if (m_useTemportal) {
        Reprojection(frameInfo);
        TemporalAccumulation(filteredColor);
    } else {
        Init(frameInfo, filteredColor);
    }

    // Maintain
    Maintain(frameInfo);
    if (!m_useTemportal) {
        m_useTemportal = true;
    }
    return m_accColor;
}
