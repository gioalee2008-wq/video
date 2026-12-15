# MIDNIGHT takeover and recovery

**READY FOR EPISODE INTEGRATION.** All required approved production assets are now available in the recovered workspace. Readiness means asset recovery and targeted structural/dependency verification passed; full-episode integration and final creative QC have not been performed.

## Repository and current stage

Repository: https://github.com/gioalee2008-wq/video. Active recovery branch: `codex/midnight-takeover-recovery`, originally checkpointed at `ac6667c4774a07a9745489f6d0709d27cd372af5`. Latest historical episode commit: `a1173d18c2dbd9930d7538d920e38da66a5b4cca`. No original branch or production file has been overwritten, deleted or force-pushed.

The connected GitHub plugin confirmed repository access. Initial recovery inspected all three original branches, all 13 reachable commits, releases, pull requests and Actions artifacts. The old episode branch had 98 historical file paths, no editable model/Blender files and no newer approved dialogue. The default branch `claude/youthful-wright-3gc8rc` (`44c68fa`) and `codex/lean-workflow` (`e449b8b`) contain earlier work. There were no alternative release/PR/Actions checkpoints. Original evidence is in `recovery/history-inventory.json` and `private-checkpoints.json`. All eight private review endpoints returned HTTP 401; they were not retried for this transfer.

User-confirmed latest completed stage: approved Take 2 creature dialogue integrated into the 60-second dialogue timeline. The transfers now provide that dialogue, approved editable masters and both integrated scene checkpoints. Complete episode integration remains the next milestone, not a confirmed completed task. The current Cloud environment remains distinct from the original production environment.

## Received originals and preservation

Seven user-uploaded originals were copied byte-for-byte into `/workspace/production/recovered-assets`. All original hashes were verified after copying and after inspection. ZIP CRC integrity and extraction path safety checks passed; originals were not edited. Extracted source/audio retain original archive-relative filenames. SHA-256 values, byte sizes and exact archive contents are in `recovery/received-assets/TRANSFER_MANIFEST.json`.

A verified, downloadable backup containing all seven originals plus that manifest is `/workspace/production/MIDNIGHT_Recovered_Checkpoint.zip` (50,652,470 bytes). SHA-256: `7a1f65e26ac80700c27f44c913eacd278d14faed623c027118c7997ef1e7c3b4`.

The raw assets/audio remain in this workspace and the supplied attachments; they have not been published to the public GitHub repository. The Git recovery checkpoint stores inspection code and evidence. Download the backup to user-controlled storage for a portable copy; indefinite Cloud workspace retention is not assumed. Git LFS 3.6.1 is installed, but quota/server availability and a no-cost remote binary storage destination remain unverified. No render cache or credentials were committed.

## Required approved asset inventory

VERIFIED means the stated checks passed, not blanket certification of creative quality or all possible poses. MISSING means absent from accessible transferred files, not proven lost. UNTESTED identifies work that remains to establish usability.

| Required asset | Status | Exact recovered file and evidence |
| --- | --- | --- |
| Approved Sculta boy geometry and rig | VERIFIED | `Sculta_Boy_Rigged.blend` opens in bpy 5.3.1. Embedded mesh geometry, 20-bone `boy_rig`, two 11-bone hand rigs, 78 drivers, lid/mouth/brow shape keys. No missing file dependencies detected. Original Sculta boy source/export is not supplied, but the editable rigged geometry is present. |
| Character Acting System V2 / facial controls | VERIFIED | Facial/hand controls present in boy file; grip file contains `Acting V2 • FaceAction`, facial drivers and shape keys. This is structural verification, not a completed dialogue lip-sync test. |
| Corrected blanket grip animation | VERIFIED | `MIDNIGHT_Blanket_Grip.blend` opens; frames 1–72 at 24 FPS, boy/body/hand actions and 76 blanket shape keys. Sampled evaluated pose/mesh positions change. Native 180×320 frame-36 recovery render passed and was visually inspected. No full collision/contact regression was performed; the historical zero-intersection claim is not reasserted. |
| Approved monster source and editable geometry | VERIFIED | `Monster_Source.zip`: `monster.sculta`, `Monster.glb`, `studio.py`, `render.py`, `verify.py`, QA documents and README. GLB imports as 78 mesh objects with materials and no missing external images. Final refined model exists in the rig files; the GLB is the pre-refinement multipart source. |
| Approved monster rig | VERIFIED | `MIDNIGHT_Visitor_Rig.blend` opens; 57-bone `Visitor Rig`, editable geometry and hair. No missing file dependencies. No actions in this base rig file, as expected for a rig master. |
| Monster motion controls and action | VERIFIED | `MIDNIGHT_Visitor_Motion.blend` opens; frames 1–172 at 20 FPS; visitor action has 9,269 keyframes, sampled bones and evaluated geometry change, hair has 155 curve splines. Native 180×320 frame-86 recovery render passed and was visually inspected. Extreme poses/hair collisions/continuous playback not comprehensively tested. |
| Village source kit and placement snapshot | VERIFIED | `Village_Source.zip`: `Village.glb` imports as 47 meshes, 9 materials, no missing external images. `village.sculta`, `Village_Assembly.sculta`, `build.py`, `assembly.py`, `finish.py`, `sky.py`, `render.py`, `Night.png` and README present. Python source parses. Source has not been rebuilt; the finished dressed scene is now available inside the verified entrance file. |
| Final dressed approved village environment | VERIFIED | Embedded in `MIDNIGHT_Entrance.blend`: 6,874 scene objects, including 6,796 meshes, 42 curves, village collections, 32 lights and three cameras. `Night.png` is packed and readable at 2592×1728. A separate `MIDNIGHT_Village.blend` is not required for integration because the editable dressed village is present in the entrance checkpoint. No village rebuild performed. |
| Approved cinematic exterior entrance | VERIFIED | `MIDNIGHT_Entrance.blend`, exactly reassembled and manifest verified. Opens in bpy 5.3.1; frames 1–182 at 30 FPS, episode start property 6.0 seconds, active street-level wide camera, 57-bone Visitor rig and action. Timeline markers identify first step, settle, left/right cracks and holds. Three-frame evaluated pose samples change; no render or collision re-test performed. |
| Approved reconstructed bedroom approach | VERIFIED | `MIDNIGHT_Bedroom_Approach.blend`, exactly reassembled and manifest verified. Opens in bpy 5.3.1; 377 objects, frames 1–55 at 30 FPS, episode-in property 697, boy/hand/Visitor rigs and action data. Camera-bound markers: frame 1 footfall / floor-height camera; frame 30 bedside contact / bedside camera. Three-frame evaluation passes. Contact and shot appearance approvals remain user provenance; no new render/collision test performed. |
| Approved V3 human dialogue | VERIFIED | `MIDNIGHT_Updated_Dialogue.zip` contains all 16 role clips, including George/T/Sarah/Brian labels in CSV. All clip durations and timing placements match the 60-second mix exactly. Voice identity is established by user provenance and CSV, not independent listening. |
| Approved Take 2 creature dialogue | VERIFIED | `clips/06-creature.wav`, `07-creature.wav`, `16-creature.wav`; timing CSV labels Take 2, with final cue speed 1.17 and 58.440–59.470 s. Clips are sample-identical to their mix slots. Pitch preservation/voice identity not independently auditioned. Adam backups are not included; preserve them in the original environment. |
| Authoritative timing and subtitles | VERIFIED | `Dialogue_Timing.csv`: 16 cues, all clips present. `Dialogue.srt`: 16 cues matching text and starts, with intentional 100 ms end holds beyond CSV clip ends. No timing changes made. |
| Approved scenes' file dependencies | VERIFIED | Both new scenes open with scripts disabled; no missing libraries/linked objects, no unresolved active constraint targets, no invalid drivers at three evaluated frames. Entrance sky is packed; bedroom scene has no external file paths. Continuous motion, full collision checks and episode continuity remain integration QA. |
| Complete 60-second approved visual integration | UNTESTED | No such updated checkpoint or preview supplied. |

## Actual Blender and audio checks

Four supplied `.blend` files opened with automatic script execution disabled. No missing file-image, sound, library, font, cache or movie-clip paths were detected by the audit. No embedded text scripts were present. This does not validate every custom driver expression or physics cache under all poses. Scene/object/action/driver/shape-key inventories and three-frame evaluated samples are in `recovery/received-assets/`.

The boy and base visitor rig are static masters; they contain no actions. This is distinct from the animated grip and visitor-motion files. The grip scene also contains an older `creature_rig` (56 bones); use the approved visitor master when integrating rather than assuming every object in a test scene is the final design. Existing frame rates were preserved: grip 24 FPS; visitor motion 20 FPS. Integration must evaluate their animation in seconds at 30 FPS, not relabel source frame numbers. No retiming was performed.

Both recovery renders are native 180×320 at four CPU Cycles samples, intended only to check that the supplied scenes render. The grip render shows closed eyes, hands and blanket in frame; the visitor render shows the elongated creature in its motion-test set. These images are not final-quality episode output or new design approvals. Driver/dependency evaluation succeeded at the sampled frames, but continuous motion, full collision tests and final physical iPhone playback were not performed.

`Dialogue.wav`: 60.000 seconds, mono, 48 kHz, PCM 24-bit; peak approximately −3.35 dBFS. Reassembling all 16 original clips at CSV start sample positions reproduces the mix exactly, including silence. Every clip endpoint matches its CSV end. No voice generation, pitch processing, mixing or audio modification was performed. No listening, transcription or commercial licensing verification was performed.

Sculta source lint executes but reports overlapping-contact findings: monster 139, village kit 935. These multipart source collections intentionally contain intersecting solids; a zero-exit lint run is not a clean final-body collision result. The original monster README explains that Blender refinement fuses body geometry. Existing archive QA documents are historical reports, not fresh test results.

## Toolchain and compatibility

Previously verified in this same environment: Sculta 0.4.7 at `/workspace/.tools/sculta/sculta`; bpy 5.3.1 in `/workspace/.tools/bpy531`; Blender Agent Skills 2.0.0 in `/workspace/production/.agents/skills`; Ponytail v5.4.0; RTK OSS 1.3.0; project LEAN MODE instructions. These are not assumed to transfer automatically between accounts.

`source /workspace/.tools/activate.sh` enables manual RTK, Sculta and `run-bpy SCRIPT.py [args]`. Earlier grip/visitor-motion recovery renders passed in this runtime. The two newly reconstructed scenes were opened and evaluated without rendering. `/usr/bin/blender` 4.3.2 remains fallback; no native Blender 5.3.1 desktop executable is installed. Automatic live RTK hook interception and GPU rendering remain unverified.

`/workspace/.tools/midnight-post` has verified historical editing/sound module imports and pinned OpenCV 5.1.0.95, SoundFile 0.14.0, NumPy 2.5.5 and Pillow 13.0.0. No Kokoro/ElevenLabs generation was installed or invoked for recovery. The older renderer's mono float WAV envelope parser is incompatible with treating this PCM_24 dialogue as a float WAV; update a working copy during integration, preserving approved samples. Do not regenerate audio with the old `midnight/voices.py`.

Archive renderer scripts include original-workspace skill-relative paths. In particular, `Monster_Source/render.py` imports `render_batch` from a location that differs here; resolve the installed specialist script path in a working copy before using it. No source scripts were silently rewritten or run to rebuild assets. Village sky regeneration would additionally require SciPy, but supplied `Night.png` avoids that dependency. The entrance checkpoint now supplies the dressed village and packed sky. Opening, dependency and sampled animation checks passed; no village render was performed in this split-file recovery.

The historical repository still contains older complete 60-second MP4s, old Kokoro source and 31-cue captions. These are preserved and must not replace transferred approved voices/models. Original audit metadata is in `recovery/media-inventory.json`.

## Split-file reassembly and dependency verification

The four uploaded parts were joined by their numerical suffix, never upload order. Each part size and SHA-256 passed its manifest entry before joining. Each reconstructed output passed its full-file manifest size and SHA-256 check, then was placed alongside the other masters in `/workspace/production/recovered-assets`:

| File | Exact bytes | Verified SHA-256 |
| --- | ---: | --- |
| `MIDNIGHT_Bedroom_Approach.blend` | 21,204,193 | `54670f73aebf38f395fb69f586257903d02357f80c3b2f290f478d68de6ca7a1` |
| `MIDNIGHT_Entrance.blend` | 22,070,166 | `01af7485733e7cd8000bb82962c5834c3ecbdebe7c73aa5f6a6b7ac92c1c2ee4` |

Original scenes were opened with automatic script execution disabled in bpy **5.3.1**, never the 4.3.2 fallback. Files were not saved or modified. Evaluated frames: entrance 1/91/182; bedroom 1/28/55. No missing linked libraries or objects, unresolved active constraint targets, or invalid drivers were found at those frames. Bedroom camera selection follows its markers. Entrance `Night.png` retains an obsolete original disk path, but its packed pixel data is present and readable; the old disk path is not a missing dependency. Scene audio datablocks are empty; entrance crack frame markers are retained for the sound-design integration milestone, with procedural crack implementation/synchronization still to be connected.

Evidence, the exact uploaded `MIDNIGHT_transfer_manifest.json`, inventories and checks are in `recovery/reassembled-scenes/`. The local `PRODUCTION_ASSETS.json` maps 15 production roles to verified existing files and hashes, using `../recovered-assets` as its asset root. The village role points to the entrance file so the approved environment can be reused directly.

A complete portable backup is `/workspace/production/MIDNIGHT_Recovered_Checkpoint_v2.zip`: **93,933,003 bytes**, SHA-256 `208c82914869f74319541e5517a1d9efb16200bd059f55f40d0bc112524c7ff3`. It contains the prior seven originals, both reconstructed files, and manifests. ZIP integrity was verified. The earlier backup remains available. These raw production files are not published to the public repository; download this archive for user-controlled storage independent of Cloud workspace retention.

## Continuation gate

No required asset transfer remains blocking. The standalone boy Sculta source, static modeling-only `MIDNIGHT_Monster.blend`, separate `MIDNIGHT_Village.blend`, Adam backup recordings and original build logs would improve archival completeness, but the transferred editable rigs, dressed environment, staged shots, final dialogue and sources are sufficient to begin complete episode integration.

Readiness does not claim final episode motion, lip-sync, contact, sound design or image quality has passed. Next work is approved-asset integration into the existing 60-second episode, preserving the exact dialogue map and approvals, followed by the complete review. The legacy audio envelope parser must be adapted to PCM_24 without modifying the approved WAV. Earlier 20/24 FPS studies require time-based evaluation at the episode's 30 FPS; the transferred entrance and approach already use 30 FPS. Extreme poses, continuous motion, physical contact, crack audio synchronization, native final rendering feasibility and iPhone playback remain production verification work. After the integrated review, interview the user about remaining visual/audio problems before final rendering.

**No redesign, regeneration, render, resave or episode assembly was performed during this split-file recovery.** Existing masters and approvals remain preserved. Additional spending: **$0**. ElevenLabs credits consumed: **0**.

**READY FOR EPISODE INTEGRATION**
