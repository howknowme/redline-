"""Mechanical assemblies shared by the cars: engines, transmission, suspension, exhaust, chassis, interior."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from . import bl
from .surf import rounded, smooth_closed, ellipse
V3 = Vector
Rx = lambda a: Matrix.Rotation(a, 4, 'X')
Ry = lambda a: Matrix.Rotation(a, 4, 'Y')
Rz = lambda a: Matrix.Rotation(a, 4, 'Z')
Tr = lambda *p: Matrix.Translation(p if len(p) == 3 else p[0])
XZ = lambda y: Tr(0, y, 0) @ Rx(math.pi / 2)      # outline drawn in (x, z), extruded along y


def bolt_ring(c, r, n, axis, rb=.004, m='Steel'):
    out = []; A = Tr(*c) @ bl.axis_mat(axis)
    for i in range(n):
        a = 2 * math.pi * i / n
        o = bl.lathe('Bolt', [(0, .006), (rb * .8, .006), (rb, .004), (rb * 1.25, 0), (rb * 1.25, -.004)], m, 8); o.matrix_basis = A @ Tr(r * math.cos(a), r * math.sin(a), 0); out.append(o)
    return out


def pulley(c, r, w, axis='x', m='Steel', spokes=True):
    A = Tr(*c) @ bl.axis_mat(axis); out = []
    p = [(r * .82, -w / 2), (r, -w / 2)]
    for i in range(6): z = -w / 2 + w * (i + .5) / 6; p += [(r, z - w / 14), (r - .003, z), (r, z + w / 14)]
    p += [(r, w / 2), (r * .82, w / 2)]
    out.append(bl.lathe('Pulley', p, m, 48, closed=True)); out[-1].matrix_basis = A
    out.append(bl.lathe('Pulley_Web', [(0, w * .3), (r * .25, w * .3), (r * .32, w * .1), (r * .84, w * .05), (r * .84, -w * .1), (0, -w * .1)], 'Aluminium', 48)); out[-1].matrix_basis = A
    out += bolt_ring(Vector(c) + (bl.axis_mat(axis) @ Vector((0, 0, w * .3))), r * .18, 5, axis, .0035)
    return out


def flat_six(o=(0, 0, 0), hi=True, accent='Red'):
    """Naturally aspirated boxer six. Local origin: crank centre at cylinder 2/5 plane; +x = rear (pulley side)."""
    ox, oy, oz = o; out = []
    def at(x, y, z): return (ox + x, oy + y, oz + z)
    # split crankcase with ribs
    case = rounded([(-.25, -.115), (.22, -.115), (.235, -.02), (.235, .085), (.16, .125), (-.20, .125), (-.25, .08)], .025)
    for s in (1, -1): out.append(bl.extrude('Crankcase', case, .118, 'CastMetal', Tr(ox, oy + s * .060, oz) @ Rx(math.pi / 2), .007, seg=3))
    out.append(bl.extrude('Case_Flange', rounded([(-.26, -.128), (.232, -.128), (.247, -.02), (.247, .09), (.165, .137), (-.205, .137), (-.262, .085)], .028), .012, 'Aluminium', Tr(ox, oy, oz) @ Rx(math.pi / 2), .002))
    out.append(bl.box('Oil_Sump', (.44, .22, .055), at(-.01, 0, -.140), 'CastMetal', .012))
    for i in range(9 if hi else 5): out.append(bl.box('Sump_Fin', (.006, .215, .022), at(-.19 + i * .045, 0, -.172), 'CastMetal', .001))
    px = (-.155, -.035, .085)
    for s in (1, -1):
        for k, x in enumerate(px):
            xx = x + (.018 if s > 0 else -.018)
            # finned-look water jacket cylinder
            prof = [(.052, .110)]
            for i in range(6): z = .118 + i * .013; prof += [(.0645, z), (.0645, z + .005), (.056, z + .006), (.056, z + .012)]
            prof += [(.0645, .20), (.052, .20)]
            c = bl.lathe('Cylinder', prof, 'Aluminium', 40, closed=True); c.matrix_basis = Tr(*at(xx, 0, .0)) @ bl.axis_mat((0, s, 0)); out.append(c)
        # cylinder head + cam cover
        hx = .018 * s - .035
        sec = lambda x, g=0: [at(x, s * (.200 - g * 0), -.075), at(x, s * .285, -.082 - g), at(x, s * (.330 + g), -.060), at(x, s * (.335 + g), .060), at(x, s * .290, .085 + g), at(x, s * .200, .078)]
        h = bl.loft('Head', [sec(hx - .195), sec(hx - .185), sec(hx + .185), sec(hx + .195)], 'CastMetal', 0); bl.bevel(h, .006, 2, 25); out.append(h)
        cv = lambda x, w: [at(x, s * .330, -.062 + w), at(x, s * (.372 - w), -.052 + w), at(x, s * (.378 - w), .008), at(x, s * (.372 - w), .052 - w), at(x, s * .330, .064 - w), at(x, s * .325, 0)]
        c = bl.loft('Cam_Cover', [cv(hx - .188, .008), cv(hx - .178, 0), cv(hx + .178, 0), cv(hx + .188, .008)], 'BlackPlastic', 0); bl.bevel(c, .007, 3, 25); out.append(c)
        for k, x in enumerate(px):
            xx = x + .018 * s
            out.append(bl.box('Coil', (.044, .020, .036), at(xx, s * .384, .0), 'BlackGloss', .004)); out.append(bl.cyl('Coil_Bolt', .005, .006, at(xx + .026, s * .379, .014), 'Steel', 'y', 8))
            out.append(bl.tube('Coil_Lead', [at(xx, s * .392, .012), at(xx, s * .398, .045), at(xx - .02, s * .37, .085)], .0035, 'Rubber', 8, 5))
        out.append(bl.sweep('Loom', bl.spline([at(-.21, s * .365, .088), at(-.05, s * .370, .092), at(.13, s * .365, .088), at(.20, s * .28, .13)], 6), bl.circ(.009, 10), 'BlackPlastic'))
        for i in range(8 if hi else 4): out.append(bl.cyl('Cover_Bolt', .0055, .010, at(hx - .175 + i * (.05 if hi else .115), s * .345, .066), 'Steel', 'z', 8))
        # intake runners into plenum
        for k, x in enumerate(px):
            xx = x + .018 * s
            out.append(bl.sweep('Runner', bl.spline([at(xx, s * .245, .078), at(xx, s * .240, .150), at(xx, s * .195, .215), at(xx, s * .120, .238)], 6), bl.circ(.027, 20), 'BlackPlastic', scale=lambda t: 1 + .12 * t))
            for t, r in ((.0, .031),): out.append(bl.cyl('Runner_Flange', .034, .012, at(xx, s * .245, .084), 'Aluminium', 'z', 24, bev=.002))
            out.append(bl.cyl('Clamp', .0305, .010, at(xx, s * .205, .204), 'Steel', (0, -s * .62, .78), 24))
        pl = [at(x, s * .085, .238) for x in (-.235, -.225, -.20, 0, .15, .175, .185)]
        out.append(bl.sweep('Plenum', pl, bl.circ(.058, 24, .050), 'Carbon', scale=lambda t: .55 if t in (0, 1) else (.9 if t < .2 or t > .8 else 1)))
        for i in range(4): out.append(bl.sweep('Plenum_Rib', [at(-.15 + i * .09, s * .085, .238), at(-.142 + i * .09, s * .085, .238)], bl.circ(.0605, 24, .0525), 'BlackPlastic'))
        # fuel rail
        out.append(bl.sweep('Fuel_Rail', [at(-.19, s * .262, .118), at(.13, s * .262, .118)], bl.circ(.0085, 12), 'Steel'))
        for x in px: out.append(bl.cyl('Injector', .007, .045, at(x + .018 * s, s * .258, .098), accent, 'z', 12))
        # individual throttles
        for x in px: out.append(bl.cyl('Throttle', .033, .022, at(x + .018 * s, s * .150, .238), 'Aluminium', (0, 1, .2), 24, bev=.002))
    # crossover + throttle body
    out.append(bl.sweep('Crossover', bl.spline([at(.12, -.085, .245), at(.17, -.04, .262), at(.17, .04, .262), at(.12, .085, .245)], 6), bl.circ(.036, 20), 'BlackPlastic'))
    out.append(bl.cyl('Throttle_Main', .045, .050, at(.215, 0, .262), 'Aluminium', 'x', 32, bev=.003)); out.append(bl.cyl('Throttle_Plate', .038, .004, at(.241, 0, .262), 'Chrome', 'x', 32)); out += bolt_ring(at(.240, 0, .262), .042, 4, 'x', .003)
    # front dress: pulleys, belt, alternator, AC compressor, oil filter
    B = [((.275, 0, -.01), .078), ((.275, .165, .115), .032), ((.275, -.170, .110), .050), ((.275, .01, .155), .030), ((.275, .11, -.09), .026)]
    for c, r in B: out += pulley(at(*c), r, .026, 'x')
    order = [0, 4, 1, 3, 2]; path = []
    cs = [(Vector((B[i][0][1], B[i][0][2])), B[i][1]) for i in order]
    import mathutils
    hull = []
    for c, r in cs: hull += [(c.x + (r + .002) * math.cos(a), c.y + (r + .002) * math.sin(a)) for a in (2 * math.pi * k / 40 for k in range(40))]
    idx = mathutils.geometry.convex_hull_2d(hull); loop = [Vector(at(.275, hull[i][0], hull[i][1])) for i in idx]
    out.append(bl.sweep('Belt', loop, [(-.0015, -.011), (.0015, -.011), (.0015, .011), (-.0015, .011)], 'Rubber', closed=True, up=(1, 0, 0)))
    out.append(bl.lathe('Alternator', [(0, -.06), (.055, -.06), (.062, -.05), (.062, .035), (.050, .05), (0, .05)], 'Aluminium', 36)); out[-1].matrix_basis = Tr(*at(.20, .165, .115)) @ bl.axis_mat('x')
    for i in range(18): a = 2 * math.pi * i / 18; out.append(bl.box('Alt_Slot', (.030, .004, .006), at(.20, .165 + .0615 * math.cos(a), .115 + .0615 * math.sin(a)), 'Gap', 0, (a, 0, 0)))
    out.append(bl.lathe('AC_Compressor', [(0, -.075), (.045, -.075), (.052, -.065), (.052, -.02), (.058, -.015), (.058, .03), (.045, .05), (0, .05)], 'CastMetal', 36)); out[-1].matrix_basis = Tr(*at(.20, -.170, .110)) @ bl.axis_mat('x')
    out.append(bl.cyl('Oil_Filter', .038, .10, at(.17, .10, -.10), 'BlackPlastic', (.4, 0, -1), 24, bev=.006))
    out.append(bl.cyl('Filler', .024, .05, at(.14, .10, .165), 'BlackPlastic', 'z', 24, bev=.004)); out.append(bl.cyl('Filler_Cap', .028, .014, at(.14, .10, .195), 'BlackGloss', 'z', 12, bev=.003))
    # coolant hoses
    out.append(bl.tube('Hose', [at(.24, -.06, .02), at(.29, -.13, .03), at(.25, -.24, .02), at(.10, -.30, .09)], .016, 'Rubber', 14, 7)); out.append(bl.tube('Hose', [at(.24, .06, .03), at(.30, .10, .04), at(.27, .22, .03), at(.12, .30, .09)], .016, 'Rubber', 14, 7))
    out.append(bl.text('Engine_Script', '4.0', .040, .001, 'Aluminium', Tr(*at(-.02, 0, .292)) @ Rz(math.pi / 2), None))
    out.append(bl.box('Engine_Bridge', (.20, .10, .012), at(-.02, 0, .284), 'Carbon', .004))
    return out


def v_engine(n, o=(0, 0, 0), bank=45, hi=True, cover='Red', turbo=False, bore=.0925, longitudinal=True):
    """V6-V12: block, banks, heads, covers, plenum, individual runners, coils, front drive. +x = accessory side."""
    per = n // 2; L = per * (bore + .012) + .05; out = []; O = Vector(o)
    blk = rounded([(-.13, -.11), (.13, -.11), (.115, .02), (.09, .10), (-.09, .10), (-.115, .02)], .02)
    M0 = Tr(O) @ Ry(math.pi / 2) @ Rz(math.pi / 2)
    out.append(bl.extrude('Block', blk, L, 'CastMetal', M0, .006, seg=2))
    out.append(bl.box('Sump', (L * .95, .20, .05), O + Vector((0, 0, -.13)), 'CastMetal', .012))
    for i in range(per * 2): out.append(bl.box('Rib', (.007, .262, .085), O + Vector((-L / 2 + L * (i + .5) / (per * 2), 0, -.045)), 'CastMetal', .002))
    for s in (1, -1):
        a = math.radians(bank) * s; d = Vector((0, math.sin(a), math.cos(a))); w = Vector((0, math.cos(a), -math.sin(a)))
        R = Matrix((Vector((1, 0, 0)), w, d)).transposed().to_4x4(); R.translation = O + d * .02
        def B(name, size, loc, m, bev=.004): o_ = bl.box(name, size, (0, 0, 0), m, bev); o_.matrix_basis = R @ Tr(*loc); out.append(o_); return o_
        B('Bank', (L, .135, .20), (0, 0, .08), 'CastMetal', .006); B('Head', (L + .012, .175, .085), (0, 0, .225), 'Aluminium', .006)
        B('Gasket', (L + .008, .168, .004), (0, 0, .181), 'Steel', 0)
        cv = [(-.090, .265), (-.090, .305), (-.055, .325), (-.020, .312), (.020, .312), (.055, .325), (.090, .305), (.090, .265)]
        c = bl.extrude('Cam_Cover', cv, L + .006, cover, None, .006, seg=3); c.matrix_basis = R @ Ry(math.pi / 2) @ Rz(math.pi / 2); out.append(c)
        for i in range(per):
            x = -L / 2 + L * (i + .5) / per
            B('Coil', (.040, .030, .030), (x, 0, .325), 'BlackGloss', .004)
            for k in (-1, 1): q = bl.cyl('CBolt', .005, .010, (0, 0, 0), 'Steel', 'z', 8); q.matrix_basis = R @ Tr(x + .04, .082 * k, .306); out.append(q)
        for i in range(4): B('Cover_Rib', (L * .9, .0035, .006), (0, -.036 + .024 * i if i < 2 else .012 + .024 * (i - 2), .322), cover, .001)
        # runners to plenum
        for i in range(per):
            x = -L / 2 + L * (i + .5) / per
            p0 = R @ Vector((x, -.088 * s, .235)); p1 = R @ Vector((x, -.135 * s, .27)); top = O + Vector((x, .075 * s, .385))
            out.append(bl.sweep('Runner', bl.spline([p0, p1, Vector((x + O.x, O.y + .06 * s, O.z + .33)), top], 6), bl.circ(.024, 18), 'BlackPlastic' if not turbo else 'Aluminium'))
        pl = [O + Vector((x, .085 * s, .405)) for x in (-L / 2 - .02, -L / 2, -L / 2 + .03, L / 2 - .03, L / 2, L / 2 + .02)]
        out.append(bl.sweep('Plenum', pl, bl.circ(.062, 24, .046), 'Carbon', scale=lambda t: .6 if t in (0, 1) else .94 if t < .21 or t > .79 else 1))
        out.append(bl.sweep('Rail', [O + Vector((-L / 2, .155 * s, .345)), O + Vector((L / 2, .155 * s, .345))], bl.circ(.008, 10), 'Steel'))
        if turbo:
            c = O + Vector((.0 + L * .10, .33 * s, -.03)); out += turbocharger(c, s)
    # front accessory drive
    X = L / 2 + .035; pc = [((X, 0, -.03), .080), ((X, .15, .13), .034), ((X, -.15, .12), .048), ((X, 0, .20), .036)]
    for c, r in pc: out += pulley(O + Vector(c), r, .024, 'x')
    import mathutils
    hull = [(c[1] + (r + .002) * math.cos(t), c[2] + (r + .002) * math.sin(t)) for c, r in pc for t in (2 * math.pi * k / 36 for k in range(36))]
    out.append(bl.sweep('Belt', [O + Vector((X, hull[i][0], hull[i][1])) for i in mathutils.geometry.convex_hull_2d(hull)], [(-.0015, -.010), (.0015, -.010), (.0015, .010), (-.0015, .010)], 'Rubber', closed=True, up=(1, 0, 0)))
    out.append(bl.lathe('Alternator', [(0, -.06), (.055, -.06), (.062, -.05), (.062, .03), (.05, .045), (0, .045)], 'Aluminium', 32)); out[-1].matrix_basis = Tr(O + Vector((X - .07, .15, .13))) @ bl.axis_mat('x')
    out.append(bl.cyl('Throttle', .045, .06, O + Vector((L / 2 + .04, 0, .40)), 'Aluminium', 'x', 32, bev=.004)); out.append(bl.sweep('Bridge', [O + Vector((L / 2 - .02, -.09, .405)), O + Vector((L / 2 + .02, 0, .405)), O + Vector((L / 2 - .02, .09, .405))], bl.circ(.036, 18), 'BlackPlastic'))
    for s in (1, -1): out.append(bl.tube('Hose', [O + Vector((X, .05 * s, .05)), O + Vector((X + .03, .16 * s, .04)), O + Vector((X - .06, .28 * s, .10)), O + Vector((L * .25, .24 * s, .20))], .015, 'Rubber', 12, 6))
    return out


def inline_six(o, hi=True, cover='BlackPlastic', bore=.086):
    out = []; O = Vector(o); L = 6 * (bore + .010) + .05
    out.append(bl.extrude('Block', rounded([(-.12, -.12), (.12, -.12), (.10, .02), (.085, .19), (-.085, .19), (-.10, .02)], .015), L, 'CastMetal', Tr(O) @ Ry(math.pi / 2) @ Rz(math.pi / 2), .005))
    out.append(bl.box('Sump', (L * .95, .20, .06), O + Vector((0, 0, -.145)), 'Aluminium', .012)); out.append(bl.box('Head', (L + .01, .20, .10), O + Vector((0, 0, .245)), 'Aluminium', .006))
    for s in (1, -1):
        c = bl.extrude('Cam_Cover', [(-.045, 0), (-.045, .035), (-.022, .052), (.022, .052), (.045, .035), (.045, 0)], L, cover, Tr(O + Vector((0, .052 * s, .295))) @ Ry(math.pi / 2) @ Rz(math.pi / 2), .006, seg=3); out.append(c)
    for i in range(6):
        x = -L / 2 + L * (i + .5) / 6
        for s in (1, -1): out.append(bl.box('Rib', (.008, .03, .20), O + Vector((x, .092 * s, .06)), 'CastMetal', .002))
        out.append(bl.box('Coil', (.040, .030, .030), O + Vector((x, 0, .335)), 'BlackGloss', .004))
        out.append(bl.sweep('Runner', bl.spline([O + Vector((x, -.10, .25)), O + Vector((x, -.17, .29)), O + Vector((x, -.24, .26))], 6), bl.circ(.023, 16), 'Aluminium'))
        out.append(bl.sweep('Header', bl.spline([O + Vector((x, .10, .24)), O + Vector((x, .16, .23)), O + Vector((x * .6, .20, .15)), O + Vector((0, .22, .06))], 7), bl.circ(.019, 14), 'ExhaustHot'))
    out.append(bl.sweep('Plenum', [O + Vector((x, -.265, .245)) for x in (-L / 2, -L / 2 + .03, L / 2 - .03, L / 2)], bl.circ(.055, 24, .062), 'Aluminium', scale=lambda t: .6 if t in (0, 1) else 1))
    X = L / 2 + .035
    for c, r in (((X, 0, -.05), .082), ((X, .14, .10), .034), ((X, -.13, .10), .050), ((X, 0, .20), .045)): out += pulley(O + Vector(c), r, .024, 'x')
    out += turbocharger(O + Vector((-.10, .25, .02)), 1) + turbocharger(O + Vector((.14, .25, .02)), 1)
    out.append(bl.tube('Intercooler_Pipe', [O + Vector((.14, .30, .10)), O + Vector((.34, .25, .22)), O + Vector((.40, 0, .28)), O + Vector((.30, -.24, .28))], .030, 'Aluminium', 18, 8))
    return out


def turbocharger(c, s, r=.062):
    """Volute housings generated as true spirals, plus centre cartridge and wastegate."""
    out = []; c = Vector(c)
    for dx, m, k in ((-.055, 'ExhaustHot', 1.0), (.055, 'Aluminium', 1.12)):
        P = []; n = 30
        for i in range(n + 1):
            t = i / n; a = -math.pi / 2 + 2 * math.pi * t * 1.0; q = r * k * (.62 + .34 * t); P.append(c + Vector((dx, s * q * math.cos(a), q * math.sin(a))))
        P.append(P[-1] + Vector((0, s * .06, -.0)))
        out.append(bl.sweep('Volute', P, bl.circ(r * .42 * k, 16), m, up=(1, 0, 0), scale=lambda t: .45 + .55 * t))
        out.append(bl.lathe('Volute_Core', [(0, -.022), (r * .75 * k, -.022), (r * .8 * k, 0), (r * .62 * k, .030), (r * .62 * k, .044), (r * .5 * k, .044), (r * .5 * k, .012), (0, .012)], m, 36)); out[-1].matrix_basis = Tr(c + Vector((dx, 0, 0))) @ bl.axis_mat((1 if dx > 0 else -1, 0, 0))
    out.append(bl.cyl('Cartridge', r * .52, .07, c, 'CastMetal', 'x', 28, bev=.004))
    for i in range(9):
        a = 2 * math.pi * i / 9; o = bl.box('Blade', (.018, r * .46, .0025), (0, 0, 0), 'Aluminium', 0); o.matrix_basis = Tr(c + Vector((.085, 0, 0))) @ Rx(a) @ Tr(0, r * .27, 0) @ Ry(.6); out.append(o)
    out.append(bl.cyl('Actuator', .026, .045, c + Vector((.02, s * .02, r * 1.55)), 'Gold', 'x', 24, bev=.004)); out.append(bl.tube('Rod', [c + Vector((0, s * .02, r * 1.55)), c + Vector((-.06, s * .03, r * 1.1))], .0035, 'Steel', 8, 3))
    return out


def gearbox(o, L=.52, r0=.165, r1=.095, d=-1, hi=True, name='PDK'):
    """Transaxle: bell housing towards the engine (at o), tapering along d*x; ribs, cooler, output flanges."""
    out = []; O = Vector(o); secs = []
    for t, r, dz in ((0, r0, 0), (.04, r0, 0), (.14, r0 * .93, -.005), (.30, r0 * .80, -.012), (.55, r0 * .74, -.018), (.80, r1 * 1.2, -.010), (.97, r1, 0), (1, r1 * .9, 0)):
        n = 20; secs.append([O + Vector((d * L * t, r * math.copysign(abs(math.cos(a))**.72, math.cos(a)), dz + r * .92 * math.copysign(abs(math.sin(a))**.72, math.sin(a)))) for a in (2 * math.pi * k / n for k in range(n))])
    out.append(bl.loft('Gear_Case', secs, 'CastMetal', 0)); bl.shade(out[-1], 35)
    for i, t in enumerate((.10, .20, .30, .42, .54, .66, .78)):
        r = np.interp(t, [0, .14, .30, .55, .80, 1], [r0, r0 * .93, r0 * .8, r0 * .74, r1 * 1.2, r1]) + .007; p = [O + Vector((d * L * t, r * math.copysign(abs(math.cos(a))**.72, math.cos(a)), -.012 + r * .92 * math.copysign(abs(math.sin(a))**.72, math.sin(a)))) for a in (2 * math.pi * k / 32 for k in range(32))]
        out.append(bl.sweep('Gear_Rib', p, [(-.006, -.0035), (.006, -.0035), (.006, .0035), (-.006, .0035)], 'CastMetal', closed=True, up=(1, 0, 0)))
    out += bolt_ring(O + Vector((d * .012, 0, 0)), r0 * 1.0, 14, (d, 0, 0), .005)
    for s in (1, -1):
        c = O + Vector((d * L * .30, s * r0 * .86, -.02)); out.append(bl.cyl('Output_Flange', .052, .030, c, 'Steel', 'y', 36, bev=.003)); out += bolt_ring(c + Vector((0, s * .015, 0)), .040, 6, (0, s, 0), .005)
    out.append(bl.box('Mechatronics', (L * .40, .055, .11), O + Vector((d * L * .52, r0 * .74, -.01)), 'BlackPlastic', .008)); out.append(bl.box('Cooler', (L * .22, .12, .030), O + Vector((d * L * .30, -.02, r0 * .80)), 'Aluminium', .003))
    for i in range(7): out.append(bl.box('Cooler_Fin', (L * .23, .124, .0015), O + Vector((d * L * .30, -.02, r0 * .80 - .012 + i * .004)), 'Steel', 0))
    out.append(bl.box('Trans_Mount', (.05, .30, .03), O + Vector((d * L * .92, 0, r1 * .85)), 'Aluminium', .006))
    return out


def shaft(a, b, r=.014):
    """Drive shaft with bellows at both CV joints."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); out = [bl.sweep('Drive_Shaft', [a, b], bl.circ(r, 16), 'Steel')]
    for p, q in ((a, d), (b, -d)):
        prof = [(.018, .10)]
        for i in range(5): z = .085 - i * .015; prof += [(.022 + i * .005, z), (.027 + i * .005, z - .007)]
        prof += [(.050, .008), (.050, -.012), (0, -.012)]
        o = bl.lathe('CV_Boot', prof, 'Rubber', 28); o.matrix_basis = Tr(p) @ bl.axis_mat(q); out.append(o)
    return out


def coilover(a, b, r=.046, turns=7, m='Spring'):
    """Damper with threaded body, helical spring and mounts between a (bottom) and b (top)."""
    a, b = Vector(a), Vector(b); L = (b - a).length; F = Tr(a) @ bl.axis_mat(b - a); out = []
    def add(o): o.matrix_basis = F @ o.matrix_basis; out.append(o)
    add(bl.lathe('Damper_Body', [(0, .03), (.024, .03), (.024, L * .52), (.020, L * .53), (0, L * .53)], 'Aluminium', 28)); add(bl.lathe('Damper_Rod', [(0, L * .5), (.009, L * .5), (.009, L * .96), (0, L * .96)], 'Chrome', 16))
    z0, z1 = L * .24, L * .90; H = [Vector((r * math.cos(2 * math.pi * turns * t), r * math.sin(2 * math.pi * turns * t), z0 + (z1 - z0) * t)) for t in (i / (turns * 16) for i in range(turns * 16 + 1))]
    add(bl.sweep('Spring', H, bl.circ(.0062, 8), m, angle=180))
    for z in (z0 - .006, z1 + .006): add(bl.lathe('Perch', [(.018, z - .005), (r + .008, z - .005), (r + .008, z + .005), (.018, z + .005)], 'Aluminium', 32, closed=True))
    add(bl.lathe('Collar', [(.022, z0 - .028), (.031, z0 - .028), (.031, z0 - .013), (.022, z0 - .013)], accent_, 12, closed=True))
    for z in (0, L): o = bl.cyl('Eye', .017, .032, (0, 0, 0), 'BlackPlastic', 'y', 20, bev=.002); o.matrix_basis = Tr(0, 0, z) @ o.matrix_basis; add(o)
    add(bl.cyl('Reservoir', .017, .11, (.052, 0, L * .20), 'Aluminium', 'z', 20, bev=.004)); return out


accent_ = 'Gold'


def arm(p0, p1, q, w=.013, m='Aluminium'):
    """A-arm: two inner pivots, one outer ball joint, forged H-section legs + bushes."""
    out = []; q = Vector(q); sec = [(-w, -.009), (-w * .35, -.004), (w * .35, -.004), (w, -.009), (w, .009), (w * .35, .004), (-w * .35, .004), (-w, .009)]
    for p in (p0, p1):
        p = Vector(p); out.append(bl.sweep('Arm', bl.spline([p, p.lerp(q, .5) + Vector((0, 0, .006)), q], 6), sec, m, scale=lambda t: 1.15 - .25 * t, angle=30)); out.append(bl.cyl('Bush', .018, .038, p, 'BlackPlastic', 'x', 20, bev=.002)); out.append(bl.cyl('Bush_Bolt', .007, .052, p, 'Steel', 'x', 10))
    out.append(bl.cyl('Ball_Joint', .020, .034, q, 'Steel', 'z', 20, bev=.004)); return out


def link(a, b, r=.010, m='Aluminium'):
    a, b = Vector(a), Vector(b); out = [bl.sweep('Link', [a, b], bl.circ(r, 12), m)]
    for p in (a, b): out.append(bl.cyl('Rod_End', r * 1.7, r * 2.4, p, 'Steel', 'x', 18, bev=.002))
    return out


def corner(x, s, zc, track, front=True, top=.66, inner=.36, steer=True, wide=True):
    """Double-wishbone corner: upright, hub, arms, coilover, track rod."""
    y = track - .115; out = []
    up = smooth_closed([(-.045, -.125), (.045, -.125), (.060, -.03), (.050, .06), (.030, .150), (-.030, .150), (-.050, .06), (-.060, -.03)], 6)
    out.append(bl.extrude('Upright', up, .042, 'Aluminium', Tr(x, y * s, zc) @ Rx(math.pi / 2), .007, seg=3, holes=[ellipse(0, 0, .034, .034, 0, 32)]))
    out.append(bl.cyl('Hub_Carrier', .050, .075, (x, (y + .012) * s, zc), 'Steel', 'y', 36, bev=.004)); out += bolt_ring((x, (y - .026) * s, zc), .044, 5, (0, -s, 0), .005)
    lo, hi_ = zc - .135, zc + .165
    out += arm((x - .17, inner * s, lo + .02), (x + .15, inner * s, lo + .02), (x, (y - .01) * s, lo)); out += arm((x - .12, (inner + .10) * s, hi_ + .01), (x + .12, (inner + .10) * s, hi_ + .01), (x + .01, (y - .015) * s, hi_), .009)
    out += coilover((x + .015, (y - .14) * s, lo + .03), (x + .02, (inner + .085) * s, top)); out += link((x + (-.13 if front else .14), (inner + .02) * s, zc - .06), (x + (-.075 if front else .075), (y - .01) * s, zc - .055))
    if not front: out += link((x - .15, (inner + .03) * s, zc + .02), (x - .065, (y - .01) * s, zc + .03), .009)
    return out


def subframe(x, s_track, z, w=.36, L=.40):
    out = []
    for dx in (-L / 2, L / 2): out.append(bl.sweep('Cross_Member', bl.spline([(x + dx, -w, z), (x + dx, -w * .5, z - .03), (x + dx, w * .5, z - .03), (x + dx, w, z)], 6), rounded([(-.022, -.018), (.022, -.018), (.022, .018), (-.022, .018)], .006, 4), 'Aluminium'))
    for s in (1, -1): out.append(bl.sweep('Side_Member', [(x - L / 2 - .04, s * w, z), (x + L / 2 + .04, s * w, z)], rounded([(-.020, -.022), (.020, -.022), (.020, .022), (-.020, .022)], .006, 4), 'Aluminium'))
    return out


def antiroll(x, z, y, dx=.18):
    p = [(x, -y, z + .05), (x + dx, -y * .92, z), (x + dx, -y * .6, z), (x + dx, y * .6, z), (x + dx, y * .92, z), (x, y, z + .05)]
    return [bl.tube('Anti_Roll', p, .011, 'BlackGloss', 12, 6)] + [bl.box('ARB_Mount', (.04, .03, .035), (x + dx, y * .5 * s, z), 'BlackPlastic', .004) for s in (1, -1)]


def steering_rack(x, z, y):
    out = [bl.cyl('Rack', .024, y * 1.1, (x, 0, z), 'Aluminium', 'y', 24, bev=.004), bl.cyl('Rack_Motor', .036, .13, (x + .05, -.10, z), 'BlackPlastic', 'y', 24, bev=.005)]
    for s in (1, -1):
        prof = [(.012, .0)] + [q for i in range(8) for q in ((.026, .008 + i * .012), (.020, .014 + i * .012))] + [(.012, .11)]
        b = bl.lathe('Rack_Boot', prof, 'Rubber', 20); b.matrix_basis = Tr(x, y * .55 * s, z) @ bl.axis_mat((0, s, 0)); out.append(b)
    return out


def loft_tub(name, stations, mats, th=.006):
    """Open tub from half-sections: list of (x, [(y, z)...]) from centre floor to outer top."""
    rings = [[Vector((x, -y, z)) for y, z in reversed(h[1:])] + [Vector((x, y, z)) for y, z in h] for x, h in stations]
    o = bl.loft(name, rings, mats, 0, caps=False, closed=False); bl.mod(o, 'SOLIDIFY', thickness=th, offset=0); bl.bevel(o, .006, 2, 30); return o
