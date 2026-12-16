"""Prepare 30p pairs on the existing shot clock. No temporal resampling."""
from base import *
import csv,sys,json,subprocess as sp
from PIL import Image,ImageDraw,ImageFont
import numpy as np
sys.path.insert(0,str(P/'midnight/integration'))
from verify import inspect,pcm
import assemble as v
cuts={'A':[(5,0,166),(6,0,164)],'B':[(5,180,282),(6,164,509)],'C':[(5,549,810),(6,509,1002)]}
ranges=sum(cuts.values(),[])
cuts['comparison']=ranges[::2]+[(6,0,1002)]
cuts['after']=[(6,0,1002)]
cues=json.loads((A/'cues.json').read_text())
q=W/'qa'
dest=W/'review'
size=(360,640)
fonts={s:ImageFont.truetype('DejaVuSans.ttf',s) for s in (14,21)}
badge=ImageFont.truetype('DejaVuSans-Bold.ttf',13)
def titles(im,version,i):
 d=ImageDraw.Draw(im)
 letter=next(c for c in 'ABC' for j,a,z in cuts[c] if j==version and a<=i<z)
 d.rounded_rectangle((15,19,99,44),5,fill='#090f18')
 d.text((57,32),('V5' if version==5 else 'V6A')+'   /   '+letter,fill='#f2d3a2' if version==6 else '#c4d2df',anchor='mm',font=badge)
 if version==5:return v.caption(im,i)[0]
 if i<93:
  for k,line in enumerate(['Fiction inspired by','Georgian folklore']):
   d.text((237,62+18*k),line,anchor='mm',font=fonts[14],fill='#f8dfba',stroke_width=2,stroke_fill='#090d15')
 for k,c in enumerate(cues,1):
  if not c['start']<=i/30<c['end']:continue
  t=c['text'];font=fonts[21]
  if font.getlength(t)>263:
   words=t.split()
   variants=[[' '.join(words[:j]),' '.join(words[j:])] for j in range(1,len(words))]
   lines=min(variants,key=lambda pair:max(font.getlength(l) for l in pair))
  else:lines=[t]
  y=94 if 633<=i<810 or i>=914 else 449
  for j,line in enumerate(lines):
   assert font.getlength(line)<=268,line
   d.text((166,y+j*26),line,anchor='mm',font=font,stroke_width=2,stroke_fill='#040910',fill='#fffaf1')
  return k
 return ''
y,x=np.mgrid[0:640,0:360]
vignette=Image.fromarray((255*np.clip(1.10-.24*((x-173)/180)**2-.30*((y-273)/320)**2,.46,1)).astype('uint8')).convert('RGB')
from PIL import ImageChops
def grade(im,n):
 rgb={'lane':(.39,.56,.79),'mother':(.32,.45,.63),'threshold':(.67,.78,.93),'latch':(.64,.73,.88),'contact':(.61,.73,.89),'footfall':(.58,.72,.9)}.get(n,(.73,.83,1.02))
 lut=[int(min(255,max(0,2+g*max(0,i-6)*(.78+.22*i/255)+max(0,i-(174 if n=='mother' else 201 if n=='lane' else 219))*(3.75 if n in ('lane','mother') else .21)))) for g in rgb for i in range(256)]
 return ImageChops.multiply(im.point(lut),vignette)
def frames():
 old=list(csv.DictReader(open(M/'qa/MIDNIGHT-V5-editorial.csv')))
 for r in csv.DictReader(open(M/'qa/scenes.csv')):assert v.sha(M/'scenes'/(r['shot']+'.blend'))==r['sha256']
 with open(q/'frames.csv','w') as report:
  w=csv.writer(report);w.writerow(['version','index','shot','local','png','caption'])
  for ver in (6,5):
   with open(W/f'{ver}.rgb','wb') as out:
    for a,z,n,_ in v.shots:
     if a>=1002:break
     new=ver==6 and (W/'scenes'/(n+'.blend')).exists()
     if ver==5 and not any(t==5 and l<z and h>a for t,l,h in ranges):continue
     base=W/'frames'/n if new else v.choose(n)
     for i in range(a,min(1002,z)):
      if ver==5 and not any(t==5 and l<=i<h for t,l,h in ranges):continue
      f=i-v.offset(n)+1;path=base/f'{f:04}.png';sha=v.sha(path)
      if not new:assert old[i]['png_hash']==sha,(n,i)
      im=Image.open(path).convert('RGB');assert im.size==size
      if ver==5:im=im.point(v.street) if n=='lane' else v.grade(im,n)
      else:im=grade(im,n)
      cue=titles(im,ver,i)
      w.writerow([ver,i,n,f,sha,cue])
      if i in (4,27,79,134,168,232,259,279,307,358,423,562,596,655,717,742,788,819,857,907,968):im.save(q/f'view{ver}-{i:04}.png')
      out.seek(i*360*640*3);out.write(im.tobytes())
     print(ver,n,flush=True)
def export():
 source={5:pcm(P/'V5/audio/Mix.flac'),6:pcm(A/'mix.flac')}
 results=json.loads((q/'exports.json').read_text()) if 'combined-only' in sys.argv else {}
 for name,segments in cuts.items():
  if 'combined-only' in sys.argv and name!='comparison':continue
  path=dest/(name+'.mp4')
  tracks=[];count=0
  for ver,a,z in segments:
   take=source[ver][1600*a:1600*z].copy()
   if a:take[:144]*=np.linspace(0,1,144)[:,None]
   take[-144:]*=np.linspace(1,0,144)[:,None];tracks.append(take);count+=z-a
  snd=np.concatenate(tracks)
  from scipy.io.wavfile import write
  write(W/'edit.wav',48000,snd)
  if name=='comparison':
   # Low-level movement in the V5 latch can vanish under inter-frame quantization.
   p=sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-framerate','30','-i','pipe:0','-i',str(W/'edit.wav'),'-vf','scale=out_color_matrix=bt709,format=yuv420p','-threads','2','-c:v','libx264','-preset','veryfast','-crf','16','-force_key_frames','expr:between(n,268,282)+eq(n,166)+eq(n,529)','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(path)],stdin=sp.PIPE)
  else:p=v.encode(path,360,640,W/'edit.wav',0,count/30)
  for ver,a,z in segments:
   with open(W/f'{ver}.rgb','rb') as src:
    src.seek(a*360*640*3)
    for i in range(a,z):
     b=src.read(360*640*3);assert len(b)==360*640*3;p.stdin.write(b)
  p.stdin.close();assert p.wait()==0
  data,actual=inspect(path,count,size)
  data['source_clock']=segments
  data['correlation']=float(np.corrcoef(actual.ravel(),snd.ravel())[0,1])
  print(name,data,flush=True);results[name]=data
  assert not data['black'] and data['peak']<1 and data['correlation']>.99
  (q/'exports.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':
 if 'encode' not in sys.argv:frames()
 if 'frames' not in sys.argv:export()
