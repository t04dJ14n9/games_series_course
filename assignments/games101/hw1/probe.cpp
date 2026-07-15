#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <string>

namespace {

using Vec4 = std::array<double, 4>;
using Mat4 = std::array<std::array<double, 4>, 4>;

Vec4 multiply(const Mat4& matrix, const Vec4& vector) {
    Vec4 result{};
    for (int row = 0; row < 4; ++row) {
        for (int column = 0; column < 4; ++column) result[row] += matrix[row][column] * vector[column];
    }
    return result;
}

Mat4 axis_angle(games101::Vec3 raw_axis, double angle) {
    const games101::Vec3 axis = games101::normalized(raw_axis);
    const double c = std::cos(angle);
    const double s = std::sin(angle);
    const double one_c = 1.0 - c;
    return {{{c + axis.x * axis.x * one_c, axis.x * axis.y * one_c - axis.z * s,
              axis.x * axis.z * one_c + axis.y * s, 0.0},
             {axis.y * axis.x * one_c + axis.z * s, c + axis.y * axis.y * one_c,
              axis.y * axis.z * one_c - axis.x * s, 0.0},
             {axis.z * axis.x * one_c - axis.y * s, axis.z * axis.y * one_c + axis.x * s,
              c + axis.z * axis.z * one_c, 0.0},
             {0.0, 0.0, 0.0, 1.0}}};
}

Mat4 perspective(double fov_degrees, double aspect, double near_plane, double far_plane) {
    const double cotangent = 1.0 / std::tan(fov_degrees * std::acos(-1.0) / 360.0);
    Mat4 result{};
    result[0][0] = cotangent / aspect;
    result[1][1] = cotangent;
    result[2][2] = (far_plane + near_plane) / (near_plane - far_plane);
    result[2][3] = 2.0 * far_plane * near_plane / (near_plane - far_plane);
    result[3][2] = -1.0;
    return result;
}

double edge(games101::Vec2 a, games101::Vec2 b, games101::Vec2 p) {
    return (p.x - a.x) * (b.y - a.y) - (p.y - a.y) * (b.x - a.x);
}

int run(bool emit_json) {
    const double pi = std::acos(-1.0);
    const Vec4 rotated_z = multiply(axis_angle({0.0, 0.0, 1.0}, pi / 2.0), {1.0, 0.0, 0.0, 1.0});
    const Vec4 rotated_axis = multiply(axis_angle({1.0, 1.0, 0.0}, pi), {1.0, 0.0, 0.0, 1.0});
    const Mat4 projection = perspective(45.0, 1.0, 0.1, 50.0);
    const auto project_z = [&](double camera_z) {
        const Vec4 clip = multiply(projection, {0.0, 0.0, camera_z, 1.0});
        return clip[2] / clip[3];
    };

    games101::Image image(256, 256, {10.0, 14.0, 24.0});
    const std::array<games101::Vec2, 3> triangle{{{128.0, 28.0}, {32.0, 218.0}, {224.0, 218.0}}};
    const double area = edge(triangle[0], triangle[1], triangle[2]);
    int non_black = 0;
    for (int y = 0; y < image.height(); ++y) {
        for (int x = 0; x < image.width(); ++x) {
            const games101::Vec2 point{x + 0.5, y + 0.5};
            const double a = edge(triangle[1], triangle[2], point) / area;
            const double b = edge(triangle[2], triangle[0], point) / area;
            const double c = 1.0 - a - b;
            if (a >= 0.0 && b >= 0.0 && c >= 0.0) {
                image.set(x, y, {255.0 * a, 255.0 * b, 255.0 * c});
                ++non_black;
            }
        }
    }
    const auto render_path = games101::result_directory() / "rotated_triangle.ppm";
    image.write_ppm(render_path);

    const bool valid = std::abs(rotated_z[0]) < 1e-12 && std::abs(rotated_z[1] - 1.0) < 1e-12 &&
                       std::abs(rotated_axis[0]) < 1e-12 && std::abs(rotated_axis[1] - 1.0) < 1e-12 &&
                       std::abs(project_z(-0.1) + 1.0) < 1e-10 && std::abs(project_z(-50.0) - 1.0) < 1e-10;
    if (!valid || non_black <= 100) return 1;

    const std::string payload =
        "{\"z_rotation_90_of_x\":[" + games101::json_number(rotated_z[0]) + "," +
        games101::json_number(rotated_z[1]) + "," + games101::json_number(rotated_z[2]) +
        ",1],\"axis_1_1_0_rotation_180_of_x\":[" + games101::json_number(rotated_axis[0]) +
        "," + games101::json_number(rotated_axis[1]) + "," + games101::json_number(rotated_axis[2]) +
        ",1],\"near_plane_ndc_z\":" + games101::json_number(project_z(-0.1)) +
        ",\"far_plane_ndc_z\":" + games101::json_number(project_z(-50.0)) +
        ",\"non_black_pixels\":" + std::to_string(non_black) + ",\"render_path\":\"" +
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
