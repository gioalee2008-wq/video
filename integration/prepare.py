"""Select the approved source for every shot. Keep all earlier versions intact."""
from assemble import *
import shutil
for folder in (Q,out,I/'scenes'):folder.mkdir(parents=True,exist_ok=True)
for a,z,n,_ in shots[:-1]:
 path=I/'scenes'/(n+'.blend')
 if n in ('tell','yes'):
  if not path.exists():print('Restore retake or use performance.py build:',path)
  continue
 src=(W if n in ('shadow','memory') else D)/'scenes'/path.name
 if not path.exists():shutil.copy2(src,path)
 if sha(path)!=sha(src):raise SystemExit('Preserving different scene '+str(path))
