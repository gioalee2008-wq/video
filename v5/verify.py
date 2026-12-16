"""Full video and audio decode, PTS, sync and frame correspondence."""
from pathlib import Path
import json,csv,hashlib,subprocess as sp
import numpy as np
V=Path(__file__).resolve().parents[2]/'V5'
def pcm(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-xerror','-v','error','-i',str(p),'-vn','-f','f32le','-']),'<f4').reshape(-1,2)
v=pcm(V/'audio/Mix.flac')
rows=list(csv.DictReader(open(V/'qa/frames.csv')))
pose=list(csv.DictReader(open(V/'qa/pose.csv')))
assert len(rows)==len(pose)==1153
assert {r['master'] for r in rows}=={r['index'] for r in pose}
out={}
for name,count in [('A',182),('B',509),('C',462),('V4-V5',1153)]:
 path=V/'review'/(name+'.mp4')
 def probe(*opts):return json.loads(sp.check_output(['ffprobe','-v','error',*opts,'-of','json',str(path)]))
 video,audio=probe('-show_streams')['streams']
 stamps=probe('-select_streams','v','-show_entries','packet=pts_time')['packets']
 times=sorted(float(p['pts_time']) for p in stamps)
 assert len(times)==count and np.allclose(times,np.arange(count)/30,atol=1e-6,rtol=0)
 assert video['codec_name']=='h264' and video['pix_fmt']=='yuv420p' and audio['codec_name']=='aac' and audio['sample_rate']=='48000'
 assert (video['width'],video['height'])==((720,684) if name=='V4-V5' else (360,640))
 assert abs(float(audio['duration'])-count/30)<.002
 sp.run(['ffmpeg','-nostdin','-xerror','-v','error','-i',str(path),'-map','0:v','-f','null','-'],check=True)
 audio=pcm(path)[:count*1600]
 ref=v.reshape(1800,1600,2)[[int(r['master']) for r in rows if r['cut']==name or name=='V4-V5']].reshape(-1,2)
 corr=np.corrcoef(audio.flatten(),ref.flatten())[0,1]
 assert corr>.985 and len(audio)==count*1600
 out[name]=dict(frames=count,fps=video['avg_frame_rate'],duration=video['duration'],peak=float(abs(audio).max()),mix_correlation=corr,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 print(name,count,corr,flush=True)
(V/'qa/export.json').write_text(json.dumps(out,indent=2))
