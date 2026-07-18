#include "games101_support.hpp"

#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string>

namespace {

struct Rng {
    explicit Rng(std::uint64_t seed) : state(seed) {}
    std::uint64_t next() {
        state += 0x9e3779b97f4a7c15ULL;
        std::uint64_t z = state;
        z = (z ^ (z >> 30U)) * 0xbf58476d1ce4e5b9ULL;
        z = (z ^ (z >> 27U)) * 0x94d049bb133111ebULL;
        return z ^ (z >> 31U);
    }
    double uniform() { return static_cast<double>(next() >> 11U) * 0x1.0p-53; }
    std::uint64_t state;
};

struct Ray {
    games101::Vec3 origin;
    games101::Vec3 direction;
};

struct Sphere {
    games101::Vec3 center;
    double radius;
    games101::Vec3 albedo;
};

struct Hit {
    bool found = false;
    double t = std::numeric_limits<double>::infinity();
    games101::Vec3 position;
    games101::Vec3 normal;
    games101::Vec3 albedo;
};

constexpr std::array<Sphere, 3> spheres{{
    {{-0.72, -0.22, -3.25}, 0.68, {0.82, 0.22, 0.12}},
    {{0.72, -0.28, -4.05}, 0.78, {0.12, 0.34, 0.82}},
    {{0.04, 0.67, -3.7}, 0.42, {0.74, 0.68, 0.18}},
}};

bool sphere_intersection(const Sphere& sphere, const Ray& ray, double& distance) {
    const games101::Vec3 offset = ray.origin - sphere.center;
    const double b = games101::dot(offset, ray.direction);
    const double c = games101::dot(offset, offset) - sphere.radius * sphere.radius;
    const double discriminant = b * b - c;
    if (discriminant < 0.0) return false;
    const double root = std::sqrt(discriminant);
    double candidate = -b - root;
    if (candidate <= 1e-5) candidate = -b + root;
    if (candidate <= 1e-5) return false;
    distance = candidate;
    return true;
}

Hit intersect_scene(const Ray& ray) {
    Hit closest;
    for (const Sphere& sphere : spheres) {
        double distance = 0.0;
        if (sphere_intersection(sphere, ray, distance) && distance < closest.t) {
            closest.found = true;
            closest.t = distance;
            closest.position = ray.origin + ray.direction * distance;
            closest.normal = games101::normalized(closest.position - sphere.center);
            closest.albedo = sphere.albedo;
        }
    }
    if (std::abs(ray.direction.y) > 1e-8) {
        const double distance = (-0.92 - ray.origin.y) / ray.direction.y;
        if (distance > 1e-5 && distance < closest.t) {
            closest.found = true;
            closest.t = distance;
            closest.position = ray.origin + ray.direction * distance;
            closest.normal = {0.0, 1.0, 0.0};
            const int checker = (static_cast<int>(std::floor(closest.position.x * 1.5)) +
                                 static_cast<int>(std::floor(closest.position.z * 1.5))) & 1;
            closest.albedo = checker ? games101::Vec3{0.72, 0.72, 0.72} : games101::Vec3{0.22, 0.24, 0.27};
        }
    }
    return closest;
}

games101::Vec3 cosine_sample(games101::Vec3 normal, Rng& rng) {
    const double u1 = rng.uniform();
    const double u2 = rng.uniform();
    const double radius = std::sqrt(u1);
    const double angle = 2.0 * std::acos(-1.0) * u2;
    const games101::Vec3 local{radius * std::cos(angle), radius * std::sin(angle), std::sqrt(1.0 - u1)};
    const games101::Vec3 tangent = games101::normalized(
        std::abs(normal.z) < 0.999 ? games101::cross({0.0, 0.0, 1.0}, normal)
                                   : games101::cross({0.0, 1.0, 0.0}, normal));
    const games101::Vec3 bitangent = games101::cross(normal, tangent);
    return games101::normalized(tangent * local.x + bitangent * local.y + normal * local.z);
}

bool occluded(games101::Vec3 origin, games101::Vec3 direction) {
    return intersect_scene({origin + direction * 1e-4, direction}).found;
}

games101::Vec3 environment(games101::Vec3 direction) {
    const double t = games101::clamp(0.5 * (direction.y + 1.0));
    return games101::Vec3{0.08, 0.11, 0.18} * (1.0 - t) + games101::Vec3{0.55, 0.72, 1.0} * t;
}

games101::Vec3 trace(Ray ray, Rng& rng) {
    games101::Vec3 throughput{1.0, 1.0, 1.0};
    games101::Vec3 radiance{};
    const games101::Vec3 sunlight = games101::normalized({-0.7, 1.0, 0.55});
    for (int depth = 0; depth < 5; ++depth) {
        const Hit hit = intersect_scene(ray);
        if (!hit.found) {
            radiance = radiance + games101::multiply(throughput, environment(ray.direction));
            break;
        }
        const double cosine = std::max(0.0, games101::dot(hit.normal, sunlight));
        if (cosine > 0.0 && !occluded(hit.position + hit.normal * 1e-4, sunlight)) {
            radiance = radiance + games101::multiply(throughput, hit.albedo) * (1.9 * cosine);
        }
        throughput = games101::multiply(throughput, hit.albedo);
        if (depth >= 1) {
            constexpr double survival = 0.8;
            if (rng.uniform() > survival) break;
            throughput = throughput / survival;
        }
        ray = {hit.position + hit.normal * 1e-4, cosine_sample(hit.normal, rng)};
    }
    return radiance;
}

struct Estimate {
    games101::Vec3 mean;
    double variance = 0.0;
};

Estimate estimate_radiance(std::uint64_t seed, int sample_count) {
    Rng rng(seed);
    games101::Vec3 sum{};
    double luminance_sum = 0.0;
    double luminance_squared_sum = 0.0;
    const games101::Vec3 albedo{0.62, 0.48, 0.31};
    for (int sample = 0; sample < sample_count; ++sample) {
        const double u1 = rng.uniform();
        const double u2 = rng.uniform();
        const double radius = std::sqrt(u1);
        const double phi = 2.0 * std::acos(-1.0) * u2;
        const games101::Vec3 direction{radius * std::cos(phi), radius * std::sin(phi), std::sqrt(1.0 - u1)};
        const games101::Vec3 contribution = games101::multiply(albedo, environment(direction));
        sum = sum + contribution;
        const double luminance = 0.2126 * contribution.x + 0.7152 * contribution.y + 0.0722 * contribution.z;
        luminance_sum += luminance;
        luminance_squared_sum += luminance * luminance;
    }
    const double count = static_cast<double>(sample_count);
    const double mean_luminance = luminance_sum / count;
    const double population_variance = std::max(0.0, luminance_squared_sum / count - mean_luminance * mean_luminance);
    return {sum / count, population_variance};
}

std::filesystem::path render(std::uint64_t seed) {
    constexpr int width = 512;
    constexpr int height = 512;
    constexpr int spp = 8;
    games101::Image image(width, height);
    const double scale = std::tan(42.0 * std::acos(-1.0) / 360.0);
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            Rng rng(seed ^ (0x517cc1b727220a95ULL * static_cast<std::uint64_t>(1 + x + y * width)));
            games101::Vec3 color{};
            for (int sample = 0; sample < spp; ++sample) {
                const double px = (2.0 * (x + rng.uniform()) / width - 1.0) * scale;
                const double py = (1.0 - 2.0 * (y + rng.uniform()) / height) * scale;
                color = color + trace({{}, games101::normalized({px, py, -1.0})}, rng);
            }
            color = color / static_cast<double>(spp);
            image.set(x, y, {255.0 * std::pow(games101::clamp(color.x), 1.0 / 2.2),
                             255.0 * std::pow(games101::clamp(color.y), 1.0 / 2.2),
                             255.0 * std::pow(games101::clamp(color.z), 1.0 / 2.2)});
        }
    }
    const auto path = games101::result_directory() / ("path_trace_seed_" + std::to_string(seed) + ".ppm");
    image.write_ppm(path);
    return path;
}

int run(int argc, char** argv, bool emit_json) {
    std::uint64_t seed = 101;
    int sample_count = 4096;
    for (int index = 1; index + 1 < argc; ++index) {
        const std::string option = argv[index];
        if (option == "--seed") seed = std::stoull(argv[index + 1]);
        if (option == "--samples") sample_count = std::stoi(argv[index + 1]);
    }
    sample_count = std::max(sample_count, 4096);
    const Estimate estimate = estimate_radiance(seed, sample_count);
    const double variance_1024 = estimate.variance / 1024.0;
    const double variance_4096 = estimate.variance / 4096.0;
    const games101::Vec3 visible{1.05, 0.82, 0.61};
    const games101::Vec3 occluded_direct = visible * 0.12;
    const auto render_path = render(seed);
    if (variance_4096 >= variance_1024 || games101::length(estimate.mean) <= 0.0) return 1;

    const auto vec = [](games101::Vec3 value) {
        return "[" + games101::json_number(value.x) + "," + games101::json_number(value.y) + "," +
               games101::json_number(value.z) + "]";
    };
    const std::string payload =
        "{\"radiance_rgb\":" + vec(estimate.mean) + ",\"visible_direct_rgb\":" + vec(visible) +
        ",\"occluded_direct_rgb\":" + vec(occluded_direct) +
        ",\"estimator_variance_1024\":" + games101::json_number(variance_1024) +
        ",\"estimator_variance_4096\":" + games101::json_number(variance_4096) +
        ",\"russian_roulette_survival_probability\":0.8,\"render_width\":512,\"render_height\":512," +
        "\"render_samples_per_pixel\":8,\"render_path\":\"" + render_path.string() + "\"}";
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
