//
// Created by Göksu Güvendiren on 2019-05-14.
//

#include "Scene.hpp"


void Scene::buildBVH() {
    printf(" - Generating BVH...\n\n");
    this->bvh = new BVHAccel(objects, 1, BVHAccel::SplitMethod::NAIVE);
}

Intersection Scene::intersect(const Ray &ray) const
{
    return this->bvh->Intersect(ray);
}

void Scene::sampleLight(Intersection &pos, float &pdf) const
{
    float emit_area_sum = 0;
    for (uint32_t k = 0; k < objects.size(); ++k) {
        if (objects[k]->hasEmit()){
            emit_area_sum += objects[k]->getArea();
        }
    }
    if (emit_area_sum <= 0.0f) {
        pdf = 0.0f;
        return;
    }
    const float total_emit_area = emit_area_sum;
    float p = get_random_float() * emit_area_sum;
    emit_area_sum = 0;
    for (uint32_t k = 0; k < objects.size(); ++k) {
        if (objects[k]->hasEmit()){
            emit_area_sum += objects[k]->getArea();
            if (p <= emit_area_sum){
                objects[k]->Sample(pos, pdf);
                pdf *= objects[k]->getArea() / total_emit_area;
                break;
            }
        }
    }
}

bool Scene::trace(
        const Ray &ray,
        const std::vector<Object*> &objects,
        float &tNear, uint32_t &index, Object **hitObject)
{
    *hitObject = nullptr;
    for (uint32_t k = 0; k < objects.size(); ++k) {
        float tNearK = kInfinity;
        uint32_t indexK;
        Vector2f uvK;
        if (objects[k]->intersect(ray, tNearK, indexK) && tNearK < tNear) {
            *hitObject = objects[k];
            tNear = tNearK;
            index = indexK;
        }
    }


    return (*hitObject != nullptr);
}

// Implementation of Path Tracing
Vector3f Scene::castRay(const Ray &ray, int depth) const
{
    const Intersection hit = intersect(ray);
    if (!hit.happened) return Vector3f(0.0f);
    if (hit.m->hasEmission()) return hit.m->getEmission();

    Vector3f direct(0.0f);
    Intersection light;
    float light_pdf = 0.0f;
    sampleLight(light, light_pdf);
    if (light_pdf > EPSILON) {
        const Vector3f offset = light.coords - hit.coords;
        const float distance_squared = dotProduct(offset, offset);
        const Vector3f direction = normalize(offset);
        const Intersection blocker = intersect(Ray(hit.coords + hit.normal * EPSILON, direction));
        if (blocker.happened && (blocker.coords - light.coords).norm() < 0.01f) {
            const float surface_cosine = std::max(0.0f, dotProduct(direction, hit.normal));
            const float light_cosine = std::max(0.0f, dotProduct(-direction, light.normal));
            direct = light.emit * hit.m->eval(-ray.direction, direction, hit.normal) *
                     (surface_cosine * light_cosine / (distance_squared * light_pdf));
        }
    }

    Vector3f indirect(0.0f);
    if (depth < 64 && get_random_float() < RussianRoulette) {
        const Vector3f direction = normalize(hit.m->sample(-ray.direction, hit.normal));
        const float pdf = hit.m->pdf(-ray.direction, direction, hit.normal);
        if (pdf > EPSILON) {
            const float cosine = std::max(0.0f, dotProduct(direction, hit.normal));
            indirect = castRay(Ray(hit.coords + hit.normal * EPSILON, direction), depth + 1) *
                       hit.m->eval(-ray.direction, direction, hit.normal) *
                       (cosine / (pdf * RussianRoulette));
        }
    }
    return direct + indirect;
}
