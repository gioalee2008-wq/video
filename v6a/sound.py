"""Sound-first scratch edit. Preserve the recorded lines and return to the locked mix."""
from base import *
import numpy as np,subprocess as sp,json
from scipy import signal
from scipy.ndimage import uniform_filter1d
from scipy.io import wavfile
R=48000;N=60*R
def read(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-f','f32le','-']),'<f4').reshape(N,-1)
def save(n,a):
 assert np.isfinite(a).all() and abs(a).max()<1
 sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','f32le','-ar',str(R),'-ac','2','-i','pipe:0','-c:a','flac',str(A/(n+'.flac'))],input=a.astype('<f4').tobytes(),check=True)
old=read(P/'V5/audio/Mix.flac')
vox=read(A/'dialogue.wav')
assert np.array_equal(vox[21*R:],read(P/'V4/audio/Dialogue.wav')[21*R:])
t=np.arange(N)/R
def env(*points):return np.interp(t,*zip(*points))[:,None]
fx=read(P/'V5/audio/Effects.flac')*env((0,.18),(5.88,.18),(6,1),(12,1),(12.4,.65),(17.9,.62),(18.18,.13),(20.72,.13),(21,.72),(23.3,.92),(25.3,.87),(26.7,.16),(27.7,.07),(28,.34),(32.9,.55),(33.25,1))
score=read(P/'V4/audio/Music.wav')*env((0,.14),(26,.14),(27,.0),(32,.05),(33.3,1))
rng=np.random.default_rng(1953)
events=[]
def layer(name,start,d,freq,g,pan=0,bw=0,slope=0,rise=.02,tail=3,music=False,wobble=0):
 count=round(d*R);i=round(start*R);u=np.arange(count)/R
 if bw:
  z=signal.sosfilt(signal.butter(2,[max(45,freq-bw),freq+bw],fs=R,btype='bandpass',output='sos'),rng.normal(size=count))
  z/=z.std()
 else:z=np.sin(2*np.pi*(freq*u+.5*slope*u*u)+wobble*np.sin(12*u+1.7*np.sin(u*2.1)))
 z*=np.minimum(1,u/rise)*np.minimum(1,(d-u)/min(.55,d*.29))*np.exp(-tail*u/d)*g
 bus=score if music else fx
 bus[i:i+count]+=z[:,None]*np.sqrt([1-pan,1+pan])
 events.append((name,start,round(start*30),round(g,5)))
def snap(at,p,g):
 for j,delta in enumerate((0,.028,.069,.164)):
  level=g/(1+j*.68)
  layer('dry joint',at+delta,.092,2120-270*j,.088*level,p,1060,rise=.001,tail=8)
  layer('cavity',at+delta,.142,506-j*49,.108*level,p,slope=-2010,rise=.002,tail=6)
def boards(at,p,g):
 layer('wood',at,.733,364,.048*g,p,slope=-153,rise=.065,wobble=1.7)
 layer('hinge',at,.477,807,.016*g,p,57,rise=.11)
 layer('weight',at,.438,127,.059*g,p,slope=-115,rise=.012)
def brush(at,p,g,d):
 for freq,width,ratio in [(307,133,1),(1090,483,.51),(2570,1470,.33)]:
  layer('friction/air',at,d,freq,.031*g*ratio,p,width,rise=d*.33,tail=1.44)
# A sound preceding each visible cause. Catch and recoil, fingertips overhead, knob, hinge.
snap(.013,-.42,.88);boards(.126,-.23,.82);brush(.076,-.13,1.66,.42);brush(.61,.21,1.1,.97)
snap(1.145,.26,.52);brush(1.91,.46,.9,.82)
for a,g in [(3.14,.74),(4.37,.37),(4.78,.91),(5.51,.39)]:boards(a,.51,g)
# V5 step and crack transients travel with the original ground targets.
brush(5.61,.43,1.1,1.54);snap(7.21,.4,.63);snap(8.245,.27,.83)
for f in (86,116,147,174):
 a=6+(f-1)/30
 layer('wet plant',a,.238,504,.053,.22,298,rise=.003,tail=5)
 brush(a-.18,.14,.38,.43)
brush(12.77,-.25,1,.91);brush(16.46,-.27,1.25,.71)
# Door pressure, three separate nail catches, spring-back, cloth and bedside contact.
for a in (18.707,18.834,18.936,20.422,24.665,24.751):
 layer('nail',a,.114,809,.065,.38,slope=-1265,rise=.001,tail=7)
 layer('click',a,.063,1886,.042,.34,790,rise=.001,tail=6)
for a,g in [(18.83,.72),(19.55,.96),(20.58,.74),(23.735,.82),(24.176,.51),(24.68,.46)]:boards(a,.33,g)
snap(19.34,.33,.63);brush(20.14,.33,.7,.845);brush(21.74,-.34,1.16,.612)
brush(23.02,.36,.9,.55);brush(25.03,-.28,1.4,.53);brush(27.18,.51,.62,.704)
brush(30.45,-.22,.68,.87);brush(32.77,-.14,.67,.51)
# Unresolved falling interval. Let it disappear behind the imitation.
for a,d,hz,g in [(0,3.62,149,.034),(3.06,2.7,145,.021),(5.92,5.75,111,.031),(12.37,4.1,146,.019),(16.75,4.05,145,.028),(21.16,4.67,109,.027),(25.2,1.65,139,.036),(30.46,2.42,149,.019)]:
 for j,(ratio,amp) in enumerate(((1,1),(2.007,.72),(2.117,.41),(3.012,.26),(5.072,.15))):
  layer('bow',a,d,hz*ratio,g*amp,(-1)**j*.38,slope=-.55*ratio,rise=.31*d,tail=.46,music=True,wobble=.47)
 layer('rosin',a,d,hz*4,g*.27,.38,49,rise=d*.43,tail=.37,music=True)
for at in (1.166,3.27,6.18,8.36,11.53,17.96,19.84,24.66,27.019):
 layer('resonance',at,1.13,541,.018,-.28,slope=-6,rise=.035,tail=3,music=True,wobble=.11)
duck=1-.46*np.clip(np.sqrt(np.maximum(0,uniform_filter1d(vox[:,0].astype(float)**2,8100)))/.075,0,1)[:,None]
score*=duck;fx*=.70+.30*duck
fade=env((32.96,0),(33.26,1))
mix=vox+fx+score
mix=(1-fade)*mix+fade*old
print('peak',abs(mix).max(),'RMS',mix.std(), 'corr',np.corrcoef(mix.T)[0,1])
save('fx',fx);save('score',score);save('mix',mix)
assert np.array_equal(read(A/'mix.flac')[34*R:],old[34*R:])
(A/'events.json').write_text(json.dumps(events,indent=1))
