import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from direct import *
from mathutils.bvhtree import BVHTree
from csv import writer
def xyz(ob):
 ev=ob.evaluated_get(dg);m=ev.to_mesh() if ev.type=='CURVE' else ev.data
 x=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',x)
 if ev.type=='CURVE':ev.to_mesh_clear()
 a=np.array(ev.matrix_world,np.float32)
 return x.reshape(-1,3)@a[:3,:3].T+a[:3,3]
def tree(o):
 m=o.evaluated_get(dg).data
 return BVHTree.FromPolygons(xyz(o).tolist(),[p.vertices[:] for p in m.polygons])
for a,z,n,_ in shots:
 if n not in sys.argv:continue
 s=open_scene(D/'scenes'/(n+'.blend'));o=s.objects;dg=b.context.evaluated_depsgraph_get()
 with (D/'qa'/(n+'.csv')).open('w') as stream:
  w=writer(stream)
  if n=='lane':
   w.writerow(['local','cottage_m','drift_mm','footL','footR','pelvis','height','groundGapL','groundGapR'])
   surface=[tree(o[k]) for k in ['Puddled coach road','Verge.001']]
   last={}
   for f in range(1,183):
    s.frame_set(f);r=o['Visitor Rig'];pts=xyz(o['Visitor']);hair=xyz(o['Wisps'])
    gap=min(x[x[:,0]>=2.30,1].min(initial=30)-10.19 for x in [pts,hair])
    feet=[];slide=0;ground=[]
    for side in 'LR':
     ankle=r.matrix_world@r.pose.bones['Foot.'+side].head
     planted=not any(lo<f<=hi for lo,hi in spans[side])
     if planted and side in last:slide=max(slide,(ankle-last[side]).length*1000)
     last[side]=ankle
     feet.append(tuple(round(x,4) for x in ankle))
     hits=[t.ray_cast((ankle.x,ankle.y,.6),(0,0,-1))[0] for t in surface]
     ground.append(round(ankle.z-.133-max(q.z for q in hits if q is not None),4) if planted else '')
    w.writerow([f,gap,round(slide,4),*feet,tuple(round(x,4) for x in r.matrix_world@r.pose.bones['Pelvis'].head),pts[:,2].max(),*ground]);stream.flush()
   continue
  w.writerow(['local','topGap','wallGap','postGap','visitorHits','clothHits','eyes'])
  polys={}
  def fasttree(ob):
   if ob.name not in polys:polys[ob.name]=[p.vertices[:] for p in ob.evaluated_get(dg).data.polygons]
   return BVHTree.FromPolygons(xyz(ob).tolist(),polys[ob.name])
  names=[m.name for m in o['boy_rig'].children_recursive if m.type=='MESH' and m.name.split('_')[0] in ('Hand','Jersey','Waist','Pocket','Piping','Leg','Seat','Toe','Sneaker','LaceHigh','LaceLow','Hem','Sole','Cuff','Sleeve','String')]
  statics=['post_foot.001','finial.005','rail.001','foot_top','foot_panel','mattress','lamp_base','lampshade']
  for f in ([s.frame_start,(s.frame_start+s.frame_end)//2,s.frame_end] if 'sample' in sys.argv else range(1+a-offset(n),1+z-offset(n))):
   s.frame_set(f);hits=[];bad=[];clear=wall=gap=''
   tr=fasttree(o['blanket'])
   for name in names:
    if tr.overlap(fasttree(o[name])):bad.append(name)
   if n in ('contact','footfall','mother'):
    body=xyz(o['Visitor']);hair=xyz(o['Wisps'])
    clear=2.96-max(body[:,2].max(),hair[:,2].max())
    wall=min(min(1.78-abs(p[:,0]).max(),2.37-abs(p[:,1]).max()) for p in [body,hair])
    for name in statics+['blanket']:
     pts=xyz(o[name]);lo=pts.min(0);hi=pts.max(0)
     if name=='finial.005':
      gap=round(float(np.linalg.norm(body-(lo+hi)/2,axis=1).min()-.045),5)
     for geo in [body,hair]:
      pts2=geo[((geo>=lo)&(geo<=hi)).all(1)]
      if len(pts2):
       surf=tr if name=='blanket' else fasttree(o[name])
       if any((Vector(p)-q).dot(normal)<-.0001 for p in pts2 for q,normal,_,_ in [surf.find_nearest(p)]):hits.append(name)
   face=o['Acting V2 • Face']
   w.writerow([f,clear,wall,gap,' '.join(hits),' '.join(bad),max(face[k] for k in face.keys() if k.startswith('open_'))]);stream.flush()
