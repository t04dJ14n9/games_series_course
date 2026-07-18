attribute vec3 aVertexPosition;
attribute mat3 aPrecomputeLT;

uniform mat4 uModelMatrix;
uniform mat4 uViewMatrix;
uniform mat4 uProjectionMatrix;
uniform mat3 uPrecomputeLRed;
uniform mat3 uPrecomputeLGreen;
uniform mat3 uPrecomputeLBlue;

varying highp vec3 vPRTRadiance;

float shDot(mat3 lightCoefficients, mat3 transportCoefficients) {
  return dot(lightCoefficients[0], transportCoefficients[0])
       + dot(lightCoefficients[1], transportCoefficients[1])
       + dot(lightCoefficients[2], transportCoefficients[2]);
}

void main(void) {
  vPRTRadiance = max(vec3(
    shDot(uPrecomputeLRed, aPrecomputeLT),
    shDot(uPrecomputeLGreen, aPrecomputeLT),
    shDot(uPrecomputeLBlue, aPrecomputeLT)
  ), vec3(0.0));
  gl_Position = uProjectionMatrix * uViewMatrix * uModelMatrix
             * vec4(aVertexPosition, 1.0);
}

