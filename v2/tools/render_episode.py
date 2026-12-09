"""Render an episode (resumable).

python render_episode.py -- --episode ep01_midnight --quality preview --frames 1-300 --out ../render/preview
"""
import sys, os, argparse, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'episodes'))
from pipeline.episode import Production
from pipeline import render as R, lighting as LT


def frames_arg(s, n):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b = part.split('-')
            st = 1
            if ':' in b:
                b, st = b.split(':')
            out += list(range(int(a), int(b) + 1, int(st)))
        else:
            out.append(int(part))
    return [f for f in out if 1 <= f <= n]


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--episode', default='ep01_midnight')
    ap.add_argument('--quality', default='preview')
    ap.add_argument('--frames', default='')
    ap.add_argument('--out', required=True)
    ap.add_argument('--no-post', action='store_true')
    ap.add_argument('--debug-cam', default='', help='x,y,z,tx,ty,tz,lens: override camera to check staging')
    a = ap.parse_args(argv)
    t0 = time.time()
    P = Production(a.episode).build()
    n = P.ep.META['frames']
    frames = frames_arg(a.frames, n) if a.frames else list(range(1, P.ep.META.get('last_render_frame', n) + 1))
    tb = time.time()
    need = sorted({g for f in frames for g in (f - 1, f, f + 1) if 1 <= g <= n})
    P.bake(need if len(frames) < 40 else None)
    print('[build] %.1fs  [bake] %.1fs' % (tb - t0, time.time() - tb), flush=True)
    if not a.no_post:
        LT.setup_compositor(P.scene, **P.ep.META.get('post', {}))
    if a.debug_cam:
        import bpy
        from pipeline import geo as G
        from mathutils import Vector
        v = [float(x) for x in a.debug_cam.split(',')]
        for cam in P.cams.values():
            cam.animation_data_clear()
            cam.data.animation_data_clear()
            cam.location = Vector(v[:3])
            cam.rotation_quaternion = G.look_quat(Vector(v[:3]), Vector(v[3:6]))
            cam.data.lens = v[6]
            cam.data.dof.use_dof = False
    R.render_frames(P, frames, a.out, a.quality, log=os.path.join(a.out, 'render_log.jsonl'))
    print('[done] %.1fs' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
