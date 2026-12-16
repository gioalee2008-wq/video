import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
sys.path.insert(0,str(P/'midnight/v3'))
import render_capacity as rc
rc.V=W
rc.CAPACITY_PRESETS['lighting']=(450,800,12,4,.10)
for shot,f in [('grip',28),('lane',255),('threshold',595),('contact',743),('mother',865)]:
 if shot in sys.argv:rc.profile('lighting',shot,f,f+1,False)
