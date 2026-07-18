#version 310 es

#extension GL_GOOGLE_include_directive : enable

#include "constants.h"

layout(input_attachment_index = 0, set = 0, binding = 0) uniform highp subpassInput in_color;

layout(set = 0, binding = 1) uniform sampler2D color_grading_lut_texture_sampler;

layout(location = 0) out highp vec4 out_color;

void main()
{
    highp ivec2 lut_tex_size = textureSize(color_grading_lut_texture_sampler, 0);
    highp float _COLORS      = float(lut_tex_size.y);

    highp vec4 color = subpassLoad(in_color).rgba;
    highp vec3 rgb   = clamp(color.rgb, 0.0, 1.0);

    // A 3D N^3 LUT is flattened into N adjacent blue slices of size N by N.
    // Texel-centre addressing avoids bleeding across slice boundaries, and the
    // final mix performs the missing interpolation along the blue axis.
    highp float blue_position = rgb.b * (_COLORS - 1.0);
    highp float blue_low      = floor(blue_position);
    highp float blue_high     = min(blue_low + 1.0, _COLORS - 1.0);
    highp float blue_ratio    = blue_position - blue_low;
    highp float red_texel     = rgb.r * (_COLORS - 1.0) + 0.5;
    highp float green_texel   = rgb.g * (_COLORS - 1.0) + 0.5;
    highp float lut_width     = float(lut_tex_size.x);
    highp vec2 uv_low = vec2((blue_low * _COLORS + red_texel) / lut_width,
                             green_texel / _COLORS);
    highp vec2 uv_high = vec2((blue_high * _COLORS + red_texel) / lut_width,
                              green_texel / _COLORS);
    highp vec3 graded_low = texture(color_grading_lut_texture_sampler, uv_low).rgb;
    highp vec3 graded_high = texture(color_grading_lut_texture_sampler, uv_high).rgb;
    out_color = vec4(mix(graded_low, graded_high, blue_ratio), color.a);
}
