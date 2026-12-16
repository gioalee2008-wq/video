"""Retain V6B speech and Foley. Rebalance the nondialogue bus around the picture."""
from pathlib import Path
import os,sys,json
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
import subprocess as sp
H=Path(os.getenv('V6A','/dev/shm/midnight6a'));B=Path(os.getenv('V6B','/dev/shm/midnight6b'));C=Path(os.getenv('V6C','/dev/shm/midnight6c'))
R=48000;A=C/'audio';A.mkdir(exist_ok=True,parents=True)
def flac(p):
 return np.frombuffer(sp.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-f','f32le','-']),'<f4').reshape(-1,2)
def write(p,x):
 assert np.max(np.abs(x))<.98 and np.isfinite(x).all()
 sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i','-','-c:a','flac',str(p)],input=x.astype('<f4').tobytes(),check=True)
def mix():
 original=flac(B/'audio/mix.flac')
 sr,old=wavfile.read(H/'audio/dialogue.wav')
 assert sr==R and old.ndim==1 and len(old)==R*60
 voice=old.astype(float)/2**31
 room=original-voice[:,None]
 cues=json.loads((H/'audio/cues.json').read_text())
 if (A/'George.wav').exists():
  sr,take=wavfile.read(A/'George.wav')
  assert sr==R and take.ndim==1 and len(take)<21*R and take.dtype==np.float32
  voice[:R*21]=0;voice[:len(take)]=take
  cues=json.loads((A/'opening.json').read_text())+cues[12:]
 assert np.array_equal(voice[R*21:],old[R*21:].astype(float)/2**31)
 # Keep the keyed heel transients and the head cracks. Give the held looks and imitation space.
 levels=[(0,.93),(1.3,.73),(2.82,.57),(3.1,.91),(5.65,.83),(6.19,.61),(6.97,.91),(7.41,.96),(7.63,.44),(7.92,.56),(8.06,.95),(9.18,.69),(9.47,.88),(10.54,.78),(10.78,.98),(11.95,.95),(12.39,.56),(14.33,.68),(16.09,.57),(16.6,.90),(18.27,.61),(18.67,.72),(19.46,.51),(20.03,.83),(20.69,.81),(21.04,.44),(21.68,.32),(21.96,.67),(22.90,.7),(23.3,.94),(24.8,.94),(25.02,.63),(25.86,.70),(26.4,.27),(26.86,.86),(27.23,.4),(27.65,.04),(27.93,.035),(28.72,.45),(30.2,.48),(31.35,.18),(32.68,.54),(33.36,.94),(34.2,.65),(34.77,.07),(35.22,.06),(35.91,.59),(36.34,.71),(38.8,.82),(41.73,.51),(42.07,.92),(44.68,.75),(48.9,.70),(49.29,.38),(49.50,.64),(51.75,.69),(52.63,.08),(53.11,.13),(53.45,.57),(55.88,.72),(56.72,.83),(57.34,1)]
 gains=np.interp(np.arange(len(old))/R,*zip(*levels))
 energy=np.sqrt(np.maximum(0,uniform_filter1d(voice**2,7900)))
 gains*=1-.17*np.clip(energy/.09,0,1)
 room*=gains[:,None]
 # Release the nail tips successively. Contact onsets come from the measured edge test.
 for j,frame in enumerate([566,568,570,571,612,614]):
  i=frame*1600;t=np.arange(4800)/R
  tick=np.sin(2*np.pi*((1210-j*72)*t-1700*t*t))+.46*np.sin(2*np.pi*(2501-68*j)*t)
  y=np.minimum(t/.0017,1)*np.exp(-93*t)*tick*.027
  room[i:i+len(t)]+=y[:,None]*np.array([.61,.94])
 out=room+voice[:,None]
 out[57*R+R//2:]=original[57*R+R//2:]
 write(A/'mix.flac',out)
 assert np.array_equal(flac(A/'mix.flac')[58*R:],original[58*R:])
 (A/'cues.json').write_text(json.dumps(cues,indent=2,ensure_ascii=False))
 (A/'automation.json').write_text(json.dumps(levels))
 print('opening',cues[0]['role'],'peak',abs(out).max(),'mono peak',abs(out.mean(1)).max(),'L/R correlation',np.corrcoef(out.T)[0,1])
if __name__=='__main__':mix()
