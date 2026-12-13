"""Render episode poses directly, with one scene build per set."""

import argparse
import sys
import time
from cut import CUT, START, ROOT, WORK

sys.path.insert(0, str(ROOT.parent / "v2"))
import bpy
from night import bedroom, night

SETS = {
    "night": [
        "watch",
        "turn",
        "neighbor",
        "curious",
        "resolve",
        "clock",
        "door",
        "approach",
        "hands",
        "bend",
        "whisper",
        "tempt",
        "squeeze",
        "hold",
    ],
    "town": ["blackout", "street", "threshold"],
    "dawn": ["rush", "explain", "question", "nod", "father", "dread", "smile", "shadow"],
    "photo": ["memory"],
}


def shoot(stage, options):
    if stage == "night":
        production, evaluate = bedroom(), night
    else:
        from locations import build, direct

        production, evaluate = build(stage), direct
    scene = production.scene
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.cycles.seed = 17
    if options.stills:
        scene.render.resolution_percentage = 50
        scene.cycles.samples = 5
    for name, length in CUT:
        if name not in SETS[stage] or (options.shots and name not in options.shots):
            continue
        slow = {
            "blackout",
            "clock",
            "memory",
            "hold",
            "bend",
            "tempt",
            "squeeze",
            "curious",
            "neighbor",
            "resolve",
            "hands",
            "dread",
        }
        interval = options.step * (2 if name in slow else 1)
        indices = list(range(0, length, interval))
        # Give high-velocity actions extra poses between the regular samples.
        if options.step == 5:
            fast_end = {
                "watch": 25,
                "turn": 20,
                "shadow": 35,
                "nod": length,
                "rush": length,
                "explain": length,
                "approach": 22,
            }
            if name in fast_end:
                indices = sorted(indices + list(range(2, fast_end[name], 5)))
        if options.stills:
            stills = {"watch": 0, "turn": 35, "street": 40, "whisper": 65, "memory": 60, "shadow": 45}
            if name not in stills:
                continue
            indices = [stills[name]]
        elif options.proof:
            indices = sorted({0, indices[len(indices) // 2], indices[-1]})
        for i in indices:
            path = WORK / f"{name}-{i:03}.png"
            if options.stills:
                path = WORK / f"still-{name}.png"
            if path.exists() and not options.replace:
                continue
            start = time.perf_counter()
            evaluate(production, name, i / (length - 1), (START[name] + i) / 30)
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            elapsed = time.perf_counter() - start
            with (WORK / "timings.tsv").open("a") as log:
                print(path.stem, i, round(elapsed, 3), sep="\t", file=log)
            print(name, i, round(elapsed, 3), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=SETS)
    parser.add_argument("shots", nargs="*")
    parser.add_argument("--step", type=int, default=5)
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--stills", action="store_true")
    parser.add_argument("--replace", action="store_true")
    WORK.mkdir(exist_ok=True, parents=True)
    args = parser.parse_args()
    shoot(args.stage, args)
