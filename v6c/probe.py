import os,sys,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from door import *
from mathutils.bvhtree import BVHTree
s=open_scene(C/'scenes/threshold.blend');o=s.objects;dg=b.context.evaluated_depsgraph_get()
hand=o['Visitor | insert'];hinge=o['door_hinge']
masks=[]
for name in FINGERS:
 ids={g.index for g in hand.vertex_groups if g.name.startswith(name+'.')}
 masks.append([v.index for v in hand.data.vertices if any(g.group in ids and g.weight>.30 for g in v.groups)])
def coords(obj):
 ev=obj.evaluated_get(dg);m=np.array(hinge.matrix_world.inverted()@ev.matrix_world)
 v=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',v)
 return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def tree(obj):
 return BVHTree.FromPolygons(coords(obj).tolist(),[x.vertices[:] for x in obj.evaluated_get(dg).data.polygons])
frame_list=range(1,85) if 'all' in sys.argv else [1,7,11,14,17,19,24,36,51,65,68,72,79,84]
with open(C/'qa/edge.csv','w') as out:
 w=csv.writer(out);w.writerow(['f','collisions','box_mm',*FINGERS,'angle'])
 for f in frame_list:
  s.frame_set(f);x=coords(hand);d=coords(o['door']);lo=d.min(0);hi=d.max(0)
  dv=np.maximum(x-hi,lo-x);sd=(np.linalg.norm(np.maximum(0,dv),axis=1)+np.minimum(0,dv.max(1)))*1000
  touched=[]
  if 'all' in sys.argv:
   tr=tree(hand)
   for n in ['door','door_panel.002','door_panel.003','door_case_a','door_case_b','wall_right_a','wall_right_b','hall_wall']:
    if tr.overlap(tree(o[n])):touched.append(n)
  if f==36:
   print('box',lo,hi)
   for n,k in zip(FINGERS,masks):
    pts=x[k];print(n, np.round([pts.min(0),pts.max(0),x[k[sd[k].argmin()]]],4))
  w.writerow([f,' '.join(touched),round(sd.min(),2),*(round(sd[k].min(),2) for k in masks),round(hinge.rotation_euler.z,5)]);out.flush()
