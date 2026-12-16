"""Cross-check the encoded review, all original hashes and the private restore set."""
from pathlib import Path
import sys,hashlib,csv,subprocess as sp,json
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v3'))
from plan import V,P,shots,offset
W=P/'V4';D=W/'editorial';Q=W/'qa';A=W/'audio'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def raw(path,*options):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),*options,'-'])
def mono(p):return np.frombuffer(raw(p,'-vn','-ac','1','-f','f32le'),'<f4')
def rows(p):return list(csv.DictReader(open(p)))
info={}
sources=json.loads((V/'editorial/source-sha256.json').read_text())
assert all(sha(P/p)==expected for p,expected in sources.items())
info['v3OriginalHashes']=len(sources)
for n in ['memory','shadow']:assert sha(W/'scenes'/(n+'.blend'))==sha(V/'scenes'/(n+'.blend'))
for n in ('Dialogue.srt','Dialogue_Timing.csv'):assert sha(A/n)==sha(V/'audio'/n)
for n in ['Music','Effects','Dry','Mix','Dialogue']:
    def decoded(ext):return hashlib.sha256(raw(A/(n+'.'+ext),'-f','s24le')).hexdigest()
    assert decoded('flac')==decoded('wav')
dialogue=mono(A/'Dialogue.wav').copy();dry=mono(V/'audio/Dialogue.wav');ab=mono(A/'Take2-AB.wav')
diff=[];cursor=0
cues=rows(A/'Dialogue_Timing.csv');assert len(cues)==16
for c in cues:
    if c['role']=='Creature':
        i,j=[round(float(c[k])*48000) for k in ['start','end']]
        x=ab[cursor:cursor+j-i];cursor+=j-i+17000
        y=ab[cursor:cursor+j-i];cursor+=j-i+34000
        assert (x==dry[i:j]).all() and (y==dialogue[i:j]).all()
        diff.append(float(20*np.log10(x.std()/y.std())))
        dialogue[i:j]=dry[i:j]
assert np.array_equal(dialogue,dry) and max(map(abs,diff))<.002
info['creatureRmsDeltaDb']=diff
with open(D/'shots.csv','w') as out:
    w=csv.writer(out);w.writerow(['name','first','last','local_first','scene_hash','purpose'])
    for a,z,n,purpose in shots:
        if n=='lane':purpose='Head emerges, eyes lock, then planted strides into the lane'
        if n!='black':w.writerow([n,a,z-1,a-offset(n)+1,sha(W/'scenes'/(n+'.blend')),purpose])
        else:w.writerow([n,a,z-1,'','','Cut to black'])
shotrows=rows(D/'frames.csv')
assert len(shotrows)==1800
v3=rows(V/'editorial/frames.csv')
assert all(r['png_sha256']==v3[i]['png_sha256'] for i,r in enumerate(shotrows) if r['shot'] in ('memory','shadow'))
movie=D/'MIDNIGHT-V4-editorial.mp4'
audio=mono(movie);mix=mono(A/'Mix.wav')
from scipy.signal import correlate
lags=[]
for t in [1,23,45,58]:
    i=t*48000;u=audio[i:i+48000];v=mix[i:i+48000]
    lags.append([t,int(correlate(u,v,'full').argmax()-47999),round(float(np.corrcoef(u,v)[0,1]),6)])
assert all(lag==0 and corr>.99 for t,lag,corr in lags)
info['secondsLagSamplesCorrelation']=lags
black=raw(movie,'-an','-vf','select=gte(n\\,1794)','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo')
assert len(black)==360*640*6*3 and max(black)<5
info['blackPeak']=max(black)
for n in ['footfall','contact','mother','lane']:
    r=rows(Q/(n+'.csv'))
    assert not any(x['hits'] for x in r)
    info[n]=[len(r),round(min(float(x['clearance']) for x in r),6)]
# The first audit flagged a fixed listening pose. Resolve against all original key values.
acting=rows(Q/'acting.csv')
listener=(Q/'listener.txt').read_text().splitlines()
for name in ('ask','answer','human'):
    fields=[l.split() for l in listener if l.startswith(name+' ')]
    assert len(fields)>=11 and all(v[-1]==v[-2] for v in fields)
    assert any('jaw' in v[1] and abs(float(v[-1])-.058)<.00001 for v in fields)
for row in acting:
    assert not row['notes'] or (row['notes'].strip()=='offspeaker' and row['shot'] in ('ask','answer','human'))
    if row['hand_triangle_pairs']:assert int(row['hand_triangle_pairs'])==0
    if 510<=int(row['index'])<1260:assert float(row['eyes'])==0
info['humanPerformanceFrames']=sum(bool(row['mouth_height_mm']) for row in acting)
info['gripSamples']=sum(bool(row['hand_triangle_pairs']) for row in acting)
info['movie']=sha(movie)
for file in sorted((W/'optimization').glob('*/*/*.json')):
    meta=json.loads(file.read_text());assert meta['scene']==sha(W/'scenes'/(meta['shot']+'.blend'))
    assert meta['sha256']==sha(file.with_suffix('.png'))
for clip in ['cinema','entrance']:
    out=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(Q/(clip+'.mp4'))]))['streams'][0]
    assert int(out['nb_frames'])==dict(cinema=12,entrance=182)[clip] and out['r_frame_rate']=='30/1'
    sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(Q/(clip+'.mp4')),'-f','null','-'],check=True)
frames=sorted((W/'optimization/motion360/tell').glob('*.png'))
assert len(frames)==12
delta=np.diff(np.array([np.asarray(Image.open(p),np.int16) for p in frames]),axis=0)
info['consecutiveMeanAbsDifference']=abs(delta).mean((1,2,3)).round(3).tolist()
print(json.dumps(info,indent=2))
(Q/'verified.json').write_text(json.dumps(info,indent=2))
