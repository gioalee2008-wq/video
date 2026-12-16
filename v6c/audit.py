"""Collect validated per-export results and test for cadence, light and speech discontinuities."""
import csv,hashlib,json,os,subprocess as sp
from pathlib import Path
import numpy as np
from scipy.io import wavfile
C=Path(os.getenv('V6C','/dev/shm/midnight6c'))
H=Path(os.getenv('V6A','/dev/shm/midnight6a'))
q=C/'qa';r=C/'review'
def table(n):
 return list(csv.DictReader(open(q/(n+'.csv'))))
def check(n):
 d=json.loads((q/(n+'.json')).read_text())
 assert hashlib.sha256((r/(n+'.mp4')).read_bytes()).hexdigest()==d['sha256']
 return d
result={'episode':check('episode'),'opening_voice':json.loads((C/'audio/cues.json').read_text())[0]['role']}
roll=table('episode')
assert len(roll)==1800 and len(set(x['png'] for x in roll if x['png']))==1794
titles=[x for x in roll if x['caption']]
result['caption_bounds']=[func(int(row[field]) for row in titles) for field,func in zip(('left','top','right','bottom'),(min,min,max,max))]
result['caption_count']=len(set(x['caption'] for x in titles))
edges=table('edge')
assert len(edges)==84 and not any(x['collisions'] for x in edges)
result['tested_door_frames']=len(edges)
result['hand_door_bvh_intersections']=0
result['hold_box_gaps_mm']={k:[func(float(row[k]) for row in edges[23:60]) for func in (min,max)] for k in ('index','middle','ring','little','thumb')}
result['mouth_control_onset_minus_energy_frames']={}
sr,x=wavfile.read(H/'audio/dialogue.wav')
assert sr==48000
energy=np.sqrt(np.mean((x.astype(float).reshape(-1,1600)/2**31)**2,axis=1))
acting=table('acting')
for name in ['tell','ask','yes','answer','human']:
 segment=[row for row in acting if row['shot']==name]
 indices=np.array([int(row['index']) for row in segment])
 boy=segment[0]['speaker']=='Boy'
 speaker,listener=('boy_jaw','father_open') if boy else ('father_open','boy_jaw')
 assert len(set(row[listener] for row in segment))==1
 lead=next(int(row['index']) for row in segment if float(row[speaker])>.02)
 audible=indices[energy[indices]>np.max(energy[indices])*.055]
 result['mouth_control_onset_minus_energy_frames'][name]=lead-int(audible[0])
for key in ('opening','village','door'):
 d=check(key)
 raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(r/(key+'.mp4')),'-an','-pix_fmt','gray','-f','rawvideo','-'])
 y=np.frombuffer(raw,'u1').reshape(60,512,288)
 delta=np.abs(np.diff(y.mean(axis=(1,2))))
 # Differences include real motion, compression and noise. Report the worst frame for inspection.
 dif=np.abs(np.diff(y.astype('int16'),axis=0)).mean(axis=(1,2))
 d['max_mean_luma_step_255']=float(delta.max())
 d['peak_change_global_index']=int(dif.argmax()+1+d['first'])
 d['median_pixel_difference']=float(np.median(dif))
 d['max_pixel_difference_mean']=float(dif.max())
 rows=table(key)
 stats=[json.loads((C/'optimization/motion'/row['shot']/('%04d.json'%int(row['index']))).read_text()) for row in rows]
 assert len(stats)==60 and all(s['settings']==stats[0]['settings'] for s in stats)
 if 'cycles' in result:assert result['cycles']==stats[0]['settings']
 result['cycles']=stats[0]['settings']
 result[key]=d
(q/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['mouth_control_onset_minus_energy_frames'])
for n in ('opening','village','door'):
 d=result[n];print(n,d['peak_change_global_index'],d['max_mean_luma_step_255'],d['median_pixel_difference'],d['max_pixel_difference_mean'])
