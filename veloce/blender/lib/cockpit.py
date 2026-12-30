"""JZA80 cabin, right-hand drive: wrap-around dash, road seats, door cards, trim. Nose = -X, driver at +Y."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from . import bl
from .surf import rounded, smooth_closed, ellipse
from .mech import Rx, Ry, Rz, Tr

DY = .365                                          # driver centreline


def cr(xs, ys, x):
    """Monotone-ish smooth interpolation of key rows ys (K, ...) over xs."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float); x = np.clip(x, xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h; d = np.gradient(ys, xs, axis=0) if len(xs) > 2 else np.repeat((ys[1:] - ys[:1]) / (xs[1] - xs[0]), 2, 0)
    e = lambda a: a.reshape(a.shape + (1,) * (ys.ndim - 1)); t, h = e(t), e(h); return (2 * t**3 - 3 * t**2 + 1) * ys[i] + (t**3 - 2 * t**2 + t) * h * d[i] + (-2 * t**3 + 3 * t**2) * ys[i + 1] + (t**3 - t**2) * h * d[i + 1]


def patch(name, P, mats, tag=None, close_u=False, close_v=False, angle=50, thick=0.):
    """Grid of points (U, V, 3) -> smooth quad surface; tag(u, v) picks a material index per face."""
    U, V = P.shape[:2]; vid = lambda i, j: (i % U) * V + (j % V); F, T = [], []
    for i in range(U if close_u else U - 1):
        for j in range(V if close_v else V - 1): F.append([vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1)]); T.append(tag(i, j) if tag else 0)
    me = bpy.data.meshes.new(name); me.from_pydata(P.reshape(-1, 3).tolist(), [], F); mats = mats if isinstance(mats, (list, tuple)) else [mats]; [me.materials.append(bl.mat(m)) for m in mats]; me.polygons.foreach_set('material_index', np.array(T, np.int32)); o = bl.link(bpy.data.objects.new(name, me)); bl.shade(o, angle)
    if thick: bl.mod(o, 'SOLIDIFY', thickness=thick, offset=-1)
    return o


def rows(sec, n):
    """Resample a list of control points (K, D) to n points by smooth arc-length interpolation."""
    s = np.asarray(sec, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s, axis=0), axis=1))]); return cr(d, s, np.linspace(0, d[-1], n))


def stitches(path, normal, mat='StitchGrey', step=.0062, w=.0012, l=.0042, off=.0004):
    """Row of individual thread stitches on a path."""
    P = [Vector(p) for p in path]; S = [0]; [S.append(S[-1] + (b - a).length) for a, b in zip(P, P[1:])]; bm = bmesh.new(); n = int(S[-1] / step)
    for k in range(n):
        d = (k + .5) * step; i = min(max(int(np.searchsorted(S, d)) - 1, 0), len(P) - 2); t = (P[i + 1] - P[i]).normalized(); c = P[i] + t * (d - S[i]); N = Vector(normal(c) if callable(normal) else normal).normalized(); b = N.cross(t).normalized(); N = t.cross(b)
        bmesh.ops.create_cube(bm, size=1, matrix=Tr(c + N * off) @ Matrix((t, b, N)).transposed().to_4x4() @ Matrix.Diagonal((l, w, w, 1)))
    return bl.bm_obj('Stitches', bm, mat, smooth=False)


# ------------------------------------------------------------------ seat
def seat(x, y, z, hi=True, mats=('Leather', 'SeatCloth')):
    """Road bucket: cushion and backrest as continuous padded surfaces with bolsters, seams, piping, head restraint, rails."""
    out = []; nu, nv = (44, 56) if hi else (24, 30); tv = np.linspace(-1, 1, nv)
    def pad(name, keys, frame):
        # keys: s, half width, bolster height, bolster start, thickness, centre crown
        K = np.array(keys, float); s = np.linspace(0, 1, nu); q = cr(K[:, 0], K[:, 1:], s); P = np.zeros((nu, nv, 3)); B = np.zeros((nu, nv, 3))
        for i in range(nu):
            w, h, b, th, c = q[i]; a = np.abs(tv); k = np.clip((a - b) / (1 - b), 0, 1); prof = c * (1 - (a / max(b, .1))**2).clip(0) + h * np.sin(np.pi * np.clip(k * .78, 0, 1))**1.25; groove = -.006 * np.exp(-((a - b) / .035)**2); e = -th * np.clip((a - .93) / .07, 0, 1)**2
            quilt = (-.0040 * np.exp(-((((s[i] * 7) % 1) - .5) / .07)**2) * (a < b * .96) * (.10 < s[i] < .90)); P[i] = [frame(s[i], t * w, v) for t, v in zip(tv, prof + groove + e + quilt)]; B[i] = [frame(s[i], t * w * .96, -th) for t in tv]
        edge = np.concatenate([P, B[:, ::-1]], 1); lim = q[:, 2]
        def tag(i, j): return 1 if j < nv and abs(tv[min(j, nv - 1)]) < lim[min(i, nu - 1)] * .97 else 0
        o = patch(name, edge, mats, tag, close_v=True, angle=80); out.append(o)
        for k in (0, -1): cap = [Vector(p) for p in edge[k]]; me = bpy.data.meshes.new('Cap'); me.from_pydata([v[:] for v in cap], [], [list(range(len(cap)))]); me.materials.append(bl.mat(mats[0])); out.append(bl.link(bpy.data.objects.new('Cap', me)))
        for sd in (1, -1):
            for dv, m in ((.018, 'StitchGrey'), (-.018, 'StitchGrey')): out.append(stitches([Vector(frame(si, sd * (qi[2] + dv) * qi[0], .0015 + qi[4] * .02)) for si, qi in zip(s[2:-2], q[2:-2])], lambda c: frame.n))
        return P
    ca, sa = math.cos(math.radians(9)), math.sin(math.radians(9))
    def fc(s, v, h): d = .50 * s; e = .030 * (np.clip((s - .86) / .14, 0, 1))**2; return (x + .11 - d * ca - h * sa * .0, y + v, z + .215 + d * sa + h - e * 1.4 - .014 * math.sin(math.pi * s))
    fc.n = (0, 0, 1)
    pad('Cushion', [(0, .205, .030, .60, .10, .004), (.12, .235, .050, .60, .12, .008), (.5, .245, .058, .61, .13, .008), (.85, .240, .044, .63, .12, .010), (1, .215, .018, .66, .07, .004)], fc)
    rec = math.radians(23); cb, sb = math.cos(rec), math.sin(rec)
    def fb(s, v, h): d = .64 * s; lum = .022 * math.sin(math.pi * min(1, s * 1.5)); hh = h + lum; k = .045 * np.clip((s - .85) / .15, 0, 1)**2; return (x + .070 + d * sb - hh * cb + k * .8, y + v, z + .245 + d * cb + hh * sb - k * .3)
    fb.n = (-cb, 0, sb)
    pad('Backrest', [(0, .205, .045, .60, .09, .004), (.10, .235, .075, .58, .10, .006), (.35, .250, .088, .57, .10, .008), (.62, .245, .066, .62, .095, .008), (.80, .226, .036, .66, .085, .008), (.90, .200, .020, .70, .075, .006), (.96, .168, .008, .74, .060, .004), (.99, .125, .0, .78, .035, .001), (1, .092, .0, .8, .012, .0)], fb)
    # head restraint on posts
    top = Vector(fb(1, 0, -.03)); d = Vector((sb, 0, cb)); f = Vector((-cb, 0, sb)); R = [[top + d * (.055 + zz) + f * (fx + .010) + Vector((0, yy, 0)) for yy, fx in ((-w, -.012), (-w * .96, .022 * k), (-w * .5, .040 * k), (0, .044 * k), (w * .5, .040 * k), (w * .96, .022 * k), (w, -.012), (w * .9, -.040 * k), (0, -.052 * k), (-w * .9, -.040 * k))] for zz, w, k in ((0, .095, .55), (.018, .118, 1), (.085, .125, 1.1), (.140, .112, .95), (.158, .085, .5))]
    out.append(bl.loft('Head_Restraint', R, mats[0], 2)); out += [bl.tube('Post', [top + d * -.03 + Vector((0, q * .045, 0)), top + d * .08 + Vector((0, q * .045, 0))], .006, 'Chrome', 14, 3) for q in (1, -1)]
    # shell back, side valance, recliner, rails
    P = np.array([[fb(s, v, -.098 - .020 * math.sin(math.pi * s) * (1 - (v / .2)**2 * .6)) for v in np.linspace(-1, 1, 14) * (.19 - .075 * max(0, (s - .55) / .35)**2)] for s in np.linspace(.03, .90, 16)]); out.append(patch('Seat_Shell', P, 'BlackPlastic'))
    for q in (1, -1):
        out.append(bl.extrude('Valance', rounded([(-.36, .10), (.12, .06), (.16, .15), (.10, .23), (-.34, .235)], .03), .012, 'BlackSatin', Tr(x, y + q * .232, z) @ Rx(math.pi / 2), .004)); out.append(bl.box('Rail', (.52, .035, .022), (x - .10, y + q * .17, z + .035), 'Zinc', .003)); out.append(bl.box('Rail_Slide', (.40, .028, .050), (x - .10, y + q * .17, z + .068), 'BlackPlastic', .004))
    s = 1 if y > 0 else -1; out.append(bl.cyl('Recliner', .030, .018, (x + .08, y + s * .243, z + .20), 'BlackPlastic', 'y', 28, bev=.004)); out.append(bl.box('Recline_Lever', (.11, .014, .022), (x - .01, y + s * .246, z + .175), 'BlackSatin', .006, seg=3))
    # belt stalk and buckle on the tunnel side
    out.append(bl.box('Buckle', (.030, .022, .075), (x + .10, y - s * .255, z + .275), 'BlackSatin', .005)); out.append(bl.box('Buckle_Press', (.022, .016, .010), (x + .10, y - s * .255, z + .313), 'Red', .002)); out.append(bl.box('Buckle_Stalk', (.026, .010, .16), (x + .115, y - s * .252, z + .17), 'BlackPlastic', .003)); return out


# ------------------------------------------------------------------ steering wheel
def wheel(c, tilt=math.radians(23), R=.187):
    """Three-spoke airbag wheel of the turbo cars: thumb grips, padded hub, column shroud, stalks."""
    M = Tr(*c) @ Matrix(((0, -math.sin(tilt), math.cos(tilt), 0), (1, 0, 0, 0), (0, math.cos(tilt), math.sin(tilt), 0), (0, 0, 0, 1))); out = []
    def add(o): o.matrix_basis = M @ o.matrix_basis; out.append(o); return o
    n = 112; th = [2 * math.pi * i / n for i in range(n)]; grip = lambda a: 1 + .16 * sum(math.exp(-(((a - q + math.pi) % (2 * math.pi) - math.pi) / .16)**2) for q in (math.radians(28), math.radians(152)))
    P = np.array([[((R + .0155 * grip(a) * math.cos(b) * .92) * math.cos(a), (R + .0155 * grip(a) * math.cos(b) * .92) * math.sin(a), .0165 * grip(a) * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 20, endpoint=False)] for a in th]); add(patch('Rim_Leather', P, 'LeatherWheel', close_u=True, close_v=True, angle=180))
    add(stitches([Vector(((R - .0148) * math.cos(a), (R - .0148) * math.sin(a), .0)) for a in np.linspace(0, 2 * math.pi, 240)], lambda q: (-q.x, -q.y, 0), step=.0052))
    for a in (math.radians(8), math.radians(172), math.radians(270)):
        d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); add(bl.loft('Spoke', [[d * r + s * (q * w) + Vector((0, 0, z + dz)) for q, dz in ((-1, -.010), (-1, .004), (-.6, .010), (.6, .010), (1, .004), (1, -.010))] for r, w, z in ((.050, .040, .014), (.100, .030, .008), (.150, .021, .002), (R - .006, .019, 0))], 'BlackSatin', 0)); bl.bevel(out[-1], .003, 2, 25)
    hub = lambda k, z: [Vector((p[0] * k, p[1] * k, z)) for p in smooth_closed([(-.088, .030), (-.075, .058), (0, .066), (.075, .058), (.088, .030), (.080, -.020), (.050, -.062), (0, -.072), (-.050, -.062), (-.080, -.020)], 5)]
    add(bl.loft('Hub', [hub(.92, -.030), hub(1.0, -.012), hub(1.0, .012), hub(.97, .023), hub(.88, .031), hub(.60, .036), hub(.2, .0375)], 'LeatherSoft', 0)); bl.shade(out[-1], 60); add(bl.sweep('Hub_Seam', [p + Vector((0, 0, .0)) for p in hub(.93, .0275)], bl.circ(.0009, 6), 'Gap', closed=True))
    for r, sx, sy in ((.0195, 1, .68),): e = bl.lathe('Mark', [(r * .86, 0), (r * .90, .0018), (r * .97, .0018), (r, 0)], 'Chrome', 40, closed=True); e.matrix_basis = Tr(0, .004, .0372) @ Matrix.Diagonal((sx, sy, 1, 1)); add(e)
    for s in (1, -1):
        for k in range(2): add(bl.box('Horn_Button', (.020, .013, .006), (s * .105, .020 - .020 * k, .0165), 'BlackPlastic', .003, seg=3))
    add(bl.lathe('Column', [(0, -.035), (.046, -.035), (.052, -.050), (.060, -.10), (.068, -.20), (.072, -.32), (0, -.32)], 'BlackPlastic', 40)); add(bl.cyl('Ignition', .017, .03, (.066, -.045, -.12), 'Zinc', (1, -.4, .3), 24, bev=.003)); add(bl.box('Key', (.034, .018, .003), (.098, -.060, -.115), 'Zinc', .001))
    for s in (1, -1): add(bl.sweep('Stalk', bl.spline([Vector((s * .05, .010, -.075)), Vector((s * .11, .022, -.062)), Vector((s * .165, .030, -.050))], 7), bl.circ(.0075, 14, .0055), 'BlackSatin', scale=lambda t: .85 + .45 * t)); add(bl.cyl('Stalk_Ring', .0105, .012, (s * .135, .026, -.057), 'BlackPlastic', (s, .2, .2), 20, bev=.002))
    return out


# ------------------------------------------------------------------ dashboard
def gauges(c, face, hi=True):
    """Three round instruments with printed scales, needles and glass."""
    n = Vector(face).normalized(); u = Vector((0, 1, 0)); v = n.cross(u); v = v if v.z > 0 else -v; F = Matrix((u, v, u.cross(v))).transposed().to_4x4(); out = []; s = 1 if u.cross(v).dot(n) > 0 else -1
    def add(o, q, zz=0.): o.matrix_basis = Tr(Vector(c) + u * q + n * zz) @ F @ o.matrix_basis; out.append(o)
    # reading direction: driver looks towards -x, so +y is on the right
    for q, r, txt, nmax, red, ang in ((0, .062, 'x1000 r/min', 9, 7, 205), (.123, .052, 'km/h', 9, 99, 150), (-.112, .046, 'TURBO', 4, 99, 80)):
        add(bl.lathe('Dial', [(0, 0), (r, 0), (r + .001, .003), (r + .004, .016), (r + .006, .017), (r + .006, .0)], ['GaugeFace', 'BlackSatin'], 72, mi=[0, 1, 1, 1, 1]), q); add(bl.lathe('Dial_Ring', [(r + .001, .0045), (r + .0024, .0062), (r + .0038, .0045)], 'Chrome', 72), q); a0, a1 = math.radians(225), math.radians(-45); bm = bmesh.new(); N = nmax * 5; br = bmesh.new()
        for i in range(N + 1):
            a = a0 + (a1 - a0) * i / N; big = i % 5 == 0; l = .0088 if big else .0048; w = .0014 if big else .0007; (bmesh.ops.create_cube)(br if i / 5 >= red else bm, size=1, matrix=Rz(a) @ Tr(r * .93 - l / 2, 0, .0009) @ Matrix.Diagonal((l, w, .0005, 1)))
        add(bl.bm_obj('Ticks', bm, 'GaugeWhite', smooth=False), q); add(bl.bm_obj('Redline', br, 'GaugeRed', smooth=False), q) if red < 99 else br.free()
        for i in range(nmax + 1):
            a = a0 + (a1 - a0) * i / nmax; add(bl.text('Num', {'x1000 r/min': str(i), 'km/h': str(i * 20), 'TURBO': ('0', '.4', '.8', '1.2', '')[min(i, 4)]}[txt], r * (.20 if nmax < 10 and txt != 'km/h' else .125), .0002, 'GaugeWhite', Tr(r * .70 * math.cos(a), r * .70 * math.sin(a), .0009)), q)
        add(bl.text('Unit', txt, r * .10, .0002, 'GaugeWhite', Tr(0, -r * .38, .0009)), q); a = math.radians(ang); add(bl.extrude('Needle', [(-r * .16, -.0016), (r * .84, -.0005), (r * .84, .0005), (-r * .16, .0016)], .0010, 'GaugeRed', Tr(0, 0, .0052) @ Rz(a), 0), q); add(bl.lathe('Needle_Cap', [(0, .0082), (.0070, .0078), (.0085, .005), (.0085, .001)], 'BlackSatin', 28), q)
    add(bl.box('Odometer', (.034, .010, .0008), (0, -.036, .0009), 'LcdAmber', 0), 0); return out


def dash(hi=True):
    """One continuous moulding: passenger shelf, centre stack that turns towards the driver, instrument hood."""
    out = []; y = np.concatenate([np.linspace(-.71, .71, 150 if hi else 80)])
    # section control points (x, z) from the glass to the knee, per key station in y
    A = {-.71: [(.66, .855), (.80, .868), (.905, .852), (.945, .825), (.948, .775), (.930, .735), (.935, .700), (.925, .640), (.880, .580), (.800, .540)],
         -.40: [(.62, .872), (.80, .884), (.915, .866), (.960, .838), (.962, .785), (.905, .752), (.915, .708), (.955, .672), (.920, .585), (.800, .535)],
         -.17: [(.60, .878), (.80, .892), (.940, .876), (.992, .848), (1.000, .795), (.985, .745), (1.010, .690), (1.040, .620), (1.030, .545), (.880, .500)],
         -.10: [(.60, .879), (.80, .894), (.952, .884), (1.020, .855), (1.040, .800), (1.050, .740), (1.066, .680), (1.085, .610), (1.090, .540), (.900, .490)],
         .06: [(.60, .880), (.80, .898), (.945, .892), (.985, .862), (.985, .800), (.995, .740), (1.012, .680), (1.035, .610), (1.050, .540), (.900, .490)],
         .155: [(.60, .879), (.80, .902), (.965, .905), (1.000, .885), (.955, .820), (.950, .745), (.965, .690), (.985, .620), (.985, .545), (.880, .500)],
         .225: [(.60, .878), (.80, .908), (.985, .925), (1.030, .910), (.905, .835), (.905, .745), (.955, .700), (.960, .630), (.930, .560), (.830, .520)],
         .365: [(.60, .875), (.80, .912), (.995, .934), (1.045, .920), (.900, .838), (.900, .742), (.955, .695), (.955, .620), (.910, .555), (.820, .520)],
         .505: [(.61, .870), (.80, .903), (.980, .920), (1.022, .904), (.905, .832), (.905, .745), (.952, .700), (.950, .630), (.915, .565), (.820, .530)],
         .575: [(.62, .864), (.80, .884), (.945, .890), (.985, .868), (.950, .815), (.945, .755), (.952, .705), (.948, .640), (.905, .575), (.815, .540)],
         .71: [(.66, .855), (.80, .868), (.905, .858), (.945, .835), (.948, .785), (.935, .740), (.938, .700), (.925, .640), (.880, .580), (.800, .540)]}
    ks = sorted(A); nv = 96 if hi else 48; sec = np.array([rows(A[k], nv) for k in ks]); Q = cr(ks, sec, y); P = np.stack([Q[..., 0], np.repeat(y[:, None], nv, 1), Q[..., 1]], -1); kv = np.linspace(0, 1, nv)
    # upper pad = soft vinyl, lower = harder satin
    def tag(i, j): return 0 if kv[j] < .52 else 1
    out.append(patch('Dash_Moulding', P, ['LeatherSoft', 'BlackSatin'], tag, angle=60)); S = lambda yy, k: Vector((*[float(q) for q in (cr(y, P[:, int(k * (nv - 1)), 0], np.array([yy]))[0],)], yy, float(cr(y, P[:, int(k * (nv - 1)), 2], np.array([yy]))[0])))
    out.append(stitches([S(q, .30) + Vector((.0006, 0, .0012)) for q in np.linspace(-.68, .10, 90)], (.5, 0, .8)))
    # instrument binnacle floor, gauges and lens
    gc = Vector((.925, DY, .787)); fn = Vector((.95, 0, .28)); out.append(bl.extrude('Binnacle_Floor', rounded([(-.195, -.060), (.195, -.060), (.200, .030), (.150, .066), (-.150, .066), (-.200, .030)], .03), .004, 'BlackSatin', Tr(gc - fn.normalized() * .006) @ Matrix(((0, -.28, .96, 0), (1, 0, 0, 0), (0, .96, .28, 0), (0, 0, 0, 1))), .001)); out += gauges(gc, fn, hi)
    # centre stack: vents, radio, climate, all square to a face that looks at the driver
    p0, p1, p2 = S(-.095, .50), S(.060, .50), S(-.02, .74); nu = (p1 - p0).normalized(); nd = (p2 - (p0 + p1) / 2).normalized(); nn = nd.cross(nu).normalized(); nn = nn if nn.x > 0 else -nn; up = nn.cross(nu); up = up if up.z > 0 else -up; F = Matrix((nu, up, nn)).transposed().to_4x4(); F.translation = (p0 + p1) / 2 + nn * .004
    def put(o): o.matrix_basis = F @ o.matrix_basis; out.append(o)
    put(bl.extrude('Stack_Bezel', rounded([(-.088, .040), (.088, .040), (.092, -.02), (.090, -.215), (-.090, -.215), (-.092, -.02)], .014), .010, 'BlackGloss' if False else 'BlackSatin', Tr(0, 0, 0), .003, seg=3))
    for q in (-.043, .043): out_v = vent(.076, .050); [put_(put, o, Tr(q, .006, .006)) for o in out_v]
    for zz, h in ((-.062, .046), (-.114, .046)): put(bl.box('Radio', (.166, h, .010), (0, zz, .006), 'BlackGloss', .003)); put(bl.box('Radio_Lcd', (.070, h * .40, .001), (.012, zz + .006, .0115), 'LcdGreen' if zz > -.1 else 'LcdAmber', 0)); [put(bl.cyl('Knob', .0095, .014, (q, zz, .016), 'BlackSatin', 'z', 28, bev=.002)) for q in (-.070, .070)]; [put(bl.box('Key', (.0115, .007, .004), (-.040 + .0145 * i, zz - .014, .0125), 'BlackPlastic', .001)) for i in range(7)]
    put(bl.box('Clock', (.050, .012, .001), (0, .0335 + .012, .004), 'LcdGreen', 0)) if False else None
    for i, q in enumerate((-.056, 0, .056)): put(bl.lathe('Climate_Knob', [(0, .020), (.0145, .020), (.0165, .017), (.0185, .002), (.0215, 0), (0, 0)], 'BlackPlastic', 36)); out[-1].matrix_basis = out[-1].matrix_basis @ Tr(q, -.168, .006); put(bl.box('Pointer', (.0018, .011, .001), (q, -.161, .0265), 'White', 0)); [put(bl.box('Tick', (.0010, .0035, .0004), (0, 0, 0), 'White', 0)) or setattr(out[-1], 'matrix_basis', F @ Tr(q, -.168, .0062) @ Rz(math.radians(-130 + 26 * k)) @ Tr(0, .0255, 0)) for k in range(11)]
    # outboard vents, glovebox line, airbag lid seam, switches
    for yy, k in ((-.625, .50), (.635, .50)):
        c = S(yy, k); f = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))); [put_(lambda o: out.append(o), o, Tr(c + Vector((.002, 0, .004))) @ f) for o in vent(.090, .055)]
    out.append(bl.sweep('Airbag_Seam', [S(q, k) + Vector((.0004, 0, .0004)) for q, k in [(-.56, .20), (-.56, .33), (-.56, .40)] + [(q, .40) for q in np.linspace(-.54, -.24, 14)] + [(-.22, .40), (-.22, .33), (-.22, .20)] + [(q, .20) for q in np.linspace(-.24, -.54, 14)]], bl.circ(.0010, 6), 'Gap', closed=True))
    out.append(bl.sweep('Glovebox_Seam', [S(q, k) + Vector((.0006, 0, 0)) for q, k in [(q, .70) for q in np.linspace(-.60, -.24, 16)] + [(-.225, .78), (-.225, .86)] + [(q, .92) for q in np.linspace(-.24, -.60, 16)] + [(-.615, .86), (-.615, .78)]], bl.circ(.0011, 6), 'Gap', closed=True)); q = S(-.42, .73); out.append(bl.box('Glovebox_Latch', (.010, .070, .020), q + Vector((.004, 0, 0)), 'BlackPlastic', .004, seg=3))
    for i in range(3): q = S(.585 + .034 * i - .02, .66); out.append(bl.box('Switch', (.012, .026, .018), q + Vector((.002, 0, 0)), 'BlackPlastic', .003))
    q = S(.18, .60); out.append(bl.box('Hazard', (.010, .020, .020), q + Vector((.003, 0, 0)), 'Red', .003)); return out


def put_(put, o, M): o.matrix_basis = M @ o.matrix_basis; put(o)


def vent(w, h, n=6):
    """Rectangular air outlet with a deep duct, horizontal slats, a vertical blade row and thumb wheel; faces +Z."""
    fr = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .006, 5); inn = rounded([(-w / 2 + .004, -h / 2 + .004), (w / 2 - .004, -h / 2 + .004), (w / 2 - .004, h / 2 - .004), (-w / 2 + .004, h / 2 - .004)], .004, 5)
    out = [bl.extrude('Vent_Frame', fr, .012, 'BlackSatin', Tr(0, 0, 0), .0018, holes=[inn]), bl.extrude('Vent_Duct', inn, .001, 'Gap', Tr(0, 0, -.005), 0)]
    for i in range(n): out.append(bl.box('Slat', (w - .008, .0014, .011), (0, -h / 2 + .004 + (h - .008) * (i + .5) / n, -.0005), 'BlackPlastic', .0004, (.35, 0, 0)))
    out.append(bl.box('Vent_Tab', (.007, .009, .008), (0, 0, .006), 'BlackSatin', .002)); return out


# ------------------------------------------------------------------ console, doors, trim
def console(hi=True):
    out = []; K = {.98: (.105, .555, .52), 1.10: (.112, .525, .50), 1.24: (.108, .480, .46), 1.40: (.100, .452, .43), 1.58: (.096, .462, .44), 1.66: (.094, .520, .49), 1.86: (.090, .530, .50), 1.98: (.082, .500, .47)}; xs = np.linspace(.98, 1.98, 60 if hi else 30); q = cr(sorted(K), np.array([K[k] for k in sorted(K)]), xs); P = []
    for x, (w, zt, zs) in zip(xs, q): P.append(rows([(-w - .015, .20), (-w - .008, zs - .10), (-w, zs - .02), (-w + .018, zt), (0, zt + .003), (w - .018, zt), (w, zs - .02), (w + .008, zs - .10), (w + .015, .20)], 40))
    P = np.array(P); G = np.stack([np.repeat(xs[:, None], P.shape[1], 1), P[..., 0], P[..., 1]], -1); out.append(patch('Console', G, 'LeatherSoft', angle=70)); top = lambda x: float(np.interp(x, xs, q[:, 1]))
    out.append(bl.box('Shift_Panel', (.19, .118, .006), (1.225, .0, top(1.225) + .006), 'BlackSatin', .002, (0, .27, 0)))
    b = [Vector((1.215, 0, top(1.215) + .008 + z)) for z in (0, .018, .034, .050, .066, .080)]; out.append(bl.loft('Shift_Boot', [[c + Vector((r * math.cos(a) * 1.15, r * math.sin(a), .004 * math.cos(4 * a) * (i % 2))) for a in (2 * math.pi * k / 28 for k in range(28))] for i, (c, r) in enumerate(zip(b, (.052, .046, .036, .029, .020, .012)))], 'LeatherSoft', 1)); out.append(bl.tube('Shift_Lever', [b[-2], b[-1] + Vector((.004, 0, .05))], .0058, 'Chrome', 16, 3)); k = b[-1] + Vector((.006, 0, .078))
    out.append(bl.lathe('Shift_Knob', [(0, .030), (.012, .028), (.0205, .018), (.0230, .004), (.0205, -.012), (.013, -.026), (.010, -.036), (0, -.036)], 'LeatherWheel', 40)); out[-1].matrix_basis = Tr(k); out.append(bl.lathe('Knob_Cap', [(0, .0315), (.0085, .0308), (.0095, .0285)], 'Zinc', 28)); out[-1].matrix_basis = Tr(k); out.append(bl.text('Pattern', '135', .006, .0002, 'White', Tr(k + Vector((0, 0, .0316))) @ Rz(math.pi / 2)))
    # hand brake, ashtray, armrest box, cup recess
    h0 = Vector((1.52, .055, top(1.52) + .002)); out.append(bl.sweep('Hand_Brake', bl.spline([h0, h0 + Vector((-.06, 0, .022)), h0 + Vector((-.21, 0, .050))], 7), bl.circ(.0145, 20, .0125), 'LeatherWheel', scale=lambda t: .72 + .30 * min(1, t * 2.2))); out.append(bl.cyl('Brake_Button', .0075, .020, h0 + Vector((-.220, 0, .052)), 'Chrome', (-1, 0, .22), 20, bev=.002)); out.append(bl.box('Brake_Slot', (.15, .030, .003), h0 + Vector((-.05, 0, .001)), 'BlackPlastic', .001, (0, -.05, 0)))
    out.append(bl.box('Armrest', (.27, .155, .040), (1.80, 0, .545), 'Leather', .018, seg=5)); out.append(stitches([Vector((1.675 + .25 * t, q, .5655)) for q in (-.060,) for t in np.linspace(0, 1, 30)], (0, 0, 1))); out.append(stitches([Vector((1.675 + .25 * t, .060, .5655)) for t in np.linspace(0, 1, 30)], (0, 0, 1)))
    out.append(bl.box('Tray', (.10, .125, .004), (1.085, 0, top(1.085) + .004), 'BlackSatin', .002, (0, .25, 0))); return out


def door_card(s, plane, hi=True):
    """Moulded card following the inner door skin. plane(x, z) -> |y| of the skin."""
    out = []; X = np.linspace(.76, 1.86, 60 if hi else 30); Z = np.linspace(.345, .855, 40 if hi else 22); P = np.zeros((len(X), len(Z), 3))
    for i, x in enumerate(X):
        for j, z in enumerate(Z):
            u, v = (x - X[0]) / (X[-1] - X[0]), (z - Z[0]) / (Z[-1] - Z[0]); arm = .050 * math.exp(-((z - (.600 - .05 * u)) / .030)**2) * min(1, u / .22) * min(1, (1 - u) / .10); bulge = .012 * math.sin(math.pi * u)**.5 * (v > .02); lip = .010 * math.exp(-((v - 1) / .06)**2); P[i, j] = (x, s * (plane(x, z) - .012 - arm - bulge * (1 if v < .55 else .5) - lip), z)
    ins = lambda i, j: 1 if .14 < i / len(X) < .92 and .60 < j / len(Z) < .88 else 0
    out.append(patch('Door_Card', P if s < 0 else P[:, ::-1], ['LeatherSoft', 'SeatCloth'], ins if s < 0 else lambda i, j: ins(i, len(Z) - 2 - j), angle=70)); at = lambda x, z: Vector((x, s * (abs(P[np.abs(X - x).argmin(), np.abs(Z - z).argmin()][1])), z)); n = Vector((0, -s, 0))
    out.append(stitches([at(x, .650) + n * .002 for x in np.linspace(.95, 1.72, 60)], (0, -s, 0)))
    sp = at(.93, .455); out.append(bl.lathe('Speaker_Ring', [(.068, 0), (.084, 0), (.082, .009), (.072, .010), (.068, .004)], 'BlackSatin', 56, closed=True)); out[-1].matrix_basis = Tr(sp) @ bl.axis_mat(n); out.append(bl.lathe('Speaker_Grille', [(0, .009), (.040, .0075), (.069, .003)], 'Mesh', 48)); out[-1].matrix_basis = Tr(sp) @ bl.axis_mat(n)
    bm = bmesh.new()
    for r, k in ((.012, 6), (.024, 12), (.036, 20), (.048, 28), (.060, 36)):
        for i in range(k): bmesh.ops.create_circle(bm, cap_ends=True, segments=8, radius=.0028, matrix=Tr(sp) @ bl.axis_mat(n) @ Tr(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), .0096 - .004 * (r / .069)**2))
    out.append(bl.bm_obj('Speaker_Holes', bm, 'Gap')); h = at(1.02, .715); out.append(bl.extrude('Handle_Cup', rounded([(-.052, -.020), (.052, -.020), (.052, .020), (-.052, .020)], .012), .008, 'BlackSatin', Tr(h + n * .004) @ Rx(math.pi / 2), .002)); out.append(bl.box('Door_Pull', (.078, .008, .016), h + n * .012, 'Chrome', .004, seg=3)); g = at(1.20, .598)
    out.append(bl.box('Switch_Panel', (.17, .040, .010), g + Vector((0, -s * -.012, .018)), 'BlackSatin', .004)); [out.append(bl.box('Window_Switch', (.022, .015, .010), g + Vector((-.05 + .034 * k, s * .012, .026)), 'BlackPlastic', .003)) for k in range(4)]; out.append(bl.sweep('Grab', bl.spline([at(1.40, .625) + n * .004, at(1.46, .640) + n * .030, at(1.62, .640) + n * .030, at(1.68, .625) + n * .004], 7), bl.circ(.011, 16, .014), 'LeatherWheel')); return out


def trim(hi=True, roof=None):
    """Carpet, pedals, rear bench, headliner, pillars, visors, mirror, belts."""
    out = []; Y = np.linspace(-.795, .795, 76); X = np.linspace(.62, 2.02, 60)
    def floor(x, y): t = max(0, 1 - (abs(y) / .16)**4); foot = .22 * max(0, (.80 - x) / .18)**1.4; return .212 + .205 * min(1, t * 1.4) * (.75 + .25 * min(1, (x - .6) / .5)) + foot + .135 * min(1, max(0, (abs(y) - .605) / .045))**2 * (3 - 2 * min(1, max(0, (abs(y) - .605) / .045))) + .11 * (1 / (1 + math.exp(-(x - 1.90) / .015)))
    out.append(patch('Carpet', np.array([[(x, y, floor(x, y)) for y in Y] for x in X]), 'Carpet', angle=60)); [out.append(bl.box('Mat', (.46, .40, .008), (1.02, y, .222), 'Felt', .003)) for y in (DY, -DY)]
    for y, w, h, z in ((DY + .125, .040, .115, .300), (DY + .025, .062, .056, .390), (DY - .075, .058, .054, .390)):
        out.append(bl.box('Pedal', (.012, w, h), (.830, y, z), 'Hose', .005, (0, -.45, 0), 3)); out += [bl.box('Pedal_Rib', (.005, w * .86, .0045), (.8375 + .0045 * (i - 2) * -1, y, z + (i - 2) * h / 6), 'BlackPlastic', .001, (0, -.45, 0)) for i in range(5)]; out.append(bl.tube('Pedal_Arm', [(.825, y, z + .01), (.80, y, .46), (.74, y, .60)], .008, 'Zinc', 10, 5))
    out.append(bl.box('Foot_Rest', (.012, .075, .20), (.790, DY - .175, .335), 'Hose', .005, (0, -.6, 0), 3))
    for s in (1, -1): out.append(patch('Kick_Panel', np.array([[(x, s * (.648 + .06 * max(0, (x - .72) / .10)), z) for z in np.linspace(.30, .80, 10)] for x in np.linspace(.60, .82, 10)])[:, ::s], 'BlackPlastic')); out.append(bl.box('Scuff_Plate', (.92, .060, .006), (1.33, s * .725, .352), 'BlackSatin', .002))
    out.append(patch('Tail_Trim', np.array([[(3.27 - .25 * (abs(y) / .62)**3, y, z) for y in np.linspace(-.62, .62, 20)] for z in np.linspace(.60, .885, 6)]), 'BlackPlastic'))
    # 2+2 bench
    for s in (1, -1):
        c = np.array([[(2.02 + .36 * u, s * (.085 + .43 * v), .405 + .055 * math.sin(math.pi * v)**.6 * (1 - .5 * u) - .10 * u + .02 * math.sin(math.pi * u) - .05 * max(0, .12 - u) / .12) for v in np.linspace(0, 1, 26)] for u in np.linspace(0, 1, 18)]); out.append(patch('Rear_Cushion', c if s > 0 else c[:, ::-1], ['Leather', 'SeatCloth'], lambda i, j: 1 if 5 < j < 19 else 0)); b = np.array([[(2.35 + .24 * u - .045 * math.sin(math.pi * v)**.6, s * (.085 + .43 * v), .34 + .42 * u) for v in np.linspace(0, 1, 26)] for u in np.linspace(0, 1, 22)]); out.append(patch('Rear_Back', b if s < 0 else b[:, ::-1], ['Leather', 'SeatCloth'], lambda i, j: 1 if 5 < j < 19 else 0))
    out.append(patch('Load_Cover', np.array([[(x, y, .762 + .050 * min(1, (x - 2.58) / .5) - .02 * (y / .55)**2) for y in np.linspace(-.56, .56, 12)] for x in np.linspace(2.58, 3.22, 14)]), 'Carpet'))
    for s in (1, -1): out.append(patch('Quarter_Trim', np.array([[(x, s * (.715 - .10 * max(0, (x - 2.2)) - .13 * max(0, (z - .86) / .3)), z) for z in np.linspace(.32, .90 + .0 * x, 16)] for x in np.linspace(1.93, 2.95, 24)])[:, ::s], 'LeatherSoft'))
    if roof:
        gx, gy = np.linspace(1.24, 2.12, 34), np.linspace(-.52, .52, 30); H = np.array([[(x, y, roof(x, y)) for y in gy] for x in gx]); out.append(patch('Headliner', H, 'Headliner', angle=80)); zr = lambda x, y: roof(x, y)
        for s in (1, -1): out.append(bl.box('Sun_Visor', (.150, .38, .014), (1.335, s * .245, zr(1.335, s * .245) - .013), 'Headliner', .006, (0, -.09, 0), 4)); out.append(bl.box('Visor_Label', (.03, .09, .001), (1.36, s * .245, zr(1.36, s * .245) - .0215), 'White', 0, (0, -.09, 0)))
        out.append(bl.box('Map_Lamp', (.075, .13, .020), (1.285, 0, zr(1.285, 0) - .012), 'BlackSatin', .006, seg=3)); out += [bl.box('Map_Lens', (.045, .038, .004), (1.285, q * .032, zr(1.285, 0) - .0225), 'TankWhite', .001) for q in (1, -1)]
    m = Vector((1.165, .0, 1.115)); f = Matrix.Rotation(.16, 4, 'Z') @ Ry(.10); out.append(bl.loft('Mirror_Shell', [[Tr(m) @ f @ Vector((x, a * k, b * k)) for a, b in rounded([(-.122, -.033), (.122, -.033), (.122, .033), (-.122, .033)], .018, 5)] for x, k in ((.010, .98), (.006, 1), (-.008, .96), (-.024, .70), (-.030, .3))], 'BlackSatin', 0)); g = bl.extrude('Mirror_Glass', rounded([(-.116, -.028), (.116, -.028), (.116, .028), (-.116, .028)], .015, 5), .001, 'Mirror', Tr(m) @ f @ Tr(.0108, 0, 0) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), 0); out.append(g); out.append(bl.tube('Mirror_Stem', [m + Vector((-.02, 0, 0)), m + Vector((-.035, 0, .035)), m + Vector((-.012, 0, .088))], .007, 'BlackSatin', 12, 5))
    for s in (1, -1):
        up, lo = Vector((1.985, s * .640, 1.02)), Vector((1.93, s * .690, .33)); web = [(-.023, -.0006), (.023, -.0006), (.023, .0006), (-.023, .0006)]; out.append(bl.sweep('Seat_Belt', bl.spline([up, up.lerp(lo, .5) + Vector((-.012, -.008 * s, 0)), lo], 8), web, 'Belt', up=(0, 1, 0))); out.append(bl.box('Belt_Guide', (.060, .012, .032), up, 'BlackPlastic', .005)); out.append(bl.box('Belt_Tongue', (.045, .004, .050), up.lerp(lo, .42) + Vector((-.012, -.012 * s, 0)), 'Chrome', .002))
    return out
