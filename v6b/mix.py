"""Reversible foley overdub. Leave the V6A voice, score and ending alone."""
import json,os,subprocess as sp
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
H=Path(os.getenv('V6A','/dev/shm/midnight6a'))/'audio'
B=Path(os.getenv('V6B','/dev/shm/midnight6b'))/'audio';B.mkdir(exist_ok=True,parents=True)
R=48000
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(p),'-ac','2','-f','f32le','-']),'<f4').reshape(-1,2)
def save(n,x):
 assert abs(x).max()<.98
 sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','-','-c:a','flac',str(B/(n+'.flac'))],input=x.astype('<f4').tobytes(),check=True)
mix=read(H/'mix.flac');speech=read(H/'dialogue.wav')
assert len(mix)==len(speech)==R*60
delta=np.zeros_like(mix);rng=np.random.default_rng(604)
events=[]
def sound(name,frame,pan,length,level,freq,width,end,attack,decay,echo=.16):
 i=round(frame*1600);t=np.arange(round(R*length))/R
 e=np.minimum(1,t/attack)*np.minimum(1,(length-t)/.042)*np.exp(-decay*t/length)
 if width:
  a=signal.sosfilt(signal.butter(2,[max(freq-width,52),freq+width],fs=R,btype='bandpass',output='sos'),rng.standard_normal(len(t)))
  a/=a.std()
 else:a=np.sin(np.cumsum(2*np.pi*(freq+(end-freq)*t/length+1.36*np.sin(t*47))/R))
 x=a*e*level
 for delay,k,side in [(0,1,pan),(.031,echo,-pan),(.083,.36*echo,pan)]:
  j=i+int(R*delay)
  delta[j:j+len(x)] += x[:,None]*np.sqrt([1-side,1+side])*k
 events.append(dict(event=name,index=frame,time=frame/30,pan=pan))
# Short inhale, quilt pulls taut, then the spring under the mattress settles.
for base,gain in [(0,1),(654,.8)]:
 sound('involuntary inhale',base+2,-.08,.49,.032*gain,765,518,0,.13,1.24)
 for d,p in [(6,-.2),(11,.15)]:
  sound('quilt',base+d,p,.24,.020*gain,1870,1160,0,.062,2.1)
 sound('bed spring',base+15,-.24,.624,.029*gain,343,0,249,.018,3.2)
 sound('bedding releases',base+28,.19,.40,.021*gain,476,268,0,.18,1.7)
# Local 34 to 42, hold, then 61 to 67. A distant answer returns over the lane.
for f,p,g in [(212,.58,.052),(219,.45,.031),(242,.4,.068),(247,.36,.028),(306,.26,.046)]:
 sound('joint catch',f,p,.077,g,1409,820,0,.0012,4,.32)
 sound('joint body',f+.18,p,.215,g,551,0,168,.0015,5,.34)
sound('behind cottage',193,.68,.89,.023,268,121,0,.24,1.48)
sound('far gutter',228,-.55,.615,.029,1038,0,1001,.011,4.6)
for k,f in enumerate((265,295,326,353)):
 p=.42-.1*k
 sound('heel on stone',f,p,.248,.047,162,0,87,.004,5,.34)
 sound('water displacement',f+.28,p,.234,.022,2350,1450,0,.008,3.8)
# Door edge loading and release coincide with the keyed resistance.
for f,p,g in [(565,.53,.043),(576,.45,.021),(588,.35,.035),(602,.24,.041),(617,.2,.028)]:
 sound('nail contact',f,p,.123,g,2445,1311,0,.0018,5)
 sound('panel',f,p,.247,g,297,0,242,.007,5)
sound('hinge binds',586,.37,.736,.032,671,0,412,.121,1.5)
sound('wood returns',619,.24,.39,.031,461,0,355,.028,2.8)
level=np.sqrt(np.maximum(0,uniform_filter1d(speech[:,0].astype(float)**2,6200)))
delta*=1-.46*np.clip(level/.08,0,1)[:,None]
save('foley',delta);save('mix',mix+delta)
(B/'events.json').write_text(json.dumps(events,indent=1))
out=read(B/'mix.flac')
assert np.array_equal(out[697*1600:],mix[697*1600:]) and np.max(np.abs(out-mix-delta))<2e-6
print(len(events),'layers, peak',abs(out).max(),'L/R correlation',np.corrcoef(out.T)[0,1])
