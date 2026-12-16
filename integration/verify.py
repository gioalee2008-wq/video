"""Check master clock, intact sources, last cut, decoded sound and caption layout."""
from assemble import *
import numpy as np
def probe(path,*opts):
 return json.loads(sp.check_output(['ffprobe','-v','error',*opts,'-of','json',str(path)]))
def pcm(path):
 return np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-xerror','-v','error','-i',str(path),'-vn','-f','f32le','-']),'<f4').reshape(-1,2)
def inspect(path,count,size):
 v,a=probe(path,'-show_streams')['streams']
 assert (v['codec_name'],v['pix_fmt'],v['avg_frame_rate'],a['codec_name'],a['sample_rate'],a['channels'])==('h264','yuv420p','30/1','aac','48000',2)
 assert (v['width'],v['height'])==size
 assert abs(float(a['duration'])-count/30)<.002 and abs(float(v['duration'])-count/30)<.0001
 pts=probe(path,'-select_streams','v','-show_entries','packet=pts_time')['packets']
 assert len(pts)==count and np.allclose(sorted(float(p['pts_time']) for p in pts),np.arange(count)/30,atol=1e-6,rtol=0)
 raw=sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-an','-pix_fmt','gray','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
 black=[];m=[]
 for i in range(count):
  f=np.frombuffer(raw.stdout.read(size[0]*size[1]),'u1')
  assert f.size==size[0]*size[1]
  if f.max()<5:black.append(i)
  if i:m.append(round(float(np.abs(f.astype('i2')-prior).mean()),4))
  prior=f
 assert not raw.stdout.read(1) and raw.wait()==0
 audio=pcm(path)[:count*1600]
 assert len(audio)==count*1600
 return dict(sha256=sha(path),frames=count,rate=v['avg_frame_rate'],resolution=size,seconds=v['duration'],black=black,peak=float(abs(audio).max()),adjacent_equal=[i+1 for i,x in enumerate(m) if x==0]),audio
if __name__=='__main__':
 name='MIDNIGHT-V5-editorial'
 metadata,audio=inspect(out/(name+'.mp4'),1800,(360,640))
 assert metadata['black']==list(range(1794,1800))
 original=pcm(D/'audio/Mix.flac')
 metadata['sample_correlation']=float(np.corrcoef(original.flatten(),audio.flatten())[0,1])
 assert metadata['sample_correlation']>.99 and metadata['peak']<1
 frames=list(csv.DictReader(open(Q/(name+'.csv'))))
 assert len(frames)==1800
 for i,r in enumerate(frames):
  assert int(r['index'])==i
  cue=next((str(k) for k,(a,z,t) in subs.items() if a<=i/30<z),'')
  assert r['cue']==cue
  if i<1794:assert int(r['local'])==i-offset(r['shot'])+1
 metadata['caption_bounds']=[fun(int(r[k]) for r in frames if r['cue']) for fun,k in [(min,'x1'),(min,'y1'),(max,'x2'),(max,'y2')]]
 metadata['distinct_png_hashes']=len(set(r['png_hash'] for r in frames[:-6]))
 with (Q/'scenes.csv').open('w') as o:
  w=csv.writer(o);w.writerow(['shot','start','last','sha256','source'])
  for a,z,n,_ in shots[:-1]:
   orig=W if n in ('memory','shadow') else D
   path=I/'scenes'/(n+'.blend')
   h=sha(path)
   if n not in ('tell','yes'):assert h==sha(orig/'scenes'/path.name)
   w.writerow([n,a,z-1,h,orig.name if n not in ('tell','yes') else 'retake'])
 speech=list(csv.DictReader(open(Q/'speech.csv')))
 assert len(speech)==166 and not any(x['hand_hits'] or float(x['feet_mm']) or float(x['dad_jaw']) for x in speech)
 metadata['max_wrist_step_mm']=max(float(x['wrist_step_mm'])for x in speech)
 print(metadata);(Q/'episode.json').write_text(json.dumps(metadata,indent=2))
