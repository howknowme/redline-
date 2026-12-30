"""Road tyre with modelled tread blocks, rounded shoulders, sidewall ribs and raised lettering. Axis = Z, outer face +Z."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from . import bl


def _section(R, rw, W):
    """Half carcass profile (r, z) from bead to shoulder, z > 0 outward."""
    h = W / 2; s = R - rw
    P = [(rw - .006, h * .74), (rw + .001, h * .80), (rw + .008, h * .835), (rw + .013, h * .86), (rw + s * .22, h * .945), (rw + s * .36, h * .985), (rw + s * .50, h * 1.0), (rw + s * .64, h * .992), (rw + s * .78, h * .965), (rw + s * .88, h * .925), (R - .0075, h * .875)]
    return [(p.x, p.y) for p in bl.spline([(a, b, 0) for a, b in P], 3)]


def tyre(R, rw, W, hi=True, brand='VELOCE SPORT', size='235/45 ZR17', pitch=62):
    h = W / 2; seg = 192 if hi else 96; prof = _section(R, rw, W); gd = .0075
    # carcass: sidewalls + groove floor
    crown = lambda z: R - .0055 * (abs(z) / h)**2.6 - .0008
    floor = [(crown(h * t) - gd, h * t) for t in np.linspace(.86, -.86, 13)]
    o = bl.lathe('Tyre', prof + floor + [(r, -z) for r, z in reversed(prof)], 'Rubber', seg, angle=60); parts = [o]
    # tread: one pitch of blocks, repeated around the tyre
    bm = bmesh.new(); A = 2 * math.pi / pitch
    def block(z0, z1, a0, a1, skew=0., th=gd, ch=.0012, curve=0.):
        """Chamfered rubber block; skew shifts the angle across the width."""
        n = 3; ring = lambda dz, da, dr: [bm.verts.new(self) for self in pts(dz, da, dr)]
        def pts(dz, da, dr):
            out = []
            for z, a in [(z0 + dz, a0 + da + (a1 - a0 - 2 * da) * i / n) for i in range(n + 1)] + [(z1 - dz, a1 - da - (a1 - a0 - 2 * da) * i / n) for i in range(n + 1)]:
                t = (z - z0) / (z1 - z0); aa = a + skew * t + curve * t * t; r = crown(z) - dr; out.append((r * math.cos(aa), r * math.sin(aa), z))
            return out
        rs = [ring(0, 0, th), ring(0, 0, ch), ring(ch, ch / R, 0)]
        for p, q in zip(rs, rs[1:]):
            for i in range(len(p)): j = (i + 1) % len(p); bm.faces.new([p[i], p[j], q[j], q[i]])
        t = rs[-1]; m = len(t)
        for i in range(n): bm.faces.new([t[i], t[i + 1], t[m - 2 - i], t[m - 1 - i]])
    g = .06 * A
    for i in range(pitch):
        a = i * A
        block(-h * .075, h * .075, a, a + A, 0, ch=.0009)                                              # centre rib
        for s in (1, -1):
            z = lambda t: s * h * t
            lo, hi_ = sorted((z(.155), z(.40))); block(lo, hi_, a + g, a + A - g, .55 * A * s * (1 if s > 0 else 1), curve=.10 * A)
            lo, hi_ = sorted((z(.475), z(.70))); block(lo, hi_, a + g * 1.2, a + A * .5 - g * .4, .38 * A * s); block(lo, hi_, a + A * .5 + g * .4, a + A - g * 1.2, .38 * A * s)
            lo, hi_ = sorted((z(.735), z(.905))); block(lo, hi_, a + g * 1.6, a + A - g * 1.6, .20 * A * s, th=.006)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); parts.append(bl.bm_obj('Tread', bm, 'Rubber', angle=30))
    # sidewall: protector ribs, bead line, serrated band
    s = R - rw; side = lambda t: next((z for r, z in prof if r >= rw + s * t), h)
    for t, w, d in ((.13, .0022, .0012), (.30, .0012, .0007), (.70, .0012, .0007), (.86, .0030, .0014)):
        r = rw + s * t; z = np.interp(r, [p[0] for p in prof], [p[1] for p in prof])
        for q in (1, -1): parts.append(bl.lathe('Rib', [(r - w, q * (z - .0012)), (r - w * .45, q * (z + d)), (r + w * .45, q * (z + d)), (r + w, q * (z - .0016))], 'Rubber', seg))
    if hi:
        bm = bmesh.new(); n = 300
        for i in range(n):
            a = 2 * math.pi * i / n; r0, r1 = rw + s * .885, rw + s * .955; z0, z1 = (np.interp(r, [p[0] for p in prof], [p[1] for p in prof]) for r in (r0, r1))
            for q in (1, -1): bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(((r0 + r1) / 2, 0, q * (z0 + z1) / 2)) @ Matrix.Rotation(q * math.atan2(z0 - z1, r1 - r0), 4, 'Y') @ Matrix.Diagonal((r1 - r0, .0016, .0016, 1)))
        parts.append(bl.bm_obj('Serration', bm, 'Rubber', smooth=False))
        def arc(txt, rm, size_, ang, d=.0010, sp=1.0):
            z = np.interp(rm, [p[0] for p in prof], [p[1] for p in prof]); r1 = rm + .006; slope = math.atan2(np.interp(rm + .008, [p[0] for p in prof], [p[1] for p in prof]) - np.interp(rm - .008, [p[0] for p in prof], [p[1] for p in prof]), .016); step = size_ * .74 * sp / rm; n = len(txt)
            for i, c in enumerate(txt):
                if c == ' ': continue
                a = ang - (i - (n - 1) / 2) * step; M = Matrix.Rotation(a - math.pi / 2, 4, 'Z') @ Matrix.Translation((0, rm, z - .0003)) @ Matrix.Rotation(slope, 4, 'X')
                q = bl.text('L', c, size_, d, 'RubberMark', M); parts.append(q)
        for k in (0, math.pi):
            arc(brand, rw + s * .52, s * .27, math.pi / 2 + k, sp=1.05); arc(size, rw + s * .53, s * .17, k, sp=1.0)
        arc('93W  TUBELESS  RADIAL', rw + s * .215, s * .075, math.pi / 4); arc('TREADWEAR 220  TRACTION AA', rw + s * .215, s * .070, math.pi * 1.25)
    return bl.join('Tyre', parts)
