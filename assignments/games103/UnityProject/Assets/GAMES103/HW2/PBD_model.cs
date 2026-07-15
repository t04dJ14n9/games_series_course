using Games103;
using UnityEngine;

public class PBD_model : MonoBehaviour
{
    float t = 0.0333f;
    float damping = 0.99f;
    int[] E;
    float[] L;
    Vector3[] V;
    bool[] pinned;
    Vector3[] pinPositions;

    void Start()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        const int n = 21;
        Vector3[] X = new Vector3[n * n];
        Vector2[] UV = new Vector2[n * n];
        int[] triangles = new int[(n - 1) * (n - 1) * 6];
        for (int row = 0; row < n; ++row)
        for (int column = 0; column < n; ++column)
        {
            X[row * n + column] = new Vector3(
                5.0f - 10.0f * column / (n - 1),
                0.0f,
                5.0f - 10.0f * row / (n - 1));
            UV[row * n + column] = new Vector2(
                column / (n - 1.0f), row / (n - 1.0f));
        }
        int cell = 0;
        for (int row = 0; row < n - 1; ++row)
        for (int column = 0; column < n - 1; ++column)
        {
            triangles[cell * 6 + 0] = row * n + column;
            triangles[cell * 6 + 1] = row * n + column + 1;
            triangles[cell * 6 + 2] = (row + 1) * n + column + 1;
            triangles[cell * 6 + 3] = row * n + column;
            triangles[cell * 6 + 4] = (row + 1) * n + column + 1;
            triangles[cell * 6 + 5] = (row + 1) * n + column;
            ++cell;
        }
        mesh.vertices = X;
        mesh.triangles = triangles;
        mesh.uv = UV;
        mesh.RecalculateNormals();

        BuildEdges(triangles, X);
        V = new Vector3[X.Length];
        pinned = new bool[X.Length];
        pinned[0] = true;
        pinned[20] = true;
        pinPositions = (Vector3[])X.Clone();
    }

    void BuildEdges(int[] triangles, Vector3[] positions)
    {
        int[] candidates = new int[triangles.Length * 2];
        for (int index = 0; index < triangles.Length; index += 3)
        {
            candidates[index * 2 + 0] = triangles[index + 0];
            candidates[index * 2 + 1] = triangles[index + 1];
            candidates[index * 2 + 2] = triangles[index + 1];
            candidates[index * 2 + 3] = triangles[index + 2];
            candidates[index * 2 + 4] = triangles[index + 2];
            candidates[index * 2 + 5] = triangles[index + 0];
        }
        for (int index = 0; index < candidates.Length; index += 2)
            if (candidates[index] > candidates[index + 1])
                Swap(ref candidates[index], ref candidates[index + 1]);
        Quick_Sort(ref candidates, 0, candidates.Length / 2 - 1);

        int edgeCount = 0;
        for (int index = 0; index < candidates.Length; index += 2)
            if (index == 0 || candidates[index] != candidates[index - 2]
                || candidates[index + 1] != candidates[index - 1])
                ++edgeCount;
        E = new int[edgeCount * 2];
        for (int index = 0, edge = 0; index < candidates.Length; index += 2)
            if (index == 0 || candidates[index] != candidates[index - 2]
                || candidates[index + 1] != candidates[index - 1])
            {
                E[edge * 2] = candidates[index];
                E[edge * 2 + 1] = candidates[index + 1];
                ++edge;
            }
        L = new float[edgeCount];
        for (int edge = 0; edge < edgeCount; ++edge)
            L[edge] = (positions[E[2 * edge]] - positions[E[2 * edge + 1]]).magnitude;
    }

    void Quick_Sort(ref int[] values, int left, int right)
    {
        if (left >= right) return;
        int pivot = Quick_Sort_Partition(ref values, left, right);
        Quick_Sort(ref values, left, pivot - 1);
        Quick_Sort(ref values, pivot + 1, right);
    }

    int Quick_Sort_Partition(ref int[] values, int left, int right)
    {
        int pivot0 = values[left * 2];
        int pivot1 = values[left * 2 + 1];
        int i = left;
        int j = right + 1;
        while (true)
        {
            do ++i;
            while (i <= right && (values[i * 2] < pivot0
                || values[i * 2] == pivot0 && values[i * 2 + 1] <= pivot1));
            do --j;
            while (values[j * 2] > pivot0
                || values[j * 2] == pivot0 && values[j * 2 + 1] > pivot1);
            if (i >= j) break;
            Swap(ref values[i * 2], ref values[j * 2]);
            Swap(ref values[i * 2 + 1], ref values[j * 2 + 1]);
        }
        Swap(ref values[left * 2], ref values[j * 2]);
        Swap(ref values[left * 2 + 1], ref values[j * 2 + 1]);
        return j;
    }

    void Swap(ref int left, ref int right)
    {
        int temporary = left;
        left = right;
        right = temporary;
    }

    void Strain_Limiting()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] positions = mesh.vertices;
        Games103Physics.ProjectDistanceConstraints(
            positions, V, E, L, pinned, 1, t, 0.2f);
        mesh.vertices = positions;
    }

    void Collision_Handling()
    {
        GameObject sphere = GameObject.Find("Sphere");
        if (sphere == null) return;
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] positions = mesh.vertices;
        Vector3 center = transform.InverseTransformPoint(sphere.transform.position);
        Games103Physics.ProjectSphere(positions, V, pinned, center, 2.7f, t);
        mesh.vertices = positions;
    }

    void Update()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] positions = mesh.vertices;
        for (int index = 0; index < positions.Length; ++index)
        {
            if (pinned[index])
            {
                positions[index] = pinPositions[index];
                V[index] = Vector3.zero;
                continue;
            }
            V[index] *= damping;
            V[index] += new Vector3(0.0f, -9.8f, 0.0f) * t;
            positions[index] += V[index] * t;
        }
        mesh.vertices = positions;
        for (int iteration = 0; iteration < 32; ++iteration) Strain_Limiting();
        Collision_Handling();
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }
}
