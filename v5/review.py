"""Native comparisons, source clock in frames, sound edit in PCM samples."""
import os,subprocess as sp,sys,csv
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np
P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'midnight'/n) for n in ['v4','v3']]
from plan import shots,offset
from grade import grade,table
V=P/'V5';W=P/'V4';tmp=Path(os.getenv('V5_CACHE','/dev/shm/midnight5'))
out=V/'review';out.mkdir(exist_ok=True)
sections={'A':[(180,362)],'B':[(90,180),(633,914),(1050,1188)],'C':[(1260,1722)]}
def clock(s):
 h,m,t=s.replace(',','.').split(':');return 3600*int(h)+60*int(m)+float(t)
subs=[]
for para in (W/'audio/Dialogue.srt').read_text().strip().split('\n\n'):
 k,span,label=para.split('\n',2)
 subs.append((*map(clock,span.split(' --> ')),label))
font=ImageFont.truetype('DejaVuSans.ttf',22);bold=ImageFont.truetype('DejaVuSans-Bold.ttf',17)
def caption(im,n,i):
 for a,z,t in subs:
  if a<=i/30<z:
   pen=ImageDraw.Draw(im)
   y=592 if n=='memory' else 511
   for j,line in enumerate(t.splitlines()):
    pen.text((180,y+25*j),line,font=font,anchor='mm',fill='white',stroke_fill='#0e1015',stroke_width=2)
ff=['ffmpeg','-nostdin','-loglevel','error','-y','-threads','1']
raw=['-f','rawvideo','-pix_fmt','rgb24']
mix=np.frombuffer(sp.check_output(ff+['-i',str(V/'audio/Mix.flac'),'-f','f32le','-']),'<f4').reshape(-1,2)
def encoder(name,spans,w,h):
 wav=tmp/(name+'.raw')
 with wav.open('wb') as o:
  for a,z in spans:
   samples=mix[a*1600:z*1600].copy()
   fade=np.linspace(0,1,144)[:,None];samples[:144]*=fade;samples[-144:]*=fade[::-1];samples.tofile(o)
 return sp.Popen(ff+raw+['-s',f'{w}x{h}','-framerate','30','-i','pipe:0','-f','f32le','-ar','48000','-ac','2','-i',str(wav),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-threads','2','-c:v','libx264','-crf','16','-preset','veryfast','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',str(out/(name+'.mp4'))],stdin=sp.PIPE)
def close(enc):
 enc.stdin.close();assert enc.wait()==0
street=table((.57,.69,.88),1)
pair=encoder('V4-V5',sum(sections.values(),[]),720,684)
frame=Image.new('RGB',(720,684),'#101618');bar=ImageDraw.Draw(frame)
log=open(V/'qa/frames.csv','w');w=csv.writer(log);w.writerow(['cut','master','shot','local','mad','p99','pixels_gt40'])
for cut,spans in sections.items():
 enc=encoder(cut,spans,360,640)
 bar.rectangle((0,0,719,43),fill='#101618')
 for x,label,c in [(180,'V4   /   ORIGINAL','#c0c8cb'),(540,'V5   /   '+dict(A='THE LANE',B='THE BEDROOM',C='MORNING')[cut],'#ffcc8f')]:
  bar.text((x,22),label,anchor='mm',fill=c,font=bold)
 for a,z in spans:
  v4=sp.Popen(ff+['-ss',str(a/30),'-i',str(W/'editorial/MIDNIGHT-V4-editorial.mp4'),'-frames:v',str(z-a),'-an','-threads','1']+raw+['-'],stdout=sp.PIPE)
  for i in range(a,z):
   n=next(n for lo,hi,n,_ in shots if lo<=i<hi);f=i-offset(n)+1
   base=W/'editorial' if n=='memory' else tmp
   im=Image.open(base/'frames'/n/f'{f:04d}.png').convert('RGB')
   assert im.size==(360,640)
   im=im.point(street) if n=='lane' else grade(im,n)
   pix=np.asarray(im.convert('L'),np.int16)
   d=np.abs(pix-prev) if i>a and last==n else np.zeros_like(pix)
   w.writerow([cut,i,n,f,round(d.mean(),4),np.searchsorted(np.cumsum(np.bincount(d.ravel())),.99*d.size),round((d>40).mean(),6)])
   last=n;prev=pix
   caption(im,n,i)
   enc.stdin.write(im.tobytes())
   frame.paste(Image.frombytes('RGB',(360,640),v4.stdout.read(360*640*3)),(0,44))
   frame.paste(im,(360,44));pair.stdin.write(frame.tobytes())
   if i in (144,237,276,347,662,716,743,783,878,1089,1162,1300,1354,1396,1448,1510,1630):frame.save(V/'qa'/f'compare-{i:04d}.png')
  assert v4.wait()==0
 close(enc);log.flush();print(cut,flush=True)
close(pair);log.close()
