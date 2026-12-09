# V2 quality-control report: "IN THIS TOWN…" Ep.01 "Midnight"

**Scope:** look development, the motion preview and measurements, up to the approval gate. **The full 10 s production render has not been made** and waits for your approval (see `PERFORMANCE.md` §3 for the options).

Every claim below is either measured, with the file or log named, or marked as a projection, a judgement or NOT TESTED.

## 1. Deliverables

| # | deliverable | status | evidence / file |
|---|---|---|---|
| 1 | Performance comparison | **PASS** (measured) | `out/PERFORMANCE.md`, `bench/out/*/result.json`, render logs |
| 2 | Boy turnaround | **PASS** | `out/sheets/boy_turnaround.png` (front, ¾, side, back) |
| 3 | Facial expression sheet | **PASS** | `out/sheets/boy_expressions.png`: 12 states (neutral, curious, confused, surprise, fear, terror, squeeze, blink, visemes A/O/E/M) |
| 4 | Creature turnaround | **PASS** (design caveat in §3) | `out/sheets/creature_turnaround.png`, `out/sheets/creature_expressions.png` |
| 5 | Six V2 stills | **PASS** | `out/stills/*.jpg`: native 1080×1920 Cycles renders (8 spp, OIDN high), and `contact_sheet.jpg` |
| 6 | V1 vs V2 side-by-side | **PASS** | `out/compare/V1_vs_V2.jpg` (both rendered at 540×960) |
| 7 | 3–5 s motion test | **PASS** | `out/ep01_motion_test.mp4`: 4.8 s (f119–262), rendered at 540×960, upscaled to 1080×1920 |
| 8 | 10 s animatic | **PASS** | `out/ep01_animatic.mp4` (captions) and `out/ep01_animatic_clean.mp4`, rendered at 270×480, upscaled |
| 9 | Source code | **PASS** | `v2/pipeline`, `v2/tools`, `v2/episodes`, `v2/bench`, documented in `v2/README.md` |
| 10 | QC report | **PASS** | this file, plus `out/LUMA.md` |
| 11 | 60 s episode cost estimate | **PASS (projection)** | `PERFORMANCE.md` §3: ≈ 75 min at 432×768, ≈ 2.3 h at 540×960 + blur, ≈ 31 min as an animatic |
| 12 | Verified iPhone preview delivery | **PASS (download verified)**; playback on a real iPhone **NOT TESTED** | The raw GitHub URLs returned HTTP 200 and the downloaded bytes are identical to the files here (`cmp`). The files are H.264 High@4.2, yuv420p, AAC-LC 48 kHz, `+faststart` (iPhone-compatible profile), and were also sent as attachments. I can't hold an iPhone, so actual playback is unverified. |

**Also asked for in the brief:**

| item | status |
|---|---|
| Voice lines (narrator + "Sweetheart… open your eyes.") | **NOT DONE**: no free TTS is installed here and paid TTS is excluded. Script, timings and CapCut steps are in `out/VOICEOVER_CAPCUT.md`; the burned captions carry the lines with the sound off. |
| Music-free procedural SFX | **PASS**: `tools/audio_episode.py`. Clock, gasp, fabric, door creak, finger taps, footsteps, lamp buzz, heartbeat (72 → 150 bpm), breaths and held breath, finger landing, riser, lunge hiss and impact, ring-out over black. Integrated loudness −14 LUFS after encode. |
| TikTok/Shorts safe zones | **PASS** for captions (68–77 % of height, horizontally centred, nudged left of the right-hand button column). The grey "ANIMATIC / MOTION TEST" label sits in the top 10 % on purpose: it is preview-only and absent from a final encode. |
| Readable without sound | **PASS (judgement)**: captions carry both lines; every beat is visual (clock 12:00, squeeze, door, approach, fists, fingers landing, whisper, eye opening, lunge). |
| Clipping check | **PARTIAL**: visual spot checks of key frames from the shot cameras and a side debug camera. No automated collision test (**NOT TESTED**). Known fix made: the boy's hands had been floating inside the hood area because of a tremble-scale bug. |
| Independent reviewer / subagent | **NOT DONE**: skipped to protect your Claude Pro usage. Review was done with objective metrics (luma, PSNR, timings) plus my own frame-by-frame inspection, which is not independent. |

## 2. Objective measurements

**Phone readability** (`out/LUMA.md`; every 3rd frame, 360 px wide, pass rules in the file):

| | mean Y' | p95 Y' | crushed (<8) | frames passing |
|---|---|---|---|---|
| V1 | 32.4 | 121.0 | 39.1 % | **13 %** |
| V2 | 54.7 | 150.2 | 14.9 % | **81 %** |

The V2 failures are mostly by design:
- **clock:** the red digits have low luma (red contributes only 21 % to Y').
- **door, before it opens (f79–91):** a dark establishing beat.
- **eye ECU:** a close-up of skin is brighter than the "night" ceiling.

**Approach (f133–151):** p95 is just under the threshold (≈ 105–109), i.e. borderline. An exposure lift fixed most of the door and approach frames. Before it, only 66 % passed.

**Upscale quality:** 540×960 → 1080×1920 = 33.4 dB PSNR against native; 432×768 = 32.0–32.4 dB; 270×480 = 29 dB.

**Sync:** sound events come from the same frame numbers as the animation (`SOUND` in the episode file, shifted by one frame to display time). Checked by listening-free inspection of the timeline only. **A human listening check is NOT TESTED.**

## 3. Scores (1–10, honest judgement with evidence)

| area | score | evidence / why not higher |
|---|---|---|
| Story clarity and pacing | **7** | All 9 beats land in order inside 10 s, with a clear rule, threat, temptation and twist. The door shot shows the creature small in frame. The clock shot is a plain insert. The hook can read as "something on the bed" before the head snap. |
| Boy design and expression | **7** | Messy brown hair, dark green hoodie and brown eyes are on-model in every shot. The expression sheet reads clearly, and the squeeze, terror and temptation faces read at phone size. The face is decal-based, so there are no cheek or skin folds. In the episode he spends most shots with his eyes shut, so the full range isn't shown. |
| Creature design | **5** | The tall gaunt silhouette, long fingers and controlled pale glowing eyes are strong in the doorway and the approach. The head is still close to the generic "grey alien" archetype. The body is smooth and tubular with little anatomy visible at distance. The warm lamp makes the skin read brownish in the approach. |
| Animation | **6** | Breathing (body and blanket), hand and finger tremble, a blanket pull with shape keys, three head snaps, deliberate planted footsteps, the finger landing with a held breath, jaw speech during the whisper, and the lunge whip. Against that: the creature's walk is stiff (no hip sway or weight shift beyond the feet), there is no cloth simulation, and the whisper mouth is a simple jaw flap. |
| Lighting and readability | **7** | Measured 81 % vs 13 % of frames passing; cool moon, warm practical, fill and creature rim are all used per shot. However, V1's volumetric window beams and stark top-down silhouette (V1 f60) are more striking than anything in V2. |
| Camera and composition | **6** | Purposeful shot sizes: ECU, insert, low angle, over-shoulder and whip pan. The whisper two-shot and the low-angle approach work best. The hook and door framings are functional rather than memorable. |
| Sound | **6** | Fully synchronized, dynamic, with silence before the hit and a −14 LUFS master. The sounds are recognisably synthetic (no recorded foley), and there is no voice yet. |
| Image quality (render) | **6** at 540×960 upscaled, **7** native | Clean denoise and soft motion blur. The upscale is slightly soft on hair and lashes. The native stills are crisp. |
| Pipeline and reusability | **8** | Modular rigs, data-driven episode files, a resumable renderer, measured presets, a one-command sound track and encode, debug cameras and luma QA. A new episode still needs hand-authored shot functions; there is no shot GUI. |
| **Overall vs competitive Shorts** | **5.5** | It reads as a coherent, readable original micro-horror short with a strong final beat. It is not yet at the polish of top artist-made Roblox-style horror channels: creature design, walk animation and real voice acting are the biggest gaps. |

## 4. V1 → V2 (summary of `compare/V1_vs_V2.jpg`)

**Better in V2:**
- character appeal and consistency (redesigned boy, readable expressions);
- story structure (9 beats vs V1's 5) and captions;
- phone readability (measured);
- a creature that walks and acts rather than poses;
- the whisper and fists beats V1 didn't have;
- reusable episode tooling.

**Better in V1:**
- the volumetric light beams and the overhead silhouette reveal;
- a creepier, bonier spine-and-rib creature silhouette in the low angle.

**V1 assets:** untouched. `benchmark/` is unchanged; V2 copied the V1 synth functions instead of editing them.

## 5. Recommended next steps (before or with the approved render)

1. Approve a final preset. My recommendation is `motion40` (≈ 13.5 min, within the 20-min budget), or `motion` for maximum quality (≈ 23.5 min).
2. Optional polish passes before rendering, about 10–20 min of my work each:
   - creature head redesign away from the alien archetype;
   - hip sway and weight shift in the walk;
   - a cooler rim on the creature in the approach;
   - a volumetric beam from the hall door.
3. Add the voices in CapCut following `VOICEOVER_CAPCUT.md`.
