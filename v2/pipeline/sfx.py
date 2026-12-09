"""Procedural SFX library (100% synthesized: no samples, no music, no paid assets).

Extracted from the V1 benchmark audio.py (which stays untouched) and generalized so episodes of any
length can use it. All functions return mono float64 numpy arrays at SR.
"""
import numpy as np

SR = 48000
FPS = 30.0
rng = np.random.default_rng(1234)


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


def electric_buzz(t0, t1, level_fn):
    n = int((t1 - t0 + 0.6) * SR)
    t = t_axis(n) + t0
    hum = np.zeros(n)
    for h, a in ((1, 1.0), (2, 0.6), (3, 0.5), (5, 0.32), (7, 0.2), (9, 0.12), (11, 0.08)):
        hum += a * np.sin(2 * np.pi * 60 * h * t + h)
    sizzle = band(noise(n), 2500, 9000) * (0.5 + 0.5 * np.sin(2 * np.pi * 120 * t))
    lvl = np.array([level_fn(int(tt * FPS) + 1) for tt in t])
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


def drone(N):
    t = t_axis(N)
    d = (np.sin(2 * np.pi * 41.2 * t) + np.sin(2 * np.pi * 41.9 * t + 1) + 0.5 * np.sin(2 * np.pi * 61.7 * t)
         + 0.25 * np.sin(2 * np.pi * 82.4 * t + 2) + 0.15 * np.sin(2 * np.pi * 123.6 * t))
    wind = band(noise(N), 60, 420) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.21 * t))
    room = band(noise(N), 200, 6000) * 0.05
    return d * 0.11 + wind * 0.45 + room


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




# ---- V2 additions ---------------------------------------------------------------
def eerie_cluster(N, t_in, t_out=None, level=0.012):
    """Dissonant minor-2nd cluster fading in at t_in (s), optionally out at t_out."""
    t = t_axis(N)
    s = np.zeros(N)
    for fq, a in ((587.3, 1.0), (622.3, 0.8), (880.0, 0.35), (932.3, 0.3)):
        s += a * np.sin(2 * np.pi * fq * t + rng.uniform(0, 6)) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.3 + 0.1 * a) * t))
    e = np.clip((t - t_in) / 1.5, 0, 1)
    if t_out is not None:
        e *= 1 - np.clip((t - t_out) / 0.3, 0, 1)
    return s * e * level


def clock_tick(level=1.0, bright=1.0):
    """Small plastic digital-clock relay tick."""
    n = int(0.08 * SR)
    t = t_axis(n)
    c = band(noise(n), 2000, 9000) * np.exp(-t * 600)
    r = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((3100 * bright, 1.0), (4700 * bright, 0.5))) * np.exp(-t * 120) * 0.25
    return (c + r) * level


def clock_flip():
    """The 11:59 -> 12:00 change: a double click and a tiny electronic chirp."""
    n = int(0.5 * SR)
    out = np.zeros(n)
    a = clock_tick(1.0)
    b = clock_tick(0.7, bright=1.2)
    out[:len(a)] += a
    out[int(0.045 * SR):int(0.045 * SR) + len(b)] += b
    t = t_axis(n)
    chirp = np.sin(2 * np.pi * 2093 * t) * np.exp(-t * 18) * (t > 0.09) * 0.05
    return out + chirp


def knock_wood(level=1.0, f0=220):
    """Bony fingertip tap on wood."""
    n = int(0.25 * SR)
    t = t_axis(n)
    s = band(noise(n), 200, 5000) * np.exp(-t * 160)
    s += sum(a * np.sin(2 * np.pi * f * t) for f, a in ((f0, 1.0), (f0 * 2.7, 0.5), (f0 * 5.1, 0.25))) * np.exp(-t * 40) * 0.5
    return s * level


def floor_step(level=1.0):
    """Barefoot weight on old floorboards: soft thud + small board creak."""
    s = thud() * 0.7
    c = creak(rng.uniform(0.18, 0.32), base=rng.uniform(30, 50), res=(rng.uniform(450, 700), rng.uniform(1000, 1500), 2300)) * 0.4
    out = np.zeros(max(len(s), len(c) + int(0.03 * SR)))
    out[:len(s)] += s
    out[int(0.03 * SR):int(0.03 * SR) + len(c)] += c
    return out * level


def soft_land(level=1.0):
    """Long fingers settling on a pillow: muffled thump + fabric."""
    n = int(0.35 * SR)
    t = t_axis(n)
    s = band(noise(n), 60, 700) * np.exp(-t * 25)
    s += rustle(0.35)[:n] * 0.5
    return s * level


def gasp(dur=0.35):
    return breath(dur, 900, 5000, a=0.05)


def hiss_sting(dur=0.5):
    """Short breathy creature hiss for the lunge."""
    n = int(dur * SR)
    t = t_axis(n)
    x = sweep_band(noise(n), 1800 + 2500 * (t / dur), q=1.4)
    return x * np.clip(t / 0.02, 0, 1) * np.exp(-t * 3.0) * 1.5
