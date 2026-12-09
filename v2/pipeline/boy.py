"""Main character: blocky boy (messy brown hair, dark green hoodie). Generator + rig + pose API.

Rest pose: standing A-pose at the origin, facing -Y, feet at z=0, ~1.27 m tall.
"""
import math
import numpy as np
import bpy
from mathutils import Vector, Quaternion, Matrix, Euler
from . import geo as G
from . import materials as M
from . import face as F
from .rig import Rig, mat_from, two_bone_ik

HEAD = (0.32, 0.29, 0.31)       # w, d, h
HEAD_R = 0.06
NECK_TOP = 0.965
HEAD_C = Vector((0, 0, NECK_TOP + HEAD[2] / 2 + 0.005))
FS = 1.22     # facial feature scale (mobile readability)


def materials():
    mt = {}
    mt['skin'] = M.principled('boy_skin', (0.80, 0.53, 0.38), 0.55, sss=0.12, sss_r=(1.0, 0.45, 0.3),
                              sss_s=0.01, spec=0.35)[0]
    # face skin with soft cheek blush (object space of the head)
    m, nt, p = M.principled('boy_face', (0.80, 0.53, 0.38), 0.55, sss=0.12, sss_r=(1.0, 0.45, 0.3),
                            sss_s=0.01, spec=0.35)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    acc = None
    for sx in (-1, 1):
        vm = nt.nodes.new('ShaderNodeVectorMath')
        vm.operation = 'DISTANCE'
        nt.links.new(tc.outputs['Object'], vm.inputs[0])
        vm.inputs[1].default_value = (sx * 0.078, -0.15, -0.035)
        mk = F._smooth_mask(nt, vm.outputs['Value'], 0.0, 0.038)
        acc = mk if acc is None else F._math(nt, 'MAXIMUM', acc, mk)
    col = F._mixc(nt, F._math(nt, 'MULTIPLY', acc, 0.45), (0.80, 0.53, 0.38), (0.86, 0.38, 0.33))
    nt.links.new(col, p.inputs['Base Color'])
    mt['face'] = m
    mt['hoodie'] = M.fabric('hoodie', (0.045, 0.14, 0.07), sheen=0.7, scale=520.0, strength=0.08)
    mt['rib'] = M.fabric('hoodie_rib', (0.03, 0.095, 0.048), sheen=0.6, scale=900.0, strength=0.25)
    mt['string'] = M.fabric('string', (0.7, 0.7, 0.66), sheen=0.3)
    mt['aglet'] = M.principled('aglet', (0.75, 0.75, 0.72), 0.35)[0]
    mt['pants'] = M.fabric('pants', (0.055, 0.06, 0.085), sheen=0.5, scale=500.0, strength=0.08)
    mt['sock'] = M.fabric('sock', (0.62, 0.62, 0.6), sheen=0.4, scale=700.0, strength=0.15)
    mt['hair'] = M.principled('hair', (0.10, 0.048, 0.02), 0.55, spec=0.4)[0]
    M.add_bump(mt['hair'].node_tree, mt['hair'].node_tree.nodes['Principled BSDF'], scale=70.0,
               strength=0.15, stretch=(1.0, 1.0, 9.0))
    mt.update(F.face_materials('boy_', fs=FS))
    return mt


def _taper(v, zmin, zmax, sx_bot, sx_top, sy_bot=1.0, sy_top=1.0):
    t = np.clip((v[:, 2] - zmin) / (zmax - zmin), 0, 1)
    v = v.copy()
    v[:, 0] *= sx_bot + (sx_top - sx_bot) * t
    v[:, 1] *= sy_bot + (sy_top - sy_bot) * t
    return v


class Boy:
    pass


def specs():
    S = []
    S.append(('root', (0, 0, 0), (0, 0, 0.1), None, (0, -1, 0)))
    S.append(('pelvis', (0, 0, 0.50), (0, 0, 0.60), 'root', (0, -1, 0)))
    S.append(('spine', (0, 0, 0.60), (0, 0, 0.76), 'pelvis', (0, -1, 0)))
    S.append(('chest', (0, 0, 0.76), (0, 0, 0.92), 'spine', (0, -1, 0)))
    S.append(('neck', (0, 0, 0.92), (0, 0, NECK_TOP), 'chest', (0, -1, 0)))
    S.append(('head', (0, 0, NECK_TOP), (0, 0, NECK_TOP + 0.3), 'neck', (0, -1, 0)))
    for s, sx in (('L', 1), ('R', -1)):
        S.append(('shoulder.' + s, (sx * 0.04, 0, 0.885), (sx * 0.17, 0, 0.885), 'chest', (0, -1, 0)))
        S.append(('upper_arm.' + s, (sx * 0.205, 0, 0.865), (sx * 0.25, 0, 0.69), 'shoulder.' + s, (0, -1, 0)))
        S.append(('forearm.' + s, (sx * 0.25, 0, 0.69), (sx * 0.285, 0, 0.525), 'upper_arm.' + s, (0, -1, 0)))
        S.append(('hand.' + s, (sx * 0.285, 0, 0.525), (sx * 0.30, 0, 0.44), 'forearm.' + s, (0, -1, 0)))
        S.append(('thigh.' + s, (sx * 0.088, 0, 0.50), (sx * 0.088, 0, 0.27), 'pelvis', (0, -1, 0)))
        S.append(('shin.' + s, (sx * 0.088, 0, 0.27), (sx * 0.088, 0, 0.06), 'thigh.' + s, (0, -1, 0)))
        S.append(('foot.' + s, (sx * 0.088, 0, 0.06), (sx * 0.088, -0.11, 0.03), 'shin.' + s, (0, 0, 1)))
    return S


def _seg_box(name, a, b, w, d, r, mat, extra=0.0):
    """Rounded box spanning a->b (rest pose, roughly vertical segments)."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length + extra
    ob = G.rbox(name, (w, d, L), r, mat, loc=(a + b) / 2, nf=2, nr=3)
    q = Vector((0, 0, 1)).rotation_difference((a - b).normalized())
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = q
    return ob


def build_hair(mt, head, rng):
    hw, hd, hh = HEAD
    # cap: slightly inflated head box, bottom clipped to a hairline surface
    v, f = G.rbox_geo((hw + 0.026, hd + 0.03, hh + 0.03), HEAD_R + 0.013, 3, 4)
    x, y, z = v[:, 0], v[:, 1], v[:, 2]
    back = np.clip((y + 0.16) / 0.32, 0, 1)
    side = np.clip(np.abs(x) / 0.17, 0, 1) ** 3
    cut = 0.103 * (1 - back) ** 1.3 - 0.15 * back ** 1.5 - 0.055 * side * (1 - back)
    v[:, 2] = np.maximum(z, cut)
    # messy, lumpy surface
    v += 0.006 * np.c_[np.sin(y * 70 + z * 40), np.sin(x * 60 + z * 33), np.sin(x * 52 + y * 47)] * (v[:, 2:3] > cut[:, None] + 0.01)
    cap = G.mesh_obj('hair_cap', v, f, mt['hair'], parent=head, loc=(0, 0.004, 0.012), subsurf=1)
    # chunky locks
    locks = []
    def lock(base, direc, L, w, t, bend, n=7, name='lock'):
        base, direc, bend = np.array(base), np.array(direc, float), np.array(bend, float)
        direc /= np.linalg.norm(direc)
        k = np.linspace(0, 1, n)
        path = base + np.outer(k, direc * L) + np.outer(k ** 2, bend * L)
        rx = w * (1 - k) ** 0.8 + 0.001
        ry = t * (1 - k) ** 0.7 + 0.001
        pv, pf = G.tube_geo(path, rx, ry, seg=8, caps=True, side=np.cross(direc, [0, 0, 1]) + 1e-3)
        locks.append(G.mesh_obj(name, pv, pf, mt['hair'], parent=head))
    top = hh / 2 + 0.03
    # crown spikes (bed-head): radiate from the crown, upward/backward
    for i in range(26):
        a = rng.uniform(0, 2 * np.pi)
        r = rng.uniform(0.02, 0.12)
        bx, by = r * np.cos(a), r * np.sin(a) * 0.9 + 0.02
        d = [bx * 2.2 + rng.normal(0, 0.25), by * 2.2 + 0.35 + rng.normal(0, 0.25), 1.0]
        lock((bx, by, top - 0.012), d, rng.uniform(0.06, 0.10), rng.uniform(0.026, 0.034), 0.014,
             (rng.normal(0, 0.3), 0.25, -0.35), name='hair_spike')
    # fringe: falls forward and down over the forehead, stops above the brows
    for i, xx in enumerate(np.linspace(-0.13, 0.13, 8)):
        d = [xx * 1.2 + rng.normal(0, 0.12), -1.0, 0.45]
        lock((xx * 0.9, -0.06, top - 0.008), d, rng.uniform(0.11, 0.13), 0.034, 0.013,
             (rng.normal(0, 0.15), -0.1, -1.05), name='hair_fringe')
    # sides & back, swept down/back
    for i in range(20):
        a = rng.uniform(-0.6, np.pi + 0.6)
        bx, by = 0.15 * np.cos(a), 0.06 + 0.10 * abs(np.sin(a))
        d = [np.cos(a) * 0.8, 0.6, -0.4]
        lock((bx, by, top - 0.05 - rng.uniform(0, 0.05)), d, rng.uniform(0.06, 0.09), 0.03, 0.013,
             (0, 0.1, -0.8), name='hair_side')
    return [cap] + locks


def build_hand(mt, rig, s, sx):
    """Palm + 4 fingers (2 segments) + thumb. Pivots are empties keyed for curl."""
    hb = 'hand.' + s
    h0, h1 = rig.head(hb), rig.tail(hb)
    R = rig.rest[hb].to_3x3()
    X, Y, Z = R.col[0], R.col[1], R.col[2]        # Y along hand, Z forward (palm width), X across thickness
    root = G.empty('hand_root.' + s, h0)
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = R.to_quaternion()
    root.scale = (1.3, 1.3, 1.3)
    rig.attach(root, hb)
    palm = G.rbox('palm.' + s, (0.034, 0.068, 0.078), 0.014, mt['skin'], loc=(0, 0.036, 0), parent=root)
    palm.rotation_mode = 'XYZ'
    # in root-local: Y along hand, Z = width, X = thickness. palm faces local -X*sx
    piv = []
    widths = [0.019, 0.019, 0.018, 0.016]
    lens = [(0.034, 0.028), (0.037, 0.03), (0.035, 0.028), (0.029, 0.023)]
    for i, zc in enumerate(np.linspace(-0.026, 0.026, 4)):
        p1 = G.empty('fpiv1.%s%d' % (s, i), (0, 0.072, zc), parent=root)
        G.rbox('finger1.%s%d' % (s, i), (0.021, lens[i][0] + 0.006, widths[i]), 0.0085, mt['skin'],
               loc=(0, lens[i][0] / 2, 0), parent=p1)
        p2 = G.empty('fpiv2.%s%d' % (s, i), (0, lens[i][0], 0), parent=p1)
        G.rbox('finger2.%s%d' % (s, i), (0.0195, lens[i][1] + 0.004, widths[i] - 0.001), 0.0085, mt['skin'],
               loc=(0, lens[i][1] / 2, 0), parent=p2)
        piv.append((p1, p2))
    # thumb on the forward edge, angled toward the palm
    t1 = G.empty('tpiv1.' + s, (-0.012 * sx, 0.026, 0.036), parent=root)
    t1.rotation_euler = (0, 0, 0)
    G.rbox('thumb1.' + s, (0.021, 0.036, 0.021), 0.009, mt['skin'], loc=(0, 0.018, 0), parent=t1)
    t2 = G.empty('tpiv2.' + s, (0, 0.034, 0), parent=t1)
    G.rbox('thumb2.' + s, (0.019, 0.028, 0.019), 0.0085, mt['skin'], loc=(0, 0.014, 0), parent=t2)
    for e in [t1, t2] + [p for pr in piv for p in pr]:
        e.rotation_mode = 'XYZ'
    return root, piv, (t1, t2)


def build(mt=None, rng_seed=3):
    mt = mt or materials()
    rng = np.random.default_rng(rng_seed)
    b = Boy()
    b.mt = mt
    b.rig = rig = Rig('boy_rig', specs())
    objs = []
    # head + face
    head = G.rbox('boy_head', HEAD, HEAD_R, mt['face'], loc=HEAD_C, nf=3, nr=5)
    rig.attach(head, 'head')
    b.head = head
    b.face = F.Face(head, mt, eye_x=0.060, eye_z=0.006, mouth_z=-0.068, face_y=-HEAD[1] / 2, fs=FS)
    b.hair = build_hair(mt, head, rng)
    # neck
    nv, nf = G.tube_geo([(0, 0, 0.88), (0, 0, NECK_TOP + 0.03)], 0.058, seg=20)
    rig.attach(G.mesh_obj('boy_neck', nv, nf, mt['skin']), 'neck')
    # hoodie torso
    tv, tf = G.rbox_geo((0.37, 0.215, 0.43), 0.07, 2, 4)
    tv = _taper(tv, -0.215, 0.215, 0.93, 1.0, 0.95, 1.02)
    tv[:, 1] -= 0.012 * np.clip((tv[:, 2] + 0.0) / 0.2, 0, 1)        # chest forward
    torso = G.mesh_obj('hoodie_torso', tv, tf, mt['hoodie'], loc=(0, 0.0, 0.725), subsurf=1)
    rig.attach(torso, 'spine')
    hem = G.rbox('hoodie_hem', (0.355, 0.215, 0.055), 0.025, mt['rib'], loc=(0, 0, 0.525), nf=1, nr=3)
    rig.attach(hem, 'pelvis')
    pocket = G.rbox('hoodie_pocket', (0.25, 0.02, 0.12), 0.01, mt['hoodie'], loc=(0, -0.104, 0.61), nf=1, nr=3)
    rig.attach(pocket, 'spine')
    # hood: thick roll around the back of the neck + panel lying on the back
    ang = np.linspace(-2.0, 2.0, 18)
    path = np.c_[0.11 * np.sin(ang), 0.085 * np.cos(ang) * 1.0 + 0.0, 0.935 + 0.012 * np.cos(ang)]
    rads = 0.034 + 0.024 * np.cos(ang / 2.0) ** 4
    hv, hf = G.tube_geo(path, rads, rads * 0.85, seg=14, caps=True)
    rig.attach(G.mesh_obj('hood_roll', hv, hf, mt['hoodie'], subsurf=1), 'chest')
    hp = G.rbox('hood_back', (0.22, 0.035, 0.17), 0.03, mt['hoodie'], loc=(0, 0.118, 0.84), rot=(0.12, 0, 0), nf=1, nr=3,
                 deform=lambda v: _taper(v, -0.085, 0.085, 0.55, 1.0))
    rig.attach(hp, 'chest')
    for sx in (-1, 1):
        sv, sf = G.tube_geo([(sx * 0.04, -0.112, 0.915), (sx * 0.044, -0.118, 0.85), (sx * 0.05, -0.117, 0.79)],
                            0.0055, seg=8)
        rig.attach(G.mesh_obj('drawstring', sv, sf, mt['string']), 'chest')
        av, af = G.tube_geo([(sx * 0.05, -0.117, 0.795), (sx * 0.051, -0.117, 0.772)], 0.0075, seg=8)
        rig.attach(G.mesh_obj('aglet', av, af, mt['aglet']), 'chest')
    # pants
    rig.attach(G.rbox('pants_hip', (0.33, 0.2, 0.13), 0.05, mt['pants'], loc=(0, 0, 0.465), nf=1, nr=3), 'pelvis')
    b.hands, b.fingers, b.thumbs = {}, {}, {}
    for s, sx in (('L', 1), ('R', -1)):
        rig.attach(G.rbox('shoulder_pad.' + s, (0.13, 0.17, 0.11), 0.05, mt['hoodie'],
                          loc=(sx * 0.17, 0, 0.865), nf=1, nr=3), 'shoulder.' + s)
        ua = _seg_box('sleeve_up.' + s, rig.head('upper_arm.' + s), rig.tail('upper_arm.' + s),
                      0.108, 0.115, 0.045, mt['hoodie'], extra=0.04)
        rig.attach(ua, 'upper_arm.' + s)
        fa = _seg_box('sleeve_lo.' + s, rig.head('forearm.' + s), rig.tail('forearm.' + s),
                      0.1, 0.105, 0.042, mt['hoodie'], extra=0.02)
        rig.attach(fa, 'forearm.' + s)
        cuff = _seg_box('cuff.' + s, rig.tail('forearm.' + s) + Vector((0, 0, 0.03)), rig.tail('forearm.' + s) - Vector((0, 0, 0.005)),
                        0.094, 0.1, 0.03, mt['rib'])
        rig.attach(cuff, 'forearm.' + s)
        root, piv, th = build_hand(mt, rig, s, sx)
        b.hands[s], b.fingers[s], b.thumbs[s] = root, piv, th
        rig.attach(_seg_box('thigh.' + s, rig.head('thigh.' + s), rig.tail('thigh.' + s), 0.14, 0.15, 0.05,
                            mt['pants'], extra=0.03), 'thigh.' + s)
        rig.attach(_seg_box('shin.' + s, rig.head('shin.' + s), rig.tail('shin.' + s), 0.125, 0.135, 0.045,
                            mt['pants'], extra=0.02), 'shin.' + s)
        rig.attach(G.rbox('foot.' + s, (0.1, 0.17, 0.075), 0.035, mt['sock'], loc=(sx * 0.088, -0.035, 0.04),
                          nf=1, nr=3), 'foot.' + s)
    return b


# ----------------------------------------------------------------------------
# posing
# ----------------------------------------------------------------------------
def qrot(axis, deg):
    return Quaternion(Vector(axis), math.radians(deg))


def pose(b, c):
    """Pose the boy from a control dict. Rotations are in the character's rest (armature) axes:
       x = character's left, y = back, z = up.
    Keys: head_yaw, head_pitch, head_roll, neck_pitch, chest_pitch, breath (0..1), shrug (0..1),
          arm_L/arm_R: dict(target=(x,y,z) armature space, pole=(x,y,z), wrist=(yaw,pitch,roll)),
          grip_L/grip_R (0..1), spread (0..1), face: control dict for the face rig."""
    rig = b.rig
    rig.begin()
    br = c.get('breath', 0.0)
    rig.fk('root')
    rig.fk('pelvis')
    rig.fk('spine', qrot((1, 0, 0), c.get('spine_pitch', 0.0)))
    rig.fk('chest', qrot((1, 0, 0), c.get('chest_pitch', 0.0) - 2.5 * br) @ qrot((0, 0, 1), c.get('chest_yaw', 0.0)))
    rig.fk('neck', qrot((1, 0, 0), c.get('neck_pitch', 0.0)))
    q = qrot((0, 0, 1), c.get('head_yaw', 0.0)) @ qrot((1, 0, 0), c.get('head_pitch', 0.0)) @ qrot((0, 1, 0), c.get('head_roll', 0.0))
    rig.fk('head', q)
    for s, sx in (('L', 1), ('R', -1)):
        sh = c.get('shrug', 0.0) + c.get('shrug_' + s, 0.0) + 0.25 * br
        rig.fk('shoulder.' + s, qrot((0, 1, 0), -sx * 9.0 * sh))
        arm = c.get('arm_' + s)
        if arm:
            a = rig.get('shoulder.' + s) @ (rig.rest['shoulder.' + s].inverted() @ rig.head('upper_arm.' + s))
            l1, l2 = rig.length['upper_arm.' + s], rig.length['forearm.' + s]
            t = Vector(arm['target'])
            elbow, wrist = two_bone_ik(a, t, l1, l2, Vector(arm.get('pole', (sx * 0.6, 0.4, 0.6))))
            fwd = Vector(arm.get('fwd', (0, -1, 0)))
            rig.set('upper_arm.' + s, mat_from(a, elbow - a, fwd))
            rig.set('forearm.' + s, mat_from(elbow, wrist - elbow, fwd))
            hd = Vector(arm.get('hand_dir', (wrist - elbow)))
            hz = Vector(arm.get('hand_z', fwd))
            rig.set('hand.' + s, mat_from(wrist, hd, hz))
        else:
            rig.fk('upper_arm.' + s, qrot((0, 1, 0), sx * c.get('arm_raise', 0.0)))
            rig.fk('forearm.' + s, qrot((1, 0, 0), c.get('elbow_' + s, 0.0)))
            rig.fk('hand.' + s)
        for leg in ('thigh', 'shin', 'foot'):
            rig.fk(leg + '.' + s)
    rig.apply()
    # fingers
    for s, sx in (('L', 1), ('R', -1)):
        g = c.get('grip_' + s, c.get('grip', 0.0))
        tr = c.get('finger_tremble_' + s, 0.0)
        for i, (p1, p2) in enumerate(b.fingers[s]):
            gi = min(max(g + tr * math.sin(i * 1.7 + (1.3 if sx > 0 else 0.4)), 0.0), 1.2)
            p1.rotation_euler = (0, 0, -sx * math.radians(10 + 75 * gi))
            p2.rotation_euler = (0, 0, -sx * math.radians(8 + 85 * gi))
        t1, t2 = b.thumbs[s]
        t1.rotation_euler = (math.radians(-25 * sx), 0, -sx * math.radians(25 + 30 * g))
        t2.rotation_euler = (0, 0, -sx * math.radians(10 + 40 * g))
    b.face.apply(c.get('face', {}))


def key(b, f):
    b.rig.key(f)
    for s in ('L', 'R'):
        for p1, p2 in b.fingers[s]:
            p1.keyframe_insert('rotation_euler', frame=f)
            p2.keyframe_insert('rotation_euler', frame=f)
        for t in b.thumbs[s]:
            t.keyframe_insert('rotation_euler', frame=f)
    b.face.key(f)
