# V2 progress log (resumable)

V1 is frozen in `benchmark/` (source, preview, README). V1's 24 completed 1080p frames stay in
`benchmark/render/frames/` (git-ignored, on the build machine only). V2 never writes into `benchmark/`.

## Milestone: V2 look-development (approval gate before any full 1080p render)

- [x] Stop V1 final render safely (24/279 frames, all verified readable PNGs)
- [x] Phase A render benchmark (`v2/bench/`)
- [ ] Boy redesign + face rig + expression system
- [ ] Creature redesign + turnarounds + expression tests
- [ ] Environment / lighting presets / compositing
- [ ] Episode 01 data file, animation, animatic
- [ ] Motion test, stills, V1-vs-V2, QC report
