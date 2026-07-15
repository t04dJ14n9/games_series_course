#include <Eigen/Dense>
#include <algorithm>
#include <cmath>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace games301
{
using Faces = Eigen::Matrix<int, Eigen::Dynamic, 3>;

// Scope boundary: the full portable lane owns free_boundary_parameterize and
// boundary_first_flattening. This supplemental formula smoke deliberately does
// not claim GUI integration or complete HW2-HW4 implementations.

std::vector<int> boundary_loop(const Faces& faces)
{
    std::map<std::pair<int, int>, int> counts;
    std::vector<std::pair<int, int>> directed;
    for (int row = 0; row < faces.rows(); ++row)
    {
        for (int edge = 0; edge < 3; ++edge)
        {
            const int first = faces(row, edge);
            const int second = faces(row, (edge + 1) % 3);
            counts[std::minmax(first, second)]++;
            directed.emplace_back(first, second);
        }
    }
    std::map<int, int> successor;
    for (const auto& edge : directed)
        if (counts[std::minmax(edge.first, edge.second)] == 1)
            successor[edge.first] = edge.second;
    if (successor.empty()) throw std::runtime_error("mesh has no boundary");
    const int start = successor.begin()->first;
    std::vector<int> loop {start};
    int current = start;
    while (true)
    {
        const auto found = successor.find(current);
        if (found == successor.end()) throw std::runtime_error("open boundary");
        current = found->second;
        if (current == start) break;
        if (std::find(loop.begin(), loop.end(), current) != loop.end())
            throw std::runtime_error("non-simple boundary");
        loop.push_back(current);
    }
    if (loop.size() != successor.size()) throw std::runtime_error("multiple boundary loops");
    return loop;
}

std::vector<std::pair<int, double>> floater_weights(
    const Eigen::MatrixXd& vertices, const Faces& faces, int center)
{
    std::map<int, std::set<int>> ring;
    for (int row = 0; row < faces.rows(); ++row)
    {
        std::vector<int> others;
        bool contains = false;
        for (int column = 0; column < 3; ++column)
        {
            contains = contains || faces(row, column) == center;
            if (faces(row, column) != center) others.push_back(faces(row, column));
        }
        if (contains && others.size() == 2)
        {
            ring[others[0]].insert(others[1]);
            ring[others[1]].insert(others[0]);
        }
    }
    for (const auto& entry : ring)
        if (entry.second.size() != 2) throw std::runtime_error("center is not interior");
    std::vector<int> order;
    int current = ring.begin()->first;
    int previous = -1;
    while (order.size() < ring.size())
    {
        order.push_back(current);
        int next = -1;
        for (int candidate : ring[current])
            if (candidate != previous && std::find(order.begin(), order.end(), candidate) == order.end())
            {
                next = candidate;
                break;
            }
        previous = current;
        if (next < 0 && order.size() < ring.size()) throw std::runtime_error("broken one ring");
        current = next;
    }
    std::vector<double> lengths(order.size());
    std::vector<double> angles(order.size());
    for (std::size_t index = 0; index < order.size(); ++index)
        lengths[index] = (vertices.row(order[index]) - vertices.row(center)).norm();
    for (std::size_t index = 0; index < order.size(); ++index)
    {
        const Eigen::Vector3d left = vertices.row(order[index]) - vertices.row(center);
        const Eigen::Vector3d right = vertices.row(order[(index + 1) % order.size()]) - vertices.row(center);
        const double cosine = std::clamp(left.dot(right) / (left.norm() * right.norm()), -1.0, 1.0);
        angles[index] = std::acos(cosine);
    }
    std::vector<std::pair<int, double>> result;
    double total = 0.0;
    for (std::size_t index = 0; index < order.size(); ++index)
    {
        const double weight = (std::tan(0.5 * angles[(index + order.size() - 1) % order.size()])
            + std::tan(0.5 * angles[index])) / lengths[index];
        result.emplace_back(order[index], weight);
        total += weight;
    }
    for (auto& entry : result) entry.second /= total;
    return result;
}

Eigen::MatrixXd tutte_parameterize(const Eigen::MatrixXd& vertices, const Faces& faces, bool floater)
{
    const auto boundary = boundary_loop(faces);
    std::set<int> boundarySet(boundary.begin(), boundary.end());
    std::vector<int> interior;
    std::map<int, int> interiorRow;
    for (int vertex = 0; vertex < vertices.rows(); ++vertex)
        if (!boundarySet.count(vertex))
        {
            interiorRow[vertex] = static_cast<int>(interior.size());
            interior.push_back(vertex);
        }
    std::vector<std::set<int>> adjacency(vertices.rows());
    for (int row = 0; row < faces.rows(); ++row)
        for (int edge = 0; edge < 3; ++edge)
        {
            const int first = faces(row, edge), second = faces(row, (edge + 1) % 3);
            adjacency[first].insert(second);
            adjacency[second].insert(first);
        }
    Eigen::MatrixXd uv = Eigen::MatrixXd::Zero(vertices.rows(), 2);
    for (std::size_t index = 0; index < boundary.size(); ++index)
    {
        const double angle = 2.0 * M_PI * static_cast<double>(index) / boundary.size();
        uv.row(boundary[index]) << std::cos(angle), std::sin(angle);
    }
    Eigen::MatrixXd matrix = Eigen::MatrixXd::Identity(interior.size(), interior.size());
    Eigen::MatrixXd right = Eigen::MatrixXd::Zero(interior.size(), 2);
    for (int vertex : interior)
    {
        std::vector<std::pair<int, double>> weights;
        if (floater) weights = floater_weights(vertices, faces, vertex);
        else
        {
            const double weight = 1.0 / adjacency[vertex].size();
            for (int neighbor : adjacency[vertex]) weights.emplace_back(neighbor, weight);
        }
        const int row = interiorRow[vertex];
        for (const auto& entry : weights)
            if (interiorRow.count(entry.first)) matrix(row, interiorRow[entry.first]) -= entry.second;
            else right.row(row) += entry.second * uv.row(entry.first);
    }
    if (!interior.empty())
    {
        const Eigen::MatrixXd solution = matrix.partialPivLu().solve(right);
        for (std::size_t row = 0; row < interior.size(); ++row) uv.row(interior[row]) = solution.row(row);
    }
    return uv;
}

double symmetric_dirichlet(const Eigen::Matrix2d& jacobian)
{
    if (std::abs(jacobian.determinant()) < 1e-15) return std::numeric_limits<double>::infinity();
    return jacobian.squaredNorm() + jacobian.inverse().squaredNorm();
}

Eigen::Matrix2d symmetric_dirichlet_gradient(const Eigen::Matrix2d& jacobian)
{
    const Eigen::Matrix2d inverse = jacobian.inverse();
    return 2.0 * (jacobian - inverse.transpose() * inverse * inverse.transpose());
}

Eigen::VectorXd yamabe(
    const Eigen::MatrixXd& laplacian,
    const Eigen::VectorXd& currentCurvature,
    const Eigen::VectorXd& targetCurvature,
    int anchor)
{
    Eigen::VectorXd right = currentCurvature - targetCurvature;
    right.array() -= right.mean();
    Eigen::MatrixXd anchored = laplacian;
    anchored.row(anchor).setZero();
    anchored.col(anchor).setZero();
    anchored(anchor, anchor) = 1.0;
    right(anchor) = 0.0;
    return anchored.ldlt().solve(right);
}

int smoke()
{
    Eigen::MatrixXd vertices(9, 3);
    for (int row = 0; row < 3; ++row)
        for (int column = 0; column < 3; ++column)
            vertices.row(3 * row + column) << column, row, 0.05 * (row == 1 && column == 1);
    vertices(4, 0) += 0.15;
    Faces faces(8, 3);
    faces << 0,1,4, 0,4,3, 1,2,5, 1,5,4, 3,4,7, 3,7,6, 4,5,8, 4,8,7;
    const Eigen::MatrixXd uniform = tutte_parameterize(vertices, faces, false);
    const Eigen::MatrixXd floater = tutte_parameterize(vertices, faces, true);
    if (!uniform.allFinite() || !floater.allFinite() || (uniform - floater).norm() <= 1e-8) return 2;
    const Eigen::Matrix2d jacobian = (Eigen::Matrix2d() << 1.2, 0.1, -0.05, 0.9).finished();
    if (!std::isfinite(symmetric_dirichlet(jacobian)) || !symmetric_dirichlet_gradient(jacobian).allFinite()) return 3;
    Eigen::Matrix3d laplacian;
    laplacian << 1.0,-1.0,0.0, -1.0,2.0,-1.0, 0.0,-1.0,1.0;
    Eigen::Vector3d current(0.0, 0.2, -0.2);
    Eigen::Vector3d target = Eigen::Vector3d::Zero();
    if (!yamabe(laplacian, current, target, 0).allFinite()) return 4;
    std::cout << "GAMES301 supplemental formula smoke passed\n";
    return 0;
}
} // namespace games301

int main(int argc, char** argv)
{
    if (argc == 2 && std::string(argv[1]) == "--smoke") return games301::smoke();
    std::cout << "Run with --smoke\n";
    return 0;
}
