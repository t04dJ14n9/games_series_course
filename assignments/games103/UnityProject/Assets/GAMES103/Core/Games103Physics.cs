using System;
using UnityEngine;

namespace Games103
{
    public struct RigidState
    {
        public Vector3 Position;
        public Quaternion Orientation;
        public Vector3 LinearVelocity;
        public Vector3 AngularVelocity;
    }

    public struct ContactResult
    {
        public Vector3 LinearVelocity;
        public Vector3 AngularVelocity;
        public Vector3 ContactPoint;
        public int ContactCount;
        public float NormalImpulse;
    }

    public struct ElasticResult
    {
        public float Energy;
        public Vector3[] Forces;
    }

    public struct WaveCouplingResult
    {
        public float[,] Height;
        public float[,] Pressure;
        public float Residual;
        public int Iterations;
    }

    /// <summary>
    /// Engine-facing equivalents of the deterministic Python reference algorithms.
    /// The methods are allocation-light, input-order deterministic, and independent of
    /// GameObject state so EditMode tests can exercise the equations directly.
    /// </summary>
    public static class Games103Physics
    {
        public static RigidState IntegrateRigid(
            RigidState state,
            float dt,
            Vector3 gravity,
            float linearDecay,
            float angularDecay,
            bool launched)
        {
            if (dt <= 0.0f) throw new ArgumentOutOfRangeException(nameof(dt));
            if (launched)
            {
                state.LinearVelocity = (state.LinearVelocity + gravity * dt) * linearDecay;
                state.Position += state.LinearVelocity * dt;
            }
            float speed = state.AngularVelocity.magnitude;
            if (speed > 1e-8f)
            {
                Quaternion delta = Quaternion.AngleAxis(
                    speed * dt * Mathf.Rad2Deg,
                    state.AngularVelocity / speed);
                state.Orientation = Normalize(delta * state.Orientation);
            }
            else
            {
                state.Orientation = Normalize(state.Orientation);
            }
            state.AngularVelocity *= angularDecay;
            return state;
        }

        public static ContactResult ResolvePlaneContact(
            Vector3[] bodyVertices,
            Vector3 position,
            Quaternion orientation,
            Vector3 linearVelocity,
            Vector3 angularVelocity,
            float mass,
            Matrix4x4 bodyInertia,
            Vector3 planeNormal,
            float planeOffset,
            float restitution)
        {
            if (bodyVertices == null) throw new ArgumentNullException(nameof(bodyVertices));
            if (mass <= 0.0f) throw new ArgumentOutOfRangeException(nameof(mass));
            Vector3 normal = planeNormal.normalized;
            Vector3 contact = Vector3.zero;
            int count = 0;
            for (int index = 0; index < bodyVertices.Length; ++index)
            {
                Vector3 world = orientation * bodyVertices[index] + position;
                if (Vector3.Dot(world, normal) - planeOffset < 0.0f)
                {
                    contact += world;
                    ++count;
                }
            }
            ContactResult result = new ContactResult
            {
                LinearVelocity = linearVelocity,
                AngularVelocity = angularVelocity,
                ContactPoint = count == 0 ? Vector3.zero : contact / count,
                ContactCount = count,
                NormalImpulse = 0.0f
            };
            if (count == 0) return result;

            Matrix4x4 rotation = Matrix4x4.Rotate(orientation);
            Matrix4x4 inverseWorldInertia = (rotation * bodyInertia * rotation.transpose).inverse;
            Vector3 arm = result.ContactPoint - position;
            Vector3 contactVelocity = linearVelocity + Vector3.Cross(angularVelocity, arm);
            float normalSpeed = Vector3.Dot(contactVelocity, normal);
            if (normalSpeed >= 0.0f) return result;

            Vector3 angularTerm = Vector3.Cross(
                MultiplyDirection(inverseWorldInertia, Vector3.Cross(arm, normal)),
                arm);
            float denominator = 1.0f / mass + Vector3.Dot(normal, angularTerm);
            float impulseMagnitude = -(1.0f + restitution) * normalSpeed / denominator;
            Vector3 impulse = impulseMagnitude * normal;
            result.LinearVelocity += impulse / mass;
            result.AngularVelocity += MultiplyDirection(
                inverseWorldInertia,
                Vector3.Cross(arm, impulse));
            result.NormalImpulse = impulseMagnitude;
            return result;
        }

        /// <summary>
        /// Recover the least-squares rigid pose that maps a rest-space point cloud
        /// to the supplied particle positions.  The 4x4 symmetric Horn system is
        /// diagonalized with deterministic Jacobi rotations, avoiding an external
        /// SVD dependency and remaining stable near 180-degree rotations.
        /// </summary>
        public static void ShapeMatchPose(
            Vector3[] positions,
            Vector3[] restPositions,
            out Vector3 center,
            out Quaternion rotation)
        {
            if (positions == null || restPositions == null)
                throw new ArgumentNullException("shape-matching arrays");
            if (positions.Length != restPositions.Length || positions.Length < 3)
                throw new ArgumentException("shape matching needs equal point clouds with at least three points");

            center = Vector3.zero;
            Vector3 restCenter = Vector3.zero;
            for (int index = 0; index < positions.Length; ++index)
            {
                center += positions[index];
                restCenter += restPositions[index];
            }
            center /= positions.Length;
            restCenter /= restPositions.Length;

            float[,] covariance = new float[3, 3];
            float covarianceNorm = 0.0f;
            for (int index = 0; index < positions.Length; ++index)
            {
                Vector3 p = positions[index] - center;
                Vector3 q = restPositions[index] - restCenter;
                for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    covariance[row, column] += q[row] * p[column];
            }
            for (int row = 0; row < 3; ++row)
            for (int column = 0; column < 3; ++column)
                covarianceNorm += covariance[row, column] * covariance[row, column];
            if (covarianceNorm <= 1e-16f)
            {
                rotation = Quaternion.identity;
                return;
            }

            float a00 = covariance[0, 0];
            float a01 = covariance[0, 1];
            float a02 = covariance[0, 2];
            float a10 = covariance[1, 0];
            float a11 = covariance[1, 1];
            float a12 = covariance[1, 2];
            float a20 = covariance[2, 0];
            float a21 = covariance[2, 1];
            float a22 = covariance[2, 2];
            float trace = a00 + a11 + a22;
            float[,] horn = {
                { trace,     a12 - a21, a20 - a02, a01 - a10 },
                { a12 - a21, a00-a11-a22, a01 + a10, a02 + a20 },
                { a20 - a02, a01 + a10, -a00+a11-a22, a12 + a21 },
                { a01 - a10, a02 + a20, a12 + a21, -a00-a11+a22 }
            };
            float[] quaternion = LargestEigenvectorSymmetric4(horn);
            if (quaternion[0] < 0.0f)
                for (int index = 0; index < quaternion.Length; ++index)
                    quaternion[index] = -quaternion[index];
            rotation = Normalize(new Quaternion(
                quaternion[1], quaternion[2], quaternion[3], quaternion[0]));
        }

        public static float ClothObjective(
            Vector3[] positions,
            Vector3[] predicted,
            int[] edges,
            float[] restLengths,
            float[] masses,
            float dt,
            float stiffness,
            Vector3 gravity)
        {
            ValidateCloth(positions, predicted, edges, restLengths, masses);
            float value = 0.0f;
            float inverseDtSquared = 1.0f / (dt * dt);
            for (int index = 0; index < positions.Length; ++index)
            {
                Vector3 delta = positions[index] - predicted[index];
                value += 0.5f * masses[index] * delta.sqrMagnitude * inverseDtSquared;
                value -= masses[index] * Vector3.Dot(gravity, positions[index]);
            }
            for (int edge = 0; edge < restLengths.Length; ++edge)
            {
                float extension = (
                    positions[edges[2 * edge]] - positions[edges[2 * edge + 1]]).magnitude
                    - restLengths[edge];
                value += 0.5f * stiffness * extension * extension;
            }
            return value;
        }

        public static Vector3[] ClothGradient(
            Vector3[] positions,
            Vector3[] predicted,
            int[] edges,
            float[] restLengths,
            float[] masses,
            float dt,
            float stiffness,
            Vector3 gravity)
        {
            ValidateCloth(positions, predicted, edges, restLengths, masses);
            Vector3[] gradient = new Vector3[positions.Length];
            float inverseDtSquared = 1.0f / (dt * dt);
            for (int index = 0; index < positions.Length; ++index)
            {
                gradient[index] = masses[index]
                    * ((positions[index] - predicted[index]) * inverseDtSquared - gravity);
            }
            for (int edge = 0; edge < restLengths.Length; ++edge)
            {
                int left = edges[2 * edge];
                int right = edges[2 * edge + 1];
                Vector3 delta = positions[left] - positions[right];
                float length = delta.magnitude;
                if (length <= 1e-8f) continue;
                Vector3 spring = stiffness * (length - restLengths[edge]) * delta / length;
                gradient[left] += spring;
                gradient[right] -= spring;
            }
            return gradient;
        }

        /// <summary>
        /// Prompt-faithful Jacobi PBD projection.  Each edge proposes a pair of
        /// rest-length endpoints, the proposals are blended with selfWeight, and
        /// velocity receives the exact positional correction divided by dt.
        /// </summary>
        public static void ProjectDistanceConstraints(
            Vector3[] positions,
            Vector3[] velocities,
            int[] edges,
            float[] restLengths,
            bool[] pinned,
            int iterations,
            float dt,
            float selfWeight)
        {
            if (positions == null || velocities == null || edges == null
                || restLengths == null || pinned == null)
                throw new ArgumentNullException("cloth arrays");
            if (positions.Length != velocities.Length || positions.Length != pinned.Length
                || edges.Length != 2 * restLengths.Length)
                throw new ArgumentException("cloth array sizes disagree");
            if (dt <= 0.0f) throw new ArgumentOutOfRangeException(nameof(dt));
            if (selfWeight < 0.0f) throw new ArgumentOutOfRangeException(nameof(selfWeight));
            Vector3[] fixedPositions = (Vector3[])positions.Clone();
            for (int iteration = 0; iteration < iterations; ++iteration)
            {
                Vector3[] sums = new Vector3[positions.Length];
                int[] counts = new int[positions.Length];
                for (int edge = 0; edge < restLengths.Length; ++edge)
                {
                    int left = edges[2 * edge];
                    int right = edges[2 * edge + 1];
                    Vector3 delta = positions[left] - positions[right];
                    float length = delta.magnitude;
                    if (length <= 1e-8f) continue;
                    Vector3 midpoint = 0.5f * (positions[left] + positions[right]);
                    Vector3 halfRest = 0.5f * restLengths[edge] * delta / length;
                    sums[left] += midpoint + halfRest;
                    sums[right] += midpoint - halfRest;
                    ++counts[left];
                    ++counts[right];
                }
                for (int index = 0; index < positions.Length; ++index)
                {
                    if (pinned[index])
                    {
                        positions[index] = fixedPositions[index];
                        velocities[index] = Vector3.zero;
                        continue;
                    }
                    if (counts[index] == 0) continue;
                    Vector3 oldPosition = positions[index];
                    Vector3 projected = (selfWeight * oldPosition + sums[index])
                        / (selfWeight + counts[index]);
                    positions[index] = projected;
                    velocities[index] += (projected - oldPosition) / dt;
                }
            }
        }

        public static void ProjectSphere(
            Vector3[] positions,
            Vector3[] velocities,
            bool[] pinned,
            Vector3 center,
            float radius,
            float dt)
        {
            for (int index = 0; index < positions.Length; ++index)
            {
                if (pinned[index]) continue;
                Vector3 delta = positions[index] - center;
                float distance = delta.magnitude;
                if (distance >= radius) continue;
                Vector3 old = positions[index];
                Vector3 direction = distance > 1e-8f ? delta / distance : Vector3.up;
                positions[index] = center + radius * direction;
                velocities[index] += (positions[index] - old) / dt;
            }
        }

        public static ElasticResult StvkTetrahedron(
            Vector3[] positions,
            Vector3[] restPositions,
            float lambda,
            float mu)
        {
            if (positions == null || restPositions == null
                || positions.Length != 4 || restPositions.Length != 4)
                throw new ArgumentException("a tetrahedron has four vertices");
            Matrix4x4 deformation = EdgeMatrix(positions);
            Matrix4x4 rest = EdgeMatrix(restPositions);
            float determinant = Determinant3(rest);
            if (Mathf.Abs(determinant) <= 1e-10f) throw new ArgumentException("degenerate rest tetrahedron");
            Matrix4x4 inverseRest = Inverse3(rest);
            Matrix4x4 gradient = Multiply3(deformation, inverseRest);
            Matrix4x4 strain = Scale3(
                Subtract3(Multiply3(Transpose3(gradient), gradient), Identity3()),
                0.5f);
            float trace = Trace3(strain);
            float density = mu * FrobeniusSquared3(strain) + 0.5f * lambda * trace * trace;
            float volume = Mathf.Abs(determinant) / 6.0f;
            Matrix4x4 secondPiola = Add3(Scale3(strain, 2.0f * mu), Scale3(Identity3(), lambda * trace));
            Matrix4x4 firstPiola = Multiply3(gradient, secondPiola);
            Matrix4x4 shapeGradient = Scale3(Multiply3(firstPiola, Transpose3(inverseRest)), volume);
            Vector3[] forces = new Vector3[4];
            forces[1] = -Column3(shapeGradient, 0);
            forces[2] = -Column3(shapeGradient, 1);
            forces[3] = -Column3(shapeGradient, 2);
            forces[0] = -(forces[1] + forces[2] + forces[3]);
            return new ElasticResult { Energy = volume * density, Forces = forces };
        }

        public static float[,] AddZeroVolumeDrop(
            float[,] height,
            int row,
            int column,
            float amplitude)
        {
            int rows = height.GetLength(0);
            int columns = height.GetLength(1);
            float[,] result = (float[,])height.Clone();
            int neighborCount = 0;
            for (int dr = -1; dr <= 1; ++dr)
                for (int dc = -1; dc <= 1; ++dc)
                    if ((dr != 0 || dc != 0)
                        && row + dr >= 0 && row + dr < rows
                        && column + dc >= 0 && column + dc < columns)
                        ++neighborCount;
            result[row, column] += amplitude;
            for (int dr = -1; dr <= 1; ++dr)
                for (int dc = -1; dc <= 1; ++dc)
                    if ((dr != 0 || dc != 0)
                        && row + dr >= 0 && row + dr < rows
                        && column + dc >= 0 && column + dc < columns)
                        result[row + dr, column + dc] -= amplitude / neighborCount;
            return result;
        }

        public static float[,] ShallowWave(
            float[,] current,
            float[,] previous,
            float damping,
            float rate)
        {
            int rows = current.GetLength(0);
            int columns = current.GetLength(1);
            if (previous.GetLength(0) != rows || previous.GetLength(1) != columns)
                throw new ArgumentException("wave field sizes disagree");
            float[,] next = new float[rows, columns];
            for (int row = 0; row < rows; ++row)
            for (int column = 0; column < columns; ++column)
            {
                float center = current[row, column];
                float laplacian = Sample(current, row - 1, column)
                    + Sample(current, row + 1, column)
                    + Sample(current, row, column - 1)
                    + Sample(current, row, column + 1)
                    - 4.0f * center;
                next[row, column] = center
                    + damping * (center - previous[row, column])
                    + rate * laplacian;
            }
            return next;
        }

        /// <summary>
        /// Solve A*x=rhs on a masked grid, where A is the positive discrete
        /// Laplacian and values immediately outside the mask are Dirichlet zero.
        /// This is the pressure solve used by the assignment's block coupling.
        /// </summary>
        public static float[,] SolveMaskedPoisson(
            float[,] rhs,
            bool[,] mask,
            float tolerance,
            int maxIterations,
            out float residual,
            out int iterations)
        {
            if (rhs == null || mask == null) throw new ArgumentNullException("Poisson arrays");
            int rows = rhs.GetLength(0);
            int columns = rhs.GetLength(1);
            if (mask.GetLength(0) != rows || mask.GetLength(1) != columns)
                throw new ArgumentException("Poisson array sizes disagree");
            if (tolerance <= 0.0f) throw new ArgumentOutOfRangeException(nameof(tolerance));
            if (maxIterations <= 0) throw new ArgumentOutOfRangeException(nameof(maxIterations));

            float[,] solution = new float[rows, columns];
            float[,] r = new float[rows, columns];
            float[,] p = new float[rows, columns];
            float[,] ap = new float[rows, columns];
            double squaredResidual = 0.0;
            for (int row = 0; row < rows; ++row)
            for (int column = 0; column < columns; ++column)
            if (mask[row, column])
            {
                r[row, column] = rhs[row, column];
                p[row, column] = rhs[row, column];
                squaredResidual += rhs[row, column] * rhs[row, column];
            }

            residual = Mathf.Sqrt((float)squaredResidual);
            iterations = 0;
            if (residual <= tolerance) return solution;
            for (int iteration = 0; iteration < maxIterations; ++iteration)
            {
                ApplyMaskedLaplacian(mask, p, ap);
                double denominator = 0.0;
                for (int row = 0; row < rows; ++row)
                for (int column = 0; column < columns; ++column)
                    if (mask[row, column])
                        denominator += p[row, column] * ap[row, column];
                if (Math.Abs(denominator) <= 1e-30) break;
                float alpha = (float)(squaredResidual / denominator);
                double newSquaredResidual = 0.0;
                for (int row = 0; row < rows; ++row)
                for (int column = 0; column < columns; ++column)
                if (mask[row, column])
                {
                    solution[row, column] += alpha * p[row, column];
                    r[row, column] -= alpha * ap[row, column];
                    newSquaredResidual += r[row, column] * r[row, column];
                }
                iterations = iteration + 1;
                residual = Mathf.Sqrt((float)newSquaredResidual);
                if (residual <= tolerance) break;
                float beta = (float)(newSquaredResidual / squaredResidual);
                for (int row = 0; row < rows; ++row)
                for (int column = 0; column < columns; ++column)
                    if (mask[row, column])
                        p[row, column] = r[row, column] + beta * p[row, column];
                squaredResidual = newSquaredResidual;
            }
            return solution;
        }

        public static WaveCouplingResult CoupleBlockToWater(
            float[,] predictedHeight,
            float[,] lowHeight,
            bool[,] mask,
            float rate,
            float gamma,
            float tolerance,
            int maxIterations)
        {
            if (predictedHeight == null || lowHeight == null || mask == null)
                throw new ArgumentNullException("wave coupling arrays");
            int rows = predictedHeight.GetLength(0);
            int columns = predictedHeight.GetLength(1);
            if (lowHeight.GetLength(0) != rows || lowHeight.GetLength(1) != columns
                || mask.GetLength(0) != rows || mask.GetLength(1) != columns)
                throw new ArgumentException("wave coupling array sizes disagree");
            if (rate <= 0.0f) throw new ArgumentOutOfRangeException(nameof(rate));

            float[,] rhs = new float[rows, columns];
            for (int row = 0; row < rows; ++row)
            for (int column = 0; column < columns; ++column)
                if (mask[row, column])
                    rhs[row, column] = (predictedHeight[row, column] - lowHeight[row, column]) / rate;
            float[,] pressure = SolveMaskedPoisson(
                rhs, mask, tolerance, maxIterations, out float residual, out int iterations);
            float[,] height = (float[,])predictedHeight.Clone();
            for (int row = 0; row < rows; ++row)
            for (int column = 0; column < columns; ++column)
            {
                float center = gamma * pressure[row, column];
                float laplacian = gamma * SampleZero(pressure, row - 1, column)
                    + gamma * SampleZero(pressure, row + 1, column)
                    + gamma * SampleZero(pressure, row, column - 1)
                    + gamma * SampleZero(pressure, row, column + 1)
                    - 4.0f * center;
                height[row, column] += rate * laplacian;
            }
            return new WaveCouplingResult
            {
                Height = height,
                Pressure = pressure,
                Residual = residual,
                Iterations = iterations
            };
        }

        private static Quaternion Normalize(Quaternion value)
        {
            float inverse = 1.0f / Mathf.Sqrt(
                value.x * value.x + value.y * value.y + value.z * value.z + value.w * value.w);
            return new Quaternion(value.x * inverse, value.y * inverse, value.z * inverse, value.w * inverse);
        }

        private static float[] LargestEigenvectorSymmetric4(float[,] matrix)
        {
            float[,] diagonal = (float[,])matrix.Clone();
            float[,] eigenvectors = new float[4, 4];
            for (int index = 0; index < 4; ++index) eigenvectors[index, index] = 1.0f;
            for (int sweep = 0; sweep < 48; ++sweep)
            {
                int p = 0;
                int q = 1;
                float largest = Mathf.Abs(diagonal[p, q]);
                for (int row = 0; row < 4; ++row)
                for (int column = row + 1; column < 4; ++column)
                {
                    float candidate = Mathf.Abs(diagonal[row, column]);
                    if (candidate > largest)
                    {
                        largest = candidate;
                        p = row;
                        q = column;
                    }
                }
                if (largest <= 1e-8f) break;
                float angle = 0.5f * Mathf.Atan2(
                    2.0f * diagonal[p, q], diagonal[q, q] - diagonal[p, p]);
                float cosine = Mathf.Cos(angle);
                float sine = Mathf.Sin(angle);
                for (int index = 0; index < 4; ++index)
                {
                    float dip = diagonal[index, p];
                    float diq = diagonal[index, q];
                    diagonal[index, p] = cosine * dip - sine * diq;
                    diagonal[index, q] = sine * dip + cosine * diq;
                }
                for (int index = 0; index < 4; ++index)
                {
                    float dpi = diagonal[p, index];
                    float dqi = diagonal[q, index];
                    diagonal[p, index] = cosine * dpi - sine * dqi;
                    diagonal[q, index] = sine * dpi + cosine * dqi;
                }
                diagonal[p, q] = diagonal[q, p] = 0.0f;
                for (int index = 0; index < 4; ++index)
                {
                    float vip = eigenvectors[index, p];
                    float viq = eigenvectors[index, q];
                    eigenvectors[index, p] = cosine * vip - sine * viq;
                    eigenvectors[index, q] = sine * vip + cosine * viq;
                }
            }
            int largestIndex = 0;
            for (int index = 1; index < 4; ++index)
                if (diagonal[index, index] > diagonal[largestIndex, largestIndex])
                    largestIndex = index;
            float[] result = new float[4];
            float squaredNorm = 0.0f;
            for (int index = 0; index < 4; ++index)
            {
                result[index] = eigenvectors[index, largestIndex];
                squaredNorm += result[index] * result[index];
            }
            float inverseNorm = 1.0f / Mathf.Sqrt(squaredNorm);
            for (int index = 0; index < 4; ++index) result[index] *= inverseNorm;
            return result;
        }

        private static void ApplyMaskedLaplacian(bool[,] mask, float[,] values, float[,] result)
        {
            int rows = values.GetLength(0);
            int columns = values.GetLength(1);
            Array.Clear(result, 0, result.Length);
            for (int row = 0; row < rows; ++row)
            for (int column = 0; column < columns; ++column)
            if (mask[row, column])
            {
                float value = 0.0f;
                if (row > 0) value += values[row, column] - (mask[row - 1, column] ? values[row - 1, column] : 0.0f);
                if (row + 1 < rows) value += values[row, column] - (mask[row + 1, column] ? values[row + 1, column] : 0.0f);
                if (column > 0) value += values[row, column] - (mask[row, column - 1] ? values[row, column - 1] : 0.0f);
                if (column + 1 < columns) value += values[row, column] - (mask[row, column + 1] ? values[row, column + 1] : 0.0f);
                result[row, column] = value;
            }
        }

        private static Vector3 MultiplyDirection(Matrix4x4 matrix, Vector3 vector)
        {
            return new Vector3(
                matrix.m00 * vector.x + matrix.m01 * vector.y + matrix.m02 * vector.z,
                matrix.m10 * vector.x + matrix.m11 * vector.y + matrix.m12 * vector.z,
                matrix.m20 * vector.x + matrix.m21 * vector.y + matrix.m22 * vector.z);
        }

        private static void ValidateCloth(
            Vector3[] positions,
            Vector3[] predicted,
            int[] edges,
            float[] restLengths,
            float[] masses)
        {
            if (positions == null || predicted == null || edges == null || restLengths == null || masses == null)
                throw new ArgumentNullException("cloth arrays");
            if (positions.Length != predicted.Length || positions.Length != masses.Length
                || edges.Length != 2 * restLengths.Length)
                throw new ArgumentException("cloth array sizes disagree");
        }

        private static float Sample(float[,] field, int row, int column)
        {
            row = Mathf.Clamp(row, 0, field.GetLength(0) - 1);
            column = Mathf.Clamp(column, 0, field.GetLength(1) - 1);
            return field[row, column];
        }

        private static float SampleZero(float[,] field, int row, int column)
        {
            if (row < 0 || row >= field.GetLength(0)
                || column < 0 || column >= field.GetLength(1))
                return 0.0f;
            return field[row, column];
        }

        private static Matrix4x4 EdgeMatrix(Vector3[] vertices)
        {
            Matrix4x4 result = Matrix4x4.zero;
            Vector3 first = vertices[1] - vertices[0];
            Vector3 second = vertices[2] - vertices[0];
            Vector3 third = vertices[3] - vertices[0];
            result.SetColumn(0, new Vector4(first.x, first.y, first.z, 0.0f));
            result.SetColumn(1, new Vector4(second.x, second.y, second.z, 0.0f));
            result.SetColumn(2, new Vector4(third.x, third.y, third.z, 0.0f));
            result.m33 = 1.0f;
            return result;
        }

        private static Matrix4x4 Identity3()
        {
            return Matrix4x4.identity;
        }

        private static float Determinant3(Matrix4x4 matrix)
        {
            return matrix.m00 * (matrix.m11 * matrix.m22 - matrix.m12 * matrix.m21)
                - matrix.m01 * (matrix.m10 * matrix.m22 - matrix.m12 * matrix.m20)
                + matrix.m02 * (matrix.m10 * matrix.m21 - matrix.m11 * matrix.m20);
        }

        private static Matrix4x4 Inverse3(Matrix4x4 matrix)
        {
            float determinant = Determinant3(matrix);
            Matrix4x4 result = Matrix4x4.zero;
            result.m00 = (matrix.m11 * matrix.m22 - matrix.m12 * matrix.m21) / determinant;
            result.m01 = (matrix.m02 * matrix.m21 - matrix.m01 * matrix.m22) / determinant;
            result.m02 = (matrix.m01 * matrix.m12 - matrix.m02 * matrix.m11) / determinant;
            result.m10 = (matrix.m12 * matrix.m20 - matrix.m10 * matrix.m22) / determinant;
            result.m11 = (matrix.m00 * matrix.m22 - matrix.m02 * matrix.m20) / determinant;
            result.m12 = (matrix.m02 * matrix.m10 - matrix.m00 * matrix.m12) / determinant;
            result.m20 = (matrix.m10 * matrix.m21 - matrix.m11 * matrix.m20) / determinant;
            result.m21 = (matrix.m01 * matrix.m20 - matrix.m00 * matrix.m21) / determinant;
            result.m22 = (matrix.m00 * matrix.m11 - matrix.m01 * matrix.m10) / determinant;
            result.m33 = 1.0f;
            return result;
        }

        private static Matrix4x4 Multiply3(Matrix4x4 left, Matrix4x4 right)
        {
            Matrix4x4 result = Matrix4x4.zero;
            for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    for (int inner = 0; inner < 3; ++inner)
                        result[row, column] += left[row, inner] * right[inner, column];
            result.m33 = 1.0f;
            return result;
        }

        private static Matrix4x4 Transpose3(Matrix4x4 matrix)
        {
            Matrix4x4 result = Matrix4x4.zero;
            for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    result[row, column] = matrix[column, row];
            result.m33 = 1.0f;
            return result;
        }

        private static Matrix4x4 Add3(Matrix4x4 left, Matrix4x4 right)
        {
            Matrix4x4 result = Matrix4x4.zero;
            for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    result[row, column] = left[row, column] + right[row, column];
            result.m33 = 1.0f;
            return result;
        }

        private static Matrix4x4 Subtract3(Matrix4x4 left, Matrix4x4 right)
        {
            return Add3(left, Scale3(right, -1.0f));
        }

        private static Matrix4x4 Scale3(Matrix4x4 matrix, float scalar)
        {
            Matrix4x4 result = Matrix4x4.zero;
            for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    result[row, column] = scalar * matrix[row, column];
            result.m33 = 1.0f;
            return result;
        }

        private static float Trace3(Matrix4x4 matrix)
        {
            return matrix.m00 + matrix.m11 + matrix.m22;
        }

        private static float FrobeniusSquared3(Matrix4x4 matrix)
        {
            float value = 0.0f;
            for (int row = 0; row < 3; ++row)
                for (int column = 0; column < 3; ++column)
                    value += matrix[row, column] * matrix[row, column];
            return value;
        }

        private static Vector3 Column3(Matrix4x4 matrix, int column)
        {
            return new Vector3(matrix[0, column], matrix[1, column], matrix[2, column]);
        }
    }
}
