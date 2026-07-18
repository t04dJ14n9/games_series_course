#pragma once
#include "UHEMesh/HEMesh.h"
#include "QEMDebug.h"
#include <Eigen/Dense>
#include <Eigen/Sparse>
#include "assimp_helper.h"

#include <algorithm>
#include <cmath>
#include <limits>

class QEM
{
public:
	enum SimplificationMode
	{
		Position,
		PositionNormal,
		PositionNormalUV
	};

	class V;
	class E;
	using TraitsVEP = Ubpa::HEMeshTraits_EmptyPH<V, E>;
	using P = TraitsVEP::P;
	using H = TraitsVEP::H;
	using HEMesh = Ubpa::HEMesh<TraitsVEP>;

	class V : public Ubpa::TVertex<TraitsVEP>
	{
	public:
		V(Eigen::Vector3d pos, Eigen::Vector3d normal, Eigen::Vector2d uv) :
		  pos(pos), normal(normal), uv(uv)
		{}

		V() :
		    pos(Eigen::Vector3d::Zero())
		{}
		Eigen::Vector3d pos;
		Eigen::Vector3d normal;
		Eigen::Vector2d uv;
		Eigen::Matrix4d quadric = Eigen::Matrix4d::Zero();
	};

	class E : public Ubpa::TEdge<TraitsVEP>
	{
	public:
		E() : cost(std::numeric_limits<double>::infinity()), target(Eigen::Vector3d::Zero()) {}
		double cost;
		Eigen::Vector3d target;
	};

private:
	HEMesh heMesh;

public:
    inline void PrintMesh()
	{
		QEM_DEBUG("HEMesh statistics:");
		QEM_DEBUG(" - Validity: %s", heMesh.IsValid() ? "Valid" : "Invalid");
		QEM_DEBUG(" - TriMesh: %s", heMesh.IsTriMesh() ? "True" : "False");

		QEM_DEBUG(" - Vertices: %zd", heMesh.Vertices().size());
		for (auto v : heMesh.Vertices())
		{
			QEM_DEBUG("   - %zd (%zx): he=%zd pos=(%lf, %lf, %lf)",
				heMesh.Index(v), v, heMesh.Index(v->HalfEdge()), v->pos[0], v->pos[1], v->pos[2]);
		}

		QEM_DEBUG(" - Half edges: %zd", heMesh.HalfEdges().size());
		for (auto he : heMesh.HalfEdges())
		{
			QEM_DEBUG("   - %zd (%zx):", heMesh.Index(he), he);

			std::string polygonStr;
			if (he->Polygon() != nullptr)
			{
				polygonStr = std::to_string(heMesh.Index(he->Polygon()));
			}
			else
			{
				polygonStr = "(nullptr)";
			}
			
			QEM_DEBUG(
			    "     - origin=%zd, edge=%zd, polygon=%s",
			    heMesh.Index(he->Origin()),
			    heMesh.Index(he->Edge()),
			    polygonStr.c_str()
			);

			QEM_DEBUG(
			    "     - next=%zd, pair=%zd",
			    heMesh.Index(he->Next()),
			    heMesh.Index(he->Pair()));
		}

		QEM_DEBUG(" - Edges: %zd", heMesh.Edges().size());
		for (auto e : heMesh.Edges())
		{
			QEM_DEBUG("   - %zd (%zx): he=%zd", heMesh.Index(e), e, heMesh.Index(e->HalfEdge()));
		}
			
		QEM_DEBUG(" - Polygons: %zd", heMesh.Polygons().size());
		for (auto p : heMesh.Polygons())
		{
			QEM_DEBUG("   - %zd (%zx): he=%zd", heMesh.Index(p), p, heMesh.Index(p->HalfEdge()));
		}

		auto boundaries = heMesh.Boundaries();
		QEM_DEBUG(" - Bounaries: %zd", boundaries.size());
		for (auto b : heMesh.Boundaries())
		{
			std::string out = "";

			for (auto he : b->NextLoop())
			{
				out += std::to_string(heMesh.Index(he->Origin()));
				out += "-";
			}

			out += std::to_string(heMesh.Index(b->Origin()));
			QEM_DEBUG("   - %s", out.c_str());
		}
	}

public:
	inline void ImportMesh(const Mesh& mesh)
	{
		heMesh.Clear();

		for (size_t i = 0; i < mesh.V.rows(); i++)
		{
			heMesh.AddVertex(mesh.V.row(i), mesh.N.row(i), mesh.UV.row(i));
		}

		for (size_t fIndex = 0; fIndex < mesh.F.rows(); fIndex++)
		{
			std::array<HEMesh::H *, 3> heLoop;
			for (size_t i = 0; i < 3; i++)
			{
				size_t next = (i + 1) % 3;
				assert(mesh.F(fIndex, i) != mesh.F(fIndex, next));
				auto *u  = heMesh.Vertices()[mesh.F(fIndex, i)];
				auto *v  = heMesh.Vertices()[mesh.F(fIndex, next)];
				auto *he = u->HalfEdgeTo(v);
				if (!he)
				{
					he = heMesh.AddEdge(u, v)->HalfEdge();
				}
					
				heLoop[i] = he;
			}
			auto *p = heMesh.AddPolygon(heLoop);
			assert(p != nullptr);
		}
        
        // PrintMesh();
	}

	inline Mesh ExportMesh(bool delineateBounaries = false)
	{
		Mesh mesh;
		
		mesh.F.resize(heMesh.Polygons().size(), 3);
		mesh.V.resize(heMesh.Vertices().size(), 3);
		mesh.N.resize(heMesh.Vertices().size(), 3);
		mesh.UV.resize(heMesh.Vertices().size(), 2);

		for (size_t i = 0; i < heMesh.Vertices().size(); i++)
		{
			mesh.V.row(i) = heMesh.Vertices()[i]->pos;
			mesh.N.row(i) = heMesh.Vertices()[i]->normal;
			mesh.UV.row(i) = heMesh.Vertices()[i]->uv;
		}

		for (size_t i = 0; i < heMesh.Polygons().size(); i++)
		{
			auto tri = heMesh.Polygons()[i];
			auto triHeIt = tri->AdjHalfEdges().begin();

			for (int j = 0; j < 3; j++)
			{
				mesh.F(i, j) = heMesh.Index(triHeIt->Origin());
				triHeIt++;
			}

			assert(triHeIt == tri->AdjHalfEdges().end());
		}

		if (delineateBounaries)
		{
            QEM_INFO("Delineate boundary feature is used. Recommend to turn wireframe view off to avoid overlapping.");
			auto boundaries = heMesh.Boundaries();
			for (auto b : boundaries)
			{
				for (auto he : b->NextLoop())
				{
					mesh.overlayEdges.push_back(std::make_tuple(
					    he->Origin()->pos, he->Next()->Origin()->pos,
					    Eigen::RowVector3d(1.0, 0.0, 0.0)));

				}
			}
		}

		return mesh;
	}

public:

    inline bool DoSimplification(SimplificationMode mode, int targetFaceCount) {
        QEM_DEBUG("DoSimplification(mode=%d, targetFaceCount=%d)", mode, targetFaceCount);
		if (targetFaceCount < 1 || !heMesh.IsValid() || !heMesh.IsTriMesh())
			return false;
		if (static_cast<size_t>(targetFaceCount) >= heMesh.Polygons().size())
			return true;

		for (auto *vertex : heMesh.Vertices())
			vertex->quadric.setZero();

		// Each triangle contributes the squared distance to its supporting plane.
		for (auto *polygon : heMesh.Polygons())
		{
			auto halfEdge = polygon->HalfEdge();
			const Eigen::Vector3d p0 = halfEdge->Origin()->pos;
			const Eigen::Vector3d p1 = halfEdge->Next()->Origin()->pos;
			const Eigen::Vector3d p2 = halfEdge->Next()->Next()->Origin()->pos;
			Eigen::Vector3d normal = (p1 - p0).cross(p2 - p0);
			const double twiceArea = normal.norm();
			if (twiceArea <= 1.0e-14)
				continue;
			normal /= twiceArea;
			Eigen::Vector4d plane;
			plane << normal, -normal.dot(p0);
			const Eigen::Matrix4d faceQuadric = plane * plane.transpose();
			for (auto *faceHalfEdge : polygon->AdjHalfEdges())
				faceHalfEdge->Origin()->quadric += faceQuadric;
		}

		// Boundary line constraints prevent a contraction from eroding silhouettes
		// and UV-chart rims while still allowing progress along the boundary.
		for (auto *edge : heMesh.Edges())
		{
			if (!edge->IsOnBoundary())
				continue;
			auto *surfaceHalfEdge = edge->HalfEdge();
			if (surfaceHalfEdge->Polygon() == nullptr)
				surfaceHalfEdge = surfaceHalfEdge->Pair();
			const Eigen::Vector3d p0 = surfaceHalfEdge->Origin()->pos;
			const Eigen::Vector3d p1 = surfaceHalfEdge->End()->pos;
			const Eigen::Vector3d p2 = surfaceHalfEdge->Next()->End()->pos;
			Eigen::Vector3d faceNormal = (p1 - p0).cross(p2 - p0);
			Eigen::Vector3d edgeDirection = p1 - p0;
			if (faceNormal.norm() <= 1.0e-14 || edgeDirection.norm() <= 1.0e-14)
				continue;
			faceNormal.normalize();
			edgeDirection.normalize();
			Eigen::Vector3d boundaryNormal = edgeDirection.cross(faceNormal).normalized();
			Eigen::Vector4d boundaryPlane;
			boundaryPlane << boundaryNormal, -boundaryNormal.dot(p0);
			const Eigen::Matrix4d boundaryQuadric =
				100.0 * boundaryPlane * boundaryPlane.transpose();
			surfaceHalfEdge->Origin()->quadric += boundaryQuadric;
			surfaceHalfEdge->End()->quadric += boundaryQuadric;
		}

		auto contractionPreservesTriangles = [this](E *edge, const Eigen::Vector3d& target) {
			auto *first = edge->HalfEdge()->Origin();
			auto *second = edge->HalfEdge()->End();
			for (auto *polygon : heMesh.Polygons())
			{
				Eigen::Vector3d oldPositions[3];
				Eigen::Vector3d newPositions[3];
				bool touchesFirst = false;
				bool touchesSecond = false;
				int index = 0;
				for (auto *halfEdge : polygon->AdjHalfEdges())
				{
					auto *vertex = halfEdge->Origin();
					oldPositions[index] = vertex->pos;
					newPositions[index] = (vertex == first || vertex == second) ? target : vertex->pos;
					touchesFirst = touchesFirst || vertex == first;
					touchesSecond = touchesSecond || vertex == second;
					++index;
				}
				if (!touchesFirst && !touchesSecond)
					continue;
				if (touchesFirst && touchesSecond)
					continue; // This incident triangle is intentionally removed.
				const Eigen::Vector3d oldCross =
					(oldPositions[1] - oldPositions[0]).cross(oldPositions[2] - oldPositions[0]);
				const Eigen::Vector3d newCross =
					(newPositions[1] - newPositions[0]).cross(newPositions[2] - newPositions[0]);
				const double denominator = oldCross.norm() * newCross.norm();
				if (denominator <= 1.0e-14 || oldCross.dot(newCross) / denominator <= 0.2)
					return false;
			}
			return true;
		};

		while (heMesh.Polygons().size() > static_cast<size_t>(targetFaceCount))
		{
			E *bestEdge = nullptr;
			double bestCost = std::numeric_limits<double>::infinity();
			size_t bestIndex = std::numeric_limits<size_t>::max();

			for (auto *edge : heMesh.Edges())
			{
				if (!heMesh.IsCollapsable(edge))
					continue;
				auto *first = edge->HalfEdge()->Origin();
				auto *second = edge->HalfEdge()->End();
				if (first->IsOnBoundary() != second->IsOnBoundary())
					continue;
				if (first->IsOnBoundary() && second->IsOnBoundary() && !edge->IsOnBoundary())
					continue;

				const Eigen::Matrix4d combinedQuadric = first->quadric + second->quadric;
				Eigen::Vector3d candidates[4] = {
					first->pos,
					second->pos,
					0.5 * (first->pos + second->pos),
					0.5 * (first->pos + second->pos)
				};
				Eigen::FullPivLU<Eigen::Matrix3d> decomposition(combinedQuadric.topLeftCorner<3, 3>());
				if (decomposition.isInvertible())
					candidates[3] = decomposition.solve(-combinedQuadric.topRightCorner<3, 1>());

				double geometricCost = std::numeric_limits<double>::infinity();
				Eigen::Vector3d target = candidates[2];
				for (const auto& candidate : candidates)
				{
					if (!candidate.allFinite() || !contractionPreservesTriangles(edge, candidate))
						continue;
					Eigen::Vector4d homogeneous;
					homogeneous << candidate, 1.0;
					const double candidateCost = homogeneous.dot(combinedQuadric * homogeneous);
					if (candidateCost < geometricCost)
					{
						geometricCost = candidateCost;
						target = candidate;
					}
				}
				if (!std::isfinite(geometricCost))
					continue;

				double attributeCost = 0.0;
				if (mode == PositionNormal || mode == PositionNormalUV)
				{
					const Eigen::Vector3d n0 = first->normal.normalized();
					const Eigen::Vector3d n1 = second->normal.normalized();
					attributeCost += 0.02 * (1.0 - std::clamp(n0.dot(n1), -1.0, 1.0));
				}
				if (mode == PositionNormalUV)
					attributeCost += 0.02 * (first->uv - second->uv).squaredNorm();

				edge->target = target;
				edge->cost = geometricCost + attributeCost;
				const size_t edgeIndex = heMesh.Index(edge);
				if (edge->cost < bestCost ||
					(edge->cost == bestCost && edgeIndex < bestIndex))
				{
					bestEdge = edge;
					bestCost = edge->cost;
					bestIndex = edgeIndex;
				}
			}

			if (bestEdge == nullptr)
				return false;

			auto *first = bestEdge->HalfEdge()->Origin();
			auto *second = bestEdge->HalfEdge()->End();
			const Eigen::Matrix4d combinedQuadric = first->quadric + second->quadric;
			Eigen::Vector3d mergedNormal = first->normal + second->normal;
			if (mergedNormal.norm() <= 1.0e-14)
				mergedNormal = first->normal;
			mergedNormal.normalize();
			const Eigen::Vector2d mergedUV = 0.5 * (first->uv + second->uv);
			auto *merged = heMesh.CollapseEdge(
				bestEdge, bestEdge->target, mergedNormal, mergedUV);
			if (merged == nullptr)
				return false;
			merged->quadric = combinedQuadric;
		}

		return heMesh.IsValid() && heMesh.Polygons().size() <= static_cast<size_t>(targetFaceCount);
    }

};
