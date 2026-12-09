"""BENCHMARK — 10 s vertical psychological-horror short, fully procedural.

Run (Blender as a Python module, `pip install bpy`):
    python scene.py -- --frames 1-279 --scale 1.0 --samples 24 --out ../render/frames

Everything (geometry, materials, rigs, animation, cameras, lights) is generated here.
Frames 280-300 are an intentional cut to black (added at encode time).
"""
import sys
import os
import math
import time
import argparse
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo as G          # noqa: E402
import materials as M    # noqa: E402
from geo import Vector as V  # noqa: E402,F401

FPS = 30
LAST_RENDER_FRAME = 279          # impact frame; 280..300 = black
TOTAL_FRAMES = 300

# ----------------------------------------------------------------------------
# Layout constants (metres)
# ----------------------------------------------------------------------------
BED_X = 0.2
BED_HALF = 0.52          # mattress half width
FOOT_Y = 0.30
HEAD_Y = 2.33
MAT_TOP = 0.55
BLANKET_EDGE_Y = 1.55
BOY_HEAD = Vector((0.2, 1.97, 0.795))
MOON_DIR = Vector((0.12, 0.96, -0.25)).normalized()   # direction light travels


def plateau(d, w, soft):
    return 1.0 / (1.0 + np.exp((np.abs(d) - w) / soft))


def body_height(x, y):
    """Height of the boy's body above the mattress, as felt through the blanket."""
    torso = 0.19 * plateau(x - BED_X, 0.2, 0.035) * plateau(y - 1.25, 0.42, 0.05)
    legs = 0.115 * (plateau(x - (BED_X - 0.095), 0.055, 0.03) + plateau(x - (BED_X + 0.095), 0.055, 0.03))
    legs = np.minimum(legs, 0.13) * plateau(y - 0.72, 0.36, 0.05)
    feet = 0.06 * plateau(y - 0.42, 0.05, 0.03) * plateau(x - BED_X, 0.17, 0.03)
    return np.maximum(np.maximum(torso, legs), legs + feet)


def blanket_top(x, y):
    return MAT_TOP + 0.022 + body_height(x, y)


def surf(x, y):
    """Surface height the creature can plant on (footboard / blanket / pillow / mattress)."""
    x = min(max(x, BED_X - BED_HALF + 0.02), BED_X + BED_HALF - 0.02)
    if y < FOOT_Y + 0.06:
        return 0.745
    if y > 1.75:
        return 0.70 if abs(x - BED_X) < 0.3 else MAT_TOP + 0.03
    return float(blanket_top(np.array(x), np.array(min(y, BLANKET_EDGE_Y))))


# ----------------------------------------------------------------------------
# Scene setup
# ----------------------------------------------------------------------------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.frame_start = 1
    s.frame_end = TOTAL_FRAMES
    return s


def make_materials():
    mt = {}
    mt['wood_dark'] = M.wood('wood_dark', (0.045, 0.022, 0.011), (0.13, 0.068, 0.032))
    mt['wood_mid'] = M.wood('wood_mid', (0.08, 0.042, 0.02), (0.22, 0.12, 0.06))
    mt['door'] = M.wood('door', (0.10, 0.06, 0.035), (0.20, 0.13, 0.075), rough=0.5, stretch=(22.0, 22.0, 1.0))
    mt['floor'] = M.floor_planks('floor', (0.07, 0.035, 0.018), (0.16, 0.085, 0.042))
    mt['wall'] = M.wallpaper('wall', (0.17, 0.21, 0.21), (0.13, 0.17, 0.17), (0.5, 0.48, 0.45))
    mt['ceiling'] = M.principled('ceiling', (0.5, 0.5, 0.48), 0.95)[0]
    mt['paint'] = M.principled('paint_white', (0.55, 0.55, 0.52), 0.45, coat=0.2)[0]
    mt['sheet'] = M.fabric('sheet', (0.62, 0.64, 0.66), sheen=0.5, scale=400.0, strength=0.08, sss=0.0)
    mt['pillow'] = M.fabric('pillow', (0.6, 0.6, 0.62), sheen=0.6, scale=400.0, strength=0.08)
    mt['blanket'] = M.plaid('blanket', (0.035, 0.05, 0.1), (0.12, 0.025, 0.025), (0.16, 0.13, 0.08))
    mt['curtain'] = M.fabric('curtain', (0.14, 0.018, 0.022), sheen=0.8, scale=150.0, strength=0.15)
    mt['rug'] = M.plaid('rug', (0.12, 0.05, 0.03), (0.25, 0.17, 0.08), (0.05, 0.05, 0.06))
    mt['skin'] = M.principled('skin', (0.86, 0.6, 0.45), 0.5, sss=0.25, sss_r=(1.0, 0.45, 0.3), sss_s=0.012, spec=0.45)[0]
    m, nt, p = M.principled('skin_lid', (0.62, 0.38, 0.28), 0.6, sss=0.15, sss_r=(1.0, 0.45, 0.3), sss_s=0.01)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath')
    ab.operation = 'ABSOLUTE'
    nt.links.new(sep.outputs['Z'], ab.inputs[0])
    dv = nt.nodes.new('ShaderNodeMath')
    dv.operation = 'DIVIDE'
    dv.inputs[1].default_value = 0.012
    nt.links.new(ab.outputs[0], dv.inputs[0])
    rr = M.ramp_node(nt, [(0.0, (0.04, 0.015, 0.01)), (0.3, (0.25, 0.11, 0.07)), (0.75, (0.6, 0.37, 0.27)), (1.0, (0.66, 0.42, 0.31))])
    nt.links.new(dv.outputs[0], rr.inputs[0])
    nt.links.new(rr.outputs[0], p.inputs['Base Color'])
    mt['skin_lid'] = m
    mt['hoodie'] = M.fabric('hoodie', (0.025, 0.085, 0.04), sheen=0.9, scale=500.0, strength=0.1)
    mt['hair'] = M.principled('hair', (0.10, 0.048, 0.022), 0.42, coat=0.2, coat_r=0.3, sheen=0.5)[0]
    M.add_bump(mt['hair'].node_tree, mt['hair'].node_tree.nodes['Principled BSDF'], scale=90.0,
               strength=0.5, stretch=(1.0, 1.0, 12.0))
    mt['eye_white'] = M.principled('eye_white', (0.8, 0.78, 0.74), 0.15, coat=1.0, coat_r=0.01, sss=0.2)[0]
    mt['iris'] = M.iris('iris', (0.32, 0.2, 0.07), (0.16, 0.085, 0.03), (0.03, 0.018, 0.01))
    mt['pupil'] = M.principled('pupil', (0.002, 0.002, 0.002), 0.05, coat=1.0, coat_r=0.0)[0]
    mt['brow'] = M.principled('brow', (0.07, 0.035, 0.016), 0.6)[0]
    mt['mouth'] = M.principled('mouth', (0.09, 0.012, 0.015), 0.35, coat=0.6)[0]
    mt['lash'] = M.principled('lash', (0.02, 0.012, 0.008), 0.5)[0]
    mt['teeth_boy'] = M.principled('teeth_boy', (0.75, 0.72, 0.66), 0.3, coat=0.3)[0]
    mt['string'] = M.fabric('string', (0.55, 0.55, 0.5), sheen=0.3)
    mt['creature'] = M.creature_skin('creature')
    mt['socket'] = M.principled('socket', (0.0, 0.0, 0.0), 0.08, coat=1.0, coat_r=0.0)[0]
    mt['eye_glow'] = M.emission('eye_glow', (0.85, 0.95, 1.0), 40.0)[0]
    mt['teeth'] = M.principled('teeth', (0.55, 0.5, 0.4), 0.3, coat=0.5, sss=0.2)[0]
    mt['claw'] = M.principled('claw', (0.08, 0.07, 0.06), 0.25, coat=0.6)[0]
    mt['clock_body'] = M.principled('clock_body', (0.012, 0.012, 0.014), 0.3, coat=0.5)[0]
    mt['clock_glass'] = M.principled('clock_glass', (0.0, 0.0, 0.0), 0.05, coat=1.0)[0]
    mt['digit'] = M.emission('digit', (1.0, 0.04, 0.02), 9.0)[0]
    mt['brass'] = M.principled('brass', (0.6, 0.42, 0.18), 0.3, metal=1.0)[0]
    mt['ceramic'] = M.principled('ceramic', (0.22, 0.28, 0.3), 0.2, coat=0.8)[0]
    m, p = M.lampshade('lampshade', (0.62, 0.52, 0.4))
    mt['lampshade'], mt['lampshade_p'] = m, p
    m, e = M.emission('bulb', (1.0, 0.7, 0.4), 30.0)
    mt['bulb'], mt['bulb_e'] = m, e
    mt['glass'] = M.glass('glass')
    mt['sky'] = M.sky_backdrop('sky', (0.03, 0.05, 0.11), (0.08, 0.1, 0.16), 1.0)
    mt['moon'] = M.emission('moon', (0.85, 0.9, 1.0), 25.0)[0]
    mt['moon_halo'] = M.camera_only_emission('moon_halo', (0.4, 0.5, 0.75), 0.6)[0]
    mt['tree'] = M.principled('tree', (0.003, 0.003, 0.004), 0.9)[0]
    mt['void'] = M.principled('void', (0.004, 0.004, 0.005), 0.95)[0]
    mt['beam'] = M.light_beam('beam', (0.55, 0.68, 1.0), 0.07, 4.2)
    mt['mote'] = M.emission('mote', (0.75, 0.85, 1.0), 6.0)[0]
    mt['toy_r'] = M.principled('toy_r', (0.35, 0.03, 0.02), 0.35, coat=0.6)[0]
    mt['toy_b'] = M.principled('toy_b', (0.02, 0.08, 0.3), 0.35, coat=0.6)[0]
    mt['toy_y'] = M.principled('toy_y', (0.45, 0.3, 0.02), 0.35, coat=0.6)[0]
    mt['teddy'] = M.fabric('teddy', (0.17, 0.09, 0.04), sheen=1.0, scale=600.0, strength=0.3)
    mt['button'] = M.principled('button', (0.0, 0.0, 0.0), 0.1, coat=1.0)[0]
    return mt


# ----------------------------------------------------------------------------
# Room & props
# ----------------------------------------------------------------------------
def box(name, x0, x1, y0, y1, z0, z1, mat, r=0.004, parent=None):
    size = (x1 - x0, y1 - y0, z1 - z0)
    return G.rbox(name, size, r, mat, loc=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), parent=parent, nf=1, nr=2)


def build_room(mt):
    # floor & ceiling
    box('floor', -1.95, 1.95, -2.55, 2.55, -0.05, 0.0, mt['floor'])
    box('ceiling', -1.95, 1.95, -2.55, 2.55, 2.6, 2.7, mt['ceiling'])
    # back wall (behind headboard)
    box('wall_back', -1.95, 1.95, 2.4, 2.55, 0.0, 2.6, mt['wall'])
    # left wall
    box('wall_left', -1.95, -1.8, -2.55, 2.55, 0.0, 2.6, mt['wall'])
    # right wall with door opening y in [-1.45, -0.6], z < 2.05
    box('wall_right_a', 1.8, 1.95, -2.55, -1.45, 0.0, 2.6, mt['wall'])
    box('wall_right_b', 1.8, 1.95, -0.6, 2.55, 0.0, 2.6, mt['wall'])
    box('wall_right_c', 1.8, 1.95, -1.45, -0.6, 2.05, 2.6, mt['wall'])
    # front wall with window x in [-0.55, 0.55], z in [0.95, 2.15]
    box('wall_front_a', -1.95, -0.55, -2.55, -2.4, 0.0, 2.6, mt['wall'])
    box('wall_front_b', 0.55, 1.95, -2.55, -2.4, 0.0, 2.6, mt['wall'])
    box('wall_front_c', -0.55, 0.55, -2.55, -2.4, 0.0, 0.95, mt['wall'])
    box('wall_front_d', -0.55, 0.55, -2.55, -2.4, 2.15, 2.6, mt['wall'])
    # baseboards
    box('base_back', -1.8, 1.8, 2.385, 2.4, 0.0, 0.11, mt['paint'])
    box('base_left', -1.8, -1.785, -2.4, 2.4, 0.0, 0.11, mt['paint'])
    box('base_right1', 1.785, 1.8, -0.6, 2.4, 0.0, 0.11, mt['paint'])
    box('base_right2', 1.785, 1.8, -2.4, -1.45, 0.0, 0.11, mt['paint'])
    box('base_front1', -1.8, -0.55, -2.4, -2.385, 0.0, 0.11, mt['paint'])
    box('base_front2', 0.55, 1.8, -2.4, -2.385, 0.0, 0.11, mt['paint'])
    # crown moulding
    box('crown_back', -1.8, 1.8, 2.37, 2.4, 2.55, 2.6, mt['paint'])
    box('crown_front', -1.8, 1.8, -2.4, -2.37, 2.55, 2.6, mt['paint'])

    # ---- window -------------------------------------------------------------
    wy = -2.4
    box('win_sill', -0.68, 0.68, wy - 0.02, wy + 0.08, 0.90, 0.95, mt['paint'])
    box('win_apron', -0.6, 0.6, wy, wy + 0.025, 0.80, 0.90, mt['paint'])
    box('win_case_l', -0.66, -0.55, wy, wy + 0.025, 0.95, 2.25, mt['paint'])
    box('win_case_r', 0.55, 0.66, wy, wy + 0.025, 0.95, 2.25, mt['paint'])
    box('win_case_t', -0.66, 0.66, wy, wy + 0.025, 2.15, 2.27, mt['paint'])
    box('win_mull_v', -0.025, 0.025, -2.5, -2.44, 0.95, 2.15, mt['paint'])
    box('win_mull_h', -0.55, 0.55, -2.5, -2.44, 1.53, 1.58, mt['paint'])
    box('win_sash_l', -0.55, -0.51, -2.5, -2.44, 0.95, 2.15, mt['paint'])
    box('win_sash_r', 0.51, 0.55, -2.5, -2.44, 0.95, 2.15, mt['paint'])
    box('win_sash_t', -0.55, 0.55, -2.5, -2.44, 2.11, 2.15, mt['paint'])
    box('win_sash_b', -0.55, 0.55, -2.5, -2.44, 0.95, 0.99, mt['paint'])
    g = box('win_glass', -0.55, 0.55, -2.475, -2.47, 0.95, 2.15, mt['glass'], r=0.001)
    g.visible_shadow = False

    # curtains (two heavy panels, folded, gently swaying via Wave modifier)
    for side, (xa, xb) in (('L', (-1.0, -0.36)), ('R', (0.36, 1.0))):
        w = xb - xa
        def fn(u, v, xa=xa, w=w, side=side):
            gather = 1.0 - 0.25 * v                      # gathered towards the bottom tie
            x = xa + u * w * (gather if side == 'L' else 1) + (0 if side == 'L' else u * 0 + (1 - gather) * w * u * 0)
            if side == 'R':
                x = xb - (1 - u) * w * gather
            y = -2.33 + 0.035 * np.sin(u * w * 2 * np.pi / 0.13 + v * 0.8) + 0.01 * np.sin(u * 37.0)
            z = 2.34 - v * 2.28
            return x, y, z
        v, f = G.grid_geo(40, 30, fn)
        c = G.mesh_obj('curtain_' + side, v, f, mt['curtain'], recalc=False)
        sm = c.modifiers.new('solid', 'SOLIDIFY')
        sm.thickness = 0.008
        wv = c.modifiers.new('wave', 'WAVE')
        wv.use_x = False
        wv.use_y = True
        wv.height = 0.012
        wv.width = 0.6
        wv.speed = 0.012
        wv.start_position_x = -1.0 if side == 'L' else 1.0
        wv.use_normal = False
        wv.time_offset = -40
    rod_v, rod_f = G.tube_geo([(-1.12, -2.31, 2.36), (1.12, -2.31, 2.36)], 0.012, seg=12)
    G.mesh_obj('curtain_rod', rod_v, rod_f, mt['brass'])
    for x in (-1.14, 1.14):
        sv, sf = G.sphere_geo(0.03, 16, 10)
        G.mesh_obj('finial', sv, sf, mt['brass'], loc=(x, -2.31, 2.36))

    # outside: sky backdrop, moon, bare tree silhouette
    sv, sf = G.rbox_geo((9.0, 0.05, 7.0), 0.01, 1, 1)
    sky = G.mesh_obj('sky', sv, sf, mt['sky'], smooth=False, loc=(0.0, -6.0, 2.0))
    sky.visible_shadow = False
    wc = Vector((0.0, -2.47, 1.55))
    mpos = wc - MOON_DIR * 3.2
    sv, sf = G.sphere_geo(0.16, 24, 16)
    moon = G.mesh_obj('moon', sv, sf, mt['moon'], loc=mpos)
    moon.visible_shadow = False
    sv, sf = G.sphere_geo(0.42, 24, 16)
    halo = G.mesh_obj('moon_halo', sv, sf, mt['moon_halo'], loc=mpos)
    halo.visible_shadow = False
    build_tree(mt)

    # ---- door (right wall, ajar) -------------------------------------------
    box('door_case_a', 1.775, 1.8, -1.53, -1.45, 0.0, 2.12, mt['paint'])
    box('door_case_b', 1.775, 1.8, -0.6, -0.52, 0.0, 2.12, mt['paint'])
    box('door_case_t', 1.775, 1.8, -1.53, -0.52, 2.05, 2.13, mt['paint'])
    hinge = G.empty('door_hinge', (1.83, -0.62, 0.0))
    hinge.rotation_euler = (0, 0, math.radians(-24))
    G.rbox('door', (0.04, 0.82, 2.03), 0.006, mt['door'], loc=(0, -0.41, 1.02), parent=hinge, nf=1, nr=2)
    for zc in (0.55, 1.45):
        for yc in (-0.22, -0.6):
            G.rbox('door_panel', (0.012, 0.28, 0.7 if zc > 1 else 0.62), 0.01, mt['door'],
                   loc=(-0.024, yc, zc), parent=hinge, nf=1, nr=2)
    sv, sf = G.sphere_geo(0.028, 16, 10)
    G.mesh_obj('door_knob', sv, sf, mt['brass'], loc=(-0.06, -0.74, 0.98), parent=hinge)
    box('hall_void', 2.3, 2.4, -2.0, 0.2, 0.0, 2.6, mt['void'])
    box('hall_floor', 1.95, 2.4, -2.0, 0.2, -0.05, 0.0, mt['floor'])

    # ---- rug ----------------------------------------------------------------
    G.rbox('rug', (1.7, 1.3, 0.012), 0.005, mt['rug'], loc=(0.25, -0.35, 0.006), nf=1, nr=2)

    # ---- shelf & toys on left wall -------------------------------------------
    box('shelf', -1.8, -1.55, -0.9, 0.3, 1.35, 1.38, mt['wood_mid'])
    toys = [((-1.7, -0.75, 1.42), 0.08, 'toy_r', 0.3), ((-1.69, -0.62, 1.42), 0.08, 'toy_b', -0.2),
            ((-1.7, -0.69, 1.50), 0.075, 'toy_y', 0.5)]
    for p, s_, m_, rz in toys:
        G.rbox('toy_block', (s_, s_, s_), 0.012, mt[m_], loc=p, rot=(0, 0, rz))
    build_teddy(mt, Vector((-1.68, 0.05, 1.38)))


def build_tree(mt):
    rng = np.random.default_rng(7)
    allv = []
    allf = []

    def branch(p, d, L, r, depth):
        n = 7
        pts = [p]
        dd = d.copy()
        for i in range(1, n):
            dd = dd + rng.normal(0, 0.12, 3)
            dd /= np.linalg.norm(dd)
            pts.append(pts[-1] + dd * (L / (n - 1)))
        radii = np.linspace(r, r * 0.55, n)
        v, f = G.tube_geo(pts, radii, seg=7, caps=True)
        off = sum(len(a) for a in allv)
        allv.append(v)
        allf.extend([tuple(i + off for i in fc) for fc in f])
        if depth > 0:
            for k in range(rng.integers(2, 4)):
                nd = dd + rng.normal(0, 0.55, 3)
                nd[2] = abs(nd[2]) * 0.6 + 0.15
                nd /= np.linalg.norm(nd)
                branch(pts[-1] - dd * L * rng.uniform(0, 0.4), nd, L * rng.uniform(0.55, 0.75),
                       r * 0.6, depth - 1)
    branch(np.array([1.4, -3.6, -0.5]), np.array([-0.25, 0.0, 1.0]) / 1.03, 1.9, 0.12, 5)
    branch(np.array([-1.6, -4.5, -0.5]), np.array([0.3, 0.1, 1.0]) / 1.05, 1.7, 0.09, 4)
    v = np.concatenate(allv)
    t = G.mesh_obj('tree', v, allf, mt['tree'], recalc=False)
    return t


def build_teddy(mt, p):
    root = G.empty('teddy', p)
    root.rotation_euler = (0, 0, math.radians(-70))
    G.rbox('teddy_body', (0.11, 0.08, 0.12), 0.035, mt['teddy'], loc=(0, 0, 0.06), parent=root)
    G.rbox('teddy_head', (0.1, 0.085, 0.09), 0.035, mt['teddy'], loc=(0, 0, 0.165), parent=root)
    for s in (-1, 1):
        G.rbox('teddy_ear', (0.035, 0.02, 0.035), 0.01, mt['teddy'], loc=(s * 0.04, 0, 0.215), parent=root)
        G.rbox('teddy_arm', (0.03, 0.03, 0.07), 0.012, mt['teddy'], loc=(s * 0.07, -0.01, 0.07), parent=root,
               rot=(0, s * 0.4, 0))
        sv, sf = G.sphere_geo(0.009, 12, 8)
        G.mesh_obj('teddy_eye', sv, sf, mt['button'], loc=(s * 0.02, -0.043, 0.175), parent=root)
    # one eye hangs loose: a small creepy detail
    return root


def build_bed(mt):
    bx0, bx1 = BED_X - BED_HALF - 0.04, BED_X + BED_HALF + 0.04
    # posts
    for x in (bx0, bx1):
        box('post_head', x - 0.035, x + 0.035, HEAD_Y - 0.035, HEAD_Y + 0.035, 0.0, 1.12, mt['wood_dark'], r=0.01)
        box('post_foot', x - 0.035, x + 0.035, FOOT_Y - 0.035, FOOT_Y + 0.035, 0.0, 0.78, mt['wood_dark'], r=0.01)
        sv, sf = G.sphere_geo(0.045, 16, 10)
        G.mesh_obj('finial', sv, sf, mt['wood_dark'], loc=(x, HEAD_Y, 1.15))
        G.mesh_obj('finial', sv, sf, mt['wood_dark'], loc=(x, FOOT_Y, 0.81))
    # headboard
    box('head_top', bx0, bx1, HEAD_Y - 0.03, HEAD_Y + 0.03, 1.0, 1.07, mt['wood_dark'], r=0.01)
    box('head_bot', bx0, bx1, HEAD_Y - 0.025, HEAD_Y + 0.025, 0.55, 0.62, mt['wood_dark'], r=0.008)
    for i in range(9):
        x = bx0 + 0.09 + i * (bx1 - bx0 - 0.18) / 8
        box('head_slat', x - 0.018, x + 0.018, HEAD_Y - 0.015, HEAD_Y + 0.015, 0.62, 1.0, mt['wood_dark'], r=0.006)
    # footboard
    box('foot_top', bx0, bx1, FOOT_Y - 0.03, FOOT_Y + 0.03, 0.68, 0.74, mt['wood_dark'], r=0.01)
    box('foot_panel', bx0, bx1, FOOT_Y - 0.015, FOOT_Y + 0.015, 0.3, 0.68, mt['wood_dark'], r=0.006)
    # rails
    for x in (bx0, bx1):
        box('rail', x - 0.025, x + 0.025, FOOT_Y, HEAD_Y, 0.2, 0.36, mt['wood_dark'], r=0.008)
    # mattress
    G.rbox('mattress', (2 * BED_HALF, HEAD_Y - FOOT_Y - 0.04, 0.22), 0.06, mt['sheet'],
           loc=(BED_X, (HEAD_Y + FOOT_Y) / 2, MAT_TOP - 0.11))

    # pillow with head dent
    pv, pf = G.superellipsoid_geo((0.66, 0.38, 0.16), e1=0.35, e2=0.65, nu=64, nv=32)
    dx = pv[:, 0]
    dy = pv[:, 1] + 0.03
    dent = 0.045 * np.exp(-(dx / 0.17) ** 2 - (dy / 0.14) ** 2)
    pv[:, 2] -= np.where(pv[:, 2] > 0, dent, 0)
    pv[:, 2] += 0.008 * np.sin(pv[:, 0] * 40) * np.cos(pv[:, 1] * 33) * (pv[:, 2] > 0)
    G.mesh_obj('pillow', pv, pf, mt['pillow'], loc=(BED_X, 2.04, MAT_TOP + 0.07), subsurf=1)

    build_blanket(mt)


def build_blanket(mt):
    W = BED_HALF + 0.05           # half width of flat top
    DR = 0.36                     # drape length
    R = 0.05                      # edge roll radius
    LEN = BLANKET_EDGE_Y - (FOOT_Y - 0.01)
    y0 = FOOT_Y - 0.01

    def across(s):
        sign = np.sign(s)
        e = np.abs(s) - W
        x = np.where(e <= 0, s, 0.0)
        drop = np.zeros_like(s)
        arc = np.clip(e / R, 0, math.pi / 2)
        e2 = np.clip(e - R * math.pi / 2, 0, None)
        xr = sign * (W + R * np.sin(arc) + 0.09 * (e2 / DR) ** 1.4)
        x = np.where(e > 0, xr, x)
        drop = np.where(e > 0, R * (1 - np.cos(arc)) + e2, 0.0)
        return x, drop, np.clip(e2 / DR, 0, 1)

    def fn(u, v):
        s = (u * 2 - 1) * (W + DR)
        t = v * (LEN + DR) - DR              # t<0 hangs over the foot
        x, dx_, hx = across(s)
        x = x + BED_X
        e = -t
        arc = np.clip(e / R, 0, math.pi / 2)
        e2 = np.clip(e - R * math.pi / 2, 0, None)
        y = np.where(t >= 0, y0 + t, y0 - R * np.sin(arc) - 0.06 * (e2 / DR) ** 1.4)
        dy_ = np.where(t >= 0, 0.0, R * (1 - np.cos(arc)) + e2)
        hy = np.clip(e2 / DR, 0, 1)
        xc = np.clip(x, BED_X - W, BED_X + W)
        yc = np.clip(y, y0, BLANKET_EDGE_Y)
        top = blanket_top(xc, yc)
        drop = np.maximum(dx_, dy_) + 0.3 * np.minimum(dx_, dy_)
        z = top - drop
        # hanging folds
        x = x + np.sign(x - BED_X) * hx * 0.03 * np.sin(y * 2 * np.pi / 0.27 + 1.3)
        y = y - hy * 0.03 * np.sin(x * 2 * np.pi / 0.23)
        # top wrinkles
        wr = 0.006 * np.sin(x * 23 + y * 7) * np.sin(y * 17 - x * 5) + 0.004 * np.sin(x * 51 + y * 43)
        z = z + wr * (1 - np.maximum(hx, hy))
        # sheet fold-over band at the top edge
        band = np.clip((y - (BLANKET_EDGE_Y - 0.09)) / 0.09, 0, 1)
        z = z + 0.014 * np.sin(np.pi * band) + 0.006 * band
        z = np.maximum(z, 0.03)
        return x, y, z
    nu, nv = 120, 120
    v, f = G.grid_geo(nu, nv, fn)
    ob = G.mesh_obj('blanket', v, f, None, recalc=False, mats=[mt['blanket'], mt['sheet']])
    # material per face: sheet band near the top edge
    ys = v[:, 1]
    me = ob.data
    for poly in me.polygons:
        yy = np.mean([ys[i] for i in poly.vertices])
        poly.material_index = 1 if yy > BLANKET_EDGE_Y - 0.085 else 0
    sm = ob.modifiers.new('solid', 'SOLIDIFY')
    sm.thickness = 0.025
    sm.offset = -1
    # shape keys: pull (hands grip) and breath
    ob.shape_key_add(name='Basis')
    co = v.copy()
    hands = [np.array([BED_X - 0.12, BLANKET_EDGE_Y - 0.03]), np.array([BED_X + 0.13, BLANKET_EDGE_Y - 0.03])]
    pull = co.copy()
    for h in hands:
        d = co[:, :2] - h
        dist = np.linalg.norm(d, axis=1)
        g = np.exp(-(dist / 0.13) ** 2)
        ang = np.arctan2(d[:, 1], d[:, 0])
        pull[:, 2] += 0.02 * g + 0.007 * np.sin(ang * 7) * np.exp(-(dist / 0.2) ** 2) * (dist > 0.04)
        pull[:, 1] += 0.035 * g
    k = ob.shape_key_add(name='pull')
    k.data.foreach_set('co', pull.ravel())
    br = co.copy()
    br[:, 2] += 0.016 * plateau(co[:, 0] - BED_X, 0.18, 0.04) * plateau(co[:, 1] - 1.3, 0.25, 0.06)
    k = ob.shape_key_add(name='breath')
    k.data.foreach_set('co', br.ravel())
    return ob


def build_nightstand(mt):
    cx, cy = 1.06, 2.02
    root = G.empty('nightstand', (cx, cy, 0))
    G.rbox('ns_body', (0.42, 0.42, 0.52), 0.01, mt['wood_mid'], loc=(0, 0, 0.29), parent=root, nf=1, nr=2)
    G.rbox('ns_top', (0.48, 0.47, 0.035), 0.01, mt['wood_mid'], loc=(0, 0, 0.565), parent=root, nf=1, nr=2)
    G.rbox('ns_drawer', (0.015, 0.36, 0.15), 0.006, mt['wood_mid'], loc=(-0.215, 0, 0.42), parent=root, nf=1, nr=2)
    sv, sf = G.sphere_geo(0.016, 12, 8)
    G.mesh_obj('ns_knob', sv, sf, mt['brass'], loc=(-0.23, 0, 0.42), parent=root)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('ns_leg', cx + sx * 0.18 - 0.02, cx + sx * 0.18 + 0.02, cy + sy * 0.18 - 0.02, cy + sy * 0.18 + 0.02,
                0.0, 0.04, mt['wood_mid'])
    # lamp
    lx, ly, lz = cx + 0.07, cy + 0.08, 0.583
    lv, lf = G.lathe_geo([(0.0, 0.0), (0.07, 0.0), (0.08, 0.02), (0.085, 0.08), (0.07, 0.15), (0.03, 0.2),
                          (0.015, 0.22), (0.012, 0.35), (0.0, 0.36)], seg=32)
    G.mesh_obj('lamp_base', lv, lf, mt['ceramic'], loc=(lx, ly, lz))
    sv, sf = G.lathe_geo([(0.155, 0.0), (0.1, 0.19)], seg=40, caps=False)
    shade = G.mesh_obj('lampshade', sv, sf, mt['lampshade'], loc=(lx, ly, lz + 0.25), recalc=False)
    so = shade.modifiers.new('solid', 'SOLIDIFY')
    so.thickness = 0.004
    shade.visible_shadow = False
    bv, bf = G.sphere_geo(0.032, 16, 12)
    G.mesh_obj('bulb', bv, bf, mt['bulb'], loc=(lx, ly, lz + 0.33))
    ld = bpy.data.lights.new('lamp_light', 'POINT')
    ld.energy = 28.0
    ld.color = (1.0, 0.62, 0.32)
    ld.shadow_soft_size = 0.03
    lo = bpy.data.objects.new('lamp_light', ld)
    G.link(lo)
    lo.location = (lx, ly, lz + 0.33)
    # digital clock "3:33"
    clock = G.empty('clock', (cx - 0.1, cy - 0.12, 0.583))
    clock.rotation_euler = (0, 0, math.radians(-125))
    G.rbox('clock_body', (0.17, 0.075, 0.08), 0.015, mt['clock_body'], loc=(0, 0, 0.04), parent=clock)
    G.rbox('clock_face', (0.14, 0.006, 0.052), 0.004, mt['clock_glass'], loc=(0, -0.038, 0.042), parent=clock)
    seg_on = {'3': 'abcdg', ':': ''}
    segs = {'a': (0, 1, 0.9, 0.12), 'b': (1, 0.5, 0.12, 0.8), 'c': (1, -0.5, 0.12, 0.8), 'd': (0, -1, 0.9, 0.12),
            'e': (-1, -0.5, 0.12, 0.8), 'f': (-1, 0.5, 0.12, 0.8), 'g': (0, 0, 0.9, 0.12)}
    dw, dh = 0.011, 0.016
    for i, ch in enumerate('3:33'):
        x0 = -0.045 + i * 0.03 - (0.008 if i > 1 else 0)
        if ch == ':':
            for zz in (0.006, -0.006):
                G.rbox('digit', (0.004, 0.002, 0.004), 0.001, mt['digit'], loc=(x0 - 0.008, -0.0415, 0.042 + zz), parent=clock)
            continue
        for sname in seg_on[ch]:
            sx_, sz_, w_, h_ = segs[sname]
            G.rbox('digit', (w_ * dw * 2, 0.002, h_ * dh), 0.0008, mt['digit'],
                   loc=(x0 + sx_ * dw, -0.0415, 0.042 + sz_ * dh), parent=clock)
    cd = bpy.data.lights.new('clock_light', 'POINT')
    cd.energy = 0.25
    cd.color = (1.0, 0.05, 0.03)
    cd.shadow_soft_size = 0.02
    co = bpy.data.objects.new('clock_light', cd)
    G.link(co)
    co.location = (cx - 0.16, cy - 0.17, 0.63)
    return ld, cd


# ----------------------------------------------------------------------------
# The boy
# ----------------------------------------------------------------------------
class Boy:
    pass


def lid_geo(r, upper=True, nt=28, nph=14):
    vs = []
    faces = []
    ph0, ph1 = (0.0, math.pi) if upper else (math.pi, 2 * math.pi)
    for i in range(nt + 1):
        th = 0.08 + (math.pi - 0.16) * i / nt
        for j in range(nph + 1):
            ph = ph0 + (ph1 - ph0) * j / nph
            vs.append((r * math.cos(th), -r * math.sin(th) * math.cos(ph) if upper else r * math.sin(th) * math.cos(ph),
                       r * math.sin(th) * math.sin(ph)))
    for i in range(nt):
        for j in range(nph):
            a = i * (nph + 1) + j
            faces.append((a, a + 1, a + nph + 2, a + nph + 1))
    return np.array(vs), faces


def build_boy(mt):
    b = Boy()
    rng = np.random.default_rng(11)
    head = G.empty('boy_head', BOY_HEAD)
    b.head_rest = (Matrix.Rotation(-0.2, 4, 'Y') @ Matrix.Rotation(-math.pi / 2, 4, 'X')).to_quaternion()
    head.rotation_mode = 'QUATERNION'
    head.rotation_quaternion = b.head_rest
    b.head = head
    HW, HH, HD = 0.30, 0.27, 0.25
    G.rbox('boy_skull', (HW, HD, HH), 0.075, mt['skin'], parent=head, nf=3, nr=6)
    # ears
    for s in (-1, 1):
        G.rbox('boy_ear', (0.03, 0.05, 0.075), 0.014, mt['skin'], loc=(s * (HW / 2 + 0.005), 0.01, 0.0), parent=head)
    # nose (small, soft)
    G.rbox('boy_nose', (0.026, 0.018, 0.028), 0.009, mt['skin'], loc=(0, -HD / 2 - 0.002, -0.03), parent=head)
    # eyes
    b.eyes, b.lid_u, b.lid_l, b.pupils = [], [], [], []
    b.eye_parts, b.covers = [], []
    for s in (-1, 1):
        ec = (s * 0.068, -HD / 2 + 0.023, 0.018)
        eye = G.empty('eye_' + ('L' if s < 0 else 'R'), ec, parent=head)
        eye.rotation_mode = 'XYZ'
        sv, sf = G.sphere_geo(0.034, 32, 20)
        G.mesh_obj('eyeball', sv, sf, mt['eye_white'], parent=eye)
        iv, ifc = G.sphere_geo(0.0346, 40, 8, zmin=math.cos(math.radians(36)), axis='y')
        G.mesh_obj('iris', iv, ifc, mt['iris'], parent=eye)
        pv, pf = G.sphere_geo(0.0349, 32, 6, zmin=math.cos(math.radians(15)), axis='y')
        pup = G.mesh_obj('pupil', pv, pf, mt['pupil'], parent=eye)
        # highlight helper: tiny catch-light is natural from lights; no fake needed
        b.eyes.append(eye)
        b.pupils.append(pup)
        b.eye_parts += list(eye.children)
        # squeezed-shut eye: skin mound + dark '> <' crease strokes (Roblox-style readable expression)
        cx, cyy, cz = s * 0.068, -HD / 2, 0.018
        rx_, ry_, rz_ = 0.042, 0.009, 0.034
        mv_, mf_ = G.sphere_geo(1.0, 32, 16)
        cov = G.mesh_obj('eye_cover', mv_ * np.array([rx_, ry_, rz_]), mf_, mt['skin'], parent=head, loc=(cx, cyy, cz))
        b.covers.append(cov)

        def onsurf(dx, dz):
            q = 1 - (dx / rx_) ** 2 - (dz / rz_) ** 2
            return (cx + dx, cyy - ry_ * math.sqrt(max(q, 0.0)) - 0.0012, cz + dz)
        apex = 0.021 * -s          # chevron points toward the nose
        for dzs in (1, -1):
            pts = [onsurf(-apex + (apex * 2) * u, dzs * 0.017 * (1 - u) + 0.002) for u in np.linspace(0, 1, 8)]
            sv_, sf_ = G.tube_geo(pts, np.linspace(0.0022, 0.0038, 8), seg=8)
            b.covers.append(G.mesh_obj('squeeze_line', sv_, sf_, mt['lash'], parent=head))
        for k in range(2):
            ox = -apex * 1.15
            pts = [onsurf(ox, 0.006 * (k * 2 - 1)), onsurf(ox * 1.35, 0.012 * (k * 2 - 1))]
            sv_, sf_ = G.tube_geo(pts, [0.0016, 0.0008], seg=6)
            b.covers.append(G.mesh_obj('crease', sv_, sf_, mt['lash'], parent=head))
        for which, zr in (('u', (0.0, 1.0)), ('l', (-1.0, 0.0))):
            piv = G.empty('lid_' + which, ec, parent=head)
            piv.rotation_mode = 'XYZ'
            lv, lf = lid_geo(0.0385, upper=(which == 'u'))
            lid = G.mesh_obj('lid', lv, lf, mt['skin_lid'], parent=piv, recalc=False)
            b.eye_parts.append(lid)
            so = lid.modifiers.new('solid', 'SOLIDIFY')
            so.thickness = 0.004
            so.offset = 1
            if which == 'u':
                # lashes along the rim front
                for k in range(9):
                    ph = math.radians(25 + k * 130 / 8)
                    rp = Vector((0.0405 * math.cos(ph), -0.0405 * math.sin(ph), 0.0))
                    d = Vector((rp.x, rp.y, 0)).normalized() * 0.9 + Vector((0, 0, -0.35))
                    lv2, lf2 = G.tube_geo([rp, rp + d.normalized() * 0.011], [0.0016, 0.0004], seg=5)
                    b.eye_parts.append(G.mesh_obj('lash', lv2, lf2, mt['lash'], parent=piv))
                b.lid_u.append(piv)
            else:
                b.lid_l.append(piv)
    # brows
    b.brows = []
    for s in (-1, 1):
        br = G.rbox('brow', (0.078, 0.02, 0.022), 0.009, mt['brow'], loc=(s * 0.068, -HD / 2 - 0.006, 0.07), parent=head)
        br.rotation_mode = 'XYZ'
        b.brows.append(br)
    b.brow_rest = [Vector(br.location) for br in b.brows]
    # mouth
    mv, mf = G.sphere_geo(1.0, 24, 12)
    mouth = G.mesh_obj('mouth', mv, mf, mt['mouth'], parent=head, loc=(0, -HD / 2 + 0.002, -0.07))
    mouth.scale = (0.04, 0.012, 0.01)
    b.mouth = mouth
    tv_, tf_ = G.rbox_geo((1.6, 0.6, 0.5), 0.2, 1, 2)
    G.mesh_obj('boy_teeth', tv_, tf_, mt['teeth_boy'], parent=mouth, loc=(0, -0.35, 0.18))
    # hair: cap + messy chunks
    G.rbox('hair_cap', (HW + 0.025, HD + 0.02, 0.1), 0.045, mt['hair'], loc=(0, 0.012, HH / 2 - 0.02), parent=head)
    G.rbox('hair_back', (HW + 0.025, 0.08, HH * 0.85), 0.04, mt['hair'], loc=(0, HD / 2 - 0.02, 0.0), parent=head)
    for k in range(34):
        th = rng.uniform(-math.pi * 0.95, math.pi * 0.95)
        el = rng.uniform(0.15, 1.0)
        n = Vector((math.sin(th) * math.cos(el * 0.9) * 0.9, math.cos(th) * 0.55 * math.cos(el * 0.9) + 0.25, math.sin(el * 1.2)))
        n.normalize()
        p = Vector((n.x * HW * 0.52, n.y * HD * 0.52, HH * 0.5 * (0.55 + 0.45 * n.z)))
        L = rng.uniform(0.05, 0.095)
        w = rng.uniform(0.035, 0.06)
        d = (n + Vector(rng.normal(0, 0.45, 3))).normalized()
        if d.z < 0.1:
            d.z = 0.1
        d.normalize()
        chunk = G.rbox('hair_chunk', (w, w * 0.7, L), min(w, L) * 0.4, mt['hair'], parent=head, nf=1, nr=3,
                       deform=lambda vv: vv * np.array([1.0, 1.0, 1.0]) * (1 - 0.55 * np.clip((vv[:, 2:3] + L / 2) / L, 0, 1) * np.array([[1, 1, 0]])))
        chunk.location = p + d * L * 0.25
        chunk.rotation_mode = 'QUATERNION'
        chunk.rotation_quaternion = d.to_track_quat('Z', 'Y')
    # swept, overlapping fringe falling over the forehead
    for k, x in enumerate(np.linspace(-0.12, 0.12, 7)):
        L = 0.085 + 0.02 * math.sin(k * 2.1)
        w = 0.075 + 0.01 * math.cos(k * 1.3)
        fr = G.rbox('hair_fringe', (w, 0.035, L), 0.016, mt['hair'], parent=head, nf=1, nr=3,
                    deform=lambda vv, L=L: vv * (1 - 0.75 * np.clip((-vv[:, 2:3] + L / 2) / L, 0, 1) ** 1.3 * np.array([[1, 0.6, 0]])))
        fr.location = (x + 0.012, -HD / 2 - 0.006 - 0.004 * math.sin(k), HH / 2 - 0.04)
        fr.rotation_euler = (math.radians(-14 + 5 * math.sin(k * 2.1)), math.radians(-34 + 10 * math.sin(k * 3.1)), 0)
    # hood (U around head) + back panel
    path = []
    for ph in np.linspace(-1.95, 1.95, 30):
        path.append((0.19 * math.sin(ph), 0.035, -0.015 + 0.205 * math.cos(ph)))
    hv, hf = G.tube_geo(path, 0.05, 0.075, seg=14, side=(0, 1, 0))
    G.mesh_obj('hood', hv, hf, mt['hoodie'], parent=head, subsurf=1)
    G.rbox('hood_back', (0.42, 0.1, 0.42), 0.05, mt['hoodie'], loc=(0, 0.11, 0.0), parent=head)

    # torso (mostly under the blanket) and neck
    G.rbox('boy_torso', (0.40, 0.86, 0.17), 0.065, mt['hoodie'], loc=(BED_X, 1.35, 0.655))
    G.rbox('boy_collar', (0.26, 0.1, 0.09), 0.04, mt['hoodie'], loc=(BED_X, 1.78, 0.725))
    nv_, nf_ = G.tube_geo([(BED_X, 1.79, 0.68), (BED_X, 1.88, 0.705)], 0.04, seg=16)
    G.mesh_obj('boy_neck', nv_, nf_, mt['skin'])
    # drawstrings
    for s in (-1, 1):
        pts = [(BED_X + s * 0.035, 1.79, 0.748), (BED_X + s * 0.04, 1.71, 0.746), (BED_X + s * 0.05, 1.63, 0.745)]
        sv, sf = G.tube_geo(pts, 0.0045, seg=8)
        G.mesh_obj('drawstring', sv, sf, mt['string'])
        av, af = G.tube_geo([(BED_X + s * 0.05, 1.635, 0.745), (BED_X + s * 0.052, 1.61, 0.745)], 0.006, seg=8)
        G.mesh_obj('aglet', av, af, mt['brass'])

    # hands gripping the blanket edge
    b.hands, b.fingers = [], []
    for s in (-1, 1):
        hx = BED_X + s * 0.125 + (0.005 if s > 0 else 0)
        hand = G.empty('hand_' + ('L' if s < 0 else 'R'), (hx, BLANKET_EDGE_Y - 0.045, 0.785))
        hand.rotation_mode = 'XYZ'
        hand.rotation_euler = (math.radians(-8), s * math.radians(6), s * math.radians(-12))
        G.rbox('palm', (0.072, 0.07, 0.034), 0.014, mt['skin'], loc=(0, 0, 0), parent=hand)
        # sleeve going under the blanket
        G.rbox('sleeve', (0.085, 0.16, 0.06), 0.025, mt['hoodie'], loc=(0, -0.105, -0.022), parent=hand,
               rot=(math.radians(18), 0, 0))
        G.rbox('cuff', (0.08, 0.025, 0.05), 0.016, mt['hoodie'], loc=(0, -0.04, -0.005), parent=hand)
        fl = []
        for k in range(4):
            fx = (-0.0255 + k * 0.017)
            k1 = G.empty('knuckle', (fx, 0.033, 0.004), parent=hand)
            k1.rotation_mode = 'XYZ'
            G.rbox('finger1', (0.0155, 0.03, 0.017), 0.0065, mt['skin'], loc=(0, 0.013, 0), parent=k1)
            k2 = G.empty('knuckle2', (0, 0.028, 0), parent=k1)
            k2.rotation_mode = 'XYZ'
            G.rbox('finger2', (0.015, 0.026, 0.016), 0.0065, mt['skin'], loc=(0, 0.011, 0), parent=k2)
            fl.append((k1, k2))
        # thumb
        th = G.empty('thumb', (-s * 0.04, 0.01, -0.004), parent=hand)
        th.rotation_euler = (math.radians(30), 0, -s * math.radians(35))
        G.rbox('thumb', (0.017, 0.04, 0.018), 0.007, mt['skin'], loc=(0, 0.017, 0), parent=th)
        b.hands.append(hand)
        b.fingers.append(fl)
    b.hand_rest = [Vector(h.location) for h in b.hands]
    b.hand_rot_rest = [Euler(h.rotation_euler) for h in b.hands]
    return b


# ----------------------------------------------------------------------------
# The creature (FK/IK procedural rig: every segment is placed per frame)
# ----------------------------------------------------------------------------
class Creature:
    pass


ARM = (0.66, 0.70)
LEG = (0.66, 0.72)
META = 0.24
FING = (0.12, 0.1, 0.08)
TOE = (0.07, 0.055)


def build_creature(mt):
    c = Creature()
    rng = np.random.default_rng(3)
    skin = mt['creature']

    def seg(name, L, rm, re, taper=1.0, n=14, bulge=0.0, at=0.3):
        v, f = G.bone_geo(L, rm, re, seg=12, n=n, rng=rng, taper=taper, bulge=bulge, bulge_at=at)
        ob = G.mesh_obj(name, v, f, skin, subsurf=1)
        ob.rotation_mode = 'QUATERNION'
        return ob

    # torso (pelvis -> chest along +Z, belly +Y, spine -Y)
    n = 26
    t = np.linspace(0, 1, n)
    rx = 0.105 - 0.05 * np.exp(-((t - 0.32) / 0.12) ** 2) + 0.06 * np.exp(-((t - 0.72) / 0.14) ** 2) - 0.03 * t
    ry = 0.08 - 0.03 * np.exp(-((t - 0.32) / 0.12) ** 2) + 0.04 * np.exp(-((t - 0.7) / 0.15) ** 2) - 0.015 * t
    rx[0] *= 0.5
    ry[0] *= 0.5
    rx[-1] *= 0.6
    ry[-1] *= 0.6
    path = np.stack([np.zeros(n), -0.045 * np.sin(np.pi * t) + 0.03 * np.exp(-((t - 0.72) / 0.15) ** 2), t * 0.75], 1)
    tv, tf = G.tube_geo(path, rx, ry, seg=20, side=(1, 0, 0))
    parts_v = [tv]
    parts_f = [tf]

    def add(v, f):
        off = sum(len(a) for a in parts_v)
        parts_v.append(v)
        parts_f.append([tuple(i + off for i in fc) for fc in f])
    # ribs
    for k in range(6):
        tk = 0.5 + k * 0.065
        ii = int(tk * (n - 1))
        for s in (-1, 1):
            pts = []
            for ph in np.linspace(-math.pi / 2 - 0.15, math.pi / 2 * 0.75, 12):
                pts.append((s * 1.03 * rx[ii] * math.cos(ph), path[ii, 1] + 1.03 * ry[ii] * math.sin(ph),
                            tk * 0.75 - 0.045 * (ph + math.pi / 2)))
            rv, rf = G.tube_geo(pts, np.linspace(0.011, 0.006, 12), seg=6)
            add(rv, rf)
    # spine bumps & shoulder blades
    for k in range(13):
        tk = 0.1 + k * 0.07
        ii = min(int(tk * (n - 1)), n - 1)
        sv, sf = G.sphere_geo(0.022, 10, 6, ry=0.034, rz=0.014)
        add(sv + np.array([0, path[ii, 1] - ry[ii] - 0.012, tk * 0.75]), sf)
    for s in (-1, 1):
        sv, sf = G.sphere_geo(0.06, 12, 8, ry=0.02, rz=0.085)
        add(sv + np.array([s * 0.075, -0.1, 0.6]), sf)
    v = np.concatenate(parts_v)
    f = [fc for fl in parts_f for fc in fl]
    c.torso = G.mesh_obj('cr_torso', v, f, skin, subsurf=1, recalc=True)
    c.torso.rotation_mode = 'QUATERNION'

    # neck (2 stretchable segments)
    c.neck = [seg('cr_neck1', 0.2, 0.03, 0.042), seg('cr_neck2', 0.2, 0.027, 0.038)]

    # head: gaunt humanoid skull (face toward +Y, crown +Z), deep sockets, pinpoint eyes,
    # a too-wide grin of needle teeth and a hinged, unnaturally long jaw
    c.head = G.empty('cr_head', (0, 0, 0))
    c.head.rotation_mode = 'QUATERNION'
    c.head.scale = (1.05, 1.1, 1.25)
    zs = np.array([-0.075, -0.06, -0.03, 0.0, 0.04, 0.072, 0.1, 0.124, 0.142, 0.15])
    wx = np.array([0.055, 0.07, 0.074, 0.08, 0.088, 0.09, 0.084, 0.07, 0.042, 0.0])
    dy = np.array([0.075, 0.085, 0.09, 0.095, 0.103, 0.106, 0.098, 0.084, 0.055, 0.0])
    cy_ = np.array([0.035, 0.03, 0.02, 0.012, 0.0, -0.01, -0.016, -0.02, -0.022, -0.022])
    sv_, sf_ = G.tube_geo(np.stack([np.zeros(len(zs)), cy_, zs], 1), wx, dy, seg=24, side=(1, 0, 0))
    # sunken temples / cheeks: pinch the sides of the skull a little
    xs = sv_[:, 0]
    zz_ = sv_[:, 2]
    pinch = 1 - 0.18 * np.exp(-((zz_ + 0.0) / 0.035) ** 2) * (sv_[:, 1] > 0)
    sv_[:, 0] = xs * pinch
    G.mesh_obj('cr_skull', sv_, sf_, skin, parent=c.head, subsurf=2)
    bv, bf = G.tube_geo([(-0.07, 0.085, 0.052), (0.0, 0.108, 0.06), (0.07, 0.085, 0.052)], 0.017, seg=10)
    G.mesh_obj('cr_brow', bv, bf, skin, parent=c.head, subsurf=1)
    for s in (-1, 1):
        sv, sf = G.sphere_geo(0.031, 18, 12, rz=0.027)
        G.mesh_obj('cr_socket', sv, sf, mt['socket'], parent=c.head, loc=(s * 0.043, 0.088, 0.025))
        sv, sf = G.sphere_geo(0.0085, 12, 8)
        G.mesh_obj('cr_eye', sv, sf, mt['eye_glow'], parent=c.head, loc=(s * 0.043, 0.112, 0.024))
        cv, cf = G.sphere_geo(0.022, 12, 8, ry=0.04, rz=0.016)
        G.mesh_obj('cr_cheek', cv, cf, skin, parent=c.head, loc=(s * 0.068, 0.07, -0.02))
    # nasal cavity
    nv2, nf2 = G.sphere_geo(0.012, 10, 8, rz=0.02)
    G.mesh_obj('cr_nose', nv2, nf2, mt['socket'], parent=c.head, loc=(0, 0.105, -0.02))
    # upper teeth along a wide arc
    for k in range(17):
        ang = math.radians(-80 + k * 10)
        x = 0.072 * math.sin(ang)
        y = 0.075 * math.cos(ang) + 0.005
        Lt = 0.024 - 0.008 * abs(math.sin(ang))
        tv2, tf2 = G.tube_geo([(x, y, -0.045), (x * 1.01, y + 0.004, -0.045 - Lt)], [0.0048, 0.0004], seg=6)
        G.mesh_obj('cr_tooth', tv2, tf2, mt['teeth'], parent=c.head)
    c.jaw = G.empty('cr_jaw', (0, -0.02, -0.05), parent=c.head)
    c.jaw.rotation_mode = 'XYZ'
    jz = np.array([0.0, -0.03, -0.07, -0.1, -0.115])
    jw = np.array([0.072, 0.07, 0.055, 0.035, 0.012])
    jd = np.array([0.075, 0.075, 0.07, 0.055, 0.02])
    jcy = np.array([0.025, 0.03, 0.04, 0.05, 0.055])
    jv, jf = G.tube_geo(np.stack([np.zeros(5), jcy, jz], 1), jw, jd, seg=18, side=(1, 0, 0))
    jv[:, 2] = np.where(jv[:, 2] > -0.005, jv[:, 2] - 0.0, jv[:, 2])
    G.mesh_obj('cr_jawmesh', jv, jf, skin, parent=c.jaw, subsurf=1)
    for k in range(15):
        ang = math.radians(-70 + k * 10)
        x = 0.062 * math.sin(ang)
        y = 0.07 * math.cos(ang) + 0.045
        Lt = 0.02 - 0.006 * abs(math.sin(ang))
        tv2, tf2 = G.tube_geo([(x, y, -0.002), (x * 1.01, y + 0.003, 0.002 + Lt)], [0.0042, 0.0004], seg=6)
        G.mesh_obj('cr_tooth_l', tv2, tf2, mt['teeth'], parent=c.jaw)
    mv, mf = G.sphere_geo(1.0, 16, 10)
    cav = G.mesh_obj('cr_mouth', mv, mf, mt['socket'], parent=c.head, loc=(0, 0.04, -0.06))
    cav.scale = (0.066, 0.07, 0.03)

    # arms, hands, fingers
    c.arm, c.hand, c.fingers, c.claws = {}, {}, {}, {}
    c.leg, c.toes = {}, {}
    for side in ('L', 'R'):
        c.arm[side] = [seg('cr_uarm_' + side, ARM[0], 0.032, 0.054, taper=0.75, n=20, bulge=0.018, at=0.3),
                       seg('cr_farm_' + side, ARM[1], 0.024, 0.046, taper=0.65, n=20, bulge=0.015, at=0.2)]
        hv2, hf2 = G.rbox_geo((0.095, 0.12, 0.03), 0.014, 1, 3, center=(0, 0.05, 0))
        hob = G.mesh_obj('cr_hand_' + side, hv2, hf2, skin, subsurf=1)
        hob.rotation_mode = 'QUATERNION'
        c.hand[side] = hob
        c.fingers[side] = []
        for k in range(4):
            c.fingers[side].append([seg('cr_f', L, 0.0105 - 0.002 * i, 0.0145 - 0.0025 * i, n=9) for i, L in enumerate(FING)])
        c.leg[side] = [seg('cr_thigh_' + side, LEG[0], 0.042, 0.064, taper=0.65, n=20, bulge=0.026, at=0.28),
                       seg('cr_shin_' + side, LEG[1], 0.026, 0.048, taper=0.7, n=18, bulge=0.014, at=0.22),
                       seg('cr_meta_' + side, META, 0.02, 0.034)]
        c.toes[side] = [[seg('cr_t', L, 0.012, 0.016, n=8) for L in TOE] for _ in range(3)]
    c.prevq = {}
    return c


# ----------------------------------------------------------------------------
# Animation: timeline (frames @30fps)
# ----------------------------------------------------------------------------
F_EYE_OPEN = 9
F_PULL0, F_PULL1 = 24, 50
F_SNAP = 66
F_FLICK0, F_DARK = 78, 106
F_CUT_B, F_CUT_C, F_CUT_D = 121, 176, 211
F_SQUEEZE = 180
F_SWAP = F_SQUEEZE + 4          # lids fully shut -> stylised squeezed-eye shape takes over
F_LUNGE = 272
F_IMPACT = 276

STEPS = {  # limb: [(start, end), ...]
    'RH': [(123, 133), (149, 159), (214, 228)],
    'LH': [(135, 145), (161, 171)],
    'RF': [(128, 138), (154, 164), (232, 246)],
    'LF': [(140, 150), (166, 176)],
}


def crawl_progress(f):
    """0..1 progress of the crawl; surging (unnatural stop-start) between 121 and 178."""
    t = G.clamp01((f - 121) / 57.0)
    s = t - math.sin(2 * math.pi * 4 * t) / (2 * math.pi * 4) * 0.85
    return G.smooth(s) * 0.15 + s * 0.85


def pelvis(f):
    if f < 121:
        p = Vector((0.2, 0.38, 1.12))
        p.z += 0.012 * math.sin(f / FPS * 2 * math.pi / 1.7)
        p.z += 0.02 * G.smooth(G.ramp(f, 108, 120))       # rises: anticipation of crawl
        return p
    a = Vector((0.2, 0.4, 1.14))
    b = Vector((0.32, 1.1, 1.0))
    if f <= 178:
        return a.lerp(b, crawl_progress(f))
    c_ = Vector((0.4, 1.25, 1.0))
    return b.lerp(c_, G.smooth(G.ramp(f, 178, 270)))


def spine_dir(f):
    a = Vector((0.0, 0.4, 0.92))
    b = Vector((0.05, 0.7, 0.71))
    c_ = Vector((0.08, 0.78, 0.62))
    if f < 121:
        return a.normalized()
    if f <= 178:
        return a.lerp(b, crawl_progress(f)).normalized()
    return b.lerp(c_, G.smooth(G.ramp(f, 178, 270))).normalized()


def heading(f):
    d = spine_dir(f)
    h = Vector((d.x, d.y, 0)).normalized()
    return h


def chest(f):
    return pelvis(f) + spine_dir(f) * 0.75


def boy_face_point():
    return BOY_HEAD + Vector((0, 0, 0.12))


def boy_ear_point():
    return BOY_HEAD + Vector((0.16, 0.0, 0.03))


def head_pos(f):
    keys = [(1, Vector((0.12, 0.86, 1.74))), (60, Vector((0.12, 0.87, 1.74))), (F_SNAP + 2, Vector((0.16, 0.9, 1.71))),
            (100, Vector((0.19, 0.95, 1.66))), (121, Vector((0.2, 0.96, 1.66))),
            (178, Vector((0.34, 1.72, 1.3))), (210, Vector((0.45, 1.84, 1.22))),
            (250, Vector((0.6, 1.95, 1.1))), (F_LUNGE, Vector((0.6, 1.97, 1.09))),
            (F_IMPACT, Vector((0.43, 1.93, 1.1))), (LAST_RENDER_FRAME, Vector((0.41, 1.925, 1.1)))]
    if 121 <= f <= 178:
        a, b = keys[4][1], keys[5][1]
        p = a.lerp(b, crawl_progress(f))
    else:
        p = G.keyframes(f, keys, ease=G.smoother)
    # predatory micro jitter
    p += Vector((G.wobble(f / FPS * 3, 1), G.wobble(f / FPS * 3, 2), G.wobble(f / FPS * 3, 3))) * 0.004
    return p


def head_look(f):
    """Head forward vector."""
    hp = head_pos(f)
    away = Vector((-1.0, 0.25, -0.45)).normalized()
    away2 = Vector((-0.95, -0.05, -0.55)).normalized()       # anticipation
    to_boy = (boy_face_point() - hp).normalized()
    if f < 61:
        d = away
    elif f < F_SNAP - 1:
        d = away.lerp(away2, G.smooth(G.ramp(f, 61, F_SNAP - 1)))
    elif f < F_SNAP + 4:
        t = G.ramp(f, F_SNAP - 1, F_SNAP + 4)
        over = (to_boy + (to_boy - away) * 0.18)
        d = away2.lerp(over, t ** 0.6)
    elif f < F_SNAP + 10:
        over = (to_boy + (to_boy - away) * 0.18)
        d = over.lerp(to_boy, G.smooth(G.ramp(f, F_SNAP + 4, F_SNAP + 10)))
    else:
        tgt = boy_face_point() if f < 211 else boy_ear_point()
        d = (tgt - hp).normalized()
        if f >= 211:
            d = (d + Vector((0, 0, -0.25))).normalized()
        if f >= F_LUNGE:   # jump scare: it turns on the viewer
            cam = Vector((-0.22, 1.86, 1.06))
            d = d.lerp((cam - hp).normalized(), G.ease_out_back(G.ramp(f, F_LUNGE, F_IMPACT), 1.2)).normalized()
    return d.normalized()


def head_roll(f):
    r = G.keyframes(f, [(F_SNAP + 8, 0.0), (104, 0.38), (121, 0.4), (178, 0.55), (250, 0.75), (F_IMPACT, 0.62)])
    if F_FLICK0 <= f <= F_DARK + 6:      # twitchy jerks while the light dies
        r += 0.06 * math.copysign(1, math.sin(f * 2.7)) * (1 if (f * 7) % 5 < 2 else 0)
    return r


def jaw_angle(f):
    a = G.keyframes(f, [(F_SNAP + 2, 0.04), (F_SNAP + 6, 0.16), (90, 0.08), (178, 0.1), (230, 0.22), (F_LUNGE, 0.3)])
    if f >= F_LUNGE:
        a = G.lerp(0.3, 1.05, G.ease_out_back(G.ramp(f, F_LUNGE, F_IMPACT), 2.5))
    return a


def limb_offsets(limb, f):
    side = 1 if limb[0] == 'R' else -1
    if limb[1] == 'H':
        lat, fwd = 0.44, 0.62
        if f > 200:
            lat, fwd = 0.38, 0.62
        return side * lat, fwd
    return side * 0.3, -0.05


def plant_at(limb, f):
    p = pelvis(f)
    h = heading(f)
    r = h.cross(Vector((0, 0, 1)))
    lat, fwd = limb_offsets(limb, f)
    q = p + r * lat + h * fwd
    x = min(max(q.x, BED_X - BED_HALF + 0.04), BED_X + BED_HALF - 0.03)
    y = q.y
    return Vector((x, y, surf(x, y)))


def limb_target(limb, f):
    steps = STEPS[limb]
    plants = [plant_at(limb, 1)]
    for (s0, s1) in steps:
        plants.append(plant_at(limb, s1))
    cur = plants[0]
    lift = 0.0
    for i, (s0, s1) in enumerate(steps):
        if f >= s1:
            cur = plants[i + 1]
        elif f > s0:
            t = G.smooth((f - s0) / float(s1 - s0))
            cur = plants[i].lerp(plants[i + 1], t)
            lift = math.sin(math.pi * t)
            break
    return cur, lift


def two_bone(a, t, l1, l2, pole):
    d = t - a
    dist = d.length
    dist = min(dist, (l1 + l2) * 0.999)
    dist = max(dist, abs(l1 - l2) + 1e-3)
    dn = d.normalized()
    t2 = a + dn * dist
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    pv = pole - dn * pole.dot(dn)
    if pv.length < 1e-6:
        pv = Vector((0, 0, 1))
    pv.normalize()
    j = a + dn * x + pv * h
    return j, t2


def place(c, ob, a, b, side=None, stretch=None):
    q = G.seg_quat(a, b, side)
    prev = c.prevq.get(ob.name)
    if prev is not None and prev.dot(q) < 0:
        q.negate()
    c.prevq[ob.name] = q.copy()
    ob.location = a
    ob.rotation_quaternion = q
    if stretch is not None:
        ob.scale = (1, 1, stretch)


def chain(base, d0, up, lengths, curls, splay_axis=None):
    """Return joint positions of a finger/toe chain curling around (d x up)."""
    pts = [base]
    d = d0.normalized()
    ax = d.cross(up).normalized()
    for L, cu in zip(lengths, curls):
        d = (Quaternion(ax, -cu) @ d).normalized()
        pts.append(pts[-1] + d * L)
    return pts


def pose_creature(c, f):
    P = pelvis(f)
    sd = spine_dir(f)
    C = P + sd * 0.75
    h = heading(f)
    up = Vector((0, 0, 1))
    right = h.cross(up).normalized()
    # breathing (ribcage)
    breath = 1.0 + 0.025 * math.sin(f / FPS * 2 * math.pi / 1.7)
    place(c, c.torso, P, C, side=right)
    c.torso.scale = (breath, breath, 1.0)
    belly = sd.cross(right).normalized()       # local +Y of torso
    # head
    H = head_pos(f)
    fwd = head_look(f)
    hr = fwd.cross(up).normalized()
    hu = hr.cross(fwd).normalized()
    q = G.basis_quat(hr, fwd, hu)
    q = Quaternion(fwd, head_roll(f)) @ q
    prev = c.prevq.get('head')
    if prev is not None and prev.dot(q) < 0:
        q.negate()
    c.prevq['head'] = q.copy()
    c.head.location = H
    c.head.rotation_quaternion = q
    c.jaw.rotation_euler = (-jaw_angle(f), 0, 0)
    hu_r = q @ Vector((0, 0, 1))
    hf_r = q @ Vector((0, 1, 0))
    # neck
    nb = C + sd * 0.02 + belly * 0.04
    hb = H - hf_r * 0.05 - hu_r * 0.11
    mid = (nb + hb) / 2 + up * 0.06 - belly * 0.02
    place(c, c.neck[0], nb, mid, stretch=(mid - nb).length / 0.2)
    place(c, c.neck[1], mid, hb, stretch=(hb - mid).length / 0.2)
    # arms
    for side, sgn in (('L', -1), ('R', 1)):
        sh = C + right * sgn * 0.2 - sd * 0.05 - belly * 0.02
        tgt, lift = limb_target(side + 'H', f)
        wrist = tgt + up * (0.035 + 0.3 * lift) - h * 0.03 * lift
        pole = right * sgn * 0.75 + up * 0.55 - h * 0.6
        elbow, wrist2 = two_bone(sh, wrist, ARM[0], ARM[1], pole)
        place(c, c.arm[side][0], sh, elbow)
        place(c, c.arm[side][1], elbow, wrist2)
        hdir = (h + right * sgn * 0.35).normalized()
        if lift > 0:
            hdir = (hdir - up * 0.6 * lift).normalized()
        hup = (up - hdir * up.dot(hdir)).normalized()
        hq = G.basis_quat(hdir.cross(hup).normalized(), hdir, hup)
        prev = c.prevq.get(c.hand[side].name)
        if prev is not None and prev.dot(hq) < 0:
            hq.negate()
        c.prevq[c.hand[side].name] = hq.copy()
        c.hand[side].location = wrist2
        c.hand[side].rotation_quaternion = hq
        for k, fing in enumerate(c.fingers[side]):
            spl = (k - 1.5) * 0.28
            fd = Quaternion(hup, -spl * sgn) @ hdir
            kn = wrist2 + hdir * 0.1 + hdir.cross(hup).normalized() * (k - 1.5) * 0.02 * -sgn
            tw = 0.12 * G.wobble(f / FPS * 1.3, k + (5 if side == 'R' else 0))
            if lift > 0:
                curls = (0.5 * lift + 0.2, 0.7 * lift + 0.3, 0.5 * lift + 0.3)
            else:
                curls = (0.32 + tw, 0.5 + tw, 0.42 + tw * 0.5)
            if f >= F_LUNGE and side == 'R':
                curls = tuple(cc + 0.4 * G.ramp(f, F_LUNGE, F_IMPACT) for cc in curls)
            pts = chain(kn, fd, hup, FING, curls)
            for i in range(3):
                place(c, fing[i], pts[i], pts[i + 1])
    # legs
    for side, sgn in (('L', -1), ('R', 1)):
        hip = P + right * sgn * 0.12
        toe, lift = limb_target(side + 'F', f)
        ankle = toe - h * 0.1 + up * 0.24 + up * 0.22 * lift
        toe2 = toe + up * 0.22 * lift
        pole = right * sgn * 1.0 + up * 0.6 + h * 0.45
        knee, ankle2 = two_bone(hip, ankle, LEG[0], LEG[1], pole)
        place(c, c.leg[side][0], hip, knee)
        place(c, c.leg[side][1], knee, ankle2)
        place(c, c.leg[side][2], ankle2, toe2)
        tdir = (toe2 - ankle2)
        tdir.z = 0
        tdir = (tdir.normalized() + h).normalized()
        for k, toes in enumerate(c.toes[side]):
            spl = (k - 1) * 0.35
            td = Quaternion(up, spl) @ tdir
            pts = chain(toe2, td, up, TOE, (0.25 + 0.3 * lift, 0.45))
            for i in range(2):
                place(c, toes[i], pts[i], pts[i + 1])


# ---- boy expressions ---------------------------------------------------------
def boy_state(f):
    st = {}
    # upper lid angle (deg): +90 closed, ~-50 wide open
    if f < F_EYE_OPEN:
        up = 18 + 1.5 * G.wobble(f / FPS * 5, 3)          # restless closed lid
    elif f < F_SQUEEZE:
        t = G.ramp(f, F_EYE_OPEN, F_EYE_OPEN + 5)
        up = G.lerp(18, -52, G.ease_out_back(t, 1.4))
        if F_EYE_OPEN + 50 < f < F_EYE_OPEN + 54:     # one terrified blink
            up = G.lerp(-52, 16, math.sin(math.pi * (f - F_EYE_OPEN - 50) / 4))
    else:
        up = G.lerp(-52, 30, G.ease_out_back(G.ramp(f, F_SQUEEZE, F_SQUEEZE + 5), 1.2))
    lo = 38 if F_EYE_OPEN <= f < F_SQUEEZE else 12
    if f < F_EYE_OPEN:
        lo = 18
    if F_EYE_OPEN <= f < F_EYE_OPEN + 4:
        lo = G.lerp(18, 38, G.ramp(f, F_EYE_OPEN, F_EYE_OPEN + 4))
    if f >= F_SQUEEZE:
        lo = G.lerp(38, 0, G.smooth(G.ramp(f, F_SQUEEZE, F_SQUEEZE + 4)))
    # trembling of squeezed lids
    if f >= F_SQUEEZE + 4:
        up += 3 * G.wobble(f / FPS * 6, 4)
        lo += 2 * G.wobble(f / FPS * 6, 5)
    st['lid_u'] = up
    st['lid_l'] = lo
    # gaze: rotation about X (+ = toward feet), about Z (side)
    look_down = G.smooth(G.ramp(f, 18, 22)) * 0.5 + 0.08 * G.wobble(f / FPS * 2.5, 6) * (f > 22)
    side = -0.12 * G.smooth(G.ramp(f, 18, 22)) + 0.06 * G.wobble(f / FPS * 3.1, 7) * (f > 22)
    st['gaze'] = (look_down, side)
    st['pupil'] = 0.78 if f < 28 else G.lerp(0.78, 1.18, G.smooth(G.ramp(f, 28, 60)))
    # brows: (raise, inner tilt)
    if f < F_EYE_OPEN:
        br = (0.0, 0.0)
    elif f < F_SQUEEZE:
        k = G.smooth(G.ramp(f, F_EYE_OPEN, F_EYE_OPEN + 4))
        br = (0.012 * k, 0.32 * k)
    else:
        k = G.smooth(G.ramp(f, F_SQUEEZE, F_SQUEEZE + 4))
        br = (G.lerp(0.012, -0.008, k), G.lerp(0.32, -0.3, k))
    st['brow'] = br
    # mouth (sx, sz)
    if f < F_EYE_OPEN + 2:
        m = (1.0, 0.25)
    elif f < F_SQUEEZE:
        k = G.smooth(G.ramp(f, F_EYE_OPEN + 2, F_EYE_OPEN + 10))
        m = (G.lerp(1.0, 0.62, k), G.lerp(0.25, 1.15, k) + 0.12 * G.wobble(f / FPS * 7, 8))
    else:
        k = G.smooth(G.ramp(f, F_SQUEEZE, F_SQUEEZE + 5))
        m = (G.lerp(0.62, 1.25, k), G.lerp(1.15, 0.22, k) + 0.05 * G.wobble(f / FPS * 9, 9))
    st['mouth'] = m
    # head tremble amplitude (rad)
    amp = 0.004 + 0.01 * G.ramp(f, 150, 240)
    st['tremble'] = (amp * G.wobble(f / FPS * 9, 10), amp * G.wobble(f / FPS * 11, 11), amp * 0.6 * G.wobble(f / FPS * 8, 12))
    if F_SQUEEZE <= f:
        st['tremble'] = tuple(x * 1.6 for x in st['tremble'])
    # grip 0..1
    st['grip'] = G.smooth(G.ramp(f, F_SQUEEZE + 2, F_SQUEEZE + 10))
    # breathing rate rises
    rate = 0.9 if f < 60 else (1.8 if f < F_SQUEEZE else 2.6)
    st['breath'] = 0.5 + 0.5 * math.sin(f / FPS * 2 * math.pi * rate)
    return st


def pose_boy(b, f, blanket):
    st = boy_state(f)
    tx, ty, tz = st['tremble']
    b.head.rotation_quaternion = Euler((tx, ty, tz)).to_quaternion() @ b.head_rest
    for i in range(2):
        b.lid_u[i].rotation_euler = (math.radians(st['lid_u']), 0, 0)
        b.lid_l[i].rotation_euler = (math.radians(st['lid_l']), 0, 0)
        b.eyes[i].rotation_euler = (st['gaze'][0], 0, st['gaze'][1])
        p = st['pupil']
        b.pupils[i].scale = (p, 1.0, p)
        s = -1 if i == 0 else 1
        raise_, tilt = st['brow']
        b.brows[i].location = b.brow_rest[i] + Vector((0, 0, raise_))
        b.brows[i].rotation_euler = (0, s * tilt, 0)
    sx, sz = st['mouth']
    b.mouth.scale = (0.04 * sx, 0.012, 0.012 * sz)
    g = st['grip']
    for i, hand in enumerate(b.hands):
        s = -1 if i == 0 else 1
        trem = 0.003 * G.wobble(f / FPS * 10, 20 + i) * (1 + 2 * g)
        hand.location = b.hand_rest[i] + Vector((0, 0.03 * g, 0.03 * g + trem))
        e = b.hand_rot_rest[i]
        hand.rotation_euler = (e.x - 0.25 * g, e.y, e.z)
        for k1, k2 in b.fingers[i]:
            k1.rotation_euler = (math.radians(-(62 + 30 * g)), 0, 0)
            k2.rotation_euler = (math.radians(-(55 + 35 * g)), 0, 0)
    kb = blanket.data.shape_keys.key_blocks
    kb['pull'].value = g
    kb['breath'].value = st['breath']


# ----------------------------------------------------------------------------
# Lights, cameras
# ----------------------------------------------------------------------------
def build_lights():
    s = bpy.context.scene
    w = bpy.data.worlds.new('world')
    s.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.006, 0.008, 0.016, 1)
    bg.inputs['Strength'].default_value = 1.0
    out = w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    L = {}
    sd = bpy.data.lights.new('moon', 'SUN')
    sd.energy = 2.2
    sd.color = (0.55, 0.68, 1.0)
    sd.angle = math.radians(0.8)
    so = bpy.data.objects.new('moon_sun', sd)
    G.link(so)
    so.rotation_mode = 'QUATERNION'
    so.rotation_quaternion = MOON_DIR.to_track_quat('-Z', 'Y')
    L['sun'] = sd
    ad = bpy.data.lights.new('window_fill', 'AREA')
    ad.shape = 'RECTANGLE'
    ad.size, ad.size_y = 1.1, 1.2
    ad.energy = 10.0
    ad.color = (0.45, 0.58, 1.0)
    ao = bpy.data.objects.new('window_fill', ad)
    G.link(ao)
    ao.location = (0.0, -2.36, 1.55)
    ao.rotation_euler = (math.pi / 2, 0, 0)
    L['fill'] = ad
    # cinematic cheat lights (animated per shot)
    kd = bpy.data.lights.new('face_kicker', 'AREA')
    kd.size = 0.35
    kd.energy = 0.0
    kd.color = (0.5, 0.62, 1.0)
    ko = bpy.data.objects.new('face_kicker', kd)
    G.link(ko)
    ko.location = (0.55, 1.35, 1.55)
    ko.rotation_mode = 'QUATERNION'
    ko.rotation_quaternion = (boy_face_point() - Vector(ko.location)).to_track_quat('-Z', 'Y')
    L['kicker'] = kd
    lk = bpy.data.lights.new('lamp_key', 'SPOT')
    lk.spot_size = math.radians(38)
    lk.spot_blend = 0.6
    lk.shadow_soft_size = 0.08
    lk.energy = 14.0
    lk.color = (1.0, 0.6, 0.32)
    lko = bpy.data.objects.new('lamp_key', lk)
    G.link(lko)
    lko.location = (0.82, 2.02, 1.38)
    lko.rotation_mode = 'QUATERNION'
    lko.rotation_quaternion = (Vector((0.2, 1.8, 0.85)) - Vector(lko.location)).to_track_quat('-Z', 'Y')
    L['lamp_key'] = lk
    rd = bpy.data.lights.new('rim', 'AREA')
    rd.size = 0.8
    rd.energy = 0.0
    rd.color = (0.5, 0.62, 1.0)
    ro = bpy.data.objects.new('rim', rd)
    G.link(ro)
    ro.location = (0.5, -0.2, 1.35)
    ro.rotation_mode = 'QUATERNION'
    ro.rotation_quaternion = (Vector((0.3, 1.5, 1.4)) - Vector(ro.location)).to_track_quat('-Z', 'Y')
    rd.spread = math.radians(40)
    L['rim'] = rd
    return L


def build_beams(mt):
    panes = [(-0.51, -0.025, 0.99, 1.53), (0.025, 0.51, 0.99, 1.53), (-0.51, -0.025, 1.58, 2.11), (0.025, 0.51, 1.58, 2.11)]
    Lb = 4.2
    for i, (x0, x1, z0, z1) in enumerate(panes):
        y = -2.45
        corners = [Vector((x0, y, z0)), Vector((x1, y, z0)), Vector((x1, y, z1)), Vector((x0, y, z1))]
        o = sum(corners, Vector()) / 4
        loc = [cc - o for cc in corners]
        q = MOON_DIR.to_track_quat('Z', 'Y')
        qi = q.inverted()
        local = [qi @ v for v in loc]
        verts = [tuple(v) for v in local] + [tuple(v + Vector((0, 0, Lb))) for v in local]
        faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        ob = G.mesh_obj('beam%d' % i, verts, faces, mt['beam'], smooth=False)
        ob.location = o
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = q
        ob.visible_shadow = False
    # dust motes drifting in the moonbeam
    rng = np.random.default_rng(5)
    motes = []
    for i in range(46):
        t = rng.uniform(0.3, 3.6)
        p = Vector((rng.uniform(-0.5, 0.5), -2.45, rng.uniform(1.0, 2.1))) + MOON_DIR * t
        sv, sf = G.sphere_geo(rng.uniform(0.0012, 0.0024), 8, 6)
        m = G.mesh_obj('mote', sv, sf, mt['mote'], loc=p)
        m.visible_shadow = False
        motes.append((m, p, Vector(rng.normal(0, 1, 3)) * 0.02, rng.uniform(0, 6)))
    return motes


class Cam:
    pass


def make_cam(name, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'AUTO'
    cd.sensor_width = 36
    cd.clip_start = 0.01
    cd.clip_end = 60
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 2.8
    co = bpy.data.objects.new(name, cd)
    G.link(co)
    co.rotation_mode = 'QUATERNION'
    return co


def shake(f, amp, speed=1.0, seed=0):
    t = f / FPS * speed
    return Vector((G.wobble(t, seed + 1), G.wobble(t, seed + 2), G.wobble(t, seed + 3))) * amp


def eye_world(b):
    return b.eyes[0].matrix_world.translation.copy()


def camera_state(f, b):
    """Return (camera name, position, target, up, lens, fstop, focus point, roll)."""
    eye = EYE_L
    if f < F_CUT_B:
        ecu_pos = eye + Vector((-0.012, -0.03, 0.2))
        wide_pos = Vector((0.04, 2.34, 1.86))
        wide_tgt = Vector((0.28, 0.75, 0.8))
        if f <= F_PULL0:
            k = G.ramp(f, 1, F_PULL0)
            pos = ecu_pos + Vector((0, 0, 0.02 * (1 - k)))
            tgt = eye.copy()
            up = Vector((0, 1, 0))
            lens = 52.0
            focus = eye
            fst = 6.0
        else:
            t = G.ease_in_out(G.ramp(f, F_PULL0, F_PULL1), 3.2)
            ctrl = Vector((0.05, 2.12, 1.5))
            pos = (1 - t) ** 2 * ecu_pos + 2 * (1 - t) * t * ctrl + t * t * wide_pos
            tgt = eye.lerp(wide_tgt, G.smooth(t * 1.15))
            up = Vector((0, 1, 0)).lerp(Vector((0, 0, 1)), G.smooth(t * 1.3)).normalized()
            lens = G.lerp(52.0, 19.0, t)
            focus = eye.lerp(head_pos(f), G.smooth(t))
            fst = G.lerp(6.0, 4.0, t)
            if f > F_PULL1:
                k = G.ramp(f, F_PULL1, F_CUT_B)
                pos = wide_pos + (wide_tgt - wide_pos).normalized() * 0.22 * G.smooth(k)
                tgt = wide_tgt + Vector((0, 0, 0.05)) * k
                up = Vector((0, 0, 1))
                lens = G.lerp(19.0, 21.5, k)
                focus = head_pos(f)
                fst = 4.0
        jolt = shake(f, 0.012, 9, 40) * math.exp(-max(0, f - F_SNAP) / 4.0) * (f >= F_SNAP)
        pos = pos + shake(f, 0.004, 0.7, 1) + jolt
        return 'camA', pos, tgt, up, lens, fst, focus, 0.0
    if f < F_CUT_C:
        k = G.ramp(f, F_CUT_B, F_CUT_C)
        pos = Vector((-0.27, 1.98, 0.74)).lerp(Vector((-0.24, 1.94, 0.71)), G.smooth(k))
        hp = head_pos(f)
        tgt = Vector((0.15, 0.6, 1.25)).lerp(hp, 0.45)
        pos = pos + shake(f, 0.006, 1.2, 7)
        return 'camB', pos, tgt, Vector((0, 0, 1)), 18.0, 3.2, hp, math.radians(-6)
    if f < F_CUT_D:
        k = G.ramp(f, F_CUT_C, F_CUT_D)
        face = BOY_HEAD + Vector((0.0, 0.0, 0.1))
        pos = Vector((0.03, 1.63, 1.5)).lerp(Vector((0.05, 1.66, 1.43)), G.smooth(k))
        tgt = Vector((0.2, 1.83, 0.8))
        pos = pos + shake(f, 0.004, 1.5, 11)
        return 'camC', pos, tgt, Vector((0, 1, 0)), 33.0, 4.0, face, math.radians(3)
    k = G.ramp(f, F_CUT_D, F_IMPACT)
    face = BOY_HEAD + Vector((-0.04, -0.03, 0.12))
    mouth = head_pos(f) + head_look(f) * 0.12
    face = face.lerp(mouth, G.smooth(G.ramp(f, 248, 262)))
    pos = Vector((-0.3, 1.84, 1.09)).lerp(Vector((-0.22, 1.86, 1.06)), G.smooth(k))
    tgt = Vector((0.4, 1.98, 1.0))
    amp = 0.002 + 0.006 * k
    if f >= F_LUNGE:
        amp += 0.01 * G.ramp(f, F_LUNGE, F_IMPACT)
    pos = pos + shake(f, amp, 3.0, 15)
    return 'camD', pos, tgt, Vector((0, 0, 1)), 36.0, 3.5, face, math.radians(-7)


EYE_L = None


def lamp_level(f):
    if f < F_FLICK0:
        return 1.0
    pattern = {78: 0.35, 79: 0.3, 80: 1.0, 81: 1.0, 82: 0.05, 83: 0.08, 84: 0.9, 85: 0.95, 86: 0.85, 87: 0.0,
               88: 0.6, 89: 0.1, 90: 0.12, 91: 1.0, 92: 1.0, 93: 0.95, 94: 1.0, 95: 0.2, 96: 0.0, 97: 0.7,
               98: 0.65, 99: 0.0, 100: 0.45, 101: 0.0, 102: 0.0, 103: 0.0, 104: 1.25, 105: 0.25}
    return pattern.get(f, 0.0)


# ----------------------------------------------------------------------------
# Keyframing everything
# ----------------------------------------------------------------------------
def bake(scene, b, c, blanket, cams, L, lamp, motes, frames):
    t0 = time.time()
    lamp_light, clock_light = lamp
    for f in frames:
        scene.frame_set(f)   # evaluate wave modifiers etc.
        pose_boy(b, f, blanket)
        for ob in [b.head] + b.lid_u + b.lid_l + b.eyes + b.pupils + b.brows + [b.mouth] + b.hands:
            ob.keyframe_insert('rotation_quaternion' if ob.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('scale', frame=f)
        for fl in b.fingers:
            for k1, k2 in fl:
                k1.keyframe_insert('rotation_euler', frame=f)
                k2.keyframe_insert('rotation_euler', frame=f)
        kb = blanket.data.shape_keys.key_blocks
        kb['pull'].keyframe_insert('value', frame=f)
        kb['breath'].keyframe_insert('value', frame=f)
        pose_creature(c, f)
        for ob in c.all_objs:
            ob.keyframe_insert('location', frame=f)
            ob.keyframe_insert('rotation_quaternion', frame=f)
        c.torso.keyframe_insert('scale', frame=f)
        for n_ in c.neck:
            n_.keyframe_insert('scale', frame=f)
        c.jaw.keyframe_insert('rotation_euler', frame=f)
        # cameras
        name, pos, tgt, up, lens, fst, focus, roll = camera_state(f, b)
        co = cams[name]
        co.location = pos
        co.rotation_quaternion = G.look_quat(pos, tgt, up, roll)
        co.data.lens = lens
        co.data.dof.aperture_fstop = fst
        co.data.dof.focus_distance = max(0.05, (Vector(focus) - pos).length)
        co.keyframe_insert('location', frame=f)
        co.keyframe_insert('rotation_quaternion', frame=f)
        co.data.keyframe_insert('lens', frame=f)
        co.data.dof.keyframe_insert('aperture_fstop', frame=f)
        co.data.dof.keyframe_insert('focus_distance', frame=f)
        # lights
        lv = lamp_level(f)
        lamp_light.energy = 13.0 * lv
        L['lamp_key'].energy = 14.0 * lv
        L['lamp_key'].keyframe_insert('energy', frame=f)
        lamp_light.keyframe_insert('energy', frame=f)
        bulb = bpy.data.materials['bulb'].node_tree.nodes['Emission']
        bulb.inputs['Strength'].default_value = 30.0 * lv
        bulb.inputs['Strength'].keyframe_insert('default_value', frame=f)
        shp = bpy.data.materials['lampshade'].node_tree.nodes['Principled BSDF']
        shp.inputs['Emission Strength'].default_value = 1.6 * lv
        shp.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        kick = 0.0
        if f >= F_CUT_C:
            kick = 0.55 if f < F_CUT_D else 0.7 + 2.2 * G.smooth(G.ramp(f, F_LUNGE + 1, F_IMPACT))
        L['kicker'].energy = kick
        L['kicker'].keyframe_insert('energy', frame=f)
        ko = bpy.data.objects['face_kicker']
        if f >= F_CUT_D:
            ko.location = (-0.32, 1.7, 1.45)
            aim = Vector((0.45, 1.97, 1.0))
        else:
            ko.location = (0.55, 1.35, 1.55)
            aim = boy_face_point()
        ko.rotation_quaternion = (aim - Vector(ko.location)).to_track_quat('-Z', 'Y')
        ko.keyframe_insert('location', frame=f)
        ko.keyframe_insert('rotation_quaternion', frame=f)
        L['rim'].energy = 14.0 if F_CUT_B <= f < F_CUT_C else (10.0 if f >= F_DARK else 4.0)
        L['rim'].keyframe_insert('energy', frame=f)
        glow = bpy.data.materials['eye_glow'].node_tree.nodes['Emission']
        glow.inputs['Strength'].default_value = 40.0 + 160.0 * G.smooth(G.ramp(f, F_LUNGE + 1, F_IMPACT))
        glow.inputs['Strength'].keyframe_insert('default_value', frame=f)
        # motes
        for m, p0, vel, ph in motes:
            tt = f / FPS
            m.location = p0 + vel * tt + Vector((0.004 * math.sin(tt * 1.3 + ph), 0, 0.006 * math.sin(tt * 0.9 + ph)))
            m.keyframe_insert('location', frame=f)
    for ob in b.eye_parts + b.covers:
        is_cover = ob in b.covers
        for fr, shut in ((1, False), (F_SWAP - 1, False), (F_SWAP, True)):
            ob.hide_render = (not shut) if is_cover else shut
            ob.keyframe_insert('hide_render', frame=fr)
    print('[bake] %d frames in %.1fs' % (len(frames), time.time() - t0), flush=True)


def setup_render(scene, scale, samples, motion_blur=True):
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x = 1080
    r.resolution_y = 1920
    r.resolution_percentage = int(round(scale * 100))
    r.use_persistent_data = True
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = 0.45
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_depth = '16'
    r.image_settings.color_mode = 'RGB'
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_prefilter = 'ACCURATE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except Exception as e:
        print('denoiser opt', e)
    cy.max_bounces = 6
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 3
    cy.transmission_bounces = 4
    cy.transparent_max_bounces = 12
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = 6.0
    cy.blur_glossy = 1.0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    try:
        cy.use_light_tree = True
    except Exception:
        pass
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - High Contrast'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    r.film_transparent = False
    r.threads_mode = 'AUTO'


EXPOSURE = {'camA': 0.85, 'camB': 1.0, 'camC': 0.1, 'camD': 0.15}


def build_all():
    scene = reset()
    mt = make_materials()
    build_room(mt)
    build_bed(mt)
    lamp = build_nightstand(mt)
    b = build_boy(mt)
    c = build_creature(mt)
    c.all_objs = [c.torso, c.head] + c.neck
    for s in ('L', 'R'):
        c.all_objs += c.arm[s] + [c.hand[s]] + c.leg[s]
        for fl in c.fingers[s]:
            c.all_objs += fl
        for tl in c.toes[s]:
            c.all_objs += tl
    L = build_lights()
    motes = build_beams(mt)
    cams = {n: make_cam(n, 35) for n in ('camA', 'camB', 'camC', 'camD')}
    blanket = bpy.data.objects['blanket']
    bpy.context.view_layer.update()
    global EYE_L
    EYE_L = b.eyes[0].matrix_world.translation.copy()
    return scene, mt, b, c, L, lamp, motes, cams, blanket


def cam_for(f):
    if f < F_CUT_B:
        return 'camA'
    if f < F_CUT_C:
        return 'camB'
    if f < F_CUT_D:
        return 'camC'
    return 'camD'


def parse_frames(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b_ = part.split('-')
            step = 1
            if ':' in b_:
                b_, step = b_.split(':')
            out += list(range(int(a), int(b_) + 1, int(step)))
        else:
            out.append(int(part))
    return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', default='1-279')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--samples', type=int, default=24)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..', 'render', 'frames'))
    ap.add_argument('--skip-existing', action='store_true')
    ap.add_argument('--no-blur', action='store_true')
    ap.add_argument('--save-blend', default='')
    ap.add_argument('--fast-gi', action='store_true', help='cheaper light bounces (final-render speed mode)')
    a = ap.parse_args(argv)
    frames = parse_frames(a.frames)
    t0 = time.time()
    scene, mt, b, c, L, lamp, motes, cams, blanket = build_all()
    print('[build] %.1fs' % (time.time() - t0), flush=True)
    # bake the whole animation once so motion blur sees neighbouring frames
    bake(scene, b, c, blanket, cams, L, lamp, motes, list(range(1, LAST_RENDER_FRAME + 1)))
    setup_render(scene, a.scale, a.samples, not a.no_blur)
    if a.fast_gi:
        cy = scene.cycles
        cy.max_bounces = 4
        cy.diffuse_bounces = 2
        cy.glossy_bounces = 1
        cy.transmission_bounces = 2
        cy.transparent_max_bounces = 8
        cy.adaptive_threshold = 0.04
        cy.use_fast_gi = True
        cy.fast_gi_method = 'REPLACE'
        scene.world.light_settings.distance = 0.6
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
    os.makedirs(a.out, exist_ok=True)
    for f in frames:
        fp = os.path.join(a.out, 'f%04d.png' % f)
        if a.skip_existing and os.path.exists(fp):
            continue
        t1 = time.time()
        scene.frame_set(f)
        cn = cam_for(f)
        scene.camera = cams[cn]
        scene.view_settings.exposure = EXPOSURE[cn]
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        print('[render] frame %d (%s) %.1fs' % (f, cn, time.time() - t1), flush=True)
    print('[done] total %.1fs' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
