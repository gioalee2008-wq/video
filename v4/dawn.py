from build import *
from math import sin,exp
from bisect import bisect_right
# Seconds on the unmoved V3 master. Hand anchors informed by 20ms energy/sibilance traces.
# Rest, open, round, spread, fricative, seal, transitional consonant.
shapes={'_':(0,0,0,0,0),'A':(.86,.32,0,.11,0),'O':(.39,0,.92,0,0),
'E':(.33,.86,0,.44,0),'F':(.09,.5,0,.67,0),'M':(0,0,0,0,1),'T':(.15,.27,.07,.26,0)}
marks={
'tell':'43.12_ 43.17T 43.27A 43.4E 43.49T 43.6_ 44.02_ 44.09E 44.14F 44.25A 44.33O 44.41T 44.5E 44.58T 44.65F 44.72A 44.81F 44.88T 44.96A 45.02E 45.09M 45.15M 45.23A 45.34O 45.44M 45.54M 45.61_',
'ask':'45.91_ 45.96T 46.02E 46.09T 46.17O 46.26E 46.35A 46.42E 46.49T 46.54_ 46.61T 46.69A 46.78O 46.86T 46.98E 47.07T 47.17_',
'yes':'47.97_ 48.06E 48.23A 48.46E 48.66F 48.84F 49.02_',
'answer':'49.50_ 49.55E 49.63F 49.71T 49.79A 49.87M 49.94T 50.04A 50.11O 50.18T 50.24E 50.32M 50.4E 50.49M 50.57T 50.66E 50.78E 50.87F 50.99A 51.08T 51.24O 51.41O 51.57_',
'human':'53.19_ 53.27T 53.39A 53.47O 53.53E 53.61T 53.72A 53.8O 53.88F 54.01A 54.11O 54.18M 54.26E 54.35T 54.43E 54.52A 54.59F 54.67A 54.76F 54.85A 54.99F 55.08T 55.17E 55.25T 55.39O 55.5M 55.56M 55.65A 55.79T 55.94_',
'mother':'27.94_ 28.01F 28.13O 28.2E 28.29T 28.43A 28.58T 28.69_ 29.15_ 29.24E 29.32F 29.42M 29.55A 29.68M 29.8E 29.98E 30.12_'}
def speak(n,t):
    times=[float(j[:-1]) for j in marks[n].split()]
    vals=[shapes[j[-1]] for j in marks[n].split()]
    i=bisect_right(times,t)
    if not 0<i<len(times):return shapes['_']
    u=ramp((t-times[i-1])/(times[i]-times[i-1]))
    return tuple(x+(y-x)*u for x,y in zip(vals[i-1],vals[i]))
views4={
'tell':((1.27,.33,1.37),(-.36,-.62,.97),34,(-.18,.01,-.035)),
'ask':((.57,-1.59,1.34),(.09,.14,1.16),36,(-.105,.08,.035)),
'yes':((.89,-.04,1.34),(-.41,-.67,1.06),38),
'answer':((1.77,-1.58,1.22),(-.13,-.23,1.03),26,(-.08,-.025,.04)),
'human':((.09,-1.41,1.46),(.15,.16,1.35),37,(-.083,.27,-.024))}
def room(s):
    oak=L.M.wood('Honey oak',(.16,.058,.019),(.46,.22,.075))
    teal=tint('Enamel',(.075,.19,.178));brass=tint('Brass',(.58,.32,.083))
    linen=tint('Oat',(.72,.52,.31));clay=tint('Terra',(.42,.105,.046))
    inks=[teal,clay,linen,brass,tint('Ink',(.035,.063,.076))]
    def box(x,y,z,w,d,h,m=oak):
        return L.box((w,d,h),(x,y,z),m,min(.011,min(w,d,h)*.21))
    def pot(x,y,z,profile,m):
        return L.G.mesh_obj('Stoneware',*L.G.lathe_geo(profile),mat=m,loc=(x,y,z))
    # Breakfast table and spindle chairs, tucked against the window.
    verts=[];faces=[]
    for line in (W/'table.obj').read_text().splitlines():
        if line.startswith('v '):verts.append(tuple(map(float,line.split()[1:])))
        if line.startswith('f '):faces.append(tuple(int(x)-1 for x in line.split()[1:]))
    L.G.mesh_obj('Sculta • breakfast table',verts,faces,mat=oak,smooth=False,loc=(-1.21,-1.86,.73))
    for dx in [-.56,.56]:
        for dy in [-.29,.29]:box(-1.21+dx,-1.86+dy,.35,.07,.07,.70)
    for sign in [-1,1]:
        y=-1.86+sign*.565
        box(-1.26,y,.45,.43,.43,.064)
        for dx in [-.173,.173]:
            for dy in [-.173,.173]:
                h=.96 if dy*sign>0 else .43
                box(-1.26+dx,y+dy,h/2,.047,.047,h)
        for z in [.64,.8,.92]:box(-1.26,y+sign*.174,z,.35,.035,.054)
    for dx in [-.24,.23]:
        pot(-1.21+dx,-1.86,.763,[(.087,0),(.12,.025),(.113,.028),(.085,.01)],linen)
        pot(-1.21+dx,-1.86,.775,[(.036,0),(.05,.088),(.042,.091),(.031,.01)],teal)
    # Sideboard flanks the clear center of the wall.
    box(-.98,1.28,.42,1.38,.48,.84,teal);box(-.98,1.28,.864,1.46,.56,.058)
    for x in [-1.31,-.65]:
        for z in [.21,.47,.72]:
            box(x,1.024,z,.62,.036,.22)
            box(x,.986,z,.079,.051,.035,brass)
    for j in range(9):
        h=.175+.014*(j*7%5)
        box(-1.54+.043*j,1.19,.893+h/2,.042,.17,h,inks[j%5])
    pot(-.56,1.21,.893,[(.085,0),(.095,.1),(.04,.19),(.026,.29)],clay)
    pot(-.56,1.21,1.15,[(.163,0),(.099,.215)],linen)
    L.light('Warm practical',(-.56,1.2,1.137),(-.53,1.03,.94),2.6,(1,.52,.21),.16)
    paper,nt,node=L.M.principled('Family print',(.35,.18,.115))
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=b.data.images.load(str(V/'scenes/portrait.png'));tex.image.pack()
    uv=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');comb=nt.nodes.new('ShaderNodeCombineXYZ')
    for a,c in [(uv.outputs['Generated'],sep.inputs[0]),(sep.outputs[0],comb.inputs[0]),(sep.outputs[2],comb.inputs[1]),(comb.outputs[0],tex.inputs[0]),(tex.outputs[0],node.inputs[0])]:nt.links.new(a,c)
    for x,y,z,w in [(-1.35,1.563,1.52,.365),(-.92,1.16,1.052,.19)]:
        box(x,y,z,w+.042,.034,w*1.38+.052)
        box(x,y-.023,z,w,.013,w*1.38,paper)
    for y in [-3.06,-1.01,.96]:
        for j in range(10):
            box(-1.77-.045*(j%2),y+j*.049,.12+1.33,.089,.063,2.66,teal if j%2 else inks[4])
        box(-1.67,y+.214,1.16,.16,.54,.074,brass)
    # Woven border, visible in the two-shot.
    box(-.41,-.36,.005,2.25,2.37,.01,clay)
    box(-.41,-.36,.011,2.13,2.25,.004,linen)
    box(-.41,-.36,.014,2.07,2.19,.004,teal)
def morning(n,a,count):
    s=b.context.scene;camera(s,*views4[n])
    face=s.objects['Acting V2 • Face'];mouth=s.objects['mouth'].data.shape_keys.key_blocks
    dad=s.objects['boy_rig.001'].pose.bones;boy=s.objects['boy_rig'].pose.bones
    for f in range(1,count+1):
        s.frame_set(f);t=(a+f-1)/30
        op,wide,rnd,teeth,seal=speak(n,t)
        boyTalk=n in ('tell','yes')
        if boyTalk:
            pose_ctrl(face,f,jaw=op,seal=seal,mouth_wide=wide,mouth_round=rnd,mouth_teeth=teeth,viseme_AI=op,viseme_E=wide,viseme_O=rnd,viseme_MBP=seal,viseme_FV=teeth)
        for k,x in zip(('open','wide','round','teeth','press'),(op,wide,rnd,teeth,seal)):
            key(mouth[k],'value',f,0 if boyTalk else x)
        def rot(bone,x=0,y=0,z=0):
            q=bone.rotation_quaternion@Quaternion((1,0,0),x)@Quaternion((0,1,0),y)@Quaternion((0,0,1),z)
            key(bone,'rotation_quaternion',f,q)
        calm=1-ramp((t-49.6)/4.28)
        concern=ramp((t-42.95)/1.18)*(1-ramp((t-47.23)/2.45))
        gesture=ramp((t-44.53)/1.74)*(1-ramp((t-47.64)/2.17))
        rot(dad['head'],.055*concern-.064*exp(-((t-46.21)/.19)**2),.055*calm*sin(2*t),.059*calm)
        rot(dad['chest'],.085*concern,0,.028*calm*sin(2.2*t))
        rot(dad['forearm.L'],.77*gesture)
        rot(dad['hand.L'],.13*gesture,.18*gesture)
        rot(dad['upper_arm.L'],.25*gesture,0,.14*gesture)
        shy=exp(-((t-43.87)/.58)**2)+.7*exp(-((t-48.76)/.36)**2)
        rot(boy['head'],.105*shy,.045*sin(3*t),.058*shy)
        # V3 has no arm keys here. Write an absolute bend so each frame starts at rest.
        key(boy['forearm.R'],'rotation_quaternion',f,Quaternion((1,0,0),.59*shy))
        rot(boy['chest'],.052*shy)
        pose_ctrl(face,f,look_z=.45-.62*shy,look_x=.045-.36*shy)
    room(s)
    return s
