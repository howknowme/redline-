"""Licensed model stored as a Unity prefab with text .asset meshes -> the same gzipped OBJ as gltf_to_obj.py: python unity_to_obj.py <folder> out.obj.gz"""
import re, os, sys, gzip, glob, numpy as np
root, out = sys.argv[1:3]; prefab = glob.glob(os.path.join(root, '*.prefab'))[0]; lic = open(os.path.join(root, 'license.txt')).read(); fld = lambda k: re.search(k + r':\s*(.+)', lic)[1].strip()
guid = {re.search(r'guid: (\w+)', open(m).read())[1]: m[:-5] for m in glob.glob(os.path.join(root, 'meshes', '*.meta'))}
docs = {}; [docs.__setitem__(m[2], (m[1], m[3])) for m in re.finditer(r'--- !u!(\d+) &(-?\d+)\n(.*?)(?=\n--- |\Z)', open(prefab).read(), re.S)]
num = lambda s: [float(v) for v in re.findall(r'[xyzw]: ([-\d.e]+)', s)]; ref = lambda b, k: (re.search(k + r': \{fileID: (-?\d+)', b) or [0, '0'])[1]


def mat(b):
    x, y, z, w = num(re.search(r'm_LocalRotation: (.+)', b)[1]); s = num(re.search(r'm_LocalScale: (.+)', b)[1]); t = num(re.search(r'm_LocalPosition: (.+)', b)[1]); M = np.eye(4)
    M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * s; M[:3, 3] = t; return M


TR = {ref(b, 'm_GameObject'): i for i, (k, b) in docs.items() if k == '4'}


def world(i): b = docs[i][1]; p = ref(b, 'm_Father'); M = mat(b); return M if p == '0' or p not in docs else world(p) @ M


def mesh(path):
    s = open(path).read(); ib = bytes.fromhex(re.search(r'm_IndexBuffer: (\w+)', s)[1]); big = re.search(r'm_IndexFormat: (\d)', s)[1] == '1'; I = np.frombuffer(ib, np.uint32 if big else np.uint16).astype(int); n = int(re.search(r'm_VertexCount: (\d+)', s)[1]); raw = np.frombuffer(bytes.fromhex(re.search(r'_typelessdata: (\w+)', s)[1]), np.uint8); st = len(raw) // n
    ch = [tuple(map(int, c)) for c in re.findall(r'offset: (\d+)\s+format: (\d+)\s+dimension: (\d+)', s)]; V = raw[:n * st].reshape(n, st); g = lambda c: V[:, ch[c][0]:ch[c][0] + 4 * ch[c][2]].copy().view(np.float32).reshape(n, -1).astype(float); return g(0), (g(4) if ch[4][2] else np.zeros((n, 2))), I.reshape(-1, 3)


L = [f"# {fld('title')} by {fld('author')}, {fld('license type')}", f"# {fld('source')}", '# converted by tools/unity_to_obj.py']; nv = nt = tris = 0; clean = lambda s: s.replace(' ', '_')
for i, (k, b) in docs.items():
    if k != '33': continue
    go = ref(b, 'm_GameObject'); name = re.search(r'm_Name: (.+)', docs[go][1])[1]; f = guid.get(re.search(r'm_Mesh: \{.*?guid: (\w+)', b)[1]); t = TR[go]; par = ref(docs[t][1], 'm_Father'); obj = re.search(r'm_Name: (.+)', docs[ref(docs[par][1], 'm_GameObject')][1])[1]; m = name[len(obj) + 1:].rsplit('_', 1)[0]
    P, U, F = mesh(f); M = world(t); P = P @ M[:3, :3].T + M[:3, 3]; P[:, 0] *= -1; F = F if np.linalg.det(M[:3, :3]) < 0 else F[:, ::-1]
    P, pi = np.unique(np.round(P, 5), axis=0, return_inverse=True); U, ui = np.unique(np.round(U, 4), axis=0, return_inverse=True); pi, ui = pi.ravel(), ui.ravel(); L += [f'o {clean(obj)}', f'usemtl {clean(m)}']
    L.extend('v %.5g %.5g %.5g' % tuple(p) for p in P); L.extend('vt %.4g %.4g' % tuple(u) for u in U); L.extend('f ' + ' '.join(f'{pi[q] + nv + 1}/{ui[q] + nt + 1}' for q in t3) for t3 in F); nv += len(P); nt += len(U); tris += len(F); print(clean(obj), clean(m), len(F), np.round(P.min(0), 2).tolist(), np.round(P.max(0), 2).tolist())
os.makedirs(os.path.dirname(out) or '.', exist_ok=True); gzip.open(out, 'wt', compresslevel=9).write('\n'.join(L)); print(out, tris, 'tris', os.path.getsize(out) // 1024, 'KB')
