"""The Counter: an original, unnaturally tall gaunt humanoid (no gore).

Body = Skin-modifier mesh grown from a skeleton graph (continuous organic surface), subdivided, then
skinned to an armature with analytic weights. Skull and jaw are separate sculpted meshes so the
mouth can open onto a dark cavity. Rest pose: upright A-pose facing -Y, ~2.35 m to the crown.
"""
import math
import numpy as np
import bpy
from mathutils import Vector, Quaternion, Matrix
from . import geo as G
from . import materials as M
from . import face as F
from .rig import Rig, mat_from, two_bone_ik, skin_weights

NECK_TOP = Vector((0, -0.03, 2.06))


HS_DEFAULT = 1.12


def _skin(name, face=False, HS=HS_DEFAULT):
    m, nt, p = M.principled(name, (0.05, 0.05, 0.056), 0.66, sss=0.05, sss_r=(0.5, 0.6, 0.9),
                            sss_s=0.02, spec=0.25)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    ramp = M.ramp_node(nt, [(0.0, (0.008, 0.008, 0.011)), (0.47, (0.022, 0.022, 0.027)),
                            (0.53, (0.036, 0.036, 0.042)), (1.0, (0.08, 0.078, 0.088))])
    nt.links.new(geo.outputs['Pointiness'], ramp.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 18.0
    col = F._mixc(nt, F._math(nt, 'MULTIPLY', nz.outputs['Fac'], 0.25), ramp.outputs[0], (0.018, 0.017, 0.022))
    if face:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        dark = None
        for sx in (-1, 1):
            vm = nt.nodes.new('ShaderNodeVectorMath')
            vm.operation = 'DISTANCE'
            nt.links.new(tc.outputs['Object'], vm.inputs[0])
            vm.inputs[1].default_value = (sx * 0.040 * HS, -0.10 * HS, 0.020 * HS)
            mk = F._smooth_mask(nt, vm.outputs['Value'], 0.020 * HS, 0.050 * HS)
            dark = mk if dark is None else F._math(nt, 'MAXIMUM', dark, mk)
        # grin line: thin dark band along the seam curve (object space)
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        xx = F._math(nt, 'DIVIDE', sep.outputs['X'], 0.075 * HS)
        curve = F._math(nt, 'ADD', F._math(nt, 'MULTIPLY', F._math(nt, 'MULTIPLY', xx, xx), 0.020 * HS), -0.083 * HS)
        dz = F._math(nt, 'ABSOLUTE', F._math(nt, 'SUBTRACT', sep.outputs['Z'], curve))
        line = F._smooth_mask(nt, dz, 0.0015, 0.0045)
        inside = F._smooth_mask(nt, F._math(nt, 'ABSOLUTE', sep.outputs['X']), 0.08 * HS, 0.09 * HS)
        frontm = F._smooth_mask(nt, sep.outputs['Y'], -0.06 * HS, -0.02 * HS)
        line = F._math(nt, 'MULTIPLY', F._math(nt, 'MULTIPLY', line, inside), frontm)
        dark = F._math(nt, 'MAXIMUM', F._math(nt, 'MULTIPLY', dark, 0.85), line)
        col = F._mixc(nt, dark, col, (0.0, 0.0, 0.0))
    nt.links.new(col, p.inputs['Base Color'])
    nzb, bp = M.add_bump(nt, p, scale=90.0, strength=0.25)
    bp.inputs['Distance'].default_value = 0.002
    return m


def materials():
    mt = {}
    mt['skin'] = _skin('creature_skin')
    mt['face'] = _skin('creature_face', face=True)
    mt['cavity'] = M.principled('creature_cavity', (0.004, 0.002, 0.003), 0.7)[0]
    mt['nail'] = M.principled('creature_nail', (0.10, 0.095, 0.09), 0.35)[0]
    m, e = M.emission('creature_eye', (0.78, 0.9, 1.0), 8.0)
    mt['eye'], mt['eye_e'] = m, e
    mt['eye'].cycles.emission_sampling = 'NONE'
    mt['tooth'] = M.principled('creature_tooth', (0.42, 0.40, 0.35), 0.4)[0]
    return mt


# ----------------------------------------------------------------------------
# skeleton (joint positions in rest pose); radii (rx, ry) for the skin modifier
# ----------------------------------------------------------------------------
def skeleton():
    J, E = {}, []
    def j(name, p, r):
        J[name] = (Vector(p), r if isinstance(r, tuple) else (r, r))
    j('pelvis', (0, 0.0, 1.20), (0.115, 0.085))
    j('waist', (0, 0.015, 1.37), (0.078, 0.062))
    j('ribs_lo', (0, 0.0, 1.52), (0.13, 0.095))
    j('ribs_hi', (0, -0.01, 1.70), (0.155, 0.10))
    j('neck0', (0, 0.0, 1.85), (0.062, 0.058))
    j('neck1', (0, -0.015, 1.95), (0.046, 0.044))
    j('neck2', tuple(NECK_TOP), (0.042, 0.04))
    E += [('pelvis', 'waist'), ('waist', 'ribs_lo'), ('ribs_lo', 'ribs_hi'), ('ribs_hi', 'neck0'),
          ('neck0', 'neck1'), ('neck1', 'neck2')]
    for s, sx in (('L', 1), ('R', -1)):
        def P(x, y, z):
            return (sx * x, y, z)
        j('clav.' + s, P(0.09, -0.01, 1.80), 0.05)
        j('shoulder.' + s, P(0.255, 0.01, 1.80), (0.062, 0.056))
        j('elbow.' + s, P(0.43, 0.03, 1.29), 0.044)
        j('wrist.' + s, P(0.59, 0.0, 0.78), 0.03)
        j('palm.' + s, P(0.63, -0.005, 0.67), (0.024, 0.045))
        E += [('ribs_hi', 'clav.' + s), ('clav.' + s, 'shoulder.' + s), ('shoulder.' + s, 'elbow.' + s),
              ('elbow.' + s, 'wrist.' + s), ('wrist.' + s, 'palm.' + s)]
        for i, (dy, L) in enumerate(((-0.036, 0.27), (-0.012, 0.31), (0.012, 0.29), (0.034, 0.25))):
            d = Vector((sx * 0.12, dy * 1.6, -1.0)).normalized()
            base = Vector(P(0.645, dy * 1.3, 0.63))
            prev = 'palm.' + s
            for k, (f, r) in enumerate(((0.0, 0.016), (0.42, 0.014), (0.75, 0.012), (1.0, 0.0075))):
                nm = 'f%d_%d.%s' % (i, k, s)
                j(nm, base + d * L * f, r)
                E.append((prev, nm))
                prev = nm
        tb = Vector(P(0.585, -0.04, 0.72))
        td = Vector((sx * 0.25, -0.6, -0.75)).normalized()
        prev = 'palm.' + s
        for k, (f, r) in enumerate(((0.0, 0.014), (0.55, 0.011), (1.0, 0.007))):
            nm = 't_%d.%s' % (k, s)
            j(nm, tb + td * 0.15 * f, r)
            E.append((prev, nm))
            prev = nm
        j('hip.' + s, P(0.105, 0.0, 1.17), 0.078)
        j('knee.' + s, P(0.125, -0.03, 0.63), 0.056)
        j('ankle.' + s, P(0.13, 0.03, 0.09), 0.04)
        j('ball.' + s, P(0.135, -0.13, 0.035), (0.05, 0.026))
        E += [('pelvis', 'hip.' + s), ('hip.' + s, 'knee.' + s), ('knee.' + s, 'ankle.' + s), ('ankle.' + s, 'ball.' + s)]
        for i, dx in enumerate((-0.03, 0.0, 0.03)):
            prev = 'ball.' + s
            for k, (f, r) in enumerate(((0.5, 0.016), (1.0, 0.009))):
                nm = 'toe%d_%d.%s' % (i, k, s)
                j(nm, P(0.135 + dx * 1.4 * f, -0.13 - 0.17 * f, 0.03 - 0.02 * f), r)
                E.append((prev, nm))
                prev = nm
    return J, E


def bone_specs(J):
    S = []
    def b(name, h, t, parent, z=(0, -1, 0)):
        S.append((name, tuple(J[h][0]) if isinstance(h, str) else h, tuple(J[t][0]) if isinstance(t, str) else t, parent, z))
    b('root', (0, 0, 0), (0, 0, 0.2), None)
    b('pelvis', 'pelvis', 'waist', 'root')
    b('spine', 'waist', 'ribs_lo', 'pelvis')
    b('chest', 'ribs_lo', 'ribs_hi', 'spine')
    b('upper_chest', 'ribs_hi', 'neck0', 'chest')
    b('neck', 'neck0', 'neck1', 'upper_chest')
    b('neck2', 'neck1', 'neck2', 'neck')
    b('head', 'neck2', tuple(J['neck2'][0] + Vector((0, 0, 0.25))), 'neck2')
    for s in ('L', 'R'):
        b('clav.' + s, 'clav.' + s, 'shoulder.' + s, 'upper_chest')
        b('upper_arm.' + s, 'shoulder.' + s, 'elbow.' + s, 'clav.' + s)
        b('forearm.' + s, 'elbow.' + s, 'wrist.' + s, 'upper_arm.' + s)
        b('hand.' + s, 'wrist.' + s, 'palm.' + s, 'forearm.' + s)
        for i in range(4):
            prev = 'hand.' + s
            for k in range(3):
                nm = 'f%d_%d.%s' % (i, k, s)
                b(nm, 'f%d_%d.%s' % (i, k, s), 'f%d_%d.%s' % (i, k + 1, s), prev, z=(1 if s == 'L' else -1, 0, 0))
                prev = nm
        b('t_0.' + s, 't_0.' + s, 't_1.' + s, 'hand.' + s)
        b('t_1.' + s, 't_1.' + s, 't_2.' + s, 't_0.' + s)
        b('thigh.' + s, 'hip.' + s, 'knee.' + s, 'pelvis')
        b('shin.' + s, 'knee.' + s, 'ankle.' + s, 'thigh.' + s)
        b('foot.' + s, 'ankle.' + s, 'ball.' + s, 'shin.' + s, z=(0, 0, 1))
        for i in range(3):
            b('toe%d.%s' % (i, s), 'ball.' + s, 'toe%d_1.%s' % (i, s), 'foot.' + s, z=(0, 0, 1))
    return S


def _body_mesh(J, E, mt):
    names = list(J)
    idx = {n: i for i, n in enumerate(names)}
    me = bpy.data.meshes.new('creature_body_src')
    me.from_pydata([tuple(J[n][0]) for n in names], [(idx[a], idx[b]) for a, b in E], [])
    ob = bpy.data.objects.new('creature_body', me)
    G.link(ob)
    sk = ob.modifiers.new('skin', 'SKIN')
    sk.branch_smoothing = 0.6
    sk.use_smooth_shade = True
    for n in names:
        sv = me.skin_vertices[0].data[idx[n]]
        sv.radius = J[n][1]
    me.skin_vertices[0].data[idx['pelvis']].use_root = True
    sub = ob.modifiers.new('sub', 'SUBSURF')
    sub.levels = sub.render_levels = 2
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    nm = bpy.data.meshes.new_from_object(ev)
    ob.modifiers.clear()
    ob.data = nm
    # anatomy detail: ribs, sternum groove, spine bumps, collarbones, knuckles
    co = np.zeros(len(nm.vertices) * 3)
    nm.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    nrm = np.zeros(len(nm.vertices) * 3)
    nm.vertices.foreach_get('normal', nrm)
    nrm = nrm.reshape(-1, 3)
    x, y, z = co[:, 0], co[:, 1], co[:, 2]
    torso = (z > 1.42) & (z < 1.76) & (np.abs(x) < 0.14)
    rib = 0.006 * np.sin((z - 1.42) / 0.036 * np.pi * 2 + np.abs(x) * 9.0) * torso * np.clip((np.abs(x) - 0.015) / 0.03, 0, 1)
    belly = -0.018 * np.exp(-((z - 1.36) / 0.07) ** 2) * (y < 0) * (np.abs(x) < 0.09)
    spine = 0.006 * np.maximum(np.sin((z - 1.2) / 0.05 * np.pi * 2), 0) * np.exp(-(x / 0.015) ** 2) * (y > 0.03) * (z > 1.2) * (z < 1.85)
    sternum = -0.006 * np.exp(-(x / 0.012) ** 2) * (y < 0) * torso
    clav = 0.008 * np.exp(-((z - 1.79) / 0.015) ** 2) * (np.abs(x) > 0.04) * (np.abs(x) < 0.2) * (y < 0)
    d = rib + belly + spine + sternum + clav
    co += nrm * d[:, None]
    nm.vertices.foreach_set('co', co.ravel())
    nm.update()
    nm.materials.append(mt['skin'])
    for p in nm.polygons:
        p.use_smooth = True
    return ob


def _head_meshes(mt, center, HS=HS_DEFAULT):
    """Gaunt skull + separate jaw. Local frame: face toward -Y."""
    nu, nv = 56, 44
    th = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    ph = np.linspace(0.02, np.pi - 0.02, nv)
    T, P = np.meshgrid(th, ph)
    x = np.sin(P) * np.cos(T)
    y = np.sin(P) * np.sin(T)
    z = np.cos(P)
    rx, ry, rz = 0.088, 0.122, 0.182
    X, Y, Z = x * rx, y * ry, z * rz
    Z = np.where(Z > 0, Z * 0.72, Z * 1.22)               # shorter cranium, long gaunt face
    zn = Z / rz
    # long narrow lower face / chin
    low = np.clip(-zn, 0, 1)
    X *= 1 - 0.42 * low ** 1.3
    Y *= 1 - 0.18 * low
    Z = Z - 0.045 * low ** 2
    # tall cranium, slightly wider at the temples
    X *= 1 + 0.06 * np.exp(-((zn - 0.45) / 0.3) ** 2)
    up = np.clip(zn, 0, 1)
    Z = Z - 0.035 * up ** 2                                   # flatter crown
    Y = Y + 0.05 * up ** 1.5 * np.clip(y, 0, None) + 0.02 * up # skull sweeps back
    front = np.clip(-Y / ry, 0, 1)
    def bump(cx, cz, sx, sz, a, side_sym=True):
        g = np.exp(-((np.abs(X) - cx) / sx) ** 2 - ((Z - cz) / sz) ** 2) if side_sym else \
            np.exp(-((X - cx) / sx) ** 2 - ((Z - cz) / sz) ** 2)
        return a * g * front
    depth = np.zeros_like(X)
    depth += bump(0.038, 0.022, 0.022, 0.026, -0.038)     # deep eye sockets
    depth += bump(0.040, 0.054, 0.040, 0.012, 0.010)      # brow ridge
    depth += bump(0.066, -0.020, 0.018, 0.020, 0.012)     # cheekbones
    depth += bump(0.050, -0.062, 0.022, 0.035, -0.026)    # hollow cheeks
    depth += bump(0.0, -0.008, 0.009, 0.035, 0.010, False)  # thin nose ridge
    depth += bump(0.011, -0.048, 0.006, 0.006, -0.008)    # slit nostrils
    depth += bump(0.0, 0.10, 0.06, 0.06, -0.006, False)   # flat brow plane
    seam_z = -0.083 + 0.020 * (X / 0.075) ** 2
    depth += -0.010 * np.exp(-((Z - seam_z) / 0.0045) ** 2) * (np.abs(X) < 0.085) * front ** 0.5
    n = np.stack([X, Y * (rx / ry), Z * (rx / rz)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    X = X + n[..., 0] * depth
    Y = Y + n[..., 1] * depth
    Z = Z + n[..., 2] * depth
    V = np.stack([X, Y, Z], -1).reshape(-1, 3) * HS
    rz = rz * HS
    faces = []
    for i in range(nv - 1):
        for k in range(nu):
            a = i * nu + k
            b = i * nu + (k + 1) % nu
            faces.append((a, a + nu, b + nu, b))
    # caps
    top = len(V)
    V = np.vstack([V, V[:nu].mean(0, keepdims=True) + [[0, 0, 0.002]], V[-nu:].mean(0, keepdims=True) - [[0, 0, 0.002]]])
    for k in range(nu):
        faces.append((top, k, (k + 1) % nu))
        b0 = (nv - 1) * nu
        faces.append((top + 1, b0 + (k + 1) % nu, b0 + k))
    # split into skull and jaw along the mouth line (front lower part)
    mouth_z = -0.083 * HS
    vz = V[:, 2]
    vy = V[:, 1]
    hinge = np.array([0, 0.03, -0.03]) * HS
    jaw_mask = (vz < mouth_z - 0.45 * np.clip(vy + 0.05 * HS, 0, None)) & (vy < 0.06 * HS)
    fs_skull, fs_jaw = [], []
    for fc in faces:
        if all(jaw_mask[i] for i in fc):
            fs_jaw.append(fc)
        else:
            fs_skull.append(fc)
    skull = G.mesh_obj('creature_skull', V, fs_skull, mt['face'], recalc=True, loc=center)
    jaw = G.mesh_obj('creature_jaw', V - hinge, fs_jaw, mt['face'], recalc=True, loc=center + Vector(hinge))
    for o in (skull, jaw):
        o.modifiers.new('sub', 'SUBSURF').levels = 1
        o.modifiers['sub'].render_levels = 1
    # mouth cavity (dark) behind the lips
    cv, cf = G.sphere_geo(0.034 * HS, 24, 14, rz=0.022 * HS, ry=0.04 * HS)
    cav = G.mesh_obj('creature_mouth_cavity', cv, cf, mt['cavity'], loc=center + Vector((0, -0.045 * HS, mouth_z - 0.004)))
    # eyes: small pale points deep in the sockets
    eyes = []
    for sx in (-1, 1):
        ev, ef = G.sphere_geo(0.0105 * HS, 16, 10, ry=0.008 * HS)
        eyes.append(G.mesh_obj('creature_eye', ev, ef, mt['eye'], loc=center + Vector((sx * 0.040, -0.088, 0.018)) * 1.0 + Vector((sx * 0.040, -0.088, 0.018)) * (HS - 1)))
    # a few thin, uneven teeth just behind the upper lip (barely visible unless the jaw opens)
    teeth = []
    for i, xx in enumerate(np.linspace(-0.026, 0.026, 7)):
        tv, tf = G.tube_geo([(xx * HS, (-0.085 + abs(xx) * 0.5) * HS, mouth_z + 0.004), (xx * 1.02 * HS, (-0.087 + abs(xx) * 0.5) * HS, mouth_z - 0.010 - 0.004 * (i % 2))],
                            [0.0035, 0.001], seg=6)
        teeth.append(G.mesh_obj('creature_tooth', tv, tf, mt['tooth'], loc=center))
    return skull, jaw, cav, eyes, teeth, hinge


class Creature:
    pass


def build(mt=None):
    mt = mt or materials()
    c = Creature()
    c.mt = mt
    J, E = skeleton()
    c.J = J
    c.rig = rig = Rig('creature_rig', bone_specs(J))
    body = _body_mesh(J, E, mt)
    deform = [s[0] for s in bone_specs(J) if s[0] not in ('root', 'head')]
    skin_weights(body, rig, deform, power=5.0, max_inf=3)
    c.body = body
    hc = NECK_TOP + Vector((0, -0.03, 0.17))
    skull, jaw, cav, eyes, teeth, hinge = _head_meshes(mt, hc)
    for o in [skull, cav] + eyes + teeth:
        rig.attach(o, 'head')
    jaw_base = G.empty('jaw_base', hc + Vector(hinge))
    rig.attach(jaw_base, 'head')
    jaw_piv = G.empty('jaw_pivot', (0, 0, 0), parent=jaw_base)
    bpy.context.view_layer.update()
    jaw_piv.matrix_world = Matrix.Translation(hc + Vector(hinge))
    jaw.parent = jaw_piv
    jaw.location = (0, 0, 0)
    jaw_piv.rotation_mode = 'XYZ'
    c.skull, c.jaw, c.jaw_piv, c.eyes = skull, jaw, jaw_piv, eyes
    # nails
    for s in ('L', 'R'):
        for i in range(4):
            p = J['f%d_3.%s' % (i, s)][0]
            q = J['f%d_2.%s' % (i, s)][0]
            d = (p - q).normalized()
            nv_, nf_ = G.tube_geo([tuple(p - d * 0.02), tuple(p + d * 0.012)], [0.0085, 0.002], seg=8)
            rig.attach(G.mesh_obj('nail', nv_, nf_, mt['nail']), 'f%d_2.%s' % (i, s))
    return c


# ----------------------------------------------------------------------------
# pose solver
# ----------------------------------------------------------------------------
def qrot(axis, deg):
    return Quaternion(Vector(axis), math.radians(deg))


def pose(c, k):
    """k: control dict (armature space unless noted)
       hunch (0..1), lean (deg, forward), twist (deg), side (deg)
       neck_pitch, neck_yaw (deg) | head_look: armature-space target point | head_roll (deg)
       jaw (0..1), glow (emission strength)
       arm_L/arm_R: dict(target, pole, hand_dir, hand_up, curl, spread)
       leg_L/leg_R: dict(target, pole, toe)  (ankle targets)"""
    rig = c.rig
    rig.begin()
    rig.fk('root')
    h = k.get('hunch', 0.0)
    rig.fk('pelvis', qrot((1, 0, 0), k.get('lean', 0.0)) @ qrot((0, 0, 1), k.get('yaw_hips', 0.0)), offset=k.get('pelvis_offset'))
    tw = k.get('twist', 0.0) / 3
    sd = k.get('side', 0.0) / 3
    for bn, amt in (('spine', 14), ('chest', 18), ('upper_chest', 22)):
        rig.fk(bn, qrot((1, 0, 0), amt * h - k.get('breath', 0.0) * 1.5) @ qrot((0, 0, 1), tw) @ qrot((0, 1, 0), sd))
    rig.fk('neck', qrot((1, 0, 0), k.get('neck_pitch', 20 * h)) @ qrot((0, 0, 1), k.get('neck_yaw', 0.0) * 0.5))
    rig.fk('neck2', qrot((1, 0, 0), k.get('neck_pitch', 20 * h) * 0.6) @ qrot((0, 0, 1), k.get('neck_yaw', 0.0) * 0.5))
    look = k.get('head_look')
    if look is not None:
        D2 = rig.get('neck2')
        hpos = D2 @ (rig.rest['neck2'].inverted() @ rig.head('head'))
        fwd = (Vector(look) - hpos).normalized()
        up = Vector(k.get('head_up', (0, 0, 1)))
        # head bone Y = up the skull, Z = -forward (face) ... build from face direction
        yv = (up - fwd * up.dot(fwd)).normalized()
        R = mat_from(hpos, yv, fwd)
        if k.get('head_roll'):
            R = Matrix.Translation(hpos) @ Quaternion(fwd, math.radians(k['head_roll'])).to_matrix().to_4x4() @ Matrix.Translation(-hpos) @ R
        rig.set('head', R)
    else:
        rig.fk('head', qrot((0, 1, 0), k.get('head_roll', 0.0)) @ qrot((1, 0, 0), k.get('head_pitch', 0.0)))
    for s, sx in (('L', 1), ('R', -1)):
        rig.fk('clav.' + s, qrot((0, 1, 0), -sx * k.get('shrug', 0.0) * 12) @ qrot((0, 0, 1), sx * k.get('reach_' + s, 0.0) * 15))
        arm = k.get('arm_' + s)
        if arm:
            a = rig.get('clav.' + s) @ (rig.rest['clav.' + s].inverted() @ rig.head('upper_arm.' + s))
            l1, l2 = rig.length['upper_arm.' + s], rig.length['forearm.' + s]
            elbow, wrist = two_bone_ik(a, Vector(arm['target']), l1, l2, Vector(arm.get('pole', (sx * 1.0, 0.8, 1.6))))
            zf = Vector(arm.get('twist_hint', (0, -1, 0)))
            rig.set('upper_arm.' + s, mat_from(a, elbow - a, zf))
            rig.set('forearm.' + s, mat_from(elbow, wrist - elbow, zf))
            hd = Vector(arm.get('hand_dir', wrist - elbow))
            rig.set('hand.' + s, mat_from(wrist, hd, Vector(arm.get('hand_up', zf))))
        else:
            # hanging under gravity: wrist below the shoulder, slight forward drift and elbow bend
            a = rig.get('clav.' + s) @ (rig.rest['clav.' + s].inverted() @ rig.head('upper_arm.' + s))
            l1, l2 = rig.length['upper_arm.' + s], rig.length['forearm.' + s]
            t = a + Vector((sx * (0.10 + k.get('arm_out_' + s, 0.0) * 0.01), -0.06 - k.get('arm_fwd_' + s, 0.0) * 0.01,
                            -(l1 + l2) * (0.97 - 0.02 * k.get('elbow_bend_' + s, 1.0))))
            elbow, wrist = two_bone_ik(a, t, l1, l2, a + Vector((sx * 0.3, 1.0, 0.0)))
            rig.set('upper_arm.' + s, mat_from(a, elbow - a, (0, -1, 0)))
            rig.set('forearm.' + s, mat_from(elbow, wrist - elbow, (0, -1, 0)))
            rig.set('hand.' + s, mat_from(wrist, (wrist - elbow).normalized() + Vector((0, -0.25, 0)), (0, -1, 0)))
        curl = (arm or {}).get('curl', k.get('curl_' + s, 0.25))
        spread = (arm or {}).get('spread', k.get('spread_' + s, 0.0))
        for i in range(4):
            for kk in range(3):
                bn = 'f%d_%d.%s' % (i, kk, s)
                ang = (curl * (35 + 12 * kk) + 6) * (1 + 0.15 * math.sin(i * 2.1 + kk))
                q = qrot((sx, 0, 0), 0) if False else None
                # curl toward the palm: rotate about the bone's own X in rest space
                R0 = rig.rest[bn].to_3x3()
                axis = R0.col[0] * sx
                spr = qrot((0, 0, 1), sx * spread * (i - 1.5) * 7) if kk == 0 else Quaternion()
                rig.fk(bn, Quaternion(axis, math.radians(ang)) @ spr)
        rig.fk('t_0.' + s, qrot((0, 0, 1), -sx * 15 * curl))
        rig.fk('t_1.' + s, qrot((1, 0, 0), 20 * curl))
        leg = k.get('leg_' + s)
        if leg:
            a = rig.get('pelvis') @ (rig.rest['pelvis'].inverted() @ rig.head('thigh.' + s))
            l1, l2 = rig.length['thigh.' + s], rig.length['shin.' + s]
            knee, ankle = two_bone_ik(a, Vector(leg['target']), l1, l2, Vector(leg.get('pole', (sx * 0.5, -1.5, 0.6))))
            rig.set('thigh.' + s, mat_from(a, knee - a, (0, -1, 0)))
            rig.set('shin.' + s, mat_from(knee, ankle - knee, (0, -1, 0)))
            fd = Vector(leg.get('foot_dir', (0, -1, -0.35)))
            rig.set('foot.' + s, mat_from(ankle, fd, Vector((0, 0, 1))))
        else:
            # planted at the rest stance
            a = rig.get('pelvis') @ (rig.rest['pelvis'].inverted() @ rig.head('thigh.' + s))
            l1, l2 = rig.length['thigh.' + s], rig.length['shin.' + s]
            knee, ankle = two_bone_ik(a, rig.head('foot.' + s), l1, l2, a + Vector((sx * 0.3, -1.5, -0.4)))
            rig.set('thigh.' + s, mat_from(a, knee - a, (0, -1, 0)))
            rig.set('shin.' + s, mat_from(knee, ankle - knee, (0, -1, 0)))
            rig.set('foot.' + s, mat_from(ankle, Vector((0, -1, -0.35)), Vector((0, 0, 1))))
        for i in range(3):
            rig.fk('toe%d.%s' % (i, s), qrot((1, 0, 0), (leg or {}).get('toe', 0.0)))
    rig.apply()
    c.jaw_piv.rotation_euler = (math.radians(28 * k.get('jaw', 0.0)), 0, 0)
    c.mt['eye_e'].inputs['Strength'].default_value = k.get('glow', 8.0)


def key(c, f):
    c.rig.key(f)
    c.jaw_piv.keyframe_insert('rotation_euler', frame=f)
    c.mt['eye_e'].inputs['Strength'].keyframe_insert('default_value', frame=f)
