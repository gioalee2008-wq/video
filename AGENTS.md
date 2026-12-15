# LEAN MODE

- Keep context focused on the task. Start with `rg --files`, `rg -n`, small line ranges and `git diff --stat`. Read relevant callers and checks. After a context reset, recover the goal, decisions and pending checks from the task and working tree.
- Run `.agents/rtk setup` once per Linux checkout. Use `.agents/rtk git status` and `.agents/rtk git log` for routine Git reads. Use `.agents/rtk test <command> [args...]` for noisy checks and `.agents/rtk err <command> [args...]` for Blender or FFmpeg commands whose expected output is diagnostic. Keep full reports and machine-readable output. Recover omitted details with `.agents/rtk recall <hash> --grep <pattern>` or inspect a raw log.
- Reuse existing code, platform features and installed dependencies. Choose the smallest complete change across affected callers. Use the repository's `ponytail` skill to review scope or complexity.
- V1 in `benchmark/` is frozen. Follow `v2/README.md` for V2. Start with focused, deterministic checks using fixed inputs or frame ranges. For Blender checks, use background mode and `--python-exit-code`. For FFmpeg decode checks, use `-nostdin`, a bounded frame count and the null muxer. Use existing clips or frames where they exercise the check.
- Preserve functionality, essential failure diagnostics and animation quality. Verify visible motion, timing and relevant interaction states when animation changes. Use the quality preset needed for the check and reserve expensive renders for work that requires them.


## MIDNIGHT film skill routing

Preserve the approved shot list, script, 16-cue dialogue timeline, native 3D cameras and suspense holds. For production, read blender-core plus only the relevant v2.0.0 specialist from /workspace/production/.agents/skills: blender-camera-framing, blender-lighting-lookdev, blender-compositing, blender-animation, blender-rendering, blender-video-editing or blender-pipeline-automation. Load other existing specialists only for a concrete task.

The six project-local editing skills are video-planning, ffmpeg-essentials, audio-mixing, captions-subtitles, vertical-shorts and platform-export under .agents/skills. Read only the skill relevant to the current milestone. Use supplied script/CSV/SRT; do not run generic story-rewrite, automatic crop, transcription, AI generation or word-highlighting recipes against approved production. Project instructions override generic pacing and marketing advice. Preserve original masters and write derived files separately. See TOOLCHAIN.md for pinned revision and known concat/export-helper limitations; explicitly enforce output pixel format and FPS when exporting.
