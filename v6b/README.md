# MIDNIGHT V6B • Review overlay

Base 114bb400175b0dc10f1841fe74279ff8f77df4a9 on the V6A branch. This is a 33.4 s creative review of the opening through the imitation. It preserves the V6A clock, synthetic timing narration, dialogue, music and ending. Fiction inspired by Georgian folklore. Private noncommercial evaluation only.

## Restore

Keep the V6A screening backup and its V5 parents. The private V6B download includes grip, lane, threshold and one, the new stereo foley layer, a mix, a cue list and SHA256SUMS. Use the three V6B parts and CHECKSUMS in the same directory. Work on copies. Example with Bash and the existing production tools follows.

```bash
set -eo pipefail
source /workspace/.tools/activate.sh
export V6A=/dev/shm/midnight6a
export V6B=/dev/shm/v6b-new
mkdir "$V6B"
sha256sum -c CHECKSUMS
cat V6B.part0[0-2] | zstd -dc | tar -xf - -C "$V6B"
(cd "$V6B" && sha256sum -c SHA256SUMS)
cd /workspace/production
```

Each .blend opens independently with the installed Blender 5.3.1 runtime. All four use local frame 1 for their first visible pose. The onsets are 0, 180, 549 and 633 in global zero-based frames. The torso and limbs behind the door stay off camera. The door shot uses an articulated insert. The bed shots use a camera-invisible 3D caster and a focused light in Cycles. Workbench displays an approximate matching projection. Both preserve the approved hand shape. The V6A gate stays hidden in the lane copy. The foreground porch rail leaves the cottage visible.

## Reproduce

Use a fresh V6B path for any rebuild. Run revise.py build with the named shots only when regenerating scene copies is necessary. The saved files are sufficient for rendering. Do not leave an older frame cache in the output folder after changing its scene. The editor reads V6A's verified still sequences and frame manifest plus its V5 cache for unchanged sections. Restore those via the V6A instructions. No raw intermediate movie files are required.

```bash
export OPENBLAS_NUM_THREADS=1
run-bpy midnight/v6b/revise.py render grip lane threshold one
run-bpy midnight/v6b/proofs.py grip lane threshold
V6A="$V6B" run-bpy midnight/v6a/handcheck.py
bash midnight/v6b/check.sh
python midnight/v6b/mix.py
python midnight/v6b/cut.py motion comparison preview
python midnight/v6b/audit.py
```

The footage uses 420 revised and 582 reused positions at 30 fps. The comparison pairs are global half-open ranges 0–97, 164–439 and 509–697. Cycles proofs use 15 consecutive positions each from frames 13, 238 and 588. The motion reel has no padding or slow motion. The local player can loop it. The program trims sound at excerpt edges with 5 ms fades. There are 1,600 audio samples per frame at 48 kHz. The V6A mix is unchanged from frame 697 until the end. No final-resolution rendering or paid services are part of this overlay.

The combined private archive SHA-256 is 6758a46030b9d9a7bb2cadf402d0c6a761b2acf89b1515019ea5a3edd28b2e49. OVERLAY.sha256 holds the individual hashes. GitHub carries code and verification data only because it is public. The private screening repository stores the source media. The doorway proof gets a fixed shadow lift during video encoding. This does not affect the saved lights in the Blender file.
