#include <GlfwApp.h>

#include <SceneGraph.h>
#include <Peridynamics/ElasticBody.h>
#include <ParticleSystem/StaticBoundary.h>

#include <GLPointVisualModule.h>

#include <algorithm>
#include <cstring>
#include <memory>
#include <string>

using namespace dyno;

class ControlledSceneGraph final : public SceneGraph
{
public:
    void setPaused(bool paused) { m_paused = paused; }

    void reset()
    {
        SceneGraph::reset();
        setFrameNumber(0);
    }

    void setTimeScale(float value) { m_timeScale = std::max(0.01f, value); }
    float timeScale() const { return m_timeScale; }

    void advance(float dt) override
    {
        if (!m_paused)
            SceneGraph::advance(dt * m_timeScale);
    }

private:
    bool m_paused {false};
    float m_timeScale {1.0f};
};

static std::shared_ptr<ControlledSceneGraph> createScene()
{
    auto scene = std::make_shared<ControlledSceneGraph>();
    scene->setGravity(Vec3f(0.0f, -9.81f, 0.0f));
    scene->setFrameRate(60.0f);

    auto boundary = scene->addNode(std::make_shared<StaticBoundary<DataType3f>>());
    boundary->loadCube(Vec3f(0.0f), Vec3f(1.0f), 0.005f, true);

    auto body = scene->addNode(std::make_shared<ElasticBody<DataType3f>>());
    body->connect(boundary->importParticleSystems());
    body->loadParticles(getAssetPath() + "bunny/bunny_points.obj");
    body->scale(0.8f);
    body->translate(Vec3f(0.5f, 0.25f, 0.5f));
    body->setVisible(true);

    auto renderer = std::make_shared<GLPointVisualModule>();
    renderer->setColor(Vec3f(0.15f, 0.75f, 1.0f));
    renderer->setColorMapMode(GLPointVisualModule::PER_OBJECT_SHADER);
    body->statePointSet()->connect(renderer->inPointSet());
    body->stateVelocity()->connect(renderer->inColor());
    body->graphicsPipeline()->pushModule(renderer);
    return scene;
}

int main(int argc, char** argv)
{
    bool smoke = false;
    bool paused = false;
    bool resetAtStart = false;
    float scale = 1.0f;
    for (int index = 1; index < argc; ++index)
    {
        const std::string argument(argv[index]);
        if (argument == "--smoke") smoke = true;
        else if (argument == "--paused") paused = true;
        else if (argument == "--reset") resetAtStart = true;
        else if (argument.rfind("--time-scale=", 0) == 0)
            scale = std::stof(argument.substr(std::strlen("--time-scale=")));
    }

    auto scene = createScene();
    scene->setPaused(paused);
    scene->setTimeScale(scale);
    if (resetAtStart) scene->reset();

    if (smoke)
    {
        scene->initialize();
        scene->takeOneFrame();
        return 0;
    }

    // The stock GLFW UI provides Space pause/resume and N single-step. The
    // explicit controls above additionally make reset and timeScale scriptable.
    GlfwApp app(argc, argv);
    app.setSceneGraph(scene);
    app.initialize(1024, 768);
    app.mainLoop();
    return 0;
}
