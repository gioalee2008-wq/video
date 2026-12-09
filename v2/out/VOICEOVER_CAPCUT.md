# Ep.01 "Midnight": narration script and CapCut voice-over guide

No text-to-speech engine is installed in this cloud environment, and no paid TTS was used. The delivered sound track (`ep01_*.mp4`) has only synthesized SFX and no music. The ambience is ducked under both dialogue windows. Line 2's window has no competing effects (only the heartbeat and a low riser). Line 1 deliberately plays over the story beats of the clock flip, the gasp and the start of the door creak, which are short transients and won't mask a voice.

## Script and timing

| # | in → out (s) | frames | speaker / direction | line |
|---|---|---|---|---|
| 1 | 1.05 → 3.20 | 32–96 | **NARRATOR**: calm, low, close to the mic; not "trailer voice"; slight pause at the ellipsis | "In this town… never open your eyes at midnight." |
| 2 | 7.65 → 9.35 | 230–281 | **THE COUNTER**: gentle, warm female voice, mother-like and intimate, almost a whisper; it must sound *kind*, which is the horror | "Sweetheart… open your eyes." |

The picture already shows the captions (burned-in version) in the safe area: centred, low in the frame but above the app UI, clear of the bottom 20 % (the caption block sits at about 68–77 % of the height) and the right-hand button column.

## Sound events (for reference when editing)

These match `SOUND` in `episodes/ep01_midnight.py`. Times are in seconds, shown at (frame − 1) / 30.

- 0.47: head snap toward the camera (bone crack)
- 1.33: clock flips 11:59 → 12:00 (double click)
- 1.87: the boy's gasp, then the blanket pulled up (1.90–2.07)
- 2.63–3.30: door creak; 2.83: fingertips tap the door edge
- 3.70 / 3.90 / 4.33 / 4.67 / 5.03: footsteps on the floorboards
- 3.93–4.90: lamp flicker buzz
- 5.07–5.33: blanket crushed (fabric)
- 6.60: long fingers land on the pillow (breath held for ~0.6 s)
- 7.65–9.35: the Counter's line (no SFX in the window besides heartbeat and riser)
- 9.70: lunge (hiss + impact); 9.87: cut to black, ring-out

## CapCut steps (iPhone, CapCut Pro)

1. Open CapCut → **New project** → pick `ep01_clean.mp4` (the version without burned captions). If you'd rather keep the captions, use `ep01_captions.mp4`.
2. **Narrator.** Tap **Text** → **Add text**, type line 1, then tap **Text to speech**. Choose a calm, low narrator voice (try several and pick the least "announcer"-like one). Tap ✓. CapCut adds an audio clip.
   - Drag the audio clip so it starts at **00:01.05** (pinch the timeline to zoom in to the frame).
   - If it runs past 3.20 s, select the clip → **Speed** about 1.1×, or trim the pause.
   - Delete the text layer if you use the burned-caption video (otherwise captions appear twice). Or keep the text, use the clean video, and style it yourself.
3. **The Counter.** Same steps with line 2: choose a soft, warm **female** voice, start it at **00:07.65**, and keep it ending by about 9.35 s.
   - Select the clip → **Volume** about 80 % → **Voice effects** (optional): a very light *Reverb* or *Echo* (low mix) makes it sit "in the room". Avoid robot or monster effects: the kind voice is the scare.
4. **Recording yourself instead** (often scarier): tap **Audio → Voiceover**, hold the iPhone about 15 cm away, and whisper line 2 slowly. Record each line separately and place it at the same timestamps.
5. **Mix.** Select the original video's audio → **Volume** 100 %. Voices should sit about 2–4 dB above the effects; CapCut's **Enhance voice** can help.
6. **Export:** 1080p, 30 fps, "Recommended" bitrate. Leave the last 0.13 s of black and the ring-out at the end: the cut to black is the punchline.

## Alternative: free TTS on a computer (not tested here)

If a computer is ever available, open-source offline TTS (for example Piper) can render both lines for free. This was **not tested** in this project.
