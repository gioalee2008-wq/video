"""Motion-compensated animatic, timed open captions and phone encode."""

import argparse
import subprocess
import cv2
import numpy as np
from cut import CUT, FPS, WORK, OUT, START
from voices import LINES

cv2.setNumThreads(1)
FLOW = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
GRID = np.stack(np.meshgrid(np.arange(270), np.arange(480)), axis=-1).astype("f")
X, Y = GRID.transpose(2, 0, 1)
VIGNETTE = (1 - 0.33 * ((X - 135) ** 2 / 180**2 + (Y - 220) ** 2 / 300**2) ** 1.65)[:, :, None]


def grade(image, shot):
    """Keep faces legible, cool the low end, and let the practicals bloom."""
    picture = image.astype("f") / 255
    bright = np.maximum(picture - 0.66, 0)
    glow = cv2.GaussianBlur(bright, (0, 0), 6)
    color = np.array([1.08, 1.01, 0.97], dtype="f")
    if START[shot] >= 1260 or shot == "memory":
        color = np.array([0.96, 0.99, 1.015], dtype="f")
    exponent = 0.88 if shot in ("blackout", "street", "door", "clock") else 0.97
    if START[shot] >= 1260:
        exponent = 1.075
    picture = picture**exponent * color + glow * 0.38
    shadows = np.maximum(0.36 - picture, 0)
    picture += shadows * np.array([0.095, 0.042, 0.018], dtype="f")
    vignette = cv2.resize(VIGNETTE, image.shape[1::-1])[:, :, None]
    return np.clip(255 * picture * vignette, 0, 255).astype("uint8")


def inbetweens(a, b, frames, hard):
    yield a
    if frames == 1:
        return
    if hard:
        for j in range(1, frames):
            yield a if j < frames // 2 else b
        return
    # Flow is estimated independently in each direction, never across edits.
    gray_a, gray_b = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b)]
    forward = FLOW.calc(gray_a, gray_b, None)
    backward = FLOW.calc(gray_b, gray_a, None)
    for j in range(1, frames):
        f = j / frames
        left = cv2.remap(a, GRID - f * forward, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        right = cv2.remap(
            b, GRID - (1 - f) * backward, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        # Prefer the closer pose at disocclusions (eyelids, fingers and feet).
        blend = cv2.addWeighted(left, 1 - f, right, f, 0)
        diff = cv2.cvtColor(cv2.absdiff(left, right), cv2.COLOR_BGR2GRAY)
        mask = cv2.dilate((diff > 32).astype("uint8"), np.ones((5, 5), "uint8"))
        cv2.copyTo(left if f < 0.5 else right, mask, blend)
        yield blend


def frames():
    for name, length in CUT:
        paths = sorted(WORK.glob(name + "-???.png"))
        indices = [int(x.stem[-3:]) for x in paths]
        assert indices and indices[0] == 0 and length - indices[-1] <= 10, name
        assert max(np.diff(indices)) <= 10, name
        plates = [grade(cv2.imread(str(x)), name) for x in paths]
        for i, (a, b) in enumerate(zip(plates, plates[1:])):
            gap = indices[i + 1] - indices[i]
            # Snap window lights and clock digits on the appropriate action.
            hard = name == "clock" and indices[i] < 25 <= indices[i + 1]
            hard |= name == "blackout" and indices[i] < 41 <= indices[i + 1]
            yield from inbetweens(a, b, gap, hard)
        for _ in range(length - indices[-1]):
            yield plates[-1]
    for _ in range(6):
        yield np.zeros((480, 270, 3), np.uint8)


def stamp(seconds, ass=False):
    m, s = divmod(round(seconds * 100), 6000)
    if ass:
        return f"0:{m:02}:{s // 100:02}.{s % 100:02}"
    return f"00:{m:02}:{s // 100:02},{s % 100:02}0"


def captions():
    # Absolute phrase boundaries within each recorded line.
    cuts = [
        [0.79, 1.91],
        [3.89],
        [6.77],
        [10.22],
        [13.72],
        [16.22, 17.67],
        [],
        [],
        [],
        [31.1],
        [35.62],
        [38.49],
        [],
        [],
        [52.39],
        [54.94, 56.38],
        [],
    ]
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 2",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Story,DejaVu Sans,67,&H00F3F5FF,&H00FFFFFF,&H0015100C,&H85000000,-1,0,0,0,95,100,0,0,1,5,4,5,70,70,0,1",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ass.extend(
        [
            r"Dialogue: 0,0:00:00.00,0:00:02.44,Story,,0,0,0,,{\pos(540,169)\fad(85,360)\fs36\fsp10\bord1\shad1\c&H8EDBFF&}IN THIS TOWN",
            r"Dialogue: 0,0:00:00.00,0:00:02.44,Story,,0,0,0,,{\pos(540,251)\fad(85,360)\fnDejaVu Serif\b0\fs99\fsp12\bord1\shad2}MIDNIGHT",
        ]
    )
    srt = []
    emphasis = (
        "midnight.",
        "your eyes.",
        "awake.",
        "the rule.",
        "three years ago.",
        "still human.",
        "One less.",
    )
    for (a, b, role, line), breaks in zip(LINES, cuts, strict=True):
        pieces = line.split(" / ")
        for start, end, words in zip([a] + breaks, breaks + [b], pieces, strict=True):
            if len(words) > 22:
                tokens = words.split()
                k = min(
                    range(1, len(tokens)),
                    key=lambda n: abs(len(" ".join(tokens[:n])) - len(" ".join(tokens[n:]))),
                )
                words = " ".join(tokens[:k]) + "\n" + " ".join(tokens[k:])
            srt.append(f"{len(srt) + 1}\n{stamp(start)} --> {stamp(end)}\n{words}\n")
            y = 285 if 34 <= start < 40 else 1370
            if start < 5 or 27 <= start <= 33:
                y = 1490
            if role == "Whisper":
                y = 1290
            color = r"{\c&H92D9FF&}" if role in ("Count", "Visitor") else ""
            for part in emphasis:
                words = words.replace(part, r"{\c&H6CB7FF&}" + part)
            text = r"{\pos(509," + str(y) + r")\fad(35,40)}" + color + words.replace("\n", r"\N")
            ass.append(f"Dialogue: 0,{stamp(start, True)},{stamp(end, True)},Story,{role},0,0,0,,{text}")
    (WORK / "captions.ass").write_text("\n".join(ass) + "\n")
    (OUT / "midnight.srt").write_text("\n".join(srt))


def encode(proof):
    captions()
    target = WORK / "proof.mp4" if proof else OUT / "midnight.mp4"
    size = "270:480" if proof else "1080:1920"
    vf = f"scale={size}:flags=lanczos:out_color_matrix=bt709,unsharp=5:5:.45,ass=captions.ass,format=yuv420p"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-filter_threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        "270x480",
        "-framerate",
        str(FPS),
        "-i",
        "-",
        "-i",
        "mix.wav",
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level",
        "4.1",
        "-preset",
        "veryfast",
        "-threads",
        "2",
        "-crf",
        "17",
        "-g",
        "30",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-af",
        "volume=-0.8dB",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-metadata",
        "title=IN THIS TOWN — MIDNIGHT",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE, cwd=WORK) as proc:
        for frame in frames():
            proc.stdin.write(frame.tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--stills", action="store_true")
    options = parser.parse_args()
    if options.stills:
        folder = OUT / "stills"
        folder.mkdir(exist_ok=True)
        for path in WORK.glob("still-*.png"):
            name = path.stem.split("-")[1]
            image = grade(cv2.imread(str(path)), name)
            if not cv2.imwrite(str(folder / (name + ".jpg")), image, [cv2.IMWRITE_JPEG_QUALITY, 96]):
                raise IOError(path)
    else:
        encode(options.proof)
