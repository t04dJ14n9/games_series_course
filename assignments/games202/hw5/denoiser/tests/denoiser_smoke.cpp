#include <cmath>
#include <iostream>
#include <vector>

#include "denoiser.h"

namespace {

FrameInfo MakeFrame(int width, int height, float noiseSign) {
    Buffer2D<Float3> beauty = CreateBuffer2D<Float3>(width, height);
    Buffer2D<float> depth = CreateBuffer2D<float>(width, height);
    Buffer2D<Float3> normal = CreateBuffer2D<Float3>(width, height);
    Buffer2D<Float3> position = CreateBuffer2D<Float3>(width, height);
    Buffer2D<float> id = CreateBuffer2D<float>(width, height);
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            const Float3 reference = x < width / 2 ? Float3(0.15f, 0.25f, 0.45f)
                                                    : Float3(0.85f, 0.65f, 0.25f);
            const float noise = noiseSign * 0.08f * (((x * 17 + y * 11) % 5) - 2);
            beauty(x, y) = reference + Float3(noise, -0.5f * noise, 0.25f * noise);
            const float surfaceDepth = x < width / 2 ? 1.0f : 2.0f;
            depth(x, y) = surfaceDepth;
            normal(x, y) = Float3(0.0f, 0.0f, 1.0f);
            position(x, y) = Float3(
                2.0f * x / static_cast<float>(width - 1) - 1.0f,
                2.0f * y / static_cast<float>(height - 1) - 1.0f,
                surfaceDepth);
            id(x, y) = 0.0f;
        }
    }
    // Object-to-world, world-to-camera, and world-to-screen are identity for
    // this deterministic reprojection fixture.
    std::vector<Matrix4x4> matrices(3);
    return {beauty, depth, normal, position, id, matrices};
}

bool IsFinite(const Buffer2D<Float3> &image) {
    for (int y = 0; y < image.m_height; ++y)
        for (int x = 0; x < image.m_width; ++x) {
            const Float3 value = image(x, y);
            if (!std::isfinite(value.x) || !std::isfinite(value.y) || !std::isfinite(value.z))
                return false;
        }
    return true;
}

float Error(const Buffer2D<Float3> &image) {
    float error = 0.0f;
    for (int y = 0; y < image.m_height; ++y)
        for (int x = 0; x < image.m_width; ++x) {
            const Float3 reference = x < image.m_width / 2 ? Float3(0.15f, 0.25f, 0.45f)
                                                           : Float3(0.85f, 0.65f, 0.25f);
            error += SqrDistance(image(x, y), reference);
        }
    return error / (image.m_width * image.m_height);
}

} // namespace

int main() {
    FrameInfo first = MakeFrame(24, 16, 1.0f);
    FrameInfo second = MakeFrame(24, 16, -1.0f);
    Denoiser denoiser;
    const float noisyError = Error(first.m_beauty);
    Buffer2D<Float3> firstResult = denoiser.ProcessFrame(first);
    const float firstError = Error(firstResult);
    Buffer2D<Float3> secondResult = denoiser.ProcessFrame(second);
    if (!IsFinite(firstResult) || !IsFinite(secondResult)) {
        std::cerr << "non-finite denoiser output" << std::endl;
        return 1;
    }
    const float secondError = Error(secondResult);
    if (!(firstError < noisyError && secondError < noisyError)) {
        std::cerr << "spatiotemporal denoiser did not reduce fixture error: noisy="
                  << noisyError << ", first=" << firstError << ", second=" << secondError
                  << std::endl;
        return 2;
    }
    for (int y = 0; y < denoiser.m_valid.m_height; ++y)
        for (int x = 0; x < denoiser.m_valid.m_width; ++x)
            if (!denoiser.m_valid(x, y)) {
                std::cerr << "identity reprojection rejected a valid pixel" << std::endl;
                return 3;
            }
    std::cout << "synthetic spatial/reprojection/temporal smoke passed" << std::endl;
    return 0;
}
