"""Build an episode's music-free sound-design track from its SOUND / DIALOGUE tables.

    <blender-python> audio_episode.py -- --episode ep01_midnight --out ../render/ep01_sfx.wav

Everything is synthesized (pipeline/sfx.py). No TTS is used: the two DIALOGUE windows are left
clear (ambience ducked, no competing SFX) so a voice-over recorded or generated in CapCut drops in.
Frame f is shown at time (f - 1) / fps, so SOUND times (stored as f / fps) are shifted by one frame.
"""
import sys, os, argparse, wave, importlib
import numpy as np
try:
    import bpy  # noqa: F401  (registers mathutils, which episode modules import)
except ImportError:
    pass
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'episodes'))
from pipeline import sfx as X
from pipeline.sfx import SR, place, t_axis, band, noise, env_ad


def build(ep):
    fps = ep.META['fps']
    dur = ep.META['frames'] / fps
    N = int(dur * SR)
    S = ep.SOUND
    d = 1.0 / fps
    T = lambda s: s - d                       # SOUND time -> display time
    t = t_axis(N)
    mix = np.zeros((2, N))
    fx = np.zeros((2, N))                     # reverb send
    v1, v2 = ep.DIALOGUE[0], ep.DIALOGUE[1]
    lunge, cut = T(S['lunge']), T(S['cut'])

    # --- ambience: room tone + low drone; opens up (hall air) once the door is open; ducks under the voice lines
    amb = X.drone(N)
    door0, door1 = (T(x) for x in S['door_creak'])
    env = np.clip(t / 0.3, 0, 1) * (0.8 + 0.35 * np.clip((t - door0) / 1.0, 0, 1))
    for dl in ep.DIALOGUE:
        env *= 1 - 0.45 * np.clip((t - dl['t0'] + 0.15) / 0.15, 0, 1) * np.clip((dl['t1'] + 0.2 - t) / 0.15, 0, 1)
    env *= 1 - np.clip((t - (lunge - 0.25)) / 0.12, 0, 1) * 0.92          # the held silence before the hit
    env *= t < cut
    place(mix, amb * env, 0, 0.55)
    place(mix, X.eerie_cluster(N, door0, lunge - 0.2, 0.010), 0, 1.0)

    # --- clock: soft relay ticks every second until midnight, then the flip
    flip = T(S['clock_flip'])
    tt = 0.12
    while tt < flip - 0.2:
        place(mix, X.clock_tick(0.25), tt, 1.0, 0.25)
        tt += 1.0
    place(mix, X.clock_flip(), flip, 0.9, 0.25)

    # --- heartbeat: 72 -> 150 bpm; stops dead at the lunge
    tt = 0.3
    while tt < lunge - 0.05:
        bpm = np.interp(tt, [0, flip, door0, T(S['finger_land']), lunge], [72, 88, 110, 140, 150])
        lvl = np.interp(tt, [0, flip, T(S['finger_land']), lunge], [0.35, 0.5, 0.75, 0.9])
        lub, dub = X.heartbeat(lvl)
        place(mix, lub, tt, 0.55)
        place(mix, dub, tt + 0.27 * 60 / bpm, 0.55)
        tt += 60.0 / bpm

    # --- the boy: gasp when midnight registers, fabric, shaky breaths (held when the fingers land)
    place(mix, X.gasp(0.35), T(S['squeeze_gasp']) - 0.03, 0.55, -0.1)
    for a, b in S['fabric']:
        place(mix, X.rustle(T(b) - T(a) + 0.2), T(a), 0.45, -0.05)
    land = T(S['finger_land'])
    tt = T(S['squeeze_gasp']) + 0.45
    while tt < lunge - 0.4:
        held = land - 0.05 < tt < land + 0.55
        in_vo = any(dl['t0'] - 0.1 < tt < dl['t1'] for dl in ep.DIALOGUE)
        if not held:
            place(mix, X.breath(0.30, 700, 3800, a=0.1, shaky=0.9), tt, 0.16 if in_vo else 0.3, -0.15)
        tt += 0.45 if tt < door0 else 0.36

    # --- the Counter: head snaps, door, fingers, footsteps, lamp, the landing on the pillow
    for s in S['head_snap']:
        place(mix, X.bone_crack(), T(s) - 0.03, 0.55, 0.2)
        place(fx, X.bone_crack(), T(s) - 0.03, 0.25)
    cr = X.creak(door1 - door0 + 0.3, base=18, res=(380, 820, 1650))
    place(mix, cr, door0, 0.55, 0.45)
    place(fx, cr, door0, 0.3)
    for k in range(3):
        place(mix, X.knock_wood(0.6 - 0.15 * k, 260 + 40 * k), T(S['hinge_fingers']) + 0.07 * k, 0.5, 0.5)
    for k, s in enumerate(S['footsteps']):
        g = 0.6 + 0.1 * k
        place(mix, X.floor_step(), T(s), g, 0.35 - 0.15 * k)
        place(fx, X.floor_step(), T(s), 0.25 * g)
    fl = S['flicker']
    lamp = lambda f: next((v for fr, v in reversed(fl) if f >= fr), 1.0)
    b0, b1 = (fl[0][0] - 1) / fps, (fl[-1][0] - 1) / fps
    place(mix, X.electric_buzz(b0, b1, lamp), b0, 0.5, 0.3)
    place(mix, X.soft_land(), land, 0.8, 0.25)
    # its breathing near his ear before it speaks (leaves the voice window itself clear)
    place(mix, X.breath(1.2, 150, 1800, a=0.5, fry=1.2), v2['t0'] - 1.35, 0.5, 0.55)
    place(mix, X.breath(0.5, 200, 2200, a=0.2, fry=0.6), v2['t1'] + 0.05, 0.35, 0.55)
    # rising pressure under the last line, cut short before the hit
    rs = X.riser(v2['t0'] - 0.3, lunge - 0.15)
    place(mix, rs, v2['t0'] - 0.3, 0.22)

    # --- the lunge: hiss + impact, ring over black
    place(mix, X.hiss_sting(0.5), lunge, 0.7, 0.2)
    imp = X.impact()
    place(mix, imp, lunge + 0.03, 1.0)
    place(fx, imp, lunge + 0.03, 0.9)
    n = N - int((cut) * SR)
    ring = np.sin(2 * np.pi * 3520 * t_axis(n)) * np.exp(-t_axis(n) * 2.2) * np.clip(t_axis(n) / 0.1, 0, 1)
    place(mix, ring, cut, 0.04)

    ir = X.reverb_ir(1.6, damp=2.2, bright=7000)
    for ch in range(2):
        mix[ch] += X.convolve(fx[ch], ir) * 0.5
        mix[ch] = band(mix[ch], 22, 17000, order=1)
    mix = mix / np.max(np.abs(mix)) * 1.6
    mix = np.tanh(mix) / np.tanh(1.6) * 0.93
    fi, fo = int(0.02 * SR), int(0.05 * SR)
    mix[:, :fi] *= np.linspace(0, 1, fi)
    mix[:, -fo:] *= np.linspace(1, 0, fo)
    return mix


def write_wav(path, mix):
    pcm = (np.clip(mix.T, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument('--episode', default='ep01_midnight')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    ep = importlib.import_module(a.episode)
    m = build(ep)
    write_wav(a.out, m)
    print('wrote', a.out, m.shape, 'peak %.3f' % float(np.max(np.abs(m))))
