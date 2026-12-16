import os,sys,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from director import *
from mathutils.bvhtree import BVHTree
def xyz(o):
 e=o.evaluated_get(dg)
 a=np.empty(len(e.data.vertices)*3,np.float32);e.data.vertices.foreach_get('co',a);t=np.array(e.matrix_world)
 return a.reshape(-1,3)@t[:3,:3].T+t[:3,3]
def mesh(o):
 e=o.evaluated_get(dg)
 return BVHTree.FromPolygons(xyz(o).tolist(),[p.vertices[:] for p in e.data.polygons])
s=open_scene(W/'scenes/threshold.blend');o=s.objects;dg=b.context.evaluated_depsgraph_get()
with (W/'qa/hand.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['local','hits','minimum_mm','end_x','end_y'])
 for f in range(1,85):
  s.frame_set(f);ob=o['Visitor | insert'];pts=xyz(ob);tree=mesh(ob)
  hits=[]
  for k in ['wall_right_a','wall_right_b','door_case_a','door_case_b','door','door_panel.002','door_panel.003','hall_wall']:
   if mesh(o[k]).overlap(tree):hits.append(k)
  tr=mesh(o['door']);gap=min(tr.find_nearest(Vector(x))[3] for x in pts[::2])
  from bpy_extras.object_utils import world_to_camera_view
  p=ob.evaluated_get(dg);v=pts[np.argmax([x.co.z for x in p.data.vertices])]
  w.writerow([f,' '.join(hits),round(gap*1000,2),round(world_to_camera_view(s,s.camera,Vector(v)).x,3),round(v[1],3)])
