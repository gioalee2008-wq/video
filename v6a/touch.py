"""Measure the actual nearest quilt and floor surfaces for selected poses."""
import os,sys,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from director import *
from mathutils.bvhtree import BVHTree
def points(o):
 ev=o.evaluated_get(dg);a=np.empty(len(ev.data.vertices)*3,np.float32)
 ev.data.vertices.foreach_get('co',a);m=np.array(ev.matrix_world)
 return a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def surface(o):
 return BVHTree.FromPolygons(points(o).tolist(),[p.vertices[:] for p in o.evaluated_get(dg).data.polygons])
with open(W/'qa/touch.csv','w') as out:
 w=csv.writer(out);w.writerow(['shot','local','left_hand_mm','right_hand_mm','lowest_foot_mm'])
 for name,indices in [('grip',[1,10,25,48,90]),('one',[1,29,64]),('footfall',[1,9,16,22,29]),('contact',[30,44,55]),('mother',[1,52,104])]:
  s=open_scene(W/'scenes'/(name+'.blend'));o=s.objects;dg=b.context.evaluated_depsgraph_get()
  floors=[surface(o[k]) for k in ['floor','rug']]
  for f in indices:
   s.frame_set(f);tr=surface(o['blanket'])
   hands=[round(1000*min(tr.find_nearest(Vector(v))[3] for v in points(o['Hand_'+k])),3) for k in 'LR']
   gap=''
   if name in ('footfall','contact','mother'):
    pts=points(o['Visitor']);v=pts[pts[:,2].argmin()]
    gap=round(1000*(v[2]-max(q.z for q in (t.ray_cast((v[0],v[1],.3),(0,0,-1))[0] for t in floors) if q is not None)),3)
   w.writerow([name,f,*hands,gap]);out.flush()
