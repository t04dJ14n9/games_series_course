using Games103;
using UnityEngine;

public class Rigid_Bunny_by_Shape_Matching : MonoBehaviour
{
    public bool launched = false;
    Vector3[] X;
    Vector3[] Q;
    Vector3[] V;
    Vector3 initialCenter;
    Quaternion initialRotation;

    const float dt = 0.015f;
    const float restitution = 0.5f;
    const float damping = 0.999f;

    void Start()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] localVertices = mesh.vertices;
        Q = (Vector3[])localVertices.Clone();
        Vector3 restCenter = Vector3.zero;
        for (int index = 0; index < Q.Length; ++index) restCenter += Q[index];
        restCenter /= Q.Length;
        for (int index = 0; index < Q.Length; ++index) Q[index] -= restCenter;

        initialCenter = transform.position + transform.rotation * restCenter;
        initialRotation = transform.rotation;
        X = new Vector3[Q.Length];
        V = new Vector3[Q.Length];
        for (int index = 0; index < Q.Length; ++index)
            X[index] = initialRotation * Q[index] + initialCenter;
        Update_Mesh(initialCenter, Matrix4x4.Rotate(initialRotation), 0.0f);
        transform.position = Vector3.zero;
        transform.rotation = Quaternion.identity;
    }

    void ResetParticles()
    {
        launched = false;
        for (int index = 0; index < Q.Length; ++index)
        {
            X[index] = initialRotation * Q[index] + initialCenter;
            V[index] = Vector3.zero;
        }
        Update_Mesh(initialCenter, Matrix4x4.Rotate(initialRotation), 0.0f);
    }

    // Update mesh positions to the rigid goal and feed the projection back into velocity.
    void Update_Mesh(Vector3 center, Matrix4x4 rotation, float inverseDt)
    {
        for (int index = 0; index < Q.Length; ++index)
        {
            Vector3 goal = rotation.MultiplyVector(Q[index]) + center;
            if (inverseDt > 0.0f) V[index] += (goal - X[index]) * inverseDt;
            X[index] = goal;
        }
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        mesh.vertices = X;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }

    void ResolveParticlePlane(Vector3 point, Vector3 normal)
    {
        normal.Normalize();
        for (int index = 0; index < X.Length; ++index)
        {
            float distance = Vector3.Dot(X[index] - point, normal);
            if (distance >= 0.0f) continue;
            X[index] -= distance * normal;
            float normalSpeed = Vector3.Dot(V[index], normal);
            if (normalSpeed < 0.0f)
            {
                Vector3 normalVelocity = normalSpeed * normal;
                Vector3 tangentVelocity = V[index] - normalVelocity;
                V[index] = 0.98f * tangentVelocity - restitution * normalVelocity;
            }
        }
    }

    void Collision(float inverseDt)
    {
        ResolveParticlePlane(new Vector3(0.0f, 0.01f, 0.0f), Vector3.up);
        ResolveParticlePlane(new Vector3(2.0f, 0.0f, 0.0f), Vector3.left);
    }

    void Update()
    {
        if (Input.GetKeyDown(KeyCode.R)) ResetParticles();
        if (Input.GetKeyDown(KeyCode.L))
        {
            for (int index = 0; index < V.Length; ++index)
                V[index] = new Vector3(5.0f, 2.0f, 0.0f);
            launched = true;
        }

        if (launched)
        {
            for (int index = 0; index < V.Length; ++index)
            {
                V[index] = (V[index] + new Vector3(0.0f, -9.8f, 0.0f) * dt) * damping;
                X[index] += V[index] * dt;
            }
        }
        Collision(1.0f / dt);

        Games103Physics.ShapeMatchPose(X, Q, out Vector3 center, out Quaternion rotation);
        Update_Mesh(center, Matrix4x4.Rotate(rotation), 1.0f / dt);
    }
}
