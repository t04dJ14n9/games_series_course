#include "games101_support.hpp"

#include <array>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

namespace {

struct Vertex {
    games101::Vec2 position;
    double depth;
};

struct Triangle {
    std::array<Vertex, 3> vertices;
    games101::Vec3 color;
};

double edge(games101::Vec2 a, games101::Vec2 b, games101::Vec2 p) {
    return (p.x - a.x) * (b.y - a.y) - (p.y - a.y) * (b.x - a.x);
}

bool barycentric(const Triangle& triangle, games101::Vec2 point, std::array<double, 3>& weights) {
    const double area = edge(triangle.vertices[0].position, triangle.vertices[1].position,
                             triangle.vertices[2].position);
    if (std::abs(area) < 1e-12) return false;
    weights[0] = edge(triangle.vertices[1].position, triangle.vertices[2].position, point) / area;
    weights[1] = edge(triangle.vertices[2].position, triangle.vertices[0].position, point) / area;
    weights[2] = 1.0 - weights[0] - weights[1];
    return weights[0] >= -1e-12 && weights[1] >= -1e-12 && weights[2] >= -1e-12;
}

int run(bool emit_json) {
    constexpr int width = 256;
    constexpr int height = 256;
    constexpr int rate = 2;
    const Triangle back{{{{{28.0, 94.0}, 0.72}, {{230.0, 105.0}, 0.72}, {{142.0, 236.0}, 0.72}}},
                        {0.0, 70.0, 255.0}};
    const Triangle front{{{{{38.0, 34.0}, 0.22}, {{224.0, 55.0}, 0.22}, {{104.0, 224.0}, 0.22}}},
                         {255.0, 0.0, 0.0}};
    const std::array<Triangle, 2> triangles{{back, front}};

    games101::Image image(width, height, {8.0, 10.0, 18.0});
    int covered_pixels = 0;
    int finite_depth_pixels = 0;
    int fractional_edge_pixels = 0;
    games101::Vec3 center_color{};
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            games101::Vec3 accumulated{};
            int covered_samples = 0;
            for (int sy = 0; sy < rate; ++sy) {
                for (int sx = 0; sx < rate; ++sx) {
                    const games101::Vec2 sample{x + (sx + 0.5) / rate, y + (sy + 0.5) / rate};
                    double nearest = std::numeric_limits<double>::infinity();
                    games101::Vec3 sample_color{};
                    for (const Triangle& triangle : triangles) {
                        std::array<double, 3> weights{};
                        if (!barycentric(triangle, sample, weights)) continue;
                        const double depth = weights[0] * triangle.vertices[0].depth +
                                             weights[1] * triangle.vertices[1].depth +
                                             weights[2] * triangle.vertices[2].depth;
                        if (depth < nearest) {
                            nearest = depth;
                            sample_color = triangle.color;
                        }
                    }
                    if (std::isfinite(nearest)) {
                        accumulated = accumulated + sample_color;
                        ++covered_samples;
                    } else {
                        accumulated = accumulated + games101::Vec3{8.0, 10.0, 18.0};
                    }
                }
            }
            const games101::Vec3 resolved = accumulated / static_cast<double>(rate * rate);
            image.set(x, y, resolved);
            if (covered_samples > 0) {
                ++covered_pixels;
                ++finite_depth_pixels;
            }
            if (covered_samples > 0 && covered_samples < rate * rate) ++fractional_edge_pixels;
            if (x == 128 && y == 128) center_color = resolved;
        }
    }

    std::array<double, 3> weights{};
    const std::array<bool, 3> inside_cases{{
        barycentric(front, {120.0, 120.0}, weights),
        barycentric(front, front.vertices[0].position, weights),
        barycentric(front, {250.0, 10.0}, weights),
    }};
    const auto render_path = games101::result_directory() / "supersampled_depth.ppm";
    image.write_ppm(render_path);
    const bool valid = inside_cases == std::array<bool, 3>{true, true, false} && covered_pixels > 1000 &&
                       finite_depth_pixels == covered_pixels && fractional_edge_pixels > 0 &&
                       center_color.x == 255.0 && center_color.y == 0.0 && center_color.z == 0.0;
    if (!valid) return 1;

    const std::string payload =
        "{\"inside_cases\":[true,true,false],\"front_overlap_rgb\":[" +
        games101::json_number(center_color.x) + "," + games101::json_number(center_color.y) + "," +
        games101::json_number(center_color.z) + "],\"covered_pixels\":" + std::to_string(covered_pixels) +
        ",\"finite_depth_pixels\":" + std::to_string(finite_depth_pixels) +
        ",\"fractional_edge_pixels\":" + std::to_string(fractional_edge_pixels) +
        ",\"supersampling_rate\":2,\"render_path\":\"" + render_path.string() + "\"}";
    games101::write_text(games101::result_directory() / "metrics.json", payload + "\n");
    if (emit_json) std::cout << payload << '\n';
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    const bool self_test = argc > 1 && std::string(argv[1]) == "--self-test";
    const bool probe = argc > 1 && std::string(argv[1]) == "--probe";
    if (self_test) return run(false);
    return run(probe);
}
