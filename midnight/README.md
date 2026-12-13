# IN THIS TOWN — MIDNIGHT

[Watch the animatic](out/midnight.mp4) · [Small download](out/midnight-270p.mp4) · [Sound effects](out/sfx.m4a) · [Script](out/script.md) · [Captions](out/midnight.srt) · [Stills](out/stills) · [QC](out/QC.md)

The 26-shot cut uses the V2 rigs, bedroom, episode actions, Cycles presets and synthesized effects. Episode-specific geometry, staging and sound cues live here. The MP4 has open captions. The SRT is for editing.

## Reproduce the animatic

From the repository root, use Python 3.13 with `bpy==5.3.1` for Blender and Python 3.12 with `kokoro-onnx==0.6.1`, `soundfile`, `numpy` and `opencv-python-headless` for post. Set BLENDER_PY and POST_PY to the corresponding interpreter paths. FFmpeg needs libx264, AAC, libass and DejaVu Sans and Serif fonts.

Place `kokoro-v1.0.int8.onnx` and `voices-v1.0.bin` from the [v1.0 model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) in `v2/render/`. Speech uses stock English voices from [Kokoro-82M, Apache 2.0](https://huggingface.co/hexgrad/Kokoro-82M). Sound effects come from the project's procedural synthesis. All character and set art is generated from project source.

```sh
"$POST_PY" midnight/voices.py
"$POST_PY" midnight/sound.py
for set_name in night town dawn photo; do
    "$BLENDER_PY" midnight/shoot.py "$set_name"
done
"$POST_PY" midnight/edit.py --proof
cp v2/render/midnight/proof.mp4 midnight/out/midnight-270p.mp4
"$POST_PY" midnight/edit.py
```

The first encode writes a 270×480 proof to `v2/render/midnight/`. The second uses the same plates for a 1080×1920 phone export. Pass a shot name after the set and add `--replace` to regenerate changed poses. For stills, repeat the loop with `--stills` and run `edit.py --stills`. The render step reads the voice stem for facial animation.

## Final production

With the approved `midnight/out/midnight.mp4` and the original `v2/render/midnight/voices.wav` in place, export `BLENDER_PY` and `POST_PY` as above and run `sh midnight/final.sh`. If the voice stem is absent, run `"$POST_PY" midnight/voices.py` first for the facial controls. Audio always comes directly from the approved MP4.

The fixed-seed 540×960 Cycles pass uses the V2 `motion_nb` preset. It evaluates every picture frame at 30 fps. Rerun the same command after interruption. Only completed PNGs are promoted from temporary files under `v2/render/midnight/final/`. The final encode reads them in cut order, appends six black frames and upscales to 1080×1920 with the approved open captions.
