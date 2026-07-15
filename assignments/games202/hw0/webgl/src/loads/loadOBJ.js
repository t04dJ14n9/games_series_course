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

async function addOBJMesh(renderer, child) {
	let geo = child.geometry;
	let mat = Array.isArray(child.material) ? child.material[0] : child.material;
	var indices = Array.from({ length: geo.attributes.position.count }, (v, k) => k);
	let mesh = new Mesh({ name: 'aVertexPosition', array: geo.attributes.position.array },
		{ name: 'aNormalPosition', array: geo.attributes.normal.array },
		{ name: 'aTextureCoord', array: geo.attributes.uv.array },
		indices);

	let colorMap = null;
	if (mat.map != null) {
		const image = await waitForTextureImage(mat.map);
		colorMap = new Texture(renderer.gl, image);
	}
	const lightIntensity = renderer.lights[0].entity.mat.intensity;
	const specular = mat.specular ? mat.specular.toArray() : [0.04, 0.04, 0.04];
	const myMaterial = new PhongMaterial(
		colorMap,
		mat.color.toArray(),
		specular,
		lightIntensity,
		VertexShader,
		FragmentShader
	);

	let meshRender = new MeshRender(renderer.gl, mesh, myMaterial);
	renderer.addMesh(meshRender);
}

function loadOBJ(renderer, path, name) {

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
							addOBJMesh(renderer, child).catch(error => console.error(error));
						}
					});
				}, onProgress, onError);
		});
}
