#ifdef GL_ES
precision mediump float;
#endif

varying highp vec3 vPRTRadiance;

void main(void) {
  vec3 mapped = vPRTRadiance / (vPRTRadiance + vec3(1.0));
  gl_FragColor = vec4(pow(mapped, vec3(1.0 / 2.2)), 1.0);
}

