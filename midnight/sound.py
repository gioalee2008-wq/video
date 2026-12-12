"""Synthesize a stereo Foley bed and mix it with the synchronized voice stem."""

import sys
import subprocess
import numpy as np
import soundfile as sf
from cut import WORK, ROOT, OUT
from voices import LINES

sys.path.insert(0, str(ROOT.parent / "v2"))
from pipeline import sfx as fx

SR = fx.SR
mix = np.zeros((2, 60 * SR))


def cue(at, signal, peak, pan=0):
    fx.place(mix, signal, at, peak / max(0.0001, np.max(abs(signal))), pan)


def chime(at, key, level, duration=1.75):
    t = np.arange(round(SR * duration)) / SR
    partials = sum(
        np.sin(2 * np.pi * key * f * t) * v * np.exp(-t * f * 1.38)
        for f, v in [(1, 1), (2.01, 0.46), (3.974, 0.18), (5.13, 0.11)]
    )
    cue(at, partials * (1 - np.exp(-t * 160)), level)


def heartbeat():
    first, second = fx.heartbeat()
    signal = np.zeros(SR // 2)
    signal[: len(first)] = first
    signal[8400 : 8400 + len(second)] += second
    return signal


def bed():
    cue(0, fx.drone(SR * 42), 0.105)
    cue(0, fx.impact(), 0.52)
    cue(0.23, fx.gasp(0.43), 0.09, -0.38)
    cue(2.81, fx.bone_crack(), 0.24, 0.36)
    cue(4.9, fx.whoosh(0.7), 0.12)
    cue(6.34, fx.bulb_pop(), 0.29)
    cue(6.37, fx.sub_boom(), 0.39)
    for i in range(4):
        cue(7.53 + 0.75 * i, fx.floor_step(), 0.16 + i * 0.032, (-1) ** i * 0.27)
    for at in [11.05, 11.49]:
        cue(at, fx.knock_wood(), 0.24, 0.31)
    for i in range(7):
        cue(12.12 + i * 1.1, heartbeat(), 0.16 + i * 0.018)
    cue(12.22, fx.breath(0.91, shaky=0.5), 0.084)
    cue(17.73, fx.rustle(0.6), 0.128)
    cue(19.1, fx.clock_tick(), 0.265)
    cue(19.84, fx.clock_flip(), 0.4)
    chime(19.85, 196, 0.19, 3)
    cue(20.77, fx.creak(1.86), 0.44, 0.43)
    for i, at in enumerate([22.72, 23.36, 24.22, 25.10, 25.76]):
        cue(at, fx.floor_step(), 0.29 + i * 0.05, 0.32 - 0.1 * i)
        cue(at, fx.sub_boom(84, 43, 0.62), 0.16 + 0.044 * i)
    cue(26, fx.rustle(0.57), 0.18, -0.25)
    cue(26.62, fx.gasp(), 0.13)
    cue(27.07, fx.breath(1.41, shaky=0.33), 0.095, 0.52)
    cue(29.28, fx.creak(0.56), 0.095)
    for at in [30.24, 31.25, 32.08, 32.81, 33.43]:
        cue(at, heartbeat(), 0.27)
    cue(32.09, fx.riser(0, 1.84), 0.16)
    cue(33.96, fx.whoosh(0.35), 0.16)
    # A music box fragment from the photograph returns a semitone lower at the reveal.
    for i, key in enumerate([659, 587, 493]):
        chime(34.38 + i * 0.75, key, 0.068)
    cue(37.43, fx.sub_boom(dur=2.6), 0.34)
    cue(38.55, fx.rustle(0.42), 0.185)
    cue(39.98, fx.breath(1.82, shaky=0.76), 0.16, -0.19)
    cue(41.62, fx.bone_crack(), 0.21)
    for t0 in [42.03, 42.23, 43.28]:
        t = np.arange(round(0.24 * SR)) / SR
        bird = np.sin(2 * np.pi * (2110 * t + 1390 * t * t)) * np.sin(np.pi * t / 0.24) ** 3
        cue(t0, bird, 0.022, -0.55)
    for i in range(8):
        cue(42.12 + 0.29 * i, fx.floor_step(), 0.13, 0.4 - 0.1 * i)
    cue(44.28, fx.gasp(0.31), 0.15)
    cue(48.7, fx.rustle(0.63), 0.12)
    cue(49.75, fx.drone(SR * 10), 0.14)
    for i, key in enumerate([622, 554, 466]):
        chime(50.1 + i * 0.78, key, 0.05)
    cue(53.26, heartbeat(), 0.26)
    cue(55.29, fx.riser(0, 2.51), 0.16)
    cue(58.23, fx.bone_crack(), 0.34)
    cue(58.59, fx.impact(), 0.29)


def mixdown():
    bed()
    write_mix(WORK / "sfx.wav", mix.copy())
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            WORK / "sfx.wav",
            "-af",
            "volume=-0.8dB",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            OUT / "sfx.m4a",
        ],
        check=True,
    )
    voice, rate = sf.read(WORK / "voices.wav")
    assert rate == SR
    for a, b, role, _ in LINES:
        start, end = round(a * SR), round(b * SR)
        clip = voice[start:end]
        if role in ("Count", "Visitor", "Whisper"):
            low = role in ("Count", "Whisper")
            fx.place(mix, clip, a, 0.78 if low else 1.27, 0.19)
            for j in range(1, 5):
                fx.place(mix, clip, a + 0.083 * j, 0.36 * 0.48 ** (j - 1), (-1) ** j * 0.6)
            if low:
                cue(a, fx.hiss_sting(b - a), 0.076)
        else:
            fx.place(mix, clip, a, 1.26)
            fx.place(mix, clip, a + 0.082, 0.07, 0.38)
    write_mix(WORK / "mix.wav", mix)


def write_mix(path, track):
    fade = round(59.8 * SR)
    track[:, fade - 1200 : fade] *= np.linspace(1, 0, 1200)
    track[:, fade:] = 0
    sf.write(path, 0.95 * np.tanh(track.T * 1.7), SR, subtype="PCM_24")


if __name__ == "__main__":
    mixdown()
