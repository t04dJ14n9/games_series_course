class PhongMaterial extends Material {
    constructor(colorMap, diffuse, specular, lightIntensity, vertexShader, fragmentShader) {
        const uniforms = {
            'uTextureSample': { type: '1i', value: colorMap === null ? 0 : 1 },
            'uKd': { type: '3fv', value: diffuse },
            'uKs': { type: '3fv', value: specular },
            'uLightIntensity': { type: '1f', value: lightIntensity }
        };
        if (colorMap !== null) {
            uniforms.uSampler = { type: 'texture', value: colorMap };
        }
        super(uniforms, [], vertexShader, fragmentShader);
    }
}

