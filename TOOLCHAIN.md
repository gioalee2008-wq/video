# AI and 3D production toolchain

## Initial setup state (superseded by recovery results below)

Environment inspected in `/workspace`. The workspace contains no project repository. GitHub access failed through the configured proxy (`Failed to connect to proxy port 8080`), so official releases, checksums, and install scripts could not be obtained or inspected. Do not treat the requested tools as installed.

| Tool | Requested version | State and location |
| --- | --- | --- |
| Ponytail | official Codex plugin or local skill | Not installed; official repository inaccessible |
| RTK OSS | 1.3.0 | Not installed; official release and checksum inaccessible |
| Blender Agent Skills | v2.0.0 | Not installed; official repository inaccessible |
| Sculta | v0.4.7 | Not installed; official release inaccessible |
| Blender | 5.3.1 preferred | Existing `/usr/bin/blender` is 4.3.2; preserved |
| ElevenLabs | Free plan | No installed connector found; plugin directory search returned no ElevenLabs plugin; authentication unverified |

## Activation and verification

Blender: invoke `/usr/bin/blender -b -noaudio`. Version 4.3.2 was verified by `blender --version` and by importing `bpy` in background mode. Further production tests are pending Sculta availability.

When official GitHub access is restored, inspect each repository's release documentation and install scripts, pin the requested tag, verify release checksums where published, install under `/workspace/.tools` or `/workspace/.agents/skills`, and record exact paths and hashes here. Check native architecture before selecting binaries. Configure RTK as an optional wrapper so raw commands remain available for complete diagnostics. Verify real execution before marking each tool active. For Sculta, test geometry generation, strict checks, preview, GLB export, and Blender import. Then test Blender materials, rigging, keyframes, rendering, and save/reopen.

ElevenLabs: connect through the official ElevenLabs connector if it becomes available in the plugin directory; complete authorization personally in its official connection flow. Stay on the Free plan and avoid generating audio during setup.

## Production method

Follow `AGENTS.md`. Sculta is the primary modeling tool; Blender is the primary rigging, motion, material, lighting, and final rendering tool once both are verified.

## Cost

Additional cost so far: $0.


## Installation recovery — verified current state

Official sources became reachable outside the command sandbox using approved command escalation. Inside the sandbox, github.com, api.github.com, pypi.org, download.blender.org, registry.npmjs.org and index.crates.io all returned HTTP 000 / curl exit 7: `Failed to connect to proxy port 8080 ... Could not connect to server`. Outside it, official GitHub source/release downloads, PyPI, npm registry and crates index worked. `https://download.blender.org/release/Blender5.3/` returned HTTP 403 Forbidden, so the official PyPI bpy runtime was used. No repeated download loop was used.

| Component | Installed version and location | Verification |
| --- | --- | --- |
| Ponytail | v5.4.0; `production/.agents/skills/ponytail` | Official tagged skill read and applied in recovery; persistent activation instruction added to AGENTS.md. This is a prompt skill, not an executable plugin. |
| RTK OSS | 1.3.0; `.tools/rtk/rtk` | Version execution, real `rtk ls`, tracking and rewrite check passed; 28 input tokens to 5 output tokens in that sample. Official Codex init created RTK.md, AGENTS.md reference and `.codex/hooks.json` in production. Automatic live hook activation pending new session and host trust. |
| Blender Agent Skills | v2.0.0; `production/.agents/skills/blender-*` | Official installer inspected in full before execution; all 32 specialist/core skills installed, load on demand. Official `env_report.py` executed with bpy 5.3.1 and returned `ok:true`. Individual specialist operations are not all tested. |
| Sculta | v0.4.7; `.tools/sculta/sculta` and `sculta-mcp`; skill in production | Native CLI executed. Strict box generation and critique passed: watertight, zero nonmanifold/boundary edges, volume 6, dimensions 1×2×3 metres. PNG preview and GLB exported. Blender imports verified dimensions, eight unique positions, twelve triangles, and red material. MCP server activation not tested. |
| bpy | 5.3.1; `.tools/bpy531` Python 3.13 venv | Import, Sculta GLB import, material, dimensions/geometry, armature skin deformation, keyframes, CPU Cycles PNG rendering, save and reopen passed. |
| Blender fallback | 4.3.2; `/usr/bin/blender` | Same smoke test passed with denoising disabled. Installation preserved. |

### Official sources and integrity

- Ponytail: https://github.com/DietrichGebert/ponytail tag v5.4.0, archive commit prefix `4b36f09`.
- Blender skills: https://github.com/EL4CTEO/blender-skills tag v2.0.0, archive commit prefix `4f39969`.
- Sculta: https://github.com/wrong-nebula/sculta tag v0.4.7, archive commit prefix `72f85d5`.
- RTK: https://github.com/rtk-ai/rtk/releases/tag/v1.3.0.
- bpy: https://pypi.org/project/bpy/5.3.1/. Requires Python 3.13; initial Python 3.12 attempt was incompatible. Existing `/usr/bin/python3.13` used instead. Installation log records resolved dependencies.

Release SHA-256 values verified against official published checksum files before extraction:

- RTK `rtk-oss-x86_64-unknown-linux-musl.tar.gz`: `e24a74d05cc66fe7e4eaa31421198314bbb68ad434570141808c58ee2bf4035a`.
- Sculta `sculta-linux-x86_64-musl.tar.gz`: `6372c368ff2fd2c5525d400ef1746ea8765617c0c0f701809933027d6d107f29`.

Archives and checksum files are retained in `.tools/downloads`. Official source snapshots and documentation are in `.tools/sources`. Source-only skill releases had no published checksum assets; they were fetched from official tagged GitHub archives. Native binaries were installed directly without running remote install scripts. The bpy package was installed from official PyPI by uv, not a third-party shell installer.

### Reuse and activation

```bash
cd /workspace/production
source /workspace/.tools/activate.sh
rtk --version
sculta version
run-bpy /workspace/production/.agents/skills/blender-core/scripts/env_report.py --limit 2
run-bpy /workspace/.tools/evidence/blender-smoke.py
```

Open a new Codex session rooted at `/workspace/production` for skill discovery. Trust the RTK project hook when Codex asks; current session hook interception is not claimed. Manual RTK commands already work. Raw commands and `rtk bypass` preserve full diagnostics. State and tracking are redirected to project-local `.tools/state` by activate.sh; no Codex permission weakening was needed.

`run-bpy` imports bpy before adding its bundled modules, then executes the requested Python script. Use it for standalone specialist scripts. The skills' native `run_in_blender.py` launcher still selects the system fallback unless BLENDER_EXE points to a real compatible Blender executable; do not point it at run-bpy. No Blender 5.3.1 desktop/native executable was installed. GPU rendering is unverified; CPU rendering passed. A primitive smoke test does not validate character production quality.

### Evidence

`.tools/evidence` contains `sculta-test.json`, `smoke.sculta`, `smoke.glb`, `sculta-preview.png`, `blender-preview.png`, `smoke.blend`, `blender-smoke.py`, both runtime test logs/results, `skills-env.json`, RTK execution/rewrite/savings evidence, and package installation logs. The initial imported vertex-count assertion was corrected to count unique positions because glTF splits vertices at face normals. Fallback denoising was disabled after its build reported missing OpenImageDenoise support; rerun passed.

ElevenLabs is deferred as requested. Total additional spending: **$0**. No paid APIs, purchases or subscriptions.


## Film production skills setup — current

LEAN MODE and Ponytail v5.4.0 applied for this setup. Manual RTK OSS 1.3.0 execution verified; automatic host hook interception remains unverified. All original production input hashes remain unchanged. No episode integration, new 3D footage rendering, audio synthesis or ElevenLabs request was performed. Additional cost: $0; ElevenLabs credits: 0.

### Existing Blender Agent Skills

Version **2.0.0** preserved at `/workspace/production/.agents/skills`. The production routing allowlist is `blender-core` plus the specialist needed for the current shot/milestone:

| Specialist | Production use |
| --- | --- |
| blender-camera-framing | Natural camera positioning, safe areas, framing across motion |
| blender-lighting-lookdev | Motivated lighting and silhouette readability |
| blender-compositing | Exposure, restrained bloom, grading and compositing |
| blender-animation | Existing rigs, keyframes, action slots and NLA |
| blender-rendering | Sampling, native resolution and frame output |
| blender-video-editing | Shot assembly in headless VSE; live feature tracking requires a UI |
| blender-pipeline-automation | Focused batch/checkpoint jobs in separate processes |

Other already installed Blender specialists remain available when a specific task needs them; they are not loaded by this routing policy. Nothing was upgraded, removed or replaced. `env_report.py` executed against bpy 5.3.1 successfully without rendering. Full operations of all seven specialists were not individually tested during setup.

### Additional editing skills

Official source: https://github.com/iamaanahmad/agents-video-editing-skills

Package metadata: **0.1.0**. Exact pinned commit: **46b6dc3e4f8a5e2104d18ac13190d0d8a2fea932**. Source checkout is detached at that revision in `/workspace/.tools/sources/agents-video-editing-skills`. License: MIT; inspected LICENSE and NOTICE.md are preserved in `recovery/film-skills/` in the project repository, including upstream attribution.

Installed only `video-planning`, `ffmpeg-essentials`, `audio-mixing`, `captions-subtitles`, `vertical-shorts`, and `platform-export` into `/workspace/production/midnight/.agents/skills`. Selected SKILL.md files, Python installer/shared parser, README and export helper were inspected before execution. Official Python installer was used with `--only` after a dry run, without `--rules` or npm. Installed contents were checked byte-for-byte against the pinned source. License/notice apply to these copied files. No unrelated skill or external AI service was installed; no new package dependency was required.

Reproduce installation from the pinned source:

```sh
python /workspace/.tools/sources/agents-video-editing-skills/scripts/install.py --agent codex --project /workspace/production/midnight --only video-planning,ffmpeg-essentials,audio-mixing,captions-subtitles,vertical-shorts,platform-export
```

### Activation and editorial rules

Work from `/workspace/production/midnight`; source `/workspace/.tools/activate.sh`. Open/reload a Codex session there for automatic discovery of the six project skills; in this session read the relevant `.agents/skills/<name>/SKILL.md` explicitly when needed. Blender specialists live in the parent project skill directory; read their exact paths on demand. There is no runtime daemon or global activation step for these prompt skills. `AGENTS.md` records the routing rules.

MIDNIGHT's approved script, 16-cue dialogue timing, 60-second shot structure, natural 3D cameras, suspense holds and independent shadow reveal override generic tutorial advice. Use video-planning to audit the existing shot list, not rewrite it. Reuse the supplied CSV/SRT; do not transcribe or regenerate approved speech. Use vertical-shorts for safe-area checks, not automatic cropping, digital zooms, or new word-highlight styling. Keep the editorial-driven shot workflow. Never mistake encoded dimensions/FPS for native rendered resolution/motion samples.

### Compatibility checks and limits

Environment: FFmpeg/ffprobe **7.1.5**, host Python **3.12.14**, bpy **5.3.1** on Python **3.13.5**. The new export helper uses Python standard library and FFmpeg, independently of Blender; it does not alter Blender's API or install a new editor. Verification is in `recovery/film-skills/verification.json`, `export-dry-run.txt`, and `blender-env.log`:

- Official platform-export helper ran in dry-run mode against the historical 60-second MP4 and produced a vertical export command. No full episode export was executed.
- A **0.3-second transcode of existing historical footage**, using the supplied approved SRT and explicit final codec flags, passed subtitle rendering, 1080×1920 fit/pad and libx264/AAC encoding. ffprobe confirmed H.264, yuv420p, 30 FPS and 48 kHz AAC. This temporary diagnostic is in `.tools/evidence/film-skills`, not an episode deliverable or newly rendered 3D footage.
- A **one-second filter check** using existing approved dialogue and existing procedural effects passed sidechaincompress, amix and loudnorm into the null sink. No processed audio file was generated or saved. This verifies filter execution, not subjective mix quality or full-program loudness.
- Approved original sizes/checksums were rechecked. No new listening, full-video motion review or physical iPhone playback test is claimed.

The upstream `ffmpeg-essentials` mixed-input concat example defines normalized `[v0]`/`[v1]` streams but fails to feed them into concat; do not copy that graph. Validate a corrected graph for actual input streams when needed. `platform-export`'s helper does not explicitly enforce yuv420p or 30 FPS and uses `-y` for derived outputs; reviewed project export commands must explicitly enforce `-pix_fmt yuv420p`, intended FPS, native-source provenance and safe output paths. Its helper was dry-run tested, not treated as a complete final-quality pipeline. Upstream references to video-editing-router/video-qa are handled through our existing shot planning and targeted ffprobe checks; those additional skills were not installed. Whisper, MoviePy, Remotion and AI generation suggestions are optional examples and were not installed or used. Platform limits and safe-zone defaults are guidance, not verified current platform policies. MIT licensing of these skills does not resolve ElevenLabs audio publication rights.
