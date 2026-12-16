"""Build only new shot versions. One-based local frames preserve the V5 clock."""
import sys,os,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
sys.path.insert(0,str(P/'midnight/v5'))
from direct import open_scene,preview,shots,offset,b,Vector,Quaternion,camera,L,key,pose_ctrl,ramp,editorial
from mathutils import Matrix
from math import sin,pi
import numpy as np
def pulse(f,a,z,end):
 return ramp((f-a)/(z-a))-ramp((f-z)/(end-z))
def take_hand(s):
 # Isolate a copy of the approved weighted mesh for the insert and its projected wall shadow.
 import bmesh
 src=s.objects['Visitor'];rig=s.objects['Visitor Rig'];rig.animation_data_clear()
 for k in rig.pose.bones:k.matrix_basis=Matrix.Identity(4)
 ob=src.copy();ob.data=src.data.copy();ob.name='Visitor | insert';s.collection.objects.link(ob)
 ob.hide_render=False;ob.visible_camera=True;ob.hide_viewport=False
 group=ob.vertex_groups.new(name='Hand insert')
 ids={g.index for g in src.vertex_groups if g.name.endswith('.L') and g.name not in ['Upper arm.L','Clavicle.L','Thigh.L','Shin.L','Foot.L']}
 mesh=bmesh.new();mesh.from_mesh(ob.data);layer=mesh.verts.layers.deform.active
 remove=[v for v in mesh.verts if not any(i in ids and w>.25 for i,w in v[layer].items())]
 bmesh.ops.delete(mesh,geom=remove,context='VERTS');mesh.to_mesh(ob.data);mesh.free()
 ob.parent=None;ob.matrix_world=Matrix.Identity(4)
 rig.matrix_world=Matrix.Identity(4)
 # Armature modifier space remains local under a common animated pivot.
 pivot=b.data.objects.new('Insert projection',None);s.collection.objects.link(pivot)
 for k in [rig,ob]:k.parent=pivot;k.matrix_parent_inverse=Matrix.Identity(4);k.matrix_basis=Matrix.Identity(4)
 return pivot,ob,rig
def digits(r,f,curl):
 for j,k in enumerate(('little','ring','middle','index')):
  for m in (1,2,3):
   bone=r.pose.bones[f'{k}.0{m}.L']
   key(bone,'rotation_quaternion',f,Quaternion((1,0,0),curl(j,m)*[0,.4,1,.74][m])@Quaternion((0,0,1),(.07*(1.5-j) if m==1 else 0)))
def shadow(s,n):
 p,hand,rig=take_hand(s)
 hand.data.materials.clear();hand.data.materials.append(L.M.principled('Wall umbra',(.009,.014,.024),.95)[0])
 hand.visible_shadow=False
 p.rotation_euler=(0,0,pi/2);p.scale=(.004,2.13,2.14)
 for f in range(1,s.frame_end+1):
  u=ramp((f-1)/24);pause=ramp((f-34)/17);exit=ramp((f-54)/32)
  x=-.71+.6*u+.083*pause+.53*exit
  z=.45-.89*u+.065*pause+.77*exit
  if n=='one':x=.19-.86*ramp((f-6)/49);z=-.61+.22*ramp(f/50)
  key(p,'location',f,(x,2.394,z))
  digits(rig,f,lambda j,m:.07+.48*pulse(f,18+j*4,38+j*5,75+j*3))
 if n=='grip':
  camera(s,(-.40,.125,1.43),(.21,1.85,1.112),36,(.12,.19,-.08),(.04,.03,-.156))
  h=s.objects['boy_rig'].pose.bones['head'];face=s.objects['Acting V2 • Face']
  qs={}
  for f in range(1,91):s.frame_set(f);qs[f]=h.rotation_quaternion.copy()
  for f in range(1,91):
   flinch=pulse(f,3,10,29);lock=pulse(f,15,25,82)
   key(h,'rotation_quaternion',f,qs[f]@Quaternion((1,0,0),.093*flinch)@Quaternion((0,1,0),-.13*lock))
   pose_ctrl(face,f,jaw=.046+.24*flinch+.096*lock,seal=.32*pulse(f,24,32,54),strain_L=.67+.32*lock,strain_R=.66+.32*flinch)
   key(s.objects['lampshade'],'rotation_euler',f,(.04*sin(.56*f)*math.exp(-max(f-5,0)/17),.07*flinch,0))
   key(s.objects['char_fill'].data,'energy',f,2.35-1.15*lock)
 else:camera(s,(-.50,.18,1.49),(.20,1.83,1.02),37,(.04,.16,-.07),(0,0,-.06))
def door(s,n):
 h=s.objects['door_hinge'];h.animation_data_clear()
 early=n=='latch'
 if early:
  camera(s,(-.876,-2.11,1.085),(1.73,-1.03,1.14),36,(.20,-.097,.025))
 else:
  camera(s,(-.032,-.317,1.23),(1.597,-1.236,1.227),39,(.164,-.099,-.057),(-.37,.152,.062))
  pivot,hand,rig=take_hand(s);pivot.parent=h
  aim=Matrix.Rotation(1.03,3,'Z')@Matrix(((0,0,1),(-1,0,0),(0,-1,0)))
  pivot.rotation_euler=aim.to_euler()
  hand.visible_shadow=True
 for f in range(1,s.frame_end+1):
  def ease(a,z):return ramp((f-a)/(z-a))
  if early:
   angle=.006-.104*ease(5,14)+.035*ease(16,26)-.312*ease(51,75)+.015*ease(76,85)
   key(s.objects['door_knob'],'location',f,(-.06,-.74,.98-.019*pulse(f,3,8,19)-.009*pulse(f,37,43,53)))
  else:
   angle=-.36-.123*ease(17,29)-.506*ease(37,69)+.026*ease(69,83)
   digits(rig,f,lambda j,m:.035+(.27+.04*j)*pulse(f,6+3*j,24+j*2,66+2*j))
   # Local x crosses the leading edge. Bring the most prominent knuckle up to the wood.
   sx=-(aim@Vector((.31,-.1,.825+.101*ease(2,18)-.081*ease(64,79)))).x
   key(pivot,'location',f,(sx,-.56,1.3-.099*ease(28,68)))
  key(h,'rotation_euler',f,(0,0,angle))
  key(s.objects['hall'].data,'energy',f,1+49*abs(angle))
 if not early:
  for f in range(1,85):
   s.frame_set(f);ev=hand.evaluated_get(b.context.evaluated_depsgraph_get())
   v=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)
   pts=v@np.array(aim).T
   band=pts[np.abs(pts[:,0]+pivot.location.x)<.0215]
   inset=-float(band[:,1].max()) if len(band) else -.46
   key(pivot,'location',f,(pivot.location.x,-.8188+inset-.023*(1-ramp((f-5)/12))-.016*ramp((f-64)/15),pivot.location.z))
def visit(s,n):
 r=s.objects['Visitor Rig'];bones=r.pose.bones
 if n=='lane':
  camera(s,(.255,4.60,1.32),(1.85,10.56,1.56),35,(.255,.48,.095),(-.405,-.39,-.06))
  # Sightline through the gate. The legs travel behind the wet timber rather than a picture mask.
  wood=L.M.wood('Rain-dark gate',(.013,.008,.006),(.13,.054,.019))
  for x,w,z,ht in [(.07,.15,1.0,2.19),(1.37,.193,1.05,2.3),(.70,1.45,1.19,.142),(.70,1.45,.64,.11)]:
   L.box((w,.125,ht),(x,6.435,z),wood,.009)
  for j in range(9):
   x=.148+j*.15
   L.box((.088,.052,1.335+.055*sin(j)),(x,6.505,.689),wood,.006)
  L.box((1.53,.068,.082),(.70,6.342,1.352),wood,.006,(0,-.187,0))
  s.objects['Cool edge from lane'].data.energy=54
 names=['Head','Neck','Clavicle.R','Clavicle.L','Crown rear']
 orig={}
 for f in range(1,s.frame_end+1):
  s.frame_set(f);orig[f]={k:bones[k].rotation_quaternion.copy() for k in names}
 for f in range(1,s.frame_end+1):
  def turn(k,axis,v):key(bones[k],'rotation_quaternion',f,orig[f][k]@Quaternion(axis,v))
  if n=='lane':
   glance=pulse(f,30,43,64)-.66*pulse(f,63,76,103)
   tilt=.196*ramp((f-32)/12)-.076*ramp((f-56)/10)-.38*ramp((f-66)/10)+.25*ramp((f-97)/16)
   turn('Head',(0,0,1),-tilt);turn('Neck',(0,1,0),.209*glance)
   turn('Crown rear',(0,0,1),.085*sin(f*.26)*pulse(f,36,76,115))
   for side,sign in [('L',1),('R',-1)]:turn('Clavicle.'+side,(1,0,0),sign*.095*pulse(f,62,89,123))
   digits(r,f,lambda j,m:.06+.22*pulse(f,65+j*3,96+2*j,130+3*j))
def render_settings(s,n):
 preview(s,n)
 for m in b.data.materials:
  if n=='lane' and m.name.startswith(('Blue-grey','Gape','Aged enamel')):m.diffuse_color=(.009,.013,.024,1)
  if n=="mother" and m.name.startswith("Half light"):m.diffuse_color=(.007,.010,.017,1)
  if m.name.startswith('Wall umbra'):m.diffuse_color=(.009,.012,.018,1)
  if m.name.startswith('Rain-dark'):m.diffuse_color=(.047,.026,.017,1)
def build(n):
 s=open_scene(M/'scenes'/(n+'.blend'))
 if n in ('grip','one'):shadow(s,n)
 elif n in ('latch','threshold'):door(s,n)
 elif n=='lane':visit(s,n)
 else:
  from bedside import approach
  approach(s,n)
 s.frame_set(30 if n=='contact' else 1)
 b.ops.wm.save_as_mainfile(filepath=str(W/'scenes'/(n+'.blend')),compress=True)
 return s
if __name__=='__main__':
 b.context.preferences.filepaths.save_version=0
 editorial.root=editorial.V=W;editorial.configure=render_settings
 for a,z,n,_ in shots:
  if n not in sys.argv:continue
  if 'render' in sys.argv:
   editorial.render_shot(n,a,z);continue
  s=build(n) if 'build' in sys.argv else open_scene(W/'scenes'/(n+'.blend'))
  if 'save' in sys.argv:continue
  render_settings(s,n)
  for f in {'grip':[8,28,54,81],'lane':[1,48,76,112,143,182],'latch':[36,75],'threshold':[1,24,45,62,81],'one':[12,45],'contact':[30,46,55],'footfall':[4,21],'mother':[4,38,73,104]}.get(n,[19,40]):
   s.frame_set(f);s.render.filepath=str(W/'qa'/f'{n}-{f:03}.png');b.ops.render.render(write_still=True)
