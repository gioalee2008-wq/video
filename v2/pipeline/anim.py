"""Animation primitives: key-pose tracks, easing, springs (follow-through) and smooth noise.

A Track is a list of keys ``(frame, value, ease)``. ``ease`` describes how the motion ARRIVES at that
key from the previous one, so timing/spacing is authored per key the way an animator works:

    'linear'  constant speed (mechanical - use sparingly)
    'io'      slow out, slow in (default, natural move between holds)
    'in'      accelerate into the key (falls, the start of a lunge)
    'out'     decelerate into the key (settles)
    'snap'    very fast arrival with a slight overshoot and settle (head snaps, jolts)
    'back'    overshoot then settle (follow-through on bigger moves)
    'hold'    stay on previous value until this key (stepped)
    'creep'   very slow start, long tail - the creature's unnatural glide

Values may be floats or tuples/lists (vectors); vectors are interpolated component-wise.
"""
import math
import numpy as np


def _ease(kind, t):
    t = min(max(t, 0.0), 1.0)
    if kind == 'linear':
        return t
    if kind == 'in':
        return t * t * t
    if kind == 'out':
        return 1 - (1 - t) ** 3
    if kind == 'io':
        return t * t * (3 - 2 * t) if t < 1 else 1.0
    if kind == 'io2':        # stronger slow-in/slow-out
        return t ** 3 * (t * (t * 6 - 15) + 10)
    if kind == 'snap':
        # reach ~100% in the first 45% of the time, overshoot ~8%, settle
        if t < 0.45:
            u = t / 0.45
            return 1.08 * (1 - (1 - u) ** 3)
        u = (t - 0.45) / 0.55
        return 1.08 - 0.08 * (u * u * (3 - 2 * u))
    if kind == 'back':
        s = 1.4
        u = t - 1
        return 1 + u * u * ((s + 1) * u + s)
    if kind == 'hold':
        return 0.0 if t < 1 else 1.0
    if kind == 'creep':
        return t ** 2.2 * (3 - 2.2 * t) / 0.8 if t < 1 else 1.0
    raise ValueError(kind)


class Track:
    def __init__(self, keys, default_ease='io'):
        ks = []
        for k in keys:
            if len(k) == 2:
                k = (k[0], k[1], default_ease)
            ks.append((float(k[0]), np.asarray(k[1], dtype=float), k[2]))
        ks.sort(key=lambda k: k[0])
        self.keys = ks

    def __call__(self, f):
        ks = self.keys
        if f <= ks[0][0]:
            return _out(ks[0][1])
        if f >= ks[-1][0]:
            return _out(ks[-1][1])
        for (f0, v0, _), (f1, v1, e) in zip(ks, ks[1:]):
            if f0 <= f <= f1:
                t = (f - f0) / (f1 - f0) if f1 > f0 else 1.0
                return _out(v0 + (v1 - v0) * _ease(e, t))
        return _out(ks[-1][1])


def _out(v):
    return float(v) if v.ndim == 0 else v.copy()


def track(keys, default_ease='io'):
    return Track(keys, default_ease)


# ----------------------------------------------------------------------------
# smooth deterministic noise (for tremble, breathing irregularity, idle drift)
# ----------------------------------------------------------------------------
def _hash(i, seed):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return (x - math.floor(x)) * 2 - 1


def vnoise(t, seed=0.0):
    """1D value noise in [-1,1] with smooth (quintic) interpolation; period ~1 unit."""
    i = math.floor(t)
    u = t - i
    u = u * u * u * (u * (u * 6 - 15) + 10)
    return _hash(i, seed) * (1 - u) + _hash(i + 1, seed) * u


def fbm(t, seed=0.0, octaves=3):
    v, a, fr, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        v += a * vnoise(t * fr, seed + o * 17.3)
        norm += a
        a *= 0.5
        fr *= 2.07
    return v / norm


def tremble(f, amp, hz=9.0, seed=0.0, fps=30.0):
    """Fast fear tremble: band-limited noise around `hz` (cycles/second)."""
    t = f / fps * hz
    return amp * (0.7 * vnoise(t, seed) + 0.3 * vnoise(t * 2.3, seed + 5))


def breath(f, period_s, fps=30.0, sharp=0.0):
    """0..1 breathing phase; `sharp` > 0 makes quick inhales / slow exhales (fear)."""
    ph = (f / fps / period_s) % 1.0
    if sharp <= 0:
        return 0.5 - 0.5 * math.cos(2 * math.pi * ph)
    a = 0.25 + 0.25 * (1 - sharp)     # inhale fraction
    if ph < a:
        return math.sin(0.5 * math.pi * ph / a)
    return math.cos(0.5 * math.pi * (ph - a) / (1 - a))


# ----------------------------------------------------------------------------
# springs: follow-through / overlapping action computed from a driving signal
# ----------------------------------------------------------------------------
def spring_series(target, freq=3.0, damping=0.35, fps=30.0, substeps=4):
    """Critically-under-damped spring that chases `target` (array [n] or [n,k]).
    freq in Hz, damping ratio (0..1). Returns the lagged/overshooting series."""
    tgt = np.asarray(target, dtype=float)
    x = tgt[0].copy()
    v = np.zeros_like(x)
    w = 2 * math.pi * freq
    dt = 1.0 / fps / substeps
    out = np.empty_like(tgt)
    for i in range(len(tgt)):
        for _ in range(substeps):
            a = w * w * (tgt[i] - x) - 2 * damping * w * v
            v = v + a * dt
            x = x + v * dt
        out[i] = x
    return out


def lag(series, frames):
    """Delay a series by a (fractional) number of frames - overlapping action between body parts."""
    s = np.asarray(series, dtype=float)
    idx = np.clip(np.arange(len(s)) - frames, 0, len(s) - 1)
    i0 = np.floor(idx).astype(int)
    i1 = np.minimum(i0 + 1, len(s) - 1)
    u = (idx - i0)
    if s.ndim > 1:
        u = u[:, None]
    return s[i0] * (1 - u) + s[i1] * u


def smoothstep(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def pulse(f, f0, f1, attack=3, release=6):
    """Envelope 0->1->0 between f0..f1 with given attack/release in frames."""
    if f < f0 or f > f1 + release:
        return 0.0
    a = smoothstep(f0, f0 + attack, f)
    r = 1 - smoothstep(f1, f1 + release, f)
    return min(a, r)
