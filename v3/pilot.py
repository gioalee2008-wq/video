"""Measure decoded native shots, separately from the compressed diagnostic."""
from plan import V
import cv2 as c,numpy as np,json
c.setNumThreads(1)
for name in ('lane','contact'):
    prev=None
    records=[]
    for path in sorted((V/'frames'/name).glob('????.png')):
        stat=json.loads(path.with_suffix('.json').read_text())
        gray=c.imread(str(path),0)
        assert gray.shape==(1280,720)
        idx=int(path.stem)
        row={k:stat[k] for k in ('index','seconds','rss_kib','bytes')}
        if prev is not None and prev_idx==idx-1:
            flow=c.calcOpticalFlowFarneback(gray,prev,None,.5,3,19,3,5,1.2,0)
            y,x=np.indices(gray.shape,dtype='float32')
            err=c.absdiff(gray,c.remap(prev,x+flow[:,:,0],y+flow[:,:,1],c.INTER_LINEAR,borderMode=c.BORDER_REPLICATE))
            row.update(warped_mean=float(err.mean()),warped_above12=float(np.mean(err>12)),changed_pixels=int(np.count_nonzero(prev!=gray)),luma_change=float(gray.mean()-prev.mean()))
        records.append(row)
        prev,prev_idx=gray,idx
    print(name,records[-1])
    (V/'qa'/(name+'-pilot.json')).write_text(json.dumps(records,indent=2))
