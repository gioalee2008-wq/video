"""Resumable, native Cycles tests. Select only the frames of each action."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from revise import *
import render_capacity as rc
rc.V=B
rc.CAPACITY_PRESETS['motion']=(288,512,8,4,.12)
for n,idx in [('lane',238),('grip',13),('threshold',588)]:
 if n in sys.argv:
  rc.profile('motion',n,idx,idx+(1 if 'pilot' in sys.argv else 15),False)
