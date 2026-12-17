"""Make a silent lighting reel from matching V6D Cycles frames. Keep the film's audio uncut."""
from pathlib import Path
import csv,hashlib,json,os,subprocess as sp
from PIL import Image
import numpy as np
P=Path(__file__).resolve().parents[2]
out=Path(os.environ['MIDNIGHT_OUTPUT'])
cache=Path(os.environ.get('V6C','/dev/shm/midnight6c'))/'optimization/motion'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=json.loads((P/'midnight/v6d/verification.json').read_text())
assert sha(P/'V6D/review/MIDNIGHT-V6D.srt')==checks['srt_sha256']
assert sha(Path(os.environ.get('V6D','/dev/shm/v6d'))/'audio/mix.flac')==checks['mix_sha256']
assert sha(P/'V6D/review/episode.mp4')==checks['sha256']
cuts={c['shot']:c for c in csv.DictReader(open(P/'V6D/qa/timeline.csv'))}
tmp=out/'motion.partial.mp4'
args=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','288x512','-framerate','30','-i','pipe:0','-an','-c:v','libx264','-threads','2','-crf','15','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)]
proc=sp.Popen(args,stdin=sp.PIPE)
results={};seen=set()
for name,a in [('grip',0),('lane',208),('threshold',560)]:
    gray=[]
    for i in range(a,a+60):
        p=cache/name/f'{i:04d}.png'
        data=json.loads(p.with_suffix('.json').read_text());settings=data['settings']
        assert data['scene']==cuts[name]['scene_sha256'] and data['index']==i and data['shot']==name
        assert data['sha256']==sha(p) and data['sha256'] not in seen
        assert settings['engine']=='CYCLES' and settings['shutter']==.5 and settings['spp']==8
        seen.add(data['sha256'])
        im=Image.open(p).convert('RGB')
        assert im.size==(288,512)
        if name=='threshold':
            lut=np.rint(np.interp(np.arange(256),[0,4,10,22,56,110,180,255],[0,10,24,44,79,132,194,255])).astype(int).tolist()
            im=im.point(lut*3)
        gray.append(np.asarray(im.convert('L')))
        proc.stdin.write(im.tobytes())
    y=np.array(gray,dtype=np.float32)
    step=np.abs(np.diff(y.mean(axis=(1,2))))
    delta=np.abs(np.diff(y,axis=0)).mean(axis=(1,2))
    assert delta.min()>0
    results[name]=dict(first=a,count=60,max_luma_step=float(step.max()),peak_step_index=int(a+1+step.argmax()),
                       max_mean_abs_difference=float(delta.max()),median_mean_abs_difference=float(np.median(delta)))
proc.stdin.close()
assert proc.wait()==0
raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(tmp),'-f','rawvideo','-pix_fmt','gray','-'])
y=np.frombuffer(raw,'u1').reshape(180,512,288)
assert np.all(np.any(y[1:]!=y[:-1],axis=(1,2)))
probe=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','frame=pts_time:stream=duration,width,height,r_frame_rate','-of','json',str(tmp)]))
times=[float(x['pts_time']) for x in probe['frames']]
assert np.allclose(times,np.arange(180)/30,rtol=0,atol=1e-6) and float(probe['streams'][0]['duration'])==6
tmp.replace(out/'motion.mp4')
results.update(stream=probe['streams'][0],sha256=sha(out/'motion.mp4'))
(out/'motion.json').write_text(json.dumps(results,indent=2)+'\n')
print(results)
