"""Render 48k stems on the unchanged master clock. Run with the existing host Python."""
import numpy as np, csv, subprocess as sp
from scipy import signal
from scipy.ndimage import uniform_filter1d
from pathlib import Path
from scipy.io import wavfile
P=Path(__file__).resolve().parents[2]
A=P/'V4/audio';W=P/'V5/audio';W.mkdir(exist_ok=True)
R=48000
N=60*R
def stem(n):
    sr,x=wavfile.read(A/(n+'.wav'))
    assert sr==R and len(x)==N
    return x.astype(float)/2**31
dry,voice,score=map(stem,['Dry','Dialogue','Music'])
rng=np.random.default_rng(610)
fx=np.zeros((N,2))
def noise(n,hz,width):
    a=signal.sosfilt(signal.butter(2,[max(52,hz-width),hz+width],fs=R,btype='bandpass',output='sos'),rng.normal(size=n))
    return a/a.std()
def save(name,x):
    assert np.isfinite(x).all() and abs(x).max()<1
    sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac',str(1 if x.ndim==1 else 2),'-i','-','-c:a','flac',str(W/(name+'.flac'))],input=x.astype('<f4').tobytes(),check=True)
# Advance over V4 noise draws so the same foley takes follow the new picture.
for row in csv.DictReader(open(A/'Dialogue_Timing.csv')):
    if row['role']=='Creature':
        i,j=[round(float(row[k])*R) for k in ['start','end']]
        rng.normal(size=j-i)
def sound(a,d,hz,level,p=0,band=0,attack=.005,decay=3,slide=0,flutter=0):
    n=round(d*R);i=round(a*R);t=np.arange(n)/R
    env=np.minimum(t/attack,1)*np.minimum((d-t)/min(d*.3,.55),1)*np.exp(-decay*t/d)
    tone=noise(n,hz,band) if band else np.sin(2*np.pi*(t*hz+slide*t*t/2)+flutter*np.sin(17*t+.32*np.sin(4*t)))
    track=fx
    track[i:i+n]+=((env*tone*level)[:,None]*np.sqrt([1-p,1+p]))
def crack(t,p,g=1):
    for j,dt in enumerate([0,.019,.061,.088,.14]):
        for delay,m,pan in [(0,1,p),(.123,.21,-p),(.219,.11,p*.6)]:
            strength=m*g/(1+j*.35)
            sound(t+dt+delay,.065,1850-j*138,.087*strength,pan,1230,.0008,7)
            sound(t+dt+delay,.159,470-j*47,.097*strength,pan,0,.001,8,-1460)
def step(a,p,level):
    for delay,g in [(0,1),(.052,.4),(.176,.13)]:
        sound(a+delay,.38,104,level*g*.102,p,0,.005,5,-148)
        sound(a+delay,.196,239,.042*level*g,p,128,.003,4)
        sound(a+delay,.22,1510,.027*level*g,p,1230,.006,4)
def friction(a,d,p,g):
    for f,w in [(380,234),(1340,600),(3480,1230)]:
        sound(a,d,f,g*440/(f+120),p,w,.28*d,1.8)
def wood(a,p,g):
    sound(a,.85,287,g,p,0,.1,2,-107,flutter=1.32)
    sound(a,.47,591,.52*g,p,14,.07,2)
    friction(a,.38,p,g*.77)
# Rooms, air and discrete offscreen gestures
for a,z,amp in [(0,5.96,.006),(6,12.05,.011),(12.1,26.46,.005),(27.66,33.13,.003),(35,41.7,.004),(42,53.87,.0045)]:
    for p in [-.68,.68]:
        sound(a,z-a,202+32*p,amp,p,108,.31,.48)
        sound(a,z-a,1250,amp*.28,p,590,.47,.7)
for a,p,g in [(.02,-.47,.042),(3.59,.62,.041),(6.12,.53,.032),(10.12,.08,.021),(18.42,.56,.056),(20.87,.3,.036),(24.49,.25,.03),(32.9,-.18,.022),(51.89,-.57,.015)]:wood(a,p,g)
for a,p,g in [(2.78,.62,.61),(6.52,.55,.46),(7.53,.35,1.2),(8.48,.33,.63),(10.13,.09,.83),(17.91,.52,.52),(26.89,.02,1.05),(57.98,.37,.52)]:crack(a,p,g)
for f in [86,116,147,174]:step(6+(f-1)/30,.37-.004*(f-90),.68+.002*(f-92))
for a,p,g in [(19.23,.61,.48),(20.66,.51,.63),(21.63,.4,.64),(23.767,.32,.97),(24.16,.32,.66)]:step(a,p,g)
for a in [24.63,24.72,24.79]:
    sound(a,.182,644,.034,.35,0,.001,6,-522)
    sound(a,.11,1260,.018,.35,761,.003,5)
for a in [.23,1.26,5.19,7.13,8.38,9.76,11.35,12.34,14.71,16.77,17.27,21.91,23.34,25.27,28.74,31.92,34.31,40.75,43.05,45.39,47.39,48.71]:
    friction(a,.47 if a<6 or a>12 else .88,.36 if 5<a<12 else -.25,.031)
for a in [1.81,6.83,8.08,11.12,15.39,17.61,20.02,22.84,25.91,30.47,33.45,39.08,41.4,47.33]:
    sound(a,.83,932,.015,.23,560,.24,1.53)
    sound(a,.69,389,.018,-.18,85,.18,1.89)
for a in [16.7,17.53,18.34,19.14,19.9,20.63,21.28,23.06,23.71,24.3,24.88,25.45,26]:
    sound(a,.27,92,.071,0,0,.016,4,-170);sound(a+.153,.19,123,.033,0,0,.009,4,-210)
# Dawn. Outside birds, a ticking clock and a china rattle.
for a in [42.14,42.48,44.77,46.33,47.49]:
    sound(a,.26,2190,.011,-.6,0,.04,1.9,1830,flutter=2.6)
for j in range(10):sound(42.07+j,.08,984-j%2*110,.022,-.42,121,.001,8)
for a in [42.74,42.83]:
    for hz in [1041,1681,2760]:sound(a,.29,hz,.009,-.54,0,.002,6)
# The second hinge scrape starts as the door breaks its hold.
sound(57.58,.79,360,.021,.45,60,.51,.23)
wood(4.77,.58,.047)
energy=np.sqrt(np.maximum(0,uniform_filter1d(dry*dry,9600)))
fx*=1-.2808*np.clip(energy[:,None]/.065,0,1)
mix=voice[:,None]+score+fx
for n,x in [('Effects',fx),('Mix',mix)]:
    print(n,abs(x).max(),x.std(),np.corrcoef(x.T)[0,1]);save(n,x)
assert abs(mix).max()<.88
