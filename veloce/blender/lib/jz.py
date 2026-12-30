"""2JZ-GTE straight six with sequential twin turbos, and the dressed JZA80 engine bay. Nose of the car = -X, exhaust side = +Y."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from . import bl
from .surf import rounded, smooth_closed, ellipse
from .mech import Rx, Ry, Rz, Tr, bolt_ring, pulley, V3

AX = Ry(math.pi / 2) @ Rz(math.pi / 2)            # outline (y, z) extruded along x


class Eng:
    def __init__(e, o): e.O = Vector(o); e.out = []; e.marks = []
    def mark(e, name): e.marks.append((len(e.out), name))
    def split(e):
        """{part: objects} by the marks set while building."""
        d = {}; M = e.marks + [(len(e.out), '')]
        for (a, n), (b, _) in zip(M, M[1:]): d.setdefault(n, []).extend(e.out[a:b])
        return d
    def p(e, x, y, z): return e.O + Vector((x, y, z))
    def add(e, *obs): e.out += obs; return obs[0]
    def box(e, size, c, m, b=.003, rot=(0, 0, 0), seg=2): return e.add(bl.box('Block', size, e.p(*c), m, b, rot, seg))
    def ext(e, poly, L, c, m, b=.003, seg=2, M=None, **k): return e.add(bl.extrude('Cast', poly, L, m, Tr(e.p(*c)) @ (M or AX), b, seg=seg, **k))
    def cyl(e, r, h, c, m, ax='x', seg=32, b=.0015, **k): return e.add(bl.cyl('Turned', r, h, e.p(*c), m, ax, seg, bev=b, **k))
    def tube(e, pts, r, m, n=18, sub=8, **k): return e.add(bl.tube('Pipe', [e.p(*q) for q in pts], r, m, n, sub, **k))
    def lathe(e, prof, c, ax, m, seg=40, **k): o = bl.lathe('Turned', prof, m, seg, **k); o.matrix_basis = Tr(e.p(*c)) @ bl.axis_mat(ax); return e.add(o)
    def bolt(e, c, ax='z', r=.0055, m='Steel'):
        """Flanged hex bolt."""
        o = bl.lathe('Bolt', [(0, r * 1.1), (r * .86, r * 1.1), (r, r * .8), (r, r * .25), (r * 1.55, r * .2), (r * 1.55, -.001)], m, 6 if r > .004 else 8, angle=20); o.matrix_basis = Tr(e.p(*c)) @ bl.axis_mat(ax); e.out.append(o)
    def hose(e, pts, r, m='Hose', clamps=True, n=18):
        P = [e.p(*q) for q in pts]; Q = bl.spline(P, 8); e.out.append(bl.sweep('Hose', Q, bl.circ(r, n), m))
        if clamps:
            for a, b in ((Q[2], Q[4]), (Q[-3], Q[-5])):
                o = bl.lathe('Clamp', [(r, -.005), (r + .0016, -.005), (r + .0016, .005), (r, .005)], 'Steel', 24, closed=True); o.matrix_basis = Tr(a) @ bl.axis_mat(b - a); e.out.append(o); q = bl.box('Clamp_Screw', (.010, .007, .007), a + Vector((0, 0, r + .004)), 'Steel', .001); e.out.append(q)
    def loom(e, pts, r=.007, m='Loom', plugs=()):
        """Corrugated conduit, plus connectors."""
        Q = bl.spline([e.p(*q) for q in pts], 14); n = len(Q); e.out.append(bl.sweep('Loom', Q, bl.circ(r, 10), m, scale=lambda t: 1.0 + .10 * (round(t * (n - 1)) % 2)))
        for c, ax in plugs: o = bl.box('Connector', (.022, .016, .013), (0, 0, 0), 'BlackPlastic', .002); o.matrix_basis = Tr(e.p(*c)) @ bl.axis_mat(ax); e.out.append(o)
    def text(e, s, size, c, m, d=.0008, rot=None, **k): e.out.append(bl.text('Mark', s, size, d, m, Tr(e.p(*c)) @ (rot or Rz(0)), **k))


def _belt(e, x, cs, w=.020):
    import mathutils
    pts = [(c[0] + (r + .0018) * math.cos(a), c[1] + (r + .0018) * math.sin(a)) for c, r in cs for a in (2 * math.pi * k / 56 for k in range(56))]; idx = mathutils.geometry.convex_hull_2d(pts)
    e.out.append(bl.sweep('Belt', [e.p(x, *pts[i]) for i in idx], [(-.0018, -w / 2), (.0018, -w / 2), (.0018, w / 2), (-.0018, w / 2)], 'Hose', closed=True, up=(1, 0, 0)))


def turbo(e, c, k=1.0, dy=1):
    """CT12B style unit: iron turbine scroll towards the block, cast compressor scroll in front, V-bands, wastegate can."""
    x, y, z = c; r = .050 * k
    def scroll(dx, r, m, thick, out):
        P = []; n = 44
        for i in range(n + 1): t = i / n; a = math.pi * .5 - 2 * math.pi * t; q = r * (.72 + .30 * t); P.append(e.p(x + dx, y + q * math.cos(a), z + q * math.sin(a)))
        P += [P[-1] + Vector(out) * q for q in (.35, .7, 1)]; N = len(P); e.out.append(bl.sweep('Scroll', P, bl.circ(r * .46, 20), m, up=(1, 0, 0), scale=lambda t: (.36 + .64 * min(1, t * 1.05)) * thick)); return P[-1]
    end_t = scroll(.040, r, 'CastIron', 1, (0, -.030, 0)); end_c = scroll(-.048, r * 1.12, 'CastAlu', .95, (0, .02, -.035))
    e.lathe([(0, -.030), (r * .78, -.030), (r * .86, -.012), (r * .86, .016), (r * .70, .034), (r * .60, .038), (r * .60, .056), (r * .70, .056), (r * .70, .064), (r * .52, .064), (r * .48, .02), (0, .02)], (x - .052, y, z), (-1, 0, 0), 'CastAlu', 48)
    e.lathe([(0, -.026), (r * .74, -.026), (r * .80, 0), (r * .72, .026), (r * .62, .030), (r * .62, .050), (r * .74, .050), (r * .74, .058), (r * .54, .058), (r * .52, .02), (0, .02)], (x + .044, y, z), (1, 0, 0), 'CastIron', 48)
    e.lathe([(0, -.036), (r * .50, -.036), (r * .50, -.018), (r * .38, -.012), (r * .38, .012), (r * .50, .018), (r * .50, .036), (0, .036)], (x - .002, y, z), 'x', 'CastIron', 36)
    for i in range(10): o = bl.box('Vane', (.020, r * .42, .0014), (0, 0, 0), 'Aluminium', 0); o.matrix_basis = Tr(e.p(x - .098, y, z)) @ Rx(2 * math.pi * i / 10) @ Tr(0, r * .27, 0) @ Ry(.7); e.out.append(o)
    e.lathe([(0, .012), (.008, .010), (.012, 0), (.012, -.012), (0, -.012)], (x - .104, y, z), (-1, 0, 0), 'Aluminium', 20); e.out += bolt_ring(e.p(x - .070, y, z), r * .92, 6, (-1, 0, 0), .0030); e.out += bolt_ring(e.p(x + .062, y, z), r * .86, 6, (1, 0, 0), .0035)
    e.lathe([(0, .030), (.020, .030), (.026, .024), (.0275, .004), (.0275, -.004), (.026, -.022), (.018, -.028), (0, -.028)], (x - .050, y + .028, z + r * 1.75), (.2, .5, 1), 'Zinc', 32); e.tube([(x - .050, y + .02, z + r * 1.35), (x - .015, y + .045, z + r * .8), (x + .040, y + .052, z + r * .4)], .0030, 'Steel', 8, 4)
    return end_t, end_c


def engine(o, hi=True):
    e = Eng(o); L = .600; xs = [-.2325 + .093 * i for i in range(6)]
    # cast iron block: skirt, water jacket bulges, ribs, core plugs, oil gallery
    e.ext(rounded([(-.112, -.075), (.112, -.075), (.118, -.02), (.096, .045), (.090, .205), (-.090, .205), (-.096, .045), (-.118, -.02)], .014), L, (0, 0, 0), 'CastIron', .004)
    for x in xs:
        for s in (1, -1):
            e.add(bl.cyl('Bore_Jacket', .044, .125, e.p(x, s * .055, .122), 'CastIron', 'z', 28, bev=.010)); e.cyl(.019, .006, (x + (.0465 if x < .2 else -.03), s * .0965, .085), 'Zinc', 'y', 28)
    for i in range(7):
        for s in (1, -1): e.box((.007, .020, .115), (-.279 + .093 * i, s * .108, .0), 'CastIron', .002)
    for s in (1, -1): e.box((L, .012, .010), (0, s * .113, -.068), 'CastIron', .003); e.box((L * .98, .010, .014), (0, s * .100, .046), 'CastIron', .004)
    # aluminium upper pan with fins and steel sump, rail bolts
    e.ext(rounded([(-.110, -.034), (.110, -.034), (.112, .012), (-.112, .012)], .008), L, (0, 0, -.088), 'CastAlu', .003); e.add(bl.loft('Sump', [[e.p(x, y * w, z) for y, z in ((-.095, -.115), (.095, -.115), (.085, zb), (-.085, zb))] for x, w, zb in ((-.29, .92, -.150), (-.24, 1, -.172), (0, 1, -.172), (.06, .98, -.138), (.28, .92, -.132))], 'BlackGloss', 0)); bl.bevel(e.out[-1], .008, 3, 25)
    for i in range(9):
        for s in (1, -1): e.bolt((-.272 + i * .068, s * .119, -.074), (0, 0, -1), .0045)
    # head: ports side faces, exhaust and inlet flanges
    e.ext(rounded([(-.104, .207), (.104, .207), (.112, .235), (.112, .285), (.098, .318), (-.098, .318), (-.112, .285), (-.112, .235)], .008), L + .006, (0, 0, 0), 'CastAlu', .003); e.box((L + .008, .206, .003), (0, 0, .2065), 'Steel', 0)
    for x in xs:
        for s in (1, -1): e.box((.060, .010, .058), (x, s * .113, .262), 'CastAlu', .006, seg=3)
    # cam covers: crowned castings with raised ribs, perimeter bolts, caps
    for s in (1, -1):
        cv = [(-.046, 0), (-.046, .024), (-.040, .040), (-.024, .049), (.024, .049), (.040, .040), (.046, .024), (.046, 0)]
        e.ext(cv, L - .004, (0, .054 * s, .318), 'CamCover', .007, 4); e.ext([(-.052, 0), (.052, 0), (.052, .009), (-.052, .009)], L + .004, (0, .054 * s, .316), 'CamCover', .003)
        for k in (-.020, -.0067, .0067, .020): e.box((L * .80, .0045, .004), (.005, .054 * s + k, .3685), 'CamCover', .0012)
        for i in range(8):
            for q in (1, -1): e.bolt((-.277 + i * .0793, .054 * s + q * .0465, .3255), 'z', .0042)
    e.lathe([(0, .026), (.020, .026), (.0235, .022), (.0235, .010), (.019, .008), (.019, -.010), (0, -.010)], (-.215, .054, .372), 'z', 'BlackPlastic', 12); e.box((.044, .006, .008), (-.215, .054, .400), 'BlackPlastic', .002)
    for i in range(12): a = math.pi * i / 6; e.box((.003, .003, .012), (-.215 + .0235 * math.cos(a), .054 + .0235 * math.sin(a), .388), 'BlackPlastic', .0008)
    # valley cover over the coil packs with raised script
    e.add(bl.loft('Valley_Cover', [[e.p(x, y * w, z + h) for y, z in ((-.030, .345), (-.027, .378), (-.018, .3845), (.018, .3845), (.027, .378), (.030, .345))] for x, w, h in ((-.262, .82, -.006), (-.254, .95, 0), (.245, .95, 0), (.254, .82, -.006))], 'BlackSatin', 0)); bl.bevel(e.out[-1], .003, 3, 20)
    e.text('TWIN CAM 24 VALVE', .0165, (.020, .0065, .3845), 'White'); e.text('3000  TWIN TURBO', .0115, (.020, -.0115, .3845), 'Red')
    for x in (-.235, -.08, .08, .235): e.bolt((x, .0, .3845), 'z', .0048)
    # inlet: six cast runners, ribbed plenum, throttle, fuel rail, injectors, vacuum lines
    for x in xs:
        e.add(bl.sweep('Runner', bl.spline([e.p(x, -.112, .264), e.p(x, -.150, .285), e.p(x, -.196, .288), e.p(x, -.232, .262), e.p(x, -.246, .218)], 7), bl.circ(.0225, 22, .0185), 'CastAlu', scale=lambda t: 1.02 + .14 * t * t)); e.box((.066, .009, .056), (x, -.1215, .262), 'CastAlu', .006, seg=3)
        for q in (1, -1): e.bolt((x + q * .026, -.126, .262 + q * .020), (0, -1, 0), .0045)
        e.cyl(.0078, .044, (x, -.126, .305), 'BlackPlastic', (0, -.55, .8), 16); e.cyl(.0092, .012, (x, -.137, .321), 'Injector', (0, -.55, .8), 16); e.box((.018, .013, .016), (x, -.148, .312), 'Zinc', .002)
    pl = rounded([(-.050, -.058), (.040, -.062), (.052, -.02), (.048, .046), (-.02, .062), (-.052, .03)], .022, 6); e.ext(pl, L * .985, (0, -.258, .178), 'CastAlu', .008, 4)
    for i in range(13): e.ext(bl_grow(pl, .0028), .0035, (-.270 + .045 * i, -.258, .178), 'CastAlu', .001)
    e.text('TWIN TURBO', .026, (.02, -.3095, .185), 'CastAlu', .0016, Rx(math.pi / 2)); e.box((.52, .020, .016), (0, -.143, .336), 'Aluminium', .004)
    for x in (-.2, 0, .2): e.box((.018, .030, .008), (x, -.125, .330), 'Zinc', .002); e.bolt((x, -.128, .334))
    e.lathe([(0, .02), (.016, .02), (.019, .012), (.019, -.004), (.011, -.010), (0, -.010)], (.268, -.143, .336), 'x', 'Zinc', 24)
    e.lathe([(.034, -.030), (.048, -.030), (.048, -.020), (.041, -.016), (.041, .026), (.048, .030), (.048, .040), (.034, .040)], (-.330, -.256, .180), (-1, 0, 0), 'CastAlu', 40, closed=True); e.cyl(.033, .0025, (-.340, -.256, .180), 'Zinc', (1, .2, 0)); e.lathe([(0, .014), (.020, .014), (.022, 0), (.022, -.01), (0, -.01)], (-.332, -.304, .180), (0, -1, 0), 'BlackPlastic', 24)
    e.out += bolt_ring(e.p(-.318, -.256, .180), .046, 4, (-1, 0, 0), .0045)
    for i, x in enumerate((-.19, -.05, .10, .22)): e.hose([(x, -.232, .243), (x + .012, -.20, .335), (x + .03, -.10, .362), (x + .045, -.052, .366)], .0042, 'Hose', False, 10)
    # exhaust side: log manifolds, two turbos, shields, elbow and downpipe
    for g, x0 in ((xs[:3], -.115), (xs[3:], .115)):
        for x in g: e.add(bl.sweep('Port', bl.spline([e.p(x, .112, .262), e.p(x, .148, .256), e.p(x + (x0 - x) * .55, .176, .222), e.p(x0 + .040, .190, .178)], 7), bl.circ(.0185, 18, .021), 'CastIron', scale=lambda t: 1 + .15 * t)); e.box((.062, .010, .056), (x, .1215, .262), 'CastIron', .006, seg=3); [e.bolt((x + q * .026, .127, .262 - q * .020), (0, 1, 0), .005, 'Gold') for q in (1, -1)]
        e.box((.070, .055, .012), (x0 + .040, .196, .168), 'CastIron', .004)
    tc = [turbo(e, (-.115, .205, .105)), turbo(e, (.115, .205, .105))]
    e.add(bl.loft('Heat_Shield', [[e.p(x, y, z) for y, z in ((.118, .292), (.165, .302), (.226, .270), (.262, .205), (.262, .170), (.250, .172), (.245, .205), (.216, .258), (.163, .290), (.118, .282))] for x in (-.262, -.255, -.10, .06, .235, .242)], 'HeatShield', 0)); bl.bevel(e.out[-1], .003, 2, 25)
    for i in range(6): e.add(bl.sweep('Shield_Rib', [e.p(-.215 + .083 * i, .165, .3035), e.p(-.215 + .083 * i, .226, .2715), e.p(-.215 + .083 * i, .262, .207)], bl.circ(.0045, 10), 'HeatShield'))
    for x in (-.23, 0, .21): e.bolt((x, .148, .301), 'z', .006)
    e.tube([(.185, .205, .105), (.262, .208, .100), (.330, .206, .05), (.372, .190, -.03), (.430, .150, -.090)], .034, 'ExhaustHot', 24, 9); e.lathe([(.030, -.006), (.052, -.006), (.052, .006), (.030, .006)], (.350, .198, .010), (.4, -.2, -.9), 'Steel', 32, closed=True)
    # compressor plumbing: cast crossover to the front, pipe to the intercooler, return to the throttle
    e.tube([(-.115, .270, .060), (-.20, .285, .045), (-.32, .275, .02), (-.47, .28, -.01), (-.60, .33, -.02)], .026, 'Aluminium', 22, 8); e.hose([(-.215, .205, .105), (-.27, .215, .135), (-.33, .260, .205), (-.36, .300, .265)], .034)
    e.tube([(.115, .270, .060), (.06, .292, .035), (-.06, .300, .020), (-.20, .285, .045)], .022, 'Aluminium', 20, 8); e.hose([(-.366, -.256, .180), (-.42, -.27, .175), (-.475, -.31, .12), (-.52, -.36, .02)], .033); e.tube([(-.52, -.36, .02), (-.58, -.38, -.03), (-.68, -.36, -.05)], .031, 'Aluminium', 22, 7)
    # front dress: timing cover, damper, pumps, alternator, ribbed belt, viscous fan
    e.ext(rounded([(-.100, -.10), (.100, -.10), (.104, .10), (.098, .33), (.060, .368), (-.060, .368), (-.098, .33), (-.104, .10)], .022), .044, (-.324, 0, 0), 'BlackSatin', .006, 3); e.ext(rounded([(-.085, .18), (.085, .18), (.088, .32), (.055, .352), (-.055, .352), (-.088, .32)], .02), .010, (-.350, 0, 0), 'BlackSatin', .004, 3)
    for y, z in ((-.088, .17), (.088, .17), (-.092, .31), (.092, .31), (0, .345), (-.09, .02), (.09, .02), (-.085, -.08), (.085, -.08)): e.bolt((-.350, y, z), (-1, 0, 0), .0048)
    P = [((0, -.005), .078), ((-.128, .075), .031), ((.122, .045), .058), ((.020, .165), .060), ((-.088, .172), .034)]; X = -.378
    for (y, z), r in P: e.out += pulley(e.p(X, y, z), r, .026, (-1, 0, 0), 'Steel')
    _belt(e, X, P); e.lathe([(0, .028), (.030, .028), (.044, .020), (.050, .004), (.050, -.006), (0, -.006)], (X - .020, .020, .165), (-1, 0, 0), 'CastAlu', 40)
    for i in range(9 if hi else 7):
        a = 2 * math.pi * i / 9; o = bl.loft('Fan_Blade', [[Vector((dx, y, t * r)) for dx, y in ((-.003, -w), (.001, 0), (-.001, w), (-.003, 0))] for t, r, w in ((1, .044, .020), (1, .10, .030), (1, .165, .036), (1, .188, .030))], 'BlackPlastic', 0); o.matrix_basis = Tr(e.p(X - .044, .020, .165)) @ Rx(a) @ Rz(.55); e.out.append(o)
    for c, r, l, m in (((-.128, .075), .058, .115, 'CastAlu'), ((.122, .045), .054, .130, 'CastAlu')):
        e.lathe([(0, -l), (r * .82, -l), (r * .98, -l * .92), (r, -l * .7), (r, -l * .2), (r * .9, -.004), (r * .5, .006), (0, .006)], (X + .020, *c), (-1, 0, 0), m, 40)
        for i in range(20): a = math.pi * i / 10; o = bl.box('Slot', (.034, .004, .005), (0, 0, 0), 'Gap', 0); o.matrix_basis = Tr(e.p(X + .020 + l * .82, *c)) @ Rx(a) @ Tr(0, r * .985, 0); e.out.append(o)
    e.cyl(.043, .090, (.03, -.150, -.028), 'FilterWhite', (0, 1, .25), 32, .006)
    # water: outlet neck, upper and lower hoses, heater lines, loom, dipstick
    e.lathe([(0, .030), (.022, .030), (.022, .004), (.034, 0), (.034, -.012), (0, -.012)], (-.300, .092, .305), (-.7, .5, .3), 'CastAlu', 28); e.hose([(-.325, .108, .315), (-.40, .165, .335), (-.50, .20, .315), (-.625, .215, .285)], .0185); e.hose([(-.355, -.06, .035), (-.43, -.16, .00), (-.52, -.24, -.03), (-.635, -.27, -.02)], .0185)
    e.hose([(.295, .040, .285), (.36, .060, .33), (.43, .10, .36), (.50, .12, .38)], .010); e.hose([(.295, .000, .270), (.37, .010, .31), (.44, .05, .345), (.50, .07, .36)], .010)
    e.loom([(.35, -.09, .33), (.26, -.093, .365), (.0, -.094, .372), (-.25, -.094, .362), (-.30, -.12, .30), (-.33, -.18, .24)], .009, plugs=[((x + .018, -.105, .350), (0, -1, -.6)) for x in xs]); e.loom([(.26, -.093, .365), (.33, -.02, .385), (.42, .0, .40), (.50, -.05, .40)], .011)
    for x in xs: e.tube([(x + .018, -.096, .366), (x + .02, -.118, .350), (x + .004, -.146, .322)], .0032, 'Loom', 8, 4)
    e.tube([(-.10, -.118, -.02), (-.11, -.155, .12), (-.12, -.150, .30), (-.12, -.150, .375)], .0045, 'Steel', 10, 6); e.add(bl.lathe('Dip_Handle', [(.008, -.003), (.014, -.003), (.014, .003), (.008, .003)], 'Yellow', 20, closed=True)); e.out[-1].matrix_basis = Tr(e.p(-.12, -.150, .390)) @ Rx(math.pi / 2)
    # mounts
    for s in (1, -1): e.box((.075, .070, .040), (-.02, s * .150, -.030), 'CastAlu', .006); e.lathe([(0, -.030), (.030, -.030), (.036, -.010), (.036, .010), (.030, .030), (0, .030)], (-.02, s * .200, -.045), (0, s * .5, -1), 'Hose', 28)
    return e.out


def bl_grow(poly, d):
    """Offset a closed outline outward by d."""
    P = [Vector((p[0], p[1])) for p in poly]; n = len(P); A = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n)); s = 1 if A > 0 else -1; out = []
    for i in range(n): t = (P[(i + 1) % n] - P[i - 1]).normalized(); out.append((P[i].x + s * t.y * d, P[i].y - s * t.x * d))
    return out


def bay(o, hi=True):
    """Everything bolted to the shell around the engine."""
    e = Eng(o); e.mark('Cooling'); R = -.655                                        # radiator plane
    core = Tr(e.p(R, 0, .045)) @ Ry(math.radians(-10)); q = bl.box('Core', (.030, .640, .40), (0, 0, 0), 'Mesh', .002); q.matrix_basis = core; e.out.append(q)
    for i in range(46 if hi else 24): q = bl.box('Fin', (.034, .632, .0016), (0, 0, 0), 'Aluminium', 0); q.matrix_basis = core @ Tr(0, 0, -.192 + i * .384 / (45 if hi else 23)); e.out.append(q)
    for i in range(41): q = bl.box('Tube', (.031, .0022, .392), (0, 0, 0), 'Aluminium', 0); q.matrix_basis = core @ Tr(0, -.312 + i * .0156, 0); e.out.append(q)
    for z in (.215, -.215): q = bl.box('Tank', (.052, .66, .044), (0, 0, 0), 'BlackPlastic', .010, seg=3); q.matrix_basis = core @ Tr(0, 0, z); e.out.append(q)
    q = bl.lathe('Rad_Cap', [(0, .016), (.022, .016), (.026, .010), (.026, .002), (.018, 0), (.018, -.02), (0, -.02)], 'Zinc', 28); q.matrix_basis = core @ Tr(.004, -.20, .242); e.out.append(q)
    sh = bl.lathe('Fan_Shroud', [(.205, .030), (.212, .030), (.212, -.045), (.26, -.055), (.26, -.062), (.205, -.052)], 'BlackPlastic', 64, closed=True); sh.matrix_basis = core @ Tr(.062, .020, -.015) @ bl.axis_mat('x'); e.out.append(sh); q = bl.box('Shroud_Back', (.004, .62, .40), (0, 0, 0), 'BlackPlastic', .002); q.matrix_basis = core @ Tr(.020, 0, 0); e.out.append(q)
    e.mark('Chassis'); e.add(bl.sweep('Core_Support', bl.spline([e.p(R + .05, -.60, .225), e.p(R + .005, -.36, .272), e.p(R, 0, .288), e.p(R + .005, .36, .272), e.p(R + .05, .60, .225)], 7), rounded([(-.028, -.014), (.028, -.014), (.028, .014), (-.028, .014)], .005, 4), 'BodyShade')); e.box((.05, .10, .035), (R + .006, 0, .306), 'Zinc', .004); e.box((.03, .02, .03), (R + .006, 0, .324), 'BlackGloss', .004)
    for s in (1, -1):
        # strut towers with caps, rails along the wings
        e.add(bl.loft('Tower', [[e.p(-.06 + r * math.cos(a), s * (.455 + dy) + r * .92 * math.sin(a), z) for a in (2 * math.pi * i / 28 for i in range(28))] for r, z, dy in ((.165, -.02, .04), (.150, .20, .03), (.128, .325, .01), (.118, .352, 0), (.098, .360, 0))], 'BodyShade', 0)); bl.shade(e.out[-1], 40)
        e.lathe([(0, .030), (.018, .030), (.026, .020), (.050, .012), (.062, .004), (.062, -.004), (0, -.004)], (-.06, s * .455, .364), 'z', 'BlackPlastic', 40); e.out += bolt_ring(e.p(-.06, s * .455, .362), .080, 3, 'z', .008, 'Zinc')
        e.add(bl.sweep('Wing_Rail', bl.spline([e.p(-.60, s * .60, .215), e.p(-.35, s * .605, .315), e.p(0, s * .610, .405), e.p(.35, s * .600, .445), e.p(.50, s * .590, .455)], 7), rounded([(-.040, -.020), (.040, -.020), (.034, .014), (-.034, .014)], .006, 4), 'BodyShade'))
        for i in range(6): e.bolt((-.50 + .19 * i, s * .606, .285 + .175 * min(1, i / 4)), 'z', .0055, 'Zinc')
        e.add(bl.sweep('Front_Rail', bl.spline([e.p(-.78, s * .43, -.01), e.p(-.40, s * .42, -.02), e.p(.0, s * .40, -.04), e.p(.45, s * .37, -.08)], 7), rounded([(-.030, -.050), (.030, -.050), (.030, .050), (-.030, .050)], .008, 4), 'BodyShade'))
    # tower brace over the engine
    e.add(bl.sweep('Tower_Brace', bl.spline([e.p(-.05, -.45, .378), e.p(.02, -.30, .400), e.p(.05, 0, .405), e.p(.02, .30, .400), e.p(-.05, .45, .378)], 9), bl.circ(.0125, 20, .009), 'BlackGloss'))
    # firewall with sound deadener, cowl drain, grommets
    e.add(bl.extrude('Firewall', rounded([(-.70, -.10), (.70, -.10), (.70, .43), (.45, .465), (0, .48), (-.45, .465), (-.70, .43)], .03), .006, 'BodyShade', Tr(e.p(.545, 0, 0)) @ AX, .002)); e.add(bl.extrude('Deadener', rounded([(-.40, .0), (.36, .0), (.38, .36), (.10, .42), (-.30, .42), (-.42, .34)], .05), .018, 'Felt', Tr(e.p(.530, 0, 0)) @ AX, .006))
    for y, z in ((.12, .38), (.07, .36), (-.05, .40)): e.lathe([(0, .012), (.018, .012), (.024, .004), (.024, -.004), (0, -.004)], (.520, y, z), (-1, 0, 0), 'Hose', 24)
    e.mark('Ancillaries')
    # brake booster, master cylinder with reservoir and lines (right-hand drive)
    e.lathe([(0, .055), (.050, .055), (.085, .040), (.112, .014), (.116, .004), (.116, -.004), (.108, -.018), (.080, -.045), (0, -.050)], (.450, .400, .300), (-1, 0, 0), 'BlackGloss', 56); e.cyl(.021, .130, (.335, .400, .300), 'CastAlu', 'x', 28, .004); e.add(bl.loft('Reservoir', [[e.p(.34 + x * w, .400 + y * w, z) for x, y in ((-.052, -.026), (.052, -.026), (.052, .026), (-.052, .026))] for z, w in ((.326, .85), (.334, 1), (.378, 1), (.388, .9))], 'TankWhite', 0)); bl.bevel(e.out[-1], .006, 3, 25); e.lathe([(0, .018), (.022, .018), (.025, .014), (.025, 0), (0, 0)], (.34, .400, .388), 'z', 'BlackPlastic', 24)
    for k in range(3): e.tube([(.30 + .03 * k, .420, .295), (.29 + .03 * k, .47, .24 - .02 * k), (.18, .50, .10 + .02 * k), (-.20, .515, .06 + .02 * k)], .0032, 'Zinc', 8, 6)
    e.box((.105, .085, .080), (.18, .520, .20), 'CastAlu', .006); [e.cyl(.010, .022, (.15 + .022 * k, .520, .250), 'Zinc', 'z', 12) for k in range(4)]
    # battery, fuse box, washer and coolant tanks, air box, cruise actuator
    e.box((.23, .165, .165), (-.42, -.475, .165), 'BlackSatin', .008); e.box((.235, .170, .030), (-.42, -.475, .262), 'BatteryTop', .006); e.box((.018, .19, .010), (-.42, -.475, .283), 'Zinc', .002)
    for x, m in ((-.50, 'Red'), (-.34, 'BlackPlastic')): e.cyl(.010, .020, (x, -.435, .285), 'Zinc', 'z', 16); e.box((.040, .030, .020), (x, -.435, .292), m, .005)
    e.loom([(-.50, -.435, .300), (-.40, -.52, .335), (-.20, -.555, .34), (.05, -.560, .37), (.30, -.545, .40), (.51, -.50, .40)], .010); e.box((.20, .115, .070), (.22, -.505, .350), 'BlackPlastic', .010, seg=3); e.box((.19, .105, .014), (.22, -.505, .391), 'BlackSatin', .004); e.text('FUSE', .016, (.22, -.505, .398), 'White', .0004)
    for q in (1, -1): e.box((.012, .010, .040), (.22 + q * .07, -.5655, .365), 'BlackPlastic', .002)
    e.add(bl.loft('Air_Box', [[e.p(-.40 + x * w, .435 + y * w, z) for x, y in ((-.130, -.105), (.130, -.105), (.130, .105), (-.130, .105))] for z, w in ((.08, .86), (.10, .94), (.205, 1), (.212, 1.04), (.224, 1.04), (.232, .99), (.285, .90), (.296, .82))], 'BlackPlastic', 0)); bl.bevel(e.out[-1], .012, 3, 30)
    for i in range(5): e.box((.19, .005, .007), (-.40, .370 + .032 * i, .298), 'BlackPlastic', .0015)
    for x, y in ((-.53, .37), (-.53, .50), (-.27, .37), (-.27, .50)): e.box((.007, .018, .042), (x, y, .216), 'Zinc', .0015)
    e.add(bl.loft('Coolant_Tank', [[e.p(.30 + x * w, -.40 + y * w, z) for x, y in ((-.060, -.040), (.060, -.040), (.060, .040), (-.060, .040))] for z, w in ((.10, .9), (.11, 1), (.235, 1), (.250, .84))], 'TankWhite', 0)); bl.bevel(e.out[-1], .010, 3, 25); e.lathe([(0, .020), (.020, .020), (.023, .015), (.023, 0), (0, 0)], (.30, -.40, .250), 'z', 'BlackPlastic', 24)
    e.hose([(R + .05, -.20, .285), (-.55, -.33, .35), (-.20, -.36, .32), (.25, -.40, .20)], .0055, 'Hose', False, 10)
    # side-mounted intercooler with fins and end tanks
    e.mark('Cooling')
    e.box((.075, .20, .19), (-.72, .43, -.02), 'Mesh', .003); [e.box((.080, .196, .0016), (-.72, .43, -.105 + i * .0074), 'Aluminium', 0) for i in range(24)]; [e.box((.082, .024, .20), (-.72, y, -.02), 'CastAlu', .008, seg=3) for y in (.325, .535)]
    return e.split()


def drivetrain(o, wb, zr, track, hi=True):
    """Getrag-type six-speed behind the engine, two-piece propeller shaft, limited-slip differential, half shafts."""
    e = Eng(o); n = 36; X0 = .305
    def case(name, st, m='CastAlu', k=.78):
        S = []
        for x, r, dz, ky in st: S.append([e.p(x, ky * r * math.copysign(abs(math.cos(a))**k, math.cos(a)), dz + r * math.copysign(abs(math.sin(a))**k, math.sin(a))) for a in (2 * math.pi * i / n for i in range(n))])
        q = e.add(bl.loft(name, S, m, 0)); bl.shade(q, 40); return q
    case('Bell', [(X0, .192, .02, 1), (X0 + .014, .192, .02, 1), (X0 + .018, .180, .018, 1), (X0 + .10, .160, .008, 1), (X0 + .19, .122, -.006, 1)]); case('Case', [(X0 + .19, .128, -.006, 1.02), (X0 + .204, .128, -.006, 1.02), (X0 + .208, .112, -.012, 1), (X0 + .40, .106, -.014, 1), (X0 + .404, .122, -.014, 1.02), (X0 + .418, .122, -.014, 1.02), (X0 + .422, .100, -.012, 1), (X0 + .54, .078, -.008, 1), (X0 + .66, .054, 0, 1), (X0 + .70, .050, 0, 1)])
    for i in range(16): a = 2 * math.pi * i / 16; e.bolt((X0 + .014, .186 * math.cos(a), .02 + .186 * math.sin(a)), (1, 0, 0), .006)
    for x in (X0 + .204, X0 + .418):
        for i in range(12): a = 2 * math.pi * i / 12 + .1; e.bolt((x, .122 * math.cos(a), -.012 + .118 * math.sin(a)), (1, 0, 0), .0048)
    for i in range(10): a = 2 * math.pi * i / 10; e.add(bl.sweep('Bell_Rib', [e.p(X0 + .02, .182 * math.cos(a), .018 + .182 * math.sin(a)), e.p(X0 + .10, .161 * math.cos(a), .008 + .161 * math.sin(a)), e.p(X0 + .19, .123 * math.cos(a), -.006 + .123 * math.sin(a))], [(-.003, -.004), (.003, -.004), (.003, .006), (-.003, .006)], 'CastAlu'))
    for x in (X0 + .25, X0 + .30, X0 + .35): case('Rib', [(x - .003, .110, -.013, 1.02), (x + .003, .110, -.013, 1.02)])
    e.box((.13, .085, .022), (X0 + .57, 0, .088), 'CastAlu', .006); e.lathe([(0, .055), (.020, .055), (.024, .045), (.030, .012), (.036, 0), (0, 0)], (X0 + .60, 0, .096), 'z', 'Hose', 24); e.box((.060, .34, .022), (X0 + .55, 0, -.092), 'BodyShade', .005); e.cyl(.020, .07, (X0 + .12, -.145, .03), 'CastAlu', 'x', 24, .004); e.tube([(X0 + .16, -.145, .03), (X0 + .24, -.16, .08), (X0 + .20, -.20, .20)], .0045, 'Hose', 8, 5)
    # propeller shaft with universal joints and centre bearing
    d = wb - .19 - e.O.x; zd = zr - .005 - e.O.z; a, b = Vector((X0 + .72, 0, 0)), Vector((d, 0, zd)); m = a.lerp(b, .46)
    for p, q in ((a, m), (m, b)): e.tube([p.lerp(q, .06), p.lerp(q, .94)], .037, 'BlackSatin', 28, 1); [e.tube([p.lerp(q, t), p.lerp(q, u)], r, 'Steel', 24, 1) for t, u, r in ((.03, .07, .030), (.93, .97, .030))]
    for p in (a, m, b): e.lathe([(0, .020), (.044, .020), (.047, .015), (.047, -.015), (.044, -.020), (0, -.020)], p, 'x', 'Steel', 32); [e.cyl(.011, .078, p, 'Zinc', ax, 16, .002) for ax in ('y', 'z')]
    e.box((.035, .20, .045), m + Vector((.05, 0, .01)), 'BlackSatin', .008); e.lathe([(.034, -.016), (.066, -.016), (.066, .016), (.034, .016)], m + Vector((.05, 0, 0)), 'x', 'Hose', 36, closed=True)
    # differential: nose, housing, finned rear cover, output flanges
    c = Vector((wb - e.O.x, 0, zd + .005)); S = [(-.175, .045), (-.150, .052), (-.10, .070), (-.060, .112), (.0, .124), (.050, .118), (.052, .128), (.064, .128), (.066, .112), (.095, .088), (.104, .040)]
    q = e.add(bl.loft('Diff', [[e.p(*c) + Vector((x, r * 1.06 * math.cos(t), r * math.sin(t))) for t in (2 * math.pi * i / 40 for i in range(40))] for x, r in S], 'CastIron', 0)); bl.shade(q, 40)
    for i in range(9): e.box((.030, .0045, .15), c + Vector((.088, -.08 + .02 * i, 0)), 'CastAlu', .0015)
    for i in range(10): t = 2 * math.pi * i / 10; e.bolt(c + Vector((.064, .124 * math.cos(t) * 1.03, .120 * math.sin(t))), (1, 0, 0), .005)
    from .mech import shaft
    for s in (1, -1): e.cyl(.046, .050, c + Vector((0, s * .135, 0)), 'CastIron', 'y', 32, .004); e.out += shaft((wb, s * .165, zr), (wb, s * (track - .155), zr), .015)
    return e.out


def exhaust_line(o, end):
    """Down pipe, flex joint, catalyst and centre pipe up to the licensed rear section."""
    e = Eng((0, 0, 0)); a = Vector(o); b = Vector(end); e.tube([a, a + Vector((.10, .02, -.035)), (.80, .185, .205), (1.00, .185, .185)], .034, 'ExhaustHot', 22, 8)
    e.add(bl.sweep('Catalyst', [Vector((1.00 + .05 * i, .185, .185)) for i in range(8)], bl.circ(.070, 32, .050), 'HeatShield', scale=lambda t: .52 + .48 * min(1, math.sin(math.pi * t) * 2.2))); e.add(bl.sweep('Flex', [Vector((.86 + .004 * i, .185, .190)) for i in range(28)], bl.circ(.040, 24), 'Steel', scale=lambda t: 1 + .06 * (round(t * 27) % 2)))
    e.tube([(1.34, .185, .185), (1.55, .165, .180), (1.80, .05, b.z), b], .032, 'Steel', 22, 8)
    for x, y in ((1.02, .185), (1.33, .185)): e.lathe([(.034, -.006), (.054, -.006), (.054, .006), (.034, .006)], (x, y, .185), 'x', 'Zinc', 28, closed=True); [e.bolt((x + .008, y, .185 + q * .044), (1, 0, 0), .006, 'Zinc') for q in (1, -1)]
    e.cyl(.014, .03, (1.70, .10, .225), 'Hose', 'y', 18, .003); return e.out
