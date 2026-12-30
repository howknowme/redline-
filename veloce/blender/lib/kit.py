"""Car kit: turns a rail description, panel outlines and a few feature calls into a complete car.

Rails: every station lists seven points (centre, crown, roof/hood edge, belt, shoulder, flank, sill);
they are interpolated to the 13-row control net of lib.surf. A point is (y, z) or (x, y, z)."""
import math, numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
from scipy.interpolate import PchipInterpolator, CubicSpline, LinearNDInterpolator
from . import surf, bl, mech, cabin, wheels
from .surf import Surf, Patch, Field, inside, cyl, rounded, smooth_closed, ellipse, mirrored, joined, curve, left_of

FONT = '/mnt/skills/examples/canvas-design/canvas-fonts/Outfit-Bold.ttf'
ROWS = np.array([0, 3, 4.5, 6, 8, 10, 12.])
G = .0021
T, Rx, Ry, Rz = Matrix.Translation, (lambda a: Matrix.Rotation(a, 4, 'X')), (lambda a: Matrix.Rotation(a, 4, 'Y')), (lambda a: Matrix.Rotation(a, 4, 'Z'))


def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def net(stations):
    out = []
    for x, *r in stations:
        P = np.array([(x, *p) if len(p) == 2 else p for p in r], float)
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 1:], axis=0), axis=1) + 1e-3)]; t = np.interp(np.arange(13), ROWS, t); tk = np.interp(ROWS, np.arange(13), t)
        Q = np.vstack([PchipInterpolator(tk, P[:, 0])(t), .5 * PchipInterpolator(tk, P[:, 1])(t) + .5 * CubicSpline(tk, P[:, 1])(t), .5 * PchipInterpolator(tk, P[:, 2])(t) + .5 * CubicSpline(tk, P[:, 2])(t)]).T
        Q[0, 1] = 0; out.append(Q)
    return np.array(out)


def square(ST, dy=.02, dz=.02, df=.05, dr=.06, flank=.03):
    """Three-box stance: shoulder out and up, flatter flank, squarer corners in plan at both ends."""
    out = []
    for st in ST:
        r = [list(p) for p in st[1:]]; fan = len(r[0]) == 3; k = int(fan); x = r[0][0] if fan else st[0]
        r[4][k] += dy; r[4][k + 1] += dz; r[3][k + 1] += dz * .3; r[5][k + 1] += flank
        if fan and x < -.3: w = min(1, (-x - .3) / .4); r[3][0] -= df * .5 * w; r[4][0] -= df * w; r[5][0] -= df * .6 * w
        if fan and x > 3: w = min(1, (x - 3) / .7); r[3][0] += dr * .5 * w; r[4][0] += dr * w; r[5][0] += dr * .7 * w
        out.append((st[0], *map(tuple, r)))
    return out
def lips(arches, amp=.011):
    """Rolled arch lips for the deform function."""
    def f(x, z):
        l = 0
        for cx, cz, r in arches: q = np.hypot(x - cx, z - cz) - r; l = l + amp * np.exp(-(np.clip(q, 0, 1) / .026)**2) * sm(-.02, .12, z - cz + .1)
        return l
    return f


class Kit:
    def __init__(k, C, step, hi):
        k.C, k.S, k.step, k.hi, k.seg = C, C.S, step, hi, 3 if hi else 2
        k.parts = {}; k.rim = (.0016, .030, k.seg); k.base = Patch(k.S, step); q = C.SHAPES
        x1 = getattr(C, 'SPLIT_X', .72); k.mid = getattr(C, 'MID', 3.9)
        k.arch = cyl(*C.AF, vmin=6.2) | cyl(*C.AR, vmin=6.2)
        k.front = k.base.copy().clip(Field(lambda P, u, v: P[:, 0] - x1 - .12), -k.arch); k.rear = k.base.copy().clip(Field(lambda P, u, v: x1 - .12 - P[:, 0]), -k.arch)
        D = dict(hood=('top', dict(vmax=7.2, umax=k.u_at(x1 + .1))), wind=('top', dict(vmax=6.5)), roof=('top', dict(vmax=5.2)), rear=('top', dict(vmax=5.6)), lid=('top', dict(vmax=7.4)), dlo=('side', dict(vmin=3.0, vmax=7.4)), door=('side', dict(vmin=4.8)))
        k.F = {n: inside(D[n][0], q[n], **D[n][1]) for n in D if n in q}

    def u_at(k, x):
        us = np.linspace(0, k.S.umax, 300); return float(np.interp(x, np.maximum.accumulate(k.S(us, us * 0 + 6)[:, 0]), us))
    def add(k, part, name, m, mats, sym='both', **kw):
        if isinstance(mats, str): mats = [mats]
        P = k.parts.setdefault
        if not len(m['f']): print('  empty', part, name); return
        if sym == 'split': P(part + '_Right', []).append(bl.obj(name + '_R', m, mats, **kw)); P(part + '_Left', []).append(bl.obj(name + '_L', mirrored(m), mats, **kw))
        elif sym == 'one': P(part, []).append(bl.obj(name, m, mats, **kw))
        else: P(part, []).append(bl.obj(name, joined(m, mirrored(m)), mats, **kw))
    def put(k, part, *o): k.parts.setdefault(part, []).extend(o)
    def cut(k, src, *f): return src.copy().clip(*f)
    def z(k, x, y, **kw): u, v, P, N = k.S.find('top', x, abs(y), **{'vmax': 8, **kw}); return P[2], N

    # ---------------------------------------------------------------- shell
    def shell(k, hood_holes=(), front_holes=(), rear_holes=(), side_holes=(), fender_holes=(), lid_holes=(), lamp=None, tail=None, fend=None, roof_mat='PaintSecond', bridge=True, umf=1.6, hood_mat='Paint', door_card=True):
        """Bumpers, hood, fenders, body side, roof, lid and doors with shut lines, seals and inner skins."""
        C, F, q = k.C, k.F, k.C.SHAPES; rim = k.rim; add = k.add; cut = k.cut
        lamp = lamp or Field(lambda P, u, v: P[:, 0] * 0 + 1); tail = tail or lamp; k.lampF, k.tailF = lamp, tail
        bl_ = curve(q['bumper_cut']); xb = q['bumper_cut'][-1][0] + .03
        k.fcut = Field(lambda P, u, v: -surf.sdf_line(surf.project(P, 'side'), bl_)) & Field(lambda P, u, v: P[:, 0] - xb)
        rl = curve(q['rbumper_cut']); xr = q['rbumper_cut'][-1][0] - .05; zr = q['rbumper_cut'][0][1]
        k.rcut = (Field(lambda P, u, v: surf.sdf_line(surf.project(P, 'side'), rl)) & Field(lambda P, u, v: xr - P[:, 0])) if 'rbumper_cut' in q else -lamp
        neg = lambda fs, g=.0008: [-f.grow(g) for f in fs]
        add('FrontBumper', 'Bumper_Front', cut(k.front, k.fcut, *neg(front_holes), -F['hood'].grow(G), -lamp.grow(.004)).mesh(rim=rim), 'Paint')
        add('Hood', 'Hood_Skin', cut(k.front, F['hood'].grow(-G), *neg(hood_holes), -lamp.grow(.004)).mesh(rim=rim, inner=.014), [hood_mat, 'BlackPlastic'])
        fl = curve(q['fender_cut']); k.fend = Field(lambda P, u, v: surf.sdf_line(surf.project(P, 'side'), fl))
        over = Field(lambda P, u, v: np.where(v < getattr(C, 'FENDER_V', 4.4), .1, -1.))
        add('Fenders', 'Fender_Front', cut(k.front, k.fend.grow(-G * .6), (-k.fcut).grow(-G), -F['hood'].grow(G), -F['wind'].grow(.004), -lamp.grow(.004), -F['door'].grow(G), *neg(fender_holes), over).mesh(rim=rim), 'Paint')
        cx = getattr(C, 'COWL', (.2, 4.45, .75)); add('Body', 'Cowl', cut(k.front, Field(lambda P, u, v: cx[0] - P[:, 0]), -F['hood'].grow(G), -F['wind'].grow(.003), Field(lambda P, u, v: (v - cx[1]) * .1), Field(lambda P, u, v: P[:, 0] - cx[2])).mesh(offset=-.006, rim=(.002, .02, 2)), 'BlackPlastic')
        sh = [(-k.fend).grow(-G * .6), -F['wind'].grow(.004), -F['roof'].grow(G), -F['rear'].grow(.004), -F['dlo'].grow(.001), -F['door'].grow(G), *([-F['lid'].grow(G)] if 'lid' in F else []), *neg(side_holes), (-k.rcut).grow(-G), -tail.grow(.0015)]
        add('Body', 'Body_Shell', cut(k.rear, *sh, Field(lambda P, u, v: np.where((v < 3) & (P[:, 0] < 2.0), .1, -1.))).mesh(rim=rim), 'Paint')
        add('Body', 'Roof', cut(k.rear, F['roof'].grow(-G)).mesh(rim=rim), roof_mat)
        if 'lid' in F: add('Trunk', 'Lid', cut(k.rear, F['lid'].grow(-G), -F['rear'].grow(.004), -tail.grow(.0015), *neg(lid_holes)).mesh(rim=rim, inner=.012), ['Paint', 'BlackPlastic'])
        add('RearBumper', 'Bumper_Rear', cut(k.rear, k.rcut.grow(-G), -tail.grow(.0015), *([-F['lid'].grow(G)] if 'lid' in F else []), *neg(rear_holes)).mesh(rim=rim), 'Paint')
        holes = [*front_holes, *hood_holes, *fender_holes, *side_holes, *rear_holes, *lid_holes]
        add('Body', 'Inner_Skin', cut(k.base, -F['hood'].grow(-.02), -F['wind'].grow(.02), -F['roof'].grow(-.02), -F['rear'].grow(.02), -F['dlo'].grow(.02), -F['door'].grow(.03), *([-F['lid'].grow(-.02)] if 'lid' in F else []), *neg(holes, .012), -lamp.grow(.012), -tail.grow(-.004), -k.arch.grow(.012), Field(lambda P, u, v: np.where((P[:, 0] > cx[0]) & (P[:, 0] < x_w(F)) & (v < 6.2), .1, -1.))).mesh(offset=-.031), 'Underbody')
        def seal(part, f, src, *extra): add(part, 'Seal', cut(src, Field(lambda P, u, v: np.abs(f(P, u, v)) - .012), *extra).mesh(offset=-.012), 'Gap')
        allh = neg(holes, .002)
        seal('Body', F['door'], k.base, -F['dlo'].grow(.002), -k.arch, *allh); seal('Fenders', F['hood'], k.front, -F['wind'].grow(.004), -lamp.grow(.004), *allh); seal('Body', F['roof'], k.rear, -F['wind'], -F['rear'])
        if 'lid' in F: seal('Body', F['lid'], k.rear, -F['rear'].grow(.004), -tail.grow(.002), *allh)
        seal('Chassis', k.fcut, k.front, Field(lambda P, u, v: P[:, 0] - xb + .05), -F['hood'].grow(.01), -lamp.grow(.004), *allh); seal('Chassis', k.rcut, k.rear, Field(lambda P, u, v: xr + .07 - P[:, 0]), -tail.grow(.002), *([-F['lid']] if 'lid' in F else []), *allh)
        # doors
        dh = neg([f for f in side_holes])
        add('Door', 'Door_Skin', cut(k.base, F['door'].grow(-G), -F['dlo'].grow(.001), *dh).mesh(rim=rim), 'Paint', 'split')
        din = cut(k.base, F['door'].grow(-.012), -F['dlo'].grow(.004)); add('Door', 'Door_Inner', din.mesh(offset=-.070, rim=(.012, .03, 3)), 'Leather', 'split')
        inn = din.mesh(offset=-.012, rim=(0, .075, 1)); n = len(din.faces); add('Door', 'Door_Frame', dict(inn, f=inn['f'][n:], tag=[0] * (len(inn['f']) - n)), 'BlackPlastic', 'split')

    def glazing(k, belt, bx, px=None, trim='BlackGloss', wide=.013, pil=(-.003, .048), pillar_mat='BlackGloss', frit=.030):
        """belt: z of the window line; bx: x where the door glass ends."""
        F, add, cut, S_ = k.F, k.add, k.cut, k.base; px = px or (lambda P: bx + (P[:, 2] - belt) * .26)
        for n, nm in (('wind', 'Windshield'), ('rear', 'Rear')):
            add('Body', nm + '_Glass', cut(S_, F[n].grow(-.002)).mesh(offset=-.002, rim=(.0015, .004, 2)), 'Glass'); add('Body', nm + '_Frit', cut(S_, F[n].grow(-.003), -F[n].grow(-frit)).mesh(offset=-.0065), 'BlackGloss')
        ring = cut(S_, F['dlo'].grow(-.0005), -(F['dlo'].grow(-wide)))
        add('Body', 'Window_Trim', cut(ring, Field(lambda P, u, v: belt - P[:, 2]) | Field(lambda P, u, v: bx - P[:, 0])).mesh(offset=-.0015, rim=(.0015, .02, 2)), trim)
        add('Door', 'Window_Seal', cut(ring, Field(lambda P, u, v: P[:, 2] - belt), Field(lambda P, u, v: P[:, 0] - bx)).mesh(offset=-.0015, rim=(.0015, .02, 2)), trim, 'split')
        if pil: add('Body', 'B_Pillar', cut(S_, F['dlo'].grow(-.012), Field(lambda P, u, v: np.maximum(px(P) + pil[0] - P[:, 0], P[:, 0] - px(P) - pil[1]))).mesh(offset=-.003, rim=(.001, .02, 1)), pillar_mat); add('Body', 'Quarter_Glass', cut(S_, F['dlo'].grow(-.011), Field(lambda P, u, v: px(P) + pil[1] - .002 - P[:, 0])).mesh(offset=-.005, rim=(.001, .004, 1)), 'Glass')
        add('Door', 'Side_Glass', cut(S_, F['dlo'].grow(-.011), Field(lambda P, u, v: P[:, 0] - px(P) + .001) if pil else Field(lambda P, u, v: P[:, 0] * 0 - 1)).mesh(offset=-.007, rim=(.001, .004, 1)), 'Glass', 'split')
        # headliner and pillar covers
        w = np.array(k.C.SHAPES['wind']); x0 = w[w[:, 1] > .3][:, 0].min()
        add('Body', 'Headliner', (lambda m: dict(m, f=[x[::-1] for x in m['f']], n=-m['n']))(cut(Patch(k.S, max(k.step, .02)), -F['wind'].grow(.004), -F['rear'].grow(.004), -F['dlo'].grow(.004), Field(lambda P, u, v: belt - P[:, 2]), Field(lambda P, u, v: np.maximum(x0 + .1 - P[:, 0], P[:, 0] - np.array(k.C.SHAPES['rear'])[:, 0].max() + .1))).mesh(offset=-.034)), 'Alcantara')
        w = w[w[:, 1] > .42]; w = w[np.argsort(w[:, 0])]; pts = []
        for x in np.linspace(w[0, 0] + .03, w[-1, 0], 9): y = float(np.interp(x, w[:, 0], w[:, 1])) + .018; z, N = k.z(x, y); pts.append(Vector((x, y, z)) - Vector(N) * .030)
        for s in (1, -1): k.put('Body', bl.sweep('A_Pillar_Trim', bl.spline([Vector((p.x, p.y * s, p.z)) for p in pts], 3), bl.circ(.030, 14, .019), 'Alcantara', up=(0, 0, 1)))

    # ---------------------------------------------------------------- openings and lamps
    def walls(k, part, name, src, f, depth, mat='BlackPlastic', off=0):
        a = k.cut(src, f); n = len(a.faces); m = a.mesh(offset=off, rim=(0, depth, 1)); k.add(part, name, dict(m, f=[list(reversed(x)) for x in m['f'][n:]], n=-m['n'], tag=[0] * (len(m['f']) - n)), mat)
    def recess(k, part, f, src, depth=.06, mat='BlackPlastic', core='Gap', lip=0, lip_mat='BlackPlastic', mesh=None, view='front', cell=.02, moff=-.03, slats=None, mesh_mat='Mesh', both=True):
        """Deep opening with inner walls, dark core, optional lip and a real wire mesh or slats."""
        k.walls(part, 'Duct', src, f, depth, mat); k.add(part, 'Duct_Core', k.cut(src, f.grow(.004)).mesh(offset=-depth + .002), core)
        if lip: k.add(part, 'Lip', k.cut(src, f.grow(.0005), -f.grow(-lip)).mesh(offset=.002, rim=(.002, .02, 2)), lip_mat)
        if mesh is not None: k.put(part, *k.hexmesh(src, f, mesh, view, cell if k.hi else cell * 1.6, moff, mesh_mat))
        for z0, h, o in slats or []: k.add(part, 'Slat', k.cut(src, f, Field(lambda P, u, v, z0=z0, h=h: np.abs(P[:, 2] - z0) - h)).mesh(offset=o, rim=(.002, .022, 2)), lip_mat)
    def hexmesh(k, src, f, poly, view, cell, off, mat='Mesh', w=.12):
        a, b, c = {'front': (1, 2, 0), 'top': (0, 1, 2), 'side': (0, 2, 1), 'rear': (1, 2, 0)}[view]; poly = np.asarray(poly, float)
        if view == 'rear': poly = np.array([k.S.find('rear', max(p[0], .001), p[1], umin=k.u_at(k.C.TAIL - .6))[2][1:3] for p in poly])
        r = cell / math.sqrt(3); lo, hi = poly.min(0), poly.max(0); lo = np.array([max(lo[0], 0 if a == 1 else -9), max(lo[1], 0 if b == 1 else -9)])
        P = k.cut(src, f.grow(.05)); X = P.S(P.uv[:, 0], P.uv[:, 1]) + P.S.normal(P.uv[:, 0], P.uv[:, 1]) * off; Z = LinearNDInterpolator(X[:, [a, b]], X[:, c]); cs = [(lo[0] + i * 1.5 * r, lo[1] + (j + .5 * (i % 2)) * cell) for i in range(int((hi[0] - lo[0]) / (1.5 * r)) + 2) for j in range(int((hi[1] - lo[1]) / cell) + 2)]
        cs = np.array(cs); cs = cs[surf.sdf_poly(cs, poly) < cell * .35]; V, FF = [], []
        for q in cs:
            n = len(V); V += [(q[0] + rr * math.cos(t * math.pi / 3), q[1] + rr * math.sin(t * math.pi / 3)) for rr in (r, r * (1 - 2 * w)) for t in range(6)]; FF += [[n + t, n + (t + 1) % 6, n + 6 + (t + 1) % 6, n + 6 + t] for t in range(6)]
        if not V: return []
        V = np.array(V); z = Z(V); bad = np.isnan(z); FF = [q for q in FF if not bad[q].any()]; z = np.where(bad, 0, z); out = []
        for s in (1, -1):
            Q = np.zeros((len(V), 3)); Q[:, a], Q[:, b], Q[:, c] = V[:, 0], V[:, 1], z; Q[:, 1] *= s; me = bpy.data.meshes.new('HexMesh'); me.from_pydata([tuple(x) for x in Q], [], FF); me.materials.append(bl.mat(mat)); me.validate(); out.append(bl.link(bpy.data.objects.new('HexMesh', me)))
        return out
    def panel(k, part, f, src, mat, off=-.004, name='Panel', rim=(.003, .02, 2), sym='both'): k.add(part, name, k.cut(src, f).mesh(offset=off, rim=rim), mat, sym)
    def bars(k, part, f, src, ys, w=.006, off=-.012, mat='Chrome', depth=.03):
        """Vertical grille bars that follow the nose surface."""
        for y in ys: k.add(part, 'Grille_Bar', k.cut(src, f, Field(lambda P, u, v, y=y: np.abs(P[:, 1] - y) - w)).mesh(offset=off, rim=(.003, depth, 2)), mat)
    def strip(k, part, pts, sec, mat, view='top', off=0., name='Strip', mirror=True, **kw):
        """Trim strip laid along a projected polyline on the body."""
        for s in (1, -1) if mirror else (1,):
            L = []
            for a, b in pts: u, v, P, N = k.S.find(view, a, b, **kw); L.append(Vector((P[0], P[1] * s, P[2])) + Vector((N[0], N[1] * s, N[2])) * off)
            k.put(part, bl.sweep(name, bl.spline(L, 4), sec, mat))
    def badge_at(k, view, a, b, r, part, kind='ring', mat='Chrome', **kw):
        u, v, P, N = k.S.find(view, a, b, **kw); N = Vector(N); x = Vector((0, 1, 0)); y = N.cross(x).normalized(); M = Matrix((x, y, N)).transposed().to_4x4(); M.translation = Vector(P) + N * .001; k.emblem(M, r, part, kind, mat)
    def emblem(k, M, r, part, kind, mat='Chrome'):
        P = lambda o: (setattr(o, 'matrix_basis', M @ o.matrix_basis), k.put(part, o))
        P(bl.lathe('Emblem', [(r * .86, 0), (r * .86, .005), (r * .93, .007), (r, .005), (r, 0)], mat, 48, closed=True))
        if kind == 'star':
            for i in range(3): a = math.pi / 2 + i * 2 * math.pi / 3; P(bl.extrude('Star', [(r * .10 * math.cos(a + math.pi / 3 * j) if j % 2 or j else r * .9 * math.cos(a), r * .10 * math.sin(a + math.pi / 3 * j) if j % 2 or j else r * .9 * math.sin(a)) for j in (0, 1, -1)][::1], .006, mat, None, .001))
        elif kind == 'disc': P(bl.lathe('Emblem_Face', [(0, .004), (r * .86, .003)], 'BlackGloss', 40))
        elif kind == 'oval': pass
        elif kind == 'quarters':
            for i in range(4): P(bl.extrude('Quarter', [(0, 0)] + [(r * .62 * math.cos(i * math.pi / 2 + t), r * .62 * math.sin(i * math.pi / 2 + t)) for t in np.linspace(0, math.pi / 2, 10)], .004, 'White' if i % 2 else 'Blue', None, 0))
            P(bl.lathe('Emblem_Face', [(0, .001), (r * .86, .001)], 'BlackGloss', 40))
    def led(k, part, f, src, mat, off=-.006, name='LED', rim=(.002, .010, 2)): k.add(part, name, k.cut(src, f).mesh(offset=off, rim=rim), mat)
    def headlamp(k, f, src, depth=.085, wall=.082, bulge=0, glass='LampGlass', seal='BlackGloss'):
        k.add('Headlights', 'Lamp_Lens', k.cut(src, f.grow(-.0005)).mesh(offset=-.002, rim=(.002, .012, 2)), glass); k.add('Headlights', 'Lamp_Seal', k.cut(src, f.grow(.0045), -f.grow(-.005)).mesh(offset=-.004, rim=(.001, .05, 1)), seal)
        k.add('Headlights', 'Lamp_Bowl', k.cut(src, f.grow(.002)).mesh(offset=-depth), 'LampDark'); k.walls('Headlights', 'Lamp_Wall', src, f.grow(.001), wall, 'LampDark', -.006)
    def projector(k, x, y, z, r=.045, tilt=(0, .1), ring=False, part='Headlights', kind='proj'):
        """Lamp module looking forwards: bezel, lens, LED core; kind 'bowl' gives a faceted reflector."""
        for s in (1, -1):
            M = T((x, y * s, z)) @ bl.axis_mat(Vector((-1, tilt[0] * s, tilt[1])).normalized())
            def L(nm, prof, m, seg=40): o = bl.lathe(nm, [(a * r, b * r) for a, b in prof], m, seg); o.matrix_basis = M; k.put(part, o)
            L('Mod_Ring', [(.70, -.7), (1.04, -.7), (1.04, .27), (.96, .40), (.80, .27), (.70, .22)], 'Chrome' if kind == 'bowl' else 'BlackGloss')
            if kind == 'bowl':
                L('Mod_Bowl', [(.10, -.75), (.35, -.66), (.62, -.36), (.80, .05), (.86, .25)], 'Reflector'); L('Mod_Bulb', [(0, -.18), (.10, -.2), (.13, -.35), (.12, -.75)], 'LedWhite', 20); L('Mod_Glass', [(0, .34), (.4, .31), (.85, .22)], 'LampGlass')
            else:
                L('Mod_Bezel', [(.81, .22), (.88, .32), (.94, .25)], 'Chrome'); L('Mod_Lens', [(0, .53), (.27, .49), (.53, .33), (.71, .09), (.75, -.13), (0, -.44)], 'LampGlass'); L('Mod_Core', [(0, .04), (.40, .02), (.58, -.13), (.67, -.44)], 'Reflector'); L('Mod_Led', [(0, .10), (.17, .09), (.2, .04)], 'LedWhite')
            if ring: L('Mod_Halo', [(1.06, .20), (1.10, .42), (1.22, .42), (1.26, .20)], 'LedWhite')
    def taillamp(k, x, y, z, r, tilt=(.15, .1), inner=.45, part='Taillights'):
        """Round tail lamp looking rearwards: chrome ring, red ring LED, dark centre."""
        for s in (1, -1):
            M = T((x, y * s, z)) @ bl.axis_mat(Vector((1, tilt[0] * s, tilt[1])).normalized())
            def L(nm, prof, m): o = bl.lathe(nm, [(a * r, b * r) for a, b in prof], m, 56); o.matrix_basis = M; k.put(part, o)
            L('Tail_Can', [(.98, -.9), (1.03, -.9), (1.05, .05), (1.0, .13), (.94, .06), (.92, -.35), (0, -.45)], 'BlackGloss'); L('Tail_Ring', [(inner + .14, -.30), (inner + .16, -.06), (inner + .40, -.06), (inner + .44, -.30)], 'LedRed'); L('Tail_Eye', [(0, -.12), (inner * .6, -.14), (inner, -.30)], 'TailGlass'); L('Tail_Chrome', [(inner + .02, -.3), (inner + .06, -.10), (inner + .10, -.10), (inner + .12, -.3)], 'Chrome'); L('Tail_Glass', [(0, .12), (.5, .09), (.95, .02)], 'TailGlass')

    # ---------------------------------------------------------------- trim
    def mirror(k, c=(.90, .92, .93), foot=((.835, .74, .872), (.862, .865, .876)), size=(.10, .12, .064), mat='PaintSecond', low='BlackGloss', foot_mat='BlackPlastic', arm=.030):
        for s, nm in ((1, 'Right'), (-1, 'Left')):
            C0 = Vector((c[0], c[1] * s, c[2])); secs = []; lx0, w, h = size
            for dy, lx, hz, dx in ((-.9, .60, .53, .12), (-.70, .85, .78, .06), (-.25, .98, .97, 0), (.3, 1.0, 1.0, 0), (.7, .92, .87, .04), (.93, .68, .60, .10), (1, .36, .28, .16)):
                secs.append([C0 + Vector((((lx * 1.02 if math.cos(a) < 0 else lx * .5) * math.cos(a) + dx) * lx0, dy * w * s, hz * h * math.sin(a))) for a in (2 * math.pi * i / 12 for i in range(12))])
            o = bl.loft('Mirror_Shell', secs, [mat, low], lv=2)
            for f in o.data.polygons:
                if sum(o.data.vertices[i].co.z for i in f.vertices) / len(f.vertices) < c[2] - h * .3: f.material_index = 1
            R = Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z')
            k.put('Door_' + nm, o, bl.extrude('Mirror_Glass', ellipse(0, 0, w * .85, h * .80, 0, 40, 3.2), .004, 'Chrome', T(C0 + Vector((lx0 * .53, 0, 0))) @ R, .001), bl.extrude('Mirror_Rim', ellipse(0, 0, w * .90, h * .89, 0, 40, 3.0), .006, 'BlackPlastic', T(C0 + Vector((lx0 * .49, 0, 0))) @ R, .002),
                  bl.sweep('Mirror_Foot', bl.spline([Vector((a, b * s, z)) for a, b, z in (*foot, (c[0] - .003, c[1] - w * .4, c[2] - h * .3))], 5), bl.circ(arm, 14, arm * .4), foot_mat, up=(0, 0, 1), scale=lambda t: (1.25 - .35 * t, 1.0 + .3 * t)))
    def handle(k, x, z, L=.22, mat='Paint', h=.0165, slope=.012):
        for s, nm in ((1, 'Right'), (-1, 'Left')):
            u, v, P0, N = k.S.find('side', x, z, vmin=5.5); secs = []; n = Vector((0, s, .10)).normalized()
            for i in range(9):
                t = i / 8; X = (t - .5) * L; hh = h * (1 - abs(2 * t - 1)**3.2) + .003; o = .024 * (1 - abs(2 * t - 1)**2.6); P = k.S.find('side', x + X, z, vmin=5.5)[2]; c = Vector((x + X, P[1] * s, z + slope * (t - .5))) + n * o
                secs.append([c + Vector((0, 0, hh * math.sin(a))) + n * (.0085 * math.cos(a)) for a in (2 * math.pi * j / 10 for j in range(10))])
            e = ellipse(x, z - .003, L * .38, .024); m = k.cut(Patch(k.S, .008), inside('side', e, vmin=5.5)).mesh(offset=.0004); m['v'] = m['v'].copy(); m['v'][:, 1] -= .012 * np.clip(-surf.sdf_poly(m['v'][:, [0, 2]], e) / .02, 0, 1)
            k.put('Door_' + nm, bl.loft('Handle', secs, mat, lv=1), bl.obj('Handle_Pocket', m if s > 0 else mirrored(m), ['BlackGloss'], custom=False))
    def wipers(k, spans=((-.50, .06), (.0, .56))):
        w = np.array(k.C.SHAPES['wind']); m = w[w[:, 0] < np.interp(.45, [0, 1], [w[:, 0].min(), w[:, 0].max()])]; m = m[m[:, 1] >= 0]; m = m[np.argsort(m[:, 1])]
        for y0, y1 in spans:
            p = []
            for t in np.linspace(0, 1, 8): y = y0 + (y1 - y0) * t; x = float(np.interp(abs(y), m[:, 1], m[:, 0])) + .014 + .03 * t; p.append(Vector((x, y, k.z(x, y, vmax=6.5)[0] + .010)))
            q = p[1] + Vector((-.045, -.02, -.012)); k.put('Body', bl.sweep('Wiper_Blade', p, [(-.004, -.008), (.004, -.008), (.003, .006), (-.003, .006)], 'BlackPlastic'), bl.sweep('Wiper_Arm', bl.spline([q, p[2] + Vector((-.01, 0, .012)), p[4] + Vector((0, 0, .012))], 6), [(-.007, -.003), (.007, -.003), (.005, .003), (-.005, .003)], 'BlackPlastic', scale=lambda t: 1.2 - .6 * t), bl.cyl('Wiper_Pivot', .013, .020, tuple(q), 'BlackPlastic', 'z', 20, bev=.003))
    def liners(k, w=.40):
        for (cx, cz, r), yo, part in ((k.C.AF, k.C.FRONT['track'] + .08, 'Fenders'), (k.C.AR, k.C.REAR['track'] + .10, 'Body')):
            for s in (1, -1):
                V, Fc, n = [], [], 28
                for i in range(n + 1): a = math.radians(-22 + 224 * i / n); x, z = cx + (r + .010) * math.cos(a), cz + (r + .010) * math.sin(a); V += [(x, (yo - w) * s, z), (x, yo * s, z)]; Fc += [[2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i]] if i else []
                c = len(V); V.append((cx, (yo - w) * s, cz)); Fc += [[2 * i, 2 * i + 2, c] for i in range(n)]; me = bpy.data.meshes.new('Liner'); me.from_pydata(V, [], Fc); me.materials.append(bl.mat('Underbody')); o = bl.link(bpy.data.objects.new('Liner', me)); bl.shade(o); k.put(part, o)
    def plan(k, z, u0, u1, n=40, vend=11.5, push=0., xlim=None):
        """Right-half plan curve of the body at height z between columns u0..u1."""
        out = []
        for v in np.linspace(0, vend, n):
            us = np.linspace(u0, u1, 160); P = k.S(us, us * 0 + v); i = np.abs(P[:, 2] - z).argmin()
            if xlim and xlim(P[i, 0]): break
            N = k.S.normal(us[i:i + 1], np.array([v]))[0]; N[2] = 0; p = P[i] + N / np.linalg.norm(N) * push; out.append(p)
        out[0][1] = 0; return out
    def lipsweep(k, part, name, pts, z, sec, mat='BlackPlastic'):
        L = [Vector((p[0], -p[1], z)) for p in reversed(pts[1:])] + [Vector((p[0], p[1], z)) for p in pts]; k.put(part, bl.sweep(name, L, sec, mat, angle=30))
    def splitter(k, z=.11, xend=-.42, mat='BlackPlastic', zs=.20, reach=.045, th=.010):
        k.lipsweep('FrontBumper', 'Splitter', k.plan(zs, 0, k.u_at(-.3), 44, xlim=lambda x: x > xend), z, [(-reach, .001), (-reach + .005, th), (-reach + .017, th * .55), (.06, .008), (.20, .010), (.20, 0), (-reach + .015, -.004)], mat)
    def skirts(k, x0, x1, z=.15, mat='BlackPlastic', out=.05, h=.042):
        for s in (1, -1):
            pts = [Vector((x, k.S.find('side', x, z + .035, vmin=8)[2][1] * s, z)) for x in np.linspace(x0, x1, 22)]; sec = [(-.045, h), (.004, h - .002), (out * .45, .018), (out, .004), (out, -.006), (-.03, -.016)]
            o = bl.sweep('Skirt', pts, sec if s < 0 else [(-a, b) for a, b in sec], mat, angle=30); bl.bevel(o, .002, 2); k.put('Body', o)
    def text(k, s, size, at, part, mat='Chrome', view='front', shear=0., spread=0., depth=.0025, umin=None):
        """Lettering wrapped on the tail/nose (view 'front')."""
        n = len(s); rear = at[0] > 1
        for i, ch in enumerate(s):
            if ch == ' ': continue
            y = at[1] + (i - (n - 1) / 2) * (spread or size * .78) * (1 if rear else -1)
            u, v, P, N = k.S.find('front', abs(y), at[2], vmax=7.5, **({'umin': k.u_at(1.8)} if rear else {'umax': k.u_at(.2)})); N = Vector((N[0], N[1] * (1 if y >= 0 else -1), N[2])); P = Vector((P[0], y, P[2])); x = Vector((0, 0, 1)).cross(N).normalized(); M = Matrix((x, N.cross(x), N)).transposed().to_4x4(); M.translation = P + N * .0004; k.put(part, bl.text('Badge', ch, size, depth, mat, M, FONT, shear=shear))
    def foil(k, ch, th, cam, n=14):
        up, lo = [], []
        for i in range(n + 1): t = (1 - math.cos(math.pi * i / n)) / 2; y = 5 * th * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t**3 - .1036 * t**4); c = cam * 4 * t * (1 - t); up.append((t * ch, (y - c) * ch)); lo.append((t * ch, (-y - c) * ch))
        return up + lo[-2:0:-1]
    def plane(k, part, name, x, z, ch, th, cam, pitch, span, m, dz=lambda t: 0, dx=lambda t: 0, sc=lambda t: 1, lv=0):
        cp, sp = math.cos(pitch), math.sin(pitch); sec = k.foil(ch, th, cam); o = bl.loft(name, [[Vector((x + dx(t) + (a * cp - b * sp) * sc(t), t * span, z + dz(t) + (a * sp + b * cp) * sc(t))) for a, b in sec] for t in np.linspace(-1, 1, 33)], m, lv=lv, caps=True); bl.shade(o, 50); k.put(part, o)
    def hoop(k, part, name, path, chord, th=.12, pitch=.12, mat='Paint', cam=.03, n=10):
        """Wing that grows out of the bodywork: an airfoil swept along a mirrored path (right half given)."""
        P = [Vector((x, -y, z)) for x, y, z in reversed(path[:-1])] if abs(path[-1][1]) > 1e-6 else []
        R = [Vector(p) for p in path]; L = [Vector((p.x, -p.y, p.z)) for p in reversed(R[:-1])]; Q = bl.spline(R + L, 7); Q = [Vector(q) for q in Q]; N_ = len(Q); secs = []; F = k.foil(1, th, cam, n)
        for i, q in enumerate(Q):
            t = (Q[min(i + 1, N_ - 1)] - Q[max(i - 1, 0)]).normalized(); up = Vector((1, 0, 0)).cross(t).normalized() * -1; f = abs(2 * i / (N_ - 1) - 1); c = chord(f); cp, sp = math.cos(pitch * (1 - f**4)), math.sin(pitch * (1 - f**4))
            if up.z < 0 and f < .7: up = -up
            secs.append([q + Vector((1, 0, 0)) * ((a * cp - b * sp) * c - c * .5) + up * ((a * sp + b * cp) * c) for a, b in F])
        o = bl.loft(name, secs, mat, lv=0, caps=True); bl.shade(o, 50); k.put(part, o)
    def tips(k, spots, r=.045, x=None, L=.12, mat='Chrome', oval=1.0, sides=(1, -1)):
        for y, z, X in spots:
            for s in sides:
                M = T((X, y * s, z)) @ bl.axis_mat((1, 0, .02)) @ Matrix.Diagonal((oval, 1, 1, 1))
                for nm, prof, m in (('Tip', [(.90 * r, -L), (.92 * r, .06), (.96 * r, .072), (1.02 * r, .070), (1.05 * r, .058), (1.05 * r, -L)], mat), ('Tip_Core', [(0, -.02), (.9 * r, -.02)], 'Gap')): o = bl.lathe(nm, prof, m, 56, closed=nm == 'Tip'); o.matrix_basis = M; k.put('Exhaust', o)
    def plate(k, z, x=None, w=.52, h=.11, part='RearBumper', off=.010):
        u, v, P, N = k.S.find('front', 0, z, vmax=1, umin=k.u_at(1.8)); M = T((P[0] + off, 0, z)) @ Rz(math.pi / 2) @ Rx(math.pi / 2 - math.atan2(N[2], N[0]) * .6); a, b = w / 2, h / 2
        k.put(part, bl.extrude('Plate', rounded([(-a, -b), (a, -b), (a, b), (-a, b)], .008), .006, 'White', M, .001), bl.extrude('Plate_Frame', rounded([(-a - .008, -b - .008), (a + .008, -b - .008), (a + .008, b + .008), (-a - .008, b + .008)], .010), .005, 'BlackPlastic', M @ T((0, 0, -.003)), .001), bl.text('Plate_Text', 'VELOCE', h * .64, .0006, 'BlackPlastic', M @ T((.02, 0, .0034)), FONT, spacing=1.1))
    def diffuser(k, x0, x1, z0, z1, w=.55, strakes=(.12, .26, .40, .54), mat='BlackPlastic', part='RearBumper', sx=None):
        V = [(x0, 0, z0), (x0, w, z0), (x1, w, z1), (x1, 0, z1)]; V += [(x, -y, z) for x, y, z in V]; k.put(part, bl.cage('Diffuser_Ramp', V, [[0, 1, 2, 3], [7, 6, 5, 4]], mat, 0))
        for y in strakes:
            for s in (1, -1): k.put(part, bl.extrude('Strake', rounded([(x0 + .1, z0 + .02), (x0 + .16, z0 - .035), (x1 - .06, z0 - .02), (x1 + .02, z0 + .03), (x1 + .015, z1 - .01), (x1 - .08, z1)], .014), .008, mat, T((0, y * s, 0)) @ Rx(math.pi / 2), .002))

    # ---------------------------------------------------------------- mechanics and cabin
    def running_gear(k, engine, box, hi_top=.74, rear_top=.78, drive='rear', prop=None):
        C, put, hi = k.C, k.put, k.hi; WB, zf, zr, tf, tr = C.WB, C.FRONT['z'], C.REAR['z'], C.FRONT['track'], C.REAR['track']; put('Engine', *engine); put('Transmission', *box)
        for s in (1, -1):
            put('Suspension', *mech.corner(0, s, zf, tf, True, hi_top, .34), *mech.corner(WB, s, zr, tr, False, rear_top, .33), *mech.link((.11, s * .36, .28), (.075, s * (tf - .13), .275), .010, 'Steel'))
            if drive in ('rear', 'all'): put('Transmission', *mech.shaft((WB - .01, s * .16, zr), (WB, s * (tr - .17), zr)))
            if drive in ('front', 'all'): put('Transmission', *mech.shaft((.02, s * .14, zf - .06), (0, s * (tf - .17), zf)))
        put('Suspension', *mech.subframe(0, 0, .225, .34, .36), *mech.subframe(WB, 0, .235, .335, .42), *mech.antiroll(-.02, .28, .58, -.20), *mech.antiroll(WB + .02, .28, .56, .26), *mech.steering_rack(.12, .28, .32))
        if prop: a, b, z = prop; put('Transmission', bl.cyl('Prop_Shaft', .036, b - a, ((a + b) / 2, 0, z), 'Aluminium', 'x', 28), *[bl.cyl('Flex_Joint', .058, .035, (x, 0, z), 'Steel', 'x', 28, bev=.004) for x in (a, (a + b) / 2, b)])
    def differential(k, x, z, r=.12):
        k.put('Transmission', bl.lathe('Diff', [(0, -.13), (r * .6, -.12), (r, -.05), (r, .06), (r * .55, .13), (.05, .20), (.05, .24)], 'CastMetal', 40)); o = k.parts['Transmission'][-1]; o.matrix_basis = T((x, 0, z)) @ bl.axis_mat((-1, 0, 0)); [k.put('Transmission', bl.cyl('Diff_Flange', .055, .07, (x, s * .125, z), 'Aluminium', 'y', 28, bev=.004)) for s in (1, -1)]
    def exhaust(k, engine_ports, collector, mid, silencer, tips_at, r=.032, sil=(.10, .30, .075), sides=(1, -1)):
        """Two mirrored lines: ports -> collector -> mid pipe -> silencer -> tips."""
        for s in sides:
            m = lambda p: (p[0], p[1] * s, p[2])
            for i, p in enumerate(engine_ports): q = collector; k.put('Exhaust', bl.tube('Header', [m(p), m((p[0], p[1] + .045, p[2] - .05)), m((q[0] - .06, q[1], q[2] + .02 + .01 * i)), m(q)], .019, 'ExhaustHot', 14, 7))
            c = collector; k.put('Exhaust', bl.sweep('Catalyst', [Vector(m((c[0] + .03 + .04 * i, c[1], c[2]))) for i in range(6)], bl.circ(.055, 26), 'Titanium', scale=lambda t: .6 + .4 * min(1, math.sin(math.pi * t) * 2))); P = [m((c[0] + .22, c[1], c[2])), *[m(p) for p in mid]]
            k.put('Exhaust', bl.tube('Mid_Pipe', P, r, 'Titanium', 18, 8))
            for y, z, X in tips_at: k.put('Exhaust', bl.tube('Tail_Pipe', [m((silencer[0] + sil[0] * .5, silencer[1], silencer[2])), m((X - .10, y, z)), m((X, y, z))], r * .95, 'Titanium', 18, 6))
            k.put('Exhaust', bl.box('Silencer', (sil[0] * 2, sil[1], sil[2] * 2), m(silencer), 'Titanium', sil[2] * .6, seg=5))
    def tub(k, x0, x1, width=.74, sill=.40, zt=(.74, .80), mat='Aluminium', bulk=(.80, .86), engine_front=False, tank=(2.05, .30)):
        C, put = k.C, k.put; WB = C.WB; h = lambda t, zf, ys, zs: [(0, t), (.085, t), (.125, zf + .02), (.17, zf), (ys * .80, zf), (ys * .88, zf + .015), (ys * .93, zs), (ys, zs), (ys, .150)]; W = width
        st = [(x0, h(.42, .30, W * .82, sill + .02)), (x0 + .12, h(.40, .20, W * .90, sill)), (x0 + .30, h(.36, .165, W, sill - .04)), ((x0 + x1) / 2, h(.33, .160, W * 1.01, sill - .045)), (x1 - .30, h(.33, .160, W * 1.01, sill - .045)), (x1 - .12, h(.36, .20, W, sill)), (x1, h(.44, .38, W * .94, sill + .06))]; put('Chassis', mech.loft_tub('Monocoque', st, mat, .008))
        mats = [bl.loft('Footwell', [[Vector((min(max(x, x0 + .012), x1 - .012), (abs(y) - (.012 if k > 4 else 0)) * sd, z + .014)) for k, (y, z) in enumerate(q) if 1 < k < 8][::sd] for x, q in st], 'Carpet', 0, closed=False) for sd in (1, -1)]
        for m in mats:
            if sum(f.normal.z for f in m.data.polygons) < 0: m.data.flip_normals()
        put('Interior', *mats)      # no bare metal in sight from the seats
        for x, w, z0, z1 in ((x0 - .01, W * .82, .28, bulk[0]), (x1 + .02, W * .82, .34, bulk[1])):
            put('Chassis', bl.extrude('Bulkhead', rounded([(-w, z0), (w, z0), (w * .96, z1 - .06), (w * .8, z1), (-w * .8, z1), (-w * .96, z1 - .06)], .03), .010, mat, mech.Tr(x, 0, 0) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), .003), *[bl.box('Bulkhead_Rib', (.012, .014, (z1 - z0) * .8), (x + .008, float(y), (z0 + z1) / 2), mat, .003) for y in np.linspace(-w * .75, w * .75, 6)])
        nose, tail = C.NOSE + .10, C.TAIL - .13
        for s in (1, -1):
            for a, b in (((nose + .14, .43, .36), (x0 + .03, .43, .40)), ((x1 - .03, .40, .42), (tail - .12, .42, .44))): put('Chassis', bl.sweep('Longeron', bl.spline([(a[0], a[1] * s, a[2]), ((a[0] + b[0]) / 2, s * (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + .03), (b[0], b[1] * s, b[2])], 6), rounded([(-.028, -.045), (.028, -.045), (.028, .045), (-.028, .045)], .008, 4), 'Aluminium'))
            for x, z, y in ((0, zt[0], .425), (WB, zt[1], .415)): put('Chassis', bl.loft('Shock_Tower', [[Vector((x + dx * q, y * s + dy * q * .7, zz)) for dx, dy in ((-.13, -.10), (.13, -.10), (.13, .10), (-.13, .10))] for zz, q in ((.42, 1.1), (z - .06, .72), (z + .015, .60))], 'Aluminium', 0)); bl.bevel(k.parts['Chassis'][-1], .012, 3, 25)
            put('Chassis', bl.sweep('Tower_Brace', bl.spline([(.0, .42 * s, zt[0] + .02), (x0 * .5, .40 * s, zt[0] + .05), (x0 - .01, .34 * s, bulk[0])], 5), bl.circ(.014, 14), 'BlackGloss'), bl.box('Sill_Beam', (x1 - x0 - .3, .06, .12), ((x0 + x1) / 2, (W + .03) * s, .225), 'Aluminium', .012), bl.loft('Crash_Box', [[Vector((x, .43 * s + a, .33 + b)) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))] for x, w in ((nose + .14, .042), (nose + .08, .040), (nose + .02, .036))], 'Aluminium', 0))
        sq = lambda a, b: rounded([(-a, -b), (a, -b), (a, b), (-a, b)], .006, 4)
        put('Chassis', bl.sweep('Bumper_Beam', bl.spline([(nose + .08, -.56, .34), (nose + .02, -.3, .34), (nose, 0, .34), (nose + .02, .3, .34), (nose + .08, .56, .34)], 6), sq(.018, .04), 'Aluminium'), bl.sweep('Rear_Beam', bl.spline([(tail - .1, -.60, .47), (tail, -.3, .47), (tail + .02, 0, .47), (tail, .3, .47), (tail - .1, .60, .47)], 6), sq(.016, .035), 'Aluminium'))
        M = mech.Tr(nose + .13, 0, .38) @ mech.Ry(math.radians(-12)); n = 28 if k.hi else 12; L = [bl.box('Radiator_Core', (.040, .74, .34), (0, 0, 0), 'Mesh', .002)]; L[0].matrix_basis = M
        for i in range(n): o = bl.box('Radiator_Fin', (.044, .72, .0025), (0, 0, 0), 'Aluminium', 0); o.matrix_basis = M @ mech.Tr(0, 0, -.16 + i * (.32 / n)); L.append(o)
        for s in (1, -1): o = bl.box('Radiator_Tank', (.055, .045, .36), (0, 0, 0), 'BlackPlastic', .008); o.matrix_basis = M @ mech.Tr(0, s * .39, 0); L.append(o)
        put('Chassis', *L, bl.box('Fuel_Tank', (.30, .84, .24), (tank[0], 0, tank[1]), 'BlackPlastic', .04, seg=4)); w = k.C.WIDTH * .9; put('Chassis', bl.extrude('Under_Tray', rounded([(nose + .02, -.55), (-.35, -.60), (.35, -.62), (.50, -w), (WB - .48, -w), (WB - .35, -.55), (tail - .3, -.55), (tail - .3, .55), (WB - .35, .55), (WB - .48, w), (.50, w), (.35, .62), (-.35, .60), (nose + .02, .55)], .05), .006, 'Underbody', mech.Tr(0, 0, .135), .002))
    def cabin(k, dash, zd, seat_x, W=.66, D=-.365, floor=.175, shelf=None, wheel=None, ped=None, cage=False, screen=(.285, .135), accent='Stitch', rear_seats=False):
        put = k.put; hi = k.hi; put('Interior', *cabin.dashboard(dash, zd, W, D, hi, accent, screen), *cabin.pedals(ped or dash - .10, D, floor + .015))
        for y in (D, -D): put('Interior', *cabin.seat(seat_x, y, floor, hi=hi))
        put('Interior', bl.box('Carpet', (1.10, W * 2.05, .010), (seat_x - .18, 0, floor + .011), 'Alcantara', .004), bl.box('Tunnel', (1.25, .23, .22), (seat_x - .10, 0, floor + .095), 'Leather', .03, seg=3))
        if cage: put('Interior', *cabin.roll_cage(*cage))
        if rear_seats: put('Interior', *[bl.box('Rear_Seat', (.42, .46, .14), (seat_x + .66, y * .82, floor + .18), 'Leather', .05, seg=4) for y in (D, -D)], *[bl.box('Rear_Back', (.13, .46, .46), (seat_x + .90, y * .82, floor + .42), 'Leather', .05, (0, .42, 0), seg=4) for y in (D, -D)])
        if shelf: a, b, z0, z1 = shelf; put('Interior', bl.cage('Rear_Shelf', [(a, -.60, z0), (a, .60, z0), (a + .12, .58, z1), (a + .12, -.58, z1), (b, .50, z1 + .06), (b, -.50, z1 + .06)], [[0, 1, 2, 3], [3, 2, 4, 5]], 'Alcantara', 2, .01))
        o, M = cabin.steering_wheel(wheel or (dash + .245, D, zd - .07), hi=hi); put('Steering_Wheel', *o); k.wheel_at = wheel or (dash + .245, D, zd - .07)

    # ---------------------------------------------------------------- assembly
    def assemble(k, wheel, pivots):
        C = k.C; PV = dict(Steering_Wheel=getattr(k, 'wheel_at', None), **pivots); mid = (C.WB / 2, 0, .4); objs = {n: bl.join(n, v, PV.get(n) or mid) for n, v in k.parts.items()}
        for d, front, ax in ((C.FRONT, True, 'F'), (C.REAR, False, 'R')):
            ty = wheels.tyre(d['R'], d['rw'], d['W'], k.hi); ri = wheels.rim(wheel, d['rw'], d['W'] - .022, face=d.get('face', .055 if front else .075)); di, ca = wheels.brake(d.get('disc', .195 if front else .180), -.05, 0 if front else math.pi, front, k.hi)
            for s, sn in ((1, 'R'), (-1, 'L')):
                M = T((d['x'], d['track'] * s, d['z'])) @ Rx(-math.pi / 2 if s > 0 else math.pi / 2)
                for o, n in ((ty, 'Tyre_'), (ri, 'Rim_'), (di, 'Disc_'), (ca, 'Caliper_')): q = bl.dup(o, n + ax + sn, M); bl.apply(q); bl.pivot(q, (d['x'], d['track'] * s, d['z'])); objs[q.name] = q
            for o in (ty, ri, di, ca): bpy.data.objects.remove(o)
        return objs


def x_w(F): return .95
def turned(objs, o, a=math.pi):
    """Rotate a finished sub-assembly about the vertical axis through o."""
    M = T(o) @ Rz(a) @ T(-Vector(o))
    for q in objs: q.matrix_basis = M @ q.matrix_basis
    return objs
