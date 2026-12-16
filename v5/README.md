# MIDNIGHT V5 · performance review

Parent 022d1c4. The V4 scenes stay immutable. This branch holds production code only. The restricted review site holds four consecutive parts of V5.tar.zst containing 18 Blender checkpoints, a 48 kHz stereo mix and effects stem, plus integrity hashes. Keep the V4 memory and shadow scenes, portrait frames, music, dialogue, subtitles and timing map. The V4 stage also supplies the left-hand comparison MP4. No new model or recording is needed.

## Resume

Use the existing /workspace/production layout and bpy 5.3.1. The checkout is named midnight. Restore V4 as described in v4/README.md if necessary. Download the four V5 parts plus CHECKSUMS to V5/backup. Restore only into a fresh directory.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production
(cd V5/backup && sha256sum -c CHECKSUMS)
(cd V5 && cat backup/Scenes.part0{0,1,2,3} | tar --zstd -xf - && sha256sum -c SHA256SUMS)
mkdir -p V5/qa
export V5_CACHE=/dev/shm/midnight5
```

Open individual scenes in Blender. Filenames inherit the master map in v3/plan.py. One-based local frame equals master index minus offset plus one. Contact shares the footfall clock and starts on local 30. The 1,800-frame master ends with six black frames. This deliverable is a selection of excerpts. The shared comparison sound is V5. No caption timing changes. The revised memorial caption sits below the picture. Keep this placement for the next assembly.

## Reproduce only as needed

Use a fresh V5_CACHE after modifying a scene. With the V4 MP4, memory PNGs and saved V5 scenes in place, run the following from production. Never point output at an approved source. Review uses Blender Workbench except for the existing memorial. The iris proxy only runs for Workbench. The saved production scenes use their actual shader eyes. The four Cycles frames are 540 × 960 reference stills.

```bash
run-bpy midnight/v5/direct.py render lane latch one footfall contact two mother tell ask yes answer human
python midnight/v5/review.py
python midnight/v5/verify.py
run-bpy midnight/v5/stills.py lane contact mother ask
OPENBLAS_NUM_THREADS=1 run-bpy midnight/v5/contact.py lane latch one footfall contact two mother
OPENBLAS_NUM_THREADS=1 run-bpy midnight/v5/clearance.py
run-bpy midnight/v5/posecheck.py
```

Only to rebuild from the V4 copies in a separate workspace, create empty V5/scenes and V5/qa directories. Run direct.py with save in place of render and append grip vigil shut threshold plea grief. Use sync.py with the original V4 WAVs to rebuild foley and mix. Workbench frame numbers are genuine samples. The three comparison ranges are 180–361, 90–179 plus 633–913 plus 1050–1187, and 1260–1721 inclusive. Preserve all ranges on the original production clock.

## Scope of evidence

Every included position was checked for camera and pose steps and frame differences. The lane check uses planted ankle movement, a terrain ray and a cottage boundary. Bedroom checks use evaluated hands and clothing against the quilt, head and hair extent, and vertex probes for nearby furniture. The morning checks cover hand and torso intersections, foot positions and evaluated mouth motion. These are targeted tests. They cannot rule out every collision or establish subjective speech accuracy, texture stability under full cinematic lighting or creative approval.
