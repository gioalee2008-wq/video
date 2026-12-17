"""V6D. Grade the locked source images and render only the revised inscription in Blender."""
from pathlib import Path
import sys,os,csv,json,subprocess as sp
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy import signal
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'midnight/v6c'))
from mix import flac,write
import episode as e
V=e.C;D=Path(os.environ.get('V6D','/dev/shm/v6d'))
A=D/'audio';Q=D/'qa';R=D/'review'
for p in (A,Q,R):p.mkdir(parents=True,exist_ok=True)
rate=48000
def mix():
 assert e.v.sha(V/'audio/mix.flac')=='99978a23e94efec4810fe4b4c12c1ad2285f676e9fae342815e42b6fb15d1c94'
 original=flac(V/'audio/mix.flac')
 sr,speech=wavfile.read(e.H/'audio/dialogue.wav')
 assert sr==rate and speech.dtype==np.int32 and len(speech)==60*rate
 voice=speech.astype(float)/2**31
 cues=json.loads((V/'audio/cues.json').read_text())
 stop=21*rate
 bed=original-voice[:,None]
 # Align the approved caption phrases to the single recorded performance.
 take=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(A/'George.mp3'),'-ar','48000','-ac','1','-f','f32le','-']),'<f4')
 words=json.loads((A/'words.json').read_text())
 assert len(take)==936960 and ' '.join(w['text'] for w in words)==' '.join(a['text'] for a in cues[:12])
 cursor=0
 for k,row in enumerate(cues[:12]):
  count=len(row['text'].split())
  start=words[cursor]['start'];end=words[cursor+count-1]['end']
  end=min(end,19.52)
  row.update(start=start,end=end,role='George')
  cursor+=count
 # The first consonant of 'Something' slightly precedes the provider's timestamp.
 cues[2]['end']=5.20;cues[3]['start']=5.24
 assert cursor==len(words)
 # Preserve the delivery change at the street cut while protecting the quiet line on phones.
 seconds=np.arange(len(take))/rate
 gain=np.interp(seconds,[0,8.36,8.78,16.3,16.68,19.52],[0,0,3.6,3.6,2.6,2.6])
 x=take*10**(gain/20)
 over=np.maximum(0,abs(x)-.53)
 x=np.sign(x)*(np.minimum(abs(x),.53)+.16*np.tanh(over/.16))
 voice[:stop]=0;voice[:len(x)]=x
 wavfile.write(A/'George.wav',rate,x.astype('float32'))
 (A/'opening.json').write_text(json.dumps(cues[:12],indent=2,ensure_ascii=False))
 assert all(0<=a['start']<a['end']<=b['start'] for a,b in zip(cues,cues[1:]))
 assert np.array_equal(voice[stop:],speech[stop:].astype(float)/2**31)
 # Give the Foley transients space without lifting the sustained bed under dialogue.
 t=np.arange(len(voice))/rate
 activity=np.clip(np.sqrt(np.maximum(0,uniform_filter1d(voice**2,7200)))/.065,0,1)
 presence=signal.sosfilt(signal.butter(2,[1250,3900],fs=rate,btype='bandpass',output='sos'),bed,axis=0)
 gate=np.interp(t,[0,32.85,33.1],[1,1,0])
 bed-=presence*(gate*activity*.22)[:,None]
 accents=[193,247,265,295,306,326,353,565,586,602,619,711,740]
 boost=np.zeros(len(t))
 for f in accents:
  boost+=.22*np.interp(t-f/30,[-.048,0,.055,.22],[0,1,.87,0])
 bed*=1+(boost*(1-.65*activity))[:,None]
 # Hold the imitation and later dialogue mix sample-exact. Ease into the original mix before Mother.
 w=np.interp(t,[0,26.76,27.30],[1,1,0])[:,None]
 mixed=(voice[:,None]+bed)*w+original*(1-w)
 write(A/'mix.flac',mixed)
 assert np.array_equal(flac(A/'mix.flac')[rate*28:],original[rate*28:])
 (A/'cues.json').write_text(json.dumps(cues,indent=2,ensure_ascii=False))
 print('Voice:',cues[0]['role'],'peak',abs(mixed).max(),'mono peak',abs(mixed.mean(1)).max(),flush=True)
def picture():
 src=P/'V6C/qa'
 timeline=list(csv.DictReader(open(src/'timeline.csv')))
 source=list(csv.DictReader(open(src/'episode.csv')))
 assert len(source)==1800 and e.v.sha(src/'timeline.csv')=='0fffaa80e7ecf9b4eab945f7c74828ed7680469dd02f6d2a36294c101d371f4b'
 subs=e.captions()
 info=json.loads((Q/'memorial.json').read_text())
 for cut in timeline:
  n=cut['shot'];tag=cut['source']
  if n=='memory':
   assert info['original']==cut['scene_sha256'] and e.v.sha(D/'scenes/memory.blend')==info['copy']
   cut.update(source='V6D',scene_sha256=info['copy'])
   base=D/'frames/memory'
  elif tag=='V5':base=e.v.choose(n)
  elif n!='black':base={'V6A':e.H,'V6B':e.B,'V6C':V}[tag]/'frames'/n
  for i in range(int(cut['start']),int(cut['stop_exclusive'])):
   row=source[i];assert row['shot']==n and int(row['index'])==i
   if n=='black':
    yield e.Image.new('RGB',(360,640)),(i,n,'','','','','','','');continue
   f=int(row['local']);path=base/f'{f:04}.png';h=e.v.sha(path)
   if n!='memory':assert h==row['png'],(n,i)
   with e.Image.open(path) as pic:
    if n=='memory':assert int(pic.info['Frame'])==f and Path(pic.info['File']).name=='memory.blend'
    im=pic.convert('RGB')
   if n in ('lane','passage'):im=e.paint(im,'lane')
   elif i<1050:im=e.old.grade(im,n)
   else:im=e.v.grade(im,n)
   yield im,(i,n,f,h,*e.draw(im,n,i,subs))
 with open(Q/'timeline.csv','w') as stream:
  w=csv.DictWriter(stream,fieldnames=list(timeline[0]));w.writeheader();w.writerows(timeline)
if __name__=='__main__':
 mix()
 if 'audio-only' not in sys.argv:
  e.C,e.Q,e.A,e.out,e.frames=D,Q,A,R,picture
  e.export('episode')
  (R/'MIDNIGHT-V6C.srt').replace(R/'MIDNIGHT-V6D.srt')
