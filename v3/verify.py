"""Evaluate the actual scenes independently of rendering. Does not save Blender files."""
import bpy as b,sys,json,hashlib,math,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan import V,shots,offset
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
for a,z,name,_ in shots:
    if name=='black' or (len(sys.argv)>1 and name not in sys.argv):continue
    base=offset(name)
    file=V/'scenes'/(name+'.blend')
    if not file.exists():continue
    b.ops.wm.open_mainfile(filepath=str(file),use_scripts=False)
    s=b.context.scene
    r=s.render
    assert (s.frame_start,s.frame_end,r.fps,r.fps_base,r.resolution_x,r.resolution_y,r.resolution_percentage)==(1,z-base,30,1,720,1280,100)
    missing=[]
    for group in (b.data.libraries,b.data.images,b.data.sounds,b.data.fonts,b.data.movieclips,b.data.cache_files,b.data.volumes):
        for item in group:
            q=getattr(item,'filepath','')
            if q and q!='<builtin>' and not getattr(item,'packed_file',None) and not os.path.exists(b.path.abspath(q)):
                missing.append(q)
    for ob in s.objects:
        if ob.hide_render and ob.type=='MESH':ob.hide_viewport=True
    provenance=sorted(set(q for q in b.utils.blend_paths(absolute=True,packed=False) if q and not os.path.exists(q)))
    checks=[]
    face=s.objects.get('Acting V2 • Face')
    samples=[]
    for f in range(a-base+1,z-base+1):
        s.frame_set(f)
        cam=s.camera
        assert cam and all(math.isfinite(x) for x in cam.matrix_world.translation)
        openness=max(v for k,v in face.items() if k.startswith('open_')) if face else 0
        if (name=='grip' or 549<=base+f-1<1260 and name!='memory') and openness>.001: checks.append(f)
        if f in {a-base+1,(z+a)//2-base,z-base}:
            q=cam.matrix_world.to_quaternion()
            start=cam.matrix_world.translation
            direction=q@Vector((0,0,-1))
            hit=None
            if name!='lane':
                g=b.context.evaluated_depsgraph_get()
                for _ in range(18):
                    ok,pt,_,_,o,_=s.ray_cast(g,start,direction)
                    if not ok:break
                    if not o.hide_render and o.visible_camera:
                        hit=o.name
                        break
                    start=pt+direction*.001
            data=dict(frame=f,camera=cam.name,center=hit,eye=round(openness,3))
            for rig in (o for o in s.objects if o.type=='ARMATURE' and o.name!='creature_rig'):
                pb=rig.pose.bones.get('Head') or rig.pose.bones.get('head')
                if not pb:continue
                co=rig.matrix_world@((pb.head+pb.tail)/2)
                data[rig.name]=[round(v,3) for v in world_to_camera_view(s,cam,co)]
            samples.append(data)
    result=dict(name=name,frames=z-a,scene=hashlib.sha256(file.read_bytes()).hexdigest(),missing=missing,historical_paths=provenance,eyes_open_after_midnight=checks,samples=samples)
    print(name,'missing',missing,'eyes',len(checks),'mid',samples[1],flush=True)
    (V/'qa'/('check-'+name+'.json')).write_text(json.dumps(result,indent=2))
