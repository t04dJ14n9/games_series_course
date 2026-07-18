#include <cmath>
#include <fstream>
#include <iostream>
#include <iterator>
#include <regex>
#include <string>
#include <vector>

#include "application.h"
#include "rope.h"

namespace {

int failures = 0;

void require(bool condition, const std::string& message) {
  if (!condition) {
    std::cerr << "FAIL: " << message << '\n';
    ++failures;
  }
}

bool close(double actual, double expected, double tolerance = 1e-10) {
  return std::abs(actual - expected) <= tolerance;
}

std::string readFile(const std::string& path) {
  std::ifstream input(path);
  require(input.good(), "could not read source contract: " + path);
  return std::string(std::istreambuf_iterator<char>(input),
                     std::istreambuf_iterator<char>());
}

void checkViewerRopeDensity(const std::string& application_source) {
  const std::regex rope_constructor(
      R"(new\s+Rope\s*\(\s*Vector2D\s*\([^)]*\)\s*,\s*Vector2D\s*\([^)]*\)\s*,\s*([0-9]+))");
  std::vector<int> node_counts;
  for (std::sregex_iterator match(application_source.begin(), application_source.end(),
                                  rope_constructor),
       end;
       match != end; ++match) {
    node_counts.push_back(std::stoi((*match)[1].str()));
  }

  require(node_counts.size() == 2,
          "application.cpp must construct exactly the Euler and Verlet viewer ropes");
  for (std::size_t index = 0; index < node_counts.size(); ++index) {
    require(node_counts[index] >= 16,
            "viewer rope " + std::to_string(index) + " has " +
                std::to_string(node_counts[index]) + " masses; assignment requires >=16");
  }
}

void checkConstructedRopeAndPinning() {
  CGL::Rope euler_rope(CGL::Vector2D(0.0, 0.0), CGL::Vector2D(19.0, 0.0),
                       20, 1.0f, 100.0f, {0, 19});
  require(euler_rope.masses.size() == 20, "Rope constructor must create every mass");
  require(euler_rope.springs.size() == 19,
          "Rope constructor must connect adjacent masses with N-1 springs");
  require(euler_rope.masses.front()->pinned && euler_rope.masses.back()->pinned,
          "requested endpoint masses must be pinned");

  const CGL::Vector2D euler_start = euler_rope.masses.front()->position;
  const CGL::Vector2D euler_end = euler_rope.masses.back()->position;
  euler_rope.simulateEuler(0.1f, CGL::Vector2D(0.0, -9.8));
  require(close(euler_rope.masses.front()->position.x, euler_start.x) &&
              close(euler_rope.masses.front()->position.y, euler_start.y) &&
              close(euler_rope.masses.back()->position.x, euler_end.x) &&
              close(euler_rope.masses.back()->position.y, euler_end.y),
          "Euler integration must not move pinned masses");

  CGL::Rope verlet_rope(CGL::Vector2D(0.0, 0.0), CGL::Vector2D(19.0, 0.0),
                        20, 1.0f, 100.0f, {0, 19});
  const CGL::Vector2D verlet_start = verlet_rope.masses.front()->position;
  const CGL::Vector2D verlet_end = verlet_rope.masses.back()->position;
  verlet_rope.simulateVerlet(0.1f, CGL::Vector2D(0.0, -9.8));
  require(close(verlet_rope.masses.front()->position.x, verlet_start.x) &&
              close(verlet_rope.masses.front()->position.y, verlet_start.y) &&
              close(verlet_rope.masses.back()->position.x, verlet_end.x) &&
              close(verlet_rope.masses.back()->position.y, verlet_end.y),
          "Verlet integration must not move pinned masses");
}

void checkSelectedEulerOrder() {
  Mass mass(CGL::Vector2D(0.0, 0.0), 1.0f, false);
  std::vector<Mass*> masses{&mass};
  std::vector<CGL::Spring*> springs;
  CGL::Rope rope(masses, springs);

  constexpr float delta_time = 0.25f;
  rope.simulateEuler(delta_time, CGL::Vector2D(0.0, -4.0));
  const double expected_velocity = -std::exp(-0.01 * delta_time);
  const double expected_position = expected_velocity * delta_time;
  require(close(mass.velocity.y, expected_velocity),
          "semi-implicit Euler must update velocity from acceleration first");
  require(close(mass.position.y, expected_position),
          "selected Euler path must advance position with the updated velocity");
  require(close(mass.forces.norm(), 0.0), "Euler must clear accumulated force");
}

void checkExactVerletDamping() {
  CGL::Rope rope(CGL::Vector2D(0.0, 0.0), CGL::Vector2D(1.0, 0.0),
                 2, 1.0f, 0.0f, {});
  for (Mass* mass : rope.masses) {
    mass->position.x += 1.0;
  }

  rope.simulateVerlet(1.0f, CGL::Vector2D(0.0, 0.0));
  require(close(rope.masses[0]->position.x, 1.99995, 1e-12) &&
              close(rope.masses[1]->position.x, 2.99995, 1e-12),
          "Verlet inertial displacement must use 1 - 0.00005 = 0.99995 damping");
}

void checkCommentedExplicitEulerAlternative(const std::string& rope_source) {
  require(rope_source.find(
              "// Explicit Euler alternative (kept for assignment comparison):") !=
              std::string::npos,
          "rope.cpp must retain the prompt-requested commented explicit-Euler alternative");
  require(rope_source.find("// m->position += m->velocity * delta_t;") !=
              std::string::npos &&
              rope_source.find(
                  "// m->velocity += m->forces / m->mass * delta_t;") !=
                  std::string::npos,
          "commented explicit Euler must show position-before-velocity ordering");
}

}  // namespace

int main() {
  const std::string application_source = readFile(HW8_APPLICATION_SOURCE);
  const std::string rope_source = readFile(HW8_ROPE_SOURCE);

  // Calling a non-OpenGL Application method guarantees this test links the real
  // copied application in addition to exercising the real Rope implementation.
  CGL::Application application(CGL::AppConfig{});
  require(application.name() == "Rope Simulator", "unexpected copied Application target");

  checkViewerRopeDensity(application_source);
  checkConstructedRopeAndPinning();
  checkSelectedEulerOrder();
  checkExactVerletDamping();
  checkCommentedExplicitEulerAlternative(rope_source);

  if (failures != 0) {
    std::cerr << failures << " HW8 assignment contract check(s) failed\n";
    return 1;
  }
  std::cout << "HW8 copied application/rope assignment contract: PASS\n";
  return 0;
}
