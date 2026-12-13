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
    folder = WORK / "final" if options.final else WORK
    folder.mkdir(exist_ok=True)
    if options.final:
        from pipeline import render

        # Poses are evaluated directly, without a baked subframe animation.
        render.setup(scene, "motion_nb")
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
        elif options.final:
            indices = range(length)
        elif options.proof:
            indices = sorted({0, indices[len(indices) // 2], indices[-1]})
        for i in indices:
            path = folder / f"{name}-{i:03}.png"
            if options.stills:
                path = WORK / f"still-{name}.png"
            if path.exists() and not options.replace:
                continue
            start = time.perf_counter()
            evaluate(production, name, i / (length - 1), (START[name] + i) / 30)
            if options.final and name == "blackout":
                # Keep the hard cut at the approved midpoint between poses 40 and 50.
                production.glow.inputs["Strength"].default_value = 4.5 if i < 45 else 0.012
            temp = path.with_suffix(".partial.png")
            scene.render.filepath = str(temp)
            bpy.ops.render.render(write_still=True)
            temp.replace(path)
            elapsed = time.perf_counter() - start
            with (folder / "timings.tsv").open("a") as log:
                print(path.stem, i, round(elapsed, 3), sep="\t", file=log)
            print(name, i, round(elapsed, 3), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=SETS)
    parser.add_argument("shots", nargs="*")
    parser.add_argument("--step", type=int, default=5)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--final", action="store_true")
    mode.add_argument("--proof", action="store_true")
    mode.add_argument("--stills", action="store_true")
    parser.add_argument("--replace", action="store_true")
    WORK.mkdir(exist_ok=True, parents=True)
    args = parser.parse_args()
    shoot(args.stage, args)
