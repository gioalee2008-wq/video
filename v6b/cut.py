"""Stream the edited shots and validated V6A caches on the original 48k/30p clock."""
from pathlib import Path
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6a'))
import edit as old
from edit import v,pcm,inspect,sp,Image,ImageDraw,ImageFont,json,np,csv
from scipy.io.wavfile import write
H=old.W; B=Path(os.getenv('V6B','/dev/shm/midnight6b'))
q=B/'qa';dest=B/'review'
sections=[(0,97),(164,439),(509,697)]
cuts={'comparison':[(ver,a,z) for a,z in sections for ver in ('A','B')],'preview':[('B',0,1002)]}
tests=[('grip',13),('lane',238),('threshold',588)]
changed=['grip','lane','threshold','one']
raw={int(r['index']):r for r in csv.DictReader(open(H/'qa/frames.csv')) if r['version']=='6'}
def source(n):
 return H/'frames'/n if (H/'frames'/n).is_dir() else v.choose(n)
def paint(im,n):
 if n=='lane':
  # Slightly brighter mids for the narrow silhouette against the roof.
  lut=[round(min(255,2+max(0,i-5)*g*(1.16-.16*i/255)+max(0,i-201)*3.6)) for g in (.38,.55,.78) for i in range(256)]
  return old.ImageChops.multiply(im.point(lut),old.vignette)
 return old.grade(im,n)
def label(im,ver,i,n):
 # Keep the V6A chapter and caption clock. Move the opening line off the hands.
 cue=old.titles(im,6,i) if ver=='A' or n!='grip' else ''
 d=ImageDraw.Draw(im)
 if ver=='B':
  d.rounded_rectangle((15,19,99,44),5,fill='#090f18')
  d.text((57,32),'V6B   /   '+('A' if i<164 else 'B' if i<509 else 'C'),font=old.badge,anchor='mm',fill='#b0ede4')
  if n=='grip':
   for j,text in enumerate(('Fiction inspired by','Georgian folklore')):
    d.text((237,62+18*j),text,anchor='mm',font=old.fonts[14],fill='#f8dfba',stroke_width=2,stroke_fill='#090d15')
   for k,c in enumerate(old.cues,1):
    if c['start']<=i/30<c['end']:
     cue=k;d.text((166,478),c['text'],anchor='mm',font=old.fonts[21],fill='#fffaf1',stroke_width=2,stroke_fill='#040910')
 assert str(cue)==raw[i]['caption']
 return cue
def frame(ver,i):
 r=raw[i];n=r['shot'];f=i-v.offset(n)+1
 assert f==int(r['local'])
 new=ver=='B' and n in changed
 path=(B/'frames'/n if new else source(n))/f'{f:04}.png'
 h=v.sha(path)
 if not new:assert h==r['png']
 im=Image.open(path).convert('RGB');assert im.size==(360,640)
 im=paint(im,n) if new else old.grade(im,n)
 cue=label(im,ver,i,n)
 if ver=='B' and i in [13,26,222,244,314,352,557,593,617,662,688]:im.save(q/f'edit-{i}.png')
 return im,(ver,i,n,f,h,cue)
def encode(name,size,parts,seq):
 length=sum(z-a for _,a,z in parts)
 tmp=B/(name+'.wav')
 tracks=[]
 for ver,a,z in parts:
  snd=pcm((H if ver=='A' else B)/'audio/mix.flac')[a*1600:z*1600].copy()
  if a:snd[:240]*=np.linspace(0,1,240)[:,None]
  snd[-240:]*=np.linspace(1,0,240)[:,None];tracks.append(snd)
 snd=np.concatenate(tracks);write(tmp,48000,snd)
 file=dest/(name+'.mp4');p=v.encode(file,*size,tmp,0,length/30)
 with open(q/(name+'.csv'),'w') as report:
  w=csv.writer(report);w.writerow(('version','index','shot','local','png','caption'))
  for im,row in seq:
   assert im.size==size;w.writerow(row);p.stdin.write(im.tobytes())
 p.stdin.close();assert p.wait()==0
 data,samples=inspect(file,length,size)
 data['source_ranges']=parts
 data['correlation']=float(np.corrcoef(snd.ravel(),samples.ravel())[0,1])
 print(name,data,flush=True)
 assert not data['black'] and not data['adjacent_equal'] and data['correlation']>.99 and data['peak']<1
 (q/(name+'.json')).write_text(json.dumps(data,indent=2))
 tmp.unlink()
def proof_grade(im,n):
 # Fixed toe lift on the underexposed door test. No tracking, sharpening or frame blending.
 if n!='threshold':return im
 lut=[round(float(x)) for x in np.interp(np.arange(256),[0,4,10,22,56,110,180,255],[0,10,24,44,79,132,194,255])]
 return im.point(lut*3)
def proof_frames():
 for n,i in tests:
  h=v.sha(B/'scenes'/(n+'.blend'))
  for j in range(i,i+15):
   path=B/'optimization/motion'/n/f'{j:04}.png'
   r=json.loads(path.with_suffix('.json').read_text())
   assert r['scene']==h and r['sha256']==v.sha(path) and r['index']==j and r['settings']['engine']=='CYCLES'
   yield proof_grade(Image.open(path).convert('RGB'),n),('B',j,n,j-v.offset(n)+1,r['sha256'],'')
if __name__=='__main__':
 if 'motion' in sys.argv:encode('motion',(288,512),[('B',i,i+15) for _,i in tests],proof_frames())
 for name,parts in cuts.items():
  if name in sys.argv:encode(name,(360,640),parts,(frame(ver,i) for ver,a,z in parts for i in range(a,z)))
