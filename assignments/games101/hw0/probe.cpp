#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <string>

namespace {

using Matrix3 = std::array<std::array<double, 3>, 3>;
using Vector3 = std::array<double, 3>;

Vector3 multiply(const Matrix3& matrix, const Vector3& vector) {
    Vector3 result{};
    for (std::size_t row = 0; row < 3; ++row) {
        for (std::size_t column = 0; column < 3; ++column) {
            result[row] += matrix[row][column] * vector[column];
        }
    }
    return result;
}

int run(bool emit_json) {
    const double angle = std::acos(-1.0) / 4.0;
    const Matrix3 transform{{
        {std::cos(angle), -std::sin(angle), 1.0},
        {std::sin(angle), std::cos(angle), 2.0},
        {0.0, 0.0, 1.0},
    }};
    const Vector3 transformed = multiply(transform, {2.0, 1.0, 1.0});
    const bool valid = std::abs(transformed[0] - (1.0 + std::sqrt(0.5))) < 1e-12 &&
                       std::abs(transformed[1] - (2.0 + 3.0 * std::sqrt(0.5))) < 1e-12;
    if (!valid) return 1;

    games101::Image image(320, 240, {12.0, 17.0, 29.0});
    const auto project = [](double x, double y) { return games101::Vec2{55.0 + x * 48.0, 205.0 - y * 38.0}; };
    image.line(project(0.0, 0.0), project(5.1, 0.0), {90.0, 100.0, 120.0}, 0.6);
    image.line(project(0.0, 0.0), project(0.0, 5.1), {90.0, 100.0, 120.0}, 0.6);
    image.line(project(0.0, 0.0), project(2.0, 1.0), {75.0, 165.0, 245.0}, 1.4);
    image.line(project(0.0, 0.0), project(transformed[0], transformed[1]), {75.0, 225.0, 125.0}, 1.4);
    image.line(project(2.0, 1.0), project(transformed[0], transformed[1]), {245.0, 165.0, 68.0}, 0.8);
    const auto render_path = games101::result_directory() / "homogeneous_transform.ppm";
    image.write_ppm(render_path);

    const std::string payload =
        "{\"transformed_point\":[" + games101::json_number(transformed[0]) + "," +
        games101::json_number(transformed[1]) + ",1],\"homogeneous_matrix\":[[" +
        games101::json_number(transform[0][0]) + "," + games101::json_number(transform[0][1]) +
        ",1],[" + games101::json_number(transform[1][0]) + "," +
        games101::json_number(transform[1][1]) + ",2],[0,0,1]],\"operation_order\":[" +
        "\"rotate_ccw_45\",\"translate_1_2\"],\"render_path\":\"" + render_path.string() + "\"}";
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
