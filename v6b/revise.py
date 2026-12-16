"""V6B scene overlays. Only the four affected shots have new files."""
import os,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'v6b'))
sys.path.insert(0,str(root/'v6a'))
from director import *
H=W
B=Path(os.getenv('V6B','/dev/shm/midnight6b'))
for dirname in ('scenes','frames','qa','review','audio'):(B/dirname).mkdir(parents=True,exist_ok=True)
changed=('lane','grip','threshold','one')
def street(s):
 # Look over a porch rail near camera. Retire only the additional V6A gate.
 for o in list(s.objects):
  if o.type!='MESH' or not o.active_material or not o.active_material.name.startswith('Rain-dark gate'):continue
  o.hide_render=True;wood=o.active_material
 L.box((2.6,.116,.089),(.4,5.88,1.156),wood,.011,(0,.051,0))
 for i in range(10):L.box((.038,.071,1.144),(-.52+.22*i,5.88,.56),wood,.007)
 camera(s,(.08,4.45,1.385),(1.645,10.55,1.53),34,(.42,.49,-.085),(-.51,-.28,.03))
 rig=s.objects['Visitor Rig'];bones=rig.pose.bones
 names=['Head','Neck','Crown right','Crown left','Clavicle.R','Clavicle.L']
 poses={}
 for f in range(1,183):
  s.frame_set(f);poses[f]={k:bones[k].rotation_quaternion.copy() for k in names}
 for f in poses:
  def e(a,z):return ramp((f-a)/(z-a))
  def add(k,axis,t):key(bones[k],'rotation_quaternion',f,poses[f][k]@Quaternion(axis,t))
  tilt=.125*e(34,42)-.218*e(61,67)+.093*e(91,111)
  look=.122*pulse(f,22,38,51)-.10*pulse(f,55,66,89)+.178*pulse(f,127,139,178)
  add('Head',(0,0,1),tilt-.116*pulse(f,118,129,155))
  add('Neck',(0,1,0),look)
  for side,j,sign in [('L','left',1),('R','right',-1)]:
   add('Clavicle.'+side,(1,0,0),sign*(.088*pulse(f,52,74,102)-.052*pulse(f,126,146,173)))
   add('Crown '+j,(0,0,1),sign*(.082*pulse(f,39,46,60)-.093*pulse(f,65,72,87)))
 s.objects['Cool edge from lane'].data.energy=73
def build(n):
 s=open_scene(H/'scenes'/(n+'.blend'))
 if n=='lane':street(s)
 else:
  from room import inside
  inside(s,n)
 s.frame_set(1);b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(B/'scenes'/(n+'.blend')),compress=True)
 return s
def config(s,n):
 render_settings(s,n)
 if n in ('grip','one'):
  from room import cast
  cast(s,n,True)
if __name__=='__main__':
 editorial.root=editorial.V=B;editorial.configure=config
 for a,z,n,_ in shots:
  if n not in changed or n not in sys.argv:continue
  if 'build' in sys.argv:s=build(n)
  if 'test' in sys.argv:
   s=open_scene(B/'scenes'/(n+'.blend'));config(s,n)
   for f in {'lane':[1,44,68,100,136,154,182],'grip':[2,11,26,41,74],'threshold':[4,18,32,52,69,81],'one':[5,28,50]}[n]:
    s.frame_set(f);s.render.filepath=str(B/'qa'/f'{n}-{f:03}.png');b.ops.render.render(write_still=True)
  if 'render' in sys.argv:editorial.render_shot(n,a,z)
