"""Run the existing evaluated geometry tests on changed shots, plus camera and timing checks."""
import os,sys,csv,runpy,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from director import *
import direct
direct.D=W
if 'clearance' in sys.argv:
 direct.shots=[r for r in shots if r[2] in ('footfall','contact','mother')]
 runpy.run_path(str(P/'midnight/v5/clearance.py'))
elif 'camera' in sys.argv:
 with (W/'qa/cameras.csv').open('w') as out:
  w=csv.writer(out);w.writerow(['shot','index','travel_mm','angle_deg','door_deg','eyes'])
  for a,z,n,_ in shots:
   if not (W/'scenes'/(n+'.blend')).exists():continue
   s=open_scene(W/'scenes'/(n+'.blend'));last=None
   for i in range(a,z):
    s.frame_set(i-offset(n)+1);m=s.camera.matrix_world.copy()
    if last is None:last=m
    ang=math.degrees(last.to_quaternion().rotation_difference(m.to_quaternion()).angle)
    face=s.objects.get('Acting V2 • Face')
    eye=max(face[k] for k in face.keys() if k.startswith('open_')) if face else ''
    w.writerow([n,i,(m.translation-last.translation).length*1000,min(ang,360-ang),math.degrees(s.objects['door_hinge'].rotation_euler.z) if n=='threshold' else '',eye])
    last=m
   out.flush()
else:runpy.run_path(str(P/'midnight/v5/contact.py'))
