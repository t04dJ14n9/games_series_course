#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct Options {
    std::size_t size = 100'000'000;
    std::uint32_t seed = 20240715;
    bool json = false;
};

std::size_t parse_size(const std::string& value, const char* flag) {
    std::size_t consumed = 0;
    const auto parsed = std::stoull(value, &consumed);
    if (consumed != value.size() || parsed == 0 ||
        parsed > std::numeric_limits<std::size_t>::max()) {
        throw std::invalid_argument(std::string("invalid ") + flag + ": " + value);
    }
    return static_cast<std::size_t>(parsed);
}

Options parse_options(int argc, char** argv) {
    Options options;
    for (int index = 1; index < argc; ++index) {
        const std::string argument = argv[index];
        if (argument == "--json") {
            options.json = true;
        } else if ((argument == "--size" || argument == "--seed") && index + 1 < argc) {
            const auto parsed = parse_size(argv[++index], argument.c_str());
            if (argument == "--size") {
                options.size = parsed;
            } else if (parsed > std::numeric_limits<std::uint32_t>::max()) {
                throw std::invalid_argument("seed exceeds uint32 range");
            } else {
                options.seed = static_cast<std::uint32_t>(parsed);
            }
        } else {
            throw std::invalid_argument("unknown or incomplete argument: " + argument);
        }
    }
    return options;
}

void merge_sort(std::vector<std::int32_t>& values) {
    if (values.size() < 2) {
        return;
    }
    std::vector<std::int32_t> scratch(values.size());
    for (std::size_t width = 1; width < values.size();) {
        for (std::size_t begin = 0; begin < values.size(); begin += 2 * width) {
            const auto middle = std::min(begin + width, values.size());
            const auto end = std::min(begin + 2 * width, values.size());
            std::merge(values.begin() + static_cast<std::ptrdiff_t>(begin),
                       values.begin() + static_cast<std::ptrdiff_t>(middle),
                       values.begin() + static_cast<std::ptrdiff_t>(middle),
                       values.begin() + static_cast<std::ptrdiff_t>(end),
                       scratch.begin() + static_cast<std::ptrdiff_t>(begin));
        }
        values.swap(scratch);
        if (width > values.size() / 2) {
            break;
        }
        width *= 2;
    }
}

template <typename Function>
double elapsed_milliseconds(Function&& function) {
    const auto start = std::chrono::steady_clock::now();
    function();
    const auto end = std::chrono::steady_clock::now();
    return std::chrono::duration<double, std::milli>(end - start).count();
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const auto options = parse_options(argc, argv);
        std::mt19937 generator(options.seed);
        std::uniform_int_distribution<std::int32_t> distribution(
            std::numeric_limits<std::int32_t>::min(),
            std::numeric_limits<std::int32_t>::max());
        std::vector<std::int32_t> input(options.size);
        std::generate(input.begin(), input.end(), [&] { return distribution(generator); });

        auto custom = input;
        auto standard = input;
        const double custom_ms = elapsed_milliseconds([&] { merge_sort(custom); });
        const double standard_ms = elapsed_milliseconds([&] { std::sort(standard.begin(), standard.end()); });
        const bool custom_sorted = std::is_sorted(custom.begin(), custom.end());
        const bool standard_sorted = std::is_sorted(standard.begin(), standard.end());
        const bool equal = custom == standard;

        if (options.json) {
            std::cout << std::fixed << std::setprecision(6)
                      << "{\"size\":" << options.size
                      << ",\"seed\":" << options.seed
                      << ",\"custom_ms\":" << custom_ms
                      << ",\"standard_ms\":" << standard_ms
                      << ",\"custom_sorted\":" << (custom_sorted ? "true" : "false")
                      << ",\"standard_sorted\":" << (standard_sorted ? "true" : "false")
                      << ",\"equal\":" << (equal ? "true" : "false") << "}\n";
        } else {
            std::cout << "elements: " << options.size << "\n"
                      << "seed: " << options.seed << "\n"
                      << "custom merge sort: " << custom_ms << " ms\n"
                      << "std::sort: " << standard_ms << " ms\n"
                      << "outputs equal: " << std::boolalpha << equal << "\n";
        }
        return custom_sorted && standard_sorted && equal ? EXIT_SUCCESS : EXIT_FAILURE;
    } catch (const std::exception& exception) {
        std::cerr << "sort_benchmark: " << exception.what() << '\n';
        return EXIT_FAILURE;
    }
}
