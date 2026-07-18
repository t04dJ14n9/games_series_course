#include <iostream>
#include <vector>

#include "CGL/vector2D.h"

#include "mass.h"
#include "rope.h"
#include "spring.h"

namespace CGL {

    Rope::Rope(Vector2D start, Vector2D end, int num_nodes, float node_mass, float k, vector<int> pinned_nodes)
    {
        const Vector2D spacing = (end - start) / static_cast<double>(num_nodes - 1);
        for (int index = 0; index < num_nodes; ++index) {
            masses.push_back(new Mass(start + spacing * index, node_mass, false));
            if (index > 0) springs.push_back(new Spring(masses[index - 1], masses[index], k));
        }
        for (const int index : pinned_nodes) {
            if (index >= 0 && index < static_cast<int>(masses.size())) masses[index]->pinned = true;
        }
    }

    void Rope::simulateEuler(float delta_t, Vector2D gravity)
    {
        for (auto &s : springs)
        {
            const Vector2D displacement = s->m2->position - s->m1->position;
            const double length = displacement.norm();
            if (length > 1e-12) {
                const Vector2D force = displacement / length * (s->k * (length - s->rest_length));
                s->m1->forces += force;
                s->m2->forces -= force;
            }
        }

        for (auto &m : masses)
        {
            if (!m->pinned)
            {
                m->forces += gravity * m->mass;
                // Explicit Euler alternative (kept for assignment comparison):
                // m->position += m->velocity * delta_t;
                // m->velocity += m->forces / m->mass * delta_t;

                // Selected path: damped semi-implicit Euler updates velocity first.
                m->velocity += m->forces / m->mass * delta_t;
                m->velocity *= std::exp(-0.01 * delta_t);
                m->position += m->velocity * delta_t;
            }

            // Reset all forces on each mass
            m->forces = Vector2D(0, 0);
        }
    }

    void Rope::simulateVerlet(float delta_t, Vector2D gravity)
    {
        for (auto &s : springs)
        {
            const Vector2D displacement = s->m2->position - s->m1->position;
            const double length = displacement.norm();
            if (length > s->rest_length * 1.1) {
                const Vector2D correction = displacement / length * (length - s->rest_length * 1.1);
                if (s->m1->pinned && !s->m2->pinned) s->m2->position -= correction;
                else if (!s->m1->pinned && s->m2->pinned) s->m1->position += correction;
                else if (!s->m1->pinned && !s->m2->pinned) {
                    s->m1->position += correction * 0.5;
                    s->m2->position -= correction * 0.5;
                }
            }
        }

        for (auto &m : masses)
        {
            if (!m->pinned)
            {
                constexpr double damping_coefficient = 0.00005;
                Vector2D temp_position = m->position;
                m->position = m->position +
                              (m->position - m->last_position) *
                                  (1.0 - damping_coefficient) +
                              gravity * delta_t * delta_t;
                m->last_position = temp_position;
            }
        }
    }
}
