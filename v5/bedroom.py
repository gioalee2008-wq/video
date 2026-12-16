from direct import *
def cover(s):
 cloth=s.objects['blanket']
 # Use a local additive clearance shape. Leave every pre-existing pull, breath and finger key intact.
 fix=cloth.shape_key_add(name='V5 quilt loft',from_mix=False)
 for v in fix.data:
  x,y,z=v.co
  outer=ramp((.396-abs(x-.20))/.175)*ramp((y-.48)/.32)*ramp((1.494-y)/.115)
  floor=.805+.041*ramp((y-1.17)/.22)+.011*sin(y*36+x*7)+.008*sin(x*31+y*7)
  v.co.z+=outer*(max(0,floor-z)*.87+.029)
 fix.value=1
 # Compress only the fabric under the turned edge. Preserve the approved neutral meshes.
 for n in ['Jersey','String_L','String_R','Piping_L','Piping_R','Pocket','Waist']:
  ob=s.objects[n]
  if not ob.data.shape_keys:ob.shape_key_add(name='Basis')
  sk=ob.shape_key_add(name='Quilt pressure',from_mix=False)
  for v in sk.data:
   world=ob.matrix_world@v.co
   d=.055 if n.startswith('String') else .043
   v.co.y+=d*ramp((1.736-world.y)/.084)*ramp((world.z-.594)/.103)
  sk.value=1
def night(s,n,a):
 cover(s)
 o=s.objects
 if n in ['latch','threshold']:
  camera(s,(-.94,-2.065,1.18) if n=='latch' else (-.61,-1.67,.89),(1.74,-1.07,1.09),36,(.16,-.14,.02) if n=='latch' else (0,0,0))
  # An amber wall in the hall, revealed through the narrowing gap.
  spill,_=L.M.emission('Spill / hall',(1,.47,.12),1.65)
  L.box((.018,1.35,2.16),(2.56,-1.24,1.09),spill,.005)
  for f,angle,en in ([(1,.025,0),(15,.025,0),(21,-.072,9),(29,-.066,8),(53,-.066,8),(76,-.395,40),(83,-.36,32),(90,-.36,32)] if n=='latch' else [(1,-.36,32),(9,-.36,32),(26,-.56,40),(40,-.56,40),(72,-.98,49),(84,-.965,46)]):
   key(o['door_hinge'],'rotation_euler',f,(0,0,angle));key(o['hall'].data,'energy',f,en)
  return
 for name,power in [('Bedroom • warm bounce',1.17),('Window bounce at bedpost',1.22),('window_fill',1.12)]:
  if name in o:o[name].data.energy*=power
 if n=='one':camera(s,(1.38,.32,1.69),(.16,1.49,.87),36,(-.11,.08,-.05))
 if n=='footfall':camera(s,(-.49,-2.12,.47),(.885,.04,.75),32,(.057,.03,.013))
 if n=='contact':camera(s,(-.56,-2.018,1.22),(.625,.69,1.09),33,(.061,.052,.04))
 if n=='two':camera(s,(1.03,.72,2.23),(.19,1.63,.84),39,(-.05,.04,-.09))
 if n=='mother':
  camera(s,(-.12,2.055,1.05),(1.035,.24,2.088),37,(.16,-.28,.18),(.015,.044,.255))
  L.light('Reflected bedside silk',(.4,1.014,1.37),(1.1,.19,2.46),5.5,(.97,.58,.34),.57)
 if n in ['one','two','vigil','shut','grief','plea','grip']:
  face=o['Acting V2 • Face'];head=o['boy_rig'].pose.bones['head']
  frames=range(1,s.frame_end+1)
  first=head.rotation_quaternion.copy()
  s.frame_set(s.frame_end);last=head.rotation_quaternion.copy()
  for f in frames:
   u=f/s.frame_end
   at={'one':.39,'two':.16,'vigil':.59,'shut':.28,'grip':.21,'plea':.31,'grief':.44}[n]
   dt=(u-at)*s.frame_end
   inhale=ramp((dt+13)/10)-ramp((dt-6)/17)
   shock=ramp((dt+1)/5)-.81*ramp((dt-9)/26)
   relax=ramp((dt-12)/27)
   pull=.094*shock+.026*inhale+.007*shock*sin(f*1.33)
   tilt=(-1 if n in ('one','shut','grief') else 1)*(.075*shock-.027*inhale)
   key(head,'rotation_quaternion',f,first.slerp(last,ramp(u))@Quaternion((1,0,0),pull)@Quaternion((0,1,0),tilt))
   pose_ctrl(face,f,brow_inner_L=.61+.26*shock,brow_inner_R=.53+.39*shock,brow_furrow_L=.31+.39*shock,
    brow_furrow_R=.23+.5*shock,mouth_frown=.52+.31*shock,jaw=.038+.145*inhale+.074*relax,
    seal=.77*shock*(1-inhale),mouth_skew=.22*shock)
   if n not in ('vigil','shut'):pose_ctrl(face,f,strain_L=.53+.45*shock,strain_R=.47+.48*shock)
 s.frame_set(1)
