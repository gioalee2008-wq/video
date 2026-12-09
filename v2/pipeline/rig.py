"""Armature rigs driven by a Python pose solver.

Bones are created from a spec list; meshes attach rigidly (bone parent) or by weights (skinned).
Each frame the animation code produces DESIRED armature-space matrices for some bones; the solver
fills the rest by forward kinematics and converts everything to pose-bone local rotations that are
keyframed (so motion blur and re-renders are exact and deterministic).
"""
import math
import numpy as np
import bpy
from mathutils import Matrix, Vector, Quaternion
from . import geo as G


def mat_from(head, y_dir, z_hint):
    """Bone frame: Y along the bone, Z as close as possible to z_hint."""
    y = Vector(y_dir).normalized()
    z = Vector(z_hint)
    x = y.cross(z)
    if x.length < 1e-6:
        z = Vector((0, 0, 1)) if abs(y.z) < 0.9 else Vector((0, 1, 0))
        x = y.cross(z)
    x.normalize()
    z = x.cross(y).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(head)
    return m


def two_bone_ik(a, target, l1, l2, pole):
    """Return the middle joint for a 2-bone chain from a to target, bending toward pole."""
    a, target, pole = Vector(a), Vector(target), Vector(pole)
    d = target - a
    L = d.length
    L = min(max(L, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    dn = d.normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    pv = (pole - a)
    pv = (pv - dn * pv.dot(dn))
    if pv.length < 1e-6:
        pv = Vector((0, 0, 1)) - dn * dn.z
    pv.normalize()
    return a + dn * x + pv * h, a + dn * L


class Rig:
    def __init__(self, name, specs, loc=(0, 0, 0)):
        """specs: list of (bone, head, tail, parent or None, z_hint)."""
        arm_data = bpy.data.armatures.new(name)
        self.ob = bpy.data.objects.new(name, arm_data)
        G.link(self.ob)
        self.ob.location = loc
        vl = bpy.context.view_layer
        vl.objects.active = self.ob
        self.ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm_data.edit_bones
        for name_, h, t, parent, zh in specs:
            b = eb.new(name_)
            b.head = h
            b.tail = t
            b.align_roll(Vector(zh))
            if parent:
                b.parent = eb[parent]
                b.use_connect = False
        bpy.ops.object.mode_set(mode='OBJECT')
        self.order = [s[0] for s in specs]
        self.parent = {s[0]: s[3] for s in specs}
        self.rest = {b.name: b.matrix_local.copy() for b in arm_data.bones}
        self.length = {b.name: b.length for b in arm_data.bones}
        for pb in self.ob.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self.D = {}

    # -- attaching meshes ----------------------------------------------------
    def attach(self, obj, bone):
        """Rigidly parent obj to bone, keeping its current (rest-pose) world transform."""
        bpy.context.view_layer.update()
        mw = obj.matrix_world.copy()
        obj.parent = self.ob
        obj.parent_type = 'BONE'
        obj.parent_bone = bone
        bpy.context.view_layer.update()
        obj.matrix_world = mw
        return obj

    def head(self, bone):
        return self.rest[bone].translation.copy()

    def tail(self, bone):
        r = self.rest[bone]
        return r.translation + r.to_3x3() @ Vector((0, self.length[bone], 0))

    # -- posing ----------------------------------------------------------------
    def begin(self):
        self.D = {}

    def fk(self, bone, q=None, offset=None):
        """Desired matrix = rest pose of `bone` rotated about its own head by armature-axes quaternion q,
        then carried along by the parent's posed transform."""
        p = self.parent[bone]
        R = self.rest[bone]
        if q is not None:
            h = R.translation
            M_ = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ R
        else:
            M_ = R.copy()
        if offset is not None:
            M_ = Matrix.Translation(Vector(offset)) @ M_
        if p is not None:
            Dp = self.get(p)
            M_ = Dp @ self.rest[p].inverted() @ M_
        self.D[bone] = M_
        return M_

    def set(self, bone, M_):
        self.D[bone] = M_

    def get(self, bone):
        if bone not in self.D:
            self.fk(bone)
        return self.D[bone]

    def world(self, bone, local=(0, 0, 0)):
        """World position of a point in a bone's frame (for contacts/IK targets)."""
        return self.ob.matrix_world @ (self.get(bone) @ Vector(local))

    def apply(self):
        for b in self.order:
            D = self.get(b)
            p = self.parent[b]
            if p is None:
                basis = self.rest[b].inverted() @ D
            else:
                basis = (self.rest[p].inverted() @ self.rest[b]).inverted() @ self.D[p].inverted() @ D
            pb = self.ob.pose.bones[b]
            loc, rot, sc = basis.decompose()
            pb.location = loc
            q = rot
            prev = pb.get('_prevq')
            if prev is not None and Quaternion(prev).dot(q) < 0:
                q = -q
            pb.rotation_quaternion = q
            pb['_prevq'] = list(q)

    def key(self, f):
        for pb in self.ob.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=f)
            pb.keyframe_insert('location', frame=f)
        self.ob.keyframe_insert('location', frame=f)
        self.ob.keyframe_insert('rotation_euler', frame=f)


def skin_weights(ob, rig, bones, power=6.0, max_inf=3):
    """Analytic vertex weights: inverse-distance-to-bone-segment (rest pose), top-k normalised."""
    me = ob.data
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    mw = np.array(ob.matrix_world)
    aw = np.linalg.inv(np.array(rig.ob.matrix_world))
    cw = (np.c_[co, np.ones(len(co))] @ mw.T) @ aw.T
    cw = cw[:, :3]
    D = []
    for b in bones:
        h = np.array(rig.head(b))
        t = np.array(rig.tail(b))
        d = t - h
        u = np.clip(((cw - h) @ d) / (d @ d), 0, 1)
        p = h + u[:, None] * d
        D.append(np.linalg.norm(cw - p, axis=1) + 1e-4)
    D = np.array(D).T
    W = D ** -power
    idx = np.argsort(-W, axis=1)[:, :max_inf]
    for bi, b in enumerate(bones):
        ob.vertex_groups.new(name=b)
    for vi in range(len(cw)):
        ws = W[vi, idx[vi]]
        ws = ws / ws.sum()
        for j, bi in enumerate(idx[vi]):
            if ws[j] > 0.01:
                ob.vertex_groups[bones[bi]].add([vi], float(ws[j]), 'REPLACE')
    mod = ob.modifiers.new('arm', 'ARMATURE')
    mod.object = rig.ob
    mw = ob.matrix_world.copy()
    ob.parent = rig.ob
    ob.matrix_parent_inverse = rig.ob.matrix_world.inverted()
    ob.matrix_world = mw
    return mod
