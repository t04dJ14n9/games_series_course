function waitForTextureImage(texture) {
	const deadline = performance.now() + 15000;
	return new Promise((resolve, reject) => {
		function poll() {
			const image = texture && texture.image;
			if (image && image.complete && image.naturalWidth > 0) {
				resolve(image);
			} else if (performance.now() >= deadline) {
				reject(new Error('MTL texture image failed to load'));
			} else {
				requestAnimationFrame(poll);
			}
		}
		poll();
	});
}

async function addOBJMesh(renderer, child, objMaterial, transform) {
	let geo = child.geometry;
	let mat = Array.isArray(child.material) ? child.material[0] : child.material;
	var indices = Array.from({ length: geo.attributes.position.count }, (v, k) => k);
	let mesh = new Mesh({ name: 'aVertexPosition', array: geo.attributes.position.array },
		{ name: 'aNormalPosition', array: geo.attributes.normal.array },
		{ name: 'aTextureCoord', array: geo.attributes.uv.array },
		indices, transform);

	let colorMap = new Texture();
	if (mat.map != null) {
		const image = await waitForTextureImage(mat.map);
		colorMap.CreateImageTexture(renderer.gl, image);
	} else {
		colorMap.CreateConstantTexture(renderer.gl, mat.color.toArray());
	}

	let material, shadowMaterial;
	let Translation = [transform.modelTransX, transform.modelTransY, transform.modelTransZ];
	let Scale = [transform.modelScaleX, transform.modelScaleY, transform.modelScaleZ];
	let light = renderer.lights[0].entity;
	if (objMaterial === 'PhongMaterial') {
		material = buildPhongMaterial(colorMap, mat.specular.toArray(), light, Translation, Scale, "./src/shaders/phongShader/phongVertex.glsl", "./src/shaders/phongShader/phongFragment.glsl");
		shadowMaterial = buildShadowMaterial(light, Translation, Scale, "./src/shaders/shadowShader/shadowVertex.glsl", "./src/shaders/shadowShader/shadowFragment.glsl");
	}

	const [cameraMaterial, depthMaterial] = await Promise.all([material, shadowMaterial]);
	renderer.addMeshRender(new MeshRender(renderer.gl, mesh, cameraMaterial));
	renderer.addShadowMeshRender(new MeshRender(renderer.gl, mesh, depthMaterial));
}

function loadOBJ(renderer, path, name, objMaterial, transform) {

	const manager = new THREE.LoadingManager();
	manager.onProgress = function (item, loaded, total) {
		console.log(item, loaded, total);
	};

	function onProgress(xhr) {
		if (xhr.lengthComputable) {
			const percentComplete = xhr.loaded / xhr.total * 100;
			console.log('model ' + Math.round(percentComplete, 2) + '% downloaded');
		}
	}
	function onError() { }

	new THREE.MTLLoader(manager)
		.setPath(path)
		.load(name + '.mtl', function (materials) {
			materials.preload();
			new THREE.OBJLoader(manager)
				.setMaterials(materials)
				.setPath(path)
				.load(name + '.obj', function (object) {
					object.traverse(function (child) {
						if (child.isMesh) {
							addOBJMesh(renderer, child, objMaterial, transform).catch(error => console.error(error));
						}
					});
				}, onProgress, onError);
		});
}
