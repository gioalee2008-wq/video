# BENCHMARK — 10 s vertical psychological-horror short

A fully procedural, cloud-rendered capability benchmark for an automated TikTok / YouTube Shorts pipeline.
Every mesh, material, rig, animation curve, camera move and sound in the film is generated from code in
`src/`: no downloaded models, textures, samples or music. No paid APIs or services were used.

| Deliverable | Path |
|---|---|
| Final video (1080×1920, 30 fps, H.264 + AAC, 10.0 s) | `BENCHMARK.mp4` |
| Representative frames | `frames/frame_A_reveal.png`, `frames/frame_B_lowangle.png`, `frames/frame_C_closeup.png` |
| Source | `src/scene.py`, `src/geo.py`, `src/materials.py`, `src/audio.py`, `src/encode.py` |
| QC + verification report | `QC_REPORT.md` |

## Getting the MP4 onto an iPhone (no computer needed)

1. **Claude app:** the MP4 was sent into the conversation as a file. Tap it to play, then use the share sheet → *Save Video*.
2. **GitHub:** open the repository in Safari or the GitHub app, switch to branch `claude/youthful-wright-3gc8rc`,
   open `benchmark/BENCHMARK.mp4` → *View raw* (Safari plays it) → share sheet → *Save to Files* / *Save Video*.
3. **Claude artifact page:** a private page with the player, stills and report (link given in the conversation).

## Story beats (frame-accurate, 30 fps)

| Time | Frames | Shot | Action |
|---|---|---|---|
| 0.0–0.8 s | 1–24 | ECU, 52 mm, f/6 | Boy's closed eye under warm lamp light; snaps open at f9, pupil constricts and darts toward the foot of the bed |
| 0.8–1.7 s | 24–50 | Crane pull-back, 52 → 19 mm | Rapid, motion-blurred boom-up reveals the creature perched on the footboard, backlit by the moonlit window |
| 2.0–2.5 s | 61–76 | Wide | Anticipation dip, then the head snaps toward the boy (overshoot + settle), glowing pinpoint eyes |
| 2.6–3.5 s | 78–106 | Wide | Bedside lamp stutters and dies (bulb, shade glow and light keyed together), creature reduced to silhouette |
| 4.0–5.8 s | 121–175 | Low angle, 18 mm | Creature crawls toward camera with a surging, stop-start gait; limbs placed by procedural 2-bone IK |
| 5.8–7.0 s | 176–210 | Overhead CU | Boy's terrified face (open "o" mouth) → eyes squeezed shut (> <), hands clench and pull the blanket (shape key) |
| 7.0–9.3 s | 211–279 | Profile ECU, rack focus | Trembling face in foreground; creature leans to his ear, jaw opening; at f272 it turns on the viewer, jaw gapes, eyes flare |
| 9.17 s | 276 | — | Impact hit |
| 9.3–10.0 s | 280–300 | Black | Hard cut to black, tinnitus ring |

## Technical stack (chosen after measured tests in this container: 4 vCPU, 15 GB RAM, no GPU)

| Option | Result |
|---|---|
| Blender 5.3.1 **Cycles** (CPU path tracer) via `pip install bpy` | **Chosen.** Physically based GI, soft shadows, SSS, motion blur, DOF, OpenImageDenoise |
| Blender EEVEE on Mesa llvmpipe | Works after `apt install libegl1 libgl1-mesa-dri`, not faster than Cycles here, lower lighting quality |
| Three.js in headless Chromium | WebGL2 only via SwiftShader software emulation; no ray-traced lighting |

Final render settings: 1080×1920 native, 8 path samples + OIDN (albedo/normal), adaptive sampling, Fast GI
approximation, motion blur (0.45 shutter), AgX view transform with *High Contrast* look, 16-bit PNG frames.
Measured ≈ 30–40 s per frame on 4 vCPUs.

## Rebuild from scratch

```bash
python3 -m venv bvenv && ./bvenv/bin/pip install bpy==5.3.1     # Blender as a Python module (Python 3.13)
cd benchmark/src
# quick preview (~5 s/frame): quarter resolution
../../bvenv/bin/python scene.py -- --frames 1-279 --scale 0.25 --samples 6 --out ../render/preview
# final (~35 s/frame on 4 vCPUs); resumable with --skip-existing
../../bvenv/bin/python scene.py -- --frames 1-279 --scale 1.0 --samples 8 --fast-gi --skip-existing --out ../render/frames
python3 audio.py ../render/audio.wav                          # numpy only, ~1 s
python3 encode.py ../render/frames ../render/audio.wav ../BENCHMARK.mp4
```

Useful flags: `--frames 1,40,120-130` (any list/range), `--no-blur`, `--save-blend out.blend` (inspect the scene in Blender).

## How it is built

* `geo.py`: numpy mesh generators (constant-radius rounded boxes, generalised tubes with per-ring elliptical
  radii, lathes, superellipsoids, parametric grids) plus orientation and easing helpers.
* `materials.py`: procedural Cycles shaders: wood grain, plank floor, wallpaper, plaid blanket, fabric, skin with
  subsurface, iris with radial fibres, wet creature skin, camera-only volumetric light shafts, lampshade.
* `scene.py`:
  * **Room:** walls with real window/door openings, sash window, swaying curtains (wave modifier), bare-tree silhouette
    outside casting branch shadows, moon, sky, ajar door to a black hallway, shelf with toys and a teddy.
  * **Bed:** posts, slatted headboard, mattress, a pillow with a head dent, and a draped quilted blanket solved from a
    body height-field, with hanging folds, a sheet fold-over and two animated shape keys (grip pull, breathing).
  * **Nightstand:** lamp with a translucent shade, and a digital clock showing a 7-segment **3:33**.
  * **Boy:** blocky Roblox-*inspired* (original design). Rounded-box head, messy chunked hair and fringe, hood with
    drawstrings, real eyeballs (sclera, iris, pupil, rotating lids with lashes and a lash-line shader), brows, mouth with
    teeth, articulated hands with two-joint fingers. Expression rig: eye opening with overshoot, saccades, pupil
    dilation, fear brows, open/grimace mouth, a stylised "> <" squeeze, head tremble.
  * **Creature:** procedural FK/IK rig. Every limb segment is re-placed per frame. 2-bone IK for arms and legs
    with pole vectors, finger and toe curl chains with twitch noise, a stepping planner (lift arcs, plant on the
    blanket/footboard surface), ribcage with ribs and vertebral ridge, gaunt skull with deep sockets, pinpoint
    emissive eyes, needle teeth, and a hinged jaw.
  * **Lighting:** moon sun-lamp through the window, a window fill, the flickering practical lamp with a matched
    key spot, a red clock glow, and per-shot kicker and rim cheats.
  * **Cameras:** four cameras with look-at rigs, procedural handheld shake, rack focus and keyed DOF.
* `audio.py`: synthesized sound design in numpy (FFT filters, swept band-pass, synthetic reverb IR): a drone, a
  heartbeat accelerating from 66 to 165 bpm with phone-audible harmonics, a gasp, a whoosh into a sub-boom reveal, a
  bone crack, mains buzz gated by the *same* flicker table as the lamp, a bulb pop, mattress thuds and stick-slip
  wood creaks on every IK foot plant, a blanket rustle, trembling breaths, the creature's exhale panned to its side,
  a riser, a pre-impact duck and the impact. Two-pass EBU R128 normalisation to −14 LUFS.
