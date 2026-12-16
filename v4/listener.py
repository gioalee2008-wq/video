from pathlib import Path
W=Path(__file__).resolve().parents[2]/"V4"
import bpy as b
for n in ('ask','answer','human'):
 b.ops.wm.open_mainfile(filepath=str(W/'scenes'/(n+'.blend')),use_scripts=False)
 s=b.context.scene
 face=s.objects['Acting V2 • Face']
 for l in face.animation_data.action.layers:
  for strip in l.strips:
   for bag in strip.channelbags:
    for fc in bag.fcurves:
     if 'jaw' in fc.data_path or 'mouth_' in fc.data_path or 'viseme' in fc.data_path or 'seal' in fc.data_path:
      vals=[fc.evaluate(f) for f in range(1,s.frame_end+1)]
      print(n,fc.data_path,min(vals),max(vals))
