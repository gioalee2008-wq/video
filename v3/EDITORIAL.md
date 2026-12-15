# MIDNIGHT V3 editorial motion review

Restore the original `39f1b63` production checkpoint, then extract this supplement into the same root. It includes the editorial scripts, evidence and frame manifest. The original archive supplies the approved Blender scenes, packed portrait, audio mix and captions. The separate rendering optimization checkpoint retains the cinematic comparisons.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production/midnight
run-bpy v3/editorial.py all
python v3/editorial_export.py
```

The renderer processes one scene at a time and resumes complete PNGs in `V3/editorial/frames`. Move that directory aside before changing the settings or replacing a scene. The encoder validates dimensions, sequence length, timestamps and full audio/video decoding. `source-sha256.json` pins the input files. The master mapping in `v3/plan.py` preserves 20 shots and six black frames at indices 1794 through 1799.

This editorial preset uses 360 × 640 at 30 FPS. Workbench uses FXAA and simple preview material colors. Cycles renders the memorial and the independent shadow with reduced samples. The saved cameras, rigs, material node trees, lighting, dialogue, soundtrack and production scenes are available from the original checkpoint. The editorial configuration applies only to the current render process. The native 1080 × 1920, 30 FPS cinematic target remains separate.
