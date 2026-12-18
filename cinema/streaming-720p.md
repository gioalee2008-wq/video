# Bounded 720p rendering and assembly

The scene, audio, and caption masters stay in the private checkpoint transfer. Verify the original SHA256SUMS. Activate the pinned Blender 5.3.1 toolchain, then set MIDNIGHT_INPUT to the locked input directory and MIDNIGHT_OUTPUT to a separate persistent destination.

## Checkpoints

The RGB batch tool uses the locked 1,800-position clock and accepts one shot and at most 16 consecutive animated positions. It can package existing images, render an explicitly named bounded batch, verify an archive, or restore its images. A valid archived batch is verified and reused on relaunch. Partial raw PNGs remain available until the complete archive passes its round trip. The renderer keeps at least 200 MB free beyond its bounded working writes.

The automatic encoder compares RGB H.264 lossless and FFV1, then keeps the smaller stream. It verifies decoded RGB, ICC profile, exact 30 FPS timestamps, scene hash and frame positions before committing. Keep the original locked sources. A restored PNG can have different container metadata while retaining its pixels, ICC and timing record. Preserve a verified second copy of production archives.

Render-free examples for already completed frames.

```bash
python cinema/rgb_batch.py mother 840 848 --preset hd4 --raw /path/to/hd4/mother
python cinema/rgb_batch.py mother 840 848 --preset hd4 --verify-only
python cinema/rgb_batch.py mother 840 848 --preset hd4 --restore-directory /path/to/empty/restore
```

The previous WebP batch format stays supported. A lossless archive codec does not change Blender samples or picture quality.

## Assembly

Supply consecutive checked archives. Either archive format can appear in the same edit. Unless explicitly given --full, the assembler exports short review ranges. For a complete assembly, all 1,794 rendered positions are required and the tool appends the six approved black frames. It reads only one bounded archive at a time. It uses the approved grade, timing, 48 kHz audio, subtitle text and placement, and opening fiction label. The delivery is native 720 × 1280 H.264 with AAC. The locked audio and frame archives remain the lossless sources. Complete delivery also copies the exact locked SRT.

```bash
python cinema/assemble_rgb.py review.mp4 \
    "$MIDNIGHT_OUTPUT/checkpoints-rgb/hd4/mother-840-847.zip"
```

The verifier enforces 30 FPS and exact frame timestamps, rejects incomplete output, and decodes the entire MP4. This workflow needs room for the compressed frame archives, the 200 MB free-space floor and the larger of the bounded batch or streaming output allowance. Confirm available capacity before rendering. No full episode job is scheduled.
