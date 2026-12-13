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
    for ob in c.rig.ob.children_recursive:
        if (
            ob.type == "MESH"
            and ob != c.body
            and ob.name.startswith(
                ("creature_skull", "creature_jaw", "creature_eye", "creature_mouth", "creature_tooth")
            )
        ):
            ob.visible_camera = ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
    skin, nt, shader = M.principled("cold skin", (0.39, 0.29, 0.245), 0.53)
    M.add_bump(nt, shader, scale=115, strength=0.09, dist=0.0004)
    hair = M.principled("soaked hair", (0.009, 0.005, 0.009), 0.29)[0]
    black = M.principled("throat", (0.001, 0.0002, 0.0005), 0.95, spec=0.02)[0]
    bruise = M.principled("bruised lids", (0.105, 0.044, 0.043), 0.64)[0]
    white = M.emission("milk glass", (1, 0.87, 0.67), 2.8)[0]
    base = G.empty("visitor", (0, -0.06, 2.225))
    c.rig.attach(base, "head")

    def oval(name, loc, size, material, parent=base, tilt=0):
        x, y, z = size
        return G.mesh_obj(
            name, *G.sphere_geo(x, 28, 20, ry=y, rz=z), material, loc=loc, parent=parent, rot=(0, tilt, 0)
        )

    def stroke(points, radii, material):
        return G.mesh_obj("contour", *G.tube_geo(points, radii, seg=10), material, parent=base, subsurf=1)

    # A stretched version of a resident's face. The lower lip follows the original jaw.
    v, faces = G.rbox_geo((0.286, 0.254, 0.36), 0.082, nf=6, nr=6)
    v[:, 0] *= np.clip(1.02 + v[:, 2] * 1.75, 0.70, 1)
    G.mesh_obj("visitor face", v, faces, skin, loc=(0, -0.016, 0.009), parent=base)
    oval("hair", (0, 0.042, 0.028), (0.161, 0.139, 0.205), hair)
    oval("part", (-0.018, -0.055, 0.153), (0.144, 0.106, 0.068), hair, tilt=-0.19)
    oval("nose", (0, -0.148, -0.012), (0.015, 0.024, 0.043), skin)
    oval("tip", (0, -0.165, -0.038), (0.019, 0.016, 0.013), skin)
    oval("chin", (0, -0.125, -0.115), (0.08, 0.057, 0.051), skin, c.jaw_piv)
    oval("gape", (0, -0.145, -0.092), (0.076, 0.015, 0.037), black)
    c.stares = []
    for side in [-1, 1]:
        x = 0.061 * side
        oval("ear", (0.134 * side, 0, -0.026), (0.025, 0.033, 0.053), skin)
        oval("lid", (x, -0.14, 0.022), (0.045, 0.014, 0.029), bruise, tilt=0.16 * side)
        c.stares.append(oval("stare", (x, -0.15, 0.024), (0.036, 0.015, 0.021), white, tilt=0.16 * side))
        oval("pin", (x * 0.94, -0.164, 0.024), (0.009, 0.004, 0.012), black)
        stroke(
            [(x * 0.22, -0.148, 0.069), (x, -0.161, 0.083), (x * 1.8, -0.129, 0.045)],
            [0.003, 0.011, 0.001],
            hair,
        )
        stroke(
            [(x * 0.58, -0.144, 0.001), (x, -0.143, -0.018), (x * 1.65, -0.125, -0.014)],
            [0.002, 0.008, 0.001],
            bruise,
        )
        stroke(
            [
                (0, -0.145, -0.089),
                (side * 0.069, -0.146, -0.084),
                (side * 0.104, -0.129, -0.051),
                (side * 0.12, -0.103, -0.005),
            ],
            [0.029, 0.022, 0.007, 0.0006],
            black,
        )
        for j in range(5):
            # A crooked side part and long, uneven ribbons hanging past the chin.
            stroke(
                [
                    (side * 0.04, -0.045, 0.20),
                    (side * 0.145, -0.072, 0.146),
                    (side * (0.14 + 0.009 * j), -0.108 + 0.027 * j, -0.028),
                    (side * (0.12 + 0.014 * j), -0.102 + 0.033 * j, -0.19 - 0.085 * math.sin(j * 2 + side)),
                ],
                [0.021, 0.044, 0.016, 0.001],
                hair,
            )
    for j in range(4):
        stroke(
            [
                (0.085, -0.075, 0.177),
                (0.003, -0.157, 0.175),
                (-0.06 - 0.011 * j, -0.163, 0.143),
                (-0.043 - 0.022 * j, -0.15, 0.059 + 0.012 * j),
            ],
            [0.023, 0.021, 0.012, 0.0006],
            hair,
        )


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
    if name in ("watch", "turn"):
        # Drop into his space on the gasp. The second snap lands on the neck crack.
        dive = G.smooth(G.ramp(t, 0, 0.42)) - 0.13 * G.smooth(G.ramp(t, 0.42, 0.75))
        flinch = G.smooth(G.ramp(t, 0.21, 0.49))
        snap = G.smooth(G.ramp(t, 2.68, 2.98))
        recoil = math.exp(-max(t - 0.4, 0) * 6) * math.sin(max(t - 0.4, 0) * 30)
        eye = Vector((-0.56, 0.85, 1.52)).lerp(
            Vector((-0.21, 1.33, 1.38)), 0.57 * dive + 0.34 * min(t / 2.5, 1)
        )
        if name == "turn":
            eye = Vector((-0.47, 1.10, 1.15)).lerp(Vector((-0.15, 1.37, 1.24)), 0.22 * snap + 0.76 * u)

        def hook(frame, prod):
            c = ep.cr_over_bed(frame, prod)
            c["loc"] = Vector((1.01, 1.62, 0))
            c.update(
                lean=28 + 17 * dive,
                neck_pitch=36 + 12 * dive,
                pelvis_offset=(0, 0, -0.13 - 0.15 * dive + 0.085 * snap),
                head_look=ep.FACE.lerp(eye, 0.26 + 0.74 * snap),
                head_roll=-9 + 8 * dive + 34 * snap - 11 * u * snap,
                jaw=0.045 + 0.29 * dive + 0.31 * snap,
            )
            c["arm_L"]["target"] = Vector((0.54, 1.53, 0.91 + 0.28 * (1 - dive)))
            return c

        def react(frame, prod):
            c = ep.boy_base(
                t * 30,
                prod,
                grip=0.25 + 0.72 * flinch,
                pull=0.15 + 0.8 * flinch,
                trem=0.85 * flinch,
                br_period=1.25,
                br_sharp=0.8,
            )
            gasp = flinch * (1 - G.smooth(G.ramp(t, 0.72, 1.6)))
            c.update(
                head_yaw=7 - 23 * flinch + 4 * gasp,
                head_pitch=6 + 8 * gasp,
                shrug=0.25 + 0.74 * flinch,
                face=dict(
                    eye_blink=1 - flinch,
                    eye_squeeze=flinch,
                    brow_inner=0.97 * flinch,
                    brow_furrow=0.84 * flinch,
                    mouth_frown=0.85 * flinch,
                    mouth_teeth=0.42 * flinch,
                    mouth_open=0.58 * gasp,
                    mouth_wide=0.54 * flinch,
                ),
            )
            return c

        shot["creature"] = hook
        shot["boy"] = react
        shot["world"] = lambda f, p: dict(ep.hook_world(f, p), blanket_pull=0.15 + 0.8 * flinch)
    if name == "bend":

        def looming(frame, prod):
            c = ep.cr_over_bed(frame, prod, lean_in=0.42 + 0.55 * u)
            cam = ep.hook_cam(frame, prod)["pos"]
            c.update(
                head_look=ep.FACE.lerp(cam, 0.22),
                head_roll=-4.3,
                jaw=0.1084,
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
    if name in ("watch", "turn"):
        bpy.context.view_layer.update()
        cam.location = eye
        head = bpy.data.objects["visitor"].matrix_world @ Vector((0, -0.12, 0))
        if name == "watch":
            target = ep.FACE.lerp(head, 0.46 - 0.095 * u)
            cam.data.lens = 32 + 7 * u
            tilt = -0.15 + 0.18 * dive + 0.06 * recoil
        else:
            target = ep.FACE.lerp(head, 0.53 + 0.32 * snap + 0.15 * u)
            cam.data.lens = 31 + 8 * u
            tilt = 0.055 - 0.15 * snap
        cam.rotation_quaternion = G.look_quat(eye, target, roll=tilt)
        cam.data.dof.focus_distance = (eye - target).length
        cam.data.dof.aperture_fstop = 5.6
    if name == "bend":
        cam.data.lens = 26 + 7 * u
        cam.rotation_quaternion = G.look_quat(cam.location, Vector((0.375, 1.77, 1.18)), roll=-0.055)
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
