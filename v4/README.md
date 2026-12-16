# MIDNIGHT V4 private screening

Derived from 39f1b63, dc6d063 and b6ecb7a. The GitHub repository is public. Keep audio, scene binaries, renders and private backups out of this checkout. The review Site's v4 directory holds an independent copy of the complete 20-shot source set and the lossless mix, stems, original dry audio, SRT and cue map. The four parts are consecutive bytes of one tar.zst, beginning with part00. The cmp and restore checks use a clean destination.

## Resume the saved edit

Start in /workspace/production or an equivalent folder with this checkout named midnight. Source /workspace/.tools/activate.sh. The required runtime is bpy 5.3.1 with its bundled modules, existing host Python with Pillow, SciPy and NumPy, GNU tar, zstd and FFmpeg with libass, libx264 and AAC.

Extract the review site's private recovery files into a new V4 folder preserving backup/ and placing the FLACs, CSV and SRT at its root. Check backup/CHECKSUMS before extracting. Keep previous versions separate.

```bash
cd V4
sha256sum -c backup/CHECKSUMS
cat backup/Scenes.part0{0,1,2,3} | tar --zstd -xf -
mkdir -p audio editorial/frames qa
cp *.flac Dialogue_Timing.csv Dialogue.srt audio/
for track in Mix Dialogue Dry Effects Music; do
  ffmpeg -n -v error -i "$track.flac" -c:a pcm_s24le "audio/$track.wav"
done
cd ..
run-bpy midnight/v4/build.py render grip latch lane vigil shut threshold one footfall contact two mother plea memory grief tell ask yes answer human shadow
python midnight/v4/export.py
```

Shots have local one-based frames. The global map is zero-based. Contact begins on local frame 30. Use the frame ranges in shots.csv. The last six frames are intentionally black. grade.py applies only a display transform to Workbench frames. The memorial and shadow retain Cycles. Use empty frame directories after scene edits. Existing complete frames are skipped for interrupted jobs. Saved scenes retain the V3 cinematic settings. Any native 1080 render requires review approval.

## Rebuilding only if necessary

For a new revision from scratch, retain the complete original V3 checkpoint, including its packed portrait source, plus V3 editorial PNGs for memory and shadow. Use an empty V4 destination with scenes/, audio/, qa/ and editorial/frames/. Generate the table with sculta eval --strict midnight/v4/table.pipe --out V4/table.obj. Invoke build.py with save instead of render and the same shot names. sound.py creates the new audio from V3/audio. It only alters creature samples in the dialogue track. The reported V4 was saved as a separate set of Blender files. It is unnecessary to run those steps to open it.

check.py lane contact mother footfall evaluates the exposed visitor shots. inspect_acting.py samples nighttime holds and evaluates the two morning characters. listener.py records the fixed listening pose. cinema.py answer mother contact lane and cinema.py motion are bounded Cycles comparisons. The 12-frame motion sample begins at master 1327. compare.py builds the 182-frame side-by-side. verify.py checks original V3 inputs, scene and image hashes, output sound, captions input, comparison lengths and six black frames in the production workspace. See the private verification package for the CSVs, measurements, sample images and limits.
