const LightCubeVertexShader = `
attribute vec3 aVertexPosition;

uniform mat4 uModelViewMatrix;
uniform mat4 uProjectionMatrix;


void main(void) {

  gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aVertexPosition, 1.0);

}
`;

const LightCubeFragmentShader = `
#ifdef GL_ES
precision mediump float;
#endif

uniform float uLigIntensity;
uniform vec3 uLightColor;

void main(void) {
    
  //gl_FragColor = vec4(1,1,1, 1.0);
  gl_FragColor = vec4(uLightColor, 1.0);
}
`;
const VertexShader = `
attribute vec3 aVertexPosition;
attribute vec3 aNormalPosition;
attribute vec2 aTextureCoord;

uniform mat4 uModelViewMatrix;
uniform mat4 uModelMatrix;
uniform mat4 uProjectionMatrix;

varying highp vec3 vFragPos;
varying highp vec3 vNormal;
varying highp vec2 vTextureCoord;

void main(void) {

  vFragPos = (uModelMatrix * vec4(aVertexPosition, 1.0)).xyz;
  vNormal = (uModelMatrix * vec4(aNormalPosition, 0.0)).xyz;

  gl_Position = uProjectionMatrix * uModelViewMatrix * vec4(aVertexPosition, 1.0);

  vTextureCoord = aTextureCoord;

}
`;

const FragmentShader = `
#ifdef GL_ES
precision mediump float;
#endif

uniform int uTextureSample;
uniform vec3 uKd;
uniform sampler2D uSampler;
uniform vec3 uLightPos;
uniform vec3 uCameraPos;
uniform vec3 uKs;
uniform float uLightIntensity;

varying highp vec3 vFragPos;
varying highp vec3 vNormal;
varying highp vec2 vTextureCoord;

void main(void) {
  
  vec3 color = uTextureSample == 1
    ? pow(texture2D(uSampler, vTextureCoord).rgb, vec3(2.2))
    : uKd;
  vec3 n = normalize(vNormal);
  vec3 lightVector = uLightPos - vFragPos;
  vec3 wi = normalize(lightVector);
  vec3 wo = normalize(uCameraPos - vFragPos);
  float nDotL = max(dot(n, wi), 0.0);
  float attenuation = uLightIntensity / max(dot(lightVector, lightVector), 1e-4);
  vec3 halfVector = normalize(wi + wo);
  float glossy = nDotL > 0.0 ? pow(max(dot(n, halfVector), 0.0), 35.0) : 0.0;
  vec3 radiance = 0.05 * color + attenuation * (color * nDotL + uKs * glossy);
  gl_FragColor = vec4(pow(max(radiance, vec3(0.0)), vec3(1.0 / 2.2)), 1.0);

}
`;
