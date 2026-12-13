# Midnight · animatic review

**60.00 seconds · 26 shots · 1,800 frames · 30 fps**
The 1080×1920 export upscales the 270×480 Cycles animatic and adds captions at delivery size. Five updated stills come from those preview frames. The memorial still retains its original 540×960 render. This is the approval cut.

- Revised 11 shots from `ee14528` at preview quality. The opening lunge and the boy's recoil replace the title. The visitor's stare and smile return on the father, whose shadow moves independently on “One less.” Checked the action, caption clearance and final six black frames.
- Reused all 172 source poses from the other 15 shots. Copied complete video groups where possible. Only the revised sequences and adjacent frames sharing a compression group needed encoding. All 2,814 original AAC packets and their timestamps match in each export.
- Both MP4s passed full FFmpeg decode, duration, frame count and fast-start checks. H.264 High 4.1, 4:2:0, AAC-LC stereo at 48 kHz. Phone export measured −14.8 LUFS integrated and −1.8 dB true peak. No physical iPhone playback test.
- All 31 caption cues match the script in sequence without overlaps. Kokoro voices include the visitor counting and the boy explaining what he heard. The separate 60-second M4A contains the effects without dialogue.
- The 341 poses use 3–12 samples of movement per second with optical flow between poses. Expect occasional softness on fast limbs and approximate mouth timing. Review the opening narration speed and the father's delivery before final rendering.

## Time and cost

Original pass at `ee14528` on two CPU cores without a GPU. The 270×480 poses at 3 samples per pixel averaged 4.23 seconds each under concurrent load. First to last retained pose took 12 minutes 41 seconds including revisions. Six 540×960 stills at 5 samples averaged 8.72 seconds each.

At that still rate, 1,794 individually rendered picture frames at 540×960 would take about 4.35 hours, plus compositing and encoding for 1080×1920. Allow roughly 4–6 hours for shot variation and motion blur. This estimate assumes the same available CPU and free tools. Additional spend so far and projected paid rendering fees are both $0. Final rendering awaits approval.
