"""Episode runtime: builds a production from an episode definition, bakes all animation, renders.

An episode module (see episodes/ep01_midnight.py) provides:
  META    dict(title, frames, fps, ...)
  SHOTS   list of dict(name, f0, f1, cam(f, P) -> dict(pos, target, lens, fstop, focus, roll),
                       exposure, boy(f, P) -> controls, creature(f, P) -> controls,
                       world(f, P) -> dict(door, clock, blanket_pull, lights={...}))
  DIALOGUE, SOUND  (used by the audio + CapCut notes tools)
`P` is the Production (gives access to scene anchors, e.g. P.boy_face_world()).
"""
import math
import importlib
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion, Euler
from . import geo as G
from . import env_bedroom as E
from . import boy as B
from . import creature as C
from . import lighting as LT

BOY_ROOT_ROT = Euler((math.radians(-90 + 12), 0, 0))     # lying on the back, head end raised by the pillow
BOY_ROOT_LOC = Vector((0.2, 0.88, 0.545))


class Production:
    def __init__(self, ep):
        self.ep = importlib.import_module(ep) if isinstance(ep, str) else ep
        self.shots = self.ep.SHOTS

    # ------------------------------------------------------------------ build
    def build(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.scene = bpy.context.scene
        sc.render.fps = self.ep.META.get('fps', 30)
        sc.frame_start, sc.frame_end = 1, self.ep.META['frames']
        mt = self.mt = E.make_materials()
        E.build_room(mt)
        E.build_bed(mt)
        lamp_light, clock_light = E.build_nightstand(mt)
        E.build_belongings(mt)
        self.lamp_light_data = lamp_light
        self.blanket = bpy.data.objects['blanket']
        self.bulb_e = mt['bulb_e']
        self.shade_p = mt['lampshade_p']
        self.boy = B.build()
        self.boy.rig.ob.location = BOY_ROOT_LOC
        self.boy.rig.ob.rotation_euler = BOY_ROOT_ROT
        self.cr = C.build()
        lamp_ob = bpy.data.objects['lamp_light']
        self.L = LT.build(sc, lamp_ob)
        self.cams = {}
        for s in self.shots:
            cd = bpy.data.cameras.new('cam_' + s['name'])
            cd.sensor_width = 36
            cd.clip_start = 0.01
            co = bpy.data.objects.new('cam_' + s['name'], cd)
            G.link(co)
            co.rotation_mode = 'QUATERNION'
            self.cams[s['name']] = co
        bpy.context.view_layer.update()
        return self

    # ------------------------------------------------------------- anchors
    def boy_point(self, bone, local=(0, 0, 0)):
        return self.boy.rig.world(bone, local)

    def boy_face_world(self):
        """Point on the boy's face (between the eyes), from the head bone (rest-pose relative)."""
        h = self.boy.rig
        loc = Vector((0, -0.15, 0.17))     # in head-bone frame: bone Y up the head, Z forward
        D = h.get('head')
        return h.ob.matrix_world @ (D @ Vector((0, 0.172, 0.15)))

    def to_boy_arm(self, p):
        return self.boy.rig.ob.matrix_world.inverted() @ Vector(p)

    def to_cr(self, p):
        return self.cr.rig.ob.matrix_world.inverted() @ Vector(p)

    # ----------------------------------------------------------------- eval
    def shot_at(self, f):
        for s in self.shots:
            if s['f0'] <= f <= s['f1']:
                return s
        return self.shots[-1]

    def evaluate(self, f, shot=None):
        s = shot or self.shot_at(f)
        w = s['world'](f, self) if 'world' in s else {}
        # world props
        hinge = E.CLOCK['door_hinge']
        hinge.rotation_euler = (0, 0, math.radians(w.get('door', 6.0)))
        E.set_clock(w.get('clock', '1159'))
        kb = self.blanket.data.shape_keys.key_blocks
        kb['pull'].value = w.get('blanket_pull', 0.0)
        kb['breath'].value = w.get('blanket_breath', 0.0)
        lamp = w.get('lamp', 1.0)
        self.lamp_light_data.energy = LT.NIGHT['lamp']['energy'] * lamp
        self.bulb_e.inputs['Strength'].default_value = 30.0 * lamp
        # characters: the creature transform first (boy anchors don't depend on it)
        cr = s['creature'](f, self) if 'creature' in s else {'hidden': True}
        self.cr.rig.ob.location = Vector(cr.get('loc', (5, 5, 0)))
        self.cr.rig.ob.rotation_euler = (0, 0, math.radians(cr.get('yaw', 0.0)))
        hide = cr.get('hidden', False)
        bpy.context.view_layer.update()
        bc = s['boy'](f, self) if 'boy' in s else {}
        B.pose(self.boy, bc)
        bpy.context.view_layer.update()
        # creature controls may reference boy anchors -> evaluate after boy is posed
        if 'creature' in s and not hide:
            cr = s['creature'](f, self)
            C.pose(self.cr, self._cr_to_local(cr))
        # lights
        lights = dict(w.get('lights', {}))
        for name, ob in self.L.items():
            st = lights.get(name)
            if st is None:
                if name in ('rim', 'kicker', 'char_fill', 'lamp_key', 'hall'):
                    ob.data.energy = 0.0
                elif name == 'window_fill':
                    ob.data.energy = LT.NIGHT['window_fill']['energy']
                continue
            if name == 'lamp':
                continue
            LT.set_light(ob, **st)
        if 'lamp_key' not in lights:
            pass
        self.hide_creature(hide)
        # camera
        cam = self.cams[s['name']]
        cs = s['cam'](f, self)
        cam.location = Vector(cs['pos'])
        cam.rotation_quaternion = G.look_quat(Vector(cs['pos']), Vector(cs['target']), up=cs.get('up', (0, 0, 1)),
                                              roll=math.radians(cs.get('roll', 0.0)))
        cam.data.lens = cs.get('lens', 35)
        dof = cam.data.dof
        if cs.get('fstop'):
            dof.use_dof = True
            dof.aperture_fstop = cs['fstop']
            dof.focus_distance = (Vector(cs.get('focus', cs['target'])) - Vector(cs['pos'])).length
        else:
            dof.use_dof = False
        self.scene.camera = cam
        self.scene.view_settings.exposure = s.get('exposure', 0.0)
        return s

    def _cr_to_local(self, cr):
        k = dict(cr)
        for key in ('head_look',):
            if key in k and k[key] is not None:
                k[key] = self.to_cr(k[key])
        for side in ('L', 'R'):
            for limb in ('arm_', 'leg_'):
                d = k.get(limb + side)
                if d:
                    d = dict(d)
                    d['target'] = self.to_cr(d['target'])
                    if 'pole' in d:
                        d['pole'] = self.to_cr(d['pole'])
                    rot = self.cr.rig.ob.matrix_world.to_3x3().inverted()
                    for vk in ('hand_dir', 'hand_up', 'foot_dir', 'twist_hint'):
                        if vk in d:
                            d[vk] = rot @ Vector(d[vk])
                    k[limb + side] = d
        return k

    def hide_creature(self, hide):
        for ob in [self.cr.body, self.cr.skull, self.cr.jaw] + list(self.cr.rig.ob.children_recursive):
            if ob.type in ('MESH',):
                ob.hide_render = hide

    # ------------------------------------------------------------------ bake
    def key_all(self, f):
        sc = self.scene
        B.key(self.boy, f)
        C.key(self.cr, f)
        self.cr.rig.ob.keyframe_insert('location', frame=f)
        self.cr.rig.ob.keyframe_insert('rotation_euler', frame=f)
        for ob in [self.cr.body, self.cr.skull, self.cr.jaw] + list(self.cr.rig.ob.children_recursive):
            if ob.type == 'MESH':
                ob.keyframe_insert('hide_render', frame=f)
        E.CLOCK['door_hinge'].keyframe_insert('rotation_euler', frame=f)
        for (i, sname), ob in E.CLOCK['segs'].items():
            ob.keyframe_insert('hide_render', frame=f)
        kb = self.blanket.data.shape_keys.key_blocks
        kb['pull'].keyframe_insert('value', frame=f)
        kb['breath'].keyframe_insert('value', frame=f)
        self.lamp_light_data.keyframe_insert('energy', frame=f)
        self.bulb_e.inputs['Strength'].keyframe_insert('default_value', frame=f)
        for name, ob in self.L.items():
            if name == 'lamp':
                continue
            LT.key_light(ob, f)
        for cam in self.cams.values():
            cam.keyframe_insert('location', frame=f)
            cam.keyframe_insert('rotation_quaternion', frame=f)
            cam.data.keyframe_insert('lens', frame=f)
            cam.data.dof.keyframe_insert('focus_distance', frame=f)
            cam.data.dof.keyframe_insert('aperture_fstop', frame=f)

    def bake(self, frames=None):
        frames = frames or list(range(1, self.ep.META['frames'] + 1))
        fs = set(frames)
        for f in sorted(fs):
            self.scene.frame_set(f)
            s = self.evaluate(f)
            self.key_all(f)
            # cut guards: hold the outgoing pose to f+0.25 and pre-load the incoming one at f+0.75,
            # so the motion-blur shutter (+-0.225 frames) never straddles a cut
            nxt = self.shot_at(f + 1)
            if nxt is not s and (f + 1) in fs:
                self.key_all(f + 0.25)
                self.evaluate(f + 1, nxt)
                self.key_all(f + 0.75)
        return self
