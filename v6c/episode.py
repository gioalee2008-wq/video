"""Assemble the V6C shot manifest on the original 1,800-position clock."""
import os,sys,csv,json,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6b'))
from cut import v,old,B,H,paint,source,proof_grade,inspect,pcm,Image,ImageDraw,np
from scipy.io import wavfile
C=Path(os.getenv('V6C','/dev/shm/midnight6c'));Q=C/'qa';A=C/'audio';out=C/'review'
out.mkdir(exist_ok=True,parents=True);Q.mkdir(exist_ok=True,parents=True)
cuts=[(a,z,n) for a,z,n,_ in v.shots if n!='lane']+[(180,282,'lane'),(282,362,'passage')]
cuts.sort()
raw=list(csv.DictReader(open(B/'qa/preview.csv')))
prior=list(csv.DictReader(open(v.Q/'MIDNIGHT-V5-editorial.csv')))
tests={'opening':('grip',0),'village':('lane',208),'door':('threshold',560)}
def stamp(t):
 ms=int(round(t*1000));return '00:%02d:%02d,%03d'%(ms//60000,ms//1000%60,ms%1000)
def captions():
 rows=json.loads((A/'cues.json').read_text());idx={};srt=[]
 for r in rows:
  start,end,text=r['start'],r['end'],r['text']
  if r['role']=='Narrator' and start==36.28:
   spans=[(start,1129/30,'His mother had been dead'),(1129/30,end,'for three years.')]
  else:spans=[(start,end,text)]
  for x,y,t in spans:
   # Keep the lower fifth, right controls, eyes and the memorial clear.
   size=21;lines=[t]
   if old.fonts[size].getlength(t)>264:
    words=t.split();pairs=[[' '.join(words[:j]),' '.join(words[j:])] for j in range(1,len(words))]
    lines=min(pairs,key=lambda pair:max(old.fonts[size].getlength(l) for l in pair))
   if t=='Sweetheart? It’s Mommy.':lines=['Sweetheart?','It’s Mommy.']
   if t=='Did you hear it counting?':lines=['Did you hear it','counting?']
   srt.append(f'{len(srt)+1}\n{stamp(x)} --> {stamp(y)}\n'+'\n'.join(lines))
   for i in range(round(x*30),round(y*30)):
    assert i not in idx
    idx[i]=(len(srt),lines,size)
 (out/'MIDNIGHT-V6C.srt').write_text('\n\n'.join(srt)+'\n')
 return idx
def draw(im,n,i,cues):
 d=ImageDraw.Draw(im)
 if i<97:
  for j,line in enumerate(['Fiction inspired by','Georgian folklore']):
   d.text((225,66+18*j),line,anchor='mm',font=old.fonts[14],fill='#f8dfba',stroke_width=2,stroke_fill='#090d15')
 if i not in cues:return ('','','','','')
 k,lines,size=cues[i]
 y={'grip':474,'passage':82,'one':90,'two':90,'plea':95,'memory':67,'tell':91,'ask':89,'yes':94,'answer':94,'shadow':98}.get(n,443)
 style=dict(anchor='mm',font=old.fonts[size],stroke_width=2)
 boxes=[]
 for j,line in enumerate(lines):
  pt=(166,y+j*26)
  box=d.textbbox(pt,line,**style)
  assert box[0]>=22 and box[2]<=308 and box[1]>=50 and box[3]<=496,(box,line)
  boxes.append(box);d.text(pt,line,fill='#fffaf1',stroke_fill='#040910',**style)
 return k,min(t[0] for t in boxes),boxes[0][1],max(t[2] for t in boxes),boxes[-1][-1]
def frames():
 cues=captions()
 # Fresh Blender PNGs embed new Date and RenderTime chunks. On recovery
 # validate their scene, local frame and original cut, then verify the export.
 rebuild=(Q/'approved.csv').exists()
 if rebuild:
  original=Q/'approved.csv'
  assert v.sha(original)==next(line.split()[0] for line in (Path(__file__).parent/'OVERLAY.sha256').read_text().splitlines() if line.endswith('qa/timeline.csv'))
  approved={row['shot']:row for row in csv.DictReader(original.open())}
 with open(Q/'timeline.csv','w') as manifest:
  w=csv.writer(manifest);w.writerow(('start','stop_exclusive','shot','source','scene_sha256'))
  for a,z,n in cuts:
   if n=='black':
    w.writerow([a,z,n,'intentional',''])
    for i in range(a,z):yield Image.new('RGB',(360,640)),(i,n,'','','','','','','')
    continue
   if n in ('passage','threshold'):base=C/'frames'/n;sc=C;tag='V6C'
   elif n in ('grip','lane','one'):base=B/'frames'/n;sc=B;tag='V6B'
   elif n in ('latch','footfall','contact','mother'):base=H/'frames'/n;sc=H;tag='V6A'
   else:base=v.choose(n);sc=v.I;tag='V5'
   scene=sc/'scenes'/(n+'.blend')
   record=[a,z,n,tag,v.sha(scene)]
   if rebuild:assert list(map(str,record))==list(approved[n].values()),n
   w.writerow(record)
   for i in range(a,z):
    f=i-(180 if n=='passage' else v.offset(n))+1;p=base/f'{f:04}.png';h=v.sha(p)
    with Image.open(p) as pic:
     if sc!=C and h!=(raw[i]['png'] if i<1002 else prior[i]['png_hash']):
      assert rebuild and Path(pic.info['File']).resolve()==scene.resolve() and int(pic.info['Frame'])==f,(n,i)
     im=pic.convert('RGB')
    if n in ('lane','passage'):im=paint(im,'lane')
    elif i<1050:im=old.grade(im,n)
    else:im=v.grade(im,n)
    yield im,(i,n,f,h,*draw(im,n,i,cues))
   print('complete',n,z,flush=True)
def proofs(n,first):
 h=v.sha(C/'scenes'/(n+'.blend'))
 for i in range(first,first+60):
  p=C/'optimization/motion'/n/f'{i:04}.png'
  m=json.loads(p.with_suffix('.json').read_text())
  assert m['scene']==h and m['index']==i and m['sha256']==v.sha(p) and m['settings']['engine']=='CYCLES'
  im=proof_grade(Image.open(p).convert('RGB'),n)
  yield im,(i,n,i-v.offset(n)+1,m['sha256'],'','','','','')
def export(name):
 full=name=='episode'
 if full:count=1800;first=0;size=(360,640);seq=frames()
 else:
  n,first=tests[name];count=60;size=(288,512);seq=proofs(n,first)
 snd=pcm(A/'mix.flac')[first*1600:(first+count)*1600].copy()
 if not full:
  snd[:360]*=np.linspace(0,1,360)[:,None];snd[-360:]*=np.linspace(1,0,360)[:,None]
 wav=C/(name+'.wav');wavfile.write(wav,48000,snd)
 file=out/(name+'.mp4');tmp=out/(name+'.part.mp4')
 enc=v.encode(tmp,*size,wav,0,count/30);seen=set()
 with open(Q/(name+'.csv'),'w') as report:
  w=csv.writer(report);w.writerow(('index','shot','local','png','caption','left','top','right','bottom'))
  for j,(im,row) in enumerate(seq):
   assert im.size==size and row[0]==first+j
   if row[3]:assert row[3] not in seen;seen.add(row[3])
   w.writerow(row);enc.stdin.write(im.tobytes())
 enc.stdin.close();assert enc.wait()==0 and j+1==count
 data,decoded=inspect(tmp,count,size)
 data.update(first=first,distinct_sources=len(seen),correlation=float(np.corrcoef(decoded.ravel(),snd.ravel())[0,1]))
 print(data,flush=True)
 assert data['black']==(list(range(1794,1800)) if full else [])
 assert data['peak']<1 and data['correlation']>.99
 assert all(i>=1795 for i in data['adjacent_equal'])
 (Q/(name+'.json')).write_text(json.dumps(data,indent=2))
 tmp.replace(file);wav.unlink()
if __name__=='__main__':
 for name in sys.argv[1:]:export(name)
