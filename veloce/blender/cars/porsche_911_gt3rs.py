"""Porsche 911 GT3 RS (992): exterior panels, lamps, aero."""
import math, numpy as np
from mathutils import Vector, Matrix
from lib import surf, bl
from lib.surf import Surf, Patch, Field, inside, cyl, rounded, smooth_closed, ellipse, mirrored, joined, curve, left_of
from cars import porsche_body as B

ID = 'porsche-911-gt3-rs'
WB = 2.457
FRONT = dict(x=0, z=.350, R=.350, rw=.262, W=.275, track=.800)
REAR = dict(x=WB, z=.367, R=.367, rw=.275, W=.335, track=.772)
AF, AR = (0, .352, .377), (WB, .369, .390)
G = .0021   # half shut-line gap


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def deform(P, u, v):
    x, y, z = P[:, 0], P[:, 1].copy(), P[:, 2].copy()
    s = np.sign(y) + (y == 0)
    side = smooth(6.6, 8.0, v)
    # front fender trailing edge: door skin is tucked under a fading character line
    line = .632 + .012 * (x - .4)
    d = .034 * (1 - smooth(.36, 1.55, x))**1.2 * smooth(.15, .30, x) * (1 - smooth(line - .040, line + .006, z)) * (1 - .55 * smooth(.42, .16, z))
    # rolled arch lips
    lip = 0
    for cx, cz, r in (AF, AR):
        q = np.hypot(x - cx, z - cz) - r
        lip = lip + .011 * np.exp(-(np.clip(q, 0, 1) / .026)**2) * smooth(-.02, .12, z - cz + .1)
    y = y + s * side * (lip - d)
    # hood power dome falls away to a shallow valley before the fender
    return np.stack([x, y, z], 1)


S = Surf(B.NET, deform)
LAMP = ((-.47, .655, .72), (0, 1, 0), (.818, 0, .575))


def tail_poly(d=0.0):
    p = rounded([(-.02, .772 + d, 0), (.60, .772 + d, .1), (1.075 + d, .770 + d, .008), (1.105 + d, .752, .01), (1.0, .702 - d, .03), (.56, .694 - d, .02), (.50, .708 - d, .02), (-.02, .708 - d, 0)], .01, 8)
    return p


SHAPES = dict(
    hood=smooth_closed([(-.925, -.30), (-.928, 0), (-.922, .17), (-.892, .31), (-.835, .392), (-.62, .432), (-.22, .505), (.12, .560), (.30, .588), (.385, .55), (.365, .40), (.335, .2), (.325, 0), (.335, -.3)]),
    vent=rounded([(-.515, .118), (-.480, .385), (-.150, .425), (-.135, .235)], .018),
    wind=rounded([(.395, -.3, 0), (.395, 0, 0), (.407, .16, .5), (.445, .32, .5), (.525, .47, .4), (.605, .568, .05), (.655, .590, .03), (.82, .545, .4), (1.0, .468, .4), (1.085, .418, .04), (1.080, .25, .4), (1.068, 0, 0), (1.068, -.3, 0)], .02, 10),
    roof=rounded([(1.092, -.3, 0), (1.092, 0, 0), (1.105, .25, .4), (1.118, .395, .03), (1.45, .432, .6), (1.75, .425, .6), (2.03, .398, .03), (2.018, .2, .5), (2.012, 0, 0), (2.012, -.3, 0)], .02, 10),
    rear=rounded([(2.04, -.3, 0), (2.04, 0, 0), (2.048, .2, .5), (2.068, .375, .035), (2.40, .352, .5), (2.625, .310, .05), (2.655, .15, .5), (2.66, 0, 0), (2.66, -.3, 0)], .02, 10),
    lid=smooth_closed([(2.685, -.3), (2.685, 0), (2.68, .20), (2.665, .345, 'c'), (2.80, .43), (2.95, .535), (3.08, .628), (3.17, .655), (3.26, .62), (3.35, .46), (3.392, .25), (3.40, 0), (3.40, -.3)]),
    grille=rounded([(2.715, -.3, 0), (2.715, 0, 0), (2.715, .315, .03), (2.90, .375, .2), (3.03, .385, .04), (3.06, .25, .2), (3.07, 0, 0), (3.07, -.3, 0)], .02, 8),
    dlo=smooth_closed([(.725, .876), (.87, .985), (1.03, 1.085), (1.20, 1.148), (1.42, 1.172), (1.68, 1.152), (1.95, 1.103), (2.18, 1.045), (2.345, .990), (2.405, .955), (2.37, .934), (2.10, .914), (1.75, .899), (1.20, .886)]),
    door=smooth_closed([(.640, .884), (.565, .79), (.537, .68), (.535, .52), (.545, .36), (.562, .262), (.62, .252), (1.05, .255), (1.35, .268), (1.52, .315), (1.68, .44), (1.785, .60), (1.822, .72), (1.805, .82), (1.748, .902), (1.3, .892)]),
    intake=smooth_closed([(2.085, .806), (2.150, .822), (2.186, .806), (2.165, .745), (2.110, .660), (2.052, .592), (1.995, .574), (1.950, .584), (1.962, .640), (2.010, .720)]),
    louvre=smooth_closed([(-.150, .748), (-.05, .820), (.055, .866, 'c'), (.110, .868), (.245, .860, 'c'), (.175, .815), (.150, .778), (.235, .735), (.330, .645, 'c'), (.300, .640, 'c'), (.170, .722), (.04, .752)]),
    slot1=rounded([(-.120, .757), (-.055, .802), (.040, .855), (.085, .856), (.008, .800), (-.035, .757)], .008),
    slot2=rounded([(.010, .764), (.060, .806), (.135, .855), (.205, .852), (.140, .805), (.110, .768)], .008),
    bumper_cut=[(-1.3, .535), (-.95, .552), (-.72, .575), (-.52, .588), (-.30, .596)],
    chin=rounded([(-.3, .432, 0), (.30, .432, .3), (.50, .440, .1), (.585, .462, .02), (.795, .468, .008), (.800, .436, .02), (.705, .10, .02), (-.3, .10, 0)], .01, 8),
    mouth=rounded([(-.3, .372, 0), (.44, .378, .04), (.545, .335, .03), (.455, .185, .04), (-.3, .175, 0)], .02, 8),
    drl=rounded([(.590, .458), (.790, .464), (.792, .444), (.590, .436)], .006),
    marker=smooth_closed([(-.655, .447), (-.60, .462), (-.505, .466), (-.498, .450), (-.56, .440), (-.64, .438)]),
    rbumper_cut=[(3.02, .775), (2.93, .745), (2.87, .690), (2.80, .650), (2.70, .640)],
    rblack=rounded([(-.02, .505, 0), (.62, .505, .05), (.735, .475, .05), (.800, .325, .06), (.88, .268, .05), (1.30, .245, 0), (1.30, .05, 0), (-.02, .05, 0)], .02, 8),
    reflector=rounded([(.52, .402), (.735, .392), (.745, .362), (.52, .368)], .006),
    plate=rounded([(-.02, .485, 0), (.275, .485), (.275, .345), (-.02, .345, 0)], .012),
    blade_f1=rounded([(-.520, .515, .03), (-.28, .530), (-.28, .10), (-.62, .10), (-.585, .20)], .02),
    blade_f2=rounded([(.27, .552), (.470, .548, .02), (.545, .26), (.560, .10), (.27, .10)], .01),
    blade_r=rounded([(2.72, .575), (2.945, .560, .02), (3.035, .270, .03), (3.06, .10), (2.72, .10)], .01),
)

T = dict(side='side', top='top', front='front')


def build(step=.012, hi=True):
    """Creates the exterior; returns {part: [objects]}."""
    q = SHAPES; seg = 3 if hi else 2
    rim = (.0016, .030, seg)
    parts = {}
    def add(part, name, m, mats, sym='both', **k):
        """sym both: mirror into one object; split: separate L/R."""
        if sym == 'split':
            parts.setdefault(part + '_Right', []).append(bl.obj(name + '_R', m, mats, **k))
            parts.setdefault(part + '_Left', []).append(bl.obj(name + '_L', mirrored(m), mats, **k))
        elif sym == 'one':
            parts.setdefault(part, []).append(bl.obj(name, m, mats, **k))
        else:
            parts.setdefault(part, []).append(bl.obj(name, joined(m, mirrored(m)), mats, **k))
    def put(part, *obs): parts.setdefault(part, []).extend(obs)

    base = Patch(S, step)
    arches = cyl(*AF) | cyl(*AR)
    lampE = ellipse(0, 0, .122, .178, -.10, 120, 2.15)
    F = {k: inside(*a, **kw) for k, a, kw in [
        ('hood', ('top', q['hood']), dict(vmax=6.3, umax=2.4)),
        ('vent', ('top', q['vent']), dict(vmax=6, umax=2.6)),
        ('wind', ('top', q['wind']), dict(vmax=6.5)),
        ('roof', ('top', q['roof']), dict(vmax=4.6)),
        ('rear', ('top', q['rear']), dict(vmax=4.6)),
        ('lid', ('top', q['lid']), dict(vmax=7.4)),
        ('grille', ('top', q['grille']), dict(vmax=5)),
        ('dlo', ('side', q['dlo']), dict(vmin=3.0, vmax=7)),
        ('door', ('side', q['door']), dict(vmin=5.2)),
        ('intake', ('side', q['intake']), dict(vmin=6)),
        ('louvre', ('side', q['louvre']), dict(vmin=6.2)),
        ('slot1', ('side', q['slot1']), dict(vmin=6)),
        ('slot2', ('side', q['slot2']), dict(vmin=6)),
        ('lamp', (LAMP, lampE), dict(umax=2.2)),
        ('chin', ('front', q['chin']), dict(umax=1.15)),
        ('mouth', ('front', q['mouth']), dict(umax=1.0)),
        ('drl', ('front', q['drl']), dict(umax=1.15)),
        ('marker', ('side', q['marker']), dict(vmin=6)),
        ('tail', ('rear', tail_poly()), dict(umin=3.9)),
        ('rblack', ('rear', q['rblack']), dict(umin=3.9)),
        ('refl', ('rear', q['reflector']), dict(umin=3.9)),
        ('blade_f1', ('side', q['blade_f1']), dict(vmin=6)),
        ('blade_f2', ('side', q['blade_f2']), dict(vmin=6)),
        ('blade_r', ('side', q['blade_r']), dict(vmin=6)),
    ]}
    bcut = left_of('side', q['bumper_cut'])     # negative above
    fcut = Field(lambda P, u, v: np.where(P[:, 0] < 0, 1, 0) * 0 - bcut(P, u, v)) & Field(lambda P, u, v: P[:, 0] + .02)
    rcutl = curve(q['rbumper_cut'])
    rcut = Field(lambda P, u, v: surf.sdf_line(surf.project(P, 'side'), rcutl)) & Field(lambda P, u, v: 2.6 - P[:, 0])
    rcut = rcut | (Field(lambda P, u, v: P[:, 2] - .74) & Field(lambda P, u, v: 3.0 - P[:, 0]))
    S_ = lambda *f: base.copy().clip(*f)
    far = -arches

    # -------- painted shell
    front = S_(Field(lambda P, u, v: P[:, 0] - .75), far)
    rearp = S_(Field(lambda P, u, v: .60 - P[:, 0]), far)
    fb = front.copy().clip(fcut, -F['chin'].grow(G), -F['marker'].grow(.001), -F['blade_f1'].grow(0), -F['hood'].grow(G), -F['lamp'].grow(.004))
    add('FrontBumper', 'Bumper_Front', fb.mesh(rim=rim), ['Paint'])
    hood = front.copy().clip(F['hood'].grow(-G), -F['vent'].grow(.001))
    add('Hood', 'Hood_Skin', hood.mesh(rim=rim, inner=.014), ['Paint', 'BlackPlastic'])
    split = curve([(.533, .05), (.533, .5), (.560, .76), (.632, .872), (.64, .90), (.70, 1.2)])
    fend = Field(lambda P, u, v: -surf.sdf_line(surf.project(P, 'side'), split[::-1]))
    fender = front.copy().clip(fend.grow(-G * .6), (-fcut).grow(-G), -F['hood'].grow(G), -F['wind'].grow(.004), -F['lamp'].grow(.004), -F['louvre'].grow(.0008), -F['door'].grow(G), -F['blade_f2'].grow(0),
                               Field(lambda P, u, v: np.where(v < 4.2, .33 - P[:, 0], -1.)) | F['hood'].grow(-1) | Field(lambda P, u, v: np.where(P[:, 0] < .33, -1., (4.4 - v) * .1)))
    add('Fenders', 'Fender_Front', fender.mesh(rim=rim), ['Paint'])
    # cowl
    cowl = front.copy().clip(Field(lambda P, u, v: .30 - P[:, 0]), -F['hood'].grow(G), -F['wind'].grow(.003), Field(lambda P, u, v: (v - 4.45) * .1), Field(lambda P, u, v: P[:, 0] - .60))
    add('Body', 'Cowl', cowl.mesh(offset=-.006, rim=(.002, .02, 2)), ['BlackPlastic'])
    side = rearp.copy().clip((-fend).grow(-G * .6), -F['wind'].grow(.004), -F['roof'].grow(G), -F['rear'].grow(.004), -F['dlo'].grow(.001), -F['door'].grow(G), -F['lid'].grow(G), -F['intake'].grow(.001),
                             (-rcut).grow(-G), -F['tail'].grow(.0015), -F['blade_r'].grow(0),
                             Field(lambda P, u, v: np.where(v < 3, np.where((P[:, 0] > 2.6) & (P[:, 0] < 2.75), .1, -1.), -1.)))
    add('Body', 'Body_Shell', side.mesh(rim=rim), ['Paint'])
    # bridge between rear glass and lid
    br = rearp.copy().clip(-F['rear'].grow(.004), -F['lid'].grow(G), Field(lambda P, u, v: 2.60 - P[:, 0]), Field(lambda P, u, v: P[:, 0] - 2.76), Field(lambda P, u, v: (v - 3) * .1))
    add('Body', 'Rear_Bridge', br.mesh(offset=-.002, rim=(.001, .012, 2)), ['BlackPlastic'])
    roof = rearp.copy().clip(F['roof'].grow(-G))
    add('Body', 'Roof', roof.mesh(rim=rim), ['PaintSecond'])
    lid = rearp.copy().clip(F['lid'].grow(-G), -F['grille'].grow(.001), -F['tail'].grow(.0015))
    add('Trunk', 'Engine_Lid', lid.mesh(rim=rim, inner=.012), ['Paint', 'BlackPlastic'])
    rb = rearp.copy().clip(rcut.grow(-G), -F['tail'].grow(.0015), -F['lid'].grow(G), -F['rblack'].grow(G), -F['blade_r'].grow(0))
    add('RearBumper', 'Bumper_Rear', rb.mesh(rim=rim), ['Paint'])
    tipcut = inside('front', ellipse(0, .258, .142, .074, 0, 80, 2.6), umin=3.9)
    rk = rearp.copy().clip(F['rblack'].grow(-G * .5), -tipcut, -F['refl'].grow(.001), -F['blade_r'].grow(0), Field(lambda P, u, v: .168 - P[:, 2]))
    add('RearBumper', 'Bumper_Rear_Lower', rk.mesh(offset=-.004, rim=(.003, .02, seg)), ['BlackPlastic'])
    add('RearBumper', 'Rear_Reflector', rearp.copy().clip(F['refl'].grow(-.0005)).mesh(offset=-.004, rim=(.001, .01, 1)), ['TailGlass'])
    add('RearBumper', 'Rear_Reflector_Core', rearp.copy().clip(F['refl'].grow(.004)).mesh(offset=-.014), ['LedRed'])

    skin = S_(-F['hood'].grow(-.02), -F['wind'].grow(.02), -F['roof'].grow(-.02), -F['rear'].grow(.02), -F['dlo'].grow(.02), -F['door'].grow(.03), -F['lid'].grow(-.02), -F['intake'].grow(.012),
              -F['lamp'].grow(.012), -F['louvre'].grow(.006), -F['chin'].grow(-.01), -F['tail'].grow(-.004), -(arches.grow(.012)), Field(lambda P, u, v: np.where((P[:, 0] > .30) & (P[:, 0] < .72) & (v < 6.2), .1, -1.)))
    add('Body', 'Inner_Skin', skin.mesh(offset=-.031), ['Underbody'])
    # rubber seals under every shut line
    def seal(part, f, src=None, *extra):
        add(part, 'Seal', (src or base).copy().clip(Field(lambda P, u, v: np.abs(f(P, u, v)) - .012), *extra).mesh(offset=-.012), ['Gap'])
    seal('Body', F['door'], None, -F['dlo'].grow(.002)); seal('Fenders', F['hood'], front, -F['wind'].grow(.004), -F['lamp'].grow(.004)); seal('Body', F['lid'], rearp, -F['rear'].grow(.004), -F['tail'].grow(.002)); seal('Body', F['roof'], rearp, -F['wind'], -F['rear'])
    seal('Chassis', bcut, front, Field(lambda P, u, v: P[:, 0] + .02), -F['hood'].grow(.01)); seal('Chassis', rcut, rearp, -F['tail'].grow(.002), -F['lid'])
    # -------- doors: outer skin, inner structure, trim
    d = front.copy(); full = S_(F['door'].grow(-G), -F['dlo'].grow(.001))
    add('Door', 'Door_Skin', full.mesh(rim=rim), ['Paint'], 'split')
    din = S_(F['door'].grow(-.012), -F['dlo'].grow(.004))
    add('Door', 'Door_Inner', dict(din.mesh(offset=-.070, rim=(.012, .03, 3)), **{}), ['Leather'], 'split')
    inn = din.mesh(offset=-.012, rim=(0, .075, 1)); inn = dict(inn, f=[f for f, t in zip(inn['f'], inn['tag'])][len(din.faces):], tag=[0] * (len(inn['f']) - len(din.faces)))
    add('Door', 'Door_Frame', inn, ['BlackPlastic'], 'split')

    # -------- glazing
    add('Body', 'Windshield', front_glass(base, F['wind'].grow(-.002)).mesh(offset=-.002, rim=(.0015, .004, 2)), ['Glass'])
    add('Body', 'Windshield_Frit', S_(F['wind'].grow(-.003), -F['wind'].grow(-.030)).mesh(offset=-.0065), ['BlackGloss'])
    add('Body', 'Rear_Glass', S_(F['rear'].grow(-.002)).mesh(offset=-.002, rim=(.0015, .004, 2)), ['Glass'])
    add('Body', 'Rear_Frit', S_(F['rear'].grow(-.003), -F['rear'].grow(-.028)).mesh(offset=-.0065), ['BlackGloss'])
    pil = lambda x0, x1: Field(lambda P, u, v: np.maximum(x0(P) - P[:, 0], P[:, 0] - x1(P)))
    px = lambda P: 1.745 + (P[:, 2] - .90) * .26
    trim = Field(lambda P, u, v: F['dlo'](P, u, v))
    ring = S_(F['dlo'].grow(-.0005), -(F['dlo'].grow(-.013)))
    add('Body', 'Window_Trim', ring.copy().clip(Field(lambda P, u, v: .904 - P[:, 2]) | Field(lambda P, u, v: 1.745 - P[:, 0])).mesh(offset=-.0015, rim=(.0015, .02, 2)), ['BlackGloss'])
    add('Door', 'Window_Seal', ring.copy().clip(Field(lambda P, u, v: P[:, 2] - .9035), Field(lambda P, u, v: P[:, 0] - 1.744)).mesh(offset=-.0015, rim=(.0015, .02, 2)), ['BlackGloss'], 'split')
    bp = S_(F['dlo'].grow(-.012), pil(lambda P: px(P) - .003, lambda P: px(P) + .048))
    add('Body', 'B_Pillar', bp.mesh(offset=-.003, rim=(.001, .02, 1)), ['BlackGloss'])
    add('Door', 'Side_Glass', S_(F['dlo'].grow(-.011), Field(lambda P, u, v: P[:, 0] - px(P) + .001)).mesh(offset=-.007, rim=(.001, .004, 1)), ['Glass'], 'split')
    add('Body', 'Quarter_Glass', S_(F['dlo'].grow(-.011), Field(lambda P, u, v: px(P) + .046 - P[:, 0])).mesh(offset=-.005, rim=(.001, .004, 1)), ['Glass'])

    # -------- headlamps
    lamp = front.copy().clip(F['lamp'].grow(-.0005))
    bul = Field(lambda P, u, v: F['lamp'](P, u, v))
    def lens(m, lift):
        P = m['v']; dd = -surf.sdf_poly(surf.project(P, LAMP), lampE); m = dict(m); m['v'] = P + m['n'] * (lift * np.clip(dd / .10, 0, 1)**.55)[:, None]; return m
    lm = lens(lamp.mesh(offset=-.003, rim=(.002, .012, 2)), .010)
    add('Headlights', 'Headlamp_Lens', lm, ['LampGlass'], custom=False)
    add('Headlights', 'Headlamp_Seal', front.copy().clip(F['lamp'].grow(.0045), -F['lamp'].grow(-.006)).mesh(offset=-.004, rim=(.001, .05, 1)), ['BlackGloss'])
    add('Headlights', 'Headlamp_Bowl', front.copy().clip(F['lamp'].grow(.002)).mesh(offset=-.085), ['LampDark'])
    wall = front.copy().clip(F['lamp'].grow(.001)).mesh(offset=-.006, rim=(0, .082, 1)); n0 = len(front.copy().clip(F['lamp'].grow(.001)).faces)
    add('Headlights', 'Headlamp_Wall', dict(wall, f=[list(reversed(f)) for f in wall['f'][n0:]], n=-wall['n'], tag=[0] * (len(wall['f']) - n0)), ['LampDark'])
    put('Headlights', *headlamp_internals(hi))
    add('FrontBumper', 'Side_Marker', front.copy().clip(F['marker']).mesh(rim=(.002, .008, 2)), ['LedAmber'])

    # -------- front face
    chin = front.copy().clip(F['chin'].grow(-G * .5), -F['mouth'], -F['drl'].grow(.001), Field(lambda P, u, v: .135 - P[:, 2]))
    add('FrontBumper', 'Chin', chin.mesh(offset=-.006, rim=(.004, .05, seg)), ['BlackPlastic'])
    add('Headlights', 'DRL', front.copy().clip(F['drl']).mesh(offset=-.010, rim=(.002, .008, 2)), ['LedWhite'])
    put('FrontBumper', *front_aero(hi))
    # hood outlets
    put('Hood', *hood_vents(front, F, hi))
    # fender louvres
    lv = front.copy().clip(F['louvre'].grow(-.0005), -F['slot1'], -F['slot2'])
    add('Fenders', 'Louvre', lv.mesh(offset=.0025, rim=(.002, .022, seg)), ['BlackPlastic'])
    add('Fenders', 'Louvre_Floor', front.copy().clip(F['slot1'].grow(.006) | F['slot2'].grow(.006)).mesh(offset=-.028), ['Gap'])
    for sl, x0 in (('slot1', -.03), ('slot2', .10)):
        fin = front.copy().clip(F[sl].grow(.002), Field(lambda P, u, v, x0=x0: np.abs((P[:, 0] - x0) - (P[:, 2] - .81) * 1.15 - .018) - .009))
        add('Fenders', 'Louvre_Fin', fin.mesh(offset=.004, rim=(.003, .026, 2)), ['BlackPlastic'])
    # blades
    add('FrontBumper', 'Blade_Front', front.copy().clip(F['blade_f1'], Field(lambda P, u, v: .115 - P[:, 2])).mesh(offset=.008, rim=(.006, .03, seg)), ['BlackPlastic'])
    add('Fenders', 'Blade_Mid', front.copy().clip(F['blade_f2'], Field(lambda P, u, v: .115 - P[:, 2])).mesh(offset=.018, rim=(.006, .05, seg)), ['BlackPlastic'])
    add('RearBumper', 'Blade_Rear', rearp.copy().clip(F['blade_r'], Field(lambda P, u, v: .115 - P[:, 2])).mesh(offset=.010, rim=(.006, .03, seg)), ['BlackPlastic'])
    put('FrontBumper', *side_fins())
    # side intake
    duct = rearp.copy().clip(F['intake']).mesh(offset=0, rim=(0, .070, 1)); nd = len(rearp.copy().clip(F['intake']).faces)
    add('Body', 'Intake_Lip', rearp.copy().clip(F['intake'].grow(.0005), -F['intake'].grow(-.010)).mesh(offset=.002, rim=(.002, .03, 2)), ['BlackPlastic'])
    add('Body', 'Intake_Wall', dict(duct, f=[list(reversed(f)) for f in duct['f'][nd:]], n=-duct['n'], tag=[0] * (len(duct['f']) - nd)), ['BlackPlastic'])
    add('Body', 'Intake_Core', rearp.copy().clip(F['intake'].grow(.004)).mesh(offset=-.068), ['Gap'])
    # tail lamps
    tl = rearp.copy().clip(F['tail'])
    add('Taillights', 'Tail_Base', tl.mesh(offset=-.016, rim=(.001, .02, 1)), ['BlackGloss'])
    ledb = inside('rear', rounded([(-.02, .764, 0), (.98, .763), (1.06, .756), (.98, .7535), (-.02, .7535, 0)], .003), umin=3.9)
    add('Taillights', 'Tail_LED', rearp.copy().clip(ledb).mesh(offset=-.006, rim=(.002, .010, 2)), ['LedRed'])
    clus = inside('rear', rounded([(.555, .7475), (1.045, .7475, .004), (.985, .7065, .02), (.585, .7025, .01)], .006), umin=3.9)
    add('Taillights', 'Tail_Lens', rearp.copy().clip(clus).mesh(offset=-.0015, rim=(.002, .012, 2)), ['GlassDark'])
    for i in range(4):
        z = .7405 - i * .0088
        bar = inside('rear', rounded([(.60 + .012 * i, z), (1.030 - .012 * i, z), (1.022 - .012 * i, z - .0042), (.60 + .012 * i, z - .0042)], .0015), umin=3.9)
        add('Taillights', 'Tail_Blade', rearp.copy().clip(bar).mesh(offset=-.0075, rim=(.001, .006, 2)), ['LedRed' if i in (0, 3) else 'TailGlass'])
    put('Taillights', *badge('PORSCHE', .037, .7300, 'Aluminium', spread=.066))
    put('Trunk', *engine_lid_parts(hi))
    put('RearWing', *rear_wing(hi))
    put('RearBumper', *diffuser(hi)); put('Exhaust', *tips(hi))
    put('Body', *skirts(), *handles_fixed(), *wipers())
    for s, n in ((1, 'Right'), (-1, 'Left')):
        put('Door_' + n, *mirror(s, hi), *handle(s))
    lf, lr = liners(hi); put('Fenders', *lf); put('Body', *lr)
    for k, o in decals(base, hi): put(k, o)
    return parts


def front_glass(base, f): return base.copy().clip(f)


def headlamp_internals(hi):
    out = []
    o = np.array(LAMP[0]); 
    for s in (1, -1):
        c = Vector((-.485, .655 * s, .675)); ax = Vector((-1, .06 * s, .10)).normalized()
        M = Matrix.Translation(c) @ bl.axis_mat(ax)
        def L(name, prof, m, dx=0, dy=0, dz=0, seg=40):
            ob = bl.lathe(name, prof, m, seg); ob.matrix_basis = M @ Matrix.Translation((dx, dy, dz)); out.append(ob)
        # main projector: housing ring, chrome bezel, lens
        L('Proj_Ring', [(.031, -.03), (.047, -.03), (.047, .012), (.043, .018), (.036, .012), (.031, .010)], 'BlackGloss')
        L('Proj_Bezel', [(.0365, .010), (.0395, .0145), (.0425, .0115)], 'Chrome')
        L('Proj_Lens', [(0, .024), (.012, .022), (.024, .015), (.032, .004), (.034, -.006), (0, -.02)], 'LampGlass')
        L('Proj_Core', [(0, .002), (.018, .001), (.026, -.006), (.030, -.02)], 'Reflector')
        L('Proj_Led', [(0, .0045), (.0075, .004), (.009, .002)], 'LedWhite')
        # the four-point signature: four light blades around the projector
        for ax_, ay in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            p = [(-.002, -.002), (.036, .003), (.039, .015), (.004, .013)]
            m = M @ Matrix.Translation((ax_ * .044, ay * .040, .008)) @ Matrix.Diagonal((ax_, ay, 1, 1))
            ob = bl.extrude('Point_Frame', [(x * 1.18 - .003, y * 1.5 - .004) for x, y in p], .010, 'BlackGloss', None, .001); ob.matrix_basis = m @ Matrix.Translation((0, 0, -.004)); out.append(ob)
            ob = bl.extrude('Point_LED', p, .010, 'LedWhite', None, .0008); ob.matrix_basis = m @ Matrix.Translation((0, 0, .008)); out.append(ob)
        # stepped reflector shelf below, high-beam module above
        for k in range(5 if hi else 3):
            y0 = -.070 - k * .013
            ob = bl.box('Shelf', (.13 - k * .010, .0075, .035), (0, 0, 0), 'Reflector', .002); ob.matrix_basis = M @ Matrix.Translation((0, y0, .012 + k * .010)); out.append(ob)
        L('Bowl_Ring', [(.074, -.03), (.082, -.012), (.086, -.012), (.080, -.034)], 'Reflector'); L('Bowl', [(.047, -.012), (.060, -.020), (.075, -.030)], 'Reflector')
        L('High_Ring', [(.016, -.02), (.026, -.02), (.026, .004), (.022, .008), (.017, .004)], 'BlackGloss', 0, .088, -.05)
        L('High_Core', [(0, .004), (.010, .002), (.017, -.008)], 'Reflector', 0, .088, -.05)
    for o in out:
        if o.matrix_basis.determinant() < 0: pass
    return out


def hood_vents(front, F, hi):
    out = []
    q = SHAPES['vent']
    f = F['vent']
    wall = front.copy().clip(f); n0 = len(wall.faces); m = wall.mesh(rim=(0, .075, 1))
    m = dict(m, f=[list(reversed(x)) for x in m['f'][n0:]], n=-m['n'], tag=[0] * (len(m['f']) - n0))
    out.append(bl.obj('Vent_Wall', joined(m, mirrored(m)), ['BlackPlastic']))
    # frame: L-shaped surround on the inboard and leading sides
    fr = front.copy().clip(f.grow(-.0005), -inside('top', rounded([(-.452, .185), (-.440, .366), (-.158, .412), (-.142, .272)], .012), umax=2.6))
    m = fr.mesh(offset=.001, rim=(.002, .03, 2)); out.append(bl.obj('Vent_Frame', joined(m, mirrored(m)), ['BlackPlastic']))
    ms = front.copy().clip(f.grow(.003)).mesh(offset=-.060); out.append(bl.obj('Vent_Backing', joined(ms, mirrored(ms)), ['Gap']))
    # hexagonal mesh
    out += hexmesh(front, inside('top', rounded([(-.505, .13), (-.472, .378), (-.158, .418), (-.142, .245)], .01), umax=2.6), -.048, .016 if hi else .026, 'top')
    # three turning vanes
    for s in (1, -1):
        for k in range(3):
            x = -.385 + k * .085; y = .205 + k * .022
            u, v, P, N = S.find('top', x, y, vmax=6, umax=2.4)
            P = Vector(P) * 1; 
            poly = [(-.050, -.030), (.030, -.026), (.046, .000), (.010, .006), (-.046, -.002)]
            a = bl.extrude('Vane', poly, .0045, 'BlackPlastic', None, .0015)
            M = Matrix.Translation((P.x, P.y * s, P.z - .022)) @ Matrix.Rotation(math.radians(-14 * s), 4, 'Z') @ Matrix.Rotation(math.radians(-13), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'X')
            a.matrix_basis = M; out.append(a)
    # hood crest
    u, v, P, N = S.find('top', -.80, 0, vmax=1, umax=1.8)
    N = Vector((N[0], 0, N[2])).normalized(); M = bl.frame(Vector((P[0], 0, P[2])) + N * .001, (0, 1, 0), Vector((-N.z, 0, N.x)) * -1)
    if (M.to_3x3() @ Vector((0, 0, 1))).dot(N) < 0: M = M @ Matrix.Rotation(math.pi, 4, 'Y')
    sh = smooth_closed([(-.024, .027, 'c'), (0, .030), (.024, .027, 'c'), (.024, 0), (.015, -.022), (0, -.033, 'c'), (-.015, -.022), (-.024, 0)], 6)
    out.append(bl.extrude('Crest', sh, .004, 'Gold', M, .001))
    for x, y, w, h, mt in ((-.0105, .011, .017, .017, 'Red'), (.0105, -.007, .017, .017, 'Red'), (.0105, .011, .017, .017, 'Gold'), (-.0105, -.007, .017, .017, 'Gold'), (0, .002, .017, .020, 'BlackGloss')):
        out.append(bl.box('Crest_Field', (w, h, .002), (0, 0, 0), mt, .0006)); out[-1].matrix_basis = M @ Matrix.Translation((x, y, .0025 if mt != 'BlackGloss' else .0032))
    return out


def hexmesh(front, field, offset, cell, view):
    """True hexagonal mesh draped under the surface: every cell is a real opening."""
    lo_x, hi_x, lo_y, hi_y = -.53, -.12, .10, .44
    r = cell / math.sqrt(3); V, FF = [], []; w = cell * .11
    cs = []
    nx = int((hi_x - lo_x) / (1.5 * r)) + 1; ny = int((hi_y - lo_y) / cell) + 1
    for i in range(nx):
        for j in range(ny): cs.append((lo_x + i * 1.5 * r, lo_y + (j + .5 * (i % 2)) * cell))
    C = np.array(cs)
    key = {}
    # map (x, y) -> surface via dense lookup
    from scipy.interpolate import LinearNDInterpolator
    uv = front.uv; P = S(uv[:, 0], uv[:, 1]); k = (P[:, 0] > lo_x - .1) & (P[:, 0] < hi_x + .1) & (uv[:, 1] < 6.5)
    Zf = LinearNDInterpolator(P[k][:, :2], P[k][:, 2])
    Q = np.column_stack([C, np.zeros(len(C))]); d = surf.sdf_poly(C, SHAPES['vent']); C = C[d < cell * .4]
    for c in C:
        b = len(V)
        for rr in (r, r - w):
            for a in range(6): V.append((c[0] + rr * math.cos(a * math.pi / 3), c[1] + rr * math.sin(a * math.pi / 3)))
        for a in range(6): FF.append([b + a, b + (a + 1) % 6, b + 6 + (a + 1) % 6, b + 6 + a])
    V = np.array(V); z = Zf(V); z = np.where(np.isnan(z), np.nanmean(z), z) + offset
    out = []
    for s in (1, -1):
        import bpy
        me = bpy.data.meshes.new('HexMesh'); me.from_pydata([(a, b * s, c) for (a, b), c in zip(V, z)], [], FF if s > 0 else [f[::-1] for f in FF]); me.materials.append(bl.mat('Mesh'))
        out.append(bl.link(bpy.data.objects.new('HexMesh', me)))
    return out


def edge_curve(z, n=40, x_to=-.36, push=0.0):
    """Plan curve of the front face at height z, from centre outwards (right half)."""
    pts = []
    for v in np.linspace(0, 11.2, n):
        us = np.linspace(0, 1.25, 120); P = S(us, us * 0 + v); i = np.abs(P[:, 2] - z).argmin()
        if P[i, 0] > x_to: break
        N = S.normal(us[i:i + 1], np.array([v]))[0]; N[2] = 0; N = N / np.linalg.norm(N)
        pts.append(P[i] + N * push)
    return pts


def sym(pts): return [Vector((p[0], -p[1], p[2])) for p in reversed(pts[1:])] + [Vector(p) for p in pts]


def front_aero(hi):
    out = []
    c = edge_curve(.20, 44, -.40)
    line = [np.array([p[0], p[1], .112]) for p in c]; line[0][1] = 0
    L = sym(line)
    # splitter: thin blade with raised leading lip, protrudes from the chin
    sec = [(-.045, .001), (-.040, .010), (-.028, .0055), (.06, .008), (.20, .010), (.20, 0), (-.030, -.004)]
    out.append(bl.sweep('Splitter', L, [(x, y) for x, y in sec], 'BlackPlastic', angle=30))
    out.append(bl.sweep('Splitter_Neck', [p + Vector((.012, 0, .035)) for p in L], [(-.004, -.03), (.004, -.03), (.004, .03), (-.004, .03)], 'BlackPlastic'))
    # mouth: core, slats, vertical vanes
    out.append(bl.box('Radiator', (.03, .96, .24), (-.86, 0, .275), 'Gap', 0))
    for i in range(9 if hi else 5):
        out.append(bl.box('Slat', (.012, .95, .0035), (-.905, 0, .185 + i * (.022 if hi else .04)), 'Mesh', .001, (0, .35, 0)))
    for y in (-.30, -.10, .10, .30):
        out.append(bl.extrude('Mouth_Vane', [(-1.018, .180), (-.88, .175), (-.88, .385), (-.985, .372), (-1.012, .30)], .006, 'BlackPlastic', Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .002))
    # floating wing elements inside the lower intake
    for s in (1, -1):
        out.append(bl.sweep('Front_Wing', [(-.985, .02 * s, .205), (-.975, .22 * s, .207), (-.945, .42 * s, .215)], [(-.05, 0), (-.02, .012), (.03, .008), (.055, 0), (.02, -.002), (-.02, -.004)], 'BlackPlastic', up=(0, 0, 1)))
    # tow cover + number-plate-free nose badge line
    return out


def side_fins():
    out = []
    for s in (1, -1):
        # outboard air-curtain fin ahead of the front wheel
        P = []
        for z in (.50, .40, .30, .20, .125):
            u, v, p, n = S.find('side', -.500 - (.50 - z) * .16, z, vmin=6, umax=2.2); P.append((p, n))
        path = [Vector((p[0], (p[1] + .020) * s, p[2])) for p, n in P]
        out.append(bl.sweep('Fin_Front', bl.spline(path, 4), [(-.004, -.045), (.004, -.045), (.004, .045), (-.004, .045)] if s > 0 else [(-.004, -.045), (.004, -.045), (.004, .045), (-.004, .045)], 'BlackPlastic', up=(1, 0, 0)))
        bl.bevel(out[-1], .002, 2)
    return out


def rear_wing(hi):
    out = []
    def foil(ch, th, cam, n=14):
        """Closed airfoil section, inverted for downforce."""
        up, lo = [], []
        for i in range(n + 1):
            t = (1 - math.cos(math.pi * i / n)) / 2
            y = 5 * th * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t**3 - .1036 * t**4); c = cam * 4 * t * (1 - t)
            up.append((t * ch, (y - c) * ch)); lo.append((t * ch, (-y - c) * ch))
        return up + lo[-2:0:-1]
    def plane(name, x, z, ch, th, cam, pitch, span, m, dz=lambda t: 0, dx=lambda t: 0):
        sec = foil(ch, th, cam); cp, sp = math.cos(pitch), math.sin(pitch); rings = []
        for i in range(25):
            t = -1 + 2 * i / 24; rings.append([Vector((x + dx(t) + a * cp - b * sp, t * span, z + dz(t) + a * sp + b * cp)) for a, b in sec])
        o = bl.loft(name, rings, m, lv=0, caps=True); bl.shade(o, 50); out.append(o)
    bow = lambda t: -.030 * t**4
    plane('Main_Plane', 3.045, 1.175, .30, .105, .055, .10, .905, 'PaintSecond', bow)
    plane('Flap', 3.325, 1.232, .150, .09, .06, .30, .905, 'Carbon', bow)
    # end plates
    ep = smooth_closed([(2.985, 1.150), (3.03, 1.215), (3.20, 1.278), (3.43, 1.318), (3.500, 1.312), (3.512, 1.27), (3.455, 1.165), (3.36, 1.092), (3.20, 1.075), (3.05, 1.098)], 10)
    for s in (1, -1):
        out.append(bl.extrude('End_Plate', ep, .010, 'Carbon', Matrix.Translation((0, .912 * s, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .003, seg=3))
        # swan neck: rises from the lid, wraps over and holds the main plane from above
        y = .345 * s
        neck = [(2.905, .930, 0), (3.000, .892, 0), (3.075, 1.12, .03), (3.105, 1.235, .02), (3.200, 1.262, .02), (3.30, 1.262, .01), (3.305, 1.290, .01), (3.17, 1.302, .03), (3.075, 1.285, .04), (3.025, 1.20, .05)]
        out.append(bl.extrude('Swan_Neck', rounded(neck, .02, 8), .017, 'CarbonMatte', Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .004, seg=3))
        rear = rounded([(3.052, .872), (3.078, .862), (3.112, 1.185), (3.088, 1.19)], .005)
        out.append(bl.extrude('Neck_Rear', rear, .014, 'CarbonMatte', Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .003))
        # DRS actuator pod, rod and clevis
        pod = smooth_closed([(3.10, 1.268), (3.12, 1.300), (3.22, 1.318), (3.33, 1.306), (3.345, 1.288), (3.25, 1.275)], 8)
        out.append(bl.extrude('DRS_Pod', pod, .046, 'BlackPlastic', Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .008, seg=3))
        out.append(bl.tube('DRS_Rod', [(3.30, y + .030 * s, 1.284), (3.40, y + .030 * s, 1.284)], .005, 'Steel', 10, 2))
        out.append(bl.box('DRS_Clevis', (.030, .020, .022), (3.405, y + .030 * s, 1.280), 'Aluminium', .003))
        out.append(bl.box('Foot', (.20, .050, .012), (2.985, y, .902), 'BlackPlastic', .004, (0, .345, 0)))
        for k in (0, 1): out.append(bl.cyl('EP_Bolt', .007, .004, (3.13 + k * .26, .9185 * s, 1.182 + k * .055), 'Steel', 'y', 12))
    # wing script under the main plane trailing edge
    return out


def surf_z(x, y):
    u, v, P, N = S.find('top', x, abs(y), vmax=8); return P[2], N


def engine_lid_parts(hi):
    out = []
    # ducktail: closed loft with a sharp upswept lip
    rings = []
    for i in range(41):
        t = -1 + 2 * i / 40; a = abs(t); y = .640 * t; e = (1 - a**6)
        xe = 3.392 - .150 * a**2.6; xs = 3.090 + .050 * a**2; h = .050 * e
        zz = lambda x: surf_z(x, y)[0]
        q = lambda k: xs + (xe - xs) * k
        rings.append([Vector(p) for p in ((xs, y, zz(xs) - .010), (xs + .004, y, zz(xs) + .0005), (q(.25), y, zz(q(.25)) + .003 * e + h * .06), (q(.5), y, zz(q(.5)) + .004 * e + h * .30), (q(.78), y, zz(q(.78)) + .006 * e + h * .86), (xe, y, zz(xe) + .006 * e + h * 1.62), (xe + .004, y, zz(xe) + .001 * e + h * 1.52), (xe - .012, y, zz(xe) - .004 + h * .55), (xe - .020, y, zz(xe) - .016))])
    o = bl.loft('Ducktail', rings, 'Paint', lv=0); bl.shade(o, 40); bl.mod(o, 'SUBSURF', levels=1, render_levels=1, boundary_smooth='PRESERVE_CORNERS'); out.append(o)
    # intake cover: recessed tray with fan grilles and ribs
    tray = Patch(S, .02).clip(inside('top', SHAPES['grille'], vmax=5).grow(.004)); m = tray.mesh(offset=-.030); out.append(bl.obj('Lid_Tray', joined(m, mirrored(m)), ['BlackPlastic']))
    w = Patch(S, .02).clip(inside('top', SHAPES['grille'], vmax=5)); n0 = len(w.faces); m = w.mesh(rim=(0, .034, 1)); m = dict(m, f=[list(reversed(x)) for x in m['f'][n0:]], n=-m['n'], tag=[0] * (len(m['f']) - n0)); out.append(bl.obj('Lid_Wall', joined(m, mirrored(m)), ['BlackPlastic']))
    for s in (1, -1):
        for y in (.075, .125, .175, .225, .275):
            pts = [Vector((x, y * s, surf_z(x, y)[0] - .010)) for x in np.linspace(2.735, 3.045, 8)]
            out.append(bl.sweep('Lid_Rib', pts, [(-.003, -.020), (.003, -.020), (.002, .010), (-.002, .010)], 'BlackPlastic'))
        g = [Vector((x, y * s, surf_z(x, y)[0] - .024)) for x in (2.77, 2.87) for y in (.06, .24)]
        out.append(bl.cage('Lid_Mesh', [g[0], g[1], g[3], g[2]], [[0, 1, 2, 3]] if s > 0 else [[3, 2, 1, 0]], 'Mesh', 0))
        # twin red ram-air covers in the middle
        pts = [Vector((x, .026 * s, surf_z(x, .02)[0] - .006)) for x in np.linspace(2.75, 3.04, 8)]
        out.append(bl.sweep('Lid_Center', pts, [(-.019, -.018), (.019, -.018), (.016, .008), (-.016, .008)], 'Red'))
        bl.bevel(out[-1], .003, 2)
    out += badge('GT3 RS', .034, .655, 'BlackGloss', shear=.25, spread=.0)
    return out


def badge(s, size, z, m, shear=0.0, spread=0.0):
    """Letters wrapped on the tail surface at height z."""
    out = []; n = len(s)
    font = FONT
    for i, ch in enumerate(s):
        if ch == ' ': continue
        y = (i - (n - 1) / 2) * (spread or size * .78)
        u, v, P, N = S.find('front', abs(y), z, vmax=6, umin=3.9)
        N = Vector((N[0], N[1] * (1 if y >= 0 else -1), N[2])); P = Vector((P[0], y, P[2]))
        x = Vector((0, 0, 1)).cross(N).normalized(); up = N.cross(x)
        M = Matrix((x, up, N)).transposed().to_4x4(); M.translation = P + N * (-.0125 if spread else .0005)
        out.append(bl.text('Badge', ch, size, .006 if spread else .0025, m, M, font, shear=shear))
    return out


FONT = '/mnt/skills/examples/canvas-design/canvas-fonts/Outfit-Bold.ttf'


def diffuser(hi):
    out = []
    # floor ramp
    V = [(2.86, 0, .150), (2.86, .55, .150), (3.10, .55, .170), (3.10, 0, .170), (3.44, .55, .285), (3.46, 0, .285)]
    V += [(x, -y, z) for x, y, z in V]
    out.append(bl.cage('Diffuser_Ramp', V, [[0, 1, 2, 3], [3, 2, 4, 5], [7, 6, 9, 8], [8, 9, 11, 10]], 'BlackPlastic', 0))
    # lower lip: wide wing-like ledge around the tail
    pts = []
    for v in np.linspace(0, 9.5, 26):
        us = np.linspace(3.9, S.umax, 160); P = S(us, us * 0 + v); i = np.abs(P[:, 2] - .215).argmin(); N = S.normal(us[i:i + 1], np.array([v]))[0]; N[2] = 0; pts.append(P[i] + N / np.linalg.norm(N) * .002)
    pts[0][1] = 0
    out.append(bl.sweep('Rear_Lip', sym([p for p in pts]), [(.036, .004), (.034, .012), (.012, .030), (-.02, .034), (-.03, -.020), (.006, -.012), (.022, -.004)], 'BlackPlastic', angle=30))
    # exhaust surround + strakes
    for y in (-.50, -.40, -.30, -.205, .205, .30, .40, .50):
        out.append(bl.extrude('Strake', rounded([(3.00, .165), (3.06, .112), (3.36, .108), (3.468, .150), (3.462, .235), (3.38, .26)], .014), .008, 'BlackPlastic', Matrix.Translation((0, y, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .002))
    # plate recess with EU-format plate
    u, v, P, N = S.find('front', .0, .415, vmax=1, umin=3.9)
    M = Matrix.Translation((P[0] + .012, 0, .415)) @ Matrix.Rotation(math.radians(90), 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X')
    pl = bl.extrude('Plate', rounded([(-.26, -.055), (.26, -.055), (.26, .055), (-.26, .055)], .008), .006, 'White', M, .001); out.append(pl)
    out.append(bl.extrude('Plate_Frame', rounded([(-.268, -.063), (.268, -.063), (.268, .063), (-.268, .063)], .010), .005, 'BlackPlastic', M @ Matrix.Translation((0, 0, -.003)), .001))
    out.append(bl.text('Plate_Text', 'VELOCE', .070, .0006, 'BlackPlastic', M @ Matrix.Translation((.02, 0, .0034)), FONT, spacing=1.1))
    return out


def tips(hi):
    out = []
    for s in (1, -1):
        M = Matrix.Translation((3.44, .0625 * s, .262)) @ bl.axis_mat((1, 0, .02))
        t = bl.lathe('Tip', [(.049, -.22), (.051, .082), (.053, .091), (.0565, .089), (.058, .076), (.058, -.20)], 'Chrome', 64, closed=True); t.matrix_basis = M; out.append(t)
        t = bl.lathe('Tip_Core', [(0, -.02), (.047, -.02)], 'Gap', 32); t.matrix_basis = M; out.append(t)
    return out


def skirts():
    out = []
    for s in (1, -1):
        pts = []
        for x in np.linspace(.50, 2.07, 24):
            u, v, P, N = S.find('side', x, .185, vmin=8, umin=2, umax=5.0); pts.append(Vector((x, (P[1]) * s, .150)))
        sec = [(-.045, .042), (.004, .040), (.022, .018), (.050, .004), (.050, -.006), (-.03, -.016)]
        sec = sec if s < 0 else [(-a, b) for a, b in sec]
        out.append(bl.sweep('Skirt', pts, sec, 'BlackPlastic', angle=30)); bl.bevel(out[-1], .002, 2)
    return out


def handle(s):
    u, v, P, N = S.find('side', 1.61, .716, vmin=6); P = Vector((P[0], P[1] * s, P[2])); n = Vector((0, s, .10)).normalized()
    secs = []
    for i in range(9):
        t = i / 8; x = (t - .5) * .232; h = .0165 * (1 - abs(2 * t - 1)**3.2) + .003; o = .024 * (1 - abs(2 * t - 1)**2.6)
        c = P + Vector((x, 0, .012 * t - .006)) + n * (o + S_off(P.x + x, s, P.y) )
        secs.append([c + Vector((0, 0, h * math.sin(a))) + n * (.0085 * math.cos(a)) for a in (2 * math.pi * k / 10 for k in range(10))])
    out = [bl.loft('Handle', secs, 'Paint', lv=1)]
    rec = []
    pocket = Patch(S, .008).clip(inside('side', ellipse(1.62, .713, .088, .024), vmin=6)); m = pocket.mesh(offset=.0004); m['v'] = m['v'].copy()
    d = np.clip(-surf.sdf_poly(m['v'][:, [0, 2]], ellipse(1.62, .713, .088, .024)) / .02, 0, 1); m['v'][:, 1] -= .012 * d
    if s < 0: m = mirrored(m)
    out.append(bl.obj('Handle_Pocket', m, ['BlackGloss'], custom=False)); return out


def S_off(x, s, y0):
    u, v, P, N = S.find('side', x, .716, vmin=6); return (P[1] - abs(y0))


def handles_fixed(): return []


def mirror(s, hi):
    """Two-tone mirror: aerodynamic shell, black foot, glass, indicator."""
    out = []
    c = Vector((.875, .945 * s, .915))
    # shell cross-sections from inboard to outboard
    data = [(-.105, .060, .034, .012), (-.085, .085, .050, .006), (-.03, .098, .062, 0), (.035, .100, .064, 0), (.085, .092, .056, .004), (.112, .068, .038, .010), (.120, .036, .018, .016)]
    secs = []
    for dy, lx, hz, dx in data:
        ring = []
        for k in range(12):
            a = 2 * math.pi * k / 12; ca, sa = math.cos(a), math.sin(a)
            x = (lx * 1.02 if ca < 0 else lx * .50) * ca; ring.append(c + Vector((x + dx, dy * s, hz * sa * (1 if sa > 0 else .92))))
        secs.append(ring)
    sh = bl.loft('Mirror_Shell', secs, ['PaintSecond', 'BlackGloss'], lv=2); out.append(sh)
    for f in sh.data.polygons:
        if sum(sh.data.vertices[i].co.z for i in f.vertices) / len(f.vertices) < c.z - .018: f.material_index = 1
    g = [Vector((0, 0, 0))]
    out.append(bl.extrude('Mirror_Glass', ellipse(0, 0, .096, .050, 0, 40, 3.2), .004, 'Chrome', Matrix.Translation(c + Vector((.053, .008 * s, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z'), .001))
    out.append(bl.extrude('Mirror_Rim', ellipse(0, 0, .102, .056, 0, 40, 3.0), .006, 'BlackPlastic', Matrix.Translation(c + Vector((.049, .008 * s, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z'), .002))
    out.append(bl.sweep('Mirror_Foot', bl.spline([(.835, .74 * s, .872), (.845, .80 * s, .868), (.862, .865 * s, .876), (.872, .895 * s, .892)], 5), bl.circ(.030, 14, .011), 'BlackPlastic', up=(0, 0, 1), scale=lambda t: (1.25 - .35 * t, 1.0 + .3 * t)))
    out.append(bl.sweep('Indicator', bl.spline([(.795, (.945 - .02) * s, .905), (.80, (.945 + .06) * s, .905), (.835, (.945 + .108) * s, .905)], 5), [(-.0025, -.003), (.0025, -.003), (.0025, .003), (-.0025, .003)], 'LedAmber'))
    return out


def wipers():
    out = []
    for y0, y1, yy in ((-.42, .10, -.18), (.02, .50, .28)):
        p = []
        for t in np.linspace(0, 1, 8):
            y = y0 + (y1 - y0) * t; xe = np.interp(abs(y), [0, .16, .32, .47, .57], [.415, .427, .465, .545, .62]) + .012 + .03 * t
            z, N = surf_z(xe, y); p.append(Vector((xe, y, z + .010)))
        out.append(bl.sweep('Wiper_Blade', p, [(-.004, -.008), (.004, -.008), (.003, .006), (-.003, .006)], 'BlackPlastic'))
        out.append(bl.sweep('Wiper_Arm', bl.spline([(.375, yy - .10, .865), p[2] + Vector((-.01, 0, .012)), p[4] + Vector((0, 0, .012))], 6), [(-.007, -.003), (.007, -.003), (.005, .003), (-.005, .003)], 'BlackPlastic', scale=lambda t: 1.2 - .6 * t))
        out.append(bl.cyl('Wiper_Pivot', .013, .020, (.375, yy - .10, .862), 'BlackPlastic', 'z', 20, bev=.003))
    return out


def liners(hi):
    out = []; rear = []
    for cx, cz, r in (AF, AR):
        for s in (1, -1):
            sec = []
            n = 28; y0, y1 = .50 * s, (.880 if cx < 1 else .915) * s; V, Fc = [], []
            for i in range(n + 1):
                a = math.radians(-22) + math.radians(224) * i / n; R = r + .010
                x, z = cx + R * math.cos(a), cz + R * math.sin(a); V += [(x, y0, z), (x, y1, z)]
                if i: k = 2 * i; Fc.append([k - 2, k - 1, k + 1, k])
            k = len(V); V.append((cx, y0, cz)); Fc += [[2 * i, 2 * i + 2, k] for i in range(n)]
            import bpy
            me = bpy.data.meshes.new('Liner'); me.from_pydata(V, [], Fc); me.materials.append(bl.mat('Underbody')); o = bl.link(bpy.data.objects.new('Liner', me)); bl.shade(o); (out if cx < 1 else rear).append(o)
    return out, rear


def decals(base, hi):
    """Side stripe with GT3 RS lettering, trimmed out of the door/sill surface."""
    out = []
    from scipy.interpolate import LinearNDInterpolator
    st = inside('side', rounded([(.592, .375), (2.030, .405), (2.030, .312), (.612, .290)], .003), vmin=7)
    st = st & -Field(lambda P, u, v: np.abs(surf.sdf_poly(P[:, [0, 2]], SHAPES['door'])) - .004)
    door = inside('side', SHAPES['door'], vmin=5.2)
    for f, right, left in ((st & door, 'Door_Right', 'Door_Left'), (st & -door, 'Body', 'Body')):
        m = base.copy().clip(f).mesh(offset=.0006); w = mirrored(m); a, b = (m, w) if m['v'][:, 1].mean() > 0 else (w, m)
        out += [(right, bl.obj('Stripe', a, ['BlackGloss'])), (left, bl.obj('Stripe', b, ['BlackGloss']))]
    uv = base.uv; P = S(uv[:, 0], uv[:, 1]); k = (P[:, 2] < .55) & (P[:, 2] > .15) & (P[:, 0] > .3) & (P[:, 0] < 2.3) & (uv[:, 1] > 7)
    Y = LinearNDInterpolator(P[k][:, [0, 2]], P[k][:, 1])
    for s in (1, -1):
        M = Matrix.Translation((1.32, 0, .352)) @ Matrix.Rotation(math.radians(-1.2), 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        if s > 0: M = Matrix.Translation((1.32, 0, .352)) @ Matrix.Rotation(math.radians(-1.2), 4, 'Y') @ Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
        for sc, mt, off in ((1, 'BlackGloss', .0016), (1, 'Paint', .0034)):
            t = bl.text('GT3RS', 'GT3 RS', .205, 0, mt, Matrix(), FONT, shear=.38, spacing=.98, bev=.0)
            import bmesh
            bm = bmesh.new(); bm.from_mesh(t.data)
            if mt == 'BlackGloss':
                bmesh.ops.inset_region(bm, faces=bm.faces, thickness=-.009, use_even_offset=True)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            for _ in range(3):
                bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .022], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
            for v in bm.verts:
                w = M @ Vector((v.co.x * 1.42, v.co.y * .80, 0)); y = float(Y(w.x, w.z)); v.co = Vector((w.x, s * (y + off), w.z))
            bm.normal_update(); fl = sum(f.normal.y for f in bm.faces) * s
            if fl < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.to_mesh(t.data); bm.free(); t.matrix_basis = Matrix(); bl.shade(t, 80); out.append(('Door_Right' if s > 0 else 'Door_Left', t))
    return out


# ==================================================================== mechanicals and cabin
from lib import mech, cabin, wheels


def internals(P, hi=True):
    put = lambda k, *o: P.setdefault(k, []).extend(o)
    put('Engine', *mech.flat_six((2.835, 0, .395), hi))
    put('Transmission', *mech.gearbox((2.575, 0, .385), .56, .165, .10, -1, hi))
    for s in (1, -1): put('Transmission', *mech.shaft((2.435, s * .165, .365), (WB, s * .60, .367)))
    for s in (1, -1):
        put('Suspension', *mech.corner(0, s, .350, FRONT['track'], True, .74, .34)); put('Suspension', *mech.corner(WB, s, .367, REAR['track'], False, .80, .33))
        put('Suspension', *mech.link((.11, s * .36, .30), (.075, s * .67, .295), .010, 'Steel'))
    put('Suspension', *mech.subframe(0, 0, .235, .34, .36), *mech.subframe(WB, 0, .245, .335, .42), *mech.antiroll(-.02, .30, .60, -.20), *mech.antiroll(WB + .02, .30, .58, .26), *mech.steering_rack(.12, .30, .32))
    # exhaust: 3-1 headers per bank, cats, central silencer
    E = 'ExhaustHot'
    for s in (1, -1):
        for k, x in enumerate((-.155, -.035, .085)):
            X = 2.835 + x + .018 * s; c = (3.02, .335 * s, .215)
            put('Exhaust', bl.tube('Header', [(X, .255 * s, .315), (X + .01, .285 * s, .255), (X + .06, .325 * s, .222), (c[0] - .02, c[1] + (k - 1) * .012, c[2] + (k % 2) * .014)], .021, E, 16, 7), bl.box('Header_Flange', (.075, .060, .010), (X, .255 * s, .318), 'Steel', .004))
        put('Exhaust', bl.tube('Collector', [(2.99, .335 * s, .218), (3.07, .335 * s, .222), (3.13, .33 * s, .235)], .036, E, 20, 5), bl.sweep('Catalyst', [Vector((3.10 + .035 * i, (.33 - .012 * i) * s, .232 + .004 * i)) for i in range(7)], bl.circ(.055, 28), 'Titanium', scale=lambda t: .66 + .34 * min(1, math.sin(math.pi * t) * 2)))
        put('Exhaust', bl.tube('Link_Pipe', [(3.31, .26 * s, .255), (3.35, .235 * s, .262), (3.34, .19 * s, .266)], .030, 'Titanium', 18, 5), bl.tube('Tail_Pipe', [(3.32, .055 * s, .262), (3.38, .058 * s, .262), (3.44, .060 * s, .262)], .036, 'Titanium', 20, 4))
        put('Exhaust', bl.cyl('Clamp', .040, .018, (3.375, .0585 * s, .262), 'Steel', 'x', 28, bev=.002), bl.cyl('Lambda', .008, .045, (3.06, .335 * s, .275), 'Steel', 'z', 10))
    put('Exhaust', bl.sweep('Silencer', [Vector((3.285, y, .266)) for y in (-.225, -.215, -.19, 0, .19, .215, .225)], bl.circ(.066, 32, .052), 'Titanium', scale=lambda t: .7 if t in (0, 1) else .95 if t < .2 or t > .8 else 1))
    for y in (-.13, 0, .13): put('Exhaust', bl.sweep('Silencer_Seam', [Vector((3.285, y - .004, .266)), Vector((3.285, y + .004, .266))], bl.circ(.068, 32, .054), 'Steel'))
    chassis(P, put, hi); interior(P, put, hi)


def chassis(P, put, hi):
    # monocoque floor tub with tunnel, sills, front and rear bulkheads
    h = lambda t, zf, ys, zs: [(0, t), (.075, t), (.115, zf + .02), (.16, zf), (ys * .80, zf), (ys * .88, zf + .015), (ys * .93, zs), (ys, zs), (ys, .150)]
    st = [(.40, h(.42, .30, .60, .42)), (.52, h(.40, .20, .66, .40)), (.70, h(.36, .165, .735, .36)), (1.10, h(.33, .160, .745, .355)), (1.55, h(.33, .160, .745, .355)), (1.80, h(.36, .20, .74, .40)), (1.95, h(.44, .38, .70, .46))]
    put('Chassis', mech.loft_tub('Monocoque', st, 'Aluminium', .008))
    for x, w, z0, z1 in ((.39, .60, .28, .80), (1.98, .60, .34, .86)):
        put('Chassis', bl.extrude('Bulkhead', rounded([(-w, z0), (w, z0), (w * .96, z1 - .06), (w * .8, z1), (-w * .8, z1), (-w * .96, z1 - .06)], .03), .010, 'Aluminium', mech.Tr(x, 0, 0) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), .003))
        for y in np.linspace(-w * .75, w * .75, 6): put('Chassis', bl.box('Bulkhead_Rib', (.012, .014, (z1 - z0) * .8), (x + .008, float(y), (z0 + z1) / 2), 'Aluminium', .003))
    for s in (1, -1):
        for a, b in (((-.62, .43, .36), (.42, .43, .40)), ((1.92, .40, .42), (3.10, .42, .44))): put('Chassis', bl.sweep('Longeron', bl.spline([a, tuple((np.array(a) + b) / 2 + np.array([0, 0, .03])), b], 6), rounded([(-.028, -.045), (.028, -.045), (.028, .045), (-.028, .045)], .008, 4), 'Aluminium'))
        for x, zt, y in ((0, .74, .425), (WB, .80, .415)): put('Chassis', bl.loft('Shock_Tower', [[Vector((x + dx * k, y * s + dy * k * .7, z)) for dx, dy in ((-.13, -.10), (.13, -.10), (.13, .10), (-.13, .10))] for z, k in ((.42, 1.1), (zt - .06, .72), (zt + .015, .60))], 'Aluminium', 0)); bl.bevel(P['Chassis'][-1], .012, 3, 25)
        put('Chassis', bl.sweep('Tower_Brace', bl.spline([(.0, .42 * s, .76), (.20, .40 * s, .80), (.39, .34 * s, .80)], 5), bl.circ(.014, 14), 'BlackGloss'), bl.box('Sill_Beam', (1.32, .06, .12), (1.18, .775 * s, .225), 'Aluminium', .012))
        put('Chassis', bl.loft('Crash_Box', [[Vector((x, .43 * s + a, .33 + b)) for a, b in ((-w, -w), (w, -w), (w, w), (-w, w))] for x, w in ((-.62, .042), (-.70, .040), (-.82, .036))], 'Aluminium', 0))
    put('Chassis', bl.sweep('Bumper_Beam', bl.spline([(-.80, -.56, .34), (-.875, -.3, .34), (-.89, 0, .34), (-.875, .3, .34), (-.80, .56, .34)], 6), rounded([(-.018, -.04), (.018, -.04), (.018, .04), (-.018, .04)], .006, 4), 'Aluminium'), bl.sweep('Rear_Beam', bl.spline([(3.20, -.60, .47), (3.36, -.3, .47), (3.38, 0, .47), (3.36, .3, .47), (3.20, .60, .47)], 6), rounded([(-.016, -.035), (.016, -.035), (.016, .035), (-.016, .035)], .006, 4), 'Aluminium'))
    # large central radiator in the nose, ducted to the hood outlets
    M = mech.Tr(-.60, 0, .40) @ mech.Ry(math.radians(-38))
    o = bl.box('Radiator_Core', (.040, .74, .34), (0, 0, 0), 'Mesh', .002); o.matrix_basis = M; put('Chassis', o)
    for i in range(28 if hi else 12): o = bl.box('Radiator_Fin', (.044, .72, .0025), (0, 0, 0), 'Aluminium', 0); o.matrix_basis = M @ mech.Tr(0, 0, -.16 + i * (.32 / (28 if hi else 12))); put('Chassis', o)
    for s in (1, -1): o = bl.box('Radiator_Tank', (.055, .045, .36), (0, 0, 0), 'BlackPlastic', .008); o.matrix_basis = M @ mech.Tr(0, s * .39, 0); put('Chassis', o); put('Chassis', bl.tube('Coolant_Line', [(-.52, s * .36, .30), (-.2, s * .30, .20), (.6, s * .10, .145), (1.8, s * .10, .150), (2.55, s * .12, .22)], .015, 'Aluminium', 12, 8))
    put('Chassis', bl.loft('Fuel_Tank', [[Vector((x, y * w, z)) for y, z in ((-1, .26), (-.95, .62 * k), (-.5, .68 * k), (.5, .68 * k), (.95, .62 * k), (1, .26), (.6, .22), (-.6, .22))] for x, w, k in ((.18, .22, .85), (.20, .25, 1), (.34, .27, 1.02), (.36, .24, .95))], 'BlackPlastic', 0)); bl.bevel(P['Chassis'][-1], .012, 3, 25)
    put('Chassis', bl.extrude('Under_Tray', rounded([(-.95, -.55), (-.35, -.60), (.35, -.62), (.55, -.80), (2.0, -.80), (2.1, -.55), (2.9, -.55), (2.9, .55), (2.1, .55), (2.0, .80), (.55, .80), (.35, .62), (-.35, .60), (-.95, .55)], .05), .006, 'Underbody', mech.Tr(0, 0, .135), .002))


def interior(P, put, hi):
    D = -.365
    put('Interior', *cabin.dashboard(.70, .835, .66, D, hi), *cabin.pedals(.60, D, .19), *cabin.roll_cage(1.90, .575, .42, 1.150, 2.42))
    for y in (D, -D): put('Interior', *cabin.seat(1.30, y, .175, hi=hi))
    put('Interior', bl.box('Carpet', (1.10, 1.36, .010), (1.12, 0, .186), 'Alcantara', .004), bl.box('Tunnel', (1.25, .23, .22), (1.20, 0, .27), 'Alcantara', .03, seg=3))
    put('Interior', bl.cage('Rear_Shelf', [(1.80, -.60, .42), (1.80, .60, .42), (1.95, .60, .62), (1.95, -.60, .62), (2.30, .52, .72), (2.30, -.52, .72), (2.62, .36, .86), (2.62, -.36, .86)], [[0, 1, 2, 3], [3, 2, 4, 5], [5, 4, 6, 7]], 'Alcantara', 2, .01))
    w, M = cabin.steering_wheel((.945, D, .765), hi=hi, emblem='Gold'); put('Steering_Wheel', *w)
    for s, n in ((1, 'Right'), (-1, 'Left')): put('Door_' + n, *cabin.door_card(s, S, None, .60, .72, 1.62, hi))
    put('Interior', bl.box('Room_Mirror', (.018, .20, .052), (1.02, 0, 1.105), 'BlackPlastic', .010, seg=3), bl.box('Room_Mirror_Glass', (.002, .188, .042), (1.030, 0, 1.105), 'Chrome', .0))


def lining(P, base):
    """Headliner and pillar trims: inner copy of the greenhouse."""
    q = SHAPES; f = [-inside('top', q['wind'], vmax=6.5).grow(.004), -inside('top', q['rear'], vmax=4.6).grow(.004), -inside('side', q['dlo'], vmin=3.0, vmax=7).grow(.004), Field(lambda P_, u, v: .90 - P_[:, 2]), Field(lambda P_, u, v: np.abs(P_[:, 0] - 1.72) - 1.02)]
    m = base.copy().clip(*f).mesh(offset=-.034); m = dict(m, f=[x[::-1] for x in m['f']], n=-m['n']); P.setdefault('Body', []).append(bl.obj('Headliner', joined(m, mirrored(m)), ['Alcantara']))
    w = np.array(q['wind']); w = w[w[:, 1] > .42]; w = w[np.argsort(w[:, 0])]; pts = []
    for x in np.linspace(w[0, 0] + .03, w[-1, 0], 9):  # A-pillar covers follow the windscreen edge
        y = float(np.interp(x, w[:, 0], w[:, 1])) + .018
        try: z, N = surf_z(x, y); pts.append(Vector((x, y, z)) - Vector(N) * .030)
        except Exception: pass
    for s in (1, -1): P['Body'].append(bl.sweep('A_Pillar_Trim', bl.spline([Vector((p.x, p.y * s, p.z)) for p in pts], 3), bl.circ(.030, 14, .019), 'Alcantara', up=(0, 0, 1)))


PIVOT = dict(Hood=(.30, 0, .83), Door_Left=(.575, -.86, .55), Door_Right=(.575, .86, .55), Trunk=(2.68, 0, 1.0), RearWing=(3.0, 0, .92), Engine=(2.835, 0, .395), Transmission=(2.30, 0, .37), Steering_Wheel=(.945, -.365, .765))


def car(step=.012, hi=True, wheel='y5'):
    P = build(step, hi); internals(P, hi); lining(P, Patch(S, max(step, .02)))
    objs = {k: bl.join(k, v, PIVOT.get(k, (WB / 2, 0, .4) if k not in PIVOT else None)) for k, v in P.items()}
    for d, front, ax in ((FRONT, True, 'F'), (REAR, False, 'R')):
        ty = wheels.tyre(d['R'], d['rw'], d['W'], hi); ri = wheels.rim(wheel, d['rw'], d['W'] - .022, face=.055 if front else .075); di, ca = wheels.brake(.204 if front else .190, -.05, 0 if front else math.pi, front, hi)
        for s, sn in ((1, 'R'), (-1, 'L')):
            R = Matrix.Rotation(-math.pi / 2, 4, 'X') if s > 0 else Matrix.Rotation(math.pi / 2, 4, 'X')
            M = Matrix.Translation((d['x'], d['track'] * s, d['z'])) @ R
            for o, n in ((ty, 'Tyre_'), (ri, 'Rim_'), (di, 'Disc_'), (ca, 'Caliper_')):
                q = bl.dup(o, n + ax + sn, M); bl.apply(q); bl.pivot(q, (d['x'], d['track'] * s, d['z'])); objs[q.name] = q
        import bpy
        for o in (ty, ri, di, ca): bpy.data.objects.remove(o)
    return objs

WHEELS = ['y5', 'mesh', 'blade10']
