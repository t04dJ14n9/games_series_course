#include <igl/readOFF.h>
#include <igl/opengl/glfw/Viewer.h>
#include <igl/opengl/glfw/imgui/ImGuiPlugin.h>
#include <igl/opengl/glfw/imgui/ImGuiMenu.h>
#include <igl/opengl/glfw/imgui/ImGuiHelpers.h>
#include <assimp/postprocess.h>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

#include "application.h"
#include "assimp_helper.h"
#include "headless_export.h"
#include "mesh_reduction.h"

int main(int argc, char* argv[])
{
	if (argc > 1 && std::string(argv[1]) == "--headless")
	{
		if (argc != 5 && argc != 6)
		{
			std::cerr << "usage: GAMES106-HW5 --headless <mesh> "
				"<position|normal|uv> <ratio> [output.obj]\n";
			return 1;
		}
		const std::string mode = argv[3];
		const float ratio = std::stof(argv[4]);
		if (ratio <= 0.0f || ratio >= 1.0f)
		{
			std::cerr << "ratio must be between zero and one\n";
			return 2;
		}
		Scene scene = AssimpHelper::Load(
			argv[2], aiProcess_Triangulate | aiProcess_GenSmoothNormals |
				aiProcess_JoinIdenticalVertices);
		if (scene.meshes.empty())
		{
			std::cerr << "could not load a triangle mesh from " << argv[2] << "\n";
			return 3;
		}
		if (argc == 6 && scene.meshes.size() != 1)
		{
			std::cerr << "OBJ export currently requires a single-mesh input\n";
			return 5;
		}
		for (const auto& mesh : scene.meshes)
		{
			Mesh reduced;
			if (mode == "position")
				reduced = MeshReduction::Reduction(mesh, ratio);
			else if (mode == "normal")
				reduced = MeshReduction::ReductionWithAppearancePresentation(mesh, ratio);
			else if (mode == "uv")
				reduced = MeshReduction::ReductionWithUVMap(mesh, ratio);
			else
			{
				std::cerr << "mode must be position, normal, or uv\n";
				return 4;
			}
			const int target = std::max(1, static_cast<int>(std::ceil(mesh.F.rows() * ratio)));
			const HeadlessMeshAudit audit = AuditHeadlessMesh(reduced);
			if (!audit.valid)
			{
				std::cerr << "invalid simplified mesh: " << audit.error << "\n";
				return 6;
			}
			const std::string serialized = SerializeHeadlessOBJ(reduced);
			const std::string meshHash = StableHeadlessHash(serialized);
			if (argc == 6)
			{
				std::string writeError;
				if (!WriteHeadlessOBJ(argv[5], serialized, writeError))
				{
					std::cerr << writeError << ": " << argv[5] << "\n";
					return 7;
				}
			}
			std::cout << std::setprecision(12);
			std::cout << "QEM_HEADLESS mode=" << mode
				<< " input_faces=" << mesh.F.rows()
				<< " target_faces=" << target
				<< " output_faces=" << reduced.F.rows()
				<< " vertices=" << reduced.V.rows()
				<< " edges=" << audit.edges
				<< " boundary_edges=" << audit.boundaryEdges
				<< " boundary_loops=" << audit.boundaryLoops
				<< " euler=" << audit.euler
				<< " min_area=" << audit.minArea
				<< " normal_length_min=" << audit.minNormalLength
				<< " normal_length_max=" << audit.maxNormalLength
				<< " uv_min=" << audit.minUV
				<< " uv_max=" << audit.maxUV
				<< " normal_edge_energy=" << audit.normalEdgeEnergy
				<< " uv_edge_energy=" << audit.uvEdgeEnergy
				<< " mesh_hash=" << meshHash;
			if (argc == 6)
				std::cout << " output=" << argv[5];
			std::cout << "\n";
			if (reduced.F.rows() > target)
				return 5;
		}
		return 0;
	}

	Application application;
	application.Run();

	return 0;
}
