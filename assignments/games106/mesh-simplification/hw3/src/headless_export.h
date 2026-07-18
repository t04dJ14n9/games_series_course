#pragma once

#include "assimp_helper.h"

#include <cstddef>
#include <string>

struct HeadlessMeshAudit
{
	bool valid = false;
	std::string error;
	std::size_t vertices = 0;
	std::size_t faces = 0;
	std::size_t edges = 0;
	std::size_t boundaryEdges = 0;
	std::size_t boundaryLoops = 0;
	long long euler = 0;
	double minArea = 0.0;
	double minNormalLength = 0.0;
	double maxNormalLength = 0.0;
	double minUV = 0.0;
	double maxUV = 0.0;
	double normalEdgeEnergy = 0.0;
	double uvEdgeEnergy = 0.0;
};

HeadlessMeshAudit AuditHeadlessMesh(const Mesh& mesh);
std::string SerializeHeadlessOBJ(const Mesh& mesh);
std::string StableHeadlessHash(const std::string& bytes);
bool WriteHeadlessOBJ(const std::string& filename, const std::string& bytes, std::string& error);
