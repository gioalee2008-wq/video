# Midnight · animatic review

**60.00 seconds · 26 shots · 1,800 frames · 30 fps**
The 1080×1920 export upscales the 270×480 Cycles animatic and adds captions at delivery size. Six stills were rendered separately at 540×960. This is the approval cut.

- Reviewed the complete sequence at one-second intervals and checked key movements more closely. Adjusted doorway clearance, clock framing, the near-open eyes, morning blocking and the final horned shadow. Added poses for the run, nod and approach. The whisper ends at 59.72 seconds. The last six frames cut to black and silence.
- Both MP4s passed full FFmpeg decode, duration, frame count and fast-start checks. H.264 High 4.1, 4:2:0, AAC-LC stereo at 48 kHz. Phone export measured −14.8 LUFS integrated and −1.8 dB true peak. No physical iPhone playback test.
- All 31 caption cues match the script in sequence without overlaps. Kokoro voices include the visitor counting and the boy explaining what he heard. The separate 60-second M4A contains the effects without dialogue.
- The 325 poses use 3–12 samples of movement per second with optical flow between poses. Expect occasional softness on fast limbs and approximate mouth timing. Review the opening narration speed and the father's delivery before final rendering.

## Time and cost

Two CPU cores, no GPU. The 270×480 poses at 3 samples per pixel averaged 4.23 seconds each under concurrent load. First to last retained pose took 12 minutes 41 seconds including revisions. Six 540×960 stills at 5 samples averaged 8.72 seconds each.

At that still rate, 1,794 individually rendered picture frames at 540×960 would take about 4.35 hours, plus compositing and encoding for 1080×1920. Allow roughly 4–6 hours for shot variation and motion blur. This estimate assumes the same available CPU and free tools. Additional spend so far and projected paid rendering fees are both $0. Final rendering awaits approval.
