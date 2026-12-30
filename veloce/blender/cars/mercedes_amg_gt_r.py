"""Mercedes-AMG GT R (C190) on the licensed model by SimonStrikesBack (CC BY 4.0, source/mercedes-amg-gt-r/LICENSE.txt). Its shell is a clean 2k-face cage: subdividing it gives smooth panels."""
import os, sys, math
import numpy as np, bpy
from mathutils import Vector
from lib import bl, mech, imported, licensed
from lib.licensed import SRC
from cars.mercedes_amg_gt import turned
WB = 2.630; NOSE, TAIL, WIDTH = -.80, 3.52, .94; K = WB / 2.64
FRONT = dict(x=0, z=.339, R=.339, rw=.2413, W=.272, track=.800, disc=.195); REAR = dict(x=WB, z=.347, R=.347, rw=.254, W=.318, track=.795, disc=.180)
OBJ = os.path.join(SRC, 'mercedes-amg-gt-r', 'car.obj.gz'); WHEELS = ['five', 'mesh', 'blade10']; EYE = (1.92, .40, 1.07); PAINT = ((.0045, .005, .0065), .28, .24, dict(coat=1, coat_r=.012, flake=.05))
PIVOT = dict(Hood=(.70, 0, .88), Door_Left=(1.00, -.90, .55), Door_Right=(1.00, .90, .55), Trunk=(2.38, 0, 1.24), RearWing=(3.20, 0, .92), Engine=(.24, 0, .345), Transmission=(2.28, 0, .32), Steering_Wheel=(1.40, -.45, .84))
MAT = {'Metal_Car_Color': 'Paint', 'Glass': 'Glass', 'Black_Metal': 'BlackSatin', 'Black': 'BlackPlastic', 'Light_Grey_Leather': 'Alcantara', 'Dark_Grey_Leather': 'Leather', 'Metal': 'Aluminium', 'Mirror': 'Mirror', 'White_Emission': 'LedWhite', 'Red_Emission': 'LedRed', 'Red_Metal': 'Red'}
STAR, SHELL = 336, 5000      # face count of every three-pointed star in the source: no rights, all dropped


def xf(c): return np.stack([(c[:, 0] + 1.39) * K, -c[:, 2], c[:, 1] + .004], 1)
def take(s, f, dy=0.): W = s.W + np.array([0, dy, 0]); return imported.Source.raw(W, s.G[f], s.uv[f].reshape(-1, 2), np.arange(len(f) * 3).reshape(-1, 3), s.mats, s.mi[f])


def narrow(s, gap=.0042, reach=.024):
    """The author drew 12 mm shut lines: bring facing panel edges to an even 4 mm. The strip between them follows because it shares the vertices."""
    p = s.mats.index('Metal_Car_Color'); g = s.groups((s.mi[s.a] == p) & (s.mi[s.b] == p)); m = (s.mi[s.a] == p) != (s.mi[s.b] == p); own = {}; A = []; B = []; G = []
    for a, b, e in zip(s.a[m], s.b[m], s.edge[m]):
        q = int(g[a if s.mi[a] == p else b]); A.append(e[0]); B.append(e[1]); G.append(q)
        for v in e: own.setdefault(int(v), set()).add(q)
    A, B, G = np.array(A), np.array(B), np.array(G); W0 = s.W.copy(); W = s.W; n = 0; E = W0[B] - W0[A]; L = np.maximum((E ** 2).sum(1), 1e-12)
    for v, q in own.items():
        t = np.clip(((W0[v] - W0[A]) * E).sum(1) / L, 0, 1); Q = W0[A] + E * t[:, None]; d = np.linalg.norm(Q - W0[v], axis=1); d[np.isin(G, list(q))] = 9; k = d.argmin()
        if gap < d[k] < reach: W[v] = W0[v] + (Q[k] - W0[v]) * (d[k] - gap) / d[k] / 2; n += 1
    s.W = W; s.finish(); print('narrowed', n, 'of', len(own))


def shell_rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT[m]; mid = b[1] - a[1] > 1.0 and abs(y) < .1
    if m == 'Metal_Car_Color':
        if b[0] - a[0] < .1: return 'Interior|Alcantara'
        if b[0] < 0: return 'FrontBumper|Paint'
        if a[0] < -.7: return 'Hood|Paint'
        if a[0] < 0: return 'Fenders|Paint'
        if a[0] > 2.7: return 'RearBumper|Paint'
        if a[0] > 2.2: return 'Trunk|Paint'
        return 'Body|Paint' if b[0] > 3 else f'Door_{side}|Paint'
    if m == 'Glass': return 'Trunk|Glass' if a[0] > 2.3 else 'Body|Glass' if mid or a[0] > 2 else f'Door_{side}|Glass'
    if m in ('Red_Emission', 'Red_Metal'): return 'Taillights|' + ('LampGlass' if m == 'Red_Metal' else M)      # the surround becomes a clear lens, see tail()
    if m == 'Black' and a[0] > 3.15: return 'Taillights|LampDark'
    if m == 'Black' and b[0] - a[0] > 3: return 'Body|Underbody'
    if m == 'Black_Metal':
        if mid and a[0] > 1: return ('Trunk|' if a[0] > 2 else 'Body|') + ('BlackGloss' if a[0] < 2 else 'BlackSatin')
        if a[0] < -.7 and b[0] > .5: return 'Body|Gap'
        if .3 < a[0] < .42 and b[0] < .8 and z > .8: return 'Hood|BlackPlastic'
        if b[0] - a[0] > 1.5: return 'Body|BlackPlastic'
    if m in ('Dark_Grey_Leather', 'Light_Grey_Leather'): return f'Door_{side}|{M}' if not mid else 'Body|Alcantara' if b[0] > 3 else 'Interior|Leather'
    if m == 'Metal': return f'Door_{side}|Aluminium'
    if b[0] < 0: return 'FrontBumper|' + M
    return ('Fenders|' if x < .9 else 'RearBumper|' if x > 2.6 else f'Door_{side}|') + 'BlackPlastic'


def rule(o, m, a, b):
    c = (a + b) / 2; x, y, z = c; side = 'Right' if y > 0 else 'Left'; M = MAT.get(m)
    if M is None or 'Leather' in m and (b[0] < -.6 or a[0] > 3.4): return None                                                    # plates
    if x < -.6 and abs(y) < .62: return 'FrontBumper|' + ('GrilleBar' if m == 'Metal' else 'BlackSatin') if z > .36 and b[2] - a[2] > .06 else 'FrontBumper|BlackSatin'
    if x < 0: return 'Headlights|' + {'Metal': 'Chrome', 'White_Emission': 'LedWhite'}.get(m, 'LampDark') if z > .5 else 'FrontBumper|BlackSatin'
    if x < 1: return 'Fenders|Chrome'
    if x > 3: return 'RearWing|' + ('Carbon' if m == 'Black_Metal' else M) if z > .85 else 'RearBumper|BlackPlastic' if b[1] - a[1] > .6 else 'Exhaust|BlackGloss'
    if abs(y) > .76 and (z > .86 or x > 1.7): return f'Door_{side}|' + ('BlackGloss' if m != 'Mirror' else 'Mirror')
    if a[0] > 1.45 and b[2] > 1: return 'Seats|' + M
    if y < 0 and a[0] > 1.23 and .24 < -y < .62 and a[2] > .67: return 'Steering_Wheel|' + ('Aluminium' if m == 'Metal' else M)
    return ('Dashboard|' if b[0] < 1.42 and z > .66 and z < 1.05 else 'Interior|') + M


def rim_rule(o, m, a, b):
    x, y, z = (a + b) / 2; return ('F' if x < WB / 2 else 'R') + ('R' if y > 0 else 'L') + ('|RimDark' if m == 'Black_Metal' else '|Rim')


def lens(s, sd):
    """The source has open lamps: a clear cover spans the opening, relaxed like a soap film."""
    p, d = s.mats.index('Metal_Car_Color'), s.mats.index('Black'); c = s.W[s.edge].mean(1); E = s.edge[((s.mi[s.a] == p) & (s.mi[s.b] == d) | (s.mi[s.a] == d) & (s.mi[s.b] == p)) & (c[:, 0] > -.74) & (c[:, 0] < -.12) & (c[:, 1] * sd > .50) & (c[:, 2] > .49)]; N = {}
    for a, b in E: N.setdefault(int(a), []).append(int(b)); N.setdefault(int(b), []).append(int(a))
    best = []
    while N:
        st = min(N, key=lambda v: len(N[v])); L = [st]
        while True:
            q = [v for v in N[L[-1]] if v not in L]
            if not q: break
            L.append(q[0])
        for v in L: N.pop(v)
        N = {v: [w for w in q if w in N] for v, q in N.items()}
        if len(L) > len(best): best = L
    P = s.W[best]; print('lens', sd, len(best), P.min(0).round(2), P.max(0).round(2)); ring = np.array([v[:] for v in bl.spline([Vector(v) for v in (np.roll(P, 1, 0) + 6 * P + np.roll(P, -1, 0)) / 8], 5, True)]); n, R = len(ring), 14; mid = ring.mean(0); X = np.stack([mid + (ring - mid) * k / R for k in range(1, R + 1)])
    for _ in range(400): X[1:-1] = (X[:-2] + X[2:] + np.roll(X[1:-1], 1, 1) + np.roll(X[1:-1], -1, 1)) / 4; mid = X[0].mean(0); X[0] = (mid + X[1] + np.roll(X[0], 1, 0) + np.roll(X[0], -1, 0)) / 4
    out = np.array([-.72, .62 * sd, .32]); out /= np.linalg.norm(out); bulge = (1 - (np.arange(1, R + 1) / R) ** 2)[:, None, None] * .012; X = X + out * bulge - out * .003
    V = [tuple(X[0].mean(0) + out * .001)] + [tuple(v) for v in X.reshape(-1, 3)]; F = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)] + [[1 + r * n + i, 1 + (r + 1) * n + i, 1 + (r + 1) * n + (i + 1) % n, 1 + r * n + (i + 1) % n] for r in range(R - 1) for i in range(n)]
    me = bpy.data.meshes.new('Lens'); me.from_pydata(V, [], F); me.update(); f = np.mean([np.dot(q.normal, out) for q in me.polygons])
    if f < 0: me.flip_normals()
    me.materials.append(bl.mat('LampGlass')); o = bl.link(bpy.data.objects.new('Lens', me)); bl.shade(o); return o


def grille(slats):
    """Panamericana grille: the source carries twice too many flat bars, so its bars only give the opening and the curvature. 15 slim chrome blades over a black lattice."""
    slats = [v for v in slats if abs(v[:, 1].mean()) > .10]; y = np.array([abs(v[:, 1].mean()) for v in slats]); fit = lambda q, n: np.poly1d(np.polyfit(y, q, n))
    top, low = fit([v[:, 2].max() for v in slats], 4), fit([v[:, 2].min() for v in slats], 4); front = {k: fit([v[np.abs(v[:, 2] - z).argsort()[:6], 0].min() for v in slats for z in [zf(v)]], 2) for k, zf in (('t', lambda v: v[:, 2].max()), ('m', lambda v: v[:, 2].mean()), ('b', lambda v: v[:, 2].min()))}
    lim = y.max(); print('grille', len(slats), round(float(lim), 3), round(float(low(0)), 3), round(float(top(0)), 3)); out = []
    at = lambda q, t: (lambda a: Vector((float(front['b'](a) * (1 - t) * (1 - 2 * t) + 4 * t * (1 - t) * front['m'](a) + t * (2 * t - 1) * front['t'](a)), q, float(low(a) + (top(a) - low(a)) * t))))(max(.08, abs(q)))
    for q in np.linspace(-lim, lim, 15):
        path = [at(q, t) for t in np.linspace(.01, .99, 9)]; blade = [(.0048 * math.cos(a), .0055 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14, endpoint=False)]
        out.append(bl.sweep('Grille_Blade', path, blade, 'Chrome', up=(1, 0, 0))); back = [v + Vector((.016, 0, 0)) for v in path]; out.append(bl.sweep('Grille_Web', back, [(-.0022, -.015), (.0022, -.015), (.0022, .015), (-.0022, .015)], 'BlackGloss', up=(1, 0, 0)))
    for t in (.17, .34, .5, .66, .83): out.append(bl.sweep('Grille_Rail', [at(q, t) + Vector((.026, 0, 0)) for q in np.linspace(-lim, lim, 25)], [(-.0035, -.010), (.0035, -.010), (.0035, .010), (-.0035, .010)], 'BlackGloss'))
    return out


def tail(s, sd):
    """Depth for the painted-on tail lamps: a red reflector bowl under the lens and an LED tube running round the slot."""
    c = s.W[s.G].mean(1); f = np.nonzero((s.mi == s.mats.index('Red_Metal')) & (c[:, 1] * sd > 0) & (c[:, 0] > 3))[0]; G = s.G[f]; ids, F = np.unique(G, return_inverse=True); F = F.reshape(-1, 3); P = s.W[ids]; d = np.array([.62, .62 * sd, .28]); d /= np.linalg.norm(d)
    ec = {}; [ec.__setitem__(tuple(sorted(e)), ec.get(tuple(sorted(e)), 0) + 1) for t in F for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]; N = {}
    for (a, b), n in ec.items():
        if n == 1: N.setdefault(a, []).append(b); N.setdefault(b, []).append(a)
    loops = []
    while N:
        L = [next(iter(N))]
        while any(v not in L for v in N[L[-1]]): L.append(next(v for v in N[L[-1]] if v not in L))
        [N.pop(v) for v in L]; loops.append(L)
    size = lambda L: np.ptp(P[L][:, 1]) * np.ptp(P[L][:, 2]); outer, inner = sorted(loops, key=size, reverse=True)[:2]; I = P[inner]; t = np.linspace(0, 1, 9)[:, None]
    fine = np.concatenate([I[k] + (I[(k + 1) % len(I)] - I[k]) * t for k in range(len(I))]); ring = [Vector((q + fine[np.linalg.norm(fine - q, axis=1).argmin()]) / 2 - d * .004) for q in P[outer]]
    me = bpy.data.meshes.new('Bowl'); me.from_pydata([tuple(q) for q in P - d * .011], [], F.tolist()); me.materials.append(bl.mat('Red')); return [bl.link(bpy.data.objects.new('Bowl', me)), bl.tube('Tail_Led', bl.spline(ring, 6, True), .0032, 'LedRed', 8, closed=True)]


def car(step=.012, hi=True, only=None):
    P = {}; put = lambda n, *o: P.setdefault(n, []).extend(o); objs = {}; bl.SPEC['Paint'] = PAINT; C = sys.modules[__name__]
    S = list(imported.parse(OBJ, xf).values())[0]; S.mats = [m.split('__')[2] for m in S.mats]; lab = licensed.components(S); L = {k: [] for k in ('shell', 'fine', 'dense', 'wheel')}; slats = []
    for i in range(lab.max() + 1):
        f = np.nonzero(lab == i)[0]; a, b = S.box(f); c = (a + b) / 2
        if len(f) == STAR or len(f) == 6 and S.mats[S.mi[f[0]]] == 'Metal': continue
        if abs(c[1]) > .6 and min(abs(c[0]), abs(c[0] - WB)) < .36 and c[2] < .72:
            if len(f) in (416, 5636): L['wheel'].append(f)
            continue
        if c[0] < -.6 and abs(c[1]) < .56 and .36 < a[2] and b[1] - a[1] < .035 and len(f) < 60: slats.append(S.W[S.G[f].ravel()]); continue
        L['shell' if len(f) > SHELL and b[0] - a[0] > 3 else 'fine' if len(f) < 1300 and c[0] > -.6 else 'dense'].append(f)
    src = {k: take(S, np.concatenate(v)) for k, v in L.items()}; narrow(src['shell']); put('FrontBumper', *grille(slats))
    every = tuple(S.mats); ext = licensed.sort({'shell': src['shell']}, shell_rule, 3 if hi else 2, crease=38, scene=False, fine=every, hold=True); wh = src.pop('wheel'); shell = src.pop('shell')
    for n, v in licensed.sort(src, rule, lambda n: 1 if n == 'fine' else 0, scene=False).items(): ext.setdefault(n, []).extend(v)
    for n, v in ext.items(): put(n, *v)
    licensed.linings(put, ext, hi, (('Hood', 'BlackSatin', .010), ('Trunk', 'BlackSatin', .010), ('Fenders', 'BlackPlastic', .012), ('FrontBumper', 'BlackPlastic', .012), ('RearBumper', 'BlackPlastic', .012)))
    put('Headlights', *[lens(shell, s) for s in (1, -1)]); put('Taillights', *tail(shell, 1), *tail(shell, -1)); put('FrontBumper', *[bl.box('Duct_Back', (.012, .36, .34), (-.425, y * .66, .35), 'BlackPlastic') for y in (1, -1)], *[bl.box('Duct_Inner', (.012, .24, .26), (-.605, y * .50, .33), 'BlackPlastic') for y in (1, -1)]); rims = licensed.sort({'wheel': wh}, rim_rule, 0, scene=False)
    for k, v in rims.items():
        s = 1 if k[1] == 'R' else -1; x = 0 if k[0] == 'F' else WB; y = max(abs(q.co.y) for o in v for q in o.data.vertices); v.append(bl.cyl('Hub_Cap', .036, .030, (x, s * (y - .040), .34), 'BlackGloss', 'y', 40, bev=.004))
    licensed.corners(objs, S, rims, (FRONT, REAR), ('275/35 ZR19', '325/30 ZR20'), hi)
    k = licensed.Rig(C, hi); E = (.24, 0, .345); k.running_gear(turned(mech.v_engine(8, E, 90, hi, 'BlackGloss', True), E), mech.gearbox((2.28, 0, .32), .50, .155, .10, 1, hi, 'DCT'), .70, .76, prop=(.70, 2.05, .29)); k.differential(WB + .10, .335, .12)
    k.exhaust([], (.85, .20, .20), [(1.5, .22, .18), (2.0, .28, .19), (2.5, .40, .24)], (3.10, .42, .28), [(.055, .300, 3.42)], .034, (.13, .30, .085)); k.tub(1.00, 2.36, .745, .40, (.70, .76), 'Aluminium', (.80, .84), tank=(2.42, .56))
    for n, v in k.parts.items(): put(n, *v)
    put('Steering_Wheel', bl.cyl('Wheel_Cap', .036, .016, (1.412, -.45, .825), 'Leather', 'x', 40, bev=.004))
    mid = (WB / 2, 0, .4); return objs | {n: bl.join(n, v, PIVOT.get(n) or mid) for n, v in P.items()}
