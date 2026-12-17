"""Only the date lettering changes. Reopen the copy and render the affected range."""
import sys,os,hashlib,json
from pathlib import Path
import bpy as b
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'midnight/v3'))
import editorial
D=Path(os.getenv('V6D','/dev/shm/v6d'))
for folder in ('scenes','qa'): (D/folder).mkdir(exist_ok=True,parents=True)
sha=lambda data:hashlib.sha256(data).hexdigest()
src=P/'Integrated/scenes/memory.blend'
dest=D/'scenes/memory.blend'
expected='cc13b349ef1d649740dded15ae2149d2ab95389a265a30f0ffa754aaf5dccea0'
assert sha(src.read_bytes())==expected and b.app.version[:3]==(5,3,1)
def read(path):
 b.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
 return b.context.scene
def info(s):
 mom=s.objects['dedication']
 assert mom.data.body=='MOM' and not mom.hide_render
 return dict(portrait=sha(b.data.images['portrait.png'].packed_file.data),label=mom.data.body,
             transform=[list(row) for row in mom.matrix_world],camera=s.camera.name,
             count=len(s.objects))
s=read(src);before=info(s)
if not dest.exists():
 ob=s.objects['dedication.001']
 assert ob.type=='FONT' and ob.data.body=='1989  –  2023'
 b.data.objects.remove(ob,do_unlink=True)
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
s=read(dest);after=info(s)
assert after==dict(before,count=before['count']-1)
assert [o.data.body for o in s.objects if o.type=='FONT']==['MOM']
assert sha(src.read_bytes())==expected
(D/'qa/memorial.json').write_text(json.dumps(dict(original=expected,copy=sha(dest.read_bytes()),before=before,after=after),indent=2))
editorial.V=editorial.root=D
editorial.render_shot('memory',1050,1188)
