class PRTMaterial extends Material {
    constructor(lightCoefficients, vertexShader, fragmentShader) {
        const initial = PRTMaterial.channelMatrices(lightCoefficients[0]);
        super({
            'uPrecomputeLRed': { type: 'matrix3fv', value: initial[0] },
            'uPrecomputeLGreen': { type: 'matrix3fv', value: initial[1] },
            'uPrecomputeLBlue': { type: 'matrix3fv', value: initial[2] }
        }, ['aPrecomputeLT'], vertexShader, fragmentShader, null);
        this.lightCoefficients = lightCoefficients;
    }

    static channelMatrices(coefficients) {
        return [0, 1, 2].map((channel) => {
            const matrix = [];
            for (let coefficient = 0; coefficient < 9; ++coefficient) {
                matrix.push(coefficients[coefficient][channel]);
            }
            return matrix;
        });
    }

    setEnvironment(environmentId) {
        const matrices = PRTMaterial.channelMatrices(this.lightCoefficients[environmentId]);
        this.uniforms.uPrecomputeLRed.value = matrices[0];
        this.uniforms.uPrecomputeLGreen.value = matrices[1];
        this.uniforms.uPrecomputeLBlue.value = matrices[2];
    }
}

async function buildPRTMaterial(lightCoefficients, vertexPath, fragmentPath) {
    const vertexShader = await getShaderString(vertexPath);
    const fragmentShader = await getShaderString(fragmentPath);
    return new PRTMaterial(lightCoefficients, vertexShader, fragmentShader);
}

