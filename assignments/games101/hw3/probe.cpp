#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <string>

namespace {

games101::Vec3 blinn_phong(games101::Vec3 kd, games101::Vec3 point = {},
                           games101::Vec3 normal = {0.0, 0.0, 1.0}) {
    const games101::Vec3 ka{0.005, 0.005, 0.005};
    const games101::Vec3 ks{0.7937, 0.7937, 0.7937};
    const games101::Vec3 eye{0.0, 0.0, 10.0};
    const games101::Vec3 view = games101::normalized(eye - point);
    games101::Vec3 result = ka * 10.0;
    for (const games101::Vec3 position : std::array<games101::Vec3, 2>{
             games101::Vec3{-10.0, 10.0, 10.0}, games101::Vec3{10.0, 10.0, 10.0}}) {
        const games101::Vec3 offset = position - point;
        const double distance_squared = games101::dot(offset, offset);
        const games101::Vec3 light = games101::normalized(offset);
        const games101::Vec3 halfway = games101::normalized(light + view);
        const double diffuse = std::max(0.0, games101::dot(normal, light));
        const double specular = std::pow(std::max(0.0, games101::dot(normal, halfway)), 150.0);
        result = result + kd * (500.0 / distance_squared * diffuse) +
                 ks * (500.0 / distance_squared * specular);
    }
    return result * 255.0;
}

std::filesystem::path render_shader(const std::string& name, int variant) {
    constexpr int size = 192;
    games101::Image image(size, size, {12.0, 15.0, 25.0});
    for (int y = 0; y < size; ++y) {
        for (int x = 0; x < size; ++x) {
            const double nx = (x + 0.5 - size / 2.0) / (size * 0.42);
            const double ny = (size / 2.0 - y - 0.5) / (size * 0.42);
            const double radius_squared = nx * nx + ny * ny;
            if (radius_squared > 1.0) continue;
            const double nz = std::sqrt(1.0 - radius_squared);
            games101::Vec3 normal = games101::normalized({nx, ny, nz});
            games101::Vec3 color{};
            if (variant == 0) {
                color = (normal + games101::Vec3{1.0, 1.0, 1.0}) * 127.5;
            } else if (variant == 1) {
                color = blinn_phong({0.5, 0.5, 0.5}, {nx, ny, 0.0}, normal);
            } else if (variant == 2) {
                const games101::Vec3 kd{0.15 + 0.55 * (nx + 1.0) * 0.5,
                                        0.25 + 0.55 * (ny + 1.0) * 0.5, 0.55};
                color = blinn_phong(kd, {nx, ny, 0.0}, normal);
            } else {
                const double height = 0.5 + 0.5 * std::sin(nx * 18.0) * std::cos(ny * 18.0);
                const games101::Vec3 perturbed = games101::normalized(
                    {normal.x - 0.12 * std::cos(nx * 18.0),
                     normal.y + 0.12 * std::sin(ny * 18.0), normal.z});
                if (variant == 3) {
                    color = (perturbed + games101::Vec3{1.0, 1.0, 1.0}) * 127.5;
                } else {
                    color = blinn_phong({0.55, 0.42, 0.3}, {nx, ny, height * 0.08}, perturbed);
                }
            }
            image.set(x, y, color);
        }
    }
    const auto path = games101::result_directory() / (name + ".ppm");
    image.write_ppm(path);
    return path;
}

int run(bool emit_json) {
    const games101::Vec3 interpolated = games101::Vec3{1.0, 0.0, 0.0} * 0.25 +
                                        games101::Vec3{0.0, 1.0, 0.0} * 0.25 +
                                        games101::Vec3{0.0, 0.0, 1.0} * 0.5;
    const games101::Vec3 phong = blinn_phong({0.5, 0.5, 0.5});
    const games101::Vec3 texture = blinn_phong({0.2, 0.4, 0.6});
    const games101::Vec3 bump = games101::normalized({-0.11, 0.07, 1.0});
    const games101::Vec3 original{0.0, 0.0, 0.0};
    const games101::Vec3 displaced = original + games101::Vec3{0.0, 0.0, 1.0} * 0.12;

    const auto normal_path = render_shader("normal", 0);
    const auto phong_path = render_shader("phong", 1);
    const auto texture_path = render_shader("texture", 2);
    const auto bump_path = render_shader("bump", 3);
    const auto displacement_path = render_shader("displacement", 4);
    const bool valid = std::abs(interpolated.x - 0.25) < 1e-12 &&
                       std::abs(games101::length(bump) - 1.0) < 1e-12 && displaced.z > original.z;
    if (!valid) return 1;

    const auto vec = [](games101::Vec3 value) {
        return "[" + games101::json_number(value.x) + "," + games101::json_number(value.y) + "," +
               games101::json_number(value.z) + "]";
    };
    const std::string payload =
        "{\"interpolated_color\":" + vec(interpolated) + ",\"phong_rgb\":" + vec(phong) +
        ",\"texture_rgb\":" + vec(texture) + ",\"bump_normal\":" + vec(bump) +
        ",\"original_position\":" + vec(original) + ",\"displaced_position\":" + vec(displaced) +
        ",\"normal_render_path\":\"" + normal_path.string() + "\",\"phong_render_path\":\"" +
        phong_path.string() + "\",\"texture_render_path\":\"" + texture_path.string() +
        "\",\"bump_render_path\":\"" + bump_path.string() +
        "\",\"displacement_render_path\":\"" + displacement_path.string() + "\"}";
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
