"""Street, family portrait and morning landing for Midnight."""

from math import pi, sin, cos
import bpy
import numpy as np
from mathutils import Vector
from pipeline import geo as G, materials as M, boy as B, face as F, creature as C, render, episode
from night import mask, voice_envelope
from cut import WORK


def box(size, location, mat, bevel=0.012, rotation=None, parent=None):
    return G.rbox("trim", size, bevel, mat, location, rot=rotation, parent=parent, nf=1, nr=2)


def light(name, pos, point, power, color, size):
    data = bpy.data.lights.new(name, "AREA")
    ob = bpy.data.objects.new(name, data)
    G.link(ob)
    data.energy, data.color, data.size = power, color, size
    ob.location = pos
    ob.rotation_euler = (Vector(point) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return ob


def camera(p, pos, target, lens, roll=0, focus=None):
    cam = p.scene.camera
    cam.location = pos
    cam.rotation_quaternion = G.look_quat(Vector(pos), Vector(target), roll=roll)
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = (Vector(pos) - Vector(focus or target)).length
    cam.data.dof.aperture_fstop = 3.2


def build(stage):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p = episode.Production("episodes.ep01_midnight")
    sc = p.scene = bpy.context.scene
    sc.world = bpy.data.worlds.new("sky")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.065, 0.094, 0.18, 1)
    cam = bpy.data.objects.new("lens", bpy.data.cameras.new("lens"))
    G.link(cam)
    sc.camera = cam
    cam.rotation_mode = "QUATERNION"
    cam.data.clip_start = 0.01
    render.setup(sc, "preview")
    sc.cycles.samples = 3
    p.stage = stage
    if stage == "town":
        street(p)
    else:
        home(p)
    return p


def street(p):
    p.cr = C.build()
    mask(p.cr)
    roof = M.principled("slate", (0.024, 0.039, 0.07), 0.52)[0]
    trim = M.principled("trim", (0.34, 0.38, 0.41), 0.57)[0]
    siding = [
        M.principled("stucco", col, 0.78)[0]
        for col in [(0.19, 0.22, 0.29), (0.09, 0.15, 0.16), (0.32, 0.21, 0.14)]
    ]
    asphalt, nt, bs = M.principled("wet road", (0.026, 0.035, 0.048), 0.39)
    M.add_bump(nt, bs, scale=12, strength=0.24, dist=0.003)
    box((12, 55, 0.12), (0, 8, -0.06), asphalt)
    windows, p.glow = M.emission("windows", (1, 0.45, 0.12), 4)
    amber = M.emission("porch", (1, 0.36, 0.09), 12)[0]
    for side in [-1, 1]:
        box((1.16, 45, 0.15), (side * 3, 9, 0.02), siding[0])
        for row in range(-1, 5):
            y = row * 6.4
            x = 3.6 * side
            box((4.8, 5.45, 4.2), (x + 2.4 * side, y, 2.1), siding[(row + side) % 3])
            box((0.12, 5.5, 0.12), (x, y, 2.2), trim)
            for s in [-1, 1]:
                box((5.7, 3.55, 0.19), (x + 2.34 * side, y + s * 1.49, 4.88), roof, 0.03, (-s * 0.52, 0, 0))
            # full gable and attic vent
            G.mesh_obj(
                "gable", [(x, y - 2.72, 4.18), (x, y + 2.72, 4.18), (x, y, 5.74)], [(0, 1, 2)], siding[0]
            )
            for z in [1.32, 3.25]:
                for k in [-1, 1]:
                    yc = y + 1.57 * k
                    box((0.18, 1.17, 1.41), (x, yc, z), trim)
                    box((0.04, 1.03, 1.26), (x - side * 0.11, yc, z), windows)
                    box((0.04, 0.06, 1.28), (x - side * 0.14, yc, z), roof)
                    box((0.04, 1.03, 0.05), (x - side * 0.14, yc, z + 0.15), roof)
            box((0.23, 1.21, 2.15), (x, y, 1.12), trim)
            box((0.14, 0.98, 2.05), (x - side * 0.13, y, 1.1), roof)
            for z in [0.65, 1.54]:
                box((0.05, 0.76, 0.69), (x - side * 0.2, y, z), siding[1])
            box((0.82, 1.84, 0.13), (x - side * 0.34, y, 2.87), roof)
            box((0.16, 0.15, 0.24), (x - side * 0.12, y - 0.77, 1.84), amber)
            if row % 2 == 0:
                light(
                    "porch",
                    (x - side * 0.35, y - 0.78, 1.82),
                    (x - side * 1.5, y, 0.1),
                    32,
                    (1, 0.43, 0.18),
                    0.35,
                )
            box((0.12, 0.12, 5.1), (side * 2.47, y + 2.83, 2.5), roof)
            for offset in [0, 0.3]:
                G.mesh_obj(
                    "cable",
                    *G.tube_geo(
                        [
                            (side * 2.47, y + 2.83 + k * 1.6, 5 + offset - 0.39 * sin(k * pi / 4))
                            for k in range(5)
                        ],
                        0.019,
                    ),
                    roof,
                )
    sky = M.sky_backdrop("horizon", (0.008, 0.017, 0.065), (0.034, 0.076, 0.155), 0.85)
    box((65, 0.1, 42), (0, 32, 9), sky)
    moon = M.emission("moon", (1, 0.91, 0.72), 4)[0]
    G.mesh_obj("moon", *G.sphere_geo(1.4), moon, loc=(0.6, 30, 9.6))
    light("sky", (-1, 5, 11), (0, 2, 0), 610, (0.29, 0.56, 1), 7)
    light("rim", (0, 5, 3), (0, 0, 1), 145, (0.24, 0.57, 1), 2)
    light("streetlamp", (-1, -3, 3), (1, 0, 1.4), 60, (1, 0.48, 0.23), 1)
    p.scene.view_settings.exposure = -0.16
    p.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.012, 0.026, 0.06, 1)
    rng = np.random.default_rng(500)
    for k in range(-9, 10):
        h = rng.uniform(2.4, 6)
        box((1.8, 2, h), (k * 1.47, 28 + rng.random(), h / 2), roof)
        box((0.12, 0.12, 1.36), (k * 1.47, 28, h + 0.5), roof)
    for j in range(-3, 13):
        box((0.082, 1.3, 0.006), (0, j * 2.24, 0.002), trim, 0.002)
    for i in range(90):
        G.mesh_obj(
            "star",
            *G.sphere_geo(rng.uniform(0.007, 0.036), 8, 6),
            moon,
            loc=(rng.uniform(-11, 11), 29, rng.uniform(6, 23)),
        )


def town_pose(p, name, u, t):
    rig = p.cr.rig.ob
    p.hide_creature(name == "blackout")
    p.glow.inputs["Strength"].default_value = 4.5 if t < 6.35 else 0.012
    if name == "blackout":
        camera(p, (-0.9 + 0.8 * u, -9 + 2 * u, 7 - 1.8 * u), (0, 3, 1.4), 23)
        return
    if name == "street":
        phase = u * 4
        swing = sin(pi * phase)
        rig.location = (0.4 + 0.36 * u + 0.052 * swing, 2.6 - 2.8 * u, 0)
        rig.rotation_euler.z = 0.14
        pose = dict(
            hunch=0.39,
            lean=7,
            neck_pitch=13,
            twist=11 * cos(pi * phase),
            side=4 * swing,
            head_look=(1.9 * G.ramp(u, 0.6, 0.93), -3, 1.3),
            pelvis_offset=(0, 0, -0.102 + 0.044 * swing**2),
            arm_fwd_L=-26 * cos(pi * phase),
            arm_fwd_R=26 * cos(pi * phase),
        )
        for side, sign, off in [("L", 1, 0), ("R", -1, 1)]:
            stride = (phase + off) % 2
            # During stance the ankle travels backward at pelvis speed.
            y = 0.7 * (stride - 0.5) if stride < 1 else 0.35 - 0.7 * G.smooth(stride - 1)
            pose["leg_" + side] = dict(target=(sign * 0.132, y, 0.09 + 0.16 * max(0, -sin(pi * stride))))
        camera(p, (-0.4 + 0.56 * u, -3.55 - 0.42 * u, 0.53), (0.46, 1.9 - 2.4 * u, 1.19), 37, -0.05)
    else:
        rig.location = (2.31, -0.32, 0.07)
        knock = sum(max(0, 1 - abs(u - beat) * 6) for beat in (0.38, 0.68))
        rig.rotation_euler.z = pi / 2
        pose = dict(
            hunch=0.52,
            lean=9,
            head_look=(0, -1.4, 1.4),
            pelvis_offset=(0, 0, -0.08),
            arm_L=dict(
                target=(
                    0.27,
                    -0.68 - 0.126 * knock,
                    1.38 + 0.16 * u,
                ),
                pole=(1, 0, 0.7),
                hand_dir=(0, -0.48, 0.88),
                spread=0.8,
            ),
        )
        camera(p, (1.68, -2.1 + 0.4 * u, 1.3), (2.97, -0.16, 1.47), 35, 0.06)
    C.pose(p.cr, pose)


def direct(p, name, u, t):
    if p.stage == "town":
        town_pose(p, name, u, t)
    else:
        home_pose(p, name, u, t)
    bpy.context.view_layer.update()


def relative(mother=False):
    clothes = B.materials()
    clothes["hoodie"] = M.fabric("wool", (0.47, 0.18, 0.09) if mother else (0.054, 0.115, 0.156))
    clothes["rib"] = M.fabric("knit", (0.18, 0.048, 0.02) if mother else (0.025, 0.043, 0.073))
    adult = B.build(clothes, rng_seed=18)
    for lock in adult.hair[1:]:
        lock.hide_render = True
    head = adult.head
    hair = clothes["hair"]
    for side in [-1, 1]:
        if mother:
            box((0.092, 0.31, 0.49), (0.171, 0.035, -0.041), hair, 0.045, (0, side * 0.04, 0), head)
            box((0.155, 0.20, 0.105), (0.091, -0.072, 0.129), hair, 0.05, (0, side * 0.28, 0), head)
        else:
            box((0.04, 0.185, 0.104), (0.156, -0.033, 0.054), hair, 0.018, parent=head)
            box((0.035, 0.15, 0.029), (0.167, -0.025, 0.023), clothes["string"], 0.014, parent=head)
            box((0.028, 0.17, 0.092), (0.151, -0.02, -0.101), hair, 0.013, parent=head)
            box((0.045, 0.10, 0.072), (0.14, -0.088, -0.117), hair, 0.02, parent=head)
    if mother:
        box((0.39, 0.16, 0.49), (0, 0.115, -0.04), hair, 0.064, parent=head)
    else:
        box((0.289, 0.205, 0.055), (0, -0.052, -0.137), hair, 0.025, parent=head)
        box((0.31, 0.214, 0.064), (0, -0.064, 0.141), hair, 0.025, (0, -0.045, 0.012), head)
        for j in range(9):
            x = (j - 4) * 0.032
            path = [
                (x - 0.033, -0.082, 0.146),
                (x - 0.012, -0.132, 0.159),
                (x + 0.024, -0.154, 0.122 + 0.013 * sin(j * 0.68)),
            ]
            G.mesh_obj("swept fringe", *G.tube_geo(path, [0.034, 0.027, 0.005]), hair, parent=head)
        for j in range(-4, 5):
            box(
                (0.038, 0.029, 0.038),
                (0.026 * j, -0.144, -0.126 + 0.009 * cos(j * 1.4)),
                hair,
                0.011,
                parent=head,
            )
        for side in [-1, 1]:
            box((0.048, 0.01, 0.014), (0.026 * side, -0.152, -0.041), hair, 0.004, (0, 0.24 * side, 0), head)
        # Heavy lower eyelids, silver at the temples.
        for side in [-1, 1]:
            path = [
                (side * 0.03, -0.146, -0.033),
                (side * 0.058, -0.146, -0.043),
                (side * 0.095, -0.146, -0.036),
            ]
            G.mesh_obj("crease", *G.tube_geo(path, [0.0005, 0.0025, 0.001]), clothes["lipline"], parent=head)
    return adult


def snapshot(p, pose_child=B.pose, picture=WORK / "portrait.png"):
    mother = relative(True)
    mother.rig.ob.location = (0.108, 0, -0.02)
    mother.rig.ob.rotation_euler.z = -0.18
    B.pose(mother, dict(head_roll=-12, face=dict(mouth_smile=1, mouth_wide=0.81, eye_squint=0.26)))
    child = p.boy
    child.rig.ob.location = (-0.113, -0.21, 0.036)
    child.rig.ob.scale = (0.75,) * 3
    pose_child(child, dict(head_roll=12, face=dict(mouth_smile=1, mouth_open=0.39, mouth_teeth=0.45)))
    camera(p, (0, -1.76, 1.07), (0, -0.1, 1.018), 58)
    box((8, 0.18, 6), (0, 2, 1), M.principled("backdrop", (0.12, 0.36, 0.35))[0])
    light("portrait", (-0.7, -1, 2), (0, 0, 1), 55, (1, 0.78, 0.53), 1.1)
    light("ribbon", (0.5, 0.65, 2), (0, 0, 1), 115, (1, 0.61, 0.24), 0.7)
    p.scene.render.filepath = str(picture)
    bpy.ops.render.render(write_still=True)
    for obj in p.scene.objects:
        if obj.type != "CAMERA":
            obj.hide_render = True

    paper, nt, shader = M.principled("photograph", (0.6, 0.5, 0.4), 0.48)
    image = nt.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(picture))
    uv = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    xy = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(uv.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], xy.inputs[0])
    nt.links.new(sep.outputs["Z"], xy.inputs[1])
    nt.links.new(xy.outputs[0], image.inputs[0])
    nt.links.new(image.outputs[0], shader.inputs["Base Color"])
    wood = M.wood("walnut", (0.043, 0.017, 0.01), (0.15, 0.055, 0.018))
    brass = M.principled("antique", (0.58, 0.29, 0.075), 0.32, 0.67)[0]
    mat = M.principled("card", (0.86, 0.74, 0.55))[0]
    ink = M.principled("ink", (0.012, 0.005, 0.003))[0]
    box((3, 2, 0.06), (0, 0, -0.03), wood)
    box((0.36, 0.06, 0.59), (0, 0, 0.295), wood)
    box((0.331, 0.013, 0.562), (0, -0.03, 0.295), brass)
    box((0.318, 0.013, 0.55), (0, -0.036, 0.295), mat)
    box((0.286, 0.004, 0.508), (0, -0.043, 0.297), paper, 0.001)
    box((0.307, 0.01, 0.113), (0, -0.048, 0.096), mat, 0.002)
    for z, label, size in [(0.119, "MOM", 0.051), (0.074, "1989  –  2023", 0.034)]:
        font = bpy.data.curves.new("engraving", "FONT")
        font.body, font.size = label, size
        font.align_x, font.align_y = "CENTER", "CENTER"
        font.materials.append(ink)
        ob = bpy.data.objects.new("dedication", font)
        G.link(ob)
        ob.rotation_euler.x = pi / 2
        ob.location = (0, -0.055, z)
    box((0.036, 0.009, 0.165), (0.117, -0.052, 0.52), ink, 0.001, (0, -0.79, 0))
    wax = M.principled("wax", (0.58, 0.48, 0.28))[0]
    flame = M.emission("fire", (1, 0.45, 0.053), 9)[0]
    G.mesh_obj("votive", *G.tube_geo([(-0.199, -0.112, 0), (-0.199, -0.112, 0.174)], 0.04, seg=32), wax)
    G.mesh_obj("flame", *G.sphere_geo(0.008, rz=0.024), flame, loc=(-0.199, -0.112, 0.199))
    p.candle = light("candle", (-0.19, -0.16, 0.22), (0, 0, 0.23), 1.7, (1, 0.38, 0.12), 0.069)
    light("moon", (0.48, -0.54, 0.78), (0, 0, 0.28), 7, (0.53, 0.73, 1), 0.55)


def home(p):
    p.boy = B.build()
    if p.stage == "photo":
        snapshot(p)
        return
    p.dad = relative()
    # The iris contracts to a pin and the whites catch the same light as the visitor.
    p.stare, _ = F.eye_material("borrowed", (0.001,) * 3, (0.001,) * 3, R=0.009)
    nt = p.stare.node_tree
    shader = nt.nodes["Principled BSDF"]
    nt.links.new(shader.inputs["Base Color"].links[0].from_socket, shader.inputs["Emission Color"])
    nt.links.remove(shader.inputs["Emission Strength"].links[0])
    shader.inputs["Emission Strength"].default_value = 2.1
    p.dad.rig.ob.location = (0.18, 0.23, 0)
    p.dad.rig.ob.scale = (1.39, 1.24, 1.33)
    p.dad.rig.ob.rotation_euler.z = -0.50
    p.cr = C.build()
    mask(p.cr)
    p.hide_creature(True)
    landing(p)
    p.speech = voice_envelope()


def landing(p):
    wood = M.wood("walnut", (0.085, 0.042, 0.02), (0.3, 0.13, 0.034))
    panel = M.principled("wainscot", (0.055, 0.12, 0.127))[0]
    wall = M.wallpaper("hall", (0.48, 0.36, 0.25), (0.42, 0.33, 0.22), (0.6, 0.54, 0.46))
    box((8, 9, 0.13), (0, -1, -0.065), wood)
    for side, y in [(-1, 1.76), (1, -4.6)]:
        box((8, 0.15, 4), (0, y, 2), wall)
        box((8, 0.12, 0.76), (0, y + side * 0.09, 0.38), panel)
        for h in [0.089, 0.75]:
            box((8, 0.15, 0.07), (0, y + side * 0.11, h), wood)
        for j in range(-9, 10):
            box((0.05, 0.091, 0.61), (j * 0.42, y + side * 0.12, 0.41), wood)
    box((0.18, 8, 4), (2, -1.2, 2), wall)
    for x in [-1.35, 1.55]:
        for y in [1.63, -4.48]:
            box((0.56, 0.074, 0.76), (x, y, 1.52), wood)
            box((0.49, 0.086, 0.69), (x, y, 1.52), panel)
            box((0.37, 0.09, 0.51), (x, y, 1.52), wall)
    for z in [1.09, 1.91, 2.73]:
        box((0.095, 6, 0.11), (-1.95, -1, z), wood)
    for y in range(-4, 2):
        box((0.115, 0.09, 3.1), (-1.95, y, 1.6), wood)
    glass, p.window = M.emission("sunrise", (1, 0.74, 0.41), 2)
    box((0.08, 7, 4), (-2.08, -1, 2), glass)
    p.sun = light("morning", (-1.62, -2.67, 2.12), (0, 0.24, 1.2), 362, (1, 0.69, 0.39), 0.42)
    p.fill = light("fill", (1.5, -0.71, 2.01), (0, -0.35, 1.1), 38, (0.5, 0.71, 1), 1.7)
    p.edge = light("edge", (-0.55, 1.4, 2.47), (0, -0.3, 1.55), 155, (1, 0.76, 0.44), 0.68)


def run_to_dad(p, u, t):
    phase = 8 * pi * u
    child = p.boy
    child.rig.ob.location = (-0.41 + 0.035 * sin(phase), -3.25 + 2.58 * u, 0.048 * abs(sin(phase)))
    child.rig.ob.rotation_euler.z = pi - 0.27 * u
    controls = dict(face=F.EXPRESSIONS["fear"], chest_pitch=12, head_pitch=-23, head_yaw=-8)
    for label, side in [("L", 1), ("R", -1)]:
        controls["arm_" + label] = dict(
            target=(side * 0.22, -0.23 * side * cos(phase) - 0.08, 0.65 + 0.07 * sin(phase))
        )
    B.pose(child, controls)
    for label, side in [("L", 1), ("R", -1)]:
        child.rig.fk("thigh." + label, B.qrot((1, 0, 0), -35 * side * cos(phase) + 13))
        child.rig.fk("shin." + label, B.qrot((1, 0, 0), -18 - 42 * max(0, side * sin(phase))))
        child.rig.fk("foot." + label)
    child.rig.apply()
    camera(
        p,
        (0.52 + 0.58 * u, -4.38 + 2.31 * u, 1.22 + 0.04 * sin(phase)),
        (-0.39 + 0.33 * u, -3.27 + 3.28 * u, 1.04),
        25,
        -0.035,
    )


def home_pose(p, name, u, t):
    if name == "memory":
        camera(
            p,
            (0.17 - 0.19 * u, -1.08 + 0.24 * u, 0.42 - 0.19 * u),
            (-0.01, -0.04, 0.328 - 0.082 * u),
            48,
            -0.075 + 0.08 * u,
            focus=(0, -0.04, 0.31),
        )
        p.candle.data.energy = 1.21 + 0.17 * sin(13 * t) + 0.19 * sin(22 * t)
        return
    # Morning slowly loses its warmth while Dad gives his answer.
    change = G.smooth(G.ramp(t, 49.8, 57.82))
    speech = min(1, p.speech[round(t * 30)] * 5.9)
    p.sun.data.energy = 242 - 209 * change
    p.fill.data.energy = 25 - 19 * change
    p.edge.data.energy = 112 - 84 * change
    p.dad.rig.ob.rotation_euler.z = -0.50
    sinister = G.smooth(G.ramp(t, 54.1, 57.7))
    speaking = speech if 46 < t < 58 else 0
    dadface = dict(
        brow_inner=0.75 * (1 - change),
        brow_down=0.5 * change,
        eye_squint=0.23 * (1 - change),
        eye_wide=0.18 + 0.74 * change,
        look_z=-0.5 + 0.51 * change,
        mouth_frown=0.54 * (1 - change),
        mouth_smile=sinister,
        mouth_wide=0.39 + 0.61 * change,
        mouth_open=0.64 * speaking + 0.18 * sinister,
        mouth_teeth=0.42 * speaking + 0.46 * sinister,
        pupil=1 - 0.7 * change,
        eye_blink=max(0, 1 - abs(t - 46.62) * 8),
    )
    stretch = G.smooth(G.ramp(t, 55.45, 57.64))
    lock = G.smooth(G.ramp(t, 56.64, 56.94))
    p.dad.face.mouth.scale.x = 1 + 1.56 * stretch
    p.dad.face.mouth.location.z = -0.068 + 0.004 * stretch
    for eye in p.dad.face.eyes.values():
        eye.data.materials[0] = p.stare if lock > 0.5 else p.dad.mt["eye"]
        eye.scale.z = 1 - 0.32 * lock
    if name in ("smile", "shadow"):
        dadface.update(
            brow_arch=stretch,
            brow_raise_L=0.86 * stretch,
            mouth_teeth=0.21 * speaking,
            mouth_open=0.44 * speaking + 0.46 * stretch,
            mouth_smile=1.45 * stretch,
            mouth_skew=0.38 * stretch,
            eye_wide=0.72,
            eye_blink=0.95 * max(0, 1 - abs(t - 56.8) * 10),
        )
        p.sun.data.energy *= 1 - 0.66 * stretch
        p.fill.data.energy *= 1 - 0.43 * stretch
        p.edge.data.energy *= 1 + 1.4 * stretch
    B.pose(
        p.dad,
        dict(
            face=dadface,
            head_pitch=13 - 17 * change + 11 * stretch,
            head_roll=-2 + 10 * change + 16 * lock,
            chest_pitch=3 + 7 * change,
            head_yaw=2 * change,
            breath=0.35 * sin(3 * t),
        ),
    )
    if name == "rush":
        run_to_dad(p, u, t)
        return
    child = p.boy
    child.rig.ob.location = (-0.41, -0.67, 0)
    child.rig.ob.rotation_euler.z = pi - 0.57
    nod = sin(u * 3.9 * pi) if name == "nod" else 0
    explaining = name == "explain"
    face = F.blend((0.75, "fear"), (0.18 + 0.34 * change, "terror"))
    face.update(look_z=0.72, eye_blink=0.94 * max(0, nod), mouth_open=0.18 + 0.3 * change)
    pose = dict(face=face, head_pitch=-17 + 13 * nod, shrug=0.35, breath=0.52 * sin(t * 5))
    if explaining:
        face["mouth_open"] = 0.14 + 0.62 * speech
        pose.update(
            head_roll=6 * sin(10 * t),
            arm_R=dict(target=(-0.24, -0.19, 0.81 + 0.13 * sin(u * pi)), pole=(-0.56, 0, 0.6)),
            arm_L=dict(target=(0.12, -0.25, 0.79 + 0.075 * cos(t * 8))),
        )
    B.pose(child, pose)
    if name in ("explain", "nod", "dread"):
        lens = {"explain": 26, "nod": 30, "dread": 33}[name]
        camera(p, (-0.061 - 0.063 * u, -0.139, 1.42), (-0.4, -0.67, 1.093), lens, 0.03 - 0.05 * u)
    elif name == "shadow":
        shadow(p, u)
    else:
        approach = {"question": 0.04 * u, "father": 0.11 + 0.10 * u, "smile": 0.19 + 0.099 * u}[name]
        camera(
            p,
            (-0.43 + 0.40 * approach, -0.87 + approach, 1.37 + 0.22 * approach),
            (0.106 + 0.047 * stretch, 0.11 - 0.07 * change, 1.44 + 0.04 * change),
            35 + 3 * approach - 3 * stretch,
            -0.11 * change,
        )


def shadow(p, u):
    # Hard morning light projects the same rig. The shadow lifts its own hand.
    rise = G.smooth(G.ramp(u, 0.04, 0.49))
    tilt = G.smooth(G.ramp(u, 0.44, 0.64))
    p.boy.rig.ob.location.x = -1.1
    p.window.inputs["Strength"].default_value = 0.32
    p.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.015, 0.018, 0.034, 1)
    p.sun.data.energy = 180 - 43 * tilt
    p.sun.data.size = 0.052
    p.sun.location = (-1.30, -3, 1.14)
    p.sun.rotation_euler = (Vector((0.2, 0.22, 1.3)) - p.sun.location).to_track_quat("-Z", "Y").to_euler()
    p.edge.data.energy = 6
    p.fill.data.energy = 3
    p.hide_creature(False)
    for obj in [p.cr.body] + list(p.cr.rig.ob.children_recursive):
        obj.visible_camera = obj.visible_glossy = obj.visible_diffuse = False
    p.cr.rig.ob.location = (0.25 + 0.015 * rise, 0.42, -0.87 + 0.86 * rise)
    p.cr.rig.ob.scale = (1, 1, 1)
    hand = dict(
        target=(0.55, -0.15, 1.04 + 0.94 * rise),
        pole=(1, 0, 1.5),
        hand_dir=(0.15 - 0.24 * tilt, 0, 1),
        hand_up=(0, 1, 0),
        spread=1.5,
        curl=0.06 + 0.42 * tilt,
    )
    C.pose(p.cr, dict(hunch=0.16, head_roll=-10 + 46 * tilt, arm_L=hand, arm_out_R=18))
    camera(
        p,
        (-0.35 + 0.34 * u, -1.78 + 0.17 * u, 1.45),
        (0.76 + 0.12 * u, 1.46, 1.54 + 0.215 * rise),
        33 + 2 * u,
        0.018,
    )
    p.scene.camera.data.dof.aperture_fstop = 12
    # Open two slits of light at the projection of the visitor's eyes on the wall.
    if not hasattr(p, "glints"):
        light_mat = M.emission("reflection", (1, 0.85, 0.62), 4)[0]
        p.glints = [
            G.mesh_obj("glint", *G.sphere_geo(0.049, ry=0.005, rz=0.024), light_mat) for _ in range(2)
        ]
    bpy.context.view_layer.update()
    for eye, glint in zip(p.cr.stares, p.glints):
        direction = eye.matrix_world.translation - p.sun.location
        glint.location = p.sun.location + direction * ((1.676 - p.sun.location.y) / direction.y)
        glint.rotation_euler.y = (-10 + 46 * tilt) * pi / 180
        glint.hide_render = u < 0.32
        glint.scale.z = max(0.01, G.smooth(G.ramp(u, 0.31, 0.43)))
