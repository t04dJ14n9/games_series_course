using System;
using Games103;
using UnityEngine;

public class wave_motion : MonoBehaviour
{
    const int size = 100;
    const float spacing = 0.1f;
    const float rate = 0.005f;
    const float gamma = 0.004f;
    const float damping = 0.996f;
    const float waveSubstep = 1.0f / 480.0f;

    float[,] old_h;
    readonly System.Random random = new System.Random(103);
    GameObject cube;
    GameObject block;
    Vector3 cube_v = Vector3.zero;
    Vector3 cube_w = Vector3.zero;

    void Start()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        mesh.Clear();
        mesh.MarkDynamic();
        Vector3[] vertices = new Vector3[size * size];
        for (int row = 0; row < size; ++row)
        for (int column = 0; column < size; ++column)
            vertices[row * size + column] = new Vector3(
                row * spacing - size * spacing * 0.5f,
                0.0f,
                column * spacing - size * spacing * 0.5f);

        int[] triangles = new int[(size - 1) * (size - 1) * 6];
        int cell = 0;
        for (int row = 0; row < size - 1; ++row)
        for (int column = 0; column < size - 1; ++column)
        {
            triangles[cell * 6 + 0] = row * size + column;
            triangles[cell * 6 + 1] = row * size + column + 1;
            triangles[cell * 6 + 2] = (row + 1) * size + column + 1;
            triangles[cell * 6 + 3] = row * size + column;
            triangles[cell * 6 + 4] = (row + 1) * size + column + 1;
            triangles[cell * 6 + 5] = (row + 1) * size + column;
            ++cell;
        }
        mesh.vertices = vertices;
        mesh.triangles = triangles;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
        old_h = new float[size, size];
        cube = GameObject.Find("Cube");
        block = GameObject.Find("Block");
    }

    void BuildBlockConstraint(
        GameObject obstacle,
        float[,] predicted,
        out float[,] lowHeight,
        out bool[,] mask)
    {
        lowHeight = new float[size, size];
        mask = new bool[size, size];
        if (obstacle == null) return;
        Renderer obstacleRenderer = obstacle.GetComponent<Renderer>();
        if (obstacleRenderer == null) return;
        Bounds bounds = obstacleRenderer.bounds;
        for (int row = 0; row < size; ++row)
        for (int column = 0; column < size; ++column)
        {
            Vector3 world = transform.TransformPoint(new Vector3(
                row * spacing - size * spacing * 0.5f,
                0.0f,
                column * spacing - size * spacing * 0.5f));
            if (world.x < bounds.min.x || world.x > bounds.max.x
                || world.z < bounds.min.z || world.z > bounds.max.z)
                continue;
            float underside = transform.InverseTransformPoint(
                new Vector3(world.x, bounds.min.y, world.z)).y;
            if (underside >= predicted[row, column]) continue;
            mask[row, column] = true;
            lowHeight[row, column] = underside;
        }
    }

    WaveCouplingResult CoupleObstacle(GameObject obstacle, float[,] predicted)
    {
        BuildBlockConstraint(obstacle, predicted, out float[,] lowHeight, out bool[,] mask);
        return Games103Physics.CoupleBlockToWater(
            predicted, lowHeight, mask, rate, gamma, 1e-5f, 128);
    }

    void Shallow_Wave(float[,] previous, float[,] height, float[,] newHeight)
    {
        float[,] predicted = Games103Physics.ShallowWave(height, previous, damping, rate);
        WaveCouplingResult cubeCoupling = CoupleObstacle(cube, predicted);
        WaveCouplingResult blockCoupling = CoupleObstacle(block, cubeCoupling.Height);
        Copy(blockCoupling.Height, newHeight);
        ApplyWaterForceToCube(cubeCoupling.Pressure);
        Copy(height, previous);
        Copy(newHeight, height);
    }

    // Experimental bonus feedback: apply virtual pressure to the first block
    // while respecting the package's mouse-drag controller.  This is intentionally
    // not presented as complete two-way rigid coupling: angular response uses a
    // scalar mass and the obstacle constraint uses an axis-aligned underside.
    void ApplyWaterForceToCube(float[,] pressure)
    {
        if (cube == null) return;
        cube_motion controller = cube.GetComponent<cube_motion>();
        if (controller != null && controller.cube_move)
        {
            cube_v = Vector3.zero;
            cube_w = Vector3.zero;
            return;
        }

        const float cubeMass = 1.0f;
        const float cellArea = spacing * spacing;
        Vector3 force = cubeMass * new Vector3(0.0f, -9.8f, 0.0f);
        Vector3 torque = Vector3.zero;
        for (int row = 0; row < size; ++row)
        for (int column = 0; column < size; ++column)
        {
            float virtualPressure = Mathf.Max(0.0f, gamma * pressure[row, column]);
            if (virtualPressure <= 0.0f) continue;
            Vector3 point = transform.TransformPoint(new Vector3(
                row * spacing - size * spacing * 0.5f,
                0.0f,
                column * spacing - size * spacing * 0.5f));
            Vector3 columnForce = 60.0f * virtualPressure * cellArea * Vector3.up;
            force += columnForce;
            torque += Vector3.Cross(point - cube.transform.position, columnForce);
        }
        cube_v = 0.999f * (cube_v + waveSubstep * force / cubeMass);
        cube_w = 0.995f * (cube_w + waveSubstep * torque / cubeMass);
        cube.transform.position += waveSubstep * cube_v;
        float angularSpeed = cube_w.magnitude;
        if (angularSpeed > 1e-7f)
            cube.transform.rotation = Quaternion.AngleAxis(
                angularSpeed * waveSubstep * Mathf.Rad2Deg,
                cube_w / angularSpeed) * cube.transform.rotation;
    }

    void Update()
    {
        Mesh mesh = GetComponent<MeshFilter>().mesh;
        Vector3[] vertices = mesh.vertices;
        float[,] height = new float[size, size];
        for (int row = 0; row < size; ++row)
        for (int column = 0; column < size; ++column)
            height[row, column] = vertices[row * size + column].y;

        if (Input.GetKeyDown(KeyCode.R))
        {
            int row = random.Next(2, size - 2);
            int column = random.Next(2, size - 2);
            float amplitude = 0.2f + 0.8f * (float)random.NextDouble();
            height = Games103Physics.AddZeroVolumeDrop(height, row, column, amplitude);
        }

        float[,] newHeight = new float[size, size];
        for (int substep = 0; substep < 8; ++substep)
            Shallow_Wave(old_h, height, newHeight);

        for (int row = 0; row < size; ++row)
        for (int column = 0; column < size; ++column)
            vertices[row * size + column].y = height[row, column];
        mesh.vertices = vertices;
        mesh.RecalculateNormals();
        mesh.RecalculateBounds();
    }

    static void Copy(float[,] source, float[,] destination)
    {
        int rows = source.GetLength(0);
        int columns = source.GetLength(1);
        for (int row = 0; row < rows; ++row)
        for (int column = 0; column < columns; ++column)
            destination[row, column] = source[row, column];
    }
}
