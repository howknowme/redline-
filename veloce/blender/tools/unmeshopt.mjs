// node unmeshopt.mjs in.glb out.gltf — meshopt + quantisation back to plain float glTF (the Blender wheel ships without the decoder)
import fs from 'node:fs';
import { MeshoptDecoder } from '../../node_modules/three/examples/jsm/libs/meshopt_decoder.module.js';
await MeshoptDecoder.ready; const [src, dst] = process.argv.slice(2), b = fs.readFileSync(src), n = b.readUInt32LE(12), g = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(20 + n + 8);
const views = g.bufferViews.map((v) => { const x = v.extensions?.EXT_meshopt_compression; if (!x) return bin.subarray(v.byteOffset ?? 0, (v.byteOffset ?? 0) + v.byteLength); const o = new Uint8Array(x.count * x.byteStride); MeshoptDecoder.decodeGltfBuffer(o, x.count, x.byteStride, bin.subarray(x.byteOffset ?? 0, (x.byteOffset ?? 0) + x.byteLength), x.mode, x.filter); return Buffer.from(o.buffer); });
const T = { 5120: [1, 'readInt8', 127], 5121: [1, 'readUInt8', 255], 5122: [2, 'readInt16LE', 32767], 5123: [2, 'readUInt16LE', 65535], 5125: [4, 'readUInt32LE', 1], 5126: [4, 'readFloatLE', 1] }, N = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const index = new Set(g.meshes.flatMap((m) => m.primitives.map((p) => p.indices))), out = [], bv = []; let at = 0;
g.accessors.forEach((a, i) => { const [w, f, k] = T[a.componentType], c = N[a.type], v = g.bufferViews[a.bufferView], s = v.extensions?.EXT_meshopt_compression?.byteStride ?? v.byteStride ?? w * c, d = views[a.bufferView], o = Buffer.alloc(a.count * c * 4);
  for (let r = 0; r < a.count; r++) for (let q = 0; q < c; q++) { const x = d[f]((a.byteOffset ?? 0) + r * s + q * w), p = (r * c + q) * 4; index.has(i) ? o.writeUInt32LE(x, p) : o.writeFloatLE(a.normalized ? Math.max(x / k, -1) : x, p); }
  bv.push({ buffer: 0, byteOffset: at, byteLength: o.length }); at += o.length; out.push(o); a.bufferView = i; a.byteOffset = 0; a.componentType = index.has(i) ? 5125 : 5126; delete a.normalized;
  if (a.min) { const lo = Array(c).fill(Infinity), hi = Array(c).fill(-Infinity); if (!index.has(i)) { for (let r = 0; r < a.count * c; r++) { const x = o.readFloatLE(r * 4); lo[r % c] = Math.min(lo[r % c], x); hi[r % c] = Math.max(hi[r % c], x); } a.min = lo; a.max = hi; } } });
const skip = (l) => l?.filter((e) => !/meshopt|quantization/.test(e)); g.extensionsUsed = skip(g.extensionsUsed); g.extensionsRequired = skip(g.extensionsRequired); for (const k of ['extensionsUsed', 'extensionsRequired']) if (!g[k]?.length) delete g[k];
g.bufferViews = bv; g.buffers = [{ byteLength: at }]; const file = dst.replace(/\.gltf$/, '.bin');
g.buffers[0].uri = file.split('/').pop(); fs.writeFileSync(dst, JSON.stringify(g)); fs.writeFileSync(file, Buffer.concat(out));
