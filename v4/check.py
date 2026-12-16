import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from build import *
import numpy as np,csv
from mathutils.bvhtree import BVHTree
def xyz(ob):
    ev=ob.evaluated_get(dg)
    m=ev.to_mesh() if ev.type=='CURVE' else ev.data
    x=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get('co',x)
    if ev.type=='CURVE':ev.to_mesh_clear()
    a=np.array(ev.matrix_world,np.float32)
    return x.reshape(-1,3)@a[:3,:3].T+a[:3,3]
def tree(o):
    m=o.evaluated_get(dg).data
    return BVHTree.FromPolygons(xyz(o).tolist(),[p.vertices[:] for p in m.polygons])
for n in sys.argv[1:]:
    b.ops.wm.open_mainfile(filepath=str(W/'scenes'/(n+'.blend')),use_scripts=False)
    s=b.context.scene;obj=s.objects;dg=b.context.evaluated_depsgraph_get()
    r=obj['Visitor Rig']; lane=n=='lane'
    if lane:configure(s,n)
    with open(W/'qa'/(n+'.csv'),'w') as out:
        w=csv.writer(out)
        w.writerow(['frame','top','clearance','minZ','post_gap','hits','footL','footR','eyeX','eyeY','handCheck'])
        for f in range(30 if n=='contact' else 1,s.frame_end+1):
            s.frame_set(f)
            body=xyz(obj['Visitor']);hair=xyz(obj['Wisps'])
            high=max(body[:,2].max(),hair[:,2].max())
            hits=[]; gap=''; hands=''
            if lane:
                clear=body[body[:,0]>=2.30,1].min(initial=30)-10.19
                if f in (1,48,64,83,109,137,163,182):
                    s.render.filepath=str(W/'editorial/proof/lane'/f'{f:04}.png')
                    b.ops.render.render(write_still=True)
            else:
                clear=2.96-high
                for pts in [body,hair]:
                    if abs(pts[:,0]).max()>1.78 or abs(pts[:,1]).max()>2.37:hits.append('wall')
                near=body[(body[:,0]<.94)&(body[:,1]>.135)&(body[:,2]<1.15)]
                for name in ['post_foot.001','finial.005','rail.001','foot_top','foot_panel','mattress','blanket']:
                    o=obj[name];pts=xyz(o)
                    lo=pts.min(0);hi=pts.max(0)
                    if name=='finial.005':
                        gap=round(float(np.linalg.norm(body-(lo+hi)/2,axis=1).min()-.045),5)
                    test=near[((near>=lo)&(near<=hi)).all(1)]
                    if len(test):
                        tr=tree(o)
                        if any((Vector(p)-q).dot(norm)<-.0001 for p in test for q,norm,_,_ in [tr.find_nearest(p)]): hits.append(name)
                if f%10==1 or f==s.frame_end:
                    sheet=tree(obj['blanket'])
                    hands=sum(len(tree(obj['Hand_'+side]).overlap(sheet)) for side in 'LR')
            feet=[tuple(round(x,4) for x in r.matrix_world@r.pose.bones['Foot.'+side].head) for side in 'LR']
            eye=xyz(obj['Eye_L']).mean(0)
            w.writerow([f,high,clear,body[:,2].min(),gap,' '.join(hits),*feet,*eye[:2],hands]);out.flush()
