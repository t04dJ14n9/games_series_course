#include <algorithm>
#include <array>
#include <cmath>
#include <functional>
#include <map>
#include <optional>
#include <tuple>
#include <vector>

#include <Eigen/Eigen>

// Exercise the copied rasterizer directly.  The test needs access to the
// assignment's pixel-stage entry point so it can feed a deliberately
// non-uniform clip-w triangle without depending on an OBJ model.
#define private public
#include "rasterizer.hpp"
#undef private

namespace {

bool close(const Eigen::Vector3f& actual, const Eigen::Vector3f& expected,
           float tolerance = 1e-5f)
{
    return (actual - expected).cwiseAbs().maxCoeff() <= tolerance;
}

template <typename Attribute>
Attribute perspective(const Attribute& a0, const Attribute& a1,
                      const Attribute& a2)
{
    constexpr float alpha = 0.325f;
    constexpr float beta = 0.300f;
    constexpr float gamma = 0.375f;
    constexpr float w0 = 1.0f;
    constexpr float w1 = 2.0f;
    constexpr float w2 = 4.0f;
    const float reciprocal_w = alpha / w0 + beta / w1 + gamma / w2;
    return (alpha * a0 / w0 + beta * a1 / w1 + gamma * a2 / w2) /
           reciprocal_w;
}

} // namespace

int main()
{
    rst::rasterizer rasterizer(6, 6);
    Triangle triangle;
    triangle.setVertex(0, Eigen::Vector4f(0.0f, 1.0f, 0.2f, 1.0f));
    triangle.setVertex(1, Eigen::Vector4f(5.0f, 1.0f, 0.2f, 2.0f));
    triangle.setVertex(2, Eigen::Vector4f(0.0f, 5.0f, 0.2f, 4.0f));

    triangle.color[0] = Eigen::Vector3f(1.0f, 2.0f, 3.0f);
    triangle.color[1] = Eigen::Vector3f(4.0f, 6.0f, 8.0f);
    triangle.color[2] = Eigen::Vector3f(9.0f, 12.0f, 15.0f);
    triangle.normal[0] = Eigen::Vector3f(1.0f, 0.0f, 1.0f);
    triangle.normal[1] = Eigen::Vector3f(0.0f, 2.0f, 1.0f);
    triangle.normal[2] = Eigen::Vector3f(1.0f, 3.0f, 2.0f);
    triangle.tex_coords[0] = Eigen::Vector2f(0.0f, 0.0f);
    triangle.tex_coords[1] = Eigen::Vector2f(1.0f, 0.0f);
    triangle.tex_coords[2] = Eigen::Vector2f(0.0f, 1.0f);
    const std::array<Eigen::Vector3f, 3> view_positions{
        Eigen::Vector3f(1.0f, 2.0f, 4.0f),
        Eigen::Vector3f(5.0f, 7.0f, 11.0f),
        Eigen::Vector3f(13.0f, 17.0f, 19.0f),
    };

    enum class Field { Color, Normal, Texcoord, ViewPosition };
    Field field = Field::Color;
    rasterizer.set_fragment_shader([&field](fragment_shader_payload payload) -> Eigen::Vector3f {
        switch (field) {
        case Field::Color:
            return payload.color;
        case Field::Normal:
            return payload.normal;
        case Field::Texcoord:
            return Eigen::Vector3f(payload.tex_coords.x(),
                                   payload.tex_coords.y(), 0.0f);
        case Field::ViewPosition:
            return payload.view_pos;
        }
        return Eigen::Vector3f(0.0f, 0.0f, 0.0f);
    });

    const int sample_index = rasterizer.get_index(1, 2);
    const auto render_field = [&](Field selected) {
        field = selected;
        rasterizer.clear(rst::Buffers::Color | rst::Buffers::Depth);
        rasterizer.rasterize_triangle(triangle, view_positions);
        return rasterizer.frame_buffer().at(sample_index);
    };

    const Eigen::Vector3f expected_color = perspective(
        triangle.color[0], triangle.color[1], triangle.color[2]);
    if (!close(render_field(Field::Color), expected_color)) return 1;

    const Eigen::Vector3f expected_normal = perspective(
        triangle.normal[0], triangle.normal[1], triangle.normal[2])
                                                    .normalized();
    if (!close(render_field(Field::Normal), expected_normal)) return 2;

    const Eigen::Vector2f expected_uv = perspective(
        triangle.tex_coords[0], triangle.tex_coords[1], triangle.tex_coords[2]);
    const Eigen::Vector3f actual_uv = render_field(Field::Texcoord);
    if (!close(actual_uv, Eigen::Vector3f(expected_uv.x(), expected_uv.y(), 0.0f)))
        return 3;

    const Eigen::Vector3f expected_view = perspective(
        view_positions[0], view_positions[1], view_positions[2]);
    if (!close(render_field(Field::ViewPosition), expected_view)) return 4;

    return 0;
}
