"""Paired six-frame render border isolating the wet highlight. No output enters the edit."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from picture import *
s=open_scene(I/'scenes/lane.blend')
r=s.render;r.resolution_x=360;r.resolution_y=640
r.use_border=True;r.use_crop_to_border=True
r.border_min_x=18/360;r.border_max_x=171/360;r.border_min_y=50/640;r.border_max_y=190/640
r.use_compositing=False
for i in range(280,286):
 s.frame_set(i-offset('lane')+1)
 for cap,minimum,threshold in [(8,4,.13),(32,8,.065)]:
  s.cycles.samples=cap;s.cycles.use_adaptive_sampling=True
  s.cycles.adaptive_min_samples=minimum;s.cycles.adaptive_threshold=threshold
  path=I/'qa'/f'road-{cap}-{i}.png'
  if path.exists():continue
  r.filepath=str(path)
  b.ops.render.render(write_still=True)
