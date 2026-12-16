# MIDNIGHT V6A · Creative review

Parent e8e93d7404dee498291c979b9d9dc29dd6c08620. Fiction inspired by Georgian folklore. The date and location are part of the supplied story premise. The project makes no claim of a proven supernatural event. Private noncommercial evaluation only. George is the intended final narrator. No further voice work or final rendering is authorized at this stage.

## Recover

Preserve the Integrated V5 installation and source materials described in integration/README.md. This checkpoint is an overlay. It contains eight separate, editable Blender files and a 60-second sound session with dialogue, FX, score, mix, timed captions and an event list. The V5 camera clock stays unchanged. Four unchanged shots in the review use the existing verified V5 frames. The second half of the film stays in V5.

Keep all media private. Get the four recovery volumes and CHECKSUMS from the V6A screening page. In the download folder, choose a fresh working location and run the following.

```bash
source /workspace/.tools/activate.sh
export V6A=/dev/shm/midnight6a-restored
mkdir "$V6A" || exit 1
sha256sum -c CHECKSUMS || exit 1
cat V6A.part0[0-3] | zstd -dc | tar -xf - -C "$V6A"
(cd "$V6A" && sha256sum -c SHA256SUMS)
cd /workspace/production
```

The concatenated tar.zst SHA-256 is 62ae6b195ff62e4585c5e436868010229515358590fefdbbe1ab1ff6374198ba.

Open a copy of any restored scene in Blender 5.3.1. Frame indices in the manifest are global and zero based. Local frames are one based. The contact angle begins at local 30. The gate is shot dressing. The door insert and the moving wall silhouette use weighted hand copies on their own pivots. The silhouette is art directed. The doorway is an insert, with no offscreen full-body solve. The imitation uses the existing post and a darkened local copy of the skin shader.

## Reproduce the review only

Use the verified Python, FFmpeg, bpy and V5 caches. Check the private V5 scenes and frame hashes against Integrated/qa. For a new variant, use a fresh V6A directory. Run voice.py then sound.py with Python first to recreate the local Flite guide if required. Only use director.py build save with the shot names in a fresh variant. Restored shots are already built. Invalidate changed caches before rendering a revision.

```bash
names="grip latch lane threshold one footfall contact mother"
run-bpy midnight/v6a/director.py render $names
run-bpy midnight/v6a/check.py $names
run-bpy midnight/v6a/check.py clearance
run-bpy midnight/v6a/check.py camera
run-bpy midnight/v6a/handcheck.py
run-bpy midnight/v6a/touch.py
run-bpy midnight/v6a/cinema.py grip lane threshold contact mother
python midnight/v6a/edit.py
python midnight/v6a/audit.py
```

The editor reads the original V5 sources for the before excerpts, the new renders and the verified V5 vigil, shut, two and plea caches. If a cache is missing restore it per the V5 integration instructions. The script stops on a V5 hash mismatch. Workbench motion is native 360 × 640 at 30 fps. Cycles stills are 450 × 800 at 12 samples maximum. The paired excerpts have different lengths. V5 ends before the exposed face, while V6A plays through the imitation. The combined edit presents three V5 extracts, then one continuous V6A passage starting at 17.633 s. No complete episode render is part of this checkpoint.
