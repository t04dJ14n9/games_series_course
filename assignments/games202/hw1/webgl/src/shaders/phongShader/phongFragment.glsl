#ifdef GL_ES
precision mediump float;
#endif

// Phong related variables
uniform sampler2D uSampler;
uniform vec3 uKd;
uniform vec3 uKs;
uniform vec3 uLightPos;
uniform vec3 uCameraPos;
uniform vec3 uLightIntensity;

varying highp vec2 vTextureCoord;
varying highp vec3 vFragPos;
varying highp vec3 vNormal;

// Shadow map related variables
#define NUM_SAMPLES 20
#define BLOCKER_SEARCH_NUM_SAMPLES NUM_SAMPLES
#define PCF_NUM_SAMPLES NUM_SAMPLES
#define NUM_RINGS 10

#define EPS 1e-3
#define PI 3.141592653589793
#define PI2 6.283185307179586

uniform sampler2D uShadowMap;

varying vec4 vPositionFromLight;

highp float rand_1to1(highp float x ) { 
  // -1 -1
  return fract(sin(x)*10000.0);
}

highp float rand_2to1(vec2 uv ) { 
  // 0 - 1
	const highp float a = 12.9898, b = 78.233, c = 43758.5453;
	highp float dt = dot( uv.xy, vec2( a,b ) ), sn = mod( dt, PI );
	return fract(sin(sn) * c);
}

float unpack(vec4 rgbaDepth) {
    const vec4 bitShift = vec4(1.0, 1.0/256.0, 1.0/(256.0*256.0), 1.0/(256.0*256.0*256.0));
    return dot(rgbaDepth, bitShift);
}

vec2 poissonDisk[NUM_SAMPLES];

void poissonDiskSamples( const in vec2 randomSeed ) {

  float ANGLE_STEP = PI2 * float( NUM_RINGS ) / float( NUM_SAMPLES );
  float INV_NUM_SAMPLES = 1.0 / float( NUM_SAMPLES );

  float angle = rand_2to1( randomSeed ) * PI2;
  float radius = INV_NUM_SAMPLES;
  float radiusStep = radius;

  for( int i = 0; i < NUM_SAMPLES; i ++ ) {
    poissonDisk[i] = vec2( cos( angle ), sin( angle ) ) * pow( radius, 0.75 );
    radius += radiusStep;
    angle += ANGLE_STEP;
  }
}

void uniformDiskSamples( const in vec2 randomSeed ) {

  float randNum = rand_2to1(randomSeed);
  float sampleX = rand_1to1( randNum ) ;
  float sampleY = rand_1to1( sampleX ) ;

  float angle = sampleX * PI2;
  float radius = sqrt(sampleY);

  for( int i = 0; i < NUM_SAMPLES; i ++ ) {
    poissonDisk[i] = vec2( radius * cos(angle) , radius * sin(angle)  );

    sampleX = rand_1to1( sampleY ) ;
    sampleY = rand_1to1( sampleX ) ;

    angle = sampleX * PI2;
    radius = sqrt(sampleY);
  }
}

float findBlocker( sampler2D shadowMap,  vec2 uv, float zReceiver ) {
	poissonDiskSamples(uv);
  float blockerDepth = 0.0;
  float blockerCount = 0.0;
  const float searchRadius = 0.015;
  for (int i = 0; i < BLOCKER_SEARCH_NUM_SAMPLES; ++i) {
    float depth = unpack(texture2D(shadowMap, uv + poissonDisk[i] * searchRadius));
    if (depth + EPS < zReceiver) {
      blockerDepth += depth;
      blockerCount += 1.0;
    }
  }
  return blockerCount == 0.0 ? -1.0 : blockerDepth / blockerCount;
}

float PCF(sampler2D shadowMap, vec4 coords) {
  vec3 projected = coords.xyz / coords.w;
  vec2 uv = projected.xy * 0.5 + 0.5;
  float receiverDepth = projected.z * 0.5 + 0.5;
  poissonDiskSamples(uv);
  float visibility = 0.0;
  const float filterRadius = 0.008;
  for (int i = 0; i < PCF_NUM_SAMPLES; ++i) {
    float depth = unpack(texture2D(shadowMap, uv + poissonDisk[i] * filterRadius));
    visibility += receiverDepth - EPS <= depth ? 1.0 : 0.0;
  }
  return visibility / float(PCF_NUM_SAMPLES);
}

float PCSS(sampler2D shadowMap, vec4 coords){

  if (coords.w <= 0.0) {
    return 1.0;
  }
  vec3 projected = coords.xyz / coords.w;
  vec2 uv = projected.xy * 0.5 + 0.5;
  float receiverDepth = projected.z * 0.5 + 0.5;
  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 ||
      receiverDepth < 0.0 || receiverDepth > 1.0) {
    return 1.0;
  }
  float averageBlocker = findBlocker(shadowMap, uv, receiverDepth);
  if (averageBlocker < 0.0) {
    return 1.0;
  }
  float penumbra = 0.04 * max(receiverDepth - averageBlocker, 0.0)
                   / max(averageBlocker, EPS);
  poissonDiskSamples(uv);
  float visibility = 0.0;
  for (int i = 0; i < PCF_NUM_SAMPLES; ++i) {
    float depth = unpack(texture2D(shadowMap, uv + poissonDisk[i] * penumbra));
    visibility += receiverDepth - EPS <= depth ? 1.0 : 0.0;
  }
  return visibility / float(PCF_NUM_SAMPLES);

}


float useShadowMap(sampler2D shadowMap, vec4 shadowCoord){
  vec3 projected = shadowCoord.xyz / shadowCoord.w;
  vec2 uv = projected.xy * 0.5 + 0.5;
  float receiverDepth = projected.z * 0.5 + 0.5;
  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) {
    return 1.0;
  }
  float storedDepth = unpack(texture2D(shadowMap, uv));
  return receiverDepth - EPS <= storedDepth ? 1.0 : 0.0;
}

vec3 blinnPhong(float visibility) {
  vec3 color = texture2D(uSampler, vTextureCoord).rgb;
  color = pow(color, vec3(2.2));

  vec3 ambient = 0.05 * color;

  vec3 lightDir = normalize(uLightPos - vFragPos);
  vec3 normal = normalize(vNormal);
  float diff = max(dot(lightDir, normal), 0.0);
  vec3 light_atten_coff =
      uLightIntensity / pow(length(uLightPos - vFragPos), 2.0);
  vec3 diffuse = diff * light_atten_coff * color;

  vec3 viewDir = normalize(uCameraPos - vFragPos);
  vec3 halfDir = normalize((lightDir + viewDir));
  float spec = pow(max(dot(halfDir, normal), 0.0), 32.0);
  vec3 specular = uKs * light_atten_coff * spec;

  // Occlusion removes direct light, not the teaching scene's ambient term.
  vec3 radiance = ambient + visibility * (diffuse + specular);
  vec3 phongColor = pow(radiance, vec3(1.0 / 2.2));
  return phongColor;
}

void main(void) {

  float visibility = PCSS(uShadowMap, vPositionFromLight);

  vec3 phongColor = blinnPhong(visibility);

  gl_FragColor = vec4(phongColor, 1.0);
}
