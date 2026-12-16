from revise import *
def spot(name,at,aim,power,color,cone,radius):
 data=b.data.lights.new(name,'SPOT');o=b.data.objects.new(name,data)
 b.context.scene.collection.objects.link(o);o.location=at
 o.rotation_euler=(Vector(aim)-Vector(at)).to_track_quat('-Z','Y').to_euler()
 data.energy=power;data.spot_size=cone;data.spot_blend=.8;data.shadow_soft_size=radius;data.color=color
 return o
def cast(s,n,proxy=False):
 # Cycles uses a real occluder. Studio preview projects its matching silhouette onto the wall.
 p=s.objects['Insert projection'];p.animation_data_clear()
 ob=s.objects['Visitor | insert'];ob.visible_camera=proxy;ob.visible_shadow=not proxy
 ob.visible_diffuse=False;ob.visible_glossy=False
 if proxy:ob.hide_render=False
 origin=Vector((-.19,-1.8,1.65))
 if not proxy:
  spot('Cold light through transom',origin,(.1,2.4,1.49),740,(.49,.73,1),.59,.008)
  s.objects['window_fill'].data.energy*=.68
 for f in range(1,s.frame_end+1):
  def e(a,z):return ramp((f-a)/(z-a))
  if n=='grip':
   x=-.518+.44*e(1,23)+.093*e(35,49)+.65*e(51,89)
   z=.004-.53*e(1,21)+.078*e(24,40)-.053*e(42,49)+.70*e(54,84)
   sc=1.89+.24*e(1,26)-.15*e(50,86)
  else:
   x=.43-.96*e(4,56);z=-.47+.17*e(1,22)-.128*e(25,44)+.49*e(43,64);sc=2.03
  loc=Vector((x,2.395,z))
  if proxy:
   key(p,'location',f,loc);key(p,'scale',f,(.004,sc,sc))
  else:
   pos=origin+(loc-origin)/sc;pos.y-=.306
   key(p,'location',f,pos);key(p,'scale',f,(1,1,1))
def reaction(s,n):
 o=s.objects;head=o['boy_rig'].pose.bones['head'];face=o['Acting V2 • Face']
 if n=='grip':camera(s,(-.19,-.295,1.61),(.25,1.86,1.165),36,(.32,.36,-.12),(-.035,.04,-.15))
 else:camera(s,(1.14,-.12,1.65),(.22,1.79,1.03),36,(-.17,.12,.09),(-.04,.035,-.038))
 cast(s,n)
 start=0 if n=='grip' else 22
 # Two different travelling ridges below the contact strip. Preserve the hand corrections.
 ridges=[]
 for j in range(2):
  sk=o['blanket'].shape_key_add(name=['Caught breath','Delayed quilt fold'][j],from_mix=False)
  for p in sk.data:
   x,y,z=p.co
   u=ramp((y-.6)/.26)*ramp((1.52-y)/.17)*ramp((z-.57)/.135)*ramp((.51-abs(x-.2))/.24)
   d=y-(1.314-.22*j)-.24*(x-.2)*(-1)**j
   p.co.z+=u*(.014+.038*math.exp(-110*d*d))
   p.co.y+=.018*u*math.exp(-36*d*d)
  ridges.append(sk)
 orig={}
 for f in range(1,s.frame_end+1):
  s.frame_set(f);orig[f]=head.rotation_quaternion.copy()
 for f in orig:
  t=f-start
  jolt=pulse(t,2,9,22);clamp=pulse(t,11,19,40);inhale=pulse(t,4,13,31)
  hold=pulse(t,23,33,63);small=pulse(t,39,43,55)
  key(head,'rotation_quaternion',f,orig[f]@Quaternion((1,0,0),-.10*jolt+.062*clamp)@Quaternion((0,1,0),.113*clamp+.042*hold)@Quaternion((0,0,1),.089*jolt-.096*hold))
  pose_ctrl(face,f,brow_inner_R=.36+.58*inhale,brow_inner_L=.32+.61*clamp,brow_furrow_R=.24+.49*hold,brow_furrow_L=.28+.55*hold,mouth_frown=.29+.46*clamp,jaw=.054+.34*jolt+.089*hold+.07*small,seal=.72*clamp)
  key(ridges[0],'value',f,.76*inhale+.19*hold+.11*small)
  key(ridges[1],'value',f,.53*pulse(t,8,19,42)+.16*pulse(t,33,47,65))
  key(o['char_fill'].data,'energy',f,2.62-.82*clamp+.35*hold)
  if n=='grip':key(o['lamp_key'].data,'energy',f,1.58-.91*jolt+.21*small)
def inside(s,n):
 if n in ('grip','one'):reaction(s,n)
 else:hinge(s)
def hinge(s):
 o=s.objects;h=o['door_hinge'];p=o['Insert projection'];hand=o['Visitor | insert'];rig=o['Visitor Rig']
 camera(s,(-.32,-.156,1.159),(1.50,-1.135,1.175),35,(.195,-.135,.036),(-.27,.11,.065))
 spot('Light from landing',(2.23,-1.837,1.79),(1.18,-1.30,1.14),53,(1,.61,.32),1.28,.094)
 spot('Moon across raised knuckles',(.51,-2.28,1.91),(1.29,-1.38,1.35),84,(.36,.62,1),.92,.095)
 # The wrist takes pressure first. Curl the outer fingers later and let the hinge settle.
 for f in range(1,85):
  def e(a,z):return ramp((f-a)/(z-a))
  angle=-.36-.124*e(17,30)+.016*e(30,35)-.408*e(38,57)-.125*e(57,68)+.038*e(69,82)
  key(h,'rotation_euler',f,(0,0,angle))
  key(o['hall'].data,'energy',f,5+42*abs(angle))
  key(p,'rotation_euler',f,(Matrix.Rotation(1.03+.074*pulse(f,20,39,58)-.067*e(60,79),3,'Z')@Matrix(((0,0,1),(-1,0,0),(0,-1,0)))).to_euler())
  digits(rig,f,lambda j,m:.035+(.39+.044*j)*pulse(f,5+3*(3-j),19+4*(3-j),64+2*j)+(.16+.017*m)*pulse(f,38+j*2,48+j*3,70+2*j))
  aim=p.rotation_euler.to_matrix()
  sx=-(aim@Vector((.31,-.1,.813+.12*e(2,18)-.089*e(64,80)))).x
  key(p,'location',f,(sx,-.93,1.314-.055*e(18,34)+.019*e(35,40)-.086*e(40,70)))
 for f in range(1,85):
  s.frame_set(f);ev=hand.evaluated_get(b.context.evaluated_depsgraph_get())
  v=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',v)
  pts=v.reshape(-1,3)@np.array(p.rotation_euler.to_matrix()).T
  band=pts[np.abs(pts[:,0]+p.location.x)<.0215]
  gap=.00052+.034*(1-ramp((f-3)/14))+.032*ramp((f-68)/12)
  key(p,'location',f,(p.location.x,-.8178-float(band[:,1].max())-gap,p.location.z))
