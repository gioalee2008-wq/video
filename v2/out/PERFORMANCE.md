# V2 render performance (Phase A + episode measurements)

**Machine:** the cloud container this project runs in has 4 vCPUs, 15 GB RAM and no GPU (Vulkan/CUDA unavailable; OpenGL is the llvmpipe software rasterizer). It runs the Blender 5.3.1 Python module, Cycles on CPU and OIDN. All numbers below are wall-clock seconds measured on this machine. **Measured** values come from logs. **Projections** are labelled as such: they are measured s/frame × frame count + measured setup.

## 1. Engine benchmark (V1 scene, 3 representative shots)

Harness: `v2/bench/bench_render.py`; raw results in `v2/bench/out/<tag>/result.json`. Frames 40 (wide reveal), 150 (dynamic creature) and 240 (face ECU).

| config | render size | avg s/frame | worst s/frame | peak RAM | notes |
|---|---|---|---|---|---|
| Cycles 1 spp, no denoise | 270×480 | 0.34 | 0.37 | 594 MB | floor; too noisy to use |
| Cycles 4 spp, OIDN | 270×480 | 1.75 | 2.27 | 743 MB | |
| Cycles 4 spp, OIDN fast | 405×720 | 2.65 | 3.23 | 807 MB | |
| Cycles 4 spp, no denoise | 540×960 | 4.02 | 4.89 | 615 MB | noisy |
| **Cycles 4 spp, OIDN fast** | 540×960 | **4.57** | 5.53 | 967 MB | repeat run (2×), selected |
| Cycles 4 spp, OIDN balanced | 540×960 | 5.32 | 6.30 | 970 MB | |
| Cycles 4 spp, OIDN high | 540×960 | 6.14 | 7.07 | 1068 MB | |
| Cycles 4 spp, OIDN high, motion blur | 540×960 | 6.45 | 7.05 | 1082 MB | blur costs +5 % here; +43 % on the V2 sample (§2) |
| Cycles 4 spp, full GI (no fast GI) | 540×960 | 8.94 | 9.96 | 1073 MB | +46 % for little visible gain |
| Cycles 8 spp, OIDN high | 540×960 | 10.55 | 12.66 | 1078 MB | |
| Cycles 4 spp, OIDN high | 720×1280 | 10.09 | 12.55 | 1432 MB | |
| Cycles 4 spp, OIDN fast | 1080×1920 | 16.04 | 16.04 | 1984 MB | native reference (1 frame) |
| EEVEE 1 sample | 540×960 | 5.10 | 7.19 | 3991 MB | software GL; loses V1's light beams |
| EEVEE 4 samples | 540×960 | 8.08 | 8.42 | 3806 MB | |
| EEVEE 16 samples | 540×960 | 31.10 | 45.76 | 4699 MB | |

**Startup** (measured): Python import ≈ 0.45 s; scene build ≈ 1.2 s (V1) / 2.6–3.2 s (V2); animation bake 21–29 s for a full V2 episode (300 frames, both rigs); steady per-frame overhead ≈ 0.35 s.

**Not benchmarked:**
- **Three.js / WebGL.** It would need every asset rebuilt in JavaScript. With no GPU, headless WebGL here would also run on the same llvmpipe software rasterizer that made EEVEE slower than Cycles, so there was no evidence it would be faster. **NOT TESTED.**
- **Baked lighting.** Also NOT TESTED: the shots relight per shot (cheated keys and rims), so a bake would not carry across cuts.

**Decision:** Cycles CPU at 50 % (540×960), 4 spp, OIDN fast, fast GI, upscaled 2× (lanczos + light unsharp) at encode. Upscaled 540×960 against native 1080×1920 measured **33.4 dB PSNR**. 405×720 measured 33.7 dB on the V1 scene but showed blotchy denoise artifacts, so it was rejected there. (The V2 scene is smoother: see §3.)

## 2. V2 episode measurements (ep01 "Midnight", real episode renders)

| pass | render size | settings | frames | avg s/frame | worst | wall total | peak RAM | status |
|---|---|---|---|---|---|---|---|---|
| Animatic (`preview`) | 270×480 | 4 spp, OIDN fast, no blur | 296 | 1.00 | 1.69 | **295.9 s = 4.9 min** | 882 MB | measured |
| Motion test (`motion`) | 540×960 | 4 spp, OIDN fast, motion blur | 144 (f119–262) | **4.44** | 8.86 | 665.7 s = 11.1 min | 1173 MB | measured |
| Motion, first run (interrupted for a fix) | 540×960 | same | 112 | 5.35 | 8.13 | — | — | measured; other renders and encodes shared the CPU |
| `motion_nb` sample | 540×960 | 4 spp, OIDN fast, **no** blur | 12 (spread over 9 shots) | 3.29 | 3.62 | 45.0 s | 1123 MB | measured |
| `motion40` sample | 432×768 | 4 spp, OIDN fast, blur | 12 (same frames) | 2.45 | 2.98 | 34.8 s | 960 MB | measured |
| `motion` on the same 12 frames | 540×960 | | 12 | 4.69 | 7.62 | | | measured (for a like-for-like comparison) |
| Native stills (`native`) | 1080×1920 | 8 spp, OIDN high, blur | 6 | 28.48 | 33.20 | 175.4 s | 2615 MB | measured |
| Sound track | 48 kHz stereo | procedural | 10 s | — | — | 1.2 s | — | measured |
| Encode (upscale + captions + loudnorm) | → 1080×1920 | x264 slow CRF 18 | 300 | — | — | 40.6 s | — | measured |

**Quality vs native** (PSNR of the 2× upscaled frame against the native 1080p still, frames 20 and 262):

| setting | f20 | f262 |
|---|---|---|
| 540×960 blur | 33.36 dB | 33.36 dB |
| 540×960 no blur | 33.39 dB | 33.30 dB |
| 432×768 blur | 31.97 dB | 32.36 dB |
| 270×480 (animatic) | 28.93 dB | 29.23 dB |

Visually, 432×768 is slightly softer than 540×960 at phone size; 270×480 is visibly soft. See `../render/` crops; the crops themselves are not committed.

## 3. Cost per episode (render + bake + sound + encode)

Targets for 300 frames (10 s): under 5 min stretch, under 10 min preferred, under 20 min conditional.

| setting | 10 s (300 frames) | target | 60 s (1800 frames) |
|---|---|---|---|
| Animatic 270×480 | **5.4 min** (4.9 render, measured for 296 frames; +0.7 sound and encode) | ❌ misses the 5-min stretch by about 0.4 min; ✅ <10 | ≈ 31 min *(projection)* |
| **432×768 + blur (`motion40`)** | ≈ 13.5 min *(projection: 2.45 s × 300 + 24 s setup + 41 s encode)* | ✅ <20 conditional; ❌ <10 | ≈ 75 min *(projection)* |
| 540×960, no blur | ≈ 17.5 min *(projection)* | ✅ <20 (narrowly) | ≈ 1.7 h *(projection)* |
| 540×960 + blur (`motion`) | ≈ 23.5 min *(projection from the measured 4.44 s/frame motion test)* | ❌ misses <20 | ≈ 2.3 h *(projection)* |
| Native 1080×1920, 8 spp | ≈ 2.4 h *(projection from 6 stills)* | ❌ | ≈ 14 h *(projection)* |

**Caveats:**
- s/frame varies by shot: close-ups with SSS skin, hair and the blanket cost more (worst 8.86 s at 540×960). A 60 s episode with different staging could differ by ±25 %.
- The 60 s figures assume the same set and two characters; a new location adds build time but negligible per-frame cost.
- A 60 s episode needs a 60 s sound track and an episode file. Those are authoring work, not render cost.

**Recommendation for the final 10 s render (needs your approval):** `motion40` (432×768, blur, ≈ 13.5 min) or `motion_nb` (540×960, no blur, ≈ 17.5 min). Both fit the 20-minute conditional budget. The full `motion` preset (≈ 23.5 min) is the best looking but misses it by about 3.5 min. The renderer is resumable, so any of them can be stopped and continued.

## 4. Stability

- No crashes in any V2 pass. Every frame was written atomically (`.part.png` → rename) and validated on resume.
- One motion run was stopped on purpose (wrong hand pose found). Its 112 timings are kept in `v2/bench/motion_run1_timing.jsonl` and the frames were re-rendered.
- Peak RAM stays under 2.7 GB, even at native 1080p (15 GB available).
