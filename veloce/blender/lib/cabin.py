"""Driver-focused two-seat cabin. Everything is placed from a few hard points so it can be reused per car."""
import math, bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix
from . import bl
from .surf import rounded, smooth_closed, ellipse
from .mech import Rx, Ry, Rz, Tr, XZ


def seat(x, y, z, shell='Carbon', trim='Leather', hi=True):
    """Fixed-back carbon bucket: shell, bolsters, cushions, harness slots, piping. (x, y, z) = hip point on the floor side."""
    out = []; P = lambda a, b, c: Vector((x + a, y + b, z + c))
    # spine profile: (dx, dz, half width, bolster height)
    prof = [(-.300, .155, .205, .040), (-.18, .120, .235, .075), (-.02, .085, .245, .095), (.10, .100, .250, .110), (.175, .190, .250, .125), (.225, .33, .262, .130), (.275, .48, .262, .110), (.315, .60, .235, .075), (.345, .69, .175, .035), (.368, .78, .135, .018), (.385, .855, .112, .010)]
    def skin(name, off, inset, mats, lv=2, solid=0, rng=None, bol=1.0):
        rows = []
        pr = prof[rng[0]:rng[1]] if rng else prof
        for i, (a, c, w, h) in enumerate(pr):
            j = max(0, min(len(pr) - 1, i)); p0 = pr[max(0, j - 1)]; p1 = pr[min(len(pr) - 1, j + 1)]
            t = Vector((p1[0] - p0[0], 0, p1[1] - p0[1])).normalized(); n = Vector((-t.z, 0, t.x)); w = w - inset; h = h * bol
            row = [(-1.0, h), (-.93, h * .92), (-.72, h * .30), (-.38, .0), (0, -.004), (.38, 0), (.72, h * .30), (.93, h * .92), (1.0, h)]
            rows.append([P(a, w * u, c) + n * (off + d) for u, d in row])
        o = bl.loft(name, rows, mats, lv, caps=False, closed=False)
        if solid: m = bl.mod(o, 'SOLIDIFY', thickness=solid, offset=0); bl.mod(o, 'BEVEL', width=.002, segments=2, limit_method='ANGLE')
        return o
    out.append(skin('Seat_Shell', -.030, -.012, shell, 2, .008)); out.append(skin('Seat_Pad', .0, .004, trim, 2, .022, (0, 9)))
    out.append(skin('Seat_Center', .016, .085, 'Alcantara', 2, .012, (1, 8), .25))
    # headrest cushion
    secs = []
    for t, w, d in ((0, .085, .012), (.12, .102, .030), (.5, .104, .036), (.88, .088, .028), (1, .070, .010)):
        a, c = .338 + .045 * t, .690 + .165 * t; secs.append([P(a - .020 - d * (1 if math.cos(q) > 0 else .3) * abs(math.cos(q))**.6, w * math.copysign(abs(math.sin(q))**.7, math.sin(q)), c) for q in (2 * math.pi * k / 14 for k in range(14))])
    out.append(bl.loft('Headrest', secs, trim, 2))
    # piping / decorative stitching
    for s in (1, -1):
        L = []
        for a, c, w, h in prof[1:9]: L.append(P(a - .020, s * (w - .075), c + .022))
        out.append(bl.tube('Seat_Piping', L, .0018, 'Stitch', 6, 5))
        for k in range(1, 7 if hi else 4):
            a, c, w, h = prof[k + 1]; out.append(bl.tube('Stitch', [P(a - .018, s * (w - .078), c + .020), P(a - .012, s * (w - .02), c + .02 + h * .6)], .0012, 'Stitch', 5, 3))
        out.append(bl.extrude('Belt_Slot', rounded([(-.030, -.012), (.030, -.012), (.024, .012), (-.024, .012)], .008), .012, 'BlackGloss', bl.frame(P(.300, s * .085, .640), (0, 1, 0), (.25, 0, 1)), .003))
        out.append(bl.box('Seat_Rail', (.42, .030, .030), P(-.06, s * .19, .015), 'BlackPlastic', .004)); out.append(bl.box('Seat_Bracket', (.10, .012, .10), P(.02, s * .215, .06), 'Aluminium', .003))
        # three-point belt webbing
    side = 1 if y > 0 else -1
    out.append(bl.sweep('Belt_Web', bl.spline([P(.42, side * .30, .72), P(.33, side * .16, .66), P(.26, side * .06, .50), P(.12, -side * .20, .17)], 8), [(-.022, -.0012), (.022, -.0012), (.022, .0012), (-.022, .0012)], 'Red', up=(1, 0, .4)))
    out.append(bl.box('Buckle', (.035, .022, .075), P(.10, -side * .27, .15), 'Red', .004, (0, .3, 0)))
    return out


def steering_wheel(c, tilt=math.radians(24), R=.178, mark='Red', hi=True, label=True, emblem='Chrome'):
    """Local XY = wheel plane, +Z towards the driver, +Y up."""
    out = []; M = Tr(Vector(c)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Rx(-tilt)
    def add(o): o.matrix_basis = M @ o.matrix_basis; out.append(o); return o
    ring = []
    for i in range(72):
        a = 2 * math.pi * i / 72; r = R * (1 - .055 * max(0, -math.sin(a))**6); ring.append((r * math.cos(a), r * math.sin(a), 0))
    grip = [(.0155 * math.cos(q), .0175 * math.sin(q)) for q in (2 * math.pi * k / 14 for k in range(14))]
    add(bl.sweep('Wheel_Rim', ring, grip, 'Alcantara', closed=True, up=(0, 0, 1), angle=80))
    add(bl.sweep('Wheel_Mark', ring[16:21], [(a * 1.03, b * 1.03) for a, b in grip], mark, up=(0, 0, 1)))
    for s in (1, -1):
        th = [(ring[k][0] * .98, ring[k][1] * .98, .010) for k in (range(6, 13) if s > 0 else range(24, 31))]
        add(bl.sweep('Thumb', th, bl.circ(.011, 10), 'Leather', up=(0, 0, 1), scale=lambda t: .5 + .6 * math.sin(math.pi * t)))
        add(bl.extrude('Spoke', smooth_closed([(.045, .030), (.10, .030), (.165, .026), (.165, -.020), (.11, -.012), (.050, -.030)], 6) * np.array([s, 1]), .014, 'Aluminium', None, .003))
        for k in range(3): add(bl.box('Wheel_Button', (.018, .010, .006), (s * (.085 + .022 * k), .010, .010), 'BlackGloss', .002))
        add(bl.cyl('Wheel_Dial', .010, .010, (s * .070, -.036, .010), 'Aluminium', 'z', 24, bev=.001))
        add(bl.extrude('Paddle', smooth_closed([(.060, .055), (.125, .070), (.145, .030), (.140, -.020), (.075, -.010)], 6) * np.array([s, 1]), .004, 'Carbon', Tr(0, 0, -.034), .001))
    add(bl.extrude('Spoke_Low', smooth_closed([(-.030, -.035), (.030, -.035), (.016, -.10), (.019, -.170), (-.019, -.170), (-.016, -.10)], 6), .014, 'Aluminium', None, .003))
    add(bl.lathe('Airbag', [(0, .022), (.030, .021), (.050, .016), (.058, .006), (.058, -.02), (0, -.02)], 'Leather', 48)); add(bl.lathe('Emblem', [(0, .026), (.012, .0255), (.0145, .022)], emblem, 32))
    add(bl.cyl('Column', .040, .20, (0, 0, -.12), 'BlackPlastic', 'z', 28, bev=.006))
    add(bl.tube('Stalk', [(.04, .01, -.06), (.11, .035, -.055), (.16, .045, -.05)], .007, 'BlackPlastic', 10, 4)); add(bl.tube('Stalk', [(-.04, .01, -.06), (-.11, .035, -.055), (-.16, .045, -.05)], .007, 'BlackPlastic', 10, 4))
    return out, M


def gauge_cluster(c, hi=True, w=.36, h=.105, dials=5):
    out = []; F = bl.frame(c, (0, 1, 0), (-.30, 0, 1)); F = F if (F.to_3x3() @ Vector((0, 0, 1))).x > 0 else F @ Ry(math.pi)
    def add(o): o.matrix_basis = F @ o.matrix_basis; out.append(o)
    add(bl.extrude('Cluster_Glass', rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .02), .010, 'BlackGloss', None, .002))
    rr = [.031, .039, .052, .039, .031][:dials] if dials == 5 else [.046] * dials
    xs = [-.145, -.083, 0, .083, .145] if dials == 5 else [(i - (dials - 1) / 2) * .11 for i in range(dials)]
    for r, x in zip(rr, xs):
        add(bl.lathe('Dial_Ring', [(r - .002, .005), (r, .0085), (r + .002, .005)], 'Chrome', 48)); out[-1].matrix_basis = out[-1].matrix_basis @ Tr(x, 0, 0)
        n = 9
        for i in range(n * 2 - 1):
            a = math.radians(225 - 270 * i / (n * 2 - 2)); L = .008 if i % 2 == 0 else .004
            t = bl.box('Tick', (L, .0012, .0008), (0, 0, 0), 'LedWhite', 0); t.matrix_basis = Tr(x + (r - .005 - L / 2) * math.cos(a), (r - .005 - L / 2) * math.sin(a), .0056) @ Rz(a); add(t)
        a = math.radians(140 if r > .045 else 200); t = bl.box('Needle', (r * .78, .0022, .0015), (0, 0, 0), 'LedRed', 0); t.matrix_basis = Tr(x + r * .36 * math.cos(a), r * .36 * math.sin(a), .0075) @ Rz(a); add(t)
        add(bl.lathe('Needle_Hub', [(0, .010), (.005, .009), (.0065, .005)], 'BlackPlastic', 20)); out[-1].matrix_basis = out[-1].matrix_basis @ Tr(x, 0, 0)
    return out


def dashboard(x, z, W, drv, hi=True, accent='Stitch', screen=(.285, .135)):
    """Lofted across the car with a soft upper roll, trim band, vents, centre screen, console stack."""
    out = []
    sec = [(-.10, .040), (.02, .062), (.12, .052), (.165, .018), (.150, -.020), (.110, -.034), (.112, -.085), (.170, -.110), (.165, -.165), (.09, -.235), (-.10, -.26)]
    rings = []
    for t in np.linspace(-1, 1, 15):
        k = 1 - .10 * t * t; rings.append([Vector((x + (a if a < 0 else a * (1 - .30 * abs(t)**3)) - .05 * t * t, W * t, z + b * k - .012 * t * t)) for a, b in sec])
    o = bl.loft('Dash', rings, 'Leather', 2, caps=False, closed=False); bl.mod(o, 'SOLIDIFY', thickness=.006, offset=1); out.append(o)
    band = []
    for t in np.linspace(-.96, .96, 25): band.append(Vector((x + .116 * (1 - .30 * abs(t)**3) - .05 * t * t, W * t, z - .058 - .012 * t * t)))
    out.append(bl.sweep('Dash_Trim', band, [(-.012, -.020), (.006, -.020), (.006, .020), (-.012, .020)], 'Carbon')); out.append(bl.sweep('Dash_Stitch', [p + Vector((.050 - .03 * abs(p.y / W)**3, 0, .062)) for p in band], bl.circ(.0014, 6), accent))
    for y in (-W * .86, -W * .30 if drv < 0 else -W * .5, W * .30, W * .86):
        out.append(bl.box('Vent', (.018, .115, .030), (x + .112 - .045 * (abs(y) / W)**2.5, y, z - .058 - .012 * (y / W)**2), 'BlackGloss', .005))
        for i in range(3): out.append(bl.box('Vent_Slat', (.010, .105, .002), (x + .121 - .045 * (abs(y) / W)**2.5, y, z - .067 + i * .009 - .012 * (y / W)**2), 'Aluminium', 0))
    w, h = screen
    out.append(bl.box('Screen_Body', (.014, w, h), (x + .150, 0, z - .045), 'BlackGloss', .006, (0, -.16, 0))); q = bl.cage('Screen', [(0, -w / 2 + .009, -h / 2 + .009), (0, w / 2 - .009, -h / 2 + .009), (0, w / 2 - .009, h / 2 - .009), (0, -w / 2 + .009, h / 2 - .009)], [[0, 1, 2, 3]], 'Screen', 0); q.location = (x + .1580, 0, z - .0463); q.rotation_euler = (0, -.16, 0); out.append(q)
    # binnacle hood
    y = drv
    hood = [[Vector((x + dx, y + s * w_, z + dz)) for s, w_, dz in ((-1, .21 * k, .02), (-1, .20 * k, .070 * q), (-1, .12 * k, .098 * q), (1, 0, .106 * q), (1, .12 * k, .098 * q), (1, .20 * k, .070 * q), (1, .21 * k, .02))] for dx, k, q in ((-.06, .86, .70), (.02, .97, .95), (.10, 1, 1), (.155, 1, .96))]
    o = bl.loft('Binnacle', hood, 'Leather', 2, caps=False, closed=False); bl.mod(o, 'SOLIDIFY', thickness=.010, offset=-1); out.append(o)
    out += gauge_cluster((x + .070, y, z + .030), hi)
    # centre console
    cs = [[Vector((px, s * w_, pz)) for s, w_, pz in ((-1, w1, z1 - .16), (-1, w1, z1), (-1, w1 * .82, z1 + .012), (1, w1 * .82, z1 + .012), (1, w1, z1), (1, w1, z1 - .16))] for px, w1, z1 in ((x + .13, .115, z - .150), (x + .22, .110, z - .235), (x + .42, .100, z - .315), (x + .78, .092, z - .325), (x + .92, .088, z - .310))]
    o = bl.loft('Console', cs, 'Leather', 0); bl.bevel(o, .010, 3, 25); out.append(o)
    out.append(bl.box('Console_Plate', (.24, .135, .006), (x + .43, 0, z - .300), 'BlackGloss', .003, (0, .05, 0)))
    out.append(bl.box('Shifter_Base', (.075, .045, .010), (x + .38, 0, z - .292), 'Aluminium', .003)); out.append(bl.box('Shifter', (.040, .030, .038), (x + .38, 0, z - .272), 'BlackPlastic', .009, seg=3)); out.append(bl.box('Shifter_Cap', (.034, .024, .004), (x + .38, 0, z - .251), 'Aluminium', .002))
    for i in range(5):
        for s in (1, -1): out.append(bl.box('Console_Button', (.022, .020, .005), (x + .335 + i * .034, s * .048, z - .294 - i * .0017), 'BlackPlastic', .002))
    out.append(bl.cyl('Knob', .017, .014, (x + .50, 0, z - .300), 'Aluminium', 'z', 28, bev=.002))
    return out


def pedals(x, y, z):
    out = []
    for dy, h, w in ((-.10, .16, .060), (.03, .12, .085), (.14, .10, .10)):
        out.append(bl.box('Pedal', (.010, w * .75, h * .75), (x, y + dy, z + .12), 'Aluminium', .004, (0, .35, 0)))
        for i in range(4): out.append(bl.box('Pedal_Grip', (.004, w * .60, .006), (x + .008 + .006 * i - .009, y + dy, z + .085 + i * .022), 'Rubber', .001, (0, .35, 0)))
        out.append(bl.box('Pedal_Arm', (.012, .012, .16), (x - .035, y + dy, z + .21), 'Steel', .002, (0, .30, 0)))
    out.append(bl.box('Floor_Plate', (.26, .42, .006), (x + .16, y, z + .012), 'Aluminium', .002)); return out


def roll_cage(x, W, z0, zt, xr, m='BlackPlastic'):
    """Rear half-cage: main hoop, diagonals, stays."""
    r = .021; out = []
    hoop = [(x, -W, z0), (x, -W * .98, z0 + (zt - z0) * .62), (x, -W * .74, zt - .04), (x, -W * .48, zt), (x, W * .48, zt), (x, W * .74, zt - .04), (x, W * .98, z0 + (zt - z0) * .62), (x, W, z0)]
    out.append(bl.tube('Cage_Hoop', hoop, r, m, 16, 7)); out.append(bl.tube('Cage_Bar', [(x, -W * .97, z0 + (zt - z0) * .45), (x, W * .97, z0 + (zt - z0) * .45)], r * .85, m, 14, 2))
    for s in (1, -1):
        out.append(bl.tube('Cage_Stay', [(x, s * W * .62, zt - .015), (xr, s * W * .62, z0 + .28)], r * .85, m, 14, 2)); out.append(bl.tube('Cage_Diag', [(x, s * W * .5, zt - .01), (x, -s * W * .92, z0 + .10)], r * .75, m, 12, 2)); out.append(bl.cyl('Cage_Foot', .040, .010, (x, s * W, z0 + .005), 'Steel', 'z', 20))
    return out


def door_card(s, S, field, z_arm, x0, x1, hi=True):
    """Armrest, pull strap, speaker and release on the inside of a door."""
    out = []; ys = []
    for x in np.linspace(x0, x1, 7):
        u, v, P, N = S.find('side', x, z_arm, vmin=5); ys.append((P[1] - .080) * s)
    path = [Vector((x, y - s * .020, z_arm + .02 * math.sin(math.pi * i / 6))) for i, (x, y) in enumerate(zip(np.linspace(x0, x1, 7), ys))]
    out.append(bl.sweep('Armrest', path, [(-.030, -.030), (.030, -.026), (.034, .012), (.016, .026), (-.022, .024), (-.032, .008)], 'Leather', scale=lambda t: .55 + .45 * math.sin(math.pi * min(1, t * 1.3)))); bl.bevel(out[-1], .006, 2)
    out.append(bl.sweep('Pull_Strap', bl.spline([path[1] + Vector((0, -s * .025, .090)), path[2] + Vector((0, -s * .038, .055)), path[3] + Vector((0, -s * .028, .015))], 6), [(-.013, -.002), (.013, -.002), (.013, .002), (-.013, .002)], 'Red', up=(0, 1, 0)))
    c = path[1] + Vector((-.06, -s * -.008, -.17)); o = bl.lathe('Speaker', [(0, .004), (.05, .003), (.066, .006), (.070, .0)], 'Mesh', 36); o.matrix_basis = Tr(c) @ bl.axis_mat((0, -s, 0)); out.append(o)
    out.append(bl.sweep('Card_Trim', [p + Vector((0, s * .012, .120)) for p in path], [(-.006, -.014), (.006, -.014), (.006, .014), (-.006, .014)], 'Carbon')); out.append(bl.sweep('Card_Stitch', [p + Vector((0, s * .002, .145)) for p in path], bl.circ(.0014, 6), 'Stitch'))
    out.append(bl.extrude('Release', smooth_closed([(-.04, -.008), (.03, -.012), (.045, 0), (.03, .012), (-.04, .008)], 5), .010, 'Chrome', Tr(path[1] + Vector((.0, -s * .004, .120))) @ Rx(math.pi / 2), .003)); return out
