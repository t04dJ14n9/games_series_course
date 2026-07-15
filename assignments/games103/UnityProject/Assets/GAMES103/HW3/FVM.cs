using System;
using System.Globalization;
using System.IO;
using UnityEngine;

public class FVM : MonoBehaviour
{
    float dt = 0.003f;
    float mass = 1.0f;
    float stiffness_0 = 20000.0f;
    float stiffness_1 = 5000.0f;
    float damp = 0.999f;

    int[] Tet;
    int tet_number;
    Vector3[] Force;
    Vector3[] V;
    Vector3[] X;
    Vector3[] X_rest;
    int number;
    Matrix4x4[] inv_Dm;

    // Velocity neighborhood accumulated directly from tetrahedra, so no
    // separate adjacency data structure is needed for Laplacian smoothing.
    Vector3[] V_sum;
    int[] V_num;

    void Start()
    {
        string directory = Path.Combine(Application.dataPath, "GAMES103", "HW3");
        ReadTetrahedra(Path.Combine(directory, "house2.ele"));
        ReadVertices(Path.Combine(directory, "house2.node"));
        X_rest = (Vector3[])X.Clone();
        BuildDisplayMesh();

        V = new Vector3[number];
        Force = new Vector3[number];
        V_sum = new Vector3[number];
        V_num = new int[number];
        inv_Dm = new Matrix4x4[tet_number];
        for (int tet = 0; tet < tet_number; ++tet)
        {
            Matrix4x4 restMatrix = Build_Edge_Matrix(tet);
            if (Mathf.Abs(Determinant3(restMatrix)) <= 1e-10f)
                throw new InvalidDataException("degenerate tetrahedron " + tet);
            inv_Dm[tet] = restMatrix.inverse;
        }
    }

    void ReadTetrahedra(string path)
    {
        string[] tokens = File.ReadAllText(path).Split(
            new[] { ' ', '\t', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
        tet_number = int.Parse(tokens[0], CultureInfo.InvariantCulture);
        Tet = new int[tet_number * 4];
        for (int tet = 0; tet < tet_number; ++tet)
        for (int corner = 0; corner < 4; ++corner)
            Tet[tet * 4 + corner] = int.Parse(
                tokens[tet * 5 + 4 + corner], CultureInfo.InvariantCulture) - 1;
    }

    void ReadVertices(string path)
    {
        string[] tokens = File.ReadAllText(path).Split(
            new[] { ' ', '\t', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
        number = int.Parse(tokens[0], CultureInfo.InvariantCulture);
        X = new Vector3[number];
        for (int index = 0; index < number; ++index)
        {
            X[index].x = float.Parse(tokens[index * 5 + 5], CultureInfo.InvariantCulture) * 0.4f;
            X[index].y = float.Parse(tokens[index * 5 + 6], CultureInfo.InvariantCulture) * 0.4f;
            X[index].z = float.Parse(tokens[index * 5 + 7], CultureInfo.InvariantCulture) * 0.4f;
        }
        Vector3 center = Vector3.zero;
        for (int index = 0; index < number; ++index) center += X[index];
        center /= number;
        for (int index = 0; index < number; ++index)
        {
            X[index] -= center;
            float temporary = X[index].y;
            X[index].y = X[index].z;
            X[index].z = temporary;
        }
    }

    void BuildDisplayMesh()
    {
        Vector3[] vertices = new Vector3[tet_number * 12];
        int vertex = 0;
        for (int tet = 0; tet < tet_number; ++tet)
        {
            vertices[vertex++] = X[Tet[tet * 4 + 0]];
            vertices[vertex++] = X[Tet[tet * 4 + 2]];
            vertices[vertex++] = X[Tet[tet * 4 + 1]];
            vertices[vertex++] = X[Tet[tet * 4 + 0]];
            vertices[vertex++] = X[Tet[tet * 4 + 3]];
            vertices[vertex++] = X[Tet[tet * 4 + 2]];
            vertices[vertex++] = X[Tet[tet * 4 + 0]];
            vertices[vertex++] = X[Tet[tet * 4 + 1]];
            vertices[vertex++] = X[Tet[tet * 4 + 3]];
            vertices[vertex++] = X[Tet[tet * 4 + 1]];
            vertices[vertex++] = X[Tet[tet * 4 + 2]];
            vertices[vertex++] = X[Tet[tet * 4 + 3]];
        }
        int[] triangles = new int[tet_number * 12];
        for (int index = 0; index < triangles.Length; ++index) triangles[index] = index;
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        mesh.vertices = vertices;
        mesh.triangles = triangles;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }

    Matrix4x4 Build_Edge_Matrix(int tet)
    {
        int first = Tet[tet * 4];
        Matrix4x4 matrix = Matrix4x4.zero;
        for (int column = 0; column < 3; ++column)
        {
            Vector3 edge = X[Tet[tet * 4 + column + 1]] - X[first];
            matrix.SetColumn(column, new Vector4(edge.x, edge.y, edge.z, 0.0f));
        }
        matrix.m33 = 1.0f;
        return matrix;
    }

    void AccumulateElasticForces(int tet)
    {
        Matrix4x4 deformationGradient = Build_Edge_Matrix(tet) * inv_Dm[tet];
        Matrix4x4 rightCauchyGreen = deformationGradient.transpose * deformationGradient;
        Matrix4x4 greenStrain = Matrix4x4.zero;
        for (int row = 0; row < 3; ++row)
        for (int column = 0; column < 3; ++column)
            greenStrain[row, column] = 0.5f * (
                rightCauchyGreen[row, column] - (row == column ? 1.0f : 0.0f));
        greenStrain.m33 = 1.0f;

        float trace = greenStrain.m00 + greenStrain.m11 + greenStrain.m22;
        Matrix4x4 secondPiola = Matrix4x4.zero;
        for (int row = 0; row < 3; ++row)
        for (int column = 0; column < 3; ++column)
            secondPiola[row, column] = 2.0f * stiffness_1 * greenStrain[row, column]
                + (row == column ? stiffness_0 * trace : 0.0f);
        secondPiola.m33 = 1.0f;

        Matrix4x4 firstPiola = deformationGradient * secondPiola;
        Matrix4x4 forceMatrix = firstPiola * inv_Dm[tet].transpose;
        Matrix4x4 restMatrix = inv_Dm[tet].inverse;
        float volume = Mathf.Abs(Determinant3(restMatrix)) / 6.0f;
        Vector3 f1 = -volume * Column3(forceMatrix, 0);
        Vector3 f2 = -volume * Column3(forceMatrix, 1);
        Vector3 f3 = -volume * Column3(forceMatrix, 2);
        Vector3 f0 = -(f1 + f2 + f3);
        Force[Tet[tet * 4 + 0]] += f0;
        Force[Tet[tet * 4 + 1]] += f1;
        Force[Tet[tet * 4 + 2]] += f2;
        Force[Tet[tet * 4 + 3]] += f3;
    }

    void SmoothVelocities()
    {
        Array.Clear(V_sum, 0, V_sum.Length);
        Array.Clear(V_num, 0, V_num.Length);
        for (int tet = 0; tet < tet_number; ++tet)
        for (int local = 0; local < 4; ++local)
        {
            int vertex = Tet[tet * 4 + local];
            for (int neighbor = 0; neighbor < 4; ++neighbor)
            {
                if (neighbor == local) continue;
                V_sum[vertex] += V[Tet[tet * 4 + neighbor]];
                ++V_num[vertex];
            }
        }
        for (int index = 0; index < number; ++index)
            if (V_num[index] > 0)
                V[index] = 0.9f * V[index] + 0.1f * V_sum[index] / V_num[index];
    }

    void _Update()
    {
        if (Input.GetKeyDown(KeyCode.Space))
            for (int index = 0; index < number; ++index) V[index].y += 0.2f;

        for (int index = 0; index < number; ++index)
            Force[index] = mass * new Vector3(0.0f, -9.8f, 0.0f);
        for (int tet = 0; tet < tet_number; ++tet) AccumulateElasticForces(tet);
        for (int index = 0; index < number; ++index)
            V[index] = (V[index] + dt * Force[index] / mass) * damp;
        SmoothVelocities();

        const float floorHeight = -3.0f;
        for (int index = 0; index < number; ++index)
        {
            X[index] += dt * V[index];
            if (X[index].y < floorHeight)
            {
                X[index].y = floorHeight;
                if (V[index].y < 0.0f) V[index].y *= -0.5f;
                V[index].x *= 0.8f;
                V[index].z *= 0.8f;
            }
        }
    }

    void Update()
    {
        for (int substep = 0; substep < 10; ++substep) _Update();
        BuildDisplayMesh();
    }

    static float Determinant3(Matrix4x4 matrix)
    {
        return matrix.m00 * (matrix.m11 * matrix.m22 - matrix.m12 * matrix.m21)
            - matrix.m01 * (matrix.m10 * matrix.m22 - matrix.m12 * matrix.m20)
            + matrix.m02 * (matrix.m10 * matrix.m21 - matrix.m11 * matrix.m20);
    }

    static Vector3 Column3(Matrix4x4 matrix, int column)
    {
        return new Vector3(matrix[0, column], matrix[1, column], matrix[2, column]);
    }
}
