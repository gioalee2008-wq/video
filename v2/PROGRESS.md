# V2 progress log (resumable)

V1 is frozen in `benchmark/` (source, preview, README). V1's 24 completed 1080p frames stay in
`benchmark/render/frames/` (git-ignored, on the build machine only). V2 never writes into `benchmark/`.

## Milestone: V2 look-development (approval gate before any full 1080p render)

- [x] Stop V1 final render safely (24/279 frames, all verified readable PNGs)
- [x] Phase A render benchmark (`v2/bench/`)
- [x] Boy redesign + face rig + expression system
- [x] Creature redesign + turnarounds + expression tests
- [x] Environment / lighting presets / compositing
- [x] Episode 01 data file + animation (staging verified with key frames / side debug cam)
- [x] Animatic (preview quality, full 10 s) -> out/ep01_animatic.mp4 (+ _clean)
- [x] Procedural SFX track (music-free, VO windows clear)
- [x] Motion test (out/ep01_motion_test.mp4), 6 native stills (out/stills), V1-vs-V2 (out/compare)
- [x] PERFORMANCE.md, QC_REPORT.md, LUMA.md, VOICEOVER_CAPCUT.md
- [ ] APPROVAL GATE: final 10 s render (preset to be chosen by the user) - NOT started
