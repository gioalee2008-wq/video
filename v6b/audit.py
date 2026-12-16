"""V6B overlay audit including carried V6A measurements for unchanged shots."""
from cut import *
def rows(file,count):
 r=list(csv.DictReader(file.open()))
 assert len(r)==count,(file,len(r))
 return r
def verify():
 for base in [H,B]:
  for row in (base/'SHA256SUMS').read_text().splitlines():
   h,p=row.split('  ');assert v.sha(base/p)==h
 lane=rows(q/'lane.csv',182);door=rows(q/'hand.csv',84)
 cam=rows(q/'cameras.csv',420)
 hands=rows(q/'touch.csv',19)
 for n,length in [('one',64),('grip',90)]:
  cloth=rows(q/(n+'.csv'),length)
  assert not any(r['clothHits'] or float(r['eyes']) for r in cloth)
 assert not any(r['hits'] for r in door)
 assert all(abs(float(r['door_deg'])+.36*180/np.pi)<.001 for r in cam if r['shot']=='threshold' and int(r['index'])<566)
 inherited=[]
 for n,length in [('contact',26),('mother',104),('footfall',29)]:
  inherited+=rows(H/'qa'/(n+'.csv'),length)
 assert not any(r['visitorHits'] or r['clothHits'] for r in inherited)
 stats=dict(ceiling_inherited_mm=round(1000*min(float(r['topGap']) for r in inherited),3),
  max_camera_step_mm=max(float(r['travel_mm']) for r in cam),max_rotation_deg=max(float(r['angle_deg']) for r in cam),
  door_gap_mm=[fn(float(r['minimum_mm']) for r in door[16:68]) for fn in (min,max)],
  hands_mm=[fn(float(r[k+'_hand_mm']) for k in ('left','right') for r in hands if r['shot'] in ('grip','one')) for fn in (min,max)],
  min_cottage_bound_mm=1000*min(float(r['cottage_m']) for r in lane),
  max_planted_ankle_mm=max(float(r['drift_mm']) for r in lane),
  max_ground_proxy_mm=max(1000*abs(float(r[k])) for r in lane for k in ('groundGapL','groundGapR') if r[k]))
 print(stats,flush=True)
 assert stats['min_cottage_bound_mm']>0 and stats['max_planted_ankle_mm']<1
 return stats
def temporal():
 stats={}
 with (q/'light.csv').open('w') as out:
  w=csv.writer(out);w.writerow(['pass','shot','frame','mean_luma','mean_luma_change','mean_abs_pixel_change'])
  for kind,base in [('motion',B/'optimization/motion'),('studio',B/'frames')]:
   for n in changed:
    if kind=='motion' and n=='one':continue
    files=sorted((base/n).glob('*.png'));assert len(files)==(15 if kind=='motion' else dict(grip=90,threshold=84,lane=182,one=64)[n])
    last=None;ds=[]
    for p in files:
     im=np.asarray(Image.open(p).convert('L'),dtype=float)
     if last is None:last=im
     d=abs(im.mean()-last.mean());step=np.abs(im-last).mean()
     ds.append(d);w.writerow([kind,n,p.stem,im.mean(),d,step]);last=im
    stats[kind+'_'+n]=max(ds)
 return stats
if __name__=='__main__':
 result=verify()
 if 'geometry' not in sys.argv:
  result['max_luma_step']=temporal()
  for n in ('preview','comparison','motion'):
   meta=json.loads((q/(n+'.json')).read_text())
   assert v.sha(dest/(n+'.mp4'))==meta['sha256'] and not meta['black'] and not meta['adjacent_equal']
   r=rows(q/(n+'.csv'),meta['frames'])
   if n=='preview':
    assert len(set(t['png'] for t in r))==len(r)==1002
    assert all(int(t['index'])==i and t['caption']==raw[i]['caption'] for i,t in enumerate(r))
    assert sum(t['png']!=raw[i]['png'] for i,t in enumerate(r))==420
   result[n]=meta
  (q/'audit.json').write_text(json.dumps(result,indent=2))
  print(result['max_luma_step'])
