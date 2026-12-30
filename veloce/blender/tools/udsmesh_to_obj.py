"""Licensed model kept as a Datasmith scene (.udatasmith + .udsmesh raw meshes) -> the same gzipped OBJ as gltf_to_obj.py: python udsmesh_to_obj.py <folder> out.obj.gz"""
import re, os, sys, glob, gzip, numpy as np
import xml.etree.ElementTree as ET
root, out = sys.argv[1:3]; scene = ET.parse(glob.glob(os.path.join(root, '*.udatasmith'))[0]).getroot(); D = glob.glob(os.path.join(root, '*_Assets'))[0]; lic = open(os.path.join(root, 'license.txt')).read(); fld = lambda k: re.search(k + r':\s*(.+)', lic)[1].strip()


def raw(path):
    """FRawMesh: face materials, smoothing masks, positions, wedge indices, tangents ×3, uv sets."""
    b = open(path, 'rb').read(); u = lambda o: int.from_bytes(b[o:o + 4], 'little')
    for o in range(60, 2000):
        n = u(o)
        if not 0 < n < 3e6 or o + 8 * n + 12 > len(b) or u(o + 4 + 4 * n) != n: continue
        p = o + 8 + 8 * n; v = u(p)
        if not 2 < v < 3e6 or p + 8 + 12 * v > len(b) or u(p + 4 + 12 * v) != 3 * n: continue
        V = np.frombuffer(b, '<f4', v * 3, p + 4).reshape(-1, 3).astype(float); q = p + 8 + 12 * v; I = np.frombuffer(b, '<u4', 3 * n, q).astype(int); q += 12 * n
        for _ in range(3): q += 4 + 12 * u(q)
        m = u(q); U = np.frombuffer(b, '<f4', m * 2, q + 4).reshape(-1, 2).astype(float) if m == 3 * n else np.zeros((3 * n, 2)); return V, I.reshape(-1, 3), U
    raise ValueError(path)


def mat(e):
    g = lambda k: float(e.get(k)); w, x, y, z = (g('q' + c) for c in 'wxyz'); M = np.eye(4)
    M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * [g('s' + c) for c in 'xyz']; M[:3, 3] = [g('t' + c) for c in 'xyz']; return M


L = [f"# {fld('title')} by {fld('author')}, {fld('license type')}", f"# {fld('source')}", '# converted by tools/udsmesh_to_obj.py']; nv = nt = tris = 0
for e in scene.iter('ActorMesh'):
    name = e.find('mesh').get('name'); V, F, U = raw(os.path.join(D, name + '.udsmesh')); M = mat(e.find('Transform')); V = V @ M[:3, :3].T + M[:3, 3]; V[:, 1] *= -1   # left-handed centimetres
    k = re.match(r'(.*?)_(Material(?:_\d{3})?|)_0(?:_\d{3})?$', name); o, m = (k[1], k[2] or 'none') if k else (name, 'none'); V, vi = np.unique(np.round(V, 4), axis=0, return_inverse=True); U, ui = np.unique(np.round(U, 4), axis=0, return_inverse=True); F = vi.ravel()[F]; ui = ui.ravel().reshape(-1, 3)
    if np.linalg.det(M[:3, :3]) < 0: F, ui = F[:, ::-1], ui[:, ::-1]                                  # mirrored instance
    L += [f'o {o}', f'usemtl {m}']; L.extend('v %.6g %.6g %.6g' % tuple(p) for p in V); L.extend('vt %.4g %.4g' % tuple(p) for p in U); L.extend('f ' + ' '.join(f'{a + nv + 1}/{b + nt + 1}' for a, b in zip(*r)) for r in zip(F, ui)); nv += len(V); nt += len(U); tris += len(F); print(o, m, len(F), np.round(V.min(0), 2).tolist(), np.round(V.max(0), 2).tolist())
gzip.open(out, 'wt', compresslevel=6).write('\n'.join(L)); print(out, tris, 'tris', os.path.getsize(out) // 1024, 'KB')
