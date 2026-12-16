"""One shot clock, burn-ins repositioned by composition. Only read rendered frames."""
import csv,os,sys,hashlib,subprocess as sp,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'midnight'/k) for k in ('v4','v3')]
from plan import shots,offset
from grade import grade,table
I=P/'Integrated';W=P/'V4';D=P/'V5';Q=I/'qa';out=I/'review'
cache=Path(os.getenv('MIDNIGHT_CACHE','/dev/shm/integrated'))/'frames'
old=Path(os.getenv('V5_CACHE','/dev/shm/midnight5'))/'frames'
street=table((.57,.69,.88),1)
def clock(s):
 h,m,t=s.replace(',','.').split(':');return 3600*int(h)+60*int(m)+float(t)
subs={}
for para in (W/'audio/Dialogue.srt').read_text().strip().split('\n\n'):
 k,span,label=para.split('\n',2)
 subs[int(k)]=(*map(clock,span.split(' --> ')),label)
assert len(subs)==16
def caption(im,i):
 for k,(a,z,t) in subs.items():
  if not a<=i/30<z:continue
  # Leave the right-side buttons, upper navigation and the lower fifth clear.
  y={3:91,4:91,6:95,7:91,8:441,9:92,10:61,11:86,12:86,14:86,16:104}.get(k,445)
  if k==10:
   t='His mother had been dead' if i<1129 else 'for three years.'
  if k==12:t='Did you hear it\ncounting?'
  if k==8:t='Sweetheart?\nIt’s Mommy.'
  if k==3:t='Every night, something\nwalks through this town.'
  scale=im.width//360
  draw=ImageDraw.Draw(im)
  for size in range(20 if k==10 else 23,16,-1):
   font=ImageFont.truetype('DejaVuSans.ttf',size*scale)
   if max(font.getlength(l) for l in t.splitlines())<=268*scale:break
  widths=[]
  for j,line in enumerate(t.splitlines()):
   xy=(166*scale,(y+26*j)*scale)
   style=dict(anchor='mm',font=font,stroke_width=2*scale)
   box=draw.textbbox(xy,line,**style)
   assert box[0]>=24*scale and box[2]<=305*scale and box[1]>=50*scale and box[3]<=495*scale,(box,line)
   widths.append(box)
   draw.text(xy,line,fill='white',stroke_fill='#070a0e',**style)
  return k,size,min(x[0] for x in widths),widths[0][1],max(x[2] for x in widths),widths[-1][3]
 return ('',)*6
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def choose(n):
 if n in ('memory','shadow'):return W/'editorial/frames'/n
 if n not in ('tell','yes') and (old/n).is_dir():
  assert sha(D/'scenes'/(n+'.blend'))==sha(I/'scenes'/(n+'.blend'))
  return old/n
 return cache/n
def encode(dest,w,h,sound,start=0,duration=60):
 return sp.Popen(['ffmpeg','-nostdin','-xerror','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-framerate','30','-i','pipe:0','-ss',str(start),'-t',str(duration),'-i',str(sound),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-threads','2','-c:v','libx264','-preset','veryfast','-crf','16','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(dest)],stdin=sp.PIPE)
def build(delivery=False):
 size=(1080,1920) if delivery else (360,640)
 name='MIDNIGHT-V5-'+('final' if delivery else 'editorial')
 tmp=out/(name+'.partial.mp4')
 frames=[]
 for a,z,n,_ in shots:
  if n=='black':continue
  base=I/'optimization/delivery'/n if delivery else choose(n)
  scene=sha(I/'scenes'/(n+'.blend'))
  for i in range(a,z):
   f=i-offset(n)+1
   path=base/f'{i if delivery else f:04}.png'
   if not path.is_file():raise FileNotFoundError(path)
   if delivery:
    info=json.loads(path.with_suffix('.json').read_text())
    assert info['sha256']==sha(path) and info['scene']==scene and info['index']==i
   frames.append((n,i,f,path))
 assert len(frames)==1794
 frames.extend(('black',i,None,None) for i in range(1794,1800))
 enc=encode(tmp,*size,D/'audio/Mix.flac')
 with open(Q/(name+'.csv'),'w') as report:
  w=csv.writer(report);w.writerow(['index','shot','local','png_hash','cue','font','x1','y1','x2','y2'])
  for n,i,f,p in frames:
   im=Image.open(p).convert('RGB') if p else Image.new('RGB',size)
   assert im.size==size
   if not delivery:im=im.point(street) if n=='lane' else grade(im,n)
   info=caption(im,i)
   w.writerow([i,n,f,sha(p) if p else '',*info])
   if i in (38,136,256,410,520,598,670,743,765,858,960,1097,1158,1244,1298,1395,1448,1512,1646,1776):im.save(Q/f'edit-{i:04d}.png')
   enc.stdin.write(im.tobytes())
 enc.stdin.close();assert enc.wait()==0
 tmp.replace(out/(name+'.mp4'))
if __name__=='__main__':
 if 'delivery' in sys.argv:
  assert os.getenv('MIDNIGHT_APPROVED')=='yes'
  build(True)
 else:build()
