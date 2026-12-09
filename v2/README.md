# V2: "IN THIS TOWN…" episode pipeline

This is a procedural pipeline for short vertical horror episodes (1080×1920, 30 fps, H.264 + AAC). It runs entirely in the cloud on free, open-source tools (the Blender 5 Python module, ffmpeg, numpy and Pillow). It uses no paid APIs, assets or render services.

V1 (`benchmark/`) is frozen and nothing here writes into it. The V2 SFX library copies V1's synth functions instead of editing them.

## Layout

| path | what |
|---|---|
| `pipeline/rig.py` | Armature pose solver: armature-space targets → keyed bone bases, two-bone IK, analytic skin weights |
| `pipeline/face.py` | Decal face rig: eye/brow/mouth shape keys, a shader-driven iris and pupil, and expression presets (neutral … terror, squeeze, blink, visemes A/O/E/M) with `blend` / `mix` |
| `pipeline/boy.py` | The boy: rig, hoodie, hair, hands with finger joints, plus `pose(b, controls)` |
| `pipeline/creature.py` | "The Counter": skin-modifier body, split skull and jaw, glowing eyes, plus `pose(c, controls)` |
| `pipeline/env_bedroom.py` | Bedroom set: bed and blanket (deformable), 7-segment clock, lamp, window, curtains, door and hall, belongings |
| `pipeline/lighting.py` | Night lighting preset (moon, window fill, hall, lamp, character fill, rim, kicker) and the compositor (mist + bloom) |
| `pipeline/anim.py` | `Track` keyframe curves (`io`, `snap`, `creep`, `back`, …), noise, tremble, breathing, smoothstep |
| `pipeline/episode.py` | `Production(ep)`: builds the set, evaluates an episode file frame by frame, bakes keys with cut guards |
| `pipeline/render.py` | Quality presets and a resumable frame renderer (atomic writes, skips valid PNGs, jsonl timing log) |
| `pipeline/sfx.py` | Procedural sound library: heartbeat, breaths, creaks, clock, floor steps, buzz, impact, … |
| `episodes/ep01_midnight.py` | Episode 01 data: shots, camera/character/world functions, dialogue windows, sound events |
| `tools/render_episode.py` | Renders an episode (`--quality preview/motion/final/native`, `--frames 1-120`, `--debug-cam`) |
| `tools/audio_episode.py` | Builds the music-free sound track from `SOUND` / `DIALOGUE` |
| `tools/encode_episode.py` | Upscales to 1080×1920, burns safe-zone captions, loudness-normalises and encodes the phone MP4 |
| `tools/lookdev.py` | Turnarounds and expression sheets |
| `tools/luma_report.py` | Phone-readability luminance check (V1 vs V2) |
| `bench/` | Phase A render benchmark harness and results |

## Episode format

An episode is a single Python module in `episodes/`:

```python
META = dict(title=..., frames=300, last_render_frame=296, fps=30, post=dict(bloom=0.35))
DIALOGUE = [dict(t0=1.05, t1=3.20, who='NARRATOR', line='In this town... never open your eyes at midnight.'), ...]
SHOTS = [dict(name='hook', f0=1, f1=30, cam=fn, boy=fn, creature=fn, world=fn, exposure=0.4), ...]
SOUND = dict(clock_flip=..., footsteps=[...], lunge=..., cut=...)   # seconds
```

Each shot function takes `(f, P)` (frame, Production) and returns plain dicts:

- `cam` → `dict(pos, target, lens, fstop, focus, roll)`
- `boy` → `boy.pose` controls: `face` (an expression dict), head/neck angles, `arm_L/R` IK targets, `grip_L/R`, tremble, breath …
- `creature` → `creature.pose` controls in **world** space: `loc`, `yaw`, `hunch`, `lean`, `neck_pitch`, `head_look`, `arm_L/R`, `leg_L/R`, `jaw`, `glow` … Leave the function out to hide the creature.
- `world` → `door` angle, `clock` text, `lamp` level, `blanket_pull`, per-light overrides

To make a new episode, copy `ep01_midnight.py`, change the shot table and functions, and run:

```bash
PY=<python with the bpy module>
$PY tools/render_episode.py -- --episode ep02_x --quality preview --out render/ep02_preview   # ~1 s/frame
$PY tools/audio_episode.py  -- --episode ep02_x --out render/ep02_sfx.wav
python3 tools/encode_episode.py --episode ep02_x --frames render/ep02_preview --audio render/ep02_sfx.wav \
        --out out/ep02_preview.mp4 --captions --label "PREVIEW"
```

Renders are resumable: rerun the same command after an interruption and it skips every finished frame.

## Quality presets (`pipeline/render.py`)

| preset | render size | spp | motion blur | denoise | use |
|---|---|---|---|---|---|
| preview | 270×480 | 4 | no | OIDN fast | animatics, staging |
| motion | 540×960 | 4 | yes | OIDN fast | motion tests, recommended final for Shorts (2× lanczos upscale at encode) |
| motion_nb | 540×960 | 4 | no | OIDN fast | cheaper final (≈ 17.5 min / 10 s) |
| motion40 | 432×768 | 4 | yes | OIDN fast | cheapest final (≈ 13.5 min / 10 s) |
| final | 540×960 | 6 | yes | OIDN high | slower final |
| native | 1080×1920 | 8 | yes | OIDN high | true 1080p (about 4× the cost of `motion`) |

See `out/PERFORMANCE.md` for measured costs and `out/QC_REPORT.md` for the quality review.
