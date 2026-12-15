"""Profile separate render presets against the saved V3 shot copies."""
import hashlib
import json
from pathlib import Path
import resource
import struct
import sys
import time

import _cycles
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import CAPACITY_PRESETS, V, offset, shots

def profile(preset, shot, start, stop, stats=True):
    width, height, samples, minimum, threshold = CAPACITY_PRESETS[preset]
    first, last = next((a, z) for a, z, name, _ in shots if name == shot)
    assert first <= start < stop <= last
    source = V / 'scenes' / (shot + '.blend')
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    directory = V / 'optimization' / preset / shot
    directory.mkdir(parents=True, exist_ok=True)
    t = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
    load = time.perf_counter() - t
    scene = bpy.context.scene
    render = scene.render
    cycles = scene.cycles
    assert render.engine == 'CYCLES' and cycles.device == 'CPU'
    assert render.fps / render.fps_base == 30 and render.resolution_percentage == 100
    render.resolution_x, render.resolution_y = width, height
    cycles.samples = samples
    cycles.use_adaptive_sampling = bool(minimum)
    if preset != 'baseline':
        render.compositor_device = 'CPU'
    if minimum:
        cycles.adaptive_min_samples = minimum
        cycles.adaptive_threshold = threshold
    # PNG encoding and writing are timed separately.
    render.image_settings.compression = 15
    settings = dict(
        engine=render.engine, device=cycles.device, threads=render.threads,
        resolution=[width, height], spp=samples, minimum=minimum, threshold=threshold,
        denoiser=cycles.denoiser, persistent=render.use_persistent_data,
        shutter=render.motion_blur_shutter, bounces={
            p: getattr(cycles, p+'_bounces') for p in ('max','diffuse','glossy','transmission','volume','transparent_max')},
        comp=bool(scene.compositing_node_group and render.use_compositing),
        compositor_device=render.compositor_device,
        denoising_quality=cycles.denoising_quality, seed=cycles.seed)
    if stats:
        _cycles.enable_print_stats()
    phases = {}
    def mark_composite_start(*args):
        phases['composite_start'] = time.perf_counter()

    def mark_composite_end(*args):
        phases['composite_end'] = time.perf_counter()

    bpy.app.handlers.composite_pre.append(mark_composite_start)
    bpy.app.handlers.composite_post.append(mark_composite_end)
    loaded = True
    for index in range(start, stop):
        dest = directory / f'{index:04}.png'
        sidecar = dest.with_suffix('.json')
        if dest.is_file() and sidecar.is_file():
            try:
                info = json.loads(sidecar.read_text())
                if info['scene'] == source_hash and info['settings'] == settings and info['sha256'] == hashlib.sha256(dest.read_bytes()).hexdigest():
                    continue
            except (ValueError, KeyError):
                pass
        print('PROFILE START', preset, shot, index, settings, flush=True)
        before = resource.getrusage(resource.RUSAGE_SELF)
        t = time.perf_counter()
        scene.frame_set(index - offset(shot) + 1)
        evaluated = time.perf_counter() - t
        t = time.perf_counter()
        phases.clear()
        bpy.ops.render.render()
        rendered = time.perf_counter() - t
        composited = (
            phases['composite_end'] - phases['composite_start']
            if len(phases) == 2 else None
        )
        temporary = dest.with_suffix('.pending.png')
        t = time.perf_counter()
        bpy.data.images['Render Result'].save_render(str(temporary), scene=scene)
        encoded = time.perf_counter() - t
        png = temporary.read_bytes()
        assert png[16:24] == struct.pack('>II', width, height)
        assert png[-8:] == b'IEND\xaeB\x60\x82'
        temporary.replace(dest)
        after = resource.getrusage(resource.RUSAGE_SELF)
        result = dict(preset=preset, shot=shot, index=index, scene=source_hash, settings=settings,
                      file_open=load if loaded else None, frame_eval=evaluated, render=rendered,
                      compositor=composited, png_save=encoded,
                      cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,
                      rss_kib=after.ru_maxrss, bytes=len(png), sha256=hashlib.sha256(png).hexdigest())
        sidecar.write_text(json.dumps(result, indent=2))
        print('PROFILE RESULT', json.dumps(result), flush=True)
        loaded = False

if __name__ == '__main__':
    preset, shot, start, stop = sys.argv[1:5]
    profile(preset, shot, int(start), int(stop), stats='--quiet' not in sys.argv[5:])
