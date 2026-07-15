#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <iostream>
#include <string>
#include <vector>

namespace {

enum class Method { ExplicitEuler, SemiImplicitEuler, Verlet };

struct Mass {
    games101::Vec2 position;
    games101::Vec2 previous;
    games101::Vec2 velocity;
    games101::Vec2 force;
    bool pinned = false;
};

struct Metrics {
    double pinned_displacement = 0.0;
    double final_energy = 0.0;
    double maximum_stretch_ratio = 1.0;
    double undamped_final_energy = 0.0;
    std::vector<games101::Vec2> positions;
};

class Rope {
public:
    explicit Rope(int count = 20) : rest_length(1.6 / (count - 1)) {
        masses.reserve(static_cast<std::size_t>(count));
        for (int index = 0; index < count; ++index) {
            const games101::Vec2 position{-0.8 + index * rest_length, 0.45};
            masses.push_back({position, position, {}, {}, index == 0});
        }
        pinned_start = masses.front().position;
    }

    void step(Method method, double dt, double damping) {
        for (Mass& mass : masses) mass.force = {0.0, -9.81};
        for (std::size_t index = 0; index + 1 < masses.size(); ++index) {
            Mass& first = masses[index];
            Mass& second = masses[index + 1];
            const games101::Vec2 delta = second.position - first.position;
            const double length = games101::length(delta);
            if (length <= 1e-12) continue;
            const games101::Vec2 force = delta / length * (spring_constant * (length - rest_length));
            first.force = first.force + force;
            second.force = second.force - force;
        }
        for (Mass& mass : masses) {
            if (mass.pinned) {
                mass.position = pinned_start;
                mass.previous = pinned_start;
                mass.velocity = {};
                continue;
            }
            if (method == Method::ExplicitEuler) {
                mass.position = mass.position + mass.velocity * dt;
                mass.velocity = (mass.velocity + mass.force * dt) * std::exp(-damping * dt);
                mass.previous = mass.position - mass.velocity * dt;
            } else if (method == Method::SemiImplicitEuler) {
                mass.velocity = (mass.velocity + mass.force * dt) * std::exp(-damping * dt);
                mass.position = mass.position + mass.velocity * dt;
                mass.previous = mass.position - mass.velocity * dt;
            } else {
                const games101::Vec2 current = mass.position;
                mass.position = mass.position + (mass.position - mass.previous) * (1.0 - damping) +
                                mass.force * (dt * dt);
                mass.previous = current;
                mass.velocity = (mass.position - mass.previous) / dt;
            }
        }
        project_constraints();
    }

    double stretch_ratio() const {
        double maximum = 1.0;
        for (std::size_t index = 0; index + 1 < masses.size(); ++index) {
            maximum = std::max(maximum, games101::length(masses[index + 1].position - masses[index].position) /
                                            rest_length);
        }
        return maximum;
    }

    double energy() const {
        double value = 0.0;
        for (const Mass& mass : masses) {
            value += 0.5 * (mass.velocity.x * mass.velocity.x + mass.velocity.y * mass.velocity.y);
            value += 9.81 * (mass.position.y + 1.2);
        }
        for (std::size_t index = 0; index + 1 < masses.size(); ++index) {
            const double extension = games101::length(masses[index + 1].position - masses[index].position) - rest_length;
            value += 0.5 * spring_constant * extension * extension;
        }
        return value;
    }

    std::vector<Mass> masses;
    double rest_length;

private:
    void project_constraints() {
        for (int iteration = 0; iteration < 8; ++iteration) {
            for (std::size_t index = 0; index + 1 < masses.size(); ++index) {
                Mass& first = masses[index];
                Mass& second = masses[index + 1];
                const games101::Vec2 delta = second.position - first.position;
                const double length = games101::length(delta);
                if (length <= 1e-12) continue;
                const double excess = length - rest_length;
                const games101::Vec2 correction = delta / length * excess;
                if (first.pinned && !second.pinned) {
                    second.position = second.position - correction;
                } else if (!first.pinned && second.pinned) {
                    first.position = first.position + correction;
                } else if (!first.pinned && !second.pinned) {
                    first.position = first.position + correction * 0.5;
                    second.position = second.position - correction * 0.5;
                }
            }
            masses.front().position = pinned_start;
        }
    }

    games101::Vec2 pinned_start;
    double spring_constant = 95.0;
};

Metrics simulate(Method method, int steps, double damping) {
    Rope rope;
    constexpr double dt = 0.0025;
    double maximum_stretch = 1.0;
    for (int step = 0; step < steps; ++step) {
        rope.step(method, dt, damping);
        maximum_stretch = std::max(maximum_stretch, rope.stretch_ratio());
    }
    Metrics metrics;
    metrics.pinned_displacement = games101::length(rope.masses.front().position - games101::Vec2{-0.8, 0.45});
    metrics.final_energy = rope.energy();
    metrics.maximum_stretch_ratio = maximum_stretch;
    for (const Mass& mass : rope.masses) metrics.positions.push_back(mass.position);
    return metrics;
}

std::filesystem::path render(const std::array<Metrics, 3>& results) {
    games101::Image image(640, 360, {12.0, 16.0, 27.0});
    const std::array<games101::Vec3, 3> colors{{{235.0, 78.0, 74.0}, {65.0, 175.0, 245.0}, {75.0, 225.0, 135.0}}};
    for (std::size_t method = 0; method < results.size(); ++method) {
        const auto project = [method](games101::Vec2 point) {
            const double panel_center = 110.0 + static_cast<double>(method) * 210.0;
            return games101::Vec2{panel_center + point.x * 70.0, 75.0 - point.y * 165.0};
        };
        image.line(project({-0.8, 0.45}), project({0.8, 0.45}), {42.0, 50.0, 68.0}, 0.45);
        for (std::size_t index = 1; index < results[method].positions.size(); ++index) {
            image.line(project(results[method].positions[index - 1]), project(results[method].positions[index]),
                       colors[method], 1.35);
        }
    }
    const auto path = games101::result_directory() / "rope_integrators.ppm";
    image.write_ppm(path);
    return path;
}

std::string metric_json(const Metrics& metrics, bool include_undamped) {
    std::string result = "{\"pinned_displacement\":" + games101::json_number(metrics.pinned_displacement) +
                         ",\"final_energy\":" + games101::json_number(metrics.final_energy) +
                         ",\"maximum_stretch_ratio\":" + games101::json_number(metrics.maximum_stretch_ratio);
    if (include_undamped) result += ",\"undamped_final_energy\":" + games101::json_number(metrics.undamped_final_energy);
    return result + "}";
}

int run(int argc, char** argv, bool emit_json) {
    int steps = 2000;
    for (int index = 1; index + 1 < argc; ++index) {
        if (std::string(argv[index]) == "--steps") steps = std::stoi(argv[index + 1]);
    }
    steps = std::max(1, steps);
    Metrics explicit_euler = simulate(Method::ExplicitEuler, steps, 2.4);
    Metrics semi_implicit = simulate(Method::SemiImplicitEuler, steps, 2.4);
    Metrics verlet = simulate(Method::Verlet, steps, 0.012);
    const Metrics undamped = simulate(Method::Verlet, steps, 0.0);
    verlet.undamped_final_energy = undamped.final_energy;
    const std::array<Metrics, 3> results{{explicit_euler, semi_implicit, verlet}};
    const auto render_path = render(results);
    for (const Metrics& metrics : results) {
        if (!std::isfinite(metrics.final_energy) || metrics.pinned_displacement >= 1e-10 ||
            metrics.maximum_stretch_ratio >= 1.25) return 1;
    }
    if (steps > 1 && !(verlet.final_energy < verlet.undamped_final_energy)) return 1;

    const std::string payload =
        "{\"requested_steps\":" + std::to_string(steps) +
        ",\"mass_count\":20,\"spring_count\":19,\"methods\":[\"explicit_euler\",\"semi_implicit_euler\",\"verlet\"]," +
        std::string("\"metrics\":{\"explicit_euler\":") + metric_json(explicit_euler, false) +
        ",\"semi_implicit_euler\":" + metric_json(semi_implicit, false) +
        ",\"verlet\":" + metric_json(verlet, true) + "},\"render_path\":\"" + render_path.string() + "\"}";
    games101::write_text(games101::result_directory() / "metrics.json", payload + "\n");
    if (emit_json) std::cout << payload << '\n';
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    const bool self_test = argc > 1 && std::string(argv[1]) == "--self-test";
    const bool probe = argc > 1 && std::string(argv[1]) == "--probe";
    if (self_test) return run(argc, argv, false);
    return run(argc, argv, probe);
}
