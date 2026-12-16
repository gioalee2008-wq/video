"""Temporary non-imitative Flite narration. Cue windows after the prologue are immutable."""
from base import *
import numpy as np,subprocess as sp,json,csv
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
R=48000
lines=[
('In 1953,','In nineteen fifty three,',1.057),
('in Georgia’s Oni region,',"in Georgia's Oh-nee region,",1.045),
('a disturbing fact was recorded.',None,1.034),
('Something could lure people',None,1.024),
('by calling their names at night.',None,1.013),
('In this story,','In this story,',1.007),
('the rule was simple:', 'the rule was simple.',.999),
('at midnight,','At midnight,',.988),
('never open your eyes.',None,.979),
('Even if you hear someone you love.',None,.986),
('But one night,',None,.995),
('a boy decided to stay awake.',None,.98)]
def take(i,text,pitch,rate=1.):
 path=A/f'line{i}.txt';path.write_text(text)
 af=f'aresample=48000,asetrate={round(R*pitch)},aresample=48000,atempo={rate/pitch},highpass=f=80,equalizer=f=2600:t=q:w=1.4:g=1.7'
 x=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-f','lavfi','-i',f'flite=textfile={path}:voice=rms','-af',af,'-f','f32le','-']),'<f4')
 hot=np.where(abs(x)>.004)[0]
 return x[max(0,hot[0]-1250):hot[-1]+2200].astype(float)
if __name__=='__main__':
 sr,ref=wavfile.read(P/'V4/audio/Dialogue.wav')
 assert sr==R and len(ref)==60*R
 speech=ref.copy();speech[:R*21]=0
 cues=[]
 t=.068
 for i,(line,say,pitch) in enumerate(lines):
  tempo=[1.19,1.14,1.12,1.11,1.07,1.08,1.07,1.005,1,1.0,1.055,1.055][i]
  x=take(i,say or line,pitch,tempo)
  x*=.099/x.std()
  x=.72*np.tanh(x/.72)
  x[:450]*=np.linspace(0,1,450);x[-600:]*=np.linspace(1,0,600)
  j=round(t*R);k=j+len(x)
  speech[j:k]=(np.rint(x*(2**23-1)).astype(np.int32)<<8)
  cues.append(dict(start=j/R,end=k/R,text=line,role='Scratch'))
  print(round(t,3),round(k/R,3),line)
  t=k/R+[.09,.12,.40,.055,.42,.084,.17,.186,.265,.30,.09,0][i]
 assert t<21.9
 assert np.array_equal(speech[21*R:],ref[21*R:])
 for r in list(csv.DictReader(open(P/'V4/audio/Dialogue_Timing.csv')))[5:]:
  cues.append(dict(start=float(r['start']),end=float(r['end']),text=r['text'],role=r['role']))
 (A/'cues.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2))
 wavfile.write(A/'dialogue.wav',R,speech)
