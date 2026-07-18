#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>

namespace {

games101::Vec2 de_casteljau(std::vector<games101::Vec2> points, double t) {
    while (points.size() > 1) {
        for (std::size_t i = 0; i + 1 < points.size(); ++i) {
            points[i] = points[i] * (1.0 - t) + points[i + 1] * t;
        }
        points.pop_back();
    }
    return points.front();
}

games101::Vec2 cubic_polynomial(const std::array<games101::Vec2, 4>& p, double t) {
    const double u = 1.0 - t;
    return p[0] * (u * u * u) + p[1] * (3.0 * t * u * u) +
           p[2] * (3.0 * t * t * u) + p[3] * (t * t * t);
}

int run(bool emit_json) {
    const std::array<games101::Vec2, 4> cubic{{{0.0, 0.0}, {1.0, 2.0}, {2.0, 2.0}, {3.0, 0.0}}};
    const games101::Vec2 cubic_half = de_casteljau({cubic.begin(), cubic.end()}, 0.5);
    const games101::Vec2 quadratic_quarter = de_casteljau({{0.0, 0.0}, {1.0, 1.0}, {2.0, 0.0}}, 0.25);
    double maximum_error = 0.0;
    for (int sample = 0; sample <= 1000; ++sample) {
        const double t = sample / 1000.0;
        maximum_error = std::max(maximum_error,
                                 games101::length(de_casteljau({cubic.begin(), cubic.end()}, t) -
                                                  cubic_polynomial(cubic, t)));
    }

    games101::Image image(256, 256, {0.0, 0.0, 0.0});
    const std::vector<games101::Vec2> control{{22.0, 220.0}, {75.0, 20.0}, {181.0, 20.0}, {234.0, 220.0}};
    games101::Vec2 previous = de_casteljau(control, 0.0);
    for (int sample = 1; sample <= 1200; ++sample) {
        const games101::Vec2 current = de_casteljau(control, sample / 1200.0);
        image.line(previous, current, {30.0, 225.0, 115.0}, 1.1);
        previous = current;
    }
    for (std::size_t index = 1; index < control.size(); ++index) {
        image.line(control[index - 1], control[index], {55.0, 65.0, 85.0}, 0.45);
    }
    int fractional = 0;
    for (int y = 0; y < image.height(); ++y) {
        for (int x = 0; x < image.width(); ++x) {
            const auto pixel = image.get(x, y);
            if ((pixel.y > 0.0 && pixel.y < 225.0) || (pixel.x > 0.0 && pixel.x < 55.0)) ++fractional;
        }
    }
    const auto render_path = games101::result_directory() / "de_casteljau_curve.ppm";
    image.write_ppm(render_path);
    if (maximum_error >= 1e-9 || fractional == 0) return 1;

    const std::string payload =
        "{\"cubic_t_0_5\":[" + games101::json_number(cubic_half.x) + "," +
        games101::json_number(cubic_half.y) + "],\"quadratic_t_0_25\":[" +
        games101::json_number(quadratic_quarter.x) + "," + games101::json_number(quadratic_quarter.y) +
        "],\"maximum_polynomial_error\":" + games101::json_number(maximum_error) +
        ",\"fractional_coverage_pixels\":" + std::to_string(fractional) +
        ",\"render_path\":\"" + render_path.string() + "\"}";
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
