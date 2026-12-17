# MIDNIGHT 720p Cycles optimization

## Recommendation

Use the four-sample Cycles preset as the first choice for the tested doorway and independent shadow ranges, subject to creative approval. It retained finger contact and shadow readability in the inspected frames. Quiet wall regions had a small increase in temporal variation. Keep the approved 16-sample preset for the village, and retain it on remaining shots until a representative moving range passes. The opening, concealed creature and father samples support continued testing of four samples indoors. They do not verify those shots in motion.

Start from 06feea9 with locked Blender files, audio and timing. Render native 720 × 1280 at 30 FPS. The approved `hd` preset uses adaptive 4–16 samples at 0.085. The faster `hd4` preset uses 2–4 at 0.16. The measured `hd8` preset uses 3–8 at 0.12. All three retain the scene bounce limits, light tree, fixed seed 725, high-quality OpenImageDenoise with color, albedo and normals, the half-frame shutter, CPU compositing, persistent scene data and the original AgX exposure. No change was saved to the .blend files. The locked mother-light treatment is applied only after beauty rendering. The image comparisons below use the raw Cycles output on both sides.

## Before-and-after stills

Same hash-matched scene, camera and frame at native 720 × 1280. Times include model load, scene evaluation, render, PNG write and verification. Five approved native-720p references came from the prior checkpoint. The doorway reference was rendered with the same approved settings for this comparison. Luma error is the average absolute difference on the 0–255 scale. SSIM is a whole-image similarity measure. Dark areas can hide local changes in a global score.

| Shot and frame | Candidate | Reference s | Candidate s | SSIM | Luma error | Visual inspection |
|---|---|---:|---:|---:|---:|---|
| Opening bedroom shadow 39 | hd4 | 89.00 | 19.47 | 0.9800 | 1.50 | Shadow and grip read clearly. Slight smoothing on blanket and wall. Still only. |
| Village and reflections 240 | hd4 | 111.11 | 28.89 | 0.9382 | 2.49 | Rejected. Softer foliage and altered puddle highlights. |
| Village and reflections 240 | hd4-short | 111.11 | 29.52 | 0.9382 | 2.48 | Rejected. Changing the bounce caps did not improve this result or speed. |
| Village and reflections 240 | hd8 | 111.11 | 53.63 | 0.9511 | 2.09 | Better foliage than four samples. Specular detail remains softened. Keep approved 16 for the village. |
| Concealed creature 855 | hd4 | 66.47 | 21.79 | 0.9949 | 0.24 | Matched eye light, concealment and silhouette at this frame. Fine hair motion untested. |
| Doorway fingers 614 | hd4 | 44.27 | 22.97 | 0.9926 | 0.53 | Finger contour and edge contact matched at this frame. See motion results. |
| Father’s conversation 1628 | hd4 | 69.19 | 26.38 | 0.9844 | 1.20 | Face and contact shadows retained. Fabric and wood smoothed slightly. Still only. |
| Independent shadow 1777 | hd4 | 66.45 | 19.59 | 0.9861 | 1.00 | Cast shadow, frame overlap and lighting retained. See motion results. |
| Independent shadow 1777 | hd8 | 66.45 | 27.40 | 0.9915 | 0.67 | Closer still match than four samples, with higher cost. |

## Motion

- Independent shadow 1769–1780 (12 distinct frames at 30 FPS). Warm median 46.79 s → 19.14 s. Quiet-region mean luminance step 0.131 → 0.148 on the 0–255 scale. Mean frame-to-frame residual difference 0.606/255.
- Doorway fingers 611–616 (6 distinct frames at 30 FPS). Warm median 54.15 s → 19.40 s. Quiet-region mean luminance step 0.074 → 0.090 on the 0–255 scale. Mean frame-to-frame residual difference 0.602/255.

The motion clips were checked for decode, exact 30 FPS timestamps, distinct frames and 48 kHz audio from the matching interval of the locked mix. Visual assessment used sampled consecutive frames and temporal measurements. Fine-grain flicker throughout the film, subjective listening and physical iPhone playback are unverified. The very short clips can reveal local instability in these ranges. They leave other ranges open for review.

## Bottlenecks

Two CPU cores are available under the cgroup quota. No hardware rendering backend was available. The bounded EEVEE attempt stopped at 65 s without an image after Vulkan 1.1 initialization and EGL context errors. It gave no useful speed result. Cycles startup and initial scene load were under two seconds in these stills. Frame evaluation was about 0.01–0.09 s across measured frames. PNG writing and checks were generally below one second. Blender’s render call dominated the runtime. The village still had about 6,900 objects sharing 110 meshes, and it was the most expensive measured frame. Removing one glossy bounce and lowering the max bounce cap on the four-sample village still saved no measurable time. Keep the reflective and indirect paths and the original lights.

Controlled diagnostic times for the same shadow scene at four samples were cold 23.1 s, warm 17.4 s, no compositor 15.3 s, no denoise 9.3 s, no motion blur 18.6 s, no persistent 20.4 s. The warm toggle deltas are approximate and include changes to required passes and kernel setup. Denoising and its feature passes had the largest measured toggle effect. Compositing and persistent data had smaller effects. The blur toggle did not improve time in that run. Keep all three picture treatments. Static lighting bakes were skipped because rotating cameras, the moving door and hero shadows depend on the current lighting and material interactions. No evidence showed that geometry rebuilding would pay for its risk.

## Cost and capacity

The unchanged 1,800-position timeline has 1,794 animated frames and six intentional black frames, with 24 captions and the exact 60-second approved mix. The under-ten-hour target requires a mean of 20.07 s per animated frame before backup and assembly. The data do not support it on this machine with approved quality.

- Approved 16-sample 720p rerender model. Approximately 38.47 hours.
- Model using the four-sample preset only on motion-tested shots. Approximately 36.96 hours.
- Model using four samples on the indoor shot families if motion testing passes for each, while keeping approved settings outdoors. Approximately 15.17 hours.
- Applying four samples everywhere was already rejected by the village comparison. It still projects at about 11.07 hours.

The figures use representative same-preset frame timings weighted by the locked cut lengths, with warm medians for the motion-tested shots when available. Cost varies by shot and hardware load. Packaging, transfer, final assembly and export are additional. These are planning estimates.

Use bounded per-shot recovery. Start with ranges of 16 frames or fewer, with an absolute wrapper cap of 33. Use a persistent output directory and retain at least 280 MB free for the active batch, with separate space for assembly. The prior approved lossless packed estimate was about 1.00 GB; local persistent free space during these tests was about 381 MB. A larger persistent volume or a verified offload path with documented quota is still required for the full run. Use the small delivered backup to test the route. Keep archived originals until their replacements have been verified remotely.

No final render started. Additional spending was $0 and ElevenLabs credits used were 0.

## Recover the benchmark range

Verify the original source with the 06feea9 private transfer. The sample frame archives are in the private benchmark recovery ZIP and are excluded from this GitHub branch. Extract them into a separate persistent directory and verify its SHA256SUMS. Set `MIDNIGHT_INPUT` to the locked input and `MIDNIGHT_OUTPUT` to the directory containing checkpoints. Batch recovery is render-free.

```bash
python cinema/batch.py shadow 1769 1781 --preset hd4 --test-restore
python cinema/batch.py threshold 611 617 --preset hd --test-restore
python cinema/batch.py threshold 611 617 --preset hd4 --test-restore
```

The production methods require the verified Blender 5.3.1 and FFmpeg toolchain. No full film job is scheduled by applying this configuration.
