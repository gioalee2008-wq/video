# MIDNIGHT V6C • Editorial integration

Base 897929912f5e36aa02994de03d3f5dc8b4d00b20. Private evaluation of a fictional story inspired by Georgian folklore. The 1953 account is presented as folklore. The production makes no claim that supernatural events were verified.

This is a 60 s picture and sound review with a temporary opening. The V6B guide reads the approved revised script. No new George take has been generated. The connector estimated approximately 295 credits for one take. The Free plan and balance were unavailable through the connector. No purchases or credit use. Hold final rendering and public distribution.

## Recover the project

The GitHub repository stores code, checks and hashes. Keep media in private storage. This is a delta. Restore the V5 Integrated workspace, V6A and V6B overlays following their README files first. Keep their frame caches and QA manifests for the edit, or regenerate those from the earlier instructions. The four V6C source parts are separate from the iPhone ZIP. Download them together with CHECKSUMS. From that directory, use a fresh destination and the existing project tools.

```bash
set -eo pipefail
source /workspace/.tools/activate.sh
export V6A=/dev/shm/midnight6a V6B=/dev/shm/midnight6b
export V6C=/dev/shm/midnight6c-restored
mkdir "$V6C"
sha256sum -c CHECKSUMS
cat V6C.part0[0-3] | sha256sum
cat V6C.part0[0-3] | zstd -dc | tar -xf - -C "$V6C"
(cd "$V6C" && sha256sum -c SHA256SUMS)
cd /workspace/production
export OPENBLAS_NUM_THREADS=1
```

Combined SHA-256 is dd188fb174fda3a8a081b2210a71088e99065f11cd77d3087951a4b98e382f1f. The overlay contains passage.blend, threshold.blend, the review mix, cue and gain data, captions, scene manifest and checksums. The frame and contact logs are in checks.zip.

## Shot clock and reproduction

All ranges use global zero-based positions with exclusive ends. The review uses 1,600 samples per frame at 48 kHz. In qa/timeline.csv, scenes are relative to the indicated source version. V5 refers to Integrated/scenes. Blender local frames start at 1 except for passage, which continues the village scene at local 103. The 282–362 insert cuts to a low camera on the same footwork before the figure clears the cottage. The 549–633 insert keys each digit in hinge space. Quaternion controls require QUATERNION mode. The 1794–1800 tail is deliberate black.

For a fresh restore, render only the two editorial inserts and the three short proof ranges. The renderer can reuse matching verified files. Keep caches separate after creative changes. The two saved scenes need no rebuild. For a new revision only, door.py build and lane.py save create those files from V6B in a new output directory.

```bash
mkdir -p "$V6C"/{frames,review,qa}
run-bpy midnight/v6c/probe.py all
run-bpy midnight/v6c/door.py render
run-bpy midnight/v6c/lane.py render
run-bpy midnight/v6c/proofs.py grip lane threshold
python midnight/v6c/episode.py episode opening village door
run-bpy midnight/v6c/speech.py
python midnight/v6c/audit.py
```

The original mix can be regenerated with python midnight/v6c/mix.py using the parental dialogue and stereo mix. Automated gain changes leave space ahead of the imitation, memorial and last explanation. Six nail transients follow the fingertip grip and release. The V6B ending is restored directly. Retain the original mix for comparison.

For a future authorized narrator handoff, work in a new revision. Use a single clean 48 kHz float32 mono George.wav under 21 seconds with measured phrase times in audio/opening.json matching audio/cues.json. Keep alignment to the approved recordings after 21 seconds. Recheck pacing, caption layout, contact accents, exported audio, hashes and all review labels after any change. The editor never calls an external service.

## What was tested

Blender 5.3.1 evaluated the revised door and the five morning dialogue shots. The hand test checks the mesh against eight surrounding surfaces every frame. Positive gaps are vertex distances to the door's local bounds, not pressure measurements. Mouth-control onset versus recorded energy is a timing check, not an assessment of every phoneme. The visualization retains the previous acting curves and final shadow. V6B ceiling, blanket and planted-foot checks apply to unchanged performances. They were not repeated for this edit.

The editorial uses native 360 × 640 Workbench images with a shot grade. The short Cycles clips are 288 × 512, 8 samples maximum, fixed seed, half-frame shutter and a fixed lift on the doorway. They test light and motion at review size. Do not extrapolate them to 1080 × 1920 quality. No interpolation or upscaling is used. Verification covers source hashes, decoded video cadence, neighboring identical frames, captions, AAC duration and correlation, and frame-to-frame luminance. Full-speed viewing, listening and iPhone playback require human review.

## Recovery when the temporary picture caches are gone

The archive includes qa/timeline.csv. Before starting fresh recovery, copy the original file to qa/approved.csv in the new V6C folder. Its SHA-256 must match OVERLAY.sha256. This enables validation of scene hashes, exact frame ranges, local frame numbers and source file metadata for fresh PNGs, which contain new Date and RenderTime fields. Leave the original verification files untouched. Restore qa/frames.csv from V6A checks.zip and qa/preview.csv from V6B checks.zip into their respective version folders. Use default paths or set the same environment variables for every command. Keep V4 memory and shadow plus Integrated/qa/MIDNIGHT-V5-editorial.csv. Run only missing shots.

```bash
cp "$V6C/qa/timeline.csv" "$V6C/qa/approved.csv"
run-bpy midnight/v6b/revise.py render grip lane one
run-bpy midnight/v6a/director.py render latch footfall contact mother
run-bpy midnight/integration/picture.py vigil shut two plea grief tell yes ask answer human
```

Then run the two inserts, proofs, checks and exports as above. Compare delivered film hashes with verification.json. Preserve finished review files outside temporary caches. During recovery the first 102 lane frames are sufficient, since passage takes over at global 282. Light bounce limits and compositing are intentionally shot-specific. The audit records and checks settings per clip.
