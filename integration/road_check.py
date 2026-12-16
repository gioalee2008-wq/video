"""Compare the identical crop at the two sampling caps. No editorial frames are replaced."""
from proofs import *
results={}
for cap in (8,32):
 images=[Image.open(Q/f'road-{cap}-{i}.png').convert('L') for i in range(280,286)]
 assert all(im.size==(153,140) for im in images)
 stack=np.array(images,dtype=np.float32)
 d=region_scan(stack,(31,39,121,105))
 d['bright_area']=[int((p>200).sum()) for p in stack]
 results[cap]=d
 print(cap,d)
(Q/'road.json').write_text(json.dumps(results,indent=2))
