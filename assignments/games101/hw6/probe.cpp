#include "games101_support.hpp"

#include <algorithm>
#include <array>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <sstream>
#include <string>
#include <vector>

namespace {

struct Ray {
    games101::Vec3 origin;
    games101::Vec3 direction;
};

struct Box {
    games101::Vec3 minimum;
    games101::Vec3 maximum;
};

struct Sphere {
    games101::Vec3 center;
    double radius;
    int id;
};

struct Node {
    Box box;
    std::unique_ptr<Node> left;
    std::unique_ptr<Node> right;
    std::vector<int> primitives;
};

bool intersect_box(const Box& box, const Ray& ray, double maximum_t = std::numeric_limits<double>::infinity()) {
    double near_t = 0.0;
    double far_t = maximum_t;
    const std::array<double, 3> origin{{ray.origin.x, ray.origin.y, ray.origin.z}};
    const std::array<double, 3> direction{{ray.direction.x, ray.direction.y, ray.direction.z}};
    const std::array<double, 3> minimum{{box.minimum.x, box.minimum.y, box.minimum.z}};
    const std::array<double, 3> maximum{{box.maximum.x, box.maximum.y, box.maximum.z}};
    for (int axis = 0; axis < 3; ++axis) {
        if (std::abs(direction[axis]) < 1e-14) {
            if (origin[axis] < minimum[axis] || origin[axis] > maximum[axis]) return false;
            continue;
        }
        double first = (minimum[axis] - origin[axis]) / direction[axis];
        double second = (maximum[axis] - origin[axis]) / direction[axis];
        if (first > second) std::swap(first, second);
        near_t = std::max(near_t, first);
        far_t = std::min(far_t, second);
        if (near_t > far_t) return false;
    }
    return far_t >= 0.0;
}

bool intersect_sphere(const Sphere& sphere, const Ray& ray, double& t) {
    const games101::Vec3 offset = ray.origin - sphere.center;
    const double b = games101::dot(offset, ray.direction);
    const double c = games101::dot(offset, offset) - sphere.radius * sphere.radius;
    const double discriminant = b * b - c;
    if (discriminant < 0.0) return false;
    const double root = std::sqrt(discriminant);
    double candidate = -b - root;
    if (candidate <= 1e-8) candidate = -b + root;
    if (candidate <= 1e-8) return false;
    t = candidate;
    return true;
}

Box sphere_box(const Sphere& sphere) {
    const games101::Vec3 radius{sphere.radius, sphere.radius, sphere.radius};
    return {sphere.center - radius, sphere.center + radius};
}

Box merge(Box a, Box b) {
    return {{std::min(a.minimum.x, b.minimum.x), std::min(a.minimum.y, b.minimum.y),
             std::min(a.minimum.z, b.minimum.z)},
            {std::max(a.maximum.x, b.maximum.x), std::max(a.maximum.y, b.maximum.y),
             std::max(a.maximum.z, b.maximum.z)}};
}

std::unique_ptr<Node> build(const std::vector<Sphere>& spheres, std::vector<int> indices) {
    auto node = std::make_unique<Node>();
    node->box = sphere_box(spheres[indices.front()]);
    for (std::size_t i = 1; i < indices.size(); ++i) node->box = merge(node->box, sphere_box(spheres[indices[i]]));
    if (indices.size() <= 2) {
        node->primitives = std::move(indices);
        return node;
    }
    const games101::Vec3 extent = node->box.maximum - node->box.minimum;
    const int axis = extent.x > extent.y && extent.x > extent.z ? 0 : (extent.y > extent.z ? 1 : 2);
    const auto coordinate = [&](int index) {
        const auto c = spheres[index].center;
        return axis == 0 ? c.x : (axis == 1 ? c.y : c.z);
    };
    std::sort(indices.begin(), indices.end(), [&](int a, int b) { return coordinate(a) < coordinate(b); });
    const auto middle = indices.begin() + static_cast<std::ptrdiff_t>(indices.size() / 2);
    node->left = build(spheres, {indices.begin(), middle});
    node->right = build(spheres, {middle, indices.end()});
    return node;
}

void traverse(const Node& node, const std::vector<Sphere>& spheres, const Ray& ray, int& hit_id,
              double& nearest, int& primitive_tests) {
    if (!intersect_box(node.box, ray, nearest)) return;
    if (!node.primitives.empty()) {
        for (const int index : node.primitives) {
            ++primitive_tests;
            double t = 0.0;
            if (intersect_sphere(spheres[index], ray, t) && t < nearest) {
                nearest = t;
                hit_id = spheres[index].id;
            }
        }
        return;
    }
    traverse(*node.left, spheres, ray, hit_id, nearest, primitive_tests);
    traverse(*node.right, spheres, ray, hit_id, nearest, primitive_tests);
}

template <typename T>
std::string json_array(const std::vector<T>& values) {
    std::ostringstream stream;
    stream << '[';
    for (std::size_t i = 0; i < values.size(); ++i) {
        if (i) stream << ',';
        stream << std::setprecision(12) << values[i];
    }
    stream << ']';
    return stream.str();
}

int run(bool emit_json) {
    std::vector<Sphere> spheres;
    int id = 0;
    for (int row = 0; row < 8; ++row) {
        for (int column = 0; column < 8; ++column) {
            spheres.push_back({{-3.15 + column * 0.9, -3.15 + row * 0.9,
                                -8.0 - 0.14 * ((row + column) % 4)},
                               0.31, id++});
        }
    }
    std::vector<int> indices(spheres.size());
    std::iota(indices.begin(), indices.end(), 0);
    const auto root = build(spheres, indices);

    std::vector<int> bvh_ids;
    std::vector<int> brute_ids;
    std::vector<double> bvh_distances;
    std::vector<double> brute_distances;
    int bvh_tests = 0;
    int brute_tests = 0;
    constexpr int grid = 17;
    games101::Image image(grid, grid, {8.0, 12.0, 20.0});
    for (int y = 0; y < grid; ++y) {
        for (int x = 0; x < grid; ++x) {
            const double px = (2.0 * (x + 0.5) / grid - 1.0) * 0.47;
            const double py = (1.0 - 2.0 * (y + 0.5) / grid) * 0.47;
            const Ray ray{{}, games101::normalized({px, py, -1.0})};
            int bvh_id = -1;
            double bvh_nearest = std::numeric_limits<double>::infinity();
            traverse(*root, spheres, ray, bvh_id, bvh_nearest, bvh_tests);
            int brute_id = -1;
            double brute_nearest = std::numeric_limits<double>::infinity();
            for (const Sphere& sphere : spheres) {
                ++brute_tests;
                double t = 0.0;
                if (intersect_sphere(sphere, ray, t) && t < brute_nearest) {
                    brute_nearest = t;
                    brute_id = sphere.id;
                }
            }
            bvh_ids.push_back(bvh_id);
            brute_ids.push_back(brute_id);
            bvh_distances.push_back(std::isfinite(bvh_nearest) ? bvh_nearest : -1.0);
            brute_distances.push_back(std::isfinite(brute_nearest) ? brute_nearest : -1.0);
            if (bvh_id >= 0) image.set(x, y, {55.0 + 20.0 * (bvh_id % 7), 105.0 + 18.0 * (bvh_id % 5), 225.0});
        }
    }
    games101::Image enlarged(272, 272, {8.0, 12.0, 20.0});
    for (int y = 0; y < enlarged.height(); ++y) {
        for (int x = 0; x < enlarged.width(); ++x) enlarged.set(x, y, image.get(x * grid / enlarged.width(), y * grid / enlarged.height()));
    }
    const auto render_path = games101::result_directory() / "bvh_hits.ppm";
    enlarged.write_ppm(render_path);

    const Box unit{{-1.0, -1.0, -1.0}, {1.0, 1.0, 1.0}};
    const std::array<bool, 4> cases{{
        intersect_box(unit, {{0.0, 0.0, 3.0}, {0.0, 0.0, -1.0}}),
        intersect_box(unit, {{0.0, 0.0, 0.0}, {1.0, 0.0, 0.0}}),
        intersect_box(unit, {{2.0, 2.0, 3.0}, {0.0, 0.0, -1.0}}),
        intersect_box(unit, {{2.0, 0.0, 0.0}, {0.0, 1.0, 0.0}}),
    }};
    if (cases != std::array<bool, 4>{true, true, false, false} || bvh_ids != brute_ids ||
        bvh_distances != brute_distances || bvh_tests >= brute_tests) return 1;

    const std::string payload =
        "{\"aabb_cases\":[true,true,false,false],\"bvh_hit_ids\":" + json_array(bvh_ids) +
        ",\"brute_force_hit_ids\":" + json_array(brute_ids) + ",\"bvh_distances\":" +
        json_array(bvh_distances) + ",\"brute_force_distances\":" + json_array(brute_distances) +
        ",\"primitive_tests_bvh\":" + std::to_string(bvh_tests) +
        ",\"primitive_tests_brute_force\":" + std::to_string(brute_tests) +
        ",\"ray_count\":" + std::to_string(grid * grid) + ",\"render_path\":\"" +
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
