# MIDNIGHT render capacity checkpoint

This checkpoint extends 39f1b63. Keep the original MIDNIGHT-V3.zip. Extract the optimization checkpoint alongside it to restore the tested scripts, native frames, timings and source hashes. The presets load the approved shot copies and apply settings in memory. The original frame directory remains the baseline.

## Reproduce sampled renders

Use Blender/bpy 5.3.1 and the post-production Python environment documented in TOOLCHAIN.md.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production/midnight
run-bpy v3/render_capacity.py adaptive lane 288 291
run-bpy v3/render_capacity.py review540 contact 736 740
run-bpy v3/render_capacity.py compositor_cpu lane 288 289
/workspace/.tools/midnight-post/bin/python v3/capacity_evidence.py
```

The bounds are global master frame indices, start inclusive and stop exclusive. Run one render process at a time on this machine. The script checks each saved frame against its scene hash, preset and PNG hash before skipping it. Use `--quiet` after the bounds when detailed Cycles kernel logs are unnecessary.

Baseline uses fixed 16 samples at native 720 × 1280. The `compositor_cpu` probe keeps those samples and changes the compositor backend alone. The two trial presets use a 12-sample cap, four-sample adaptive minimum, 0.13 threshold and CPU compositor. The cameras, ray depth, denoising, shutter, lighting, assets and animation remain sourced from the scene copies. `adaptive` renders natively at 720 × 1280 and `review540` at 540 × 960. Both evaluate frame positions at 30 FPS. All settings and output hashes appear alongside the PNGs.

## After review approval

The complete render is paused for creative review of the settings. Once approved, render each animated shot using its exact bounds in `plan.py`. Keep the selected preset consistent. Render results from different resolutions and settings stay in separate directories. The encoder checks the sizes, setting signatures, scene hashes and timeline before it exports.

```bash
/workspace/.tools/midnight-post/bin/python v3/finish.py adaptive export
# Or use review540 if approved for the smaller native review.
```

The 60-second master has 1,800 frames at 30 FPS. Blender evaluates 1,794 of them. Frame indices 1794–1799 are the six intentional black frames at 59.800–60.000 seconds. The export adds those at the selected native resolution. The native final target remains 1080 × 1920 after creative review.
