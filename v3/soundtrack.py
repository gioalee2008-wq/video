"""Original stereo Foley and restrained score against the unchanged dialogue master."""
from plan import D,V
import numpy as np, soundfile as sf, shutil,csv,json
R=48000
out=V/'audio'
rng=np.random.default_rng(713)
N=60*R
dialogue,sr=sf.read(D/'Dialogue.wav',dtype='float32')
assert sr==R and len(dialogue)==N
for f in ('Dialogue.wav','Dialogue.srt','Dialogue_Timing.csv'):shutil.copy2(D/f,out/f)
fx=np.zeros((N,2),np.float32); music=np.zeros_like(fx)
events=[]
def wave(d,f,band=0,fall=0):
 n=round(d*R);t=np.arange(n)/R
 if band:
  freq=np.fft.rfftfreq(n,1/R)
  a=np.fft.irfft(np.fft.rfft(rng.standard_normal(n))*np.exp(-.5*((freq-f)/band)**2),n)
  return a/max(1e-9,a.std())
 return np.sin(2*np.pi*(f*t+.5*fall*t*t))
def put(start,d,f,g,pan=0,band=0,attack=.01,decay=3,fall=0,score=False):
 a=wave(d,f,band,fall);t=np.arange(len(a))/R
 env=np.minimum(1,t/attack)*np.minimum(1,(d-t)/min(.19,d*.35))*np.exp(-t*decay/d)
 i=round(start*R);j=min(N,i+len(a))
 (music if score else fx)[i:j]+=((env*a*g)[:j-i,None]*np.sqrt([1-pan,1+pan])).astype('float32')
def hit(t,pan,power=1):
 events.append([t,'footfall',pan])
 for f,d,g,b in [(74,.41,.085,0),(152,.31,.022,18),(630,.13,.019,460),(2000,.09,.005,720)]:
  put(t,d,f,g*power,pan,b,.004,5,-79)
def crack(t,pan):
 events.append([t,'neck crack',pan])
 for i,offset in enumerate([0,.031,.079,.123]):
  for delay,g,p in [(0,1,pan),(.138,.19,-pan),(.24,.08,pan)]:
   put(t+offset+delay,.09,1400-i*190,.055*g/(i+1)**.6,p,810,.0005,8)
   put(t+offset+delay,.14,402-i*46,.071*g/(i+1)**.6,p,0,.001,7,-980)
for a,b,level in [(0,5.9,.004),(6,12.08,.008),(12,26.88,.004),(27.8,34,.002),(35,41.82,.003),(42,57.6,.0035)]:
 for pan,f in [(-.75,145),(.75,196)]:
  put(a,b-a,f,level,pan,91,.4,.7)
  put(a,b-a,1120,level*.22,pan,550,.7,1)
for t in [4.1,18.48,20.56,23.98]:
 put(t,.78,281,.021,.48,7,.12,3)
 put(t,.65,533,.013,.48,0,.085,2,-93)
for t,p,g in [(7.03,.37,.34),(8.42,.2,.44),(18.98,.62,.49),(20.51,.45,.61),(21.7,.37,.72),(23.94,.26,1)]:hit(t,p,g)
for f in [112,151]:crack(6+(f-1)/30,.24)
for t in [1.31,2.53,13.04,16.43,17.19,22.83,25.78,30.68,34.12,40.3,42.68,47.54]:
 put(t,.41,890,.016,-.2,515,.07,3)
 put(t+.04,.32,390,.009,-.24,124,.05,3)
for t in [.36,2.7,14.7,17.75,21.09,26.02,30.36,33.12,39.02,41.06,45.54,48.98]:
 put(t,.61,1430,.009,-.08,580,.18,1.9)
 put(t,.39,479,.011,-.02,215,.13,1.4)
for t in [24.62,24.71,24.81]:
 put(t,.14,641,.03,.38,0,.001,6,-502)
 put(t,.09,823,.022,.38,480,.002,5)
for t in [43.2,43.73,44.41,46.24]:
 put(t,.29,2130,.0023,-.64,0,.069,1.7,1170)
for a,d,root in [(0,5.78,55),(6.13,5.74,49),(13,8.68,55),(22.96,3.86,52),(27.12,6.78,61.74),(35.28,6.23,73.416),(48.95,8.95,55)]:
 for k,(ratio,g) in enumerate([(1,.024),(2.008,.015),(3,.008),(4.23,.004),(6.02,.002)]):
  put(a,d,root*ratio,g,(-1)**k*.28,0,d*.61,.58,(-1)**k*.08,True)
for t in [35.63,37.96,40.16]:
 put(t,1.54,437 if t<38 else 415,.012,-.31,0,.024,3,0,True)
for t in np.arange(16.74,21.64,.86):
 put(t,.26,64,.035,0,0,.011,4,-99)
 put(t+.167,.19,79,.02,0,0,.014,4,-75)
# Leave the final whisper alone in the mix.
env=np.sqrt(np.mean(dialogue.reshape(-1,480)**2,axis=1))
duck=1-.46*np.convolve(np.clip(env*21,0,1),np.ones(26)/26,'same')
music*=np.repeat(duck,480)[:,None]
fx*=np.repeat(.35+.65*duck,480)[:,None]
mix=dialogue[:,None]+fx+music
assert np.max(abs(mix))<.95
for name,data in [('Effects',fx),('Music',music),('Mix',mix)]:
 sf.write(out/(name+'.wav'),data,R,subtype='PCM_24')
print('Peak dBFS',20*np.log10(abs(mix).max()),'mono correlation',np.corrcoef(mix.T)[0,1])
(out/'sync.json').write_text(json.dumps(events))
# Band energy features for continuously weighted mouth controls.
buf=np.pad(dialogue,(960,960))
features=[]
for i in range(1800):
 a=buf[i*1600:i*1600+1920];power=abs(np.fft.rfft(a*np.hanning(len(a))))**2
 e=np.sqrt((a*a).mean());low,mid,hi,fric=[power[x:y].sum() for x,y in [(3,20),(20,42),(42,108),(108,380)]]
 total=low+mid+hi+fric+1e-8
 features.append([min(1,e*11),mid/total,low/total,hi/total,fric/total])
np.save(out/'speech.npy',np.array(features))
