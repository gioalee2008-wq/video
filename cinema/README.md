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
