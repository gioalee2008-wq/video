"""Audit actual shot clocks, camera deltas, contact and lighting proofs."""
from edit import *
def rows(n,count):
 data=list(csv.DictReader(open(q/(n+'.csv'))))
 assert len(data)==count,(n,len(data))
 return data
def values(data,k):
 return np.array([float(r[k]) for r in data])
def peak(data,k):
 return round(float(values(data,k).max()),5)
cam=rows('cameras',669);floor=rows('clearance',159);lane=rows('lane',182);hand=rows('hand',84)
assert not any(x['hits'] for x in hand)
assert not any(x['intersections'] for x in floor)
room=[]
for n in ('grip','latch','threshold','one','footfall','contact','mother'):
 data=rows(n,next(z-a for a,z,name,_ in v.shots if name==n))
 assert not any(r['visitorHits'] or r['clothHits'] for r in data)
 room.extend(r for r in data if r['topGap'])
assert len(room)==159 and max(values(room,'eyes'))==0
stats={'cameras':len(cam),'camera_mm':peak(cam,'travel_mm'),'camera_deg':peak(cam,'angle_deg'),
 'cottage_m':min(values(lane,'cottage_m')),'planted_ankle_mm':peak(lane,'drift_mm'),
 'ground_error_mm':max(abs(float(r[k]))*1000 for r in lane for k in ['groundGapL','groundGapR'] if r[k]),
 'door_mm':[fn(values(hand[17:64],'minimum_mm')) for fn in [min,max]],
 'floor_min_m':min(values(floor,'floor_m')),
 'floor_max_m':peak(floor,'floor_m'),
 'bedroom_support_mm':max(peak(floor[:16],'right_step_mm'),peak(floor[17:],'left_step_mm'),peak(floor[29:],'right_step_mm')),
 'foot_switch_mm':float(floor[16]['left_step_mm']),
 'near_post_m':min(values(room,'postGap')),'ceiling_m':min(values(room,'topGap')),
 'walls_m':min(values(room,'wallGap'))}
assert min(stats[k] for k in ['cottage_m','ceiling_m','walls_m','near_post_m'])>0
events=json.loads((A/'events.json').read_text())
for f in (86,116,147,174):assert any(ev[0]=='wet plant' and abs(ev[1]-(6+(f-1)/30))<.001 for ev in events)
for x in (W/'optimization/lighting').glob('*/*.json'):
 data=json.loads(x.read_text())
 assert data['scene']==v.sha(W/'scenes'/(data['shot']+'.blend')) and data['sha256']==v.sha(x.with_suffix('.png'))
assert len(list((W/'optimization/lighting').glob('*/*.json')))==5
print(stats,flush=True)
if 'geometry' not in sys.argv:
 frames=[r for r in rows('frames',1531) if r['version']=='6']
 assert len(set(r['png'] for r in frames))==len(frames)==1002
 for i,r in enumerate(frames):
  assert int(r['index'])==i and int(r['local'])==1+i-v.offset(r['shot'])
  assert r['caption']==next((str(j) for j,c in enumerate(cues,1) if c['start']<=i/30<c['end']),'')
 exports=json.loads((q/'exports.json').read_text())
 assert len(exports)==5
 for n,r in exports.items():
  assert not r['adjacent_equal'] and not r['black'] and r['sha256']==v.sha(dest/(n+'.mp4')),n
 stats['distinct_prologue_frames']=len(frames)
 stats['minimum_audio_correlation']=min(r['correlation'] for r in exports.values())
 stats['maximum_decoded_peak']=max(r['peak'] for r in exports.values())
 (q/'audit.json').write_text(json.dumps(stats,indent=2))
