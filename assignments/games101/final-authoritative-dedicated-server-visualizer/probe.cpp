#include "games101_support.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

struct Snapshot {
    std::uint32_t sequence;
    double server_time_ms;
    games101::Vec3 position;
    games101::Vec3 velocity;
};

class SnapshotBuffer {
public:
    bool accept(Snapshot snapshot) {
        if (!snapshots.empty() && snapshot.sequence <= snapshots.back().sequence) return false;
        snapshots.push_back(snapshot);
        return true;
    }

    games101::Vec3 sample(double render_time_ms) const {
        if (snapshots.empty()) return {};
        for (std::size_t index = 1; index < snapshots.size(); ++index) {
            const Snapshot& previous = snapshots[index - 1];
            const Snapshot& next = snapshots[index];
            if (render_time_ms <= next.server_time_ms) {
                const double alpha = games101::clamp(
                    (render_time_ms - previous.server_time_ms) / (next.server_time_ms - previous.server_time_ms));
                return previous.position * (1.0 - alpha) + next.position * alpha;
            }
        }
        const Snapshot& latest = snapshots.back();
        const double extrapolation_seconds = std::min(0.1, (render_time_ms - latest.server_time_ms) / 1000.0);
        return latest.position + latest.velocity * extrapolation_seconds;
    }

    bool monotonic() const {
        for (std::size_t index = 1; index < snapshots.size(); ++index) {
            if (snapshots[index].sequence <= snapshots[index - 1].sequence) return false;
        }
        return true;
    }

    const std::vector<Snapshot>& values() const { return snapshots; }

private:
    std::vector<Snapshot> snapshots;
};

std::uint64_t replay_hash() {
    constexpr double tick_seconds = 0.05;
    double position = 0.0;
    double velocity = 0.0;
    std::ostringstream transcript;
    for (int tick = 0; tick < 120; ++tick) {
        const int input = tick < 40 ? 1 : (tick < 80 ? -1 : 0);
        velocity += input * 18.0 * tick_seconds;
        velocity *= 0.985;
        position += velocity * tick_seconds;
        transcript << tick << ':' << input << ':' << games101::json_number(position, 15) << ';';
    }
    return games101::fnv1a64(transcript.str());
}

std::filesystem::path render_timeline(const SnapshotBuffer& buffer, double predicted_before,
                                      double corrected_after) {
    constexpr int width = 800;
    constexpr int height = 450;
    games101::Image image(width, height, {13.0, 18.0, 30.0});
    const auto project = [](double time_ms, double position) {
        return games101::Vec2{70.0 + time_ms / 300.0 * 670.0, 380.0 - position / 30.0 * 300.0};
    };
    for (int grid = 0; grid <= 6; ++grid) {
        const double time = grid * 50.0;
        image.line(project(time, 0.0), project(time, 30.0), {30.0, 40.0, 58.0}, 0.35);
    }
    for (int grid = 0; grid <= 6; ++grid) {
        const double position = grid * 5.0;
        image.line(project(0.0, position), project(300.0, position), {30.0, 40.0, 58.0}, 0.35);
    }

    games101::Vec2 previous = project(0.0, 0.0);
    for (int millisecond = 5; millisecond <= 300; millisecond += 5) {
        const games101::Vec2 current = project(millisecond, millisecond * 0.1);
        image.line(previous, current, {65.0, 220.0, 130.0}, 1.2);
        previous = current;
    }
    previous = project(100.0, buffer.sample(100.0).x);
    for (int millisecond = 105; millisecond <= 200; millisecond += 5) {
        const games101::Vec2 current = project(millisecond, buffer.sample(millisecond).x);
        image.line(previous, current, {72.0, 155.0, 245.0}, 1.15);
        previous = current;
    }
    previous = project(200.0, buffer.sample(200.0).x);
    for (int millisecond = 205; millisecond <= 300; millisecond += 5) {
        const games101::Vec2 current = project(millisecond, buffer.sample(millisecond).x);
        image.line(previous, current, {245.0, 165.0, 68.0}, 1.15);
        previous = current;
    }
    for (const Snapshot& snapshot : buffer.values()) {
        const games101::Vec2 point = project(snapshot.server_time_ms, snapshot.position.x);
        image.line({point.x - 5.0, point.y}, {point.x + 5.0, point.y}, {255.0, 255.0, 255.0}, 1.5);
        image.line({point.x, point.y - 5.0}, {point.x, point.y + 5.0}, {255.0, 255.0, 255.0}, 1.5);
    }
    image.line(project(220.0, predicted_before), project(220.0, corrected_after), {205.0, 92.0, 235.0}, 2.0);
    const games101::Vec2 late = project(230.0, 10.0);
    image.line({late.x - 6.0, late.y - 6.0}, {late.x + 6.0, late.y + 6.0}, {245.0, 75.0, 75.0}, 1.5);
    image.line({late.x + 6.0, late.y - 6.0}, {late.x - 6.0, late.y + 6.0}, {245.0, 75.0, 75.0}, 1.5);
    const auto path = games101::result_directory() / "authoritative_snapshot_timeline.ppm";
    image.write_ppm(path);
    return path;
}

int run(bool emit_json) {
    constexpr int fixed_tick_hz = 20;
    SnapshotBuffer buffer;
    const bool first_accepted = buffer.accept({1, 100.0, {10.0, 0.0, 0.0}, {100.0, 0.0, 0.0}});
    const bool second_accepted = buffer.accept({2, 200.0, {20.0, 0.0, 0.0}, {100.0, 0.0, 0.0}});
    const bool late_accepted = buffer.accept({1, 150.0, {14.5, 0.0, 0.0}, {100.0, 0.0, 0.0}});
    const games101::Vec3 interpolated = buffer.sample(150.0);
    const games101::Vec3 extrapolated = buffer.sample(250.0);

    const double authoritative_at_correction = 20.0;
    const double predicted_before = 23.5;
    const double corrected_after = predicted_before + 0.85 * (authoritative_at_correction - predicted_before);
    const double error_before = std::abs(predicted_before - authoritative_at_correction);
    const double error_after = std::abs(corrected_after - authoritative_at_correction);
    const std::uint64_t first_hash = replay_hash();
    const std::uint64_t second_hash = replay_hash();
    const auto render_path = render_timeline(buffer, predicted_before, corrected_after);

    if (!first_accepted || !second_accepted || late_accepted || !buffer.monotonic() ||
        std::abs(interpolated.x - 15.0) > 1e-12 || std::abs(extrapolated.x - 25.0) > 1e-12 ||
        error_after >= error_before || first_hash != second_hash) return 1;

    const std::string payload =
        "{\"fixed_tick_hz\":" + std::to_string(fixed_tick_hz) +
        ",\"snapshot_sequence_monotonic\":true,\"interpolated_position_at_150ms\":[" +
        games101::json_number(interpolated.x) + ",0,0],\"extrapolated_position_at_250ms\":[" +
        games101::json_number(extrapolated.x) + ",0,0],\"error_before_authoritative_correction\":" +
        games101::json_number(error_before) + ",\"error_after_authoritative_correction\":" +
        games101::json_number(error_after) + ",\"late_snapshot_discarded\":true,\"deterministic_replay_hash\":" +
        std::to_string(first_hash) + ",\"repeat_replay_hash\":" + std::to_string(second_hash) +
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
