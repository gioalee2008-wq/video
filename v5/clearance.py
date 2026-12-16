"""Measure hand clearance in morning shots and nearby set dressing during the encounter."""
import sys,os,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import contact as c
from direct import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def bounds(ob):
 ob=ob.evaluated_get(c.dg)
 pts=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
 return pts.min(0),pts.max(0)
def crosses(x,y):
 return (x[0]<=y[1]).all() and (y[0]<=x[1]).all()
with open(D/'qa/clearance.csv','w') as out:
 w=csv.writer(out);w.writerow(['shot','index','intersections','left_step_mm','right_step_mm','floor_m'])
 for a,z,n,_ in shots:
  if n not in 'footfall contact mother tell ask yes answer human'.split():continue
  s=open_scene(D/'scenes'/(n+'.blend'));o=s.objects;c.dg=b.context.evaluated_depsgraph_get()
  morn=n in stage.morning
  if morn:
   hands=[k.name for k in o if k.type=='MESH' and k.name.startswith(('palm.','finger1.','finger2.','thumb1.','thumb2.','Hand_'))]
   targets='Jersey Waist Leg_L Leg_R Pocket Seat hoodie_torso hoodie_hem hoodie_pocket pants_hip'.split()
  else:
   targets=[k.name for k in o if k.type=='MESH' and not k.parent and not k.hide_render and k.name.startswith(('shelf','backpack','ns_','sneaker','pillow','toy_','book','controller','lamp','bulb','post_','head_','rail','foot_','finial','curtain','mattress','door_','base_','trim','crown'))]
   boxes={k:bounds(o[k]) for k in targets};trees={}
  last=None
  for i in range(a,z):
   s.frame_set(i-offset(n)+1);pairs=[];floor=''
   if morn:
    boxes={k:bounds(o[k]) for k in targets+hands};trees={}
    for h in hands:
     for k in targets:
      if not crosses(boxes[h],boxes[k]):continue
      for q in [h,k]:
       if q not in trees:trees[q]=c.tree(o[q])
      if trees[h].overlap(trees[k]):pairs.append(h+'-'+k)
    feet=[o[r].matrix_world@o[r].pose.bones['foot.'+side].head for side in 'LR' for r in ('boy_rig','boy_rig.001')]
   else:
    feet=[o['Visitor Rig'].matrix_world@o['Visitor Rig'].pose.bones['Foot.'+side].head for side in 'LR']
    for name in ('Visitor','Wisps'):
     geo=c.xyz(o[name]);box=(geo.min(0),geo.max(0))
     if name=='Visitor':floor=geo[:,2].min()
     for k,(lo,hi) in boxes.items():
      if not crosses(box,(lo,hi)):continue
      pts=geo[((geo>=lo)&(geo<=hi)).all(1)]
      if not len(pts):continue
      if k not in trees:trees[k]=c.tree(o[k])
      if any((Vector(p)-q).dot(normal)<-.0001 for p in pts for q,normal,_,_ in [trees[k].find_nearest(p)]):pairs.append(name+'-'+k)
   if last is None:last=feet
   delta=np.array([(x-y).length*1000 for x,y in zip(feet,last)]).reshape(2,-1).max(1)
   w.writerow([n,i,' '.join(pairs),*delta,floor]);last=feet
  out.flush()
