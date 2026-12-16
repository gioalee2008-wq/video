"""Render a bounded proof or an explicitly approved range. Never default to the episode."""
from pathlib import Path
import sys,os
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'midnight/v3'))
import render_capacity as rc
rc.V=P/'Integrated'
rc.CAPACITY_PRESETS.update(proof=(360,640,8,4,.13),delivery=(1080,1920,32,8,.065))
proof={'lane':(280,295),'mother':(851,863),'two':(757,769),'tell':(1324,1339)}
if __name__=='__main__':
 if sys.argv[1]=='proof':
  for n in sys.argv[2:]:rc.profile('proof',n,*proof[n],False)
 elif sys.argv[1]=='delivery' and os.getenv('MIDNIGHT_APPROVED')=='yes':
  n,lo,hi=sys.argv[2:]
  assert 0<int(hi)-int(lo)<=30 and n!='black'
  rc.profile('delivery',n,int(lo),int(hi),False)
 else:raise SystemExit('Specify proof shots or an approved range of up to 30 frames')
