import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from picture import *
from mathutils.bvhtree import BVHTree
import csv
def tree(ob):
 ev=ob.evaluated_get(dg)
 return BVHTree.FromPolygons([ev.matrix_world@v.co for v in ev.data.vertices],[p.vertices[:] for p in ev.data.polygons])
with open(I/'qa/speech.csv','w') as out:
 w=csv.writer(out)
 w.writerow(['shot','index','open','seal','width','height','hand_hits','wrist_step_mm','head_step_deg','feet_mm','dad_jaw'])
 for n in ('tell','yes'):
  s=open_scene(I/'scenes'/(n+'.blend'));o=s.objects;dg=b.context.evaluated_depsgraph_get()
  r=o['boy_rig'];face=o['Acting V2 • Face'];last=None
  for f in range(1,s.frame_end+1):
   s.frame_set(f)
   points=np.array([v.co[:] for v in o['Mouth'].evaluated_get(dg).data.vertices])
   hands=[tree(o['Hand_'+side]) for side in 'LR']
   hit=[k for k in ['Jersey','Pocket','Waist','Seat','Leg_R','Leg_L'] if any(tree(o[k]).overlap(h) for h in hands)]
   if hands[0].overlap(hands[1]):hit.append('other hand')
   pose=[r.matrix_world@r.pose.bones[k].head for k in ('hand.L','hand.R','foot.L','foot.R')]
   q=r.pose.bones['head'].matrix.to_quaternion()
   if last is None:last=pose,q
   step=[(x-y).length*1000 for x,y in zip(pose,last[0])]
   w.writerow([n,offset(n)+f-1,face['jaw'],face['viseme_MBP'],*np.ptp(points,0)[[0,2]],','.join(hit),max(step[:2]),math.degrees(last[1].rotation_difference(q).angle),max(step[2:]),o['mouth'].data.shape_keys.key_blocks['open'].value])
   last=pose,q
  out.flush()
