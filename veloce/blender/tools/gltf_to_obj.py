"""Licensed glTF source -> compact gzipped OBJ kept in the repo: python gltf_to_obj.py scene.gltf out.obj.gz [skip-node,...]
World space, one `o` per source object, `usemtl` per material; textures are left behind."""
import json, os, sys, gzip, numpy as np
src, out = sys.argv[1:3]; skip = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else set()
g = json.load(open(src)); base = os.path.dirname(src); buf = [open(os.path.join(base, b['uri']), 'rb').read() for b in g['buffers']]
T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; W = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def acc(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(T[a['componentType']]); w = W[a['type']]; st = v.get('byteStride') or t.itemsize * w; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
    raw = np.frombuffer(buf[v['buffer']], np.uint8, count=st * (a['count'] - 1) + t.itemsize * w, offset=o); return np.lib.stride_tricks.as_strided(raw, (a['count'], t.itemsize * w), (st, 1)).copy().view(t).reshape(a['count'], w)


def local(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
    M = np.eye(4); x, y, z, w = n.get('rotation', (0, 0, 0, 1)); R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]); M[:3, :3] = R * np.array(n.get('scale', (1, 1, 1))); M[:3, 3] = n.get('translation', (0, 0, 0)); return M


L = [f"# {g['asset']['extras']['title']} by {g['asset']['extras']['author']}, {g['asset']['extras']['license']}", f"# {g['asset']['extras']['source']}", '# converted by tools/gltf_to_obj.py']; nv = nt = 0; tris = 0; clean = lambda s: s.replace(' ', '_')


def walk(i, M, parent):
    global nv, nt, tris
    n = g['nodes'][i]; M = M @ local(n)
    if parent in skip: return
    if 'mesh' in n:
        for q in g['meshes'][n['mesh']]['primitives']:
            P = acc(q['attributes']['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]; F = acc(q['indices']).reshape(-1, 3).astype(int); U = acc(q['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in q['attributes'] else np.zeros((len(P), 2))
            P, pi = np.unique(np.round(P, 5), axis=0, return_inverse=True); U, ui = np.unique(np.round(U, 4), axis=0, return_inverse=True); pi, ui = pi.ravel(), ui.ravel(); L.append(f'o {clean(parent)}'); L.append(f"usemtl {clean(g['materials'][q['material']]['name'])}")
            if np.linalg.det(M[:3, :3]) < 0: F = F[:, ::-1]
            L.extend('v %.5g %.5g %.5g' % tuple(p) for p in P); L.extend('vt %.4g %.4g' % (u, 1 - v) for u, v in U); L.extend('f ' + ' '.join(f'{pi[k] + nv + 1}/{ui[k] + nt + 1}' for k in f) for f in F); nv += len(P); nt += len(U); tris += len(F)
    for c in n.get('children', []): walk(c, M, n.get('name') if 'mesh' not in n else parent)


for r in g['scenes'][g.get('scene', 0)]['nodes']: walk(r, np.eye(4), '')
os.makedirs(os.path.dirname(out) or '.', exist_ok=True); gzip.open(out, 'wt', compresslevel=9).write('\n'.join(L)); print(out, tris, 'tris', os.path.getsize(out) // 1024, 'KB')
