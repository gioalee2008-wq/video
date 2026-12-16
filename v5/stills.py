import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from direct import D
import render_capacity as rc
rc.V=D
for name,f in [('lane',237),('contact',743),('mother',878),('ask',1396)]:
 if name in sys.argv:rc.profile('review540',name,f,f+1,False)
