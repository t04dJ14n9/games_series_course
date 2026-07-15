#include "CGL/CGL.h"
#include "CGL/viewer.h"

#include "application.h"
typedef uint32_t gid_t;

#include <iostream>
#include <cerrno>
#include <cstdlib>

using namespace std;
using namespace CGL;

void usage(const char *binaryName) {
  printf("Usage: %s [options] <scenefile>\n", binaryName);
  printf("Program Options:\n");
  printf("  -m  <FLOAT>            Mass per node\n");
  printf("  -g  <FLOAT> <FLOAT>    Gravity vector (x, y)\n");
  printf("  -s  <INT>              Number of steps per simulation frame\n");
  printf("  --smoke-frames <INT>   Render N frames, then exit\n");
  printf("  --screenshot <PATH>    Save the final smoke frame as PPM\n");
  printf("\n");
}

int main(int argc, char **argv) {
  AppConfig config;
  size_t smoke_frames = 0;
  string screenshot_path;

  const auto require_value = [&](int& index) -> const char* {
    if (index + 1 >= argc) return nullptr;
    return argv[++index];
  };
  for (int index = 1; index < argc; ++index) {
    const string option = argv[index];
    const char* value = require_value(index);
    if (!value) {
      cerr << "Missing value for " << option << "\n";
      return 1;
    }
    if (option == "-m") {
      config.mass = static_cast<float>(atof(value));
    } else if (option == "-s") {
      config.steps_per_frame = static_cast<float>(atoi(value));
    } else if (option == "-g") {
      if (index + 1 >= argc) {
        cerr << "Missing second gravity component\n";
        return 1;
      }
      config.gravity = Vector2D(atof(value), atof(argv[++index]));
    } else if (option == "--smoke-frames") {
      char* end = nullptr;
      errno = 0;
      const unsigned long parsed = strtoul(value, &end, 10);
      if (errno != 0 || end == value || *end != '\0' || parsed == 0) {
        cerr << "Invalid smoke frame count: " << value << "\n";
        return 1;
      }
      smoke_frames = static_cast<size_t>(parsed);
    } else if (option == "--screenshot") {
      screenshot_path = value;
    } else {
      cerr << "Unknown option: " << option << "\n";
      usage(argv[0]);
      return 1;
    }
  }
  if (!screenshot_path.empty() && smoke_frames == 0) {
    cerr << "--screenshot requires --smoke-frames\n";
    return 1;
  }

  // create application
  Application *app = new Application(config);

  // create viewer
  Viewer viewer = Viewer();

  // set renderer
  viewer.set_renderer(app);

  // init viewer
  viewer.init();

  // start viewer
  viewer.start(smoke_frames, screenshot_path);

  return 0;
}
