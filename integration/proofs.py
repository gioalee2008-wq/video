"""Encode each real-time Cycles window, scan local fluctuations and summarize costs."""
from verify import *
import ast,statistics
# Read only the bounds, without importing bpy in the host Python process.
script=ast.parse(Path(__file__).with_name('render_range.py').read_text())
windows=next(ast.literal_eval(x.value) for x in script.body if isinstance(x,ast.Assign) and getattr(x.targets[0],'id',None)=='proof')
regions={'lane':{'leaves':(115,206,193,270),'puddle':(49,489,139,555),'eaves':(279,132,314,201)},
         'two':{'brows':(200,216,274,275),'pillow shadow':(279,344,329,423)},
         'mother':{'wisps':(78,117,197,211),'ceiling':(213,59,297,108)},
         'tell':{'boy':(104,236,208,339),'wall':(31,176,77,231)}}
def load(n,i):
 p=I/'optimization/proof'/n/f'{i:04d}.png'
 side=json.loads(p.with_suffix('.json').read_text())
 assert side['scene']==sha(I/'scenes'/(n+'.blend')) and side['sha256']==sha(p) and side['index']==i
 im=Image.open(p).convert('RGB')
 assert im.size==(360,640)
 return im,side
def region_scan(stack,box):
 # Small integer registration. Residuals also contain real motion, occlusion and parallax.
 x,y,r,b=box
 vals=[];steps=[];lum=[]
 for j,frame in enumerate(stack):
  patch=frame[y:b,x:r]
  lum.append(float(patch.mean()))
  if j==0:continue
  past=stack[j-1]
  def cost(i,k):return float(abs(past[y+k:b+k,x+i:r+i]-patch).mean())
  v,dx,dy=min((cost(dx,dy),dx,dy) for dx in range(-4,5) for dy in range(-4,5))
  vals.append(v);steps.append([dx,dy])
 return dict(box=box,registered_mae=round(statistics.mean(vals),3),peak_mae=round(max(vals),3),peak_mean_luma_step=round(max(abs(np.diff(lum))),3),peak_step_index=1+int(np.argmax(vals)),offsets=steps)
def do(n):
 a,z=windows[n];side=[];stack=[]
 path=out/(n+'.mp4')
 enc=encode(path,360,640,D/'audio/Mix.flac',a/30,(z-a)/30)
 for i in range(a,z):
  im,info=load(n,i);side.append(info)
  enc.stdin.write(im.tobytes())
  stack.append(np.asarray(im.convert('L'),np.float32))
 enc.stdin.close();assert enc.wait()==0
 media,audio=inspect(path,z-a,(360,640))
 assert len(set(x['sha256'] for x in side))==z-a and not media['black']
 timings=[x['render']+x['frame_eval']+x['png_save'] for x in side]
 warm=[x for x in side if x['file_open'] is None]
 return dict(media=media,indices=[a,z-1],timings=timings,
     warm_wall=statistics.median(x['render']+x['png_save']+x['frame_eval'] for x in warm),
     warm_cpu=statistics.median(x['cpu_seconds'] for x in warm),peak_MiB=max(x['rss_kib'] for x in side)/1024,
     regions={k:region_scan(stack,v) for k,v in regions[n].items()})
if __name__=='__main__':
 for n in sys.argv[1:]:
  result=do(n)
  (Q/(n+'.json')).write_text(json.dumps(result,indent=2))
  print(n,result['warm_cpu'],result['warm_wall'],flush=True)
