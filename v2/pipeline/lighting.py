"""Lighting presets + compositing for the night-bedroom look (V2).

Hierarchy (Phase C): cool moonlight key through the window, warm practical lamp, soft character fill,
cool creature rim, warm hallway practical, and a lifted night ambient so blacks never crush.
Every light is animatable per frame (`set_light`) so shots can cheat positions like a live-action gaffer.
"""
import math
import bpy
from mathutils import Vector
from . import geo as G

MOON_DIR = Vector((0.12, 0.96, -0.25)).normalized()

NIGHT = {
    'world': ((0.020, 0.026, 0.048), 1.0),        # lifted blue ambient (V1: 0.006,0.008,0.016)
    'moon': dict(energy=3.0, color=(0.55, 0.68, 1.0)),
    'window_fill': dict(energy=22.0, color=(0.45, 0.58, 1.0)),
    'lamp': dict(energy=34.0, color=(1.0, 0.62, 0.32)),
    'hall': dict(energy=0.0, color=(1.0, 0.72, 0.45)),
    'char_fill': dict(energy=6.0, color=(0.75, 0.82, 1.0)),
    'lamp_key': dict(energy=10.0, color=(1.0, 0.6, 0.32)),
    'rim': dict(energy=0.0, color=(0.62, 0.74, 1.0)),
}


def _area(name, size, color, shape='SQUARE', size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.color = color
    ld.energy = 0.0
    ob = bpy.data.objects.new(name, ld)
    G.link(ob)
    ob.rotation_mode = 'QUATERNION'
    return ob


def build(scene, lamp_light):
    w = bpy.data.worlds.new('night')
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*NIGHT['world'][0], 1)
    bg.inputs['Strength'].default_value = NIGHT['world'][1]
    L = {}
    sd = bpy.data.lights.new('moon', 'SUN')
    sd.angle = math.radians(0.8)
    sd.color = NIGHT['moon']['color']
    sd.energy = NIGHT['moon']['energy']
    so = bpy.data.objects.new('moon', sd)
    G.link(so)
    so.rotation_mode = 'QUATERNION'
    so.rotation_quaternion = MOON_DIR.to_track_quat('-Z', 'Y')
    L['moon'] = so
    wf = _area('window_fill', 1.1, NIGHT['window_fill']['color'], 'RECTANGLE', 1.2)
    wf.location = (0.0, -2.36, 1.55)
    wf.rotation_quaternion = Vector((0, 1, -0.15)).to_track_quat('-Z', 'Y')
    wf.data.energy = NIGHT['window_fill']['energy']
    L['window_fill'] = wf
    hall = _area('hall', 0.6, NIGHT['hall']['color'])
    hall.location = (2.3, -1.0, 2.45)
    hall.rotation_quaternion = Vector((0, 0, -1)).to_track_quat('-Z', 'Y')
    L['hall'] = hall
    for n, size in (('char_fill', 1.2), ('rim', 0.6), ('kicker', 0.35)):
        L[n] = _area(n, size, NIGHT.get(n, NIGHT['rim'])['color'])
        L[n].data.spread = math.radians(60) if n != 'char_fill' else math.radians(120)
    lk = bpy.data.lights.new('lamp_key', 'SPOT')
    lk.spot_size = math.radians(45)
    lk.spot_blend = 0.7
    lk.shadow_soft_size = 0.1
    lk.color = NIGHT['lamp_key']['color']
    lko = bpy.data.objects.new('lamp_key', lk)
    G.link(lko)
    lko.rotation_mode = 'QUATERNION'
    L['lamp_key'] = lko
    L['lamp'] = lamp_light
    return L


def set_light(ob, energy=None, loc=None, target=None, color=None):
    if energy is not None:
        ob.data.energy = energy
    if loc is not None:
        ob.location = Vector(loc)
    if target is not None:
        ob.rotation_quaternion = (Vector(target) - ob.location).to_track_quat('-Z', 'Y')
    if color is not None:
        ob.data.color = color


def key_light(ob, f):
    ob.data.keyframe_insert('energy', frame=f)
    ob.data.keyframe_insert('color', frame=f)
    if ob.type == 'LIGHT' and ob.data.type != 'SUN':
        ob.keyframe_insert('location', frame=f)
        ob.keyframe_insert('rotation_quaternion', frame=f)


def setup_compositor(scene, bloom=0.35, haze=0.0):
    """Bloom (practicals/eyes glow) + optional depth haze using the Mist pass."""
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    scene.world.mist_settings.start = 0.6
    scene.world.mist_settings.depth = 6.0
    scene.world.mist_settings.falloff = 'QUADRATIC'
    ng = bpy.data.node_groups.new('post', 'CompositorNodeTree')
    scene.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    out = ng.nodes.new('NodeGroupOutput')
    rl = ng.nodes.new('CompositorNodeRLayers')
    img = rl.outputs['Image']
    if haze > 0:
        mx = ng.nodes.new('ShaderNodeMix')
        mx.data_type = 'RGBA'
        mx.blend_type = 'SCREEN'
        mul = ng.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = haze
        ng.links.new(rl.outputs['Mist'], mul.inputs[0])
        ng.links.new(mul.outputs[0], mx.inputs['Factor'])
        ng.links.new(img, mx.inputs[6])
        mx.inputs[7].default_value = (0.05, 0.065, 0.11, 1)
        img = mx.outputs[2]
    if bloom > 0:
        gl = ng.nodes.new('CompositorNodeGlare')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Quality'].default_value = 'Medium'
        gl.inputs['Threshold'].default_value = 0.9
        gl.inputs['Strength'].default_value = bloom
        gl.inputs['Size'].default_value = 0.6
        ng.links.new(img, gl.inputs['Image'])
        img = gl.outputs['Image']
    ng.links.new(img, out.inputs[0])
    return ng
