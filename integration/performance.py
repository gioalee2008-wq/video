"""Minor conversation retake on derived copies. Master seconds, existing shape channels."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from picture import *
from dawn import speak,marks
# Checkpoints from the existing 48 kHz dialogue, including the /s/ and /m/ closures.
marks.update(tell='43.118_ 43.167T 43.278A 43.375E 43.476T 43.641_ 44.040_ 44.096E 44.181F 44.263F 44.325A 44.391O 44.480E 44.537T 44.593_ 44.650T 44.709A 44.809F 44.869F 44.938A 45.015E 45.080M 45.151M 45.237A 45.339O 45.413M 45.510M 45.626_',
             yes='47.937_ 48.010E 48.164A 48.283E 48.359F 48.554F 48.693T 48.895_')
def round_vowels(m):
 keys=m.data.shape_keys.key_blocks
 base=np.array([v.co[:] for v in keys['Basis'].data])
 u=abs(base[:,0])/abs(base[:,0]).max()
 # Retain the rig topology. Arc the lower edge through the center instead of forming a V.
 for name in ['jaw','viseme_AI','viseme_O','viseme_E','mouth_teeth']:
  k=keys[name]
  delta=np.array([v.co.z for v in k.data])-base[:,2]
  z=base[:,2]
  for x in np.unique(u):
   ring=np.where(u==x)[0];h=np.ptp(z[ring])
   if h<1e-6:continue
   top=(z[ring]-z[ring].min())/h
   belly=math.sqrt(max(0,1-x*x))
   end=delta[ring].max()
   opening=-delta.min()*.85*belly
   for j,t in zip(ring,top):
    target=end+.0048*belly*x*t-opening*(1-t)
    k.data[j].co.z=z[j]+.12*delta[j]+.88*target
 mod=m.modifiers.new('Speech contour','SUBSURF');mod.levels=mod.render_levels=1
def retake(n):
 s=open_scene(D/'scenes'/(n+'.blend'))
 o=s.objects;face=o['Acting V2 • Face'];bones=o['boy_rig'].pose.bones
 round_vowels(o['Mouth'])
 # Cache input poses before keying. Previously unkeyed shoulders otherwise inherit the last edit.
 source={}
 for f in range(1,s.frame_end+1):
  s.frame_set(f)
  source[f]={k.as_pointer():k.rotation_quaternion.copy() for r in ['boy_rig','Finger deformation • R'] for k in o[r].pose.bones}
 for f in range(1,s.frame_end+1):
  s.frame_set(f);t=(offset(n)+f-1)/30
  def beat(start,peak,stop):
   return ramp((t-start)/(peak-start))-ramp((t-peak)/(stop-peak))
  def rot(k,x,y,z):
   q=source[f][k.as_pointer()]
   key(k,'rotation_quaternion',f,q@Quaternion((1,0,0),x)@Quaternion((0,1,0),y)@Quaternion((0,0,1),z))
  # Shift his weight into the admission, let the wrist and fingers follow the elbow.
  lift=beat(42.96,43.47,44.88);dip=beat(43.44,43.88,44.61)+beat(47.78,48.43,49.20)
  draw=beat(44.50,45.24,45.75)+.64*beat(48.28,48.67,49.24)
  rot(bones['chest'],.027*draw,-.046*dip,.032*lift)
  rot(bones['head'],.036*dip-.021*draw,.032*lift,.036*draw)
  rot(bones['shoulder.L'],0,.046*draw,-.052*dip)
  rot(bones['forearm.L'],.142*lift+.087*draw,.062*dip,.011*lift)
  # Replace a fast snap on the first word with a slower gather and release.
  k=bones['forearm.R'];bend=beat(42.98,43.53,44.76)
  if n=='tell' and 42.96<t<44.97:
   angle=.091+.53*bend+.46*exp(-((t-43.9)/.46)**2)
   key(k,'rotation_quaternion',f,Quaternion((1,0,0),angle))
  rot(bones['hand.R'],.09*dip-.058*draw,.108*draw,-.11*lift)
  for j in range(4):
   rot(o['Finger deformation • R'].pose.bones[f'digit{j}.1'],.164*beat(43.3+.04*j,43.78+.05*j,44.68)+(.052+.021*j)*draw,0,0)
  v=sum(w*np.array(speak(n,t+lag)) for lag,w in [(-.027,.14),(.013,.70),(.052,.16)])
  op,wide,rnd,teeth,seal=v
  if seal>.57:op=wide=rnd=teeth=0;seal=1
  pose_ctrl(face,f,jaw=.69*op,seal=.40*seal,viseme_MBP=.66*seal,
            mouth_round=.64*rnd,mouth_teeth=.53*teeth,mouth_wide=.16+.77*wide+.14*op,
            viseme_AI=.55*op,viseme_E=.59*wide,viseme_O=.63*rnd,viseme_FV=.49*teeth)
 s.frame_set(1)
 dest=I/'scenes'/(n+'.blend')
 tmp=dest.with_suffix('.new.blend')
 b.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True)
 tmp.replace(dest)
if __name__=='__main__':
 b.context.preferences.filepaths.save_version=0
 for n in ['tell','yes']:
  if 'build' in sys.argv:retake(n)
  s=open_scene(I/'scenes'/(n+'.blend'));preview(s,n)
  for f in ([39,55,67,94,100] if n=='tell' else [20,24,32]):
   s.frame_set(f);s.render.filepath=str(I/'qa'/f'{n}-{f:03}.png');b.ops.render.render(write_still=True)
