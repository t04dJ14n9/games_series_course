//
// Created by goksu on 2/25/20.
//
#include "Scene.hpp"
#include <string>
#include <utility>

#pragma once
struct hit_payload
{
    float tNear;
    uint32_t index;
    Vector2f uv;
    Object* hit_obj;
};

class Renderer
{
public:
    Renderer(int samples_per_pixel = 16, std::string output_path = "binary.ppm")
        : samples_per_pixel_(samples_per_pixel), output_path_(std::move(output_path))
    {
    }
    void Render(const Scene& scene);

private:
    int samples_per_pixel_;
    std::string output_path_;
};
