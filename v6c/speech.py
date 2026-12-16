"""Check the actual V5 mouth tracks against the preserved recording clock, read only."""
import bpy,csv,os,json,hashlib
from pathlib import Path
C=Path(os.environ.get('V6C','/dev/shm/midnight6c'))
I=Path(__file__).resolve().parents[2]/'Integrated'
cues=json.loads((C/'audio/cues.json').read_text())
parts=[r for r in cues if r['role'] in ('Boy','Father')]
shots=[r for r in csv.DictReader(open(C/'qa/timeline.csv')) if r['shot'] in ('tell','ask','yes','answer','human')]
assert len(parts)==len(shots)==5
with open(C/'qa/acting.csv','w') as f:
 w=csv.writer(f);w.writerow(['shot','index','speaker','offset_seconds','boy_jaw','father_open'])
 for row,cue in zip(shots,parts):
  name=row['shot'];path=I/'scenes'/(name+'.blend')
  assert hashlib.sha256(path.read_bytes()).hexdigest()==row['scene_sha256']
  bpy.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
  s=bpy.context.scene;boy=s.objects['Acting V2 • Face'];dad=s.objects['mouth'].data.shape_keys.key_blocks['open']
  frames=[];off=[]
  for i in range(int(row['start']),int(row['stop_exclusive'])):
   s.frame_set(i-int(row['start'])+1)
   a,b=boy['jaw'],dad.value
   if cue['role']=='Boy':v,o=a,b
   else:v,o=b,a
   if v>.02:frames.append(i)
   off.append(o)
   w.writerow([name,i,cue['role'],round(i/30-cue['start'],4),round(a,5),round(b,5)])
  print(name, 'active',len(frames),round(frames[0]/30-cue['start'],3),round(frames[-1]/30-cue['end'],3),'listener',min(off),max(off),flush=True)
