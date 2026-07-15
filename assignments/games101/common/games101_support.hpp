#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace games101 {

struct Vec2 {
    double x = 0.0;
    double y = 0.0;
};

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

inline Vec2 operator+(Vec2 a, Vec2 b) { return {a.x + b.x, a.y + b.y}; }
inline Vec2 operator-(Vec2 a, Vec2 b) { return {a.x - b.x, a.y - b.y}; }
inline Vec2 operator*(Vec2 a, double s) { return {a.x * s, a.y * s}; }
inline Vec2 operator/(Vec2 a, double s) { return {a.x / s, a.y / s}; }
inline Vec3 operator+(Vec3 a, Vec3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline Vec3 operator-(Vec3 a, Vec3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline Vec3 operator-(Vec3 a) { return {-a.x, -a.y, -a.z}; }
inline Vec3 operator*(Vec3 a, double s) { return {a.x * s, a.y * s, a.z * s}; }
inline Vec3 operator*(double s, Vec3 a) { return a * s; }
inline Vec3 operator/(Vec3 a, double s) { return {a.x / s, a.y / s, a.z / s}; }
inline Vec3 multiply(Vec3 a, Vec3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline double dot(Vec3 a, Vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(Vec3 a, Vec3 b) {
    return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x};
}
inline double length(Vec2 a) { return std::sqrt(a.x * a.x + a.y * a.y); }
inline double length(Vec3 a) { return std::sqrt(dot(a, a)); }
inline Vec2 normalized(Vec2 a) { const double n = length(a); return n > 0.0 ? a / n : Vec2{}; }
inline Vec3 normalized(Vec3 a) { const double n = length(a); return n > 0.0 ? a / n : Vec3{}; }
inline double clamp(double v, double low = 0.0, double high = 1.0) {
    return std::max(low, std::min(high, v));
}

class Image {
public:
    Image(int width, int height, Vec3 background = {})
        : width_(width), height_(height), pixels_(static_cast<std::size_t>(width * height), background) {}

    int width() const { return width_; }
    int height() const { return height_; }

    void set(int x, int y, Vec3 color) {
        if (x < 0 || y < 0 || x >= width_ || y >= height_) return;
        pixels_[static_cast<std::size_t>(y * width_ + x)] = color;
    }

    void blend(int x, int y, Vec3 color, double alpha) {
        if (x < 0 || y < 0 || x >= width_ || y >= height_) return;
        auto& pixel = pixels_[static_cast<std::size_t>(y * width_ + x)];
        pixel = pixel * (1.0 - alpha) + color * alpha;
    }

    const Vec3& get(int x, int y) const {
        return pixels_[static_cast<std::size_t>(y * width_ + x)];
    }

    void line(Vec2 from, Vec2 to, Vec3 color, double radius = 1.0) {
        const double distance = length(to - from);
        const int steps = std::max(1, static_cast<int>(std::ceil(distance * 2.0)));
        for (int i = 0; i <= steps; ++i) {
            const double t = static_cast<double>(i) / steps;
            const Vec2 p = from * (1.0 - t) + to * t;
            const int xmin = static_cast<int>(std::floor(p.x - radius));
            const int xmax = static_cast<int>(std::ceil(p.x + radius));
            const int ymin = static_cast<int>(std::floor(p.y - radius));
            const int ymax = static_cast<int>(std::ceil(p.y + radius));
            for (int y = ymin; y <= ymax; ++y) {
                for (int x = xmin; x <= xmax; ++x) {
                    const double dx = (x + 0.5) - p.x;
                    const double dy = (y + 0.5) - p.y;
                    const double coverage = clamp(radius + 0.75 - std::sqrt(dx * dx + dy * dy));
                    if (coverage > 0.0) blend(x, y, color, coverage);
                }
            }
        }
    }

    void write_ppm(const std::filesystem::path& path) const {
        std::filesystem::create_directories(path.parent_path());
        std::ofstream output(path, std::ios::binary);
        if (!output) throw std::runtime_error("cannot write " + path.string());
        output << "P6\n" << width_ << ' ' << height_ << "\n255\n";
        for (const Vec3& pixel : pixels_) {
            const auto encode = [](double value) {
                return static_cast<unsigned char>(std::lround(clamp(value, 0.0, 255.0)));
            };
            const std::array<unsigned char, 3> rgb{encode(pixel.x), encode(pixel.y), encode(pixel.z)};
            output.write(reinterpret_cast<const char*>(rgb.data()), 3);
        }
    }

private:
    int width_;
    int height_;
    std::vector<Vec3> pixels_;
};

inline std::filesystem::path result_directory() {
#ifdef GAMES101_RESULT_DIR
    const std::filesystem::path result(GAMES101_RESULT_DIR);
#else
    const std::filesystem::path result("results");
#endif
    std::filesystem::create_directories(result);
    return std::filesystem::absolute(result);
}

inline void write_text(const std::filesystem::path& path, const std::string& text) {
    std::filesystem::create_directories(path.parent_path());
    std::ofstream output(path);
    if (!output) throw std::runtime_error("cannot write " + path.string());
    output << text;
}

inline std::string json_number(double value, int precision = 12) {
    std::ostringstream stream;
    stream << std::setprecision(precision) << value;
    return stream.str();
}

inline std::uint64_t fnv1a64(const std::string& text) {
    std::uint64_t hash = 1469598103934665603ULL;
    for (const unsigned char byte : text) {
        hash ^= byte;
        hash *= 1099511628211ULL;
    }
    return hash;
}

}  // namespace games101
