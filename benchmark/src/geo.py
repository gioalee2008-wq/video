"""Procedural geometry helpers (pure numpy) + small Blender wrappers.

Every mesh in the film is generated here from math: no external assets.
"""
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Quaternion


# --------------------------------------------------------------------------
# Blender object helpers
# --------------------------------------------------------------------------
def link(ob, parent=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0), parent=None, size=0.05):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    link(ob, parent)
    ob.location = loc
    return ob


def mesh_obj(name, verts, faces, mat=None, smooth=True, recalc=True, parent=None,
             loc=None, rot=None, subsurf=0, mats=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [],
                   [tuple(int(i) for i in f) for f in faces])
    me.validate()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    me.update()
    if smooth:
        me.shade_smooth()
    if mat is not None:
        me.materials.append(mat)
    for m in (mats or []):
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    link(ob, parent)
    if loc is not None:
        ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    if subsurf:
        md = ob.modifiers.new("sub", 'SUBSURF')
        md.levels = subsurf
        md.render_levels = subsurf
    return ob


# --------------------------------------------------------------------------
# Rounded box (true constant-radius rounding, smooth shaded)
# --------------------------------------------------------------------------
def rbox_geo(size, r, nf=2, nr=4, center=(0, 0, 0)):
    half = np.array(size, float) / 2.0
    r = min(r, float(half.min()) * 0.98)
    inner = half - r
    a = nf / float(nf + nr)
    n = nf + nr
    us = np.linspace(-1, 1, 2 * n + 1)
    verts = {}
    vlist = []
    faces = []

    def vid(p):
        key = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        i = verts.get(key)
        if i is None:
            i = len(vlist)
            verts[key] = i
            vlist.append(p)
        return i

    cfg = [(0, 1, (1, 2)), (0, -1, (2, 1)), (1, 1, (2, 0)), (1, -1, (0, 2)),
           (2, 1, (0, 1)), (2, -1, (1, 0))]
    for k, s, (i, j) in cfg:
        idx = np.zeros((len(us), len(us)), int)
        for ai, u in enumerate(us):
            for bj, w in enumerate(us):
                p = [0.0, 0.0, 0.0]
                p[k] = float(s)
                p[i] = float(u)
                p[j] = float(w)
                idx[ai, bj] = vid(p)
        for ai in range(len(us) - 1):
            for bj in range(len(us) - 1):
                faces.append((idx[ai, bj], idx[ai + 1, bj], idx[ai + 1, bj + 1], idx[ai, bj + 1]))
    P = np.array(vlist)
    out = np.zeros_like(P)
    for ax in range(3):
        u = P[:, ax]
        au = np.abs(u)
        out[:, ax] = np.where(au <= a, u / a * inner[ax],
                              np.sign(u) * (inner[ax] + (au - a) / (1 - a) * r))
    q = np.clip(out, -inner, inner)
    d = out - q
    L = np.linalg.norm(d, axis=1)
    m = L > 1e-9
    out[m] = q[m] + d[m] / L[m, None] * r
    return out + np.array(center, float), faces


def rbox(name, size, r, mat=None, loc=(0, 0, 0), rot=None, parent=None, nf=2, nr=4,
         center=(0, 0, 0), deform=None):
    v, f = rbox_geo(size, r, nf, nr, center)
    if deform is not None:
        v = deform(v)
    return mesh_obj(name, v, f, mat, parent=parent, loc=loc, rot=rot)


# --------------------------------------------------------------------------
# Tubes / lathes (generalised cylinders along a path)
# --------------------------------------------------------------------------
def tube_geo(path, rx, ry=None, seg=12, caps=True, side=None):
    path = np.asarray(path, float)
    N = len(path)
    rx = np.broadcast_to(np.asarray(rx, float), (N,)).copy()
    ry = rx.copy() if ry is None else np.broadcast_to(np.asarray(ry, float), (N,)).copy()
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    ref = np.array(side if side is not None else [1.0, 0.0, 0.0], float)
    if abs(np.dot(ref / np.linalg.norm(ref), T[0])) > 0.95:
        ref = np.array([0.0, 1.0, 0.0]) if abs(T[0][1]) < 0.9 else np.array([0.0, 0.0, 1.0])
    n = ref - np.dot(ref, T[0]) * T[0]
    n /= np.linalg.norm(n)
    th = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    verts = []
    for i in range(N):
        n = n - np.dot(n, T[i]) * T[i]
        n /= np.linalg.norm(n)
        b = np.cross(T[i], n)
        for t in th:
            verts.append(path[i] + rx[i] * math.cos(t) * n + ry[i] * math.sin(t) * b)
    faces = []
    for i in range(N - 1):
        for j in range(seg):
            a = i * seg + j
            b2 = i * seg + (j + 1) % seg
            faces.append((a, b2, b2 + seg, a + seg))
    if caps:
        c0 = len(verts)
        verts.append(path[0])
        for j in range(seg):
            faces.append((c0, (j + 1) % seg, j))
        c1 = len(verts)
        verts.append(path[-1])
        base = (N - 1) * seg
        for j in range(seg):
            faces.append((c1, base + j, base + (j + 1) % seg))
    return np.array(verts), faces


def lathe_geo(profile, seg=32, caps=True):
    """profile: list of (radius, z)."""
    pr = np.asarray(profile, float)
    path = np.stack([np.zeros(len(pr)), np.zeros(len(pr)), pr[:, 1]], 1)
    return tube_geo(path, pr[:, 0], seg=seg, caps=caps, side=(1, 0, 0))


def bone_geo(L, r_mid, r_end, seg=10, n=14, knob=0.09, rng=None, taper=1.0, bulge=0.0, bulge_at=0.3):
    """Limb segment from z=0..L with knobby (bony) ends and an optional sinewy muscle bulge."""
    t = np.linspace(0, 1, n)
    prof = r_mid * (1 + (taper - 1) * t) + (r_end - r_mid) * (np.exp(-(t / knob) ** 2) + np.exp(-((1 - t) / knob) ** 2))
    prof = prof + bulge * np.exp(-((t - bulge_at) / 0.16) ** 2)
    if rng is not None:
        prof = prof * (1 + 0.06 * rng.standard_normal(n))
    path = np.stack([np.zeros(n), np.zeros(n), t * L], 1)
    # extend slightly so neighbouring segments overlap at joints
    path[0, 2] -= r_end * 0.6
    path[-1, 2] += r_end * 0.6
    prof[0] *= 0.55
    prof[-1] *= 0.55
    return tube_geo(path, prof, seg=seg, caps=True, side=(1, 0, 0))


def sphere_geo(r, nu=24, nv=16, rz=None, ry=None, zmin=-1.0, zmax=1.0, axis='z'):
    """UV sphere (optionally a band between normalised zmin..zmax)."""
    rx = r
    ry = r if ry is None else ry
    rz = r if rz is None else rz
    vs = []
    th0, th1 = math.acos(np.clip(zmax, -1, 1)), math.acos(np.clip(zmin, -1, 1))
    rows = []
    for i in range(nv + 1):
        th = th0 + (th1 - th0) * i / nv
        row = []
        for j in range(nu):
            ph = 2 * math.pi * j / nu
            p = (rx * math.sin(th) * math.cos(ph), ry * math.sin(th) * math.sin(ph), rz * math.cos(th))
            row.append(len(vs))
            vs.append(p)
        rows.append(row)
    faces = []
    for i in range(nv):
        for j in range(nu):
            faces.append((rows[i][j], rows[i][(j + 1) % nu], rows[i + 1][(j + 1) % nu], rows[i + 1][j]))
    v = np.array(vs)
    if axis == 'y':   # pole along -Y (front of a face)
        v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    return v, faces


def superellipsoid_geo(size, e1=0.3, e2=0.6, nu=48, nv=24):
    sx, sy, sz = [s / 2 for s in size]
    vs = []
    rows = []

    def spow(x, p):
        return np.sign(x) * np.abs(x) ** p
    for i in range(nv + 1):
        eta = -math.pi / 2 + math.pi * i / nv
        row = []
        for j in range(nu):
            om = -math.pi + 2 * math.pi * j / nu
            x = sx * spow(math.cos(eta), e2) * spow(math.cos(om), e1)
            y = sy * spow(math.cos(eta), e2) * spow(math.sin(om), e1)
            z = sz * spow(math.sin(eta), e2)
            row.append(len(vs))
            vs.append((x, y, z))
        rows.append(row)
    faces = []
    for i in range(nv):
        for j in range(nu):
            faces.append((rows[i][j], rows[i][(j + 1) % nu], rows[i + 1][(j + 1) % nu], rows[i + 1][j]))
    return np.array(vs), faces


def grid_geo(nx, ny, fn):
    """Open grid surface: fn(u, v) -> (x, y, z) arrays, u,v in [0,1]."""
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny), indexing='ij')
    X, Y, Z = fn(u, v)
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    faces = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            a = i * ny + j
            faces.append((a, a + ny, a + ny + 1, a + 1))
    return verts, faces


# --------------------------------------------------------------------------
# Orientation helpers
# --------------------------------------------------------------------------
def basis_quat(x, y, z):
    m = Matrix((x, y, z)).transposed()
    return m.to_quaternion()


def look_quat(pos, target, up=(0, 0, 1), roll=0.0):
    """Camera orientation: local -Z toward target, local +Y toward up."""
    f = (Vector(target) - Vector(pos)).normalized()
    upv = Vector(up)
    r = f.cross(upv)
    if r.length < 1e-6:
        r = f.cross(Vector((0, 1, 0)))
    r.normalize()
    u = r.cross(f).normalized()
    q = basis_quat(r, u, -f)
    if roll:
        q = Quaternion(f, roll) @ q
    return q


def seg_quat(a, b, side=None):
    d = (Vector(b) - Vector(a)).normalized()
    if side is None:
        return d.to_track_quat('Z', 'Y')
    s = Vector(side)
    s = (s - d * s.dot(d))
    if s.length < 1e-6:
        return d.to_track_quat('Z', 'Y')
    s.normalize()
    y = d.cross(s)
    return basis_quat(s, y, d)


# --------------------------------------------------------------------------
# Small numeric helpers for animation
# --------------------------------------------------------------------------
def clamp01(x):
    return max(0.0, min(1.0, x))


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def smoother(x):
    x = clamp01(x)
    return x * x * x * (x * (x * 6 - 15) + 10)


def ease_in_out(x, p=3.0):
    x = clamp01(x)
    return 0.5 * (2 * x) ** p if x < 0.5 else 1 - 0.5 * (2 * (1 - x)) ** p


def ease_out_back(x, s=1.70158):
    x = clamp01(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def ramp(f, f0, f1):
    if f1 == f0:
        return 1.0 if f >= f1 else 0.0
    return clamp01((f - f0) / float(f1 - f0))


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def wobble(t, seed=0.0, freqs=(1.0, 2.31, 4.07, 7.93), amps=(1.0, 0.5, 0.25, 0.12)):
    """Deterministic smooth noise in roughly [-1, 1]."""
    s = 0.0
    tot = 0.0
    for k, (fq, am) in enumerate(zip(freqs, amps)):
        s += am * math.sin(fq * t * 2 * math.pi + seed * (1.7 + k * 2.3) + k * 1.13)
        tot += am
    return s / tot


def keyframes(f, keys, ease=smooth):
    """Piecewise interpolation of (frame, value) keys (value: float or Vector)."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            t = ease((f - f0) / float(f1 - f0))
            if isinstance(v0, (int, float)):
                return v0 + (v1 - v0) * t
            return Vector(v0).lerp(Vector(v1), t)
    return keys[-1][1]
