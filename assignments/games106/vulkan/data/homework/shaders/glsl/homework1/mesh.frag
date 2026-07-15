#version 450

layout (set = 1, binding = 0) uniform sampler2D samplerColorMap;
layout (set = 1, binding = 1) uniform sampler2D normalTexture;
layout (set = 1, binding = 2) uniform sampler2D metallicRoughnessTexture;

layout (location = 0) in vec3 inNormal;
layout (location = 1) in vec3 inColor;
layout (location = 2) in vec2 inUV;
layout (location = 3) in vec3 inViewVec;
layout (location = 4) in vec3 inLightVec;
layout (location = 5) in vec4 inTangent;
layout (location = 0) out vec4 outFragColor;

const float PI = 3.14159265359;

void main()
{
	vec4 baseSample = texture(samplerColorMap, inUV) * vec4(inColor, 1.0);
	vec3 N = normalize(inNormal);
	vec3 T = normalize(inTangent.xyz - N * dot(N, inTangent.xyz));
	vec3 B = normalize(cross(N, T)) * inTangent.w;
	N = normalize(mat3(T, B, N) * (texture(normalTexture, inUV).xyz * 2.0 - 1.0));
	vec3 V = normalize(inViewVec);
	vec3 L = normalize(inLightVec);
	vec3 H = normalize(V + L);
	vec2 metallicRoughness = texture(metallicRoughnessTexture, inUV).bg;
	float metallic = clamp(metallicRoughness.x, 0.0, 1.0);
	float roughness = clamp(metallicRoughness.y, 0.04, 1.0);
	float NdotL = max(dot(N, L), 0.0);
	float NdotV = max(dot(N, V), 0.0001);
	float NdotH = max(dot(N, H), 0.0);
	float VdotH = max(dot(V, H), 0.0);
	float alpha2 = roughness * roughness * roughness * roughness;
	float denominator = NdotH * NdotH * (alpha2 - 1.0) + 1.0;
	float D = alpha2 / max(PI * denominator * denominator, 0.000001);
	float k = (roughness + 1.0) * (roughness + 1.0) / 8.0;
	float Gv = NdotV / (NdotV * (1.0 - k) + k);
	float Gl = NdotL / (NdotL * (1.0 - k) + k);
	vec3 F0 = mix(vec3(0.04), baseSample.rgb, metallic);
	vec3 F = F0 + (1.0 - F0) * pow(1.0 - VdotH, 5.0);
	vec3 specular = D * Gv * Gl * F / max(4.0 * NdotV * NdotL, 0.0001);
	vec3 diffuse = (1.0 - F) * (1.0 - metallic) * baseSample.rgb / PI;
	outFragColor = vec4((diffuse + specular) * NdotL * 3.0, baseSample.a);
}
