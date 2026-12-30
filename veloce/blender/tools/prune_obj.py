"""Drop what we never use from a converted source (tyres, maker's marks) to keep the repository small: python prune_obj.py car.obj.gz material[:x0,x1,y0,y1,z0,z1] ...
A bare material goes completely; with a box (author's axes, mirrored in x) only the welded pieces that lie inside it."""
import sys, gzip, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
path, *drop = sys.argv[1:]; head, V, U, I, M, O, o, m = [], [], [], [], [], [], None, None
for l in gzip.open(path, 'rt'):
    if l[0] == '#': head.append(l.strip())
    elif l.startswith('v '): V.append(l[2:].split())
    elif l.startswith('vt'): U.append(l[3:].split())
    elif l.startswith('o '): o = l[2:].strip()
    elif l.startswith('usemtl'): m = l[7:].strip()
    elif l.startswith('f '): I.append([c.split('/') for c in l[2:].split()]); M.append(m); O.append(o)
V, U, I = np.array(V, float), np.array(U, float), np.array(I, int) - 1; M, O = np.array(M), np.array(O); W, w = np.unique(np.round(V, 4), axis=0, return_inverse=True); F = w.ravel()[I[..., 0]]; keep = np.ones(len(F), bool)
for d in drop:
    n, _, b = d.partition(':'); f = np.nonzero(M == n)[0]
    if b:
        x0, x1, y0, y1, z0, z1 = map(float, b.split(',')); G = F[f]; e = np.concatenate([G[:, :2], G[:, 1:]]); _, l = connected_components(coo_matrix((np.ones(len(e)), e.T), shape=(len(W),) * 2), directed=False); l = l[G[:, 0]]; P = W[G]; q = l.max() + 1
        lo = np.full((q, 3), 1e9); hi = -lo; [np.minimum.at(lo, l, P[:, i]) or np.maximum.at(hi, l, P[:, i]) for i in range(3)]; ax = np.minimum(np.abs(lo[:, 0]), np.abs(hi[:, 0])); bx = np.maximum(np.abs(lo[:, 0]), np.abs(hi[:, 0]))
        f = f[((ax >= x0) & (bx <= x1) & (lo[:, 1] >= y0) & (hi[:, 1] <= y1) & (lo[:, 2] >= z0) & (hi[:, 2] <= z1))[l]]
    keep[f] = False; print(d, len(f))
I, M, O = I[keep], M[keep], O[keep]; L = head + ['# pruned: ' + ' '.join(drop)]; nv = nt = 0
for k in dict.fromkeys(zip(O, M)):
    q = I[(O == k[0]) & (M == k[1])]; vs, a = np.unique(q[..., 0], return_inverse=True); ts, b = np.unique(q[..., 1], return_inverse=True); a, b = a.reshape(-1, 3) + nv + 1, b.reshape(-1, 3) + nt + 1
    L += [f'o {k[0]}', f'usemtl {k[1]}']; L.extend('v %.5g %.5g %.5g' % tuple(p) for p in V[vs]); L.extend('vt %.4g %.4g' % tuple(u) for u in U[ts]); L.extend('f ' + ' '.join(f'{x}/{y}' for x, y in zip(*r)) for r in zip(a, b)); nv += len(vs); nt += len(ts)
gzip.open(path, 'wt', compresslevel=9).write('\n'.join(L)); print(len(I), 'tris')
