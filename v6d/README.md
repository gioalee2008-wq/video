# MIDNIGHT V6D • Creative lock review

Parent 5131cef4e22d1b527484560a88bd3725fc3d0543. Private noncommercial evaluation of fiction inspired by Georgian folklore. Review approval is pending. Keep the full-resolution render on hold.

## What changed

One recorded George performance replaces the opening guide. The 50 words run 19.52 s at the recorded speed. The first 12 caption timings follow the take. Preserve the remaining 12 subtitle entries, including the split memorial line. Dialogue stays sample-exact after 21 s and the lossless mix matches V6C from 28 s onward. The mix gives the quieter lines a lift and accents 13 movement events. The next count follows a 2.47 s pause.

The only changed picture sources are the 138 frames at indices 1050 through 1187. A copy of the memorial scene removes the date object. The packed portrait, MOM lettering transform and camera match the original. The Blender script checks these after reopening. All other source images and the original scene files are preserved.

## Restore the private edit

This repository holds code and technical checks only. Keep recordings and scenes private. Restore the earlier production files and caches as described in ../v6c/README.md. Keep the V6C mix, the V6A dialogue WAV and the corresponding V6C/qa/episode.csv and timeline.csv in the production workspace. If regenerating missing PNGs, first run the V6C scene checks and export in a clean recovery workspace, then use its matching fresh CSV files there. Fresh PNG metadata may differ. Do not overwrite the approved source manifests.

The private screening repository stores the delta in source/v6d outside the published directory at revision 977088a892704a32997d66c5512e0085c53fd769. Point DELTA at that folder. Keep the default V6A, V6B and V6C cache paths or export their restored equivalents. In a fresh production workspace run the following.

```bash
set -eo pipefail
source /workspace/.tools/activate.sh
cd /workspace/production
(cd "${DELTA:?Set DELTA to the private V6D source folder}" && sha256sum -c SHA256SUMS)
export V6D="$(mktemp -d /dev/shm/midnight6d.XXXXXXXX)"
mkdir "$V6D/audio"
cp "$DELTA"/{George.mp3,words.json} "$V6D/audio/"
cp -r "$DELTA/scenes" "$V6D/"
run-bpy midnight/v6d/memorial.py
python midnight/v6d/finish.py
sha256sum "$V6D"/review/* "$V6D/audio/mix.flac"
```

The review, editable subtitles and frame records are under review and qa in the new folder. Compare against verification.json. The scripts make no network calls. The original V6D render used bpy 5.3.1, Cycles for the memorial, the existing mixed editorial pipeline and FFmpeg. The output is native 360 × 640, with 1,794 animated frames plus six black frames at 30 fps. No upscaling or interpolation.

Full decode, timestamps, source hashes, caption bounds, dialogue preservation, loudness and audio correlation were checked. Visual review used sampled frames and listening used segments. Continuous viewing, device playback and final lighting approval remain open.
