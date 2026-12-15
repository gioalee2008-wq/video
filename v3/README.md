# MIDNIGHT V3 working checkpoint

This is a private review build in progress. The finished review does not exist yet. Open the sibling V3/report.md for current evidence. Keep the approved masters in MIDNIGHT_Recovered_Checkpoint_v2.zip unchanged. The archive is owner-only, and Free voice recordings are for private evaluation. Do not publish or monetize.

## Resume

Extract MIDNIGHT-V3.zip preserving the sibling midnight and V3 directories. Verify SHA256SUMS from the extraction root. Use the pinned bpy 5.3.1 runtime and FFmpeg documented in TOOLCHAIN.md. The archive includes scripts and production files. It excludes tool installations. Execute commands from midnight. In this Cloud workspace use the following activation.

```bash
source /workspace/.tools/activate.sh
cd /workspace/production/midnight
post=/workspace/.tools/midnight-post/bin/python
run-bpy v3/verify.py
"$post" v3/finish.py
```

Each Blender file has local one-based animation. The master frame manifest is zero-based, with inclusive shot ranges. The first bedside frame uses local frame 30 of contact.blend. Use the camera-bound markers on the approach. Do not rebuild scenes that already exist. The render command takes a scene name and optional global start and exclusive stop. For the next native camera and character samples, continue the existing sequences.

```bash
run-bpy v3/render.py lane 291 300
run-bpy v3/render.py contact 740 748
"$post" v3/pilot.py
"$post" v3/finish.py
```

Review extended samples at speed for shimmer, head turns, grip contact and the bedside reach before a full render. Use the actual 30 FPS. Evaluate changes to any render configuration with matching contiguous samples. Preserve the existing shot file and frames separately before changing a scene or render settings. Matching frame sidecars use the scene file hash, image hash, shot and local frame. Do not reuse frames across revisions.

After motion clearance and a sufficient render window, run the following. The batch runner resumes missing frames in shot order. Individual shots can also run independently. Use a single writer per frame. Frames 1794 through 1799 are a deliberate editorial cut to black at encode time.

```bash
run-bpy v3/render.py resume
"$post" v3/finish.py export
```

The encoder requires the complete native sequence and writes separate clean and captioned review MP4s. Check decoded motion, sound, caption layout, speech and hand contact through the full minute. Obtain human creative approval before considering any 1080 render.

## Source recovery

To rebuild only if necessary, extract the nested recovery archive into sibling recovered-assets and unpack MIDNIGHT_Updated_Dialogue.zip into its matching subfolder. Recover the raw kits in their matching subfolders for source checks. Run python v3/plan.py and the post Python on v3/audio_check.py. The recipe for a clean staging area requires V3/{audio,frames,scenes,qa} directories, v3/soundtrack.py with post Python, then run-bpy v3/render.py prepare followed by run-bpy v3/stage.py night footfall memory dawn. The memorial photograph is rendered from the project family setup and packed into the scene. The acting controls use per-frame band energy and envelope estimates. Manual speech and deformation review remains necessary. The current hand and foot shots reuse the recovered animation. Do not substitute old character rigs or generate fresh voices.

The private Cloud preview runs with python v3/preview.py on the configured owner-only port. Refresh the archive after additional changes with the post Python on v3/checkpoint.py. Never commit voice files, private scene transfers, diagnostic renders or credentials to the public repository.
