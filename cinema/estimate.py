"""Extrapolate five cold frames by shot family. Not a measured steady-state cost."""
import csv,json,os
from pathlib import Path
from shot import qa,verify
out=Path(os.environ['MIDNIGHT_OUTPUT'])
cuts=list(csv.DictReader(open(qa/'timeline.csv')))
frames=list(csv.DictReader(open(qa/'episode.csv')))
families={'lane':['lane','passage'],'grip':['grip','latch','vigil','shut','grief','memory'],
          'mother':['threshold','one','footfall','contact','two','mother','plea'],
          'human':['tell','ask','yes','answer','human'],'shadow':['shadow']}
stats={};seen=set()
for name,i in dict(lane=240,grip=39,mother=855,human=1628,shadow=1777).items():
    d=out/'native'/name
    row=next(c for c in cuts if c['shot']==name)
    verify(d,frames[i],row,'native')
    info=json.loads((d/f'{i:04d}.json').read_text())
    timing=info['render']+info['eval']+info['save_verify']
    group=[c for c in cuts if c['shot'] in families[name]]
    count=sum(int(c['stop_exclusive'])-int(c['start']) for c in group)
    assert set(families[name]).isdisjoint(seen)
    seen.update(families[name])
    stats[name]=dict(index=i,shots=families[name],n=count,seconds=round(timing,2),
        render=round(info['render'],2),open=round(info['load'],2),peak_mib=round(info['peak_kib']/1024,1),
        bytes=info['bytes'],hours=round((timing*count+info['load']*len(group))/3600,3))
assert len(seen)==len(cuts)-1 and sum(x['n'] for x in stats.values())==1794
assert [f['shot'] for f in frames[1794:]]==['black']*6 and len(frames)==1800
hours=sum(x['hours'] for x in stats.values())
size=sum(x['bytes']*x['n'] for x in stats.values())
data=dict(by_scene=stats,projected_cpu_host_hours=round(hours,2),png_GB=round(size/1e9,2),
          png_GiB=round(size/2**30,2),one_largest_frame_per_position_GB=round(max(x['bytes'] for x in stats.values())*1794/1e9,2))
(out/'estimate.json').write_text(json.dumps(data,indent=2)+'\n')
print(data)
