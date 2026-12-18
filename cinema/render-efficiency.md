# MIDNIGHT render optimization follow-up

## Recommendation

Render at native 720 × 1280 and genuine 30 FPS when approved. Keep the original Cycles light paths, per-shot bounces, half-frame shutter, persistent scene data and high-quality OpenImageDenoise. Use the four-sample adaptive preset only for the concealed-creature shot as supported by its one-second test. Keep the approved 16-sample preset for the opening bedroom, father and the remaining unverified shots. The earlier subsecond doorway and ending trials stay at 16 in this plan.

The measured plan projects **29.82 CPU-host hours** for the 1,794 animated positions on this host. The model estimates 30.80 hours for 16 samples throughout. It uses representative warm timings and excludes worker startup, checkpoint writes, transfer and final encoding. The under-15-hour target was not verified at the required quality.

## Completed one-second motion comparisons

Both sides of each row use 30 consecutive native frames with matching camera, lighting, shutter and scene timing. Values are warm median seconds per frame. Every frame was compared objectively, with visual inspection of registered native samples. The full set decoded with the exact 30 FPS timestamps. Continuous phone playback and subjective listening remain unverified.

| Shot | Global indices | 16 samples | 4 samples | Quality decision |
|---|---:|---:|---:|---|
| Opening bedroom shadow | 24–53 | 52.58 | 21.00 | Keep 16. The four-sample weave visibly softened. |
| Concealed creature | 840–869 | 52.36 | 19.73 | Four passed the measured range. Keep the approved grade. |
| Father’s conversation | 1614–1643 | 65.35 | 23.25 | Keep 16. Fine highlights and texture softened, with more temporal variation. |

The concealed hair and eye highlights held under the approved grade. The father’s four-sample face and fabric had slightly higher adjacent-frame luminance changes. No change was saved to any approved Blender file.

## Beyond sample reduction

Both denoiser probes kept the same 16-sample cap and used identical source frame, camera and lights for each comparison. Values are warm render seconds and average luminance difference in the inspected texture region on a 0–255 scale.

| Same-sample still | OIDN High | OIDN Balanced | Texture-region luma error |
|---|---:|---:|---:|
| Opening bedroom shadow | 67.23 | 92.33 | 0.000 |
| Father’s conversation | 75.36 | 62.52 | 0.000 |

Two matching four-sample concealed-creature frames took 62.42 s end to end through one two-thread worker and 56.53 s with two concurrent single-thread workers. Camera and asset audit preserved all selected scene hashes, camera positions and lighting. The exterior has an authored glare compositor, which remains enabled.

OIDN High and Balanced produced pixel-identical stills in both tests. The measured speed change reversed between shots, so the production plan keeps High. The two-worker probe delivered identical pixels and saved 9.4% across two frames. The host has a two-CPU quota and this small cold-start probe leaves steady-state performance and concurrent peak memory unverified. The estimate and recovery configuration retain a single two-thread worker.

## Lossless checkpoint and assembly verification

FFmpeg’s lossless RGB H.264 and FFV1 were decoded back to exactly the original RGB pixels. The existing WebP archives remain compatible. The table shows compressed frame payload sizes in decimal MB on the same source data. The rolling encoder can choose the smaller of the two FFmpeg streams. It verifies ICC profiles separately, exact frame timestamps, scene and source hashes, and every decoded RGB frame before committing the archive.

| Scene sample | Frames | Lossless WebP | Lossless RGB H.264 | FFV1 |
|---|---:|---:|---:|---:|
| grip | 16 | 10.56 | 11.48 | 10.09 |
| mother | 16 | 4.81 | 3.59 | 5.55 |
| threshold | 6 | 2.49 | 2.43 | 2.92 |
| shadow | 16 | 9.13 | 7.87 | 9.40 |
| human | 16 | 9.36 | 8.79 | 9.45 |

The paused father test resumed from saved checksummed frames. The bounded archive tests also reused already rendered inputs, recovered PNGs and sidecars, and rejected a tampered stream and an over-budget write. The one-second opening assembled through both all-RGB and mixed RGB/WebP paths with identical decoded delivery frames. The verified delivery proof includes native vertical framing, approved audio timing, caption placement and the fiction label. The full assembler reads at most one bounded batch at a time, uses the locked audio and subtitle hashes, and appends exactly six black frames in full assembly mode. The full-film encode remains untested.

## Storage

Persistent free space was 1.337 GB at the capacity check. The mixed lossless frame archive projects at 0.960 GB. The expected peak including the 200 MB free-space floor is 1.284 GB with a margin of 52.4 MB. Packing and final export run separately. The bounded working allowance is 94.6 MB and the streaming export allowance is 124 MB. The projection uses representative actual compressed bytes and does not assume remote full-film quota. Production writers stop before they can exceed their dedicated budget.

All locked production inputs were preserved and rehashed. No full episode render started. Additional spending was $0 and no ElevenLabs credits were used.
