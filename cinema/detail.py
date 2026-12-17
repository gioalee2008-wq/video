"""Compare like-for-like pre-compositor native pixel regions and check adjacent frames."""
from pathlib import Path
import hashlib, os, json
import numpy as np
from PIL import Image
out=Path(os.environ['MIDNIGHT_OUTPUT'])
def read(name,i):
    path=out/name/'lane'/f'{i:04}.png'
    meta=json.loads(path.with_suffix('.json').read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
    assert meta['spec']['index']==i and meta['spec']['config']['border']==[620,1040,904,1352]
    pic=np.asarray(Image.open(path),dtype=np.float32)
    assert pic.shape==(312,284,3)
    return pic,meta['render']
ref,fixed=read('detail-fixed',240)
series=[read('detail',i) for i in range(240,243)]
y=np.stack([p for p,t in series])
diff=np.abs((y[0]-ref)[32:-32,32:-32])
delta=np.diff(y,axis=0)
assert all(np.any(a) for a in delta)
data=dict(native_region=[284,312],fixed16_s=fixed,adaptive_s=[x[1] for x in series],
          mean_abs_rgb_vs_fixed=float(diff.mean()),p95_abs_rgb_vs_fixed=float(np.percentile(diff,95)),
          mean_abs_rgb_steps=np.abs(delta).mean(axis=(1,2,3)).tolist(),
          mean_brightness_steps=delta.mean(axis=(1,2,3)).tolist())
(out/'detail.json').write_text(json.dumps(data,indent=2)+'\n')
Image.fromarray(np.hstack([ref,*y]).astype('uint8')).save(out/'details.png')
print(data)
