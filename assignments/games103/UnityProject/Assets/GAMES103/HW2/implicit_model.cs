using Games103;
using UnityEngine;

public class implicit_model : MonoBehaviour
{
    float t = 0.0333f;
    float mass = 1.0f;
    float damping = 0.99f;
    float rho = 0.995f;
    float spring_k = 8000.0f;
    int[] E;
    float[] L;
    Vector3[] V;
    float[] masses;
    bool[] pinned;
    Vector3[] pinPositions;

    void Start()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        const int n = 21;
        Vector3[] positions = new Vector3[n * n];
        Vector2[] uv = new Vector2[n * n];
        int[] triangles = new int[(n - 1) * (n - 1) * 6];
        for (int row = 0; row < n; ++row)
        for (int column = 0; column < n; ++column)
        {
            positions[row * n + column] = new Vector3(
                5.0f - 10.0f * column / (n - 1),
                0.0f,
                5.0f - 10.0f * row / (n - 1));
            uv[row * n + column] = new Vector2(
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
        mesh.vertices = positions;
        mesh.triangles = triangles;
        mesh.uv = uv;
        mesh.RecalculateNormals();

        BuildEdges(triangles, positions);
        V = new Vector3[positions.Length];
        masses = new float[positions.Length];
        pinned = new bool[positions.Length];
        for (int index = 0; index < masses.Length; ++index) masses[index] = mass;
        pinned[0] = true;
        pinned[20] = true;
        pinPositions = (Vector3[])positions.Clone();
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

    void Get_Gradient(Vector3[] positions, Vector3[] predicted, float step, Vector3[] gradient)
    {
        Vector3[] computed = Games103Physics.ClothGradient(
            positions,
            predicted,
            E,
            L,
            masses,
            step,
            spring_k,
            new Vector3(0.0f, -9.8f, 0.0f));
        for (int index = 0; index < gradient.Length; ++index)
            gradient[index] = computed[index];
    }

    void Update()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] positions = mesh.vertices;
        Vector3[] predicted = new Vector3[positions.Length];
        for (int index = 0; index < positions.Length; ++index)
        {
            if (pinned[index])
            {
                positions[index] = pinPositions[index];
                predicted[index] = pinPositions[index];
                V[index] = Vector3.zero;
                continue;
            }
            V[index] *= damping;
            predicted[index] = positions[index] + t * V[index];
            positions[index] = predicted[index];
        }

        Vector3[] previousIteration = (Vector3[])positions.Clone();
        Vector3[] gradient = new Vector3[positions.Length];
        float inverseDiagonal = 1.0f / (mass / (t * t) + 4.0f * spring_k);
        float omega = 1.0f;
        for (int iteration = 0; iteration < 32; ++iteration)
        {
            Get_Gradient(positions, predicted, t, gradient);
            Vector3[] oldIteration = (Vector3[])positions.Clone();
            if (iteration == 1) omega = 2.0f / (2.0f - rho * rho);
            else if (iteration > 1) omega = 4.0f / (4.0f - rho * rho * omega);
            for (int index = 0; index < positions.Length; ++index)
            {
                if (pinned[index])
                {
                    positions[index] = pinPositions[index];
                    continue;
                }
                Vector3 candidate = positions[index] - inverseDiagonal * gradient[index];
                positions[index] = iteration == 0
                    ? candidate
                    : omega * candidate + (1.0f - omega) * previousIteration[index];
            }
            previousIteration = oldIteration;
        }

        for (int index = 0; index < positions.Length; ++index)
        {
            if (pinned[index])
            {
                positions[index] = pinPositions[index];
                V[index] = Vector3.zero;
            }
            else
            {
                V[index] += (positions[index] - predicted[index]) / t;
            }
        }
        mesh.vertices = positions;
        Collision_Handling();
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }
}
