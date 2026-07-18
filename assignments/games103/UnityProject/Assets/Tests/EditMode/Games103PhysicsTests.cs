using Games103;
using NUnit.Framework;
using UnityEngine;

namespace Games103.Tests
{
    public class Games103PhysicsTests
    {
        [Test]
        public void RigidIntegrationAndContactMatchFixedOracle()
        {
            RigidState state = new RigidState
            {
                Position = new Vector3(0.0f, 0.6f, 0.0f),
                Orientation = Quaternion.identity,
                LinearVelocity = new Vector3(1.0f, 2.0f, 3.0f),
                AngularVelocity = new Vector3(0.0f, 0.0f, Mathf.PI)
            };
            state = Games103Physics.IntegrateRigid(
                state, 0.1f, new Vector3(0.0f, -9.81f, 0.0f), 1.0f, 1.0f, true);
            Assert.That(state.LinearVelocity.y, Is.EqualTo(1.019f).Within(1e-5f));
            Assert.That(state.Position.y, Is.EqualTo(0.7019f).Within(1e-5f));
            Assert.That(Quaternion.Angle(state.Orientation, Quaternion.AngleAxis(18.0f, Vector3.forward)), Is.LessThan(1e-4f));

            Matrix4x4 inertia = Matrix4x4.identity;
            inertia.m00 = inertia.m11 = inertia.m22 = 0.5f;
            ContactResult contact = Games103Physics.ResolvePlaneContact(
                new[] { new Vector3(0.5f, -0.5f, 0.0f), new Vector3(0.5f, 0.5f, 0.0f) },
                new Vector3(0.0f, 0.4f, 0.0f),
                Quaternion.identity,
                new Vector3(0.0f, -2.0f, 0.0f),
                Vector3.zero,
                2.0f,
                inertia,
                Vector3.up,
                0.0f,
                0.5f);
            Assert.That(contact.ContactCount, Is.EqualTo(1));
            Assert.That(contact.NormalImpulse, Is.GreaterThan(0.0f));
            Vector3 arm = contact.ContactPoint - new Vector3(0.0f, 0.4f, 0.0f);
            Assert.That((contact.LinearVelocity + Vector3.Cross(contact.AngularVelocity, arm)).y, Is.GreaterThanOrEqualTo(0.9999f));
        }

        [Test]
        public void ShapeMatchingRecoversKnownRigidPose()
        {
            Vector3[] rest = {
                new Vector3(-1.0f, 0.0f, 0.0f),
                new Vector3(1.0f, 0.0f, 0.0f),
                new Vector3(0.0f, -1.0f, 0.0f),
                new Vector3(0.0f, 1.0f, 0.0f),
                new Vector3(0.0f, 0.0f, 1.0f),
                new Vector3(0.0f, 0.0f, -1.0f)
            };
            Quaternion expectedRotation = Quaternion.AngleAxis(37.0f, new Vector3(1.0f, 2.0f, -0.5f).normalized);
            Vector3 expectedCenter = new Vector3(2.0f, -1.0f, 0.75f);
            Vector3[] positions = new Vector3[rest.Length];
            for (int index = 0; index < rest.Length; ++index)
                positions[index] = expectedRotation * rest[index] + expectedCenter;

            Games103Physics.ShapeMatchPose(positions, rest, out Vector3 center, out Quaternion rotation);
            Assert.That((center - expectedCenter).magnitude, Is.LessThan(1e-5f));
            Assert.That(Quaternion.Angle(rotation, expectedRotation), Is.LessThan(2e-3f));
        }

        [Test]
        public void ClothGradientAndProjectionPreservePins()
        {
            Vector3[] positions = {
                new Vector3(0, 1, 0), new Vector3(1, 1, 0),
                new Vector3(0, 0, 0), new Vector3(1.05f, -0.02f, 0.03f)
            };
            Vector3[] predicted = (Vector3[])positions.Clone();
            int[] edges = { 0, 1, 0, 2, 1, 3, 2, 3, 0, 3, 1, 2 };
            float[] rest = {
                1.0f, 1.0f, 1.0f, 1.0f, Mathf.Sqrt(2.0f), Mathf.Sqrt(2.0f)
            };
            float[] masses = { 1, 1, 1, 1 };
            Vector3[] gradient = Games103Physics.ClothGradient(
                positions, predicted, edges, rest, masses, 0.02f, 80.0f, new Vector3(0, -9.81f, 0));
            Assert.That(gradient.Length, Is.EqualTo(positions.Length));
            Assert.That(float.IsFinite(gradient[3].magnitude), Is.True);
            bool[] pinned = { true, true, false, false };
            Vector3 pin0 = positions[0];
            Vector3 pin1 = positions[1];
            Vector3[] projectionVelocity = new Vector3[positions.Length];
            Games103Physics.ProjectDistanceConstraints(
                positions, projectionVelocity, edges, rest, pinned, 64, 0.02f, 0.2f);
            Assert.That((positions[0] - pin0).magnitude, Is.LessThan(1e-7f));
            Assert.That((positions[1] - pin1).magnitude, Is.LessThan(1e-7f));
            for (int edge = 0; edge < rest.Length; ++edge)
                Assert.That((positions[edges[2 * edge]] - positions[edges[2 * edge + 1]]).magnitude / rest[edge], Is.LessThan(1.08f));

            float epsilon = 1e-3f;
            Vector3[] plus = (Vector3[])positions.Clone();
            Vector3[] minus = (Vector3[])positions.Clone();
            plus[3].x += epsilon;
            minus[3].x -= epsilon;
            float numerical = (
                Games103Physics.ClothObjective(plus, predicted, edges, rest, masses, 0.02f, 80.0f, new Vector3(0, -9.81f, 0))
                - Games103Physics.ClothObjective(minus, predicted, edges, rest, masses, 0.02f, 80.0f, new Vector3(0, -9.81f, 0)))
                / (2.0f * epsilon);
            Vector3[] checkedGradient = Games103Physics.ClothGradient(
                positions, predicted, edges, rest, masses, 0.02f, 80.0f, new Vector3(0, -9.81f, 0));
            Assert.That(checkedGradient[3].x, Is.EqualTo(numerical).Within(2e-2f));

            Vector3[] velocities = new Vector3[positions.Length];
            positions[2] = Vector3.zero;
            Games103Physics.ProjectSphere(positions, velocities, pinned, Vector3.zero, 0.75f, 0.02f);
            Assert.That(positions[2].magnitude, Is.EqualTo(0.75f).Within(1e-5f));
            Assert.That(velocities[2].magnitude, Is.GreaterThan(0.0f));

            Vector3[] handoutProbe = { Vector3.zero, new Vector3(2.0f, 0.0f, 0.0f) };
            Vector3[] handoutVelocity = { Vector3.zero, Vector3.zero };
            Games103Physics.ProjectDistanceConstraints(
                handoutProbe,
                handoutVelocity,
                new[] { 0, 1 },
                new[] { 1.0f },
                new[] { false, false },
                1,
                1.0f,
                0.2f);
            Assert.That(handoutProbe[0].x, Is.EqualTo(5.0f / 12.0f).Within(1e-6f));
            Assert.That(handoutProbe[1].x, Is.EqualTo(19.0f / 12.0f).Within(1e-6f));
            Assert.That(handoutVelocity[0].x, Is.EqualTo(5.0f / 12.0f).Within(1e-6f));
            Assert.That(handoutVelocity[1].x, Is.EqualTo(-5.0f / 12.0f).Within(1e-6f));
        }

        [Test]
        public void StvkIsZeroAtRestAndUnderRigidRotation()
        {
            Vector3[] rest = {
                Vector3.zero, Vector3.right, Vector3.up, Vector3.forward
            };
            ElasticResult atRest = Games103Physics.StvkTetrahedron(rest, rest, 40.0f, 25.0f);
            Assert.That(Mathf.Abs(atRest.Energy), Is.LessThan(1e-7f));
            Quaternion rotation = Quaternion.AngleAxis(35.0f, Vector3.forward);
            Vector3[] rigid = new Vector3[4];
            for (int index = 0; index < rigid.Length; ++index)
                rigid[index] = rotation * rest[index] + new Vector3(2.0f, -1.0f, 0.5f);
            ElasticResult transformed = Games103Physics.StvkTetrahedron(rigid, rest, 40.0f, 25.0f);
            Assert.That(Mathf.Abs(transformed.Energy), Is.LessThan(2e-5f));
            Vector3 forceSum = Vector3.zero;
            foreach (Vector3 force in transformed.Forces) forceSum += force;
            Assert.That(forceSum.magnitude, Is.LessThan(1e-5f));

            Vector3[] deformed = (Vector3[])rest.Clone();
            deformed[1] += new Vector3(0.12f, 0.03f, -0.02f);
            ElasticResult elastic = Games103Physics.StvkTetrahedron(deformed, rest, 40.0f, 25.0f);
            Assert.That(elastic.Energy, Is.GreaterThan(0.0f));
            Vector3[] plus = (Vector3[])deformed.Clone();
            Vector3[] minus = (Vector3[])deformed.Clone();
            plus[1].x += 1e-3f;
            minus[1].x -= 1e-3f;
            float derivative = (
                Games103Physics.StvkTetrahedron(plus, rest, 40.0f, 25.0f).Energy
                - Games103Physics.StvkTetrahedron(minus, rest, 40.0f, 25.0f).Energy)
                / 2e-3f;
            Assert.That(elastic.Forces[1].x, Is.EqualTo(-derivative).Within(2e-2f));
        }

        [Test]
        public void WavePreservesVolumeAndConstantNeumannField()
        {
            float[,] zero = new float[33, 33];
            float[,] drop = Games103Physics.AddZeroVolumeDrop(zero, 16, 16, 1.0f);
            double sum = 0.0;
            foreach (float value in drop) sum += value;
            Assert.That(sum, Is.EqualTo(0.0).Within(1e-6));
            Assert.That(drop[16, 16], Is.EqualTo(1.0f).Within(1e-7f));
            float[,] constant = new float[9, 9];
            for (int row = 0; row < 9; ++row)
                for (int column = 0; column < 9; ++column)
                    constant[row, column] = 3.25f;
            float[,] next = Games103Physics.ShallowWave(constant, constant, 0.996f, 0.005f);
            foreach (float value in next)
                Assert.That(value, Is.EqualTo(3.25f).Within(1e-6f));

            float[,] predicted = new float[17, 17];
            float[,] low = new float[17, 17];
            bool[,] mask = new bool[17, 17];
            for (int row = 7; row <= 9; ++row)
            for (int column = 7; column <= 9; ++column)
            {
                mask[row, column] = true;
                low[row, column] = -0.2f;
            }
            WaveCouplingResult coupling = Games103Physics.CoupleBlockToWater(
                predicted, low, mask, 0.005f, 0.004f, 1e-6f, 256);
            Assert.That(coupling.Residual, Is.LessThan(1e-4f));
            Assert.That(coupling.Iterations, Is.GreaterThan(0));
            Assert.That(Mathf.Abs(coupling.Height[7, 6]), Is.GreaterThan(0.0f));

            float[,] singlePredicted = new float[5, 5];
            float[,] singleLow = new float[5, 5];
            bool[,] singleMask = new bool[5, 5];
            singleLow[2, 2] = -0.2f;
            singleMask[2, 2] = true;
            WaveCouplingResult single = Games103Physics.CoupleBlockToWater(
                singlePredicted, singleLow, singleMask, 0.005f, 0.004f, 1e-7f, 64);
            Assert.That(single.Pressure[2, 2], Is.EqualTo(10.0f).Within(1e-5f));
            Assert.That(single.Height[2, 2], Is.EqualTo(-0.0008f).Within(1e-7f));
            for (int row = 0; row < 5; ++row)
            for (int column = 0; column < 5; ++column)
                if (!singleMask[row, column])
                    Assert.That(single.Pressure[row, column], Is.EqualTo(0.0f));
        }
    }
}
