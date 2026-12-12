"""Create the timed dialogue stem locally with Kokoro v1.0 and its English voices."""

import subprocess
import numpy as np
import soundfile as sf
from cut import WORK, OUT

# Start, end, role, script. Slashes mark the changes of caption.
LINES = [
    (0.035, 2.76, "Narrator", "In this town, / everyone must pretend / to sleep at midnight."),
    (2.79, 5.07, "Narrator", "No matter what you hear, / never open your eyes."),
    (5.73, 8.96, "Narrator", "Every night, / something enters every house"),
    (9.28, 11.78, "Narrator", "and counts / the sleeping residents."),
    (12.04, 15.05, "Narrator", "Nobody knows what happens / if it catches you awake."),
    (15.29, 18.95, "Narrator", "But one night, / a curious boy decided / to break the rule."),
    (22.08, 22.71, "Count", "One."),
    (24.8, 25.59, "Count", "Two."),
    (27.5, 29.65, "Visitor", "It’s okay, sweetheart."),
    (30.04, 33.1, "Visitor", "You can open / your eyes now."),
    (34.1, 36.45, "Narrator", "But then he remembered / something."),
    (36.93, 40.36, "Narrator", "His mother had died / three years ago."),
    (44.43, 46.12, "Boy", "Dad! It used Mom’s voice."),
    (46.43, 48.46, "Father", "Did you hear it counting?"),
    (50.21, 53.46, "Father", "It stopped counting people / years ago."),
    (53.88, 57.84, "Father", "Now it counts / how many of us / are still human."),
    (58.55, 59.72, "Whisper", "One less."),
]
CAST = {
    "Narrator": "am_michael",
    "Visitor": "af_heart",
    "Father": "bm_george",
    "Whisper": "af_bella",
    "Boy": "af_sky",
    "Count": "bm_lewis",
}


def generate():
    import onnxruntime as rt
    from kokoro_onnx import Kokoro

    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    options = rt.SessionOptions()
    options.intra_op_num_threads = 2
    session = rt.InferenceSession(str(WORK.parent / "kokoro-v1.0.int8.onnx"), options)
    model = Kokoro.from_session(session, str(WORK.parent / "voices-v1.0.bin"))
    stem = np.zeros(60 * 48000)
    for i, (start, end, role, line) in enumerate(LINES):
        text = line.replace(" / ", " ").replace("’", "'")
        samples, rate = model.create(
            text,
            voice=CAST[role],
            speed=1.14 if i < 2 else (0.74 if role in ("Visitor", "Father", "Whisper") else 0.93),
            lang="en-gb" if role == "Father" else "en-us",
        )
        active = np.flatnonzero(abs(samples) > 0.007)
        samples = samples[max(0, active[0] - 480) : active[-1] + 1000]
        pitch = {"Whisper": 0.70, "Count": 0.68, "Boy": 1.08, "Father": 0.91, "Narrator": 0.96}.get(role, 1)
        tempo = max(0.76, len(samples) / rate / pitch / (end - start))
        print(i, role, round(tempo, 2), flush=True)
        command = [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-i",
            "-",
            "-af",
            f"asetrate={round(rate * pitch)},aresample=48000,atempo={tempo:.5f}",
            "-f",
            "f32le",
            "-",
        ]
        audio = np.frombuffer(
            subprocess.check_output(command, input=samples.astype("f").tobytes()), "f"
        ).copy()
        audio *= 0.112 / np.sqrt(np.mean(audio**2))
        audio[-600:] *= np.linspace(1, 0, 600)
        if role in ("Whisper", "Count"):
            audio = np.tanh(audio * 6) * 0.36
        pos = round(start * 48000)
        stem[pos : pos + len(audio)] += audio
    sf.write(WORK / "speech.wav", stem, 48000, subtype="FLOAT")
    (WORK / "speech.wav").replace(WORK / "voices.wav")
    with (OUT / "script.md").open("w") as script:
        print(
            "# IN THIS TOWN — MIDNIGHT\n\nTime in seconds from picture start. / marks a caption break.\n",
            file=script,
        )
        for start, end, role, line in LINES:
            print(f"- {start:05.2f}–{end:05.2f} **{role}**  {line}", file=script)
        print("\nCut all sound with the picture at 59.80.", file=script)


if __name__ == "__main__":
    generate()
