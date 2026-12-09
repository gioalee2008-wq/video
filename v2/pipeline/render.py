"""Render presets + resumable frame renderer (validates existing frames, renders only missing/invalid)."""
import os
import time
import json
import bpy

# Selected in Phase A (see out/PERFORMANCE.md): Cycles CPU, low spp + OIDN, fast GI, 2x upscale at encode.
QUALITY = {
    'preview': dict(scale=0.25, samples=4, blur=False, dn='FAST'),     # 270x480 animatic
    'motion': dict(scale=0.5, samples=4, blur=True, dn='FAST'),       # 540x960 production pass
    'motion_nb': dict(scale=0.5, samples=4, blur=False, dn='FAST'),  # 540x960 without motion blur (cost test)
    'motion40': dict(scale=0.4, samples=4, blur=True, dn='FAST'),     # 432x768 with blur (cost test)
    'final': dict(scale=0.5, samples=6, blur=True, dn='HIGH'),        # 540x960, cleaner, upscaled to 1080p
    'native': dict(scale=1.0, samples=8, blur=True, dn='HIGH'),       # true 1080x1920 (stills / reference)
}


def setup(scene, q):
    p = QUALITY[q] if isinstance(q, str) else q
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = 1080, 1920
    r.resolution_percentage = int(round(p['scale'] * 100))
    r.use_persistent_data = True
    r.use_motion_blur = p['blur']
    r.motion_blur_shutter = 0.45
    r.film_transparent = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_depth = '8'
    r.image_settings.color_mode = 'RGB'
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = p['samples']
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.04
    cy.use_denoising = True
    cy.denoiser = 'OPENIMAGEDENOISE'
    cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    cy.denoising_quality = p['dn']
    cy.max_bounces = 4
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 1
    cy.transmission_bounces = 2
    cy.transparent_max_bounces = 6
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = 4.0
    cy.blur_glossy = 1.0
    cy.caustics_reflective = cy.caustics_refractive = False
    cy.use_fast_gi = True
    cy.fast_gi_method = 'REPLACE'
    scene.world.light_settings.distance = 0.8
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    return p


def valid_png(path, size):
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.load()
            return im.size == tuple(size)
    except Exception:
        return False


def render_frames(P, frames, out, quality, log=None):
    sc = P.scene
    p = setup(sc, quality)
    size = (int(1080 * p['scale']), int(1920 * p['scale']))
    os.makedirs(out, exist_ok=True)
    stats = []
    for f in frames:
        fp = os.path.join(out, 'f%04d.png' % f)
        if os.path.exists(fp) and valid_png(fp, size):
            continue
        t0 = time.time()
        sc.frame_set(f)
        s = P.shot_at(f)
        sc.camera = P.cams[s['name']]
        sc.view_settings.exposure = s.get('exposure', 0.0)
        tmp = fp + '.part.png'
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, fp)            # atomic: an interrupted frame never looks complete
        dt = time.time() - t0
        stats.append((f, round(dt, 2)))
        print('[render] f%d %s %.2fs' % (f, s['name'], dt), flush=True)
        if log:
            with open(log, 'a') as fh:
                fh.write(json.dumps({'frame': f, 'shot': s['name'], 's': round(dt, 2), 'q': quality}) + '\n')
    return stats
