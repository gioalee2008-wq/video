"""Cost scenarios only, extrapolated from warm Cycles samples. No frame rendering."""
from assemble import *
from statistics import median
def estimate():
 # Proxy selection by material and geometry. No final-resolution timing claimed.
 families={'lane':['lane'],'mother':['mother'],'tell':['tell','ask','yes','answer','human'],
           'two':['grip','latch','vigil','shut','threshold','one','footfall','contact','two','plea','memory','grief','shadow']}
 count={n:sum(z-a for a,z,k,_ in shots if k in group)for n,group in families.items()}
 assert sum(count.values())==1794
 base=high=disk=0;rows={}
 for n in families:
  diag=json.loads((Q/(n+'.json')).read_text())
  c=diag['warm_cpu']/2
  size=median(p.stat().st_size for p in (I/'optimization/proof'/n).glob('*.png'))
  disk+=count[n]*size*9
  base+=count[n]*c*9
  high+=count[n]*c*9*4
  rows[n]=dict(weight=count[n],observed_wall=round(diag['warm_wall'],2),observed_cpu=round(c*2,2),normalized_two_cores=round(c,2),max_RSS_MiB=round(diag['peak_MiB']))
 result=dict(proxies=rows,hours_equal_sampling=round(base/3600,1),hours_4x_sampling=round(high/3600,1),projected_GiB=round(disk/2**30,1))
 print(result);(Q/'estimate.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':estimate()
