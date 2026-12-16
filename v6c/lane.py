"""Cut on weight transfer to the lower limbs. Retain the same walk in world space."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from door import *
start=282
if "render" in sys.argv:
 editorial.root=editorial.V=C;editorial.configure=lambda s,n:config(s,"lane")
 editorial.offset=lambda n:180
 editorial.render_shot("passage",start,362)
 sys.exit(0)
s=open_scene(B/'scenes/lane.blend')
camera(s,(.17,7.13,.505),(2.07,10.62,.635),49,(.26,-.15,-.09),(-.86,-.62,-.01))
# Move existing camera handles to the cut point. One curve across the entire insert.
for fc in s.camera.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
 fc.keyframe_points[0].co.x=start-180+1
 fc.update()
s.frame_set(start-180+1)
if 'save' in sys.argv:
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(C/'scenes/passage.blend'),compress=True)
if 'test' in sys.argv:
 config(s,'lane')
 for f in (103,116,137,147,165,182):
  s.frame_set(f);s.render.filepath=str(C/'qa'/f'walk-{f}.png');b.ops.render.render(write_still=True)
