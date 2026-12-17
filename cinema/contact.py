"""Check the evaluated footfall and bedside frames against the actual floor and rug."""
from pathlib import Path
import bpy as b,os,csv,hashlib,numpy as np
from mathutils.bvhtree import BVHTree
P=Path(__file__).resolve().parents[2]
H=Path(os.getenv('V6A','/dev/shm/midnight6a'))
out=Path(os.environ['MIDNIGHT_OUTPUT'])
cuts={c['shot']:c for c in csv.DictReader(open(P/'V6D/qa/timeline.csv'))}
def points(o):
    ev=o.evaluated_get(dg)
    a=np.empty(len(ev.data.vertices)*3,np.float32)
    ev.data.vertices.foreach_get('co',a)
    m=np.array(ev.matrix_world)
    return a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def mesh(o):
    ev=o.evaluated_get(dg)
    return BVHTree.FromPolygons(points(o).tolist(),[p.vertices[:] for p in ev.data.polygons])
with open(out/'sole.csv','w') as log:
    w=csv.writer(log);w.writerow(['shot','frame','lowest_z_mm','floor_gap_mm','rug_gap_mm','visible_in_view'])
    for name,first,end in [('footfall',1,30),('contact',30,56)]:
        file=H/'scenes'/(name+'.blend')
        assert hashlib.sha256(file.read_bytes()).hexdigest()==cuts[name]['scene_sha256']
        b.ops.wm.open_mainfile(filepath=str(file),use_scripts=False)
        from bpy_extras.object_utils import world_to_camera_view
        from mathutils import Vector
        s=b.context.scene;dg=b.context.evaluated_depsgraph_get()
        floors=[mesh(s.objects[k]) for k in ('floor','rug')]
        for frame in range(first,end):
            s.frame_set(frame)
            coords=points(s.objects['Visitor']);v=coords[coords[:,2].argmin()]
            q=world_to_camera_view(s,s.camera,Vector(v))
            hits=[mesh_.ray_cast((v[0],v[1],.3),(0,0,-1))[0] for mesh_ in floors]
            w.writerow([name,frame,round(v[2]*1000,3),*[round(1000*(v[2]-p.z),3) if p else '' for p in hits],int(q.z>0 and 0<q.x<1 and 0<q.y<1)])
