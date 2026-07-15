#include <string>
#include <vector>

#include "render_options.hpp"

namespace {

bool parse(std::vector<std::string> arguments, RenderOptions& options)
{
    std::vector<char*> argv;
    argv.reserve(arguments.size());
    for (std::string& argument : arguments) argv.push_back(argument.data());
    std::string error;
    return parse_render_options(static_cast<int>(argv.size()), argv.data(),
                                options, error);
}

} // namespace

int main()
{
    RenderOptions defaults;
    if (defaults.width != 784 || defaults.height != 784 || defaults.spp != 16 ||
        defaults.seed != 0u || defaults.output_path != "binary.ppm")
        return 1;

    RenderOptions configured;
    if (!parse({"RaytracingOfficial", "--seed", "2026", "--width", "24",
                "--height", "20", "--spp", "2", "--output", "/tmp/a.ppm"},
               configured))
        return 2;
    if (configured.seed != 2026u || configured.width != 24 ||
        configured.height != 20 || configured.spp != 2 ||
        configured.output_path != "/tmp/a.ppm")
        return 3;

    for (const std::vector<std::string>& invalid : {
             std::vector<std::string>{"RaytracingOfficial", "--width", "0"},
             std::vector<std::string>{"RaytracingOfficial", "--height", "-1"},
             std::vector<std::string>{"RaytracingOfficial", "--spp", "0"},
             std::vector<std::string>{"RaytracingOfficial", "--seed"},
             std::vector<std::string>{"RaytracingOfficial", "--unknown", "1"},
         }) {
        RenderOptions rejected;
        if (parse(invalid, rejected)) return 4;
    }
    return 0;
}
