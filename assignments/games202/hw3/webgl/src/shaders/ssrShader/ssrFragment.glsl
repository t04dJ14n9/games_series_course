#ifdef GL_ES
precision highp float;
#endif

uniform vec3 uLightDir;
uniform vec3 uCameraPos;
uniform vec3 uLightRadiance;
uniform sampler2D uGDiffuse;
uniform sampler2D uGDepth;
uniform sampler2D uGNormalWorld;
uniform sampler2D uGShadow;
uniform sampler2D uGPosWorld;

varying mat4 vWorldToScreen;
varying highp vec4 vPosWorld;

#define M_PI 3.1415926535897932384626433832795
#define TWO_PI 6.283185307
#define INV_PI 0.31830988618
#define INV_TWO_PI 0.15915494309

float Rand1(inout float p) {
  p = fract(p * .1031);
  p *= p + 33.33;
  p *= p + p;
  return fract(p);
}

vec2 Rand2(inout float p) {
  return vec2(Rand1(p), Rand1(p));
}

float InitRand(vec2 uv) {
	vec3 p3  = fract(vec3(uv.xyx) * .1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

vec3 SampleHemisphereUniform(inout float s, out float pdf) {
  vec2 uv = Rand2(s);
  float z = uv.x;
  float phi = uv.y * TWO_PI;
  float sinTheta = sqrt(1.0 - z*z);
  vec3 dir = vec3(sinTheta * cos(phi), sinTheta * sin(phi), z);
  pdf = INV_TWO_PI;
  return dir;
}

vec3 SampleHemisphereCos(inout float s, out float pdf) {
  vec2 uv = Rand2(s);
  float z = sqrt(1.0 - uv.x);
  float phi = uv.y * TWO_PI;
  float sinTheta = sqrt(uv.x);
  vec3 dir = vec3(sinTheta * cos(phi), sinTheta * sin(phi), z);
  pdf = z * INV_PI;
  return dir;
}

void LocalBasis(vec3 n, out vec3 b1, out vec3 b2) {
  float sign_ = sign(n.z);
  if (n.z == 0.0) {
    sign_ = 1.0;
  }
  float a = -1.0 / (sign_ + n.z);
  float b = n.x * n.y * a;
  b1 = vec3(1.0 + sign_ * n.x * n.x * a, sign_ * b, -sign_ * n.x);
  b2 = vec3(b, sign_ + n.y * n.y * a, -n.y);
}

vec4 Project(vec4 a) {
  return a / a.w;
}

float GetDepth(vec3 posWorld) {
  float depth = (vWorldToScreen * vec4(posWorld, 1.0)).w;
  return depth;
}

/*
 * Transform point from world space to screen space([0, 1] x [0, 1])
 *
 */
vec2 GetScreenCoordinate(vec3 posWorld) {
  vec2 uv = Project(vWorldToScreen * vec4(posWorld, 1.0)).xy * 0.5 + 0.5;
  return uv;
}

float GetGBufferDepth(vec2 uv) {
  float depth = texture2D(uGDepth, uv).x;
  if (depth < 1e-2) {
    depth = 1000.0;
  }
  return depth;
}

vec3 GetGBufferNormalWorld(vec2 uv) {
  vec3 normal = texture2D(uGNormalWorld, uv).xyz;
  return normal;
}

vec3 GetGBufferPosWorld(vec2 uv) {
  vec3 posWorld = texture2D(uGPosWorld, uv).xyz;
  return posWorld;
}

float GetGBufferuShadow(vec2 uv) {
  float visibility = texture2D(uGShadow, uv).x;
  return visibility;
}

vec3 GetGBufferDiffuse(vec2 uv) {
  vec3 diffuse = texture2D(uGDiffuse, uv).xyz;
  diffuse = pow(diffuse, vec3(2.2));
  return diffuse;
}

/*
 * Evaluate diffuse bsdf value.
 *
 * wi, wo are all in world space.
 * uv is in screen space, [0, 1] x [0, 1].
 *
 */
vec3 EvalDiffuse(vec3 wi, vec3 wo, vec2 uv) {
  vec3 normal = normalize(GetGBufferNormalWorld(uv));
  if (dot(normal, wi) <= 0.0 || dot(normal, wo) <= 0.0) {
    return vec3(0.0);
  }
  return GetGBufferDiffuse(uv) * INV_PI;
}

/*
 * Evaluate directional light with shadow map
 * uv is in screen space, [0, 1] x [0, 1].
 *
 */
vec3 EvalDirectionalLight(vec2 uv) {
  vec3 position = GetGBufferPosWorld(uv);
  vec3 normal = normalize(GetGBufferNormalWorld(uv));
  vec3 wi = normalize(uLightDir);
  vec3 wo = normalize(uCameraPos - position);
  float cosine = max(dot(normal, wi), 0.0);
  float visibility = clamp(GetGBufferuShadow(uv), 0.0, 1.0);
  return uLightRadiance * EvalDiffuse(wi, wo, uv) * cosine * visibility;
}

bool RayMarch(vec3 ori, vec3 dir, out vec3 hitPos) {
  const int MAX_STEPS = 180;
  const float STEP_SIZE = 0.05;
  const float THICKNESS = 0.12;
  vec3 current = ori;
  float previousDelta = -1.0;
  for (int step = 0; step < MAX_STEPS; ++step) {
    current += dir * STEP_SIZE;
    vec2 uv = GetScreenCoordinate(current);
    if (uv.x <= 0.0 || uv.x >= 1.0 || uv.y <= 0.0 || uv.y >= 1.0) {
      return false;
    }
    float delta = GetDepth(current) - GetGBufferDepth(uv);
    if (delta >= 0.0 && delta <= THICKNESS) {
      hitPos = current;
      return true;
    }
    if (delta > THICKNESS && previousDelta < 0.0) {
      // Binary refinement prevents a coarse step from tunnelling through a
      // thin depth surface.
      vec3 high = current;
      vec3 low = current - dir * STEP_SIZE;
      for (int refinement = 0; refinement < 6; ++refinement) {
        vec3 middle = 0.5 * (low + high);
        vec2 middleUV = GetScreenCoordinate(middle);
        float middleDelta = GetDepth(middle) - GetGBufferDepth(middleUV);
        if (middleDelta > 0.0) {
          high = middle;
        } else {
          low = middle;
        }
      }
      hitPos = 0.5 * (low + high);
      return abs(GetDepth(hitPos) - GetGBufferDepth(GetScreenCoordinate(hitPos))) <= THICKNESS;
    }
    previousDelta = delta;
  }
  return false;
}

#define SAMPLE_NUM 16

void main() {
  float s = InitRand(gl_FragCoord.xy);

  vec2 uv = GetScreenCoordinate(vPosWorld.xyz);
  vec3 position = GetGBufferPosWorld(uv);
  vec3 normal = normalize(GetGBufferNormalWorld(uv));
  vec3 wo = normalize(uCameraPos - position);
  vec3 L = EvalDirectionalLight(uv);
  vec3 tangent;
  vec3 bitangent;
  LocalBasis(normal, tangent, bitangent);
  for (int sampleIndex = 0; sampleIndex < SAMPLE_NUM; ++sampleIndex) {
    float pdf;
    vec3 localDirection = SampleHemisphereCos(s, pdf);
    vec3 wi = normalize(
      tangent * localDirection.x + bitangent * localDirection.y + normal * localDirection.z
    );
    vec3 hitPosition;
    if (RayMarch(position + normal * 0.02, wi, hitPosition)) {
      vec2 hitUV = GetScreenCoordinate(hitPosition);
      vec3 incoming = EvalDirectionalLight(hitUV);
      float cosine = max(dot(normal, wi), 0.0);
      L += EvalDiffuse(wi, wo, uv) * incoming * cosine / max(pdf, 1e-5)
         / float(SAMPLE_NUM);
    }
  }
  vec3 color = pow(clamp(L, vec3(0.0), vec3(1.0)), vec3(1.0 / 2.2));
  gl_FragColor = vec4(vec3(color.rgb), 1.0);
}
