"""Character look-dev sheets: turnarounds and expression tests.

python lookdev.py -- boy_turn | boy_expr | creature_turn | creature_expr  [--out DIR] [--samples N]
"""
import sys, os, argparse, subprocess, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import bpy
from mathutils import Vector
from pipeline import studio, boy as B, face as F, creature as C


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def montage(files, labels, out, tile, title, geom):
    args = ['montage']
    for f, l in zip(files, labels):
        args += ['-label', l, f]
    args += ['-tile', tile, '-geometry', geom, '-background', '#15161a', '-fill', '#e8e8e8',
             '-pointsize', '22', '-title', title, out]
    subprocess.run(args, check=True)


def boy_turn(a):
    reset()
    cam = studio.setup(res=(420, 760), samples=a.samples)
    b = B.build()
    B.pose(b, {'face': F.EXPRESSIONS['neutral']})
    files, labels = [], []
    for ang, lab in ((0, 'front'), (35, '3/4'), (90, 'side'), (180, 'back')):
        b.rig.ob.rotation_euler = (0, 0, math.radians(-ang))
        studio.aim(cam, (0, -4.2, 0.95), (0, 0, 0.66), lens=50)
        fp = os.path.join(a.tmp, 'boy_turn_%03d.png' % ang)
        studio.render(fp)
        files.append(fp)
        labels.append(lab)
    montage(files, labels, os.path.join(a.out, 'boy_turnaround.png'), '4x1', 'Boy - turnaround (V2)', '+6+6')


def boy_expr(a):
    reset()
    cam = studio.setup(res=(360, 360), samples=a.samples)
    b = B.build()
    names = ['neutral', 'curious', 'confused', 'surprise', 'fear', 'terror', 'squeeze', 'blink', 'v_A', 'v_O', 'v_E', 'v_M']
    labels = ['neutral', 'curiosity', 'confusion', 'surprise', 'fear', 'extreme terror', 'tight eye closure',
              'blink', 'speech A', 'speech O', 'speech E', 'speech M']
    files = []
    hc = B.HEAD_C + Vector((0, 0, 0.01))
    for n in names:
        c = {'face': F.EXPRESSIONS[n]}
        if n == 'curious':
            c.update(head_roll=-8, head_yaw=6)
        if n == 'confused':
            c.update(head_roll=10)
        if n in ('fear', 'terror'):
            c.update(shrug=0.8, head_pitch=-6 if n == 'terror' else -3)
        if n == 'squeeze':
            c.update(shrug=1.0, head_pitch=6)
        B.pose(b, c)
        studio.aim(cam, hc + Vector((-0.28, -1.25, 0.06)), hc, lens=85)
        fp = os.path.join(a.tmp, 'boy_expr_%s.png' % n)
        studio.render(fp)
        files.append(fp)
    montage(files, labels, os.path.join(a.out, 'boy_expressions.png'), '4x3', 'Boy - facial expression system (V2)', '+5+5')


CREATURE_IDLE = dict(hunch=0.45, lean=6, curl_L=0.35, curl_R=0.3, neck_pitch=18, elbow_L=-12, elbow_R=-8,
                     arm_out_L=4, arm_out_R=4, glow=8.0)


def creature_turn(a):
    reset()
    cam = studio.setup(res=(420, 760), samples=a.samples)
    c = C.build()
    files, labels = [], []
    for ang, lab in ((0, 'front'), (35, '3/4'), (90, 'side'), (180, 'back')):
        C.pose(c, CREATURE_IDLE)
        c.rig.ob.rotation_euler = (0, 0, math.radians(-ang))
        studio.aim(cam, (0, -7.2, 1.35), (0, 0, 1.12), lens=50)
        fp = os.path.join(a.tmp, 'cr_turn_%03d.png' % ang)
        studio.render(fp)
        files.append(fp)
        labels.append(lab)
    montage(files, labels, os.path.join(a.out, 'creature_turnaround.png'), '4x1', 'Creature - turnaround (V2)', '+6+6')


def creature_expr(a):
    reset()
    cam = studio.setup(res=(360, 420), samples=a.samples)
    c = C.build()
    tests = [('neutral', {}), ('head tilt (curious)', dict(head_roll=28)),
             ('jaw open (hiss)', dict(jaw=1.0, neck_pitch=8)), ('whisper (jaw 0.35)', dict(jaw=0.35, head_roll=-14)),
             ('eye flare', dict(glow=40.0)), ('looming (look down)', dict(head_pitch=28, neck_pitch=30))]
    files, labels = [], []
    for lab, extra in tests:
        k = dict(CREATURE_IDLE)
        k.update(extra)
        C.pose(c, k)
        bpy.context.view_layer.update()
        hp = c.skull.matrix_world.translation
        studio.aim(cam, hp + Vector((-0.35, -1.25, 0.05)), hp + Vector((0, 0, -0.02)), lens=85)
        fp = os.path.join(a.tmp, 'cr_expr_%d.png' % len(files))
        studio.render(fp)
        files.append(fp)
        labels.append(lab)
    montage(files, labels, os.path.join(a.out, 'creature_expressions.png'), '3x2', 'Creature - head / expression tests (V2)', '+5+5')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('what')
    ap.add_argument('--out', default=os.path.join(HERE, '..', 'out', 'sheets'))
    ap.add_argument('--tmp', default=os.path.join(HERE, '..', 'render', 'lookdev'))
    ap.add_argument('--samples', type=int, default=24)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.tmp, exist_ok=True)
    globals()[a.what](a)


if __name__ == '__main__':
    main()
