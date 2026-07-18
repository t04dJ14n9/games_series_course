#include "headless_export.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <limits>
#include <locale>
#include <map>
#include <queue>
#include <set>
#include <sstream>
#include <utility>
#include <vector>

namespace
{
using Edge = std::pair<int, int>;

Edge CanonicalEdge(int first, int second)
{
	return first < second ? Edge(first, second) : Edge(second, first);
}

bool Fail(HeadlessMeshAudit& audit, const std::string& message)
{
	audit.error = message;
	return false;
}
} // namespace

HeadlessMeshAudit AuditHeadlessMesh(const Mesh& mesh)
{
	HeadlessMeshAudit audit;
	audit.vertices = static_cast<std::size_t>(mesh.V.rows());
	audit.faces = static_cast<std::size_t>(mesh.F.rows());
	if (mesh.V.cols() != 3 || mesh.F.cols() != 3 || mesh.V.rows() == 0 || mesh.F.rows() == 0)
	{
		Fail(audit, "mesh must contain indexed triangles and positions");
		return audit;
	}
	if (mesh.N.rows() != mesh.V.rows() || mesh.N.cols() != 3 ||
		mesh.UV.rows() != mesh.V.rows() || mesh.UV.cols() != 2)
	{
		Fail(audit, "normal and UV rows must match position rows");
		return audit;
	}

	std::map<Edge, int> edgeIncidence;
	audit.minArea = std::numeric_limits<double>::infinity();
	audit.minNormalLength = std::numeric_limits<double>::infinity();
	audit.maxNormalLength = 0.0;
	audit.minUV = std::numeric_limits<double>::infinity();
	audit.maxUV = -std::numeric_limits<double>::infinity();

	for (Eigen::Index vertex = 0; vertex < mesh.V.rows(); ++vertex)
	{
		if (!mesh.V.row(vertex).allFinite() || !mesh.N.row(vertex).allFinite() ||
			!mesh.UV.row(vertex).allFinite())
		{
			Fail(audit, "mesh contains a non-finite vertex attribute");
			return audit;
		}
		const double normalLength = mesh.N.row(vertex).norm();
		audit.minNormalLength = std::min(audit.minNormalLength, normalLength);
		audit.maxNormalLength = std::max(audit.maxNormalLength, normalLength);
		for (Eigen::Index component = 0; component < mesh.UV.cols(); ++component)
		{
			audit.minUV = std::min(audit.minUV, mesh.UV(vertex, component));
			audit.maxUV = std::max(audit.maxUV, mesh.UV(vertex, component));
		}
	}

	std::set<std::array<int, 3>> canonicalFaces;
	for (Eigen::Index face = 0; face < mesh.F.rows(); ++face)
	{
		const int first = mesh.F(face, 0);
		const int second = mesh.F(face, 1);
		const int third = mesh.F(face, 2);
		if (first < 0 || second < 0 || third < 0 ||
			first >= mesh.V.rows() || second >= mesh.V.rows() || third >= mesh.V.rows())
		{
			Fail(audit, "face contains an out-of-range vertex index");
			return audit;
		}
		if (first == second || second == third || third == first)
		{
			Fail(audit, "face repeats a vertex index");
			return audit;
		}
		std::array<int, 3> canonical = {first, second, third};
		std::sort(canonical.begin(), canonical.end());
		if (!canonicalFaces.insert(canonical).second)
		{
			Fail(audit, "mesh contains a duplicate triangle");
			return audit;
		}

		const Eigen::Vector3d p0 = mesh.V.row(first);
		const Eigen::Vector3d p1 = mesh.V.row(second);
		const Eigen::Vector3d p2 = mesh.V.row(third);
		const double area = 0.5 * (p1 - p0).cross(p2 - p0).norm();
		if (!std::isfinite(area) || area <= 1.0e-12)
		{
			Fail(audit, "mesh contains a degenerate triangle");
			return audit;
		}
		audit.minArea = std::min(audit.minArea, area);
		++edgeIncidence[CanonicalEdge(first, second)];
		++edgeIncidence[CanonicalEdge(second, third)];
		++edgeIncidence[CanonicalEdge(third, first)];
	}

	std::map<int, std::vector<int>> boundaryGraph;
	double normalEnergy = 0.0;
	double uvEnergy = 0.0;
	for (const auto& [edge, incidence] : edgeIncidence)
	{
		if (incidence < 1 || incidence > 2)
		{
			Fail(audit, "mesh contains a non-manifold edge");
			return audit;
		}
		if (incidence == 1)
		{
			++audit.boundaryEdges;
			boundaryGraph[edge.first].push_back(edge.second);
			boundaryGraph[edge.second].push_back(edge.first);
		}
		const Eigen::Vector3d firstNormal = mesh.N.row(edge.first).normalized();
		const Eigen::Vector3d secondNormal = mesh.N.row(edge.second).normalized();
		normalEnergy += 1.0 - std::clamp(firstNormal.dot(secondNormal), -1.0, 1.0);
		uvEnergy += (mesh.UV.row(edge.first) - mesh.UV.row(edge.second)).squaredNorm();
	}

	for (const auto& [vertex, neighbors] : boundaryGraph)
	{
		(void)vertex;
		if (neighbors.size() != 2)
		{
			Fail(audit, "boundary does not form closed manifold loops");
			return audit;
		}
	}
	std::set<int> unvisited;
	for (const auto& [vertex, neighbors] : boundaryGraph)
	{
		(void)neighbors;
		unvisited.insert(vertex);
	}
	while (!unvisited.empty())
	{
		++audit.boundaryLoops;
		std::queue<int> queue;
		queue.push(*unvisited.begin());
		while (!queue.empty())
		{
			const int vertex = queue.front();
			queue.pop();
			if (unvisited.erase(vertex) == 0)
				continue;
			for (const int neighbor : boundaryGraph[vertex])
				queue.push(neighbor);
		}
	}

	audit.edges = edgeIncidence.size();
	audit.euler = static_cast<long long>(audit.vertices) - static_cast<long long>(audit.edges) +
		static_cast<long long>(audit.faces);
	if (!edgeIncidence.empty())
	{
		audit.normalEdgeEnergy = normalEnergy / static_cast<double>(edgeIncidence.size());
		audit.uvEdgeEnergy = uvEnergy / static_cast<double>(edgeIncidence.size());
	}
	if (audit.minNormalLength < 1.0 - 1.0e-4 || audit.maxNormalLength > 1.0 + 1.0e-4)
	{
		Fail(audit, "vertex normals are not unit length");
		return audit;
	}
	audit.valid = true;
	return audit;
}

std::string SerializeHeadlessOBJ(const Mesh& mesh)
{
	std::ostringstream output;
	output.imbue(std::locale::classic());
	output << "# Deterministic GAMES106 QEM headless export\n";
	output << std::scientific << std::setprecision(17);
	for (Eigen::Index vertex = 0; vertex < mesh.V.rows(); ++vertex)
		output << "v " << mesh.V(vertex, 0) << ' ' << mesh.V(vertex, 1) << ' ' << mesh.V(vertex, 2) << '\n';
	for (Eigen::Index vertex = 0; vertex < mesh.UV.rows(); ++vertex)
		output << "vt " << mesh.UV(vertex, 0) << ' ' << mesh.UV(vertex, 1) << '\n';
	for (Eigen::Index vertex = 0; vertex < mesh.N.rows(); ++vertex)
		output << "vn " << mesh.N(vertex, 0) << ' ' << mesh.N(vertex, 1) << ' ' << mesh.N(vertex, 2) << '\n';
	for (Eigen::Index face = 0; face < mesh.F.rows(); ++face)
	{
		output << "f";
		for (Eigen::Index corner = 0; corner < mesh.F.cols(); ++corner)
		{
			const int index = mesh.F(face, corner) + 1;
			output << ' ' << index << '/' << index << '/' << index;
		}
		output << '\n';
	}
	return output.str();
}

std::string StableHeadlessHash(const std::string& bytes)
{
	std::uint64_t hash = UINT64_C(14695981039346656037);
	for (const unsigned char byte : bytes)
	{
		hash ^= static_cast<std::uint64_t>(byte);
		hash *= UINT64_C(1099511628211);
	}
	std::ostringstream output;
	output << std::hex << std::setfill('0') << std::setw(16) << hash;
	return output.str();
}

bool WriteHeadlessOBJ(const std::string& filename, const std::string& bytes, std::string& error)
{
	std::ofstream output(filename, std::ios::binary | std::ios::trunc);
	if (!output)
	{
		error = "could not open output path";
		return false;
	}
	output.write(bytes.data(), static_cast<std::streamsize>(bytes.size()));
	if (!output)
	{
		error = "could not write complete OBJ export";
		return false;
	}
	return true;
}
