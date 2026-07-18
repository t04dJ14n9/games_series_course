#include "games101_support.hpp"

#include <cmath>
#include <iostream>
#include <limits>
#include <string>

namespace {

struct Hit {
    bool found = false;
    double t = std::numeric_limits<double>::infinity();
    double u = 0.0;
    double v = 0.0;
};

Hit intersect_triangle(games101::Vec3 origin, games101::Vec3 direction, games101::Vec3 v0,
                       games101::Vec3 v1, games101::Vec3 v2) {
    const games101::Vec3 edge1 = v1 - v0;
    const games101::Vec3 edge2 = v2 - v0;
    const games101::Vec3 p = games101::cross(direction, edge2);
    const double determinant = games101::dot(edge1, p);
    if (std::abs(determinant) < 1e-10) return {};
    const double inverse = 1.0 / determinant;
    const games101::Vec3 offset = origin - v0;
    const double u = games101::dot(offset, p) * inverse;
    if (u < 0.0 || u > 1.0) return {};
    const games101::Vec3 q = games101::cross(offset, edge1);
    const double v = games101::dot(direction, q) * inverse;
    if (v < 0.0 || u + v > 1.0) return {};
    const double t = games101::dot(edge2, q) * inverse;
    if (t <= 1e-8) return {};
    return {true, t, u, v};
}

bool intersect_sphere(games101::Vec3 origin, games101::Vec3 direction, games101::Vec3 center,
                      double radius, double& t) {
    const games101::Vec3 oc = origin - center;
    const double b = games101::dot(oc, direction);
    const double c = games101::dot(oc, oc) - radius * radius;
    const double discriminant = b * b - c;
    if (discriminant < 0.0) return false;
    const double root = std::sqrt(discriminant);
    t = -b - root;
    if (t <= 1e-6) t = -b + root;
    return t > 1e-6;
}

int run(bool emit_json) {
    const games101::Vec3 center_ray = games101::normalized({0.0, 0.0, -1.0});
    const games101::Vec3 v0{-1.0, -1.0, -5.0};
    const games101::Vec3 v1{1.0, -1.0, -5.0};
    const games101::Vec3 v2{0.0, 1.0, -5.0};
    const Hit triangle = intersect_triangle({}, center_ray, v0, v1, v2);
    const Hit parallel = intersect_triangle({}, {1.0, 0.0, 0.0}, v0, v1, v2);
    const Hit behind = intersect_triangle({}, {0.0, 0.0, 1.0}, v0, v1, v2);

    constexpr int width = 256;
    constexpr int height = 256;
    games101::Image image(width, height, {18.0, 26.0, 45.0});
    const double scale = std::tan(45.0 * std::acos(-1.0) / 360.0);
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            const double px = (2.0 * (x + 0.5) / width - 1.0) * scale;
            const double py = (1.0 - 2.0 * (y + 0.5) / height) * scale;
            const games101::Vec3 direction = games101::normalized({px, py, -1.0});
            double sphere_t = 0.0;
            if (intersect_sphere({}, direction, {0.45, 0.0, -4.2}, 0.85, sphere_t)) {
                const games101::Vec3 point = direction * sphere_t;
                const games101::Vec3 normal = games101::normalized(point - games101::Vec3{0.45, 0.0, -4.2});
                const games101::Vec3 light = games101::normalized(games101::Vec3{-1.0, 1.0, 0.5});
                const double diffuse = std::max(0.0, games101::dot(normal, light));
                image.set(x, y, {45.0 + 190.0 * diffuse, 35.0 + 95.0 * diffuse, 30.0 + 55.0 * diffuse});
            } else {
                const Hit hit = intersect_triangle({}, direction, {-2.4, -1.2, -6.0},
                                                   {2.4, -1.2, -6.0}, {-0.7, 2.1, -6.0});
                if (hit.found) image.set(x, y, {35.0, 125.0 + 90.0 * hit.u, 190.0 + 55.0 * hit.v});
            }
        }
    }
    const auto render_path = games101::result_directory() / "primary_rays.ppm";
    image.write_ppm(render_path);
    if (!triangle.found || std::abs(triangle.t - 5.0) > 1e-12 || parallel.found || behind.found) return 1;

    const std::string payload =
        "{\"center_ray_direction\":[0,0,-1],\"triangle_hit\":true,\"triangle_t\":" +
        games101::json_number(triangle.t) + ",\"triangle_barycentric\":[" +
        games101::json_number(1.0 - triangle.u - triangle.v) + "," + games101::json_number(triangle.u) +
        "," + games101::json_number(triangle.v) +
        "],\"parallel_ray_hit\":false,\"behind_ray_hit\":false,\"render_path\":\"" +
        render_path.string() + "\"}";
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
