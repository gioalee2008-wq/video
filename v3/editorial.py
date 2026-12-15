"""Render every editorial position from the saved scenes using temporary settings."""
import json
from pathlib import Path
import sys
import time

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import V, offset, shots

root = V / 'editorial'
RAY_SHOTS = {'memory','shadow'}
SIZE = (360, 640)

def configure(scene, shot):
    render = scene.render
    render.resolution_x, render.resolution_y = SIZE
    render.resolution_percentage = 100
    render.use_sequencer = False
    render.use_compositing = False
    render.use_motion_blur = False
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.image_settings.compression = 10
    assert render.fps / render.fps_base == 30
    if shot in RAY_SHOTS:
        cycles = scene.cycles
        render.engine = 'CYCLES'
        cycles.samples = 3 if shot == 'shadow' else 1
        cycles.use_adaptive_sampling = False
        cycles.use_denoising = True
        cycles.denoising_quality = 'FAST'
        cycles.max_bounces = 1
        cycles.diffuse_bounces = 0
        cycles.glossy_bounces = 0
        return
    render.engine = 'BLENDER_WORKBENCH'
    scene.display.render_aa = 'FXAA'
    shading = scene.display.shading
    shading.color_type = 'MATERIAL'
    shading.light = 'STUDIO'
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_specular_highlight = False
    shading.background_type = 'WORLD'
    if scene.world:
        scene.world.color = (.025,.031,.057)
    for mat in bpy.data.materials:
        nodes = mat.node_tree.nodes if mat.node_tree else ()
        shader = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if shader:
            base = shader.inputs['Base Color']
            if not base.is_linked or max(base.default_value[:3]) < .65:
                mat.diffuse_color = base.default_value
        name = mat.name.lower()
        if 'iris' in name or 'boy_eye' in name:
            mat.diffuse_color = (.10,.055,.029,1)
        if shot == 'lane' and name.startswith(('blue-grey','gape','aged enamel','cold white','silver ash')):
            mat.diffuse_color = (.009,.013,.022,1)
        if name.startswith('cold white') and shot=='mother':
            mat.diffuse_color = (.86,.91,1,1)
        if name.startswith('aged enamel') and shot=='mother':
            mat.diffuse_color = (.45,.37,.25,1)
    for obj in scene.objects:
        if not obj.visible_camera:
            obj.hide_render = True

def render_shot(shot, start, stop, pilot=False):
    source = V / 'scenes' / (shot + '.blend')
    bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
    scene = bpy.context.scene
    configure(scene,shot)
    render = scene.render
    folder = root / ('proof' if pilot else 'frames') / shot
    folder.mkdir(parents=True,exist_ok=True)
    shift = 1 - offset(shot)
    def good(index):
        path = folder / f'{index+shift:04}.png'
        if not path.is_file():return False
        with path.open('rb') as stream:
            stream.seek(-12,2)
            return stream.read()[-8:] == b'IEND\xaeB\x60\x82'
    missing = [index for index in range(start,stop) if not good(index)]
    while missing:
        low = missing.pop(0)
        high = low
        while missing and missing[0] == high+1:
            high = missing.pop(0)
        scene.frame_start, scene.frame_end = low+shift, high+shift
        render.filepath = str(folder) + '/'
        last = time.monotonic()
        throttle = pilot
        def written(sc, *args):
            nonlocal last
            now = time.monotonic()
            if throttle or (sc.frame_current-shift)%30==0:
                print('EDITORIAL FRAME',shot,sc.frame_current-shift,round(now-last,3),flush=True)
            last = now
        bpy.app.handlers.render_write.append(written)
        try:
            bpy.ops.render.render(animation=True)
        finally:
            bpy.app.handlers.render_write.remove(written)
        assert all(good(index) for index in range(low,high+1)), shot
    print('EDITORIAL SHOT COMPLETE',shot,render.engine,flush=True)

if __name__ == '__main__':
    if sys.argv[1]=='proof':
        for shot,start,count in [('lane',288,3),('grip',40,2),('contact',736,2),('mother',861,2),('shadow',1765,2),('memory',1100,2)]:
            render_shot(shot,start,start+count,True)
    else:
        for start,stop,shot,_ in shots:
            if shot != 'black' and sys.argv[1] in ('all',shot):
                render_shot(shot,start,stop)
