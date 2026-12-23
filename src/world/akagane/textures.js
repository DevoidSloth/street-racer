import * as THREE from 'three';
const opt = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };
export async function atlas(url, srgb = false, repeat = false, aniso = 8) {
  const t = new THREE.Texture(await createImageBitmap(await fetch(url).then(r => r.blob()), opt)); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t;
}
/** 4 x 6 sheet -> 22 layer array, uploaded straight from bitmaps so alpha never touches colour */
export async function sheet(renderer, url, srgb) {
  const n = 1024, blob = await fetch(url).then(r => r.blob()), im = await Promise.all(Array.from({ length: 22 }, (_, i) => createImageBitmap(blob, (i & 3)*n, (i >> 2)*n, n, n, opt))), gl = renderer.getContext();
  const t = new THREE.DataArrayTexture(null, n, n, 22); t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.source.dataReady = false; t.needsUpdate = true; renderer.initTexture(t);
  gl.activeTexture(gl.TEXTURE0); renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, renderer.properties.get(t).__webglTexture); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); im.forEach((b, i) => { gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, n, n, 1, gl.RGBA, gl.UNSIGNED_BYTE, b); b.close(); }); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); renderer.resetState(); return t;
}
