"""Bedroom location (V2). Built from V1's procedural room/bed/blanket/nightstand generators
(extracted verbatim, then adapted): animated 7-segment clock, personal belongings, hallway practical,
V2 boy-sized blanket body. No beam meshes (atmosphere moved to compositing).
"""
import math
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
from . import geo as G
from . import materials as M

FPS = 30
BED_X = 0.2
BED_HALF = 0.52
FOOT_Y = 0.30
HEAD_Y = 2.33
MAT_TOP = 0.55
BLANKET_EDGE_Y = 1.58          # fold sits mid-chest so the gripping hands read on top of it
MOON_DIR = Vector((0.12, 0.96, -0.25)).normalized()
CLOCK = {}

def plateau(d, w, soft):
    return 1.0 / (1.0 + np.exp((np.abs(d) - w) / soft))


def body_height(x, y):
    """Height of the V2 boy's body above the mattress, as felt through the blanket."""
    torso = 0.27 * plateau(x - BED_X, 0.19, 0.035) * plateau(y - 1.58, 0.21, 0.05)
    arms = 0.20 * (plateau(x - (BED_X - 0.23), 0.05, 0.03) + plateau(x - (BED_X + 0.23), 0.05, 0.03)) * plateau(y - 1.58, 0.17, 0.05)
    legs = 0.16 * (plateau(x - (BED_X - 0.088), 0.07, 0.03) + plateau(x - (BED_X + 0.088), 0.07, 0.03))
    legs = np.minimum(legs, 0.17) * plateau(y - 1.08, 0.24, 0.05)
    feet = 0.09 * plateau(y - 0.86, 0.06, 0.03) * plateau(x - BED_X, 0.15, 0.03)
    return np.maximum(np.maximum(np.maximum(torso, arms), legs), legs + feet)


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
    mt['digit'] = M.emission('digit', (1.0, 0.05, 0.02), 14.0)[0]
    mt['digit'].cycles.emission_sampling = 'NONE'
    mt['digit_off'] = M.principled('digit_off', (0.05, 0.004, 0.003), 0.4)[0]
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
    box('hall_wall', 2.6, 2.7, -2.0, 0.2, 0.0, 2.6, mt['wall'])
    box('hall_ceiling', 1.95, 2.7, -2.0, 0.2, 2.6, 2.7, mt['ceiling'])
    box('hall_floor', 1.95, 2.7, -2.0, 0.2, -0.05, 0.0, mt['floor'])
    CLOCK['door_hinge'] = hinge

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
    hands = [np.array([BED_X - 0.11, BLANKET_EDGE_Y - 0.03]), np.array([BED_X + 0.12, BLANKET_EDGE_Y - 0.03])]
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
    br[:, 2] += 0.018 * plateau(co[:, 0] - BED_X, 0.18, 0.04) * plateau(co[:, 1] - 1.58, 0.2, 0.06)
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
    segs = {'a': (0, 1, 0.9, 0.12), 'b': (1, 0.5, 0.12, 0.8), 'c': (1, -0.5, 0.12, 0.8), 'd': (0, -1, 0.9, 0.12),
            'e': (-1, -0.5, 0.12, 0.8), 'f': (-1, 0.5, 0.12, 0.8), 'g': (0, 0, 0.9, 0.12)}
    dw, dh = 0.011, 0.016
    CLOCK['segs'] = {}
    for i in range(4):
        x0 = -0.045 + i * 0.03 + (0.008 if i > 1 else 0)
        for sname, (sx_, sz_, w_, h_) in segs.items():
            size = (w_ * dw * 2, 0.002, h_ * dh)
            loc = (x0 + sx_ * dw, -0.0415, 0.042 + sz_ * dh)
            G.rbox('digit_ghost', size, 0.0008, mt['digit_off'], loc=(loc[0], loc[1] + 0.0004, loc[2]), parent=clock)
            CLOCK['segs'][(i, sname)] = G.rbox('digit', size, 0.0008, mt['digit'], loc=loc, parent=clock)
    for zz in (0.006, -0.006):
        G.rbox('digit_colon', (0.004, 0.002, 0.004), 0.001, mt['digit'], loc=(0.0, -0.0415, 0.042 + zz), parent=clock)
    CLOCK['root'] = clock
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


SEVEN = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc',
         '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', ' ': ''}


def set_clock(text, frame=None):
    """text: 4 chars, e.g. '1159' -> 11:59. Keys hide_render when frame is given."""
    for i, ch in enumerate(text):
        on = SEVEN[ch]
        for sname in 'abcdefg':
            ob = CLOCK['segs'][(i, sname)]
            ob.hide_render = sname not in on
            if frame is not None:
                ob.keyframe_insert('hide_render', frame=frame)


def build_belongings(mt):
    """Lived-in details that support the story: a kid's room, not a set."""
    # two original posters (procedural): a rocket-and-planet and a pixel creeper-free 'level map'
    for name, x0, cols in (('poster_space', -1.2, ((0.03, 0.05, 0.14), (0.75, 0.35, 0.08), (0.8, 0.8, 0.75))),
                           ('poster_game', 0.95, ((0.05, 0.12, 0.06), (0.75, 0.62, 0.1), (0.1, 0.35, 0.6)))):
        m, nt, p = M.principled(name, cols[0], 0.8)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        wv = nt.nodes.new('ShaderNodeTexWave')
        wv.inputs['Scale'].default_value = 3.0
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 6.0
        nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
        r = M.ramp_node(nt, [(0.0, cols[0]), (0.45, cols[0]), (0.5, cols[1]), (0.8, cols[2]), (1.0, cols[2])])
        mx = nt.nodes.new('ShaderNodeMath')
        mx.operation = 'MULTIPLY'
        nt.links.new(wv.outputs['Fac'], mx.inputs[0])
        nt.links.new(vor.outputs['Distance'], mx.inputs[1])
        nt.links.new(mx.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs['Base Color'])
        G.rbox(name, (0.42, 0.01, 0.58), 0.003, m, loc=(x0, 2.39, 1.62), nf=1, nr=2)
        G.rbox(name + '_frame', (0.45, 0.008, 0.61), 0.004, mt['wood_dark'], loc=(x0, 2.395, 1.62), nf=1, nr=2)
    # books on the shelf
    rng = np.random.default_rng(11)
    y = -0.85
    for i in range(9):
        w = rng.uniform(0.025, 0.045)
        h = rng.uniform(0.16, 0.22)
        col = [(0.35, 0.05, 0.04), (0.05, 0.12, 0.3), (0.5, 0.4, 0.12), (0.08, 0.2, 0.1)][i % 4]
        m = M.principled('book%d' % i, col, 0.6)[0]
        G.rbox('book', (0.16, w, h), 0.004, m, loc=(-1.7, y + w / 2, 1.38 + h / 2), rot=(0.06 if i == 8 else 0, 0, 0), nf=1, nr=2)
        y += w + 0.004
    # backpack slumped by the wall near the door
    bp = M.fabric('backpack', (0.32, 0.07, 0.05), sheen=0.5, scale=500.0, strength=0.1)
    G.rbox('backpack', (0.3, 0.17, 0.38), 0.07, bp, loc=(1.6, 0.35, 0.19), rot=(0.12, 0, 0.3), nf=2, nr=3)
    G.rbox('backpack_pocket', (0.22, 0.06, 0.16), 0.04, bp, loc=(1.56, 0.25, 0.14), rot=(0.12, 0, 0.3), nf=1, nr=3)
    # sneakers kicked off beside the bed
    sk = M.principled('sneaker', (0.75, 0.75, 0.72), 0.55)[0]
    sole = M.principled('sole', (0.12, 0.12, 0.13), 0.7)[0]
    for (x, y_, rz) in ((-0.55, 1.15, 0.4), (-0.48, 0.92, -0.9)):
        G.rbox('sneaker', (0.1, 0.24, 0.09), 0.035, sk, loc=(x, y_, 0.055), rot=(0, 0, rz), nf=1, nr=3)
        G.rbox('sneaker_sole', (0.105, 0.25, 0.025), 0.01, sole, loc=(x, y_, 0.014), rot=(0, 0, rz), nf=1, nr=2)
    # game controller on the nightstand
    ctl = M.principled('controller', (0.04, 0.04, 0.05), 0.4, coat=0.3)[0]
    G.rbox('controller', (0.14, 0.09, 0.03), 0.02, ctl, loc=(1.0, 1.9, 0.6), rot=(0, 0, 0.5), nf=1, nr=3)
