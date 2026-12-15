from pathlib import Path
import bpy as b,sys,time,resource,hashlib,json,struct
from mathutils import Vector
P=Path(__file__).resolve().parents[2]
V=P/'V3'
A=P/'recovered-assets'
def settings(s):
 s.render.engine='CYCLES'
 s.cycles.device='CPU'
 s.cycles.samples=16
 s.cycles.use_adaptive_sampling=False
 s.cycles.use_denoising=True
 s.cycles.use_animated_seed=False
 s.cycles.seed=725
 s.render.use_motion_blur=True
 s.render.motion_blur_shutter=.5
 s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=720,1280,100
 s.render.image_settings.file_format='PNG'
 s.render.image_settings.color_mode='RGB'
 s.render.image_settings.color_depth='8'
 s.render.use_persistent_data=True
 s.render.threads_mode='FIXED'
 s.render.threads=2
 s.render.fps=30
 s.render.fps_base=1
 s.render.use_sequencer=False
 s.render.filepath='//review/'
def save(s,name):
 settings(s)
 s.frame_set(s.frame_start)
 b.ops.wm.save_as_mainfile(filepath=str(V/'scenes'/(name+'.blend')),compress=True)
def prepare():
 for name,original in [('lane','Entrance'),('contact','Bedroom_Approach')]:
  b.ops.wm.open_mainfile(filepath=str(A/('MIDNIGHT_'+original+'.blend')),use_scripts=False)
  s=b.context.scene
  if name=='lane':
   cam=s.camera
   for f,dy in [(-5,-.006),(190,.189)]:
    cam.location.y=2.23+dy
    cam.keyframe_insert(data_path='location',frame=f)
   lamp=b.data.lights.new('Cool edge from lane','AREA')
   lamp.shape='DISK';lamp.size=1.1;lamp.energy=37;lamp.color=(.43,.62,1)
   o=b.data.objects.new(lamp.name,lamp);s.collection.objects.link(o);o.location=(1.6,12.25,3.6)
   o.rotation_euler=(Vector((1.9,11,1.9))-o.location).to_track_quat('-Z','Y').to_euler()
  save(s,name)
def batch(name,start,stop,offset):
 path=V/'scenes'/(name+'.blend')
 key=hashlib.sha256(path.read_bytes()).hexdigest()
 b.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
 s=b.context.scene
 folder=V/'frames'/name;folder.mkdir(exist_ok=True)
 for i in range(start,stop):
  dest=folder/f'{i:04}.png';meta=dest.with_suffix('.json')
  f=i-offset+1
  if dest.exists() and meta.exists():
   try:
    d=json.loads(meta.read_text())
    png=dest.read_bytes()
    if (d['scene'],d['shot'],d['index'],d['local'],d['sha256'])==(key,name,i,f,hashlib.sha256(png).hexdigest()) and png[16:24]==struct.pack('>II',720,1280):continue
   except (ValueError,KeyError,TypeError):pass
  assert s.frame_start<=f<=s.frame_end
  t=time.monotonic();s.frame_set(f)
  tmp=dest.with_suffix('.pending.png');s.render.filepath=str(tmp)
  b.ops.render.render(write_still=True)
  assert tmp.read_bytes()[-8:]==b'IEND\xaeB`\x82'
  tmp.replace(dest)
  d=dict(shot=name,index=i,local=f,scene=key,seconds=round(time.monotonic()-t,3),rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
  meta.write_text(json.dumps(d));print(d,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 else:
  sys.path.insert(0,str(Path(__file__).resolve().parent))
  from plan import shots,offset
  for a,z,name,_ in shots:
   if name=='black' or sys.argv[1] not in ('resume',name):continue
   lo,hi=(a,z) if len(sys.argv)==2 else map(int,sys.argv[2:4])
   assert a<=lo<hi<=z
   batch(name,lo,hi,offset(name))
   if sys.argv[1]!='resume':break
  else:
   if sys.argv[1]!='resume':sys.exit('Unknown shot')
