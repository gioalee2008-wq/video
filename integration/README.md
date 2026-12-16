# MIDNIGHT · V5 integrated screening

Parent e4f9a26. The edit keeps the existing V5 mix, approved story, master clock and 20 camera setups. Only tell and yes have a new performance pass. No voice or modeling tools are needed. The V4 memorial and independent shadow are unchanged. The two new shots use reshaped vowel deltas on the same facial rig, adjusted timing, staggered gestures and a gentler right elbow arc. No new dialogue.

## Recover a copy

Use the existing bpy 5.3.1, host Python with NumPy and Pillow, FFmpeg with libx264 and AAC, and GNU tar with zstd. Start in /workspace/production with this repository named midnight and the tool activation script sourced. Media stays private. The private screening site has three recovery sections.

1. Restore V4 as described in v4/README.md, including audio/Dialogue.srt and the two original scenes memory and shadow. Restore V5 per v5/README.md, including audio/Mix.flac. Verify the part hashes before extracting.
2. Unpack the episode page's retakes.zip into a fresh Integrated directory. Run sha256sum -c RETAKES.sha256 there. Use python midnight/integration/prepare.py from production to populate the remaining scene copies. Keep this folder separate from original masters and save future edits under a fresh filename.
3. The verification archive includes scenes.csv, the frame manifest, measured render settings and the two retakes' motion checks. Use the shot name, global zero-based frame number and local frame in the manifest. Contact begins on local frame 30. Shadow ends at global 1793. The last six positions are black.

The optional performance.py build command regenerates the two derived scenes from V5. It replaces only those derived copies. The code uses the same source rig and keys across takes. Run check_acting.py with run-bpy after changes. Its tests cover foot positions, hand contacts with clothing, gesture steps, mouth dimensions and listener jaw activity.

## Editorial

Use a fresh MIDNIGHT_CACHE for changed shots. V5_CACHE points to the original approved benchmark PNG directory, with a frames subdirectory. Its default path is /dev/shm/midnight5. On a fresh machine leave V5_CACHE empty of frames and render all listed shots. The complete review uses the original V4 editorial/frames/{memory,shadow} sequences. If missing, render those two shots with v3/editorial.py's render_shot using V set to V4 and root set to V4/editorial. Review resampled lighting and noise before replacing original media.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production
export MIDNIGHT_CACHE=/dev/shm/integrated
run-bpy midnight/integration/picture.py grip latch lane vigil shut threshold one footfall contact two mother plea grief tell ask yes answer human
python midnight/integration/assemble.py
python midnight/integration/verify.py
```

The local cache already contains the approved A and B frames and unchanged conversation coverage. This integration rendered only the missing night shots and the two retakes. Source images are native 360 × 640. Workbench material colors and temporary eye geometry are editorial aids. All timecodes stay on the same 30 Hz clock. The SRT is canonical. For the burned captions, the memorial sentence is split into two phrases within cue 10. The site uses the V5 mix. No client-side resampling is required.

## Short cinematic tests

```bash
run-bpy midnight/integration/render_range.py proof lane mother two tell
python midnight/integration/proofs.py lane mother two tell
python midnight/integration/estimate.py
```

The proof windows contain actual consecutive Cycles frames at 360 × 640, 8 samples maximum, 4 minimum, adaptive threshold 0.13, denoising and a half-frame shutter. Keep the generated JSON metadata beside the PNGs. The regional difference metric uses small integer translation searches. It measures residual luminance differences, including true motion. Inspect the images. A low number does not certify temporal stability at a different resolution or sampling level.

## Final render on hold

The proposed delivery configuration is 1080 × 1920 at 30 Hz, CPU Cycles, 32 maximum samples, minimum 8 and adaptive threshold 0.065. It retains the scene's lighting, shutter, bounce limits, compositor and denoising. The estimate is extrapolated, not a native 1080 measurement. Check a native sample after approval, then confirm available storage for the PNG cache and separate exports. This cloud disk has insufficient free space for the full final sequence.

Only after creative approval, set MIDNIGHT_APPROVED=yes for that shell. Run run-bpy midnight/integration/render_range.py delivery SHOT START STOP using global frame numbers and an exclusive stop, up to 30 frames per shot per invocation. Each run reads the scene once. Reissue the same range after interruption. The profiler skips frames only when the source hash, settings, and PNG checksum match. Use Integrated/optimization/delivery as the recoverable work directory on a sufficiently large volume. Finish all 1,794 animated positions before running python midnight/integration/assemble.py delivery. Assembly checks each scene and PNG hash, enforces native image dimensions and adds six black frames. It never substitutes editorial frames. Recheck the final encode separately. The editorial verification script targets only this 360 × 640 screening.
