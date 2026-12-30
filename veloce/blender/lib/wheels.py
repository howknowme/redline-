"""Wheels, tyres and brakes. Local frame: axis = Z, outer face towards +Z."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from . import bl


def tyre(R, rw, W, hi=True):
    """R tyre radius, rw rim radius, W section width. Real tread blocks: grooves are cut geometry."""
    h = W / 2; sh = R - rw
    prof = [(rw - .004, -h * .80), (rw + .006, -h * .87), (rw + sh * .22, -h * .955), (rw + sh * .45, -h * 1.0), (rw + sh * .68, -h * .985), (R - .016, -h * .93), (R - .006, -h * .86), (R - .0015, -h * .78)]
    seg = 120 if hi else 72
    # tread across: ribs with circumferential grooves
    ribs = [-.78, -.50, -.46, -.17, -.13, .13, .17, .46, .50, .78]
    tread = []
    for i in range(0, len(ribs), 2):
        a, b = ribs[i], ribs[i + 1]
        if i: tread.append((R - .007, h * a))
        tread.append((R - .0002 - .002 * a * a, h * a)); tread.append((R - .0002 - .002 * b * b, h * b))
        if i < len(ribs) - 2: tread.append((R - .007, h * b))
    full = prof[:-1] + tread + [(r, -z) for r, z in reversed(prof[:-1])]
    o = bl.lathe('Tyre', full, 'Rubber', seg, angle=30)
    parts = [o]
    if hi:
        # shoulder sipes: thin dark slots modelled as inset wedges
        bm = bmesh.new(); n = 64
        for side in (-1, 1):
            for i in range(n):
                t = 2 * math.pi * i / n; skew = .035 * side
                pts = []
                for (z, dt) in ((.80, 0), (.54, skew)):
                    for d in (-.0045, .0045): pts.append((R - .0012 + (.0016 if z < .7 else -.0005), t + dt + d, side * h * z))
                vs = [bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, a, z in pts]
                f = bm.faces.new([vs[0], vs[1], vs[3], vs[2]]); f.normal_update()
                if f.normal.dot(Vector((math.cos(t), math.sin(t), 0))) < 0: f.normal_flip()
        parts.append(bl.bm_obj('Sipes', bm, 'Gap'))
        # raised sidewall rings
        for r0 in (rw + sh * .30, rw + sh * .62):
            parts.append(bl.lathe('Ring', [(r0, h * .965), (r0 + .002, h * .998 + .001), (r0 + .004, h * .965)], 'Rubber', seg))
    return bl.join('Tyre', parts)


def barrel(rw, W, mat='Rim'):
    """Rim barrel with lip, drop centre and bead seats. Front face at +W/2."""
    h = W / 2; t = .006
    outer = [(rw + .012, h), (rw + .013, h - .006), (rw + .003, h - .012), (rw - .002, h - .035), (rw - .018, h - .06), (rw - .020, -h + .05), (rw - .002, -h + .03), (rw + .003, -h + .012), (rw + .012, -h + .004), (rw + .012, -h)]
    inner = [(r - t - (.004 if abs(z) > h - .02 else 0), z) for r, z in reversed(outer)]
    inner[-1] = (rw - .004, h - .001); inner[-2] = (rw - .007, h - .010)
    return bl.lathe('Barrel', outer + inner, [mat], 96, closed=True, angle=32)


def spoke(root, tip, z0, z1, w0, w1, th0, th1, mat, bend=0.0, n=5):
    """Forged spoke: lofted trapezoid section from hub (angle, radius) to rim, with a chamfered ridge."""
    (a0, r0), (a1, r1) = root, tip
    A = Vector((r0 * math.cos(a0), r0 * math.sin(a0), z0)); B = Vector((r1 * math.cos(a1), r1 * math.sin(a1), z1))
    secs = []
    d = (B - A); d.z = 0; d.normalize(); s = Vector((-d.y, d.x, 0))
    for i in range(n):
        t = i / (n - 1); p = A.lerp(B, t); p.z = z0 + (z1 - z0) * (t**1.6) - bend * math.sin(math.pi * t)
        w = w0 + (w1 - w0) * t; h = th0 + (th1 - th0) * t
        secs.append([p + s * x + Vector((0, 0, z)) for x, z in ((-w * .5, -h), (-w * .5, -h * .25), (-w * .26, 0), (w * .26, 0), (w * .5, -h * .25), (w * .5, -h))])
    o = bl.loft('Spoke', secs, mat, lv=0); bl.shade(o, 25); bl.bevel(o, .0018, 2, 20); return o


def hub(mat, r=.078, z=.0, lock=True):
    ps = [bl.lathe('Hub', [(.036, z - .055), (r, z - .055), (r, z - .012), (r - .006, z - .004), (.052, z), (.046, z - .012), (.036, z - .012)], mat, 72, closed=True)]
    if lock:
        # centre-lock nut with drive teeth and cap
        ps.append(bl.lathe('Nut', [(.034, z - .02), (.044, z - .02), (.044, z + .004), (.041, z + .008), (.034, z + .008)], 'BlackGloss', 60, closed=True))
        for i in range(12):
            a = 2 * math.pi * i / 12
            ps.append(bl.box('Tooth', (.007, .009, .014), (.0425 * math.cos(a), .0425 * math.sin(a), z + .004), 'BlackPlastic', .0012, (0, 0, a)))
        ps.append(bl.lathe('Cap', [(0, z + .005), (.026, z + .005), (.031, z + .003), (.034, z - .004)], 'BlackGloss', 48))
        ps.append(bl.lathe('CapRing', [(.029, z + .0045), (.031, z + .0062), (.033, z + .0035)], 'Chrome', 48))
    return ps


def bolts(z, r=.056, n=5, mat='Steel'):
    ps = []
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        ps.append(bl.lathe('Bolt', [(0, z + .004), (.007, z + .004), (.0095, z), (.0095, z - .012)], mat, 12)); ps[-1].location = (r * math.cos(a), r * math.sin(a), 0)
    return ps


def rim(style, rw, W, mat='Rim', face=None):
    """face: axial position of the spoke tips; the dish depth follows from W."""
    h = W / 2; z1 = h - .016; z0 = z1 - (.035 if face is None else face)
    ps = [barrel(rw, W, mat)]; pi = math.pi
    if style == 'y5':      # 5 forged Y spokes
        for i in range(5):
            a = 2 * pi * i / 5 + pi / 2
            for s in (-1, 1): ps.append(spoke((a + s * .075, .070), (a + s * .300, rw - .002), z0, z1, .036, .0165, .042, .024, mat, .007))
            ps.append(spoke((a, .058), (a, .118), z0 - .001, z0 + .004, .062, .040, .040, .034, mat))
        ps += hub(mat, .080, z0 + .002)
    elif style == 'mesh':  # magnesium cross-spoke
        for i in range(8):
            a = 2 * pi * i / 8 + pi / 8
            ps.append(spoke((a, .062), (a, rw * .56), z0, z0 + (z1 - z0) * .35, .026, .018, .034, .026, mat))
            for s in (-1, 1):
                ps.append(spoke((a, rw * .54), (a + s * .215, rw - .002), z0 + (z1 - z0) * .34, z1, .015, .012, .025, .020, mat))
                ps.append(spoke((a + s * .07, rw * .36), (a + s * .37, rw * .72), z0 + .002, z0 + (z1 - z0) * .5, .010, .010, .02, .02, mat))
        ps += hub(mat, .076, z0 + .002)
    elif style == 'blade10':
        for i in range(10):
            a = 2 * pi * i / 10
            ps.append(spoke((a, .060), (a + .10, rw - .002), z0, z1, .024, .026, .036, .022, mat, .008))
        ps += hub(mat, .080, z0 + .002)
    elif style == 'five':
        for i in range(5):
            a = 2 * pi * i / 5 + pi / 2
            ps.append(spoke((a, .058), (a, rw - .002), z0, z1, .070, .046, .044, .026, mat, .004))
        ps += hub(mat, .084, z0 + .002, False) + bolts(z0 + .001)
    elif style == 'double5':
        for i in range(5):
            a = 2 * pi * i / 5 + pi / 2
            for s in (-1, 1): ps.append(spoke((a + s * .22, .066), (a + s * .125, rw - .002), z0, z1, .024, .016, .040, .022, mat, .006))
        ps += hub(mat, .084, z0 + .002, False) + bolts(z0 + .001)
    elif style == 'multi7':
        for i in range(7):
            a = 2 * pi * i / 7
            ps.append(spoke((a, .060), (a + .06, rw - .002), z0, z1, .034, .020, .040, .024, mat, .006))
            ps.append(spoke((a + .05, rw * .45), (a + .34, rw - .002), z0 + (z1 - z0) * .3, z1, .018, .012, .026, .018, mat))
        ps += hub(mat, .080, z0 + .002)
    o = bl.join('Rim_' + style, ps); return o


def brake(rd, zc, cal_ang, front=True, hi=True, drilled=True):
    """Ventilated, cross-drilled disc + bell + fixed caliper. Returns (disc, caliper). zc: axial centre."""
    t = .017
    n = 96
    ps = [bl.lathe('Face', [(rd * .60, zc + t), (rd - .001, zc + t), (rd, zc + t - .001), (rd, zc + t * .45), (rd * .60, zc + t * .45)], 'Disc', n, closed=True),
          bl.lathe('Face', [(rd * .60, zc - t), (rd, zc - t), (rd, zc - t * .45), (rd * .60, zc - t * .45)], 'Disc', n, closed=True),
          bl.lathe('Bell', [(.05, zc + t + .022), (rd * .50, zc + t + .020), (rd * .53, zc + t + .012), (rd * .54, zc + t * .2), (rd * .62, zc + t * .2), (rd * .62, zc - t * .2), (rd * .50, zc - t * .2), (.05, zc + t + .010)], 'Aluminium', 72, closed=True)]
    # cooling vanes between the friction rings
    bm = bmesh.new()
    for i in range(48 if hi else 24):
        a = 2 * math.pi * i / (48 if hi else 24)
        m = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((rd * .8, 0, zc)) @ Matrix.Rotation(.35, 4, 'Z') @ Matrix.Diagonal((rd * .38, .004, t * .9, 1))
        bmesh.ops.create_cube(bm, size=1, matrix=m)
    ps.append(bl.bm_obj('Vanes', bm, 'CastMetal'))
    # drilled pattern: dark countersunk discs sitting flush in the friction face
    bm = bmesh.new()
    arms = (24 if hi else 12) if drilled else 0
    for i in range(arms):
        for k in range(5):
            r = rd * (.66 + .066 * k); a = 2 * math.pi * i / arms + .055 * k
            for z, s in ((zc + t + .0003, 1), (zc - t - .0003, -1)):
                vs = [bm.verts.new((r * math.cos(a) + .0034 * math.cos(s * q * math.pi / 4), r * math.sin(a) + .0034 * math.sin(s * q * math.pi / 4), z)) for q in range(8)]
                bm.faces.new(vs)
    ps.append(bl.bm_obj('Holes', bm, 'Gap'))
    for i in range(10):
        a = 2 * math.pi * i / 10; ps.append(bl.lathe('B', [(0, zc + t + .028), (.006, zc + t + .028), (.007, zc + t + .018)], 'Steel', 10)); ps[-1].location = (rd * .44 * math.cos(a), rd * .44 * math.sin(a), 0)
    disc = bl.join('Disc', ps)
    # caliper: monobloc body following the disc arc
    span = .62 if front else .50; r0, r1 = rd * .70, rd + .024; w = .058 if front else .052
    secs = []; N = 9
    for i in range(N):
        u = i / (N - 1); a = cal_ang + (u - .5) * span; e = 1 - .30 * (2 * u - 1)**4
        rin = r0 + (rd * .06) * (2 * u - 1)**2; c, s = math.cos(a), math.sin(a)
        prof = [(rin, -w * .82), (r1 - .014, -w), (r1, -w * .7 * e), (r1, w * .7 * e), (r1 - .014, w * 1.0 * e), (rin, w * .82 * e), (rin, t + .006), (rd + .004, t + .006), (rd + .004, -t - .006), (rin, -t - .006)]
        secs.append([Vector((r * c, r * s, zc + z)) for r, z in prof])
    cs = [bl.loft('Cal', secs, 'Caliper', lv=0)]; bl.shade(cs[0], 30); bl.bevel(cs[0], .004, 3, 25)
    for k in range(3 if front else 2):
        a = cal_ang + (k - (1 if front else .5)) * span * .30; r = rd * .84
        cs.append(bl.lathe('Piston', [(0, w * .86), (.017, w * .86), (.021, w * .80), (.021, w * .5)], 'Caliper', 24)); cs[-1].location = (r * math.cos(a), r * math.sin(a), zc)
    for k in (-1, 1):
        a = cal_ang + k * span * .40; cs.append(bl.lathe('Bolt', [(0, w * .90), (.006, w * .90), (.007, w * .6)], 'Steel', 10)); cs[-1].location = (rd * .97 * math.cos(a), rd * .97 * math.sin(a), zc)
    return disc, bl.join('Caliper', cs)
