"""Automotive photo studio: gradient softboxes, rim light, negative fill, polished floor, AgX."""
import bpy, math
from mathutils import Vector
from . import bl


def _nodes(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return nt, nt.nodes.new, nt.links.new


def softbox(name, loc, target, sx, sy, power, col=(1, 1, 1), edge=.32, roll=0., camera=False):
    """Emissive panel whose brightness falls off to its edges, so highlights on paint fade instead of ending in a hard line."""
    me = bpy.data.meshes.new(name); me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [[0, 1, 2, 3]]); me.uv_layers.new().data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new(name); nt, N, L = _nodes(m); tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sep.inputs[0]); f = []
    for ax, e in ((0, edge * min(1, sy / sx)), (1, edge * min(1, sx / sy))):
        a = N('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = .5; L(sep.outputs[ax], a.inputs[0]); r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; r.inputs[2].default_value = max(.02, e); L(a.outputs[0], r.inputs[0]); f.append(r.outputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(f[0], mu.inputs[0]); L(f[1], mu.inputs[1]); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); ge = N('ShaderNodeNewGeometry'); front = N('ShaderNodeMath'); front.operation = 'MULTIPLY'; front.inputs[1].default_value = power; L(ge.outputs['Backfacing'], front.inputs[0])
    s = N('ShaderNodeMath'); s.operation = 'MULTIPLY'; L(mu.outputs[0], s.inputs[0]); L(front.outputs[0], s.inputs[1]); L(s.outputs[0], em.inputs[1]); out = N('ShaderNodeOutputMaterial'); L(em.outputs[0], out.inputs[0]); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bl.coll('Studio').objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if roll: o.rotation_euler.rotate_axis('Z', roll)
    o.visible_camera = camera; o.visible_shadow = False; return o


def flag(name, loc, target, sx, sy):
    """Black card: negative fill that carves the body side."""
    o = softbox(name, loc, target, sx, sy, 0); return o


LOOK = {  # world, floor, overhead, side strips, rim, front fill
    'dark': dict(world=.035, floor=(.022, .023, .026), rough=.16, top=9, side=7, rim=11, fill=2.2),
    'grey': dict(world=.22, floor=(.16, .165, .175), rough=.22, top=8, side=6, rim=8, fill=2.4),
}


def build(look='dark', cx=1.3, catcher=False):
    K = LOOK[look]; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 10; cy.transparent_max_bounces = 24; cy.glossy_bounces = 6; cy.transmission_bounces = 8; cy.diffuse_bounces = 3
    cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 6; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs[1].default_value = -.2; mr.inputs[2].default_value = 1; mr.inputs[3].default_value = K['world'] * .55; mr.inputs[4].default_value = K['world'] * 1.6; nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1]); bg.inputs[0].default_value = (.93, .96, 1, 1)
    softbox('Overhead', (cx, 0, 3.6), (cx, 0, 0), 7.4, 1.9, K['top'], edge=.34)
    for s in (1, -1):
        softbox(f'Side_{s}', (cx - .2, 5.4 * s, 2.35), (cx, 0, .55), 8.6, .95, K['side'] * (1 if s < 0 else .8), edge=.36); softbox(f'Low_{s}', (cx, 6.2 * s, .34), (cx, 0, .4), 9.5, .16, K['side'] * .9, edge=.3)
    softbox('Nose_Vertical', (-5.6, -2.3, 1.5), (-.4, 0, .5), .55, 2.6, K['fill'] * 2.6, (1, .985, .96)); softbox('Nose_Wide', (-7, 1.6, 2.3), (0, 0, .5), 3.6, 1.5, K['fill'], (1, .985, .96))
    softbox('Rim_Rear', (7.6, 1.6, 2.5), (2.3, 0, .8), 4.2, .9, K['rim'], (.93, .96, 1)); softbox('Tail_Vertical', (7.2, -2.6, 1.4), (3, 0, .6), .6, 2.4, K['fill'] * 2.4, (.95, .97, 1))
    for s in (1, -1): flag(f'Flag_{s}', (cx, 4.4 * s, 1.18), (cx, 0, .6), 9, .42)
    me = bpy.data.meshes.new('Floor'); me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [[0, 1, 2, 3]]); m = bpy.data.materials.new('Floor'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*K['floor'], 1); b.inputs['Specular IOR Level'].default_value = .42
    no = m.node_tree.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 26; no.inputs['Detail'].default_value = 5; rr = m.node_tree.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = K['rough'] * .75; rr.inputs[4].default_value = K['rough'] * 1.35; m.node_tree.links.new(no.outputs[0], rr.inputs[0]); m.node_tree.links.new(rr.outputs[0], b.inputs['Roughness'])
    nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; ge = N('ShaderNodeNewGeometry'); ds = N('ShaderNodeVectorMath'); ds.operation = 'DISTANCE'; ds.inputs[1].default_value = (cx, 0, 0); L(ge.outputs['Position'], ds.inputs[0]); fa = N('ShaderNodeMapRange'); fa.interpolation_type = 'SMOOTHERSTEP'; fa.inputs[1].default_value = 3.4; fa.inputs[2].default_value = 9; L(ds.outputs['Value'], fa.inputs[0])  # the floor dissolves into the backdrop: no horizon line
    mx = N('ShaderNodeMixShader'); tr = N('ShaderNodeBsdfTransparent'); L(fa.outputs[0], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
    me.materials.append(m); f = bpy.data.objects.new('Floor', me); bl.coll('Studio').objects.link(f); f.is_shadow_catcher = catcher; return f


def zebra(objs):
    """Surface check: mirror material reflecting hard parallel stripes."""
    sc = bpy.context.scene; nt = sc.world.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND'); [nt.links.remove(l) for l in list(bg.inputs[1].links)]; bg.inputs[1].default_value = 1; tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 5.5; wv.wave_profile = 'SIN'; cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .46; cr.color_ramp.elements[1].position = .54
    nt.links.new(tc.outputs['Generated'], wv.inputs[0]); nt.links.new(wv.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0])
    for o in bl.coll('Studio').objects: o.hide_render = True
    m = bpy.data.materials.new('Zebra'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = .02; b.inputs['Base Color'].default_value = (.9, .9, .9, 1)
    for o in objs:
        for i, x in enumerate(o.data.materials):
            if x.name.split('.')[0] in ('Paint', 'PaintSecond', 'Glass', 'LampGlass'): o.data.materials[i] = m


def lamps_off():
    """Showroom state: bulbs become unlit reflectors, as in a studio photograph."""
    for m in bpy.data.materials:
        k = m.name.split('.')[0]
        if k in ('LedWhite', 'LedRed'):
            b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if b: b.inputs['Emission Strength'].default_value = .02 if k == 'LedWhite' else .25; b.inputs['Metallic'].default_value = .95 if k == 'LedWhite' else 0; b.inputs['Roughness'].default_value = .12


VIEWS = {  # position, target, focal length (full-frame mm)
    '01_front': ((-8.6, 0, .72), (0, 0, .60), 85), '02_rear': ((11.2, 0, .85), (3, 0, .62), 85), '03_side': ((1.32, -13.5, .78), (1.32, 0, .60), 85), '04_top': ((1.32, -.01, 12), (1.32, 0, 0), 78),
    '05_front34': ((-5.6, -4.9, .92), (.98, 0, .56), 62), '06_rear34': ((8.4, -4.9, 1.05), (1.75, 0, .58), 62), '07_headlight': ((-3.1, -1.75, .92), (-.62, -.52, .62), 100), '08_wheel': ((-1.0, -3.6, .50), (0, -.86, .34), 90),
    '09_interior': ((2.05, -.06, 1.08), (.72, .16, .74), 20), '10_engine': ((-1.75, -1.35, 1.75), (.0, 0, .62), 50), '06b_taillight': ((5.6, -1.75, 1.05), (3.36, -.40, .80), 95), '05b_low': ((-4.2, -3.0, .42), (.6, 0, .55), 50),
}


def shoot(view, path, w=1280, h=720, spp=64, dof=False, exposure=None, **kw):
    if exposure is None: exposure = 1.7 if view == '09_interior' else 0
    bpy.context.scene.view_settings.exposure = exposure
    p, t, lens = VIEWS[view] if isinstance(view, str) else view; c = bl.camera(p, t, lens)
    if dof: c.data.dof.use_dof = True; c.data.dof.focus_distance = (Vector(p) - Vector(t)).length; c.data.dof.aperture_fstop = dof
    bl.render(path, w, h, spp, **kw); return c
