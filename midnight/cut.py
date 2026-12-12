"""Half-open shot lengths in 30 fps delivery frames. The last six frames are black."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent / "v2/render/midnight"
OUT = ROOT / "out"
FPS = 30
CUT = [
    ("watch", 75),
    ("turn", 75),
    ("blackout", 75),
    ("street", 90),
    ("threshold", 45),
    ("neighbor", 54),
    ("curious", 96),
    ("resolve", 60),
    ("clock", 48),
    ("door", 81),
    ("approach", 75),
    ("hands", 36),
    ("bend", 60),
    ("whisper", 96),
    ("tempt", 54),
    ("memory", 130),
    ("squeeze", 50),
    ("hold", 60),
    ("rush", 72),
    ("explain", 54),
    ("question", 72),
    ("nod", 42),
    ("father", 96),
    ("dread", 60),
    ("smile", 84),
    ("shadow", 54),
]
START = {}
cursor = 0
for name, length in CUT:
    START[name] = cursor
    cursor += length
assert cursor == 1794
