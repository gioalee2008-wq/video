# MIDNIGHT takeover and recovery

## Decision

**BLOCKED — approved editable production checkpoints, final V3/Take 2 audio, and the authoritative 16-cue timing map must be transferred from the original environment.** Episode integration has not started.

The user's detailed handoff and latest checkpoint remain the creative authority. Approvals in that handoff are user-reported; this audit does not independently verify the missing assets or their prior QA. This Cloud environment is the newly prepared toolchain environment, not the original production workspace.

## Repository and checkpoint

- Repository: https://github.com/gioalee2008-wq/video
- Connected GitHub plugin successfully inspected the repository and reported pull/push permission.
- Latest relevant production commit: `a1173d18c2dbd9930d7538d920e38da66a5b4cca` — “Deliver fully rendered 60-second Midnight with approved captions and audio”.
- Safe continuation branch: `codex/midnight-takeover-recovery`, created locally from that commit. No existing branch was overwritten, deleted, or force-pushed.
- Local checkout: `/workspace/production/midnight`.

All three remote branches, all 13 reachable commits and all 98 unique historical file paths were inventoried. There are no tags, releases, pull requests, PR head refs, or Actions artifacts available as alternative checkpoints. No `.blend`, `.sculta`, `.glb`, `.gltf`, `.fbx`, `.obj`, or `.stl` exists anywhere in the reachable Git history. This cannot establish what exists on an inaccessible original machine or in deleted/unreachable history.

| Remote branch | Tip | Tracked files | Result |
| --- | --- | ---: | --- |
| `claude/youthful-wright-3gc8rc` (default) | `44c68fa2d92a0d23dea9a5fe639bf2a99838a165` | 71 | Older V2 look development and motion tests |
| `codex/lean-workflow` | `e449b8b1d4b9117cdbfc432661d61763eb050721` | 76 | Lean instructions and RTK wrapper |
| `codex/midnight-episode` | `a1173d18c2dbd9930d7538d920e38da66a5b4cca` | 98 | Older complete episode, source and exports |

Relevant earlier episode commits are `ee14528` (60-second animatic), `2a3e912` (opening/reveal restaging), and `cd3641f` (540×960 rendering checkpoint). None introduces the approved newer Sculta or ElevenLabs production assets.

## Required approved asset inventory

MISSING means absent from accessible sources, not proven lost. UNTESTED means inspection cannot be completed. No missing original filename is invented below.

| Required asset | Classification | Checkpoint / evidence |
| --- | --- | --- |
| Approved Sculta boy geometry | MISSING | No Sculta source or mesh; rig checkpoint inaccessible |
| Rigged Sculta boy / Character Acting System V2 | MISSING | `midnight-sculta-rig`; HTTP 401; old `v2/pipeline/boy.py`, `rig.py`, `face.py` are not substitutes |
| Corrected approved blanket grip animation | MISSING | `midnight-blanket-grip`; HTTP 401; historical V2 wrist-fix commit is not the newer approved Sculta grip |
| Approved Sculta monster geometry | MISSING | `midnight-monster-study`; HTTP 401; reported 696,524-triangle master not located |
| Approved monster rig and motion controls | MISSING | `midnight-visitor-motion`; HTTP 401 |
| Reconstructed Sculta village | MISSING | `midnight-village-study`; HTTP 401; approved reported 5,814 placements not located |
| Cinematic exterior entrance | MISSING | `midnight-monster-entrance`; HTTP 401; required interval 6.000–12.067 seconds |
| Reconstructed bedroom approach | MISSING | `midnight-bedroom-approach`; HTTP 401; required interval 23.233–25.067, cut at 24.200 seconds |
| Approved V3 human dialogue | MISSING | No isolated recordings or updated mix; old Kokoro voices are different |
| Approved Take 2 creature recordings / integrated dialogue | MISSING | `MIDNIGHT_Updated_Dialogue.zip` returned HTTP 401; response was an authorization page, not a valid audio archive |
| Authoritative updated 16-cue timing map and subtitles | MISSING | Only old 31-cue SRT and 17-line Kokoro source map found |
| Approved masters' textures, linked libraries, caches and action dependencies | UNTESTED | No approved scene can be opened to inspect them |
| Completion of latest approved episode integration | UNTESTED | User confirms next milestone is integration; no newer integration checkpoint found |

Each of the eight provided private checkpoint URLs was attempted once in this audit, returning HTTP 401. `recovery/private-checkpoints.json` records exact URLs and responses. No attempt was made to bypass authorization or repeatedly download them.

## Recovered historical production files

| Item | Classification | Actual verification |
| --- | --- | --- |
| `midnight/` episode source; `v2/pipeline/`, `v2/episodes/` | VERIFIED | Present; `night` and `locations` import with bpy 5.3.1. This verifies module availability, not scene production quality. |
| `midnight/shoot.py`, `final.sh`, `edit.py` | VERIFIED | Source inspected. Final script requires BLENDER_PY and POST_PY; no production render was started. |
| `midnight/out/midnight-final.mp4` | VERIFIED | ffprobe: 60.000 s, H.264 1080×1920, 1,800 encoded frames at 30 fps; AAC stereo 48 kHz. First three video frames decoded without error. Source documents native 540×960 upscaled output; native 1080p and continuous motion quality are not claimed. |
| `midnight/out/midnight.mp4`, `midnight-270p.mp4` | VERIFIED | Historical preview files present; metadata measured for the former. Not a new integration. |
| `midnight/out/sfx.m4a` | VERIFIED | 60.000 s AAC stereo 48 kHz; first second decoded. No subjective listening or full-track validation performed. |
| `midnight/out/midnight.srt` | VERIFIED | 31 ordered cues, no overlaps, last cue ends 59.720 s. Wrong timing authority for current production. |
| `midnight/out/script.md`, QC and V2 reports | VERIFIED | Historical reports inspected; their quality claims are not automatically accepted as new tests. |
| Current approved production `.blend` open/dependency check | UNTESTED | No production `.blend` present; diagnostic scene passes separately below. |

Hashes and metadata are in `recovery/media-inventory.json`. No visual/audio creative approval or physical iPhone playback is claimed by this recovery audit.

## Local toolchain

These tools were verified on this environment; no cross-account installation transfer is assumed.

| Tool | Version / location | Verification |
| --- | --- | --- |
| Sculta | 0.4.7, `/workspace/.tools/sculta/sculta` | Native version execution; isolated strict diagnostic generation, watertightness, zero nonmanifold edges, GLB export and PNG rendering passed. |
| Blender/bpy | 5.3.1, `/workspace/.tools/bpy531` | Diagnostic GLB import, dimensions/material/geometry, armature and weighted deformation, keyframes, CPU Cycles PNG, save/reopen passed. |
| Blender fallback | 4.3.2, `/usr/bin/blender` | Version executed; prior toolchain compatibility test retained. Not replaced. |
| Blender Agent Skills | 2.0.0, `/workspace/production/.agents/skills/blender-*` | Installed metadata read; official env_report executed and returned ok with 5.3.1. Specialist production actions remain untested on missing assets. |
| Ponytail | v5.4.0, `/workspace/production/.agents/skills/ponytail` | Official tagged prompt read and applied; prompt skill has no executable activation test. |
| RTK OSS | 1.3.0, `/workspace/.tools/rtk/rtk` | Version and actual condensed command execution passed; existing repo wrapper inspected and supplied the same verified binary locally. Original archive hash rechecked against retained official checksum. |
| LEAN MODE | project instructions | Focused recovery applied; no modeling benchmark, new dialogue or approved-asset reconstruction. |

Retained official release archive SHA-256 values:

- RTK OSS: `e24a74d05cc66fe7e4eaa31421198314bbb68ad434570141808c58ee2bf4035a`.
- Sculta: `6372c368ff2fd2c5525d400ef1746ea8765617c0c0f701809933027d6d107f29`.

Activate with `source /workspace/.tools/activate.sh`. `run-bpy SCRIPT.py [args]` runs the bpy runtime with its bundled Python modules; it is not a native Blender CLI. The skills' `run_in_blender.py` still selects the system fallback unless pointed to a real compatible Blender executable. Automatic RTK hook interception in the current host is unverified; manual execution works and raw commands / `rtk bypass` retain full diagnostics. No GPU render test performed.

## Compatibility and dependencies

The historical renderer reads `v2/render/midnight/voices.wav` for facial controls; that file is absent. It expects mono 48 kHz float WAV and uses a simplistic envelope parser. Compatibility with approved transferred audio must be checked before use; do not regenerate it with the old voice script.

Also absent: `v2/render/midnight/mix.wav`, source/final PNG sequences, and the generated memorial texture `v2/render/midnight/portrait.png`. The latter is produced by the old scene builder; its absence is not evidence that the approved newer memorial texture can be recreated without checking the original checkpoint. No approved packed textures or linked asset libraries are available for inspection.

Old Kokoro model dependencies `v2/render/kokoro-v1.0.int8.onnx` and `v2/render/voices-v1.0.bin`, plus Kokoro/ONNX packages, are absent. They are intentionally not installed: approved dialogue must be transferred, not regenerated. The approved 16-cue map must replace reliance on the old 17-line/31-caption timing before integration.

A separate post runtime was installed from official PyPI at `/workspace/.tools/midnight-post`; the historical `edit` and `sound` modules import successfully. Exact pins: OpenCV headless 5.1.0.95, NumPy 2.5.5, SoundFile 0.14.0 and Pillow 13.0.0, with transitive dependencies in `recovery/post-requirements.txt`. Results are in `recovery/post-runtime.txt`. No synthesis, encoding or production render was executed. Use its Python as POST_PY only after approved inputs are recovered. No approved media is modified by these checks.

## Required manual transfer

Transfer the existing original checkpoint, preserving its filenames and relative paths:

1. Approved boy Sculta source/export and rigged Blender master, Character Acting System V2, facial/hand controls and corrected blanket-grip actions.
2. Approved monster Sculta source/export, rigged master, hair controls and approved motion actions.
3. Approved village source/master and dependent materials/assets; exterior entrance and bedroom approach scene/action/camera checkpoints.
4. **`MIDNIGHT_Updated_Dialogue.zip`**, plus any separate approved V3 recordings, Take 2 recordings, authoritative 16-cue map, updated subtitles and dialogue stems not included in it. Preserve Adam backups in the original archive.
5. Associated scripts, textures, linked libraries, required caches, approval references and latest integration report/preview, if any.

The internal filenames for items 1–3 and 5 are **unknown**: they are not in Git and the private checkpoint pages reject access. Exact filenames cannot truthfully be recovered here. Have the original Codex export a relative-path file manifest with SHA-256 hashes alongside the actual checkpoint files. This avoids guessing names or asking the user to locate each file manually. An existing complete recovery archive is preferable to preview-only videos.

## Storage and safe continuation

The original branches and all existing production media remain unchanged. This recovery branch records only the report and small evidence files. Diagnostic renders and scene files stay outside the repository; temporary render caches, credentials and API keys are not staged.

Git LFS 3.6.1 is available, but there are no tracked LFS assets or `.gitattributes`. Broad `.blend` ignores and `v2/render/` ignores explain why editable work/intermediates can be absent; ignored approved masters must be explicitly preserved on transfer. Do not blindly add render caches. LFS server/quota availability is unverified, so no LFS upload or quota-consuming migration is attempted. Missing approved files have not acquired durable storage through this audit. Before readiness, obtain durable copies with dependency manifest/hashes and verify their storage/download path without authorizing charges.

## Production stage and readiness

User-confirmed stage: approved TAKE 2 creature voice was integrated into the complete 60-second dialogue timeline in the original environment. Full episode integration is next; its completion is not confirmed. The accessible repository is an older production stage and must not replace approved designs/voices.

After recovery, open approved scenes, inspect external dependencies/actions, verify audio and authoritative timing, then assess integration readiness. After a full integrated review, interview the user about remaining visual/audio problems before final rendering.

Additional spending: **$0**. ElevenLabs credits consumed: **0**. No episode integration started.

**BLOCKED — transfer the approved editable character/environment/scene checkpoints and dependencies, final V3/Take 2 dialogue with the authoritative 16-cue timing map/subtitles, then verify opening/dependencies and durable storage.**
