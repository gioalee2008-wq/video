"""Direct the V2 bedroom cast. All additional meshes live on this episode's rig."""

import math
import struct
import numpy as np
from cut import WORK
import bpy
from mathutils import Vector
from pipeline import geo as G, materials as M, face as F, episode, render, boy
from episodes import ep01_midnight as ep


def mask(c):
    # Ivory funeral mask, five tally marks, an articulated jaw and a three-tined crest.
    for ob in c.rig.ob.children_recursive:
        if (
            ob.type == "MESH"
            and ob != c.body
            and ob.name.startswith(
                ("creature_skull", "creature_jaw", "creature_eye", "creature_mouth", "creature_tooth")
            )
        ):
            ob.visible_camera = ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    ivory, nt, shader = M.principled("carved bone", (0.47, 0.335, 0.21), 0.54)
    M.add_bump(nt, shader, scale=105, strength=0.13, dist=0.0006)
    black = M.principled("lacquer", (0.002, 0.001, 0.003), 0.65, spec=0.1)[0]
    gilt = M.principled("tarnished gold", (0.49, 0.21, 0.044), 0.32, metal=0.68)[0]
    ember = M.emission("candle", (1, 0.23, 0.035), 8)[0]
    base = G.empty("mask", (0, -0.06, 2.225))
    c.rig.attach(base, "head")

    def oval(name, loc, size, material, parent=base, tilt=0):
        x, y, z = size
        return G.mesh_obj(
            name, *G.sphere_geo(x, 28, 20, ry=y, rz=z), material, loc=loc, parent=parent, rot=(0, tilt, 0)
        )

    def stroke(points, radii, material):
        G.mesh_obj("inlay", *G.tube_geo(points, radii, seg=10), material, parent=base)

    oval("hood", (0, 0.032, 0.005), (0.145, 0.14, 0.20), c.mt["skin"])
    G.rbox("death mask", (0.252, 0.18, 0.26), 0.066, ivory, (0, -0.048, 0.038), parent=base)
    oval("smile", (0, -0.116, -0.084), (0.102, 0.031, 0.052), black)
    for side in [-1, 1]:
        oval("socket", (0.056 * side, -0.137, 0.021), (0.051, 0.016, 0.049), black, tilt=side * 0.25)
        oval("eye", (0.052 * side, -0.154, 0.02), (0.006, 0.004, 0.011), ember)
        stroke(
            [(side * 0.009, -0.151, 0.058), (side * 0.05, -0.16, 0.085), (side * 0.105, -0.126, 0.073)],
            [0.008, 0.016, 0.002],
            ivory,
        )
        stroke(
            [(side * 0.062, -0.144, 0), (side * 0.063, -0.14, -0.04), (side * 0.072, -0.136, -0.063)],
            [0.013, 0.006, 0.0005],
            black,
        )
        stroke(
            [(side * 0.09, -0.142, -0.077), (side * 0.109, -0.125, -0.05), (side * 0.122, -0.093, -0.021)],
            [0.012, 0.005, 0.001],
            black,
        )
        stroke(
            [
                (side * 0.10, 0, 0.09),
                (side * 0.149, 0.021, 0.18),
                (side * 0.182, 0.04, 0.27),
                (side * 0.155, 0.06, 0.338),
            ],
            [0.043, 0.026, 0.012, 0.0006],
            c.mt["skin"],
        )
        stroke([(side * 0.1, 0, 0.13), (side * 0.135, 0.016, 0.17)], [0.036, 0.03], gilt)
        for j in range(4):
            x = side * (0.011 + 0.021 * j)
            G.rbox(
                "tooth",
                (0.016, 0.012, 0.02 + 0.006 * (j % 2)),
                0.004,
                ivory,
                (x, -0.144 + 0.009 * (j / 3) ** 2, -0.056 - 0.005 * (j % 2)),
                parent=base,
            )
    stroke([(0, 0.018, 0.118), (0, 0.01, 0.218), (0, -0.022, 0.29)], [0.039, 0.021, 0.001], black)
    stroke([(0, -0.143, 0.055), (0, -0.166, -0.018), (0, -0.154, -0.033)], [0.007, 0.014, 0.004], ivory)
    for x in [-0.03, -0.01, 0.01, 0.03]:
        stroke([(x, -0.139, 0.092), (x, -0.137, 0.126)], [0.003, 0.002], black)
    stroke([(-0.041, -0.142, 0.094), (0.042, -0.139, 0.121)], [0.003, 0.002], black)
    G.rbox("chin", (0.16, 0.116, 0.087), 0.036, ivory, (0, -0.111, -0.092), parent=c.jaw_piv)
    G.rbox("lower lip", (0.123, 0.015, 0.013), 0.005, black, (0, -0.167, -0.063), parent=c.jaw_piv)


def voice_envelope():
    # The synthesis pass writes a mono 48 kHz float WAV. Blender runs in its own venv.
    data = (WORK / "voices.wav").read_bytes()
    start = data.index(b"data") + 8
    count = struct.unpack_from("<I", data, start - 4)[0] // 4
    pcm = np.frombuffer(data, dtype="<f4", count=count, offset=start)
    return np.sqrt(np.mean(pcm.reshape(-1, 1600) ** 2, axis=1))


def bedroom():
    p = episode.Production(ep).build()
    mask(p.cr)
    p.speech = voice_envelope()
    render.setup(p.scene, "preview")
    p.scene.render.threads_mode = "FIXED"
    p.scene.render.threads = 2
    p.scene.cycles.samples = 3
    return p


def night(p, name, u, t):
    # Retiming keeps the IK contacts and the lamp cues aligned to their source actions.
    mapping = {
        "watch": ("hook", 1, 11),
        "turn": ("hook", 11, 30),
        "neighbor": ("squeeze", 57, 76),
        "curious": ("squeeze", 51, 55),
        "resolve": ("hands", 153, 174),
        "clock": ("clock", 31, 50),
        "door": ("door", 77, 118),
        "approach": ("approach", 119, 152),
        "hands": ("hands", 153, 174),
        "bend": ("hook", 1, 11),
        "whisper": ("whisper", 227, 273),
        "tempt": ("face", 175, 215),
        "squeeze": ("squeeze", 59, 76),
        "hold": ("whisper", 255, 284),
    }
    action, start, end = mapping[name]
    f = start + (end - start) * u
    shot = next(s for s in ep.SHOTS if s["name"] == action).copy()
    shot["exposure"] += 0.28
    if name in ("watch", "turn", "bend"):

        def looming(frame, prod):
            c = ep.cr_over_bed(frame, prod, lean_in=0.42 + 0.55 * u if name == "bend" else 0.48)
            cam = ep.hook_cam(frame, prod)["pos"]
            w = {
                "watch": 0.55 - 0.32 * u,
                "turn": 0.23 + 0.77 * G.smooth(G.ramp(u, 0, 0.25)),
                "bend": 0.22,
            }.get(name)
            c.update(
                head_look=ep.FACE.lerp(cam, w),
                head_roll=-12 + 35 * w,
                jaw=0.06 + 0.22 * w,
                breath=0.4 + 0.35 * math.sin(4 * t),
            )
            return c

        shot["creature"] = looming
    if name in ("neighbor", "curious", "resolve"):
        shot.pop("creature", None)
        shot["world"] = lambda f, p: dict(ep.squeeze_world(f, p), clock="1159")
    if name == "door":

        def enter(f, prod):
            c = ep.door_cr(f, prod)
            c["loc"].x += 0.52 * (1 - G.smooth(G.ramp(f, 92, 109)))
            return c

        shot["creature"] = enter
    if name == "tempt":
        shot.pop("creature", None)
    if name == "hold":
        shot["boy"] = ep.hook_boy
    p.L["char_fill"].data.color = (0.61, 0.77, 1)
    neighbor = name == "neighbor"
    for ob in p.boy.hair:
        ob.hide_render = neighbor and ob.name.startswith("hair_spike")
    p.boy.mt["hair"].node_tree.nodes["Principled BSDF"].inputs[0].default_value = (
        (0.68, 0.54, 0.34, 1) if neighbor else (0.1, 0.048, 0.02, 1)
    )
    p.evaluate(f, shot)
    cam = p.scene.camera
    if name in ("watch", "turn", "bend"):
        cam.data.lens = {"watch": 26 + 3 * u, "turn": 29 + 4 * u, "bend": 26 + 7 * u}[name]
        target = Vector((0.375, 1.77, 1.18 if name != "turn" else 1.27))
        cam.rotation_quaternion = G.look_quat(cam.location, target, roll=-0.055)
    if name == "neighbor":
        cam.data.lens = 42
        cam.rotation_quaternion = G.look_quat(cam.location, ep.FACE, roll=-0.32)
        p.L["char_fill"].data.color = (1, 0.25, 0.06)
        p.L["char_fill"].data.energy = 20
    if name == "curious":
        pose = ep.boy_base(t * 30, p, grip=0.65, pull=0.24)
        pose.update(
            head_yaw=3 + 15 * G.ramp(u, 0.28, 0.61),
            head_pitch=8 + 4 * u,
            face=F.blend(
                (0.66, "curious"),
                (0.38, "fear"),
                (
                    1,
                    dict(
                        look_x=-0.55 + 1.18 * G.ramp(u, 0.18, 0.27),
                        look_z=0.24,
                        eye_blink=max(0, 1 - abs(u - 0.64) * 13),
                    ),
                ),
            ),
        )
        boy.pose(p.boy, pose)
        cam.data.lens = 36 + 9 * u
    if name == "tempt":
        boy.pose(p.boy, ep.eye_boy(287 + 2.18 * u, p))
        cam.data.lens = 53 + 16 * u
    if name == "approach":
        c = ep.approach_cr(f, p)
        swing = math.sin(math.pi * (f - 119) / 12)
        c["pelvis_offset"] = (0.04 * swing, 0, -0.115 + 0.03 * abs(swing))
        c["lean"] += 5 * math.cos(2 * math.pi * (f - 119) / 12)
        episode.C.pose(p.cr, p._cr_to_local(c))
    if name == "whisper":
        p.cr.jaw_piv.rotation_euler.x = 0.047 + min(0.36, 2.35 * p.speech[round(t * 30)])
    if name == "hold":
        cam.data.lens = 28 - 5 * u
        p.cr.jaw_piv.rotation_euler.x = 0.05
    if name == "resolve":
        cam.data.lens *= 0.81 + 0.09 * u
        pose = ep.boy_base(30 * t, p, grip=0.9, pull=0.65)
        pose["face"] = F.mix(F.blend((1, "curious"), (0.45, "fear")), ep.SHALLOW, G.ramp(u, 0.68, 0.85))
        pose["head_yaw"] = 19 - 16 * u
        boy.pose(p.boy, pose)
    if name == "clock":
        cam.data.lens = 39 + 2 * u
        cam.rotation_quaternion = G.look_quat(
            cam.location, bpy.data.objects["clock"].matrix_world @ Vector((0, -0.041, 0.042))
        )
    if name == "approach":
        cam.data.lens = 21 - 3 * u
        cam.rotation_quaternion = G.look_quat(cam.location, Vector((1.37, -0.38 + 0.6 * u, 1.42 + 0.48 * u)))
    bpy.context.view_layer.update()
