"""Render a bounded range on the V6D master clock. One shot per process."""
import bpy as b
import csv, shutil, hashlib, json, os, resource, sys, time, struct, zlib
from pathlib import Path

root=Path(__file__).resolve().parents[2]
out=Path(os.environ['MIDNIGHT_OUTPUT']).resolve()
locked=Path(os.getenv('MIDNIGHT_INPUT',root/'RenderLock/input'))
shot,start,stop,preset=sys.argv[1:]
start,stop=int(start),int(stop)
W,H,cap,floor,threshold={
 'native':(1080,1920,16,4,.085),
 'hd':(720,1280,16,4,.085),
 'hd8':(720,1280,8,3,.12),
 'hd4':(720,1280,4,2,.16),
 'hd4-short':(720,1280,4,2,.16),
 'reference':(1080,1920,16,0,0),
 'proof':(360,640,8,4,.12),
 'detail':(1080,1920,16,4,.085),
 'detail-fixed':(1080,1920,16,0,0)
}[preset]
clock=time.monotonic
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(name,checksum):
    path=locked/'qa'/name
    if not path.is_file():path=root/'V6D/qa'/name
    assert sha(path)==checksum
    with path.open() as stream:return list(csv.DictReader(stream))
cuts=rows('timeline.csv','8c669e4711de57d4689cc8cccd488613e7d246f4fdc8290e48ca0f095c71efb2')
frames=rows('episode.csv','4a7e58bda21ec9f7274f5af6589ca59b48ae16345142c449a8c6419d8ec1f035')
cut=next(item for item in cuts if item['shot']==shot)
assert int(cut['start'])<=start<stop<=int(cut['stop_exclusive']) and shot!='black'
v=cut['source']
roots=[locked,os.getenv(v),root/v,'/dev/shm/midnight'+v[1:].lower(),root/'Integrated',root/'V4']
source=next(p for p in (Path(d)/'scenes'/(shot+'.blend') for d in roots if d)
            if p.is_file() and sha(p)==cut['scene_sha256'])
folder=out/preset/shot
folder.mkdir(parents=True,exist_ok=True)

def validate(path):
    data=path.read_bytes()
    assert data.startswith(b'\x89PNG\r\n\x1a\n') and data[16:24]==struct.pack('>II',W,H)
    pos=8; compressed=bytearray()
    while pos<len(data):
        size=int.from_bytes(data[pos:pos+4],'big')
        block=data[pos+4:pos+8+size]
        assert zlib.crc32(block)==int.from_bytes(data[pos+8+size:pos+12+size],'big')
        if block[:4]==b'IDAT':compressed.extend(block[4:])
        pos+=size+12
    assert block==b'IEND' and pos==len(data) and data[24:26]==b'\x08\x02'
    assert len(zlib.decompress(compressed))==H*(3*W+1)
    return hashlib.sha256(data).hexdigest()

assert b.app.version[:3]==(5,3,1)
t=clock()
b.ops.wm.open_mainfile(filepath=str(source.resolve()),use_scripts=False)
s=b.context.scene;r=s.render;c=s.cycles
assert s.camera and r.fps/r.fps_base==30 and not r.use_border and r.pixel_aspect_x==r.pixel_aspect_y
r.engine='CYCLES';c.device='CPU'
r.resolution_x=W;r.resolution_y=H;r.resolution_percentage=100
r.threads_mode='FIXED';r.threads=2
r.compositor_device='CPU';r.use_persistent_data=True
r.use_motion_blur=True;r.motion_blur_shutter=.5
r.image_settings.file_format='PNG';r.image_settings.color_depth='8';r.image_settings.color_mode='RGB'
r.image_settings.compression=18
c.samples=cap;c.use_adaptive_sampling=bool(floor)
if floor:c.adaptive_min_samples=floor;c.adaptive_threshold=threshold
c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_quality='HIGH'
c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.use_light_tree=True
c.seed=725;c.use_animated_seed=False
if preset=='hd4-short':
    c.max_bounces=min(c.max_bounces,2)
    c.diffuse_bounces=min(c.diffuse_bounces,1)
    c.glossy_bounces=min(c.glossy_bounces,1)
if preset in ('hd8','hd4','hd4-short'):
    print('PATHS',c.max_bounces,c.diffuse_bounces,c.glossy_bounces,c.transmission_bounces,
          c.transparent_max_bounces,c.volume_bounces,'COMPOSITOR',r.use_compositing,
          'PERSISTENT',r.use_persistent_data,flush=True)
config=dict(build=b.app.build_hash.decode(),scene=cut['scene_sha256'],shot=shot,preset=preset,
            resolution=[W,H],samples=cap,minimum=floor,threshold=threshold,shutter=r.motion_blur_shutter,
            seed=c.seed,denoise=c.denoiser,quality=c.denoising_quality,passes=c.denoising_input_passes,
            light_tree=c.use_light_tree,bounces=c.max_bounces,view=s.view_settings.view_transform,
            camera=s.camera.name,exposure=s.view_settings.exposure,objects=len(s.objects),lights=len(b.data.lights),
            meshes=len(b.data.meshes),threads=r.threads,device=c.device,persistent=r.use_persistent_data)
# Native pixel diagnostics only. Never consumed by the full-frame queue.
if preset.startswith('detail'):
    assert shot=='lane'
    r.use_compositing=False
    r.use_border=True;r.use_crop_to_border=True
    for axis,lo,hi,dimension in [('x',620,904,W),('y',1040,1352,H)]:
        setattr(r,'border_min_'+axis,(lo+.1)/dimension)
        setattr(r,'border_max_'+axis,(hi+.1)/dimension)
    W,H=284,312
    config.update(border=[620,1040,904,1352],compositor=False)
load=clock()-t
for i in range(start,stop):
    row=frames[i]
    assert row['shot']==shot and int(row['index'])==i
    spec=dict(config=config,index=i,local=int(row['local']))
    path=folder/f'{i:04}.png';side=path.with_suffix('.json')
    if side.exists() and path.exists():
        try:
            old=json.loads(side.read_text())
            if old['spec']==spec and old['sha256']==validate(path):
                print('VERIFIED',i,flush=True);continue
        except (OSError,AssertionError,KeyError,ValueError,TypeError,zlib.error):pass
    if path.exists() or side.exists():
        print('REPAIR',i,flush=True)
    explicit_floor=int(os.getenv('MIDNIGHT_MIN_FREE_BYTES','0'))
    write_reserve=(3*W*H+65536) if explicit_floor else 0
    if shutil.disk_usage(folder).free < max(64*1024**2, explicit_floor+write_reserve):
        raise OSError(f'Insufficient disk space for frame {i} plus the free-space reserve')
    print('START',shot,i,preset,flush=True)
    t=clock();s.frame_set(spec['local']);eval_time=clock()-t
    t=clock()
    assert b.ops.render.render()=={'FINISHED'}
    render=clock()-t;t=clock()
    if explicit_floor and shutil.disk_usage(folder).free < explicit_floor+write_reserve:
        raise OSError(f'Insufficient disk space to save frame {i} and keep the free-space reserve')
    tmp=path.with_suffix('.partial.png')
    b.data.images['Render Result'].save_render(str(tmp),scene=s)
    digest=validate(tmp)
    record=dict(spec=spec,load=load,eval=eval_time,render=render,save_verify=clock()-t,
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,bytes=tmp.stat().st_size,sha256=digest)
    temp=side.with_suffix('.partial.json')
    temp.write_text(json.dumps(record,indent=2)+'\n')
    tmp.replace(path);temp.replace(side)
    print('DONE',i,render,digest,flush=True)
    load=0
assert sha(source)==cut['scene_sha256']
