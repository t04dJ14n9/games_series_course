#include <fstream>
#include <iostream>
#include <string>

#include "denoiser.h"
#include "util/image.h"
#include "util/mathutil.h"

std::vector<Matrix4x4> ReadMatrix(const std::string &filename) {
    std::ifstream is;
    is.open(filename, std::ios::binary);
    CHECK(is.is_open());
    int shapeNum;
    is.read(reinterpret_cast<char *>(&shapeNum), sizeof(int));
    std::vector<Matrix4x4> matrix(shapeNum + 2);
    for (int i = 0; i < shapeNum + 2; i++) {
        is.read(reinterpret_cast<char *>(&matrix[i]), sizeof(Matrix4x4));
    }
    is.close();
    return matrix;
}

FrameInfo LoadFrameInfo(const filesystem::path &inputDir, const int &idx) {
    Buffer2D<Float3> beauty =
        ReadFloat3Image((inputDir / ("beauty_" + std::to_string(idx) + ".exr")).str());
    Buffer2D<Float3> normal =
        ReadFloat3Image((inputDir / ("normal_" + std::to_string(idx) + ".exr")).str());
    Buffer2D<Float3> position =
        ReadFloat3Image((inputDir / ("position_" + std::to_string(idx) + ".exr")).str());
    Buffer2D<float> depth =
        ReadFloatImage((inputDir / ("depth_" + std::to_string(idx) + ".exr")).str());
    Buffer2D<float> id =
        ReadFloatImage((inputDir / ("ID_" + std::to_string(idx) + ".exr")).str());
    std::vector<Matrix4x4> matrix =
        ReadMatrix((inputDir / ("matrix_" + std::to_string(idx) + ".mat")).str());

    FrameInfo frameInfo = {beauty, depth, normal, position, id, matrix};
    return frameInfo;
}

void Denoise(const filesystem::path &inputDir, const filesystem::path &outputDir,
             const int &frameNum) {
    Denoiser denoiser;
    for (int i = 0; i < frameNum; i++) {
        std::cout << "Frame: " << i << std::endl;
        FrameInfo frameInfo = LoadFrameInfo(inputDir, i);
        Buffer2D<Float3> image = denoiser.ProcessFrame(frameInfo);
        std::string filename =
            (outputDir / ("result_" + std::to_string(i) + ".exr")).str();
        WriteFloat3Image(image, filename);
    }
}

int main(int argc, char **argv) {
    if (argc != 1 && argc != 3 && argc != 4) {
        std::cerr << "Usage: " << argv[0]
                  << " [input-directory output-directory [frame-count]]\n";
        return 2;
    }

    if (argc == 1) {
        Denoise(filesystem::path("examples/box/input"),
                filesystem::path("examples/box/output"), 20);
        return 0;
    }

    filesystem::path inputDir(argv[1]);
    filesystem::path outputDir(argv[2]);
    int frameNum = argc == 4 ? std::stoi(argv[3]) : 20;
    if (frameNum <= 0) {
        std::cerr << "frame-count must be positive\n";
        return 2;
    }

    Denoise(inputDir, outputDir, frameNum);
    return 0;
}
