from pathlib import Path
import soundfile as sf,numpy as np,csv,json,re,hashlib
root=Path('/workspace/production/recovered-assets/MIDNIGHT_Updated_Dialogue');out=root.parent/'audit'
rows=list(csv.DictReader((root/'Dialogue_Timing.csv').open(newline='')))
mix,rate=sf.read(root/'Dialogue.wav',dtype='int32');expected=np.zeros_like(mix,dtype=np.int64);checks=[]
for r in rows:
 clip,sr=sf.read(root/'clips'/r['clip'],dtype='int32');start=round(float(r['start'])*rate);end=start+len(clip)
 assert sr==rate and end<=len(mix)
 expected[start:end]+=clip.astype(np.int64)
 checks.append({'cue':int(r['cue']),'clip':r['clip'],'start':float(r['start']),'duration':len(clip)/sr,'end_error_seconds':end/rate-float(r['end']),'exact_in_mix':bool(np.array_equal(mix[start:end],clip)),'nonzero_samples':int(np.count_nonzero(clip))})
result={'rate':rate,'duration':len(mix)/rate,'channels':1,'subtype':sf.info(root/'Dialogue.wav').subtype,'cues':len(rows),'matches_clip_assembly_exactly':bool(np.array_equal(mix.astype(np.int64),expected)),'peak_dbfs':float(20*np.log10(np.max(np.abs(mix.astype(np.float64)))/2**31)),'checks':checks,'transcription_or_listening_performed':False}
(out/'audio-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
