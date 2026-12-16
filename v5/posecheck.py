"""Per-sample camera and gesture continuity on the benchmark clock."""
import sys,os,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from direct import *
with open(D/'qa/pose.csv','w') as out:
 w=csv.writer(out);w.writerow(['shot','index','mm_camera','deg_camera','max_step_deg','wrist_mm','ankle_mm','jaw','listener','mouth_mm'])
 for a,z,n,_ in shots:
  if n not in 'lane latch one footfall contact two mother memory tell ask yes answer human'.split():continue
  s=open_scene((W if n=='memory' else D)/'scenes'/(n+'.blend'));dg=b.context.evaluated_depsgraph_get()
  morning=n in ('tell','ask','yes','answer','human')
  last=None
  for i in range(a,z):
   s.frame_set(i-offset(n)+1)
   cam=s.camera.matrix_world.copy()
   cs=[];wr=[];ft=[];jaw=listener=height=''
   for ob in s.objects:
    if ob.type!='ARMATURE' or ob.hide_render or ob.name not in ['Visitor Rig','boy_rig','boy_rig.001']:continue
    for bone in ob.pose.bones:
     cs.append(bone.matrix.to_quaternion())
     if morning and bone.name.startswith(('hand.','foot.')):
      (wr if bone.name.startswith('hand') else ft).append(ob.matrix_world@bone.head)
   if morning:
    child=n in ('tell','yes')
    act=s.objects['Mouth' if child else 'mouth'].evaluated_get(dg)
    height=np.ptp([v.co.z for v in act.data.vertices])*1000
    kid=s.objects['Acting V2 • Face']['jaw'];adult=s.objects['mouth'].data.shape_keys.key_blocks['open'].value
    jaw,listener=(kid,adult) if child else (adult,kid)
   def angle(a,b):return math.degrees(2*math.acos(min(1,abs(a.normalized().dot(b.normalized())))))
   def shift(a,b):return (a-b).length*1000
   if last is None:last=cam,cs,wr,ft
   prev,pc,pw,pf=last
   w.writerow([n,i,shift(cam.translation,prev.translation),angle(cam.to_quaternion(),prev.to_quaternion()),max(map(angle,cs,pc),default=0),max(map(shift,wr,pw),default=0),max(map(shift,ft,pf),default=0),jaw,listener,height])
   last=cam,cs,wr,ft
  out.flush()
