"""Automotive surface kernel.

A body side is one smooth tensor-product surface S(u, v): cubic interpolation along the
car (u) and a uniform cubic B-spline across it (v, 0 = centre line, max = sill).
Panels are trimmed out of S with implicit fields (signed distance to projected curves),
edges are root-solved onto the curve, and every vertex keeps the analytic normal, so the
highlights stay continuous across shut lines regardless of mesh density.
"""
import numpy as np
from scipy.interpolate import make_interp_spline, PchipInterpolator, CubicSpline


def norm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


# ------------------------------------------------------------------ 2D curves
def smooth_closed(pts, n=24, tension=0.5):
    """Closed Catmull-Rom through pts. A point given as (x, y, 'c') stays a sharp corner."""
    P = np.array([p[:2] for p in pts], float)
    corner = [len(p) > 2 for p in pts]
    N = len(P)
    out = []
    for i in range(N):
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % N], P[(i + 2) % N]
        m1 = (p2 - p1) if corner[i] else (p2 - p0) * tension
        m2 = (p2 - p1) if corner[(i + 1) % N] else (p3 - p1) * tension
        L = np.linalg.norm(p2 - p1)
        m1 = m1 * min(1, 1.2 * L / max(np.linalg.norm(m1), 1e-9))
        m2 = m2 * min(1, 1.2 * L / max(np.linalg.norm(m2), 1e-9))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        h = (2 * t**3 - 3 * t**2 + 1) * p1 + (t**3 - 2 * t**2 + t) * m1 + (-2 * t**3 + 3 * t**2) * p2 + (t**3 - t**2) * m2
        out.append(h)
    return np.vstack(out)


def rounded(pts, r=0.01, n=6):
    """Straight-edged polygon with filleted corners. pts entries may carry their own radius."""
    P = [np.array(p[:2], float) for p in pts]
    R = [p[2] if len(p) > 2 else r for p in pts]
    out = []
    N = len(P)
    for i in range(N):
        a, b, c = P[i - 1], P[i], P[(i + 1) % N]
        d1, d2 = norm(a - b), norm(c - b)
        ang = np.arccos(np.clip(d1 @ d2, -1, 1))
        if ang > 3.1 or R[i] <= 0:
            out.append(b[None]); continue
        t = min(R[i] / np.tan(ang / 2), 0.48 * np.linalg.norm(a - b), 0.48 * np.linalg.norm(c - b))
        p, q = b + d1 * t, b + d2 * t
        s = np.linspace(0, 1, n)[:, None]
        out.append((1 - s)**2 * p + 2 * s * (1 - s) * b + s**2 * q)
    return np.vstack(out)


def ellipse(cx, cy, rx, ry, rot=0, n=96, power=2.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    x = rx * np.sign(c) * np.abs(c)**(2 / power)
    y = ry * np.sign(s) * np.abs(s)**(2 / power)
    cr, sr = np.cos(rot), np.sin(rot)
    return np.stack([cx + x * cr - y * sr, cy + x * sr + y * cr], 1)


def sdf_poly(Q, poly):
    """Signed distance (negative inside) of points Q(n,2) to closed polygon."""
    lo, hi = poly.min(0), poly.max(0)
    dbox = np.maximum(np.maximum(lo - Q, Q - hi), 0)
    dbox = np.hypot(dbox[:, 0], dbox[:, 1])
    out = dbox + 0.02
    near = np.where(dbox < 0.12)[0]
    A = poly; B = np.roll(poly, -1, 0); E = B - A
    ee = np.maximum((E**2).sum(1), 1e-18)
    for s in range(0, len(near), 20000):
        idx = near[s:s + 20000]; q = Q[idx]
        w = q[:, None, :] - A[None]
        t = np.clip((w * E[None]).sum(2) / ee, 0, 1)
        d2 = ((w - t[..., None] * E[None])**2).sum(2).min(1)
        c1 = (A[None, :, 1] <= q[:, None, 1]); c2 = (B[None, :, 1] <= q[:, None, 1])
        cr = E[None, :, 0] * w[..., 1] - E[None, :, 1] * w[..., 0]
        wn = ((c1 & ~c2) & (cr > 0)).sum(1) - ((~c1 & c2) & (cr < 0)).sum(1)
        out[idx] = np.where(wn != 0, -1, 1) * np.sqrt(d2)
    return out


def sdf_line(Q, pts, closed=False):
    """Signed distance to an open polyline that splits the plane: negative to its left."""
    A = pts[:-1]; B = pts[1:]; E = B - A
    A = A.copy(); B = B.copy()
    out = np.empty(len(Q)); ee = (E**2).sum(1)
    n = len(E)
    for s in range(0, len(Q), 20000):
        q = Q[s:s + 20000]; w = q[:, None, :] - A[None]
        t = (w * E[None]).sum(2) / ee
        lo = np.zeros(n); hi = np.ones(n); lo[0] = -1e3; hi[-1] = 1e3
        t = np.clip(t, lo, hi)
        r = w - t[..., None] * E[None]
        d2 = (r**2).sum(2); k = d2.argmin(1); i = np.arange(len(q))
        cr = E[k, 0] * w[i, k, 1] - E[k, 1] * w[i, k, 0]
        out[s:s + 20000] = -np.sign(cr) * np.sqrt(d2[i, k])
    return out


def curve(pts, n=16):
    """Open C2 curve through pts, densely sampled."""
    P = np.array(pts, float)
    if len(P) == 2:
        return P
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**0.5)]
    cs = CubicSpline(t, P, bc_type='natural')
    return cs(np.linspace(0, t[-1], n * (len(P) - 1) + 1))


# ------------------------------------------------------------------ fields
class Field:
    """Implicit field on the surface. Negative = inside."""
    def __init__(self, fn): self.fn = fn
    def __call__(self, P, u, v): return self.fn(P, u, v)
    def __and__(a, b): return Field(lambda P, u, v: np.maximum(a(P, u, v), b(P, u, v)))
    def __or__(a, b): return Field(lambda P, u, v: np.minimum(a(P, u, v), b(P, u, v)))
    def __neg__(a): return Field(lambda P, u, v: -a(P, u, v))
    def grow(a, d): return Field(lambda P, u, v: a(P, u, v) - d)


REAR_X = 2.6     # centre of the unrolled tail corner, set per car
AX = {'side': (0, 2), 'top': (0, 1), 'front': (1, 2)}


def project(P, view):
    if view == 'rear':        # unrolled rear corner: arc coordinate around the tail, height
        return np.stack([np.arctan2(P[:, 1], P[:, 0] - REAR_X) * .9, P[:, 2]], 1)
    if isinstance(view, str):
        return P[:, list(AX[view])]
    o, e1, e2 = (np.array(a, float) for a in view)
    d = P - o
    return np.stack([d @ e1, d @ e2], 1)


def inside(view, poly, vmin=None, vmax=None, umin=None, umax=None):
    poly = np.asarray(poly, float)
    def f(P, u, v):
        d = sdf_poly(project(P, view), poly)
        if vmin is not None: d = np.maximum(d, (vmin - v) * 0.08)
        if vmax is not None: d = np.maximum(d, (v - vmax) * 0.08)
        if umin is not None: d = np.maximum(d, umin - u)
        if umax is not None: d = np.maximum(d, u - umax)
        return d
    return Field(f)


def left_of(view, pts):
    c = curve(pts)
    return Field(lambda P, u, v: sdf_line(project(P, view), c))


def cyl(cx, cz, r, vmin=5.5):
    return Field(lambda P, u, v: np.maximum(np.hypot(P[:, 0] - cx, P[:, 2] - cz) - r, (vmin - v) * 0.08))


# ------------------------------------------------------------------ surface
class Surf:
    def __init__(self, cols, deform=None):
        C = np.array(cols, float)                      # (cols, rows, 3)
        self.M = C.shape[1]
        mir = C[:, 1:3][:, ::-1] * [1, -1, 1]
        end = 2 * C[:, -1:] - C[:, -2:-1]
        C = np.concatenate([mir, C, end], 1)
        d = np.linalg.norm(np.diff(C[:, 2:-1], axis=0), axis=2).mean(1)
        self.t = np.r_[0, np.cumsum(d)]
        self.umax = self.t[-1]
        self.vmax = self.M - 1.0
        self.sp = make_interp_spline(self.t, C.reshape(len(C), -1), k=3, bc_type='natural')
        self.deform = deform

    def base(self, u, v):
        if not len(u): return np.zeros((0, 3))
        u = np.clip(u, 0, self.umax); v = np.clip(v, -1.0, self.vmax)
        C = self.sp(u).reshape(len(u), -1, 3)
        i = np.minimum(np.floor(v).astype(int), self.M - 2); s = (v - i)[:, None]
        k = np.arange(len(u)); i = i + 2
        w = [(1 - s)**3 / 6, (3 * s**3 - 6 * s**2 + 4) / 6, (-3 * s**3 + 3 * s**2 + 3 * s + 1) / 6, s**3 / 6]
        return sum(w[j] * C[k, i + j - 1] for j in range(4))

    def __call__(self, u, v):
        u = np.asarray(u, float).ravel(); v = np.asarray(v, float).ravel()
        P = self.base(u, v)
        if self.deform is not None:
            P = self.deform(P, u, v)
        return P

    def normal(self, u, v, e=2e-3):
        ev = 0.02
        du = self(np.minimum(u + e, self.umax), v) - self(np.maximum(u - e, 0), v)
        dv = self(u, np.minimum(v + ev, self.vmax)) - self(u, np.maximum(v - ev, -1))
        n = norm(np.cross(du, dv))
        # rows run from the centre outwards, columns run rearwards -> flip so that n points outside
        return -n if self._flip() else n

    def _flip(self):
        if not hasattr(self, '_f'):
            u = np.array([self.umax * .45]); v = np.array([0.4])
            a = self(u + .01, v) - self(u - .01, v); b = self(u, v + .05) - self(u, v - .05)
            self._f = np.cross(a, b)[0, 2] < 0
        return self._f

    def grid(self, step):
        """uv grid with roughly constant spacing `step` in metres."""
        uu = np.linspace(0, self.umax, 400)
        n = max(8, int(round(self.umax / step)))
        us = np.linspace(0, self.umax, n + 1)
        vv = np.linspace(0, self.vmax, 200)
        L = 0
        for u0 in np.linspace(self.umax * .1, self.umax * .9, 9):
            P = self(np.full_like(vv, u0), vv); L = L + np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = L / 9
        m = max(8, int(round(L[-1] / step)))
        vs = np.interp(np.linspace(0, L[-1], m + 1), L, vv); vs[0] = 0; vs[-1] = self.vmax
        U, V = np.meshgrid(us, vs, indexing='ij')
        idx = np.arange(U.size).reshape(U.shape)
        q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
        if self._flip(): q = q[:, ::-1]
        return np.stack([U.ravel(), V.ravel()], 1), q

    def find(self, view, a, b, vmin=0, vmax=99, umin=0, umax=99):
        """Closest surface point to a projected location (a, b). Returns (u, v, P, N)."""
        uv, _ = self.grid(0.03)
        k = (uv[:, 1] >= vmin) & (uv[:, 1] <= vmax) & (uv[:, 0] >= umin) & (uv[:, 0] <= umax); uv = uv[k]
        rng = 0.03
        best = None
        for it in range(5):
            P = self(uv[:, 0], uv[:, 1]); d = np.linalg.norm(project(P, view) - [a, b], axis=1)
            j = d.argmin(); best = uv[j]
            g = np.linspace(-1, 1, 9); G = np.stack(np.meshgrid(g * rng, g * rng * 12), -1).reshape(-1, 2)
            uv = best + G; uv[:, 0] = np.clip(uv[:, 0], 0, self.umax); uv[:, 1] = np.clip(uv[:, 1], 0, self.vmax); rng /= 4
        u, v = best[:1], best[1:]
        return u[0], v[0], self(u, v)[0], self.normal(u, v)[0]


# ------------------------------------------------------------------ trimming
class Patch:
    """uv polygon mesh trimmed out of a Surf."""
    def __init__(self, S, step=None, uv=None, faces=None):
        self.S = S
        if uv is None:
            uv, q = S.grid(step); faces = [list(f) for f in q.tolist()]
        self.uv = uv; self.faces = faces

    def copy(self):
        return Patch(self.S, uv=self.uv.copy(), faces=[list(f) for f in self.faces])

    def clip(self, *fields):
        for f in fields: self._clip(f)
        return self

    def _clip(self, field):
        S = self.S; uv = self.uv
        P = S(uv[:, 0], uv[:, 1])
        d = field(P, uv[:, 0], uv[:, 1])
        d = np.where(np.abs(d) < 1e-6, -1e-6, d)
        ins = d < 0
        keep, cut = [], []
        for f in self.faces:
            s = sum(ins[i] for i in f)
            if s == len(f): keep.append(f)
            elif s: cut.append(f)
        edges = {}
        for f in cut:
            for a, b in zip(f, f[1:] + f[:1]):
                if ins[a] != ins[b]: edges.setdefault((min(a, b), max(a, b)), None)
        if edges:
            E = np.array(list(edges)); A = uv[E[:, 0]]; B = uv[E[:, 1]]
            fa = d[E[:, 0]]; lo = np.zeros(len(E)); hi = np.ones(len(E))
            for _ in range(16):
                t = (lo + hi) / 2; q = A + (B - A) * t[:, None]
                fm = field(S(q[:, 0], q[:, 1]), q[:, 0], q[:, 1])
                same = (fm < 0) == (fa < 0)
                lo = np.where(same, t, lo); hi = np.where(same, hi, t)
            t = np.clip((lo + hi) / 2, 0.0, 1.0); q = A + (B - A) * t[:, None]
            base = len(uv)
            for k, e in enumerate(edges): edges[e] = base + k
            uv = np.vstack([uv, q])
        for f in cut:
            g = []
            for a, b in zip(f, f[1:] + f[:1]):
                if ins[a]: g.append(a)
                if ins[a] != ins[b]: g.append(edges[(min(a, b), max(a, b))])
            if len(g) >= 3: keep.append(g)
        self.uv = uv; self.faces = keep
        self._compact()

    def _compact(self):
        # weld coincident points produced by cuts through vertices
        used = sorted({i for f in self.faces for i in f})
        if not used: self.uv = self.uv[:0]; return
        q = np.round(self.uv[used] / [2e-4, 2e-3]).astype(np.int64)
        key = {}; remap = {}; new = []
        for i, k in zip(used, map(tuple, q)):
            if k not in key: key[k] = len(new); new.append(i)
            remap[i] = key[k]
        self.uv = self.uv[new]; fs = []
        for f in self.faces:
            g = [remap[i] for i in f]
            g = [a for a, b in zip(g, g[1:] + g[:1]) if a != b]
            if len(set(g)) >= 3: fs.append(g)
        self.faces = fs

    def loops(self, seam=True):
        """Ordered boundary loops/chains (centre seam v=0 excluded when seam)."""
        cnt = {}
        for f in self.faces:
            for a, b in zip(f, f[1:] + f[:1]): cnt[(a, b)] = 1
        nxt = {}
        for (a, b) in cnt:
            if (b, a) not in cnt:
                if seam and self.uv[a, 1] < 1e-6 and self.uv[b, 1] < 1e-6: continue
                nxt.setdefault(a, []).append(b)
        out = []
        ends = {b for v in nxt.values() for b in v}
        starts = [a for a in nxt if a not in ends] + list(nxt)
        for s in starts:
            if not nxt.get(s): continue
            ch = [s]
            while nxt.get(ch[-1]):
                ch.append(nxt[ch[-1]].pop())
                if ch[-1] == s: break
            closed = ch[-1] == ch[0]
            if closed: ch = ch[:-1]
            if len(ch) >= 2: out.append((ch, closed))
        return out

    def mesh(self, offset=0.0, rim=None, inner=None):
        """-> dict(v, n, f, uv, tag). rim=(radius, depth, segments): rolled edge.
        inner=thickness closes the panel with a second skin (tag 1)."""
        u, v = self.uv[:, 0], self.uv[:, 1]
        P = self.S(u, v); N = self.S.normal(u, v)
        P0 = P + N * offset
        V = [P0]; NN = [N]; F = [list(f) for f in self.faces]; T = [0] * len(F)
        UV = [np.stack([u, P[:, 1] * 0 + v], 1)]
        n0 = len(P)
        if rim or inner:
            r, depth, seg = rim or (0, inner, 1)
            for ch, closed in self.loops():
                c = np.array(ch); p = P0[c]; n = N[c]
                nx = np.roll(p, -1, 0); pv = np.roll(p, 1, 0)
                if not closed: nx[-1] = p[-1]; pv[0] = p[0]
                # skip near-duplicate neighbours for a stable tangent
                tan = norm(nx - pv)
                out = norm(np.cross(tan, n))
                rows = [c]
                angs = list(np.linspace(0, np.pi / 2, seg + 1)[1:]) if r > 0 else []
                for a in angs:
                    V.append(p + out * r * np.sin(a) - n * r * (1 - np.cos(a))); NN.append(norm(n * np.cos(a) + out * np.sin(a)))
                    UV.append(UV[0][c]); rows.append(np.arange(n0, n0 + len(c))); n0 += len(c)
                if r <= 0:
                    V.append(p.copy()); NN.append(out); UV.append(UV[0][c]); rows = [np.arange(n0, n0 + len(c))]; n0 += len(c)
                V.append(p + out * r - n * depth); NN.append(out)
                UV.append(UV[0][c]); rows.append(np.arange(n0, n0 + len(c))); n0 += len(c)
                m = len(c) if closed else len(c) - 1
                for a, b in zip(rows[:-1], rows[1:]):
                    for i in range(m):
                        j = (i + 1) % len(c); F.append([a[j], a[i], b[i], b[j]]); T.append(0)
        if inner:
            k = n0; V.append(P0 - N * inner); NN.append(-N); UV.append(UV[0]); n0 += len(P)
            for f in self.faces: F.append([k + i for i in reversed(f)]); T.append(1)
        return dict(v=np.vstack(V), n=np.vstack(NN), f=F, uv=np.vstack(UV), tag=T)


def mirrored(m):
    s = np.array([1, -1, 1])
    return dict(v=m['v'] * s, n=m['n'] * s, f=[list(reversed(f)) for f in m['f']], uv=m['uv'], tag=list(m['tag']))


def joined(*ms):
    V, N, F, U, T = [], [], [], [], []; k = 0
    for m in ms:
        V.append(m['v']); N.append(m['n']); U.append(m['uv']); T += list(m['tag'])
        F += [[k + i for i in f] for f in m['f']]; k += len(m['v'])
    return dict(v=np.vstack(V), n=np.vstack(N), f=F, uv=np.vstack(U), tag=T)
