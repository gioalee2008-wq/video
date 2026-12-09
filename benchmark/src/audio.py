"""Procedural sound design for BENCHMARK (100% synthesized, no samples, no music).

    python3 audio.py ../render/audio.wav

Every event is placed from the animation timeline in scene.py (frame f -> time (f-1)/30).
"""
import sys
import wave
import numpy as np

SR = 48000
DUR = 10.0
N = int(SR * DUR)
FPS = 30.0
rng = np.random.default_rng(1234)

# ---- timeline (must match scene.py) -----------------------------------------
def T(frame):
    return (frame - 1) / FPS

EYE_OPEN = T(9)
PULL0, PULL1 = T(24), T(50)
SNAP = T(66)
FLICK0, DARK = T(78), T(106)
CUT_B, CUT_C, CUT_D = T(121), T(176), T(211)
SQUEEZE = T(180)
LUNGE, IMPACT = T(272), T(276)
STEP_ENDS = {'RH': [133, 159, 228], 'LH': [145, 171], 'RF': [138, 164, 246], 'LF': [150, 176]}
LAMP = {78: 0.35, 79: 0.3, 80: 1.0, 81: 1.0, 82: 0.05, 83: 0.08, 84: 0.9, 85: 0.95, 86: 0.85, 87: 0.0,
        88: 0.6, 89: 0.1, 90: 0.12, 91: 1.0, 92: 1.0, 93: 0.95, 94: 1.0, 95: 0.2, 96: 0.0, 97: 0.7,
        98: 0.65, 99: 0.0, 100: 0.45, 101: 0.0, 102: 0.0, 103: 0.0, 104: 1.25, 105: 0.25}


def lamp_level(f):
    if f < 78:
        return 1.0
    return LAMP.get(f, 0.0)


# ---- DSP helpers -------------------------------------------------------------
def t_axis(n):
    return np.arange(n) / SR


def env_ad(n, a, d, curve=4.0):
    t = t_axis(n)
    e = np.where(t < a, (t / max(a, 1e-6)), np.exp(-curve * (t - a) / max(d, 1e-6)))
    return e


def band(x, lo=None, hi=None, order=2):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    H = np.ones_like(f)
    if lo:
        H *= 1 / np.sqrt(1 + (lo / f) ** (2 * order))
    if hi:
        H *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * H, len(x))


def peak(x, f0, q=8.0, gain=1.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    bw = f0 / q
    H = gain * np.exp(-0.5 * ((f - f0) / bw) ** 2)
    return np.fft.irfft(X * H, len(x))


def sweep_band(x, centers, q=2.5, win=2048, hop=512):
    """Time-varying band-pass: centers is an array (Hz) per sample."""
    out = np.zeros(len(x) + win)
    w = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / SR)
    for s in range(0, len(x), hop):
        seg = x[s:s + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        c = centers[min(s + win // 2, len(centers) - 1)]
        bw = c / q
        H = np.exp(-0.5 * ((f - c) / bw) ** 2)
        out[s:s + win] += np.fft.irfft(np.fft.rfft(seg * w) * H, win) * w
    return out[:len(x)] * (hop / (win * 0.375))


def noise(n):
    return rng.standard_normal(n)


def place(buf, sig, t0, gain=1.0, pan=0.0):
    """Add mono sig into stereo buf at time t0 with constant-power pan (-1..1)."""
    i0 = int(round(t0 * SR))
    if i0 >= buf.shape[1]:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), buf.shape[1] - i0)
    a = (pan + 1) * np.pi / 4
    buf[0, i0:i0 + n] += sig[:n] * gain * np.cos(a)
    buf[1, i0:i0 + n] += sig[:n] * gain * np.sin(a)


def reverb_ir(seconds, damp=3.0, bright=6000):
    n = int(seconds * SR)
    ir = noise(n) * np.exp(-damp * t_axis(n) / seconds * 2.3)
    ir = band(ir, 120, bright)
    ir[0] = 0
    return ir / np.sqrt(np.sum(ir ** 2))


def convolve(x, ir):
    L = len(x) + len(ir) - 1
    nfft = 1 << (L - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return y


# ---- sound designs -------------------------------------------------------------
def heartbeat(level=1.0):
    def thump(f0, f1, dur, amp):
        n = int(dur * SR)
        t = t_axis(n)
        fr = f1 + (f0 - f1) * np.exp(-t * 18)
        ph = 2 * np.pi * np.cumsum(fr) / SR
        body = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.18 * np.sin(3 * ph)   # harmonics: audible on phones
        click = band(noise(n), 60, 900) * np.exp(-t * 90) * 0.6
        return (body * np.exp(-t * 16) + click) * amp
    return thump(90, 48, 0.32, level), thump(110, 58, 0.25, level * 0.7)


def bone_crack():
    n = int(0.45 * SR)
    out = np.zeros(n)
    times = [0.0, 0.028, 0.05, 0.09, 0.13, 0.16, 0.21]
    for k, tt in enumerate(times):
        m = int(0.006 * SR)
        c = band(noise(m), 1500, 7000) * np.exp(-t_axis(m) * 900)
        r = peak(np.pad(c, (0, int(0.04 * SR))), 900 + 300 * k, q=6, gain=4.0)
        i = int(tt * SR)
        out[i:i + len(r)] += r[:n - i] * (1.0 - 0.08 * k)
    crunch = band(noise(n), 300, 3500) * env_ad(n, 0.01, 0.25) * (rng.random(n) < 0.06) * 2.5
    thud = np.sin(2 * np.pi * 70 * t_axis(n)) * np.exp(-t_axis(n) * 22) * 0.6
    return out + crunch + thud


def electric_buzz(t0, t1):
    n = int((t1 - t0 + 0.6) * SR)
    t = t_axis(n) + t0
    hum = np.zeros(n)
    for h, a in ((1, 1.0), (2, 0.6), (3, 0.5), (5, 0.32), (7, 0.2), (9, 0.12), (11, 0.08)):
        hum += a * np.sin(2 * np.pi * 60 * h * t + h)
    sizzle = band(noise(n), 2500, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 120 * t))
    lvl = np.array([lamp_level(int(tt * FPS) + 1) for tt in t])
    # smooth slightly so it isn't digital-clicky, but keep the stutter
    k = int(0.004 * SR)
    lvl_s = np.convolve(lvl, np.ones(k) / k, mode='same')
    flicker = np.abs(np.diff(np.concatenate([[1.0], lvl]))) > 0.3
    pops = np.zeros(n)
    for i in np.where(flicker)[0]:
        m = int(0.02 * SR)
        p = band(noise(m), 800, 9000) * np.exp(-t_axis(m) * 250)
        pops[i:i + m] += p[:max(0, min(m, n - i))] * 1.2
    gate = np.clip((t - t0) / 0.05, 0, 1) * (t < t1 + 0.02)
    sig = (hum * 0.10 + sizzle * 0.25) * lvl_s * gate + pops
    return sig


def bulb_pop():
    n = int(0.9 * SR)
    t = t_axis(n)
    crack = band(noise(n), 1000, 12000) * np.exp(-t * 140) * 1.5
    tink = (np.sin(2 * np.pi * 4150 * t) + 0.6 * np.sin(2 * np.pi * 6230 * t) + 0.3 * np.sin(2 * np.pi * 9310 * t)) * np.exp(-t * 9) * 0.12
    low = np.sin(2 * np.pi * 85 * t) * np.exp(-t * 30) * 0.4
    return crack + tink + low


def whoosh(dur, f_start=180, f_end=3200):
    n = int(dur * SR)
    t = t_axis(n) / dur
    centers = f_start * (f_end / f_start) ** (t ** 1.6)
    x = sweep_band(noise(n), centers, q=1.6)
    e = (t ** 2.2) * (1 - np.clip((t - 0.93) / 0.07, 0, 1))
    return x * e


def sub_boom(f0=110, f1=32, dur=1.6, drive=1.8):
    n = int(dur * SR)
    t = t_axis(n)
    fr = f1 + (f0 - f1) * np.exp(-t * 5)
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.sin(ph) * np.exp(-t * 2.6)
    s = np.tanh(s * drive) / np.tanh(drive)
    s += 0.35 * np.sin(2 * ph) * np.exp(-t * 5)     # upper harmonic for small speakers
    return s


def creak(dur=0.5, base=38, res=(620, 1350, 2300)):
    """Stick-slip wood creak: jittery impulse train through wooden resonances."""
    n = int(dur * SR)
    out = np.zeros(n)
    tt = 0.0
    while tt < dur:
        fr = base * (1 + 0.6 * np.sin(tt * 9) + 0.3 * rng.standard_normal())
        fr = max(fr, 12)
        i = int(tt * SR)
        if i < n:
            out[i] += rng.uniform(0.5, 1.0)
        tt += 1.0 / fr
    y = sum(peak(out, f0, q=10, gain=1.0) for f0 in res)
    return y * np.sin(np.pi * np.clip(t_axis(n) / dur, 0, 1)) ** 0.7


def thud():
    n = int(0.45 * SR)
    t = t_axis(n)
    fr = 45 + 50 * np.exp(-t * 25)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 14)
    s += band(noise(n), 40, 500) * np.exp(-t * 30) * 0.5
    s += 0.3 * np.sin(2 * 2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 18)
    return s


def breath(dur, lo=500, hi=3500, a=0.3, shaky=0.0, fry=0.0):
    n = int(dur * SR)
    t = t_axis(n)
    x = band(noise(n), lo, hi)
    x = peak(x, (lo + hi) / 2.5, q=1.5, gain=1.5) + 0.4 * x
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    e *= np.clip(t / a, 0, 1)
    if shaky:
        e *= 1 + shaky * np.sin(2 * np.pi * 9 * t + rng.uniform(0, 6)) * np.sin(2 * np.pi * 3.1 * t)
    if fry:
        e *= 1 + fry * (np.sin(2 * np.pi * 38 * t) > 0.6)
    return x * e


def rustle(dur):
    n = int(dur * SR)
    x = band(noise(n), 1800, 9000)
    grains = (rng.random(n) < 0.004).astype(float)
    grains = np.convolve(grains, np.hanning(int(0.01 * SR)), mode='same')
    return x * (0.25 + grains) * np.sin(np.pi * np.clip(t_axis(n) / dur, 0, 1))


def drone():
    t = t_axis(N)
    d = (np.sin(2 * np.pi * 41.2 * t) + np.sin(2 * np.pi * 41.9 * t + 1) + 0.5 * np.sin(2 * np.pi * 61.7 * t)
         + 0.25 * np.sin(2 * np.pi * 82.4 * t + 2) + 0.15 * np.sin(2 * np.pi * 123.6 * t))
    wind = band(noise(N), 60, 420) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.21 * t))
    room = band(noise(N), 200, 6000) * 0.05
    return d * 0.11 + wind * 0.45 + room


def eerie_tones():
    """Dissonant minor-2nd cluster; fades in after the reveal."""
    t = t_axis(N)
    s = np.zeros(N)
    for fq, a in ((587.3, 1.0), (622.3, 0.8), (880.0, 0.35), (932.3, 0.3)):
        s += a * np.sin(2 * np.pi * fq * t + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.3 + 0.1 * a) * t))
    e = np.clip((t - PULL1) / 1.5, 0, 1) * (1 - 0.6 * np.clip((t - DARK) / 0.5, 0, 1) * (t < CUT_D))
    return s * e * 0.012


def riser(t0, t1):
    n = int((t1 - t0) * SR)
    t = t_axis(n)
    u = t / (t1 - t0)
    s = np.zeros(n)
    for k in range(5):
        f = 55 * 2 ** k * 2 ** (u * 1.6)
        w = np.exp(-0.5 * ((np.log2(f) - np.log2(400)) / 1.3) ** 2)
        s += w * np.sin(2 * np.pi * np.cumsum(f) / SR)
    nz = sweep_band(noise(n), 300 * 2 ** (u * 3.5), q=1.2)
    e = u ** 2.4
    return (s * 0.5 + nz * 0.8) * e


def impact():
    n = int(0.9 * SR)
    t = t_axis(n)
    s = sub_boom(160, 30, 0.9, drive=3.0) * 1.3
    body = band(noise(n), 60, 2500) * np.exp(-t * 9) * 1.2
    metal = sum(a * np.sin(2 * np.pi * fq * t) for fq, a in ((523, 1), (1371, 0.7), (2231, 0.5), (3407, 0.35), (4811, 0.25)))
    metal = metal * np.exp(-t * 3.5) * 0.25
    click = band(noise(n), 2000, 12000) * np.exp(-t * 400) * 2.0
    screech = sweep_band(noise(n), 2400 * 2 ** (-t * 1.5), q=12) * np.exp(-t * 4) * 3.0
    return np.tanh((s + body + metal + click + screech) * 1.3)


# ---- build the mix ---------------------------------------------------------------
def build():
    mix = np.zeros((2, N))
    fx = np.zeros((2, N))       # reverb send
    t = t_axis(N)

    # ambience bed (ducks to near-silence for the impact's black tail)
    amb = drone()
    amb_env = np.clip(t / 0.4, 0, 1) * (1 - 0.35 * np.clip((t - DARK) / 0.3, 0, 1) * (t < CUT_B)) * (t < IMPACT)
    place(mix, amb * amb_env, 0, 0.55)
    place(mix, eerie_tones() * (t < IMPACT), 0, 1.0, 0.0)

    # heartbeat: 66 bpm -> 120 bpm after the reveal -> 150 bpm in the close-up; stops dead at impact
    tt = 0.05
    while tt < IMPACT - 0.02:
        bpm = np.interp(tt, [0, PULL1, CUT_B, CUT_D, IMPACT], [66, 100, 118, 150, 165])
        lvl = np.interp(tt, [0, PULL1, CUT_D, IMPACT], [0.45, 0.6, 0.8, 1.0])
        lub, dub = heartbeat(lvl)
        cut = int((IMPACT - tt) * SR)
        place(mix, lub[:max(cut, 0)], tt, 0.55)
        place(mix, dub[:max(cut - int(0.27 * 60 / bpm * SR), 0)], tt + 0.27 * 60 / bpm, 0.55)
        tt += 60.0 / bpm

    # eye opens: sharp gasp
    place(mix, breath(0.42, 900, 5000, a=0.05), EYE_OPEN - 0.04, 0.6, -0.1)
    # pull-back whoosh -> reveal boom
    place(mix, whoosh(PULL1 - PULL0 + 0.05), PULL0, 0.55)
    place(mix, sub_boom(95, 30, 2.0), PULL1 - 0.02, 0.75)
    place(fx, sub_boom(95, 30, 2.0), PULL1 - 0.02, 0.2)
    # creature: low breath/growl while perched
    place(mix, breath(1.1, 120, 900, a=0.4, fry=0.8), T(52), 0.35, 0.15)
    # head snap: anticipation tick + crack
    place(mix, bone_crack() * 0.6, T(62), 0.25, 0.1)
    place(mix, bone_crack(), SNAP - 0.04, 0.75, 0.1)
    place(fx, bone_crack(), SNAP - 0.04, 0.3)
    # lamp flicker buzz + final pop + silence
    place(mix, electric_buzz(FLICK0 - 0.6, DARK), FLICK0 - 0.6, 0.6, 0.35)
    place(mix, bulb_pop(), DARK - 0.01, 0.7, 0.35)
    place(fx, bulb_pop(), DARK - 0.01, 0.5)
    # cut to low angle: weight shift creak + rumble swell
    place(mix, creak(0.9, base=24, res=(420, 980, 1900)), CUT_B - 0.1, 0.45, -0.2)
    place(mix, band(noise(int(2.5 * SR)), 25, 140) * env_ad(int(2.5 * SR), 1.2, 1.3), CUT_B, 0.8)
    # footsteps: each plant = mattress thud + frame creak
    for limb, frames in STEP_ENDS.items():
        pan = 0.35 if limb[0] == 'R' else -0.35
        for k, fr in enumerate(frames):
            tt = T(fr)
            g = 0.85 if fr < 211 else 0.5
            place(mix, thud(), tt - 0.01, g, pan)
            place(mix, creak(rng.uniform(0.25, 0.45), base=rng.uniform(25, 45),
                             res=(rng.uniform(500, 800), rng.uniform(1100, 1600), 2400)), tt + 0.02, 0.35 * g, pan)
            place(fx, thud(), tt, 0.25 * g)
    # boy: squeeze -> whimper breath, blanket rustle, trembling breaths
    place(mix, rustle(0.55), SQUEEZE + 0.02, 0.35, 0.0)
    place(mix, breath(0.5, 700, 4000, a=0.08, shaky=0.7), SQUEEZE - 0.05, 0.45)
    tt = SQUEEZE + 0.6
    while tt < IMPACT - 0.3:
        place(mix, breath(0.32, 700, 3800, a=0.1, shaky=0.9), tt, 0.32, -0.15)
        tt += 0.42
    # creature exhale right at his ear (panned to the creature side), slow and close
    place(mix, breath(1.2, 150, 1800, a=0.5, fry=1.2), T(222), 0.6, 0.6)
    place(mix, breath(1.0, 250, 2600, a=0.3, fry=0.6), T(246), 0.75, 0.7)
    # rising tension, cut a beat before the impact (the silence makes the hit land)
    rs = riser(CUT_D, LUNGE)
    place(mix, rs, CUT_D, 0.35)
    # the held breath: everything drops away just before the hit
    duck = 1 - 0.85 * np.clip((t - (LUNGE - 0.05)) / 0.12, 0, 1)
    mix *= duck
    fx *= duck
    # IMPACT
    imp = impact()
    place(mix, imp, IMPACT, 1.0)
    place(fx, imp, IMPACT, 0.9)
    # tinnitus ring over the black
    n = int((DUR - IMPACT) * SR)
    ring = np.sin(2 * np.pi * 3520 * t_axis(n)) * np.exp(-t_axis(n) * 2.2) * np.clip(t_axis(n) / 0.15, 0, 1)
    place(mix, ring, IMPACT, 0.05)

    # reverb: bedroom-sized for the fx bus
    ir = reverb_ir(1.8, damp=2.2, bright=7000)
    for ch in range(2):
        mix[ch] += convolve(fx[ch], ir) * 0.5
    # gentle high-pass + master limiter
    for ch in range(2):
        mix[ch] = band(mix[ch], 22, 17000, order=1)
    peak_ = np.max(np.abs(mix))
    mix = mix / peak_ * 1.6
    mix = np.tanh(mix) / np.tanh(1.6)
    mix *= 0.93
    # fades: very short in, hard stop at 10 s
    fi = int(0.02 * SR)
    mix[:, :fi] *= np.linspace(0, 1, fi)
    fo = int(0.05 * SR)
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
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
    m = build()
    write_wav(out, m)
    print('wrote', out, m.shape, 'peak', float(np.max(np.abs(m))))
