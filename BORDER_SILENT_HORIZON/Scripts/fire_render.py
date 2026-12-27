"""Ray-marches the simulated explosion into depth-sliced premultiplied EXR cards (sun self-shadowing, fire glow, sub-grid detail).
fire_render.py <npz dir> <cameras.json> <out dir> <frames a-b[:step]> [width]      needs numpy numba scipy OpenEXR"""
import sys, os, json, math, numpy as np, OpenEXR
from numba import njit, prange, set_num_threads
from scipy.ndimage import gaussian_filter
SLABS = dict(S6=np.linspace(7.5, 23.5, 11), S7=np.linspace(40., 60., 6)); IMPACT = 290


@njit(cache=True, fastmath=True)
def hsh(x, y, z):
    h = (x * 374761393 + y * 668265263 + z * 1440662683) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; return ((h ^ (h >> 16)) & 0xffff) / 65535.


@njit(cache=True, fastmath=True)
def vnoise(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); u, v, w = x - i, y - j, z - k; i, j, k = int(i), int(j), int(k)
    u, v, w = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10), w * w * w * (w * (w * 6 - 15) + 10)
    a = hsh(i, j, k) * (1 - u) + hsh(i + 1, j, k) * u; b = hsh(i, j + 1, k) * (1 - u) + hsh(i + 1, j + 1, k) * u; c = hsh(i, j, k + 1) * (1 - u) + hsh(i + 1, j, k + 1) * u; d = hsh(i, j + 1, k + 1) * (1 - u) + hsh(i + 1, j + 1, k + 1) * u
    return (a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w


@njit(cache=True, fastmath=True)
def billow(x, y, z, o):
    """rounded lumps with sharp creases between them, 0..1"""
    s, a, n = 0., .5, 0.
    for q in range(o): s += a * abs(2 * vnoise(x, y, z) - 1); n += a; a *= .56; x, y, z = 2.03 * x + 11.3, 2.03 * y + 4.7, 2.03 * z + 7.9
    return s / n


@njit(cache=True, fastmath=True)
def tri(A, x, y, z):
    i, j, k = int(x), int(y), int(z); nx, ny, nz = A.shape[:3]
    if x < 0 or y < 0 or z < 0 or i >= nx - 1 or j >= ny - 1 or k >= nz - 1: return 0.
    u, v, w = x - i, y - j, z - k
    return ((A[i, j, k] * (1 - u) + A[i + 1, j, k] * u) * (1 - v) + (A[i, j + 1, k] * (1 - u) + A[i + 1, j + 1, k] * u) * v) * (1 - w) + ((A[i, j, k + 1] * (1 - u) + A[i + 1, j, k + 1] * u) * (1 - v) + (A[i, j + 1, k + 1] * (1 - u) + A[i + 1, j + 1, k + 1] * u) * v) * w


@njit(parallel=True, cache=True, fastmath=True)
def sun_grid(E, dx, s):
    nx, ny, nz = E.shape; out = np.ones((nx, ny, nz), np.float32)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                x, y, z, t = float(i), float(j), float(k), 0.
                for q in range(90):
                    x += s[0]; y += s[1]; z += s[2]
                    if not (0 <= x < nx - 1 and 0 <= y < ny - 1 and 0 <= z < nz - 1): break
                    t += tri(E, x, y, z)
                    if t * dx > 9: break
                out[i, j, k] = math.exp(-t * dx * .62)                # softened: part of the light scatters forward
    return out


@njit(parallel=True, cache=True, fastmath=True)
def march(D, T, G, L, A, FR, FG, M, dx, half, org, cam, right, up, fwd, tx, ty, W, H, slabs, step, nc, ns, drift, sun, amb):
    K = len(slabs) - 1; out = np.zeros((K, H, W, 4), np.float32); nx, ny, nz = D.shape
    for py in prange(H):
        for px in range(W):
            a, b = (2 * (px + .5) / W - 1) * tx, (1 - 2 * (py + .5) / H) * ty; d = fwd + right * a + up * b            # unit planar depth
            ln = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2); o0, o1, o2 = cam[0] - org[0], cam[1] - org[1], cam[2] - org[2]; t0, t1 = slabs[0], slabs[-1]
            for q in range(3):
                o_ = (o0, o1, o2)[q]; lo, hi = (-half, half) if q < 2 else (0., nz * dx); dd = d[q] if abs(d[q]) > 1e-7 else 1e-7; u, v = (lo - o_) / dd, (hi - o_) / dd
                t0 = max(t0, min(u, v)); t1 = min(t1, max(u, v))
            if t1 <= t0: continue
            jit = hsh(px, py, 5); t = t0 + step * jit; tr = 1.; tl = 1.; cur = -1; r = g = bl = 0.
            while t < t1 and tr > .004:
                k = 0
                while k < K - 1 and t >= slabs[k + 1]: k += 1
                if k != cur:
                    if cur >= 0: out[cur, py, px, 0] = r; out[cur, py, px, 1] = g; out[cur, py, px, 2] = bl; out[cur, py, px, 3] = 1 - tl
                    cur = k; r = g = bl = 0.; tl = 1.
                x, y, z = o0 + d[0] * t, o1 + d[1] * t, o2 + d[2] * t; gx, gy, gz = (x + half) / dx - .5, (y + half) / dx - .5, z / dx - .5
                m = M[min(max(int(gx) // 6, 0), M.shape[0] - 1), min(max(int(gy) // 6, 0), M.shape[1] - 1), min(max(int(gz) // 6, 0), M.shape[2] - 1)]
                if not m: t += step * 3; continue
                dn, du = tri(D, gx, gy, gz), tri(G, gx, gy, gz)
                if dn + du < .012: t += step; continue
                qx, qy, qz = x / ns, y / ns, (z - nc) / ns + drift
                wx, wy, wz = vnoise(qx * 1.3 + 3, qy * 1.3, qz * 1.3) - .5, vnoise(qx * 1.3, qy * 1.3 + 9, qz * 1.3) - .5, vnoise(qx * 1.3, qy * 1.3, qz * 1.3 + 5) - .5
                n = billow(qx * 1.05 + wx * .9, qy * 1.05 + wy * .9, qz * 1.05 + wz * .9, 6)                               # ~.25 mean
                e0 = min(max(dn * 1.1, 0.), 1.); dn = max(0., dn * (.30 + 2.6 * n) - .62 * (1 - e0) * (1 - 2.0 * n)); du *= .35 + 2. * n
                sd, sg = 7.5 * dn, 1.25 * du; st = sd + sg
                if st < .01: t += step; continue
                th = tri(T, gx, gy, gz) * (.40 + 2.2 * n); f = sg / st; ar, ag, ab = .050 * (1 - f) + .42 * f, .046 * (1 - f) + .31 * f, .044 * (1 - f) + .21 * f
                li, am, fr, fg = tri(L, gx, gy, gz), tri(A, gx, gy, gz), tri(FR, gx, gy, gz), tri(FG, gx, gy, gz); li *= .55 + 1.5 * n
                h = max(0., th - .34); e = 1.05 * h ** 2.5; hot = min(h / 1.7, 1.)                                             # soot glow: deep red -> orange -> yellow-white
                sr = ar * (sun[0] * li + amb[0] * am + 2.6 * fr) + e * 1.0; sg_ = ag * (sun[1] * li + amb[1] * am + 2.6 * fg) + e * (.065 + .37 * hot); sb = ab * (sun[2] * li + amb[2] * am + .5 * fg) + e * (.003 + .11 * hot ** 2.4)
                al = 1 - math.exp(-st * step * ln); r += tl * al * sr; g += tl * al * sg_; bl += tl * al * sb; tl *= 1 - al; tr *= 1 - al; t += step
            if cur >= 0: out[cur, py, px, 0] = r; out[cur, py, px, 1] = g; out[cur, py, px, 2] = bl; out[cur, py, px, 3] = 1 - tl
    return out


if __name__ == '__main__':
    import time
    src, cj, dst, fr = sys.argv[1:5]; W = int(sys.argv[5]) if len(sys.argv) > 5 else 1600; H = W * 9 // 16; os.makedirs(dst, exist_ok=True); C = json.load(open(cj)); set_num_threads(int(os.environ.get('FIRE_THREADS', 2)))
    a, _, st = fr.partition(':'); a, _, b = a.partition('-'); org = np.array(C['origin']); s = np.array(C['sun'])
    for f in range(int(a), int(b or a) + 1, int(st or 1)):
        t0 = time.time(); c = C['frames'][str(f)]; k = c['cam'][-2:]; sl = SLABS[k]; name = lambda q: f'{dst}/fire_{k}_{q:02d}_{f:04d}.exr'
        if os.path.exists(name(len(sl) - 2)): continue
        n = f - IMPACT; z = np.load(f'{src}/e_{n - 1:04d}.npz'); D, T, G = (z[q].astype(np.float32) for q in 'DTG'); dx = float(z['dx']); half = D.shape[0] * dx / 2
        p = [(0, v % 2) for v in D.shape]; E2 = sum(np.pad(7.5 * D * .95 + 1.25 * G, p)[i::2, j::2, q::2] for i in (0, 1) for j in (0, 1) for q in (0, 1)) / 8; L2 = sun_grid(E2.astype(np.float32), dx * 2, s.astype(np.float64)); L = np.repeat(np.repeat(np.repeat(L2, 2, 0), 2, 1), 2, 2)[:D.shape[0], :D.shape[1], :D.shape[2]]; L = gaussian_filter(L, 1.2)
        opt = gaussian_filter(7.5 * D + 1.25 * G, 5); A = np.exp(-opt * .16) * .85 + .10; h = np.maximum(T * .97 - .34, 0) * np.minimum(D * 2, 1); em = 1.05 * h ** 2.5; hot = np.minimum(h / 1.7, 1); FR, FG = gaussian_filter(em, 5) + .5 * gaussian_filter(em, 12), gaussian_filter(em * (.065 + .37 * hot), 5) + .5 * gaussian_filter(em * (.065 + .37 * hot), 12)
        occ = (D + G) > .008; pad = [(0, -v % 6) for v in occ.shape]; o = np.pad(occ, pad); o = o.reshape(o.shape[0] // 6, 6, o.shape[1] // 6, 6, o.shape[2] // 6, 6).any((1, 3, 5)); M = o.copy()
        for ax in range(3): M |= np.roll(o, 1, ax) | np.roll(o, -1, ax)
        m = np.array(c['m']); tx = 18 / c['lens']; ty = tx * 9 / 16; ns = .42 + .58 * (1 - math.exp(-n / 9)) + .004 * n; nc = 1. + 4.2 * (1 - math.exp(-n / 34))
        out = march(D, T, G, L.astype(np.float32), A.astype(np.float32), FR.astype(np.float32), FG.astype(np.float32), M, dx, half, org, m[:3, 3].copy(), m[:3, 0].copy(), m[:3, 1].copy(), -m[:3, 2].copy(), tx, ty, W, H, sl, .055 if k == 'S6' else .11, nc, ns, n * .006, np.array([3.0, 1.75, .90]), np.array([.62, .60, .72]))
        for q in range(len(sl) - 1): OpenEXR.File({'compression': OpenEXR.DWAA_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGBA': out[q].astype(np.float16)}).write(name(q))
        print(f'[FIRE] {f} {time.time() - t0:.1f}s', flush=True)
        if os.environ.get('FIRE_PREVIEW'):
            from PIL import Image
            im = np.zeros((H, W, 3)); tr = np.ones((H, W, 1))
            for q in range(len(sl) - 1): im += tr * out[q, ..., :3]; tr *= 1 - out[q, ..., 3:]
            im += tr * np.array([.36, .42, .52]); im *= 1.2; im = im / (1 + .55 * im); Image.fromarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype('u1')).save(f'{dst}/p_{f}.png')
