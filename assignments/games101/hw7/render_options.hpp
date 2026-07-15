#pragma once

#include <charconv>
#include <cstdint>
#include <limits>
#include <string>

struct RenderOptions {
    int width = 784;
    int height = 784;
    int spp = 16;
    std::uint32_t seed = 0u;
    std::string output_path = "binary.ppm";
};

inline bool parse_render_options(int argc, char** argv, RenderOptions& options,
                                 std::string& error)
{
    const auto parse_positive_int = [&error](const std::string& text,
                                              int& result) {
        int value = 0;
        const auto parsed = std::from_chars(text.data(), text.data() + text.size(), value);
        if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size() ||
            value <= 0) {
            error = "expected a positive integer, got: " + text;
            return false;
        }
        result = value;
        return true;
    };
    const auto parse_seed = [&error](const std::string& text,
                                     std::uint32_t& result) {
        unsigned long long value = 0;
        const auto parsed = std::from_chars(text.data(), text.data() + text.size(), value);
        if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size() ||
            value > std::numeric_limits<std::uint32_t>::max()) {
            error = "expected a 32-bit unsigned seed, got: " + text;
            return false;
        }
        result = static_cast<std::uint32_t>(value);
        return true;
    };

    for (int index = 1; index < argc; ++index) {
        const std::string option = argv[index];
        if (index + 1 >= argc) {
            error = "missing value for option: " + option;
            return false;
        }
        const std::string value = argv[++index];
        if (option == "--width") {
            if (!parse_positive_int(value, options.width)) return false;
        } else if (option == "--height") {
            if (!parse_positive_int(value, options.height)) return false;
        } else if (option == "--spp") {
            if (!parse_positive_int(value, options.spp)) return false;
        } else if (option == "--seed") {
            if (!parse_seed(value, options.seed)) return false;
        } else if (option == "--output") {
            if (value.empty()) {
                error = "output path must not be empty";
                return false;
            }
            options.output_path = value;
        } else {
            error = "unknown option: " + option;
            return false;
        }
    }
    return true;
}
