"""Edit V4 copies only. Local frame 1 maps to the first frame in each shot except contact."""
import sys,os,math
from pathlib import Path
P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'midnight'/d) for d in ['v5','v4','v3']]
from build import W,stage,editorial,b,Vector,Quaternion,key,pose_ctrl,ramp,camera,configure,L,shots,offset
import numpy as np
from math import pi,exp,sin
D=P/'V5'
cache=Path(os.getenv('V5_CACHE','/dev/shm/midnight5'))
def open_scene(path):
 b.ops.wm.open_mainfile(filepath=str(path),use_scripts=False)
 return b.context.scene
def preview(s,n):
 configure(s,n)
 sh=s.display.shading
 if n!='lane':
  sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=.47;sh.curvature_valley_factor=1.18
  s.display.matcap_ssao_distance=.19;s.display.matcap_ssao_samples=8
 if n in stage.morning:
  from acting import eyes
  eyes(s)
 if n=='lane':
  for m in b.data.materials:
   if m.name.startswith('Cold white'):m.diffuse_color=(1,1,1,1)
   if m.name.startswith('Blue-grey'):m.diffuse_color=(.028,.04,.069,1)
   if m.name.startswith('Rain'):m.diffuse_color=(.19,.23,.27,1)
 if n in ('latch','threshold'):
  for m in b.data.materials:
   if m.name.startswith('Spill'):m.diffuse_color=(1,.53,.12,1)
 s.render.image_settings.compression=25
def entrance(s):
 # slightly lower sightline along the lane, ease in to the peek, then let him approach
 camera(s,(.32,4.66,1.26),(1.84,10.61,1.52),33,(.16,.46,.09),(-.48,-.39,-.05))
 r=s.objects['Visitor Rig'];bones=r.pose.bones;r.animation_data_clear()
 for k in bones:k.matrix_basis=k.matrix_basis.Identity(4)
 b.context.view_layer.update()
 def place(name,pt):
  k=bones[name];key(k,'location',f,(r.matrix_world@k.bone.matrix_local).inverted()@Vector(pt))
 def turn(name,x=0,y=0,z=0):
  key(bones[name],'rotation_quaternion',f,Quaternion((0,1,0),y)@Quaternion((1,0,0),x)@Quaternion((0,0,1),z))
 for f in range(1,183):
  def e(a,z):return ramp((f-a)/(z-a))
  peek=e(12,46)-.88*e(71,108)
  watch=e(28,50)-.86*e(76,110)+.31*e(122,134)-.24*e(148,171)
  turnbody=e(92,147)
  x=3.29-.245*e(9,49)-.47*e(67,90)-.51*e(91,117)-.16*e(119,131)-.34*e(132,154)-.32*e(156,179)
  y=10.86-.053*peek-.13*e(82,118)-.38*e(128,155)-.47*e(157,181)
  arc=e(65,89)-1.64*e(96,116)+1.37*e(129,146)-1.32*e(152,174)
  dip=0
  for side,sign in [('L',1),('R',-1)]:
   pt=Vector(steps[side][0]);yaw=0
   for j,(a,z) in enumerate(spans[side]):
    u=e(a,z);pt+=u*(Vector(steps[side][j+1])-Vector(steps[side][j]))
    pt.z+=(.099 if side=='L' else .123)*sin(pi*u)
    yaw+=u*([.14,1.09] if side=='L' else [.60,.72])[j]
    dip+=.028*sin(pi*u)
   pt.z+=.133
   place('Plant.'+side,pt)
   k=bones['Plant.'+side];basis=k.bone.matrix_local.to_quaternion()
   key(k,'rotation_quaternion',f,basis.inverted()@Quaternion((0,0,1),yaw)@basis)
   place('Knee aim.'+side,(x-1.03+.81*turnbody+.28*sign*turnbody,y-.35*sign-1.09*turnbody,.94))
   hang=e(47,76)-e(83,124)
   turn('Upper arm.'+side,.24*peek+(.34 if sign>0 else .23)*sign*arc-.2*sign*hang,.07*sign*hang,.07*sign)
   turn('Forearm.'+side,-.105-.086*sign*arc-.12*hang*(sign>0))
   turn('Clavicle.'+side,.08*arc*sign,.075*sign*e(75,106),.125*sign*hang+.064*arc)
   turn('Hand.'+side,.074*arc,-.09*sign*hang)
   for j,finger in enumerate(['index','middle','ring','little']):
    curl=e(51+2*j,68+2*j)-e(104+j,119+j)+e(135+j,161+j)
    turn(finger+'.02.'+side,sign*(.043+.122*curl))
  # Lower during transfer so the trailing IK chain can still reach the planted target.
  load=e(63,83)-e(101,117)
  place('Pelvis',(x,y,1.673-.105*peek-.126*e(63,101)-.107*load-dip-.03*e(132,152)-.061*(e(134,147)-e(152,167))))
  turn('Pelvis',-.073*peek,1.17*turnbody,.064*arc)
  turn('Spine',-.29*peek-.055,.15*turnbody,-.04*arc)
  turn('Chest',-.21*peek,.10*watch+.088*arc,.071*peek-.074*arc)
  turn('Breath',.018*sin(.086*f))
  tilt=e(35,49)-e(74,101)
  turn('Neck',-.32*peek,.49*watch,.057*watch)
  turn('Head',.52*peek-.10+.064*e(124,134),.79*watch-.09*arc,-.17*tilt+.19*(e(117,126)-e(138,158)))
  for j,side in enumerate(['rear','left','right']):turn('Crown '+side,.083*peek+.038*sin(f*.117-j*.64))
 s.objects['Cool edge from lane'].data.energy=68
 s.frame_set(1)
steps={'L':[(3.15,10.71,.128),(2.28,10.61,.0843),(1.54,10.06,.0434)],'R':[(3.38,11.06,.1283),(1.85,11.01,.0402),(.97,9.89,.0126)]}
spans={'L':[(66,86),(127,147)],'R':[(88,116),(150,174)]}
if __name__=='__main__':
 b.context.preferences.filepaths.save_version=0
 editorial.V=D;editorial.root=cache;editorial.configure=preview
 for a,z,n,_ in shots:
  if n not in sys.argv:continue
  dest=D/'scenes'/(n+'.blend')
  if 'render' in sys.argv:
   editorial.render_shot(n,a,z);continue
  if 'proof' in sys.argv:s=open_scene(dest)
  else:
   s=open_scene(W/'scenes'/dest.name)
   if n=='lane':entrance(s)
   elif n in stage.morning:
    from acting import conversation
    conversation(s,n,a)
   else:
    from bedroom import night
    night(s,n,a)
   s.frame_set(a-offset(n)+1);b.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
  if 'save' in sys.argv:continue
  preview(s,n)
  for f in {'lane':[1,52,83,118,155,182],'contact':[32,55],'mother':[11,68],'latch':[24,70],'tell':[42,85],'answer':[42,91]}.get(n,[(z-a)//2]):
   s.frame_set(f);s.render.filepath=str(D/'qa'/f'{n}-{f:03}.png');b.ops.render.render(write_still=True)
