# MIDNIGHT · V6D Cycles preparation

Parent 65a0c3fed19c5027f4e0840a1311a378efaf7265. Keep approved source files read-only. This package contains settings, source checks and measurements. Media and Blender assets stay in the private production workspace. No full episode job is scheduled.

## Restore and resume

Use the V6D recovery guide, including its V5 and overlay dependencies. Install this folder at production/midnight/cinema. Restore the original byte-exact V6D/qa/timeline.csv and episode.csv. Their hashes lock the shot boundaries and the local frame of every exposure. Set V6A, V6B, V6C and V6D to their recovered folders if outside the default workspace. Use a writable persistent volume separate from the checkout. Existing approved output must be in a different folder from tests.

Use a dedicated directory per render configuration. Example for one benchmark frame only, with MIDNIGHT_OUTPUT already set to the chosen absolute output directory.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production
export OPENBLAS_NUM_THREADS=1
export MIDNIGHT_OUTPUT="${MIDNIGHT_OUTPUT:?Choose a durable output path}"
python midnight/cinema/shot.py lane 240 241
python midnight/cinema/shot.py lane 240 241 --verify-only
```

Use the same command after interruption. Arguments are the shot name, inclusive first master index and exclusive stop. The worker refuses to cross a cut. It loads only the hash-matched scene with file scripts disabled, evaluates the specified local frame at 30 fps, and reuses data within the process. Scene changes are in memory only. It checks settings, shot, scene hash, build, frame, PNG dimensions, CRCs, decompressed length and SHA-256 before skipping a frame. Partial writes use temporary paths. A missing or invalid sidecar forces that frame to render again. One retry is automatic for a failed worker. After machine loss, remount persistent storage and reissue the bounded command. One worker per shot, protected by an advisory lock. Never run Python with assertions disabled.

The parent also decodes output with Pillow and flags black or identical frames within the requested range. Use --verify-only on each whole shot before assembly. A flagged frozen pose needs review. The 1,794 animated pictures occupy indices 0–1793. Append exactly six black frames at 1794–1799 at assembly. No time remapping, interpolation or scaling. Preserve the original 48 kHz stereo V6D mix, 1,600 samples per frame, all 24 SRT entries, the opening fiction label and the V6D caption placement at triple pixel coordinates. Grade and caption only during assembly. The approved door proof uses a fixed shadow lift in v6b/cut.py. Keep the original review intact.

## Measurements

The native preset is 1080 × 1920 at 100%, with a fixed half-frame shutter, seed 725, AgX and the source exposure, native instancing, light tree, CPU compositor and original per-shot bounce limits. High-quality Open Image Denoise uses color, albedo and normal. PNGs are lossless RGB8 display renders. They do not contain scene-linear HDR passes. The reference preset disables adaptive sampling at 16 samples. Both use two threads. Avoid concurrent full-size jobs on this machine.

Run estimate.py against the native benchmark directory for weighted cold-frame projections. motion.py uses the three earlier V6C Cycles frame caches only when source hashes, settings and image hashes agree. Its silent reel checks visual timing. The V6D soundtrack and captions are hash-checked separately. contact.py evaluates the lowest creature vertex and ray distances in the two approach shots. The visible_in_view column tests camera bounds only, without occlusion. The existing v6a/touch.py and v6c/probe.py ran against temporary links to the locked scenes for hand and door checks.

For a local diagnostic only, run the two commands below followed by python midnight/cinema/detail.py. The 284 × 312 image regions use the same native 1080 × 1920 camera rays above the village corner. The compositor is disabled in both to exclude full-frame glare changes. Compare the inner region away from denoiser boundaries. These are not full-frame timing samples.

```bash
run-bpy midnight/cinema/render.py lane 240 243 detail
run-bpy midnight/cinema/render.py lane 240 241 detail-fixed
```

The package also includes lift.py. Run it with the same output directory to reproduce the optional imitation B preview from native/mother/0855.png. It applies a 60% blend of the existing door proof curve to a copy in display space. This change is outside the signed-off scene and the original Cycles frame is always retained.

Benchmarks are keyed by zero-based master position. Evaluate one explicit range at a time. These five selected positions are 240 (lane), 39 (grip), 855 (mother), 1628 (human) and 1777 (shadow). The automatic retry applies to a nonzero worker exit, not a manual stop or infrastructure shutdown. For a scene or configuration change, select a fresh output directory and keep the old manifest.

## Matched resolution test after 72b3c71

Use the restored RenderLock/input directory as the source for both worker and verifier. The label hd means 720 × 1280. The label native retains the original 1080 × 1920 preset. Both evaluate the camera at full scale. Native frame indices 39, 240, 855, 1628 and 1777 were already valid at the parent commit. Keep them. The locked final whisper excerpt runs from 1752 to 1785 exclusive, 33 positions at 30 fps.

In the private comparison site's source repository the split inputs are in source/v6d-input. Check SHA256SUMS, concatenate the numbered parts in order and extract with zstd and tar in a fresh directory as described there. Verify the inner checksums before using them. The 21 blend files, audio/mix.flac, captions.srt, cues, word markers and two timing manifests together pin the production state. Source files are outside the served directory. Keep them private. The working copies of earlier production inputs on the same volume may share inodes. Never edit masters or their links in place.

The approved mother-light treatment now applies automatically to the mother shot on assembly, using the exact 60% display-space curve in lift.picture. shot.py also saves the graded PNGs under graded/ following a render or restore. Always read from the raw shot folder when calling lift.picture. Do not apply this operation twice. Do not change any other shot, audio or subtitle timing.

### Recover a bounded range

From production, set MIDNIGHT_INPUT and MIDNIGHT_OUTPUT to absolute paths. The output holds the frame directories, graded derivatives and checkpoints. To validate only an existing range and pack it without rendering, run the first command below. For restoration, point MIDNIGHT_OUTPUT at a separate fresh tree containing the same checkpoints/ hierarchy and run the second command. Restore is render-free.

```bash
export MIDNIGHT_INPUT="$PWD/RenderLock/input"
export MIDNIGHT_OUTPUT="$PWD/RenderLock/pictures"
python midnight/cinema/shot.py shadow 1752 1785 --preset hd --verify-only --pack
# After copying the checkpoint directory into a fresh output tree
MIDNIGHT_OUTPUT="$PWD/recovered" python midnight/cinema/shot.py shadow 1752 1785 --preset hd --restore
```

A render invocation may add --pack to create the checkpoint at completion. Checkpoints contain lossless WebP frames, hashes of the decoded RGB and embedded ICC profile, and render records. Writing is followed by a complete readback of every frame. Recreated PNGs retain the picture pixels and color profile. Container compression and Blender-specific text metadata can differ from the original. To resume a partly finished range, use the same shot, resolution and frame bounds. The verifier retains valid original PNGs. A new worker verifies the settings against the scene again. A damaged pair should be recovered into an empty directory to preserve the original evidence.

Keep rolling batches small, e.g. 30 positions per job. Preserve all masters. Use a second durable store for completed checkpoints. Verify remote hashes and a fresh restore before retiring any replaceable raw batch. Neither the renderer nor packer automatically deletes raw output. Do not rely on temporary memory for checkpoints. Stop when there is insufficient room for the next batch plus the encoder and safety reserve.

For the benchmark only, pair.py stills motion verifies the two full-frame sets, applies the locked shot treatment, encodes the native excerpts, and compares at 720-pixel width by reducing only the 1080 side. It trims the verified soundtrack at exactly 1,600 stereo sample pairs per video frame. It uses the existing subtitle cue and frame manifest for the final line. This exporter never queues Blender.

### Rolling storage option

For a future authorized render, batch.py accepts explicit shot bounds, with a ceiling of 33 frames per invocation. It commits each range as a lossless checkpoint on the same filesystem. Keep the same range names when resuming. While the job is running the raw images are durable under staging. A worker failure leaves that staging tree intact. Once every member in the new archive has decoded to matching pixels and ICC data, the wrapper atomically installs it and retires only the wrapper's own temporary rendering tree. Existing masters and ordinary shot.py outputs are never included in that cleanup.

The wrapper never renders on --test-restore. Example against the delivered benchmark checkpoint:

```bash
python midnight/cinema/batch.py shadow 1752 1785 --preset hd --test-restore
```

Require a separate verified backup of each completed checkpoint. On this workspace keep only the selected production resolution and a short working range locally. Use --restore in a scratch output tree for assembly, with a link or copy at checkpoints/PRESET/SHOT-FIRST-LAST.zip. A new encoder can also read archive.read_frame directly and use lift.picture on the recovered raw pixels. Do not load the entire film into memory. The hard storage limit still applies to raw pictures, duplicate sequences and backup copies. Reserve at least 280 MB for the next bounded batch. Keep additional room for assembly and repeat the capacity check before authorizing the full film.

The private site source has the lock.tar.zst parts outside dist in source/v6d-input. The separate compression of the historical V3 and V4 editorial PNG caches retained their exact bytes. See V3/editorial/cache-archive/RESTORE.txt and V4/editorial/cache-archive/RESTORE.txt in the original workspace. Other masters and audio are unchanged.
