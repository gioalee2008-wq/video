"""Pose the existing fingertips in the coordinate system of the moving door."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v6b'))
from revise import *
C=Path(os.getenv('V6C','/dev/shm/midnight6c'))
FINGERS=['index','middle','ring','little','thumb']
def pose(s):
 o=s.objects;rig=o['Visitor Rig'];bones=rig.pose.bones;p=o['Insert projection']
 p.animation_data_clear()
 aim=Matrix.Rotation(1.03,3,'Z')@Matrix(((0,0,1),(-1,0,0),(0,-1,0)))
 p.rotation_euler=aim.to_euler()
 anchor=aim@bones['index.01.L'].bone.head_local
 # Bend in the door plane, arc around the leading corner, settle on the bedroom face.
 reach=[(.46,1.66,3.661),(.24,1.86,3.86),(.60,1.95,3.596),(1.01,1.83,3.164),(.42,.576)]
 for f in range(1,85):
  def e(a,z):return ramp((f-a)/(z-a))
  press=e(1,19)-e(61,80)
  z=1.442-.043*e(15,32)+.019*e(34,42)-.068*e(44,74)
  key(p,'location',f,Vector((.085+.041*(1-e(1,17)+e(72,84)),-.783-.087*(1-press),z))-anchor)
  for j,name in enumerate(FINGERS):
   previous=0.
   for m,goal in enumerate(reach[j]):
    k=bones[f'{name}.{m+1:02d}.L']; k.rotation_mode='QUATERNION'
    bone=k.bone
    xyz=aim@(bone.tail_local-bone.head_local)
    base=math.atan2(-xyz.x,-xyz.y)
    delay=[0,2,4,5,0][j]
    u=e(2+delay+m,16+delay+m)-e(63+delay-m,79+delay-m)
    if j==4:u=1.
    else:u=max(0,u)
    bend=(base-goal)*u
    axis=(aim@bone.matrix_local.to_3x3()).inverted()@Vector((0,0,1))
    key(k,'rotation_quaternion',f,Quaternion(axis,bend-previous))
    previous=bend
 # Give the hooked fingers room against the near door surface.
 camera(s,(-.12,-.714,1.265),(1.489,-1.24,1.256),40,(.036,-.22,.009),(-.30,.071,.014))
 o['Moon across raised knuckles'].data.energy=146
 s.frame_set(1)
def test(s):
 config(s,'threshold')
 for f in [1,11,20,37,49,62,80]:
  s.frame_set(f);s.render.filepath=str(C/'qa'/f'edge-{f:02}.png');b.ops.render.render(write_still=True)
if __name__=='__main__':
 if 'build' in sys.argv:
  s=open_scene(B/'scenes/threshold.blend');pose(s);b.context.preferences.filepaths.save_version=0
  b.ops.wm.save_as_mainfile(filepath=str(C/'scenes/threshold.blend'),compress=True)
 if 'test' in sys.argv:test(open_scene(C/'scenes/threshold.blend'))
 if 'render' in sys.argv:
  editorial.root=editorial.V=C;editorial.configure=config
  editorial.render_shot('threshold',549,633)
