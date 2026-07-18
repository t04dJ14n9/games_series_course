#include <cmath>
#include <cstdint>
#include <iostream>
#include <vector>

#include "BVH.hpp"
#include "Scene.hpp"
#include "Sphere.hpp"

const float EPSILON = 0.00001f;

namespace {

class SampleObject final : public Object {
public:
    SampleObject(float identifier, float surface_area)
        : identifier_(identifier), area_(surface_area), material_(DIFFUSE, Vector3f(1.0f))
    {
        material_.Kd = Vector3f(identifier, identifier, identifier);
    }

    bool intersect(const Ray&) override { return false; }
    bool intersect(const Ray&, float&, uint32_t&) const override { return false; }
    Intersection getIntersection(Ray) override { return {}; }
    void getSurfaceProperties(const Vector3f&, const Vector3f&, const uint32_t&,
                              const Vector2f&, Vector3f&, Vector2f&) const override
    {
    }
    Vector3f evalDiffuseColor(const Vector2f&) const override
    {
        return material_.Kd;
    }
    Bounds3 getBounds() override
    {
        return Bounds3(Vector3f(identifier_, 0.0f, 0.0f),
                       Vector3f(identifier_ + 0.1f, 0.1f, 0.1f));
    }
    float getArea() override { return area_; }
    void Sample(Intersection& position, float& pdf) override
    {
        position.coords = Vector3f(identifier_, 0.0f, 0.0f);
        position.emit = material_.getEmission();
        position.obj = this;
        pdf = 1.0f / area_;
    }
    bool hasEmit() override { return true; }

private:
    float identifier_;
    float area_;
    Material material_;
};

bool near(float actual, float expected, float tolerance)
{
    return std::fabs(actual - expected) <= tolerance;
}

} // namespace

int main()
{
    set_random_seed(101u);
    float first_sequence[8];
    for (float& value : first_sequence) value = get_random_float();
    set_random_seed(101u);
    for (const float expected : first_sequence) {
        if (get_random_float() != expected) return 1;
    }

    SampleObject equal_left(1.0f, 1.0f);
    SampleObject equal_right(2.0f, 1.0f);
    auto* equal_bvh = new BVHAccel({&equal_left, &equal_right});
    int left_count = 0;
    constexpr int sample_count = 4096;
    for (int index = 0; index < sample_count; ++index) {
        Intersection position;
        float pdf = 0.0f;
        equal_bvh->Sample(position, pdf);
        if (position.coords.x < 1.5f) ++left_count;
        if (!near(pdf, 0.5f, 1e-6f)) return 10;
    }
    const float equal_left_frequency =
        static_cast<float>(left_count) / static_cast<float>(sample_count);
    if (!near(equal_left_frequency, 0.5f, 0.05f)) {
        std::cerr << "equal-area left frequency=" << equal_left_frequency << '\n';
        return 11;
    }

    SampleObject small(1.0f, 1.0f);
    SampleObject large(2.0f, 3.0f);
    auto* unequal_bvh = new BVHAccel({&small, &large});
    int small_count = 0;
    for (int index = 0; index < sample_count; ++index) {
        Intersection position;
        float pdf = 0.0f;
        unequal_bvh->Sample(position, pdf);
        if (position.coords.x < 1.5f) ++small_count;
        if (!near(pdf, 0.25f, 1e-6f)) return 12;
    }
    const float small_frequency =
        static_cast<float>(small_count) / static_cast<float>(sample_count);
    if (!near(small_frequency, 0.25f, 0.04f)) {
        std::cerr << "unequal-area small frequency=" << small_frequency << '\n';
        return 13;
    }

    Scene scene(1, 1);
    scene.Add(&small);
    scene.Add(&large);
    for (int index = 0; index < 128; ++index) {
        Intersection position;
        float pdf = 0.0f;
        scene.sampleLight(position, pdf);
        if (!near(pdf, 0.25f, 1e-6f)) {
            std::cerr << "multi-emitter pdf=" << pdf << '\n';
            return 14;
        }
    }

    Material sphere_material(DIFFUSE, Vector3f(0.0f));
    sphere_material.Kd = Vector3f(0.2f, 0.4f, 0.6f);
    Sphere sphere(Vector3f(0.0f), 2.0f, &sphere_material);
    const Vector3f diffuse = sphere.evalDiffuseColor(Vector2f());
    if (!near(diffuse.x, 0.2f, 1e-6f) || !near(diffuse.y, 0.4f, 1e-6f) ||
        !near(diffuse.z, 0.6f, 1e-6f))
        return 15;

    float mean_normal_z_squared = 0.0f;
    for (int index = 0; index < sample_count; ++index) {
        Intersection position;
        float pdf = 0.0f;
        sphere.Sample(position, pdf);
        mean_normal_z_squared += position.normal.z * position.normal.z;
        if (!near(pdf, 1.0f / sphere.getArea(), 1e-6f)) return 16;
    }
    mean_normal_z_squared /= static_cast<float>(sample_count);
    if (!near(mean_normal_z_squared, 1.0f / 3.0f, 0.04f)) {
        std::cerr << "sphere E[n.z^2]=" << mean_normal_z_squared << '\n';
        return 17;
    }

    return 0;
}
