#version 450

layout (location = 0) in vec3 inPos;
layout (location = 1) in vec3 inNormal;
layout (location = 2) in vec2 inUV;
layout (location = 3) in vec3 inColor;
layout (location = 4) in vec4 inTangent;

layout (set = 0, binding = 0) uniform UBOScene
{
	mat4 projection;
	mat4 view;
	vec4 lightPos;
	vec4 viewPos;
} uboScene;

layout(push_constant) uniform PushConsts {
	mat4 model;
} primitive;

layout (location = 0) out vec3 outNormal;
layout (location = 1) out vec3 outColor;
layout (location = 2) out vec2 outUV;
layout (location = 3) out vec3 outViewVec;
layout (location = 4) out vec3 outLightVec;
layout (location = 5) out vec4 outTangent;

void main() 
{
	outColor = inColor;
	outUV = inUV;

	// Keep every lighting input in view space. The node matrix carries the
	// animated glTF hierarchy, so omitting it here would move the geometry while
	// leaving its normal map and illumination frozen in mesh-local space.
	mat4 modelView = uboScene.view * primitive.model;
	vec4 worldPosition = primitive.model * vec4(inPos, 1.0);
	vec4 viewPosition = uboScene.view * worldPosition;
	gl_Position = uboScene.projection * viewPosition;

	mat3 normalMatrix = transpose(inverse(mat3(modelView)));
	outNormal = normalize(normalMatrix * inNormal);
	vec3 tangentView = normalize(mat3(modelView) * inTangent.xyz);
	// Gram-Schmidt keeps T orthogonal after non-uniform node scale; the fragment
	// shader repeats the projection after interpolation before constructing B.
	tangentView = normalize(tangentView - outNormal * dot(outNormal, tangentView));
	outTangent = vec4(tangentView, inTangent.w);

	vec3 lightPositionView = (uboScene.view * uboScene.lightPos).xyz;
	vec3 cameraPositionView = (uboScene.view * vec4(uboScene.viewPos.xyz, 1.0)).xyz;
	outLightVec = lightPositionView - viewPosition.xyz;
	outViewVec = cameraPositionView - viewPosition.xyz;
}
