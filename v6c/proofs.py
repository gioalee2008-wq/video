"""Extend verified V6B lights and animation to complete two-second ranges."""
from pathlib import Path
import os,sys,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6b'))
from revise import B
import render_capacity as rc
C=Path(os.getenv('V6C','/dev/shm/midnight6c'))
rc.V=C
rc.CAPACITY_PRESETS['motion']=(288,512,8,4,.12)
for n,i in [('grip',0),('lane',208),('threshold',560)]:
 if n not in sys.argv:continue
 if n!='threshold':
  target=C/'scenes'/(n+'.blend')
  if not target.exists():target.symlink_to(B/'scenes'/target.name)
  cache=C/'optimization/motion'/n
  if not cache.exists() and (B/'optimization/motion'/n).is_dir():shutil.copytree(B/'optimization/motion'/n,cache)
 rc.profile('motion',n,i,i+60,False)
