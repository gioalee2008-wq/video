from plan import D,V
import csv,json,numpy as np,soundfile as sf
folder=V/'audio'
def read(path):
    x,r=sf.read(path,dtype='float32')
    assert r==48000
    return x
def db(x):return round(float(10*np.log10(max(1e-12,(x*x).mean()))),2)
for name in ('Dialogue.wav','Dialogue_Timing.csv','Dialogue.srt'):
    assert (D/name).read_bytes()==(folder/name).read_bytes()
dlg,fx,music,mix=[read(folder/(n+'.wav')) for n in ['Dialogue','Effects','Music','Mix']]
assert dlg.shape==(2880000,) and mix.shape==fx.shape==music.shape==(2880000,2)
err=abs(mix-(dlg[:,None]+fx+music)).max()
assert err<4e-7
subs=(folder/'Dialogue.srt').read_text().strip().split('\n\n')
cues=list(csv.DictReader((D/'Dialogue_Timing.csv').open()))
assert len(cues)==len(subs)==16
def sec(t):
    h,m,s=t.replace(',','.').split(':')
    return float(h)*3600+float(m)*60+float(s)
measure=[]
for r,sub in zip(cues,subs):
    start,end=float(r['start']),float(r['end'])
    number,times,*words=sub.splitlines()
    a,z=map(sec,times.split(' --> '))
    assert number==r['cue'] and abs(start-a)<.001 and abs(end+.1-z)<.0011
    assert r['text']==' '.join(words)
    clip=read(D/'clips'/r['clip'])
    i=round(start*48000)
    cut=slice(i,i+len(clip))
    assert np.array_equal(dlg[cut],clip)
    measure.append([number,db(clip),db((fx[cut]+music[cut]).mean(axis=1))])
print('cue / voice RMS / mono bed RMS',measure,'sum residual',err)
(V/'qa/audio.json').write_text(json.dumps(dict(cue_voice_bed_dBFS=measure,peak=float(abs(mix).max()),sum_error=float(err),correlation=float(np.corrcoef(mix.T)[0,1])),indent=2))
