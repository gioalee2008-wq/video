"""One absolute performance on the master clock across all five morning setups."""
from direct import *
from dawn import speak
def gaze(t):
 down=ramp((t-43.43)/.16)-ramp((t-44.04)/.15)+ramp((t-48.21)/.22)-ramp((t-49.24)/.12)
 freeze=ramp((t-49.83)/4.4)
 check=ramp((t-46.41)/.14)-ramp((t-46.75)/.15)
 return (.10-.66*down,.63-.99*down),(-.09+.49*check,-.72+.65*freeze)
def conversation(s,n,a):
 o=s.objects
 views={
 'tell':((1.31,.375,1.42),(-.32,-.58,1.028),36,(-.18,.032,-.044)),
 'ask':((-.23,-1.85,1.38),(.118,.13,1.20),35,(.055,.055,.017)),
 'yes':((.84,.12,1.34),(-.397,-.646,1.088),38),
 'answer':((1.445,-2.05,1.285),(-.117,-.218,1.038),29,(.12,.17,.023)),
 'human':((-.073,-1.458,1.39),(.102,.17,1.265),36,(-.027,.203,.036))}
 camera(s,*views[n])
 dad=o['boy_rig.001'].pose.bones;boy=o['boy_rig'].pose.bones
 face=o['Acting V2 • Face'];mouth=o['mouth'].data.shape_keys.key_blocks
 eye=o['eye_L'].data.materials[0].node_tree.nodes
 def pose(k,x=0,y=0,z=0):
  key(k,'rotation_quaternion',f,Quaternion((1,0,0),x)@Quaternion((0,1,0),y)@Quaternion((0,0,1),z))
 for f in range(1,s.frame_end+1):
  t=(a+f-1)/30
  def e(at,d):return ramp((t-at)/d)
  def hit(at,d):return exp(-((t-at)/d)**2)
  look,listen=gaze(t)
  worried=e(42.52,.74)-e(47.26,1.74)
  brace=hit(43.9,.42)+.82*hit(48.69,.48)
  settle=e(49.72,4.54)
  reach=e(44.83,1.34)-e(46.82,1.67)
  catch=e(43.18,.24)-e(44.34,.53)
  nod=hit(48.43,.25)
  breath=sin((t-41.8)*4.05+.22*sin(t*2.03))
  pose(boy['chest'],.031*breath+.071*brace-.043*catch,.023*brace)
  pose(boy['head'],-.259+.146*nod+.081*brace-.035*hit(45.25,.34),-.069*catch+.025*brace,.068*brace-.027*nod)
  pose(boy['forearm.R'],.091+.71*catch+.53*brace)
  pose(boy['upper_arm.R'],.125*catch+.09*brace,.04,.055*brace)
  pose(boy['hand.R'],.153*brace,.14*catch)
  pose(boy['forearm.L'],.078+.17*brace)
  pose(boy['shoulder.R'],0,0,.102*brace+.028*breath)
  tension=1-settle
  dip=.053*hit(45.96,.23)-.044*hit(46.99,.25)+.059*hit(49.74,.35)
  pose(dad['chest'],.094*worried+.022*tension*(1+sin(3*t)),.026*reach,.036*worried)
  pose(dad['head'],.245*tension+dip-.015,.038*worried-.081*hit(46.85,.47),.063*reach-.034*worried)
  pose(dad['upper_arm.L'],.296*reach,.06*reach,.09*reach)
  pose(dad['forearm.L'],.11+.921*reach+.139*hit(49.7,.44))
  pose(dad['hand.L'],-.097*reach,-.32*reach,.14*hit(46.35,.43))
  pose(dad['forearm.R'],.16+.17*worried)
  for j in range(4):
   pivot=o[f'fpiv1.L{j}.001']
   key(pivot,'rotation_euler',f,(0,0,-.54+.38*(e(45.07+.048*j,.65)-e(46.89+.061*j,1.01))))
   finger=o['Finger deformation • R'].pose.bones[f'digit{j}.1']
   pose(finger,.22*brace+.14*catch)
  # Anticipate stops; blend in/out of adjacent vowel and consonant poses.
  child=n in ('tell','yes')
  lag=.014 if child else .018
  at=t+lag
  v=np.asarray(speak(n,at))
  v=.8*v+.11*np.asarray(speak(n,at-.029))+.09*np.asarray(speak(n,at+.035))
  op,wid,rnd,teeth,seal=v
  if seal>.54:op=teeth=rnd=0;seal=1
  # Boy keys already have a jaw corrector. Keep the corners from forming a diamond.
  if child:
   pose_ctrl(face,f,jaw=.77*op,seal=seal,mouth_round=.78*rnd,mouth_teeth=.72*teeth,
    mouth_wide=min(1,.19+.89*wid+.24*op),viseme_AI=.62*op,viseme_E=.72*wid,viseme_O=.75*rnd,viseme_MBP=seal,viseme_FV=.58*teeth)
  else:
   for k,x in dict(open=min(1,1.13*op),wide=min(1,.16+.94*wid+.14*op),teeth=.79*teeth,round=.85*rnd,press=seal,skew=.083*op*tension).items():key(mouth[k],'value',f,float(x))
  pose_ctrl(face,f,look_x=look[0],look_z=look[1],brow_inner_L=.57+.29*brace,brow_inner_R=.68+.12*catch,mouth_frown=.29+.15*brace)
  for k,x in zip(['look_x','look_z'],listen):
   key(eye[k].outputs[0],'default_value',f,.012*x)
  for side in 'LR':
   lids=o['eye_'+side].data.shape_keys.key_blocks
   close=max(hit(at+.009*(side=='R'),.058) for at in (42.87,45.64,47.68,51.83))
   key(lids['blink'],'value',f,close)
   key(lids['squint'],'value',f,.13*tension+.12*reach)
 # Natural falloff during the explanation comes from the saved light curves.
 L.light('Window return',(-1.43,-.41,2.04),(.10,.09,1.32),14,(1,.75,.48),1.74)
def eyes(s):
 # Temporary Workbench proxy for the existing shader gaze. Conform to the actual animated lid aperture.
 mats=[]
 for name,color in [('umber',(.105,.044,.018)),('pupil',(.011,.007,.005)),('glint',(.99,.93,.79))]:
  m=b.data.materials.new(name);m.diffuse_color=(*color,1);mats.append(m)
 for child in (True,False):
  for side in 'LR':
   eye=s.objects[('Eye aperture • ' if child else 'eye_')+side]
   eye.data.materials[0].diffuse_color=(.83,.735,.565,1)
   rings=[]
   for mat in mats:
    ob=L.G.mesh_obj('Preview iris',*L.G.sphere_geo(1,16,10),mat=mat,parent=eye)
    rings.append(ob)
   for f in range(1,s.frame_end+1):
    s.frame_set(f);ev=eye.evaluated_get(b.context.evaluated_depsgraph_get())
    pts=[v.co.z for v in ev.data.vertices if abs(v.co.x)<.007 and (child or v.co.y>-.001)]
    h=max(0,max(pts)-min(pts));z=(max(pts)+min(pts))/2
    gx,gz=gaze((offset(shotname(s))+f-1)/30)[0 if child else 1]
    radius=min(.015 if child else .020,h*.393);x=.011*gx
    for j,(ob,fac) in enumerate(zip(rings,(1,.59,.17))):
     key(ob,'location',f,(x-(.004 if j==2 else 0),(.001 if child else -.0016)-j*.0017,z+.22*radius*gz+(.34*radius if j==2 else 0)))
     key(ob,'scale',f,(fac*radius,.001,fac*radius))
def shotname(s):return Path(b.data.filepath).stem
