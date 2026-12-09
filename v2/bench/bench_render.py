"""Phase A render benchmark: renders identical V1 shots under different engine configs.

Run:  python bench_render.py -- --engine cycles --scale 0.5 --samples 4 --tag cy50_4
Writes bench/out/<tag>/fNNNN.png and bench/out/<tag>/result.json
"""
import sys, os, time, json, argparse, resource
T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'benchmark', 'src'))   # V1 scene (read-only reuse)
import bpy                      # noqa: E402
T_IMPORT = time.time() - T_START
import scene as V1              # noqa: E402

SHOTS = {40: 'wide_reveal', 150: 'dynamic_creature', 240: 'face_ecu'}


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', default='cycles', choices=['cycles', 'eevee', 'workbench'])
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--samples', type=int, default=8)
    ap.add_argument('--blur', action='store_true')
    ap.add_argument('--fast-gi', action='store_true')
    ap.add_argument('--raytrace', action='store_true', help='EEVEE screen-space ray tracing')
    ap.add_argument('--frames', default='40,150,240')
    ap.add_argument('--repeat', type=int, default=1, help='render each frame N times (steady-state timing)')
    ap.add_argument('--dn', default='', help='denoise mode: HIGH/BALANCED/FAST quality, or NONE')
    ap.add_argument('--prefilter', default='', help='ACCURATE/FAST/NONE')
    ap.add_argument('--tag', required=True)
    a = ap.parse_args(argv)
    frames = [int(x) for x in a.frames.split(',')]
    out = os.path.join(HERE, 'out', a.tag)
    os.makedirs(out, exist_ok=True)

    t0 = time.time()
    scene, mt, b, c, L, lamp, motes, cams, blanket = V1.build_all()
    t_build = time.time() - t0
    t0 = time.time()
    need = sorted({g for f in frames for g in (f - 1, f, f + 1)})
    V1.bake(scene, b, c, blanket, cams, L, lamp, motes, need)
    t_bake = time.time() - t0

    V1.setup_render(scene, a.scale, max(a.samples, 1), a.blur)
    r = scene.render
    if a.engine == 'cycles':
        if a.fast_gi:
            cy = scene.cycles
            cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 4, 2, 1
            cy.transmission_bounces, cy.transparent_max_bounces = 2, 8
            cy.adaptive_threshold = 0.04
            cy.use_fast_gi = True
            cy.fast_gi_method = 'REPLACE'
            scene.world.light_settings.distance = 0.6
        cy = scene.cycles
        if a.dn == 'NONE':
            cy.use_denoising = False
        elif a.dn:
            cy.denoising_quality = a.dn
        if a.prefilter:
            cy.denoising_prefilter = a.prefilter
    elif a.engine == 'eevee':
        r.engine = 'BLENDER_EEVEE'
        ee = scene.eevee
        ee.taa_render_samples = a.samples
        ee.use_raytracing = a.raytrace
        ee.use_shadows = True
        ee.shadow_ray_count = 1
        ee.shadow_step_count = 6
        ee.use_fast_gi = a.fast_gi
        ee.motion_blur_steps = 1
    else:
        r.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'MATERIAL'
        sh.show_shadows = True
        sh.show_cavity = True
        scene.display.render_aa = '8'
    r.image_settings.color_depth = '8'

    times = []
    first = None
    for f in frames:
        scene.frame_set(f)
        cn = V1.cam_for(f)
        scene.camera = cams[cn]
        scene.view_settings.exposure = V1.EXPOSURE[cn]
        for k in range(a.repeat):
            r.filepath = os.path.join(out, 'f%04d.png' % f)
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = time.time() - t1
            if first is None:
                first = dt
            times.append({'frame': f, 'shot': SHOTS.get(f, ''), 'seconds': round(dt, 2), 'pass': k})
            print('[bench] %s f%d %.2fs' % (a.tag, f, dt), flush=True)
    steady = [t['seconds'] for t in times] if a.repeat == 1 else [t['seconds'] for t in times if t['pass'] > 0]
    res = {
        'tag': a.tag, 'engine': a.engine, 'scale': a.scale, 'samples': a.samples,
        'motion_blur': a.blur, 'denoise': a.dn or 'HIGH', 'prefilter': a.prefilter or 'ACCURATE', 'fast_gi': a.fast_gi, 'raytrace': a.raytrace,
        'resolution': [int(1080 * a.scale), int(1920 * a.scale)],
        'startup_s': {'import_bpy': round(T_IMPORT, 2), 'build': round(t_build, 2), 'bake_subset': round(t_bake, 2)},
        'frames': times,
        'avg_s': round(sum(steady) / len(steady), 2), 'worst_s': round(max(steady), 2),
        'first_frame_s': round(first, 2),
        'peak_rss_mb': round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        'wall_total_s': round(time.time() - T_START, 1),
    }
    json.dump(res, open(os.path.join(out, 'result.json'), 'w'), indent=1)
    print('[result]', json.dumps(res), flush=True)


if __name__ == '__main__':
    main()
