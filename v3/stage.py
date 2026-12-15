"""Build shot copies only. Frames in Blender start at 1, timeline starts at 0."""
import sys, math
from pathlib import Path
from types import SimpleNamespace as NS
import bpy as b, numpy as np
from mathutils import Vector,Quaternion
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/d) for d in ('v3','midnight','v2')]
from plan import A,V,shots
from render import settings,save
import locations as L
from pipeline import boy as B
speech=np.load(V/'audio/speech.npy')
def key(ob,field,f,value):
    setattr(ob,field,value)
    ob.keyframe_insert(data_path=field,frame=f)
def pose_ctrl(face,f,**props):
    for k,v in props.items():
        assert k in face
        face[k]=float(v)
        face.keyframe_insert(data_path='["'+k+'"]',frame=f)
def ramp(t):
    x=min(max(t,0),1)
    return x*x*(3-2*x)
def scene(source,n):
    b.ops.wm.open_mainfile(filepath=str(A/(source+'.blend')),use_scripts=False)
    s=b.context.scene
    s.timeline_markers.clear()
    s.frame_start,s.frame_end=1,n
    s.frame_set(1)
    settings(s)
    cam=L.G.link(b.data.objects.new('V3 camera',b.data.cameras.new('V3')))
    cam.rotation_mode='QUATERNION'
    cam.data.clip_start=.025
    s.camera=cam
    if source.startswith('Sculta'):
        s.objects['Studio sweep'].hide_render=True
        s.world.node_tree.nodes['Background'].inputs[0].default_value=(.06,.073,.094,1)
    return s
def move(s,pos,target,lens,travel,drift=(0,0,0)):
    cam=s.camera
    cam.data.lens=lens
    for f,u in [(1,0),(s.frame_end,1)]:
        loc=Vector(pos)+u*Vector(travel)
        key(cam,'location',f,loc)
        key(cam,'rotation_quaternion',f,(Vector(target)+u*Vector(drift)-loc).to_track_quat('-Z','Y'))
def portrait(n):
    s=scene('Sculta_Boy_Rigged',n)
    p=NS(scene=s,boy=NS(rig=NS(ob=s.objects['boy_rig'])))
    def still(child,props):
        face=s.objects['Acting V2 • Face']
        for side in 'LR':
            face['open_upper_'+side]=.78
            face['open_lower_'+side]=.64
        face['mouth_smile']=1.
        face['jaw']=.21
        s.camera.data.dof.aperture_fstop=10
    L.snapshot(p,still,V/'scenes/portrait.png')
    b.data.images['portrait.png'].pack()
    s.camera.data.dof.use_dof=False
    move(s,(.16,-1.19,.43),(-.034,-.04,.324),45,(-.18,.192,-.155),(.026,0,-.059))
    for f in range(1,n+1):
        t=f/30
        key(p.candle.data,'energy',f,1.21+.17*math.sin(13*t)+.19*math.sin(22*t))
    save(s,'memory')
if __name__=='__main__' and 'memory' in sys.argv:
    portrait(next(z-a for a,z,n,_ in shots if n=='memory'))

# Track the boy from beside his mattress. Hold the visitor outside this coverage.
bed={
 'grip':(20,58,(-.19,1.27,1.72),(.2,1.804,.85),39,(.065,.048,-.06)),
 'vigil':(1,9,(-.53,.91,2.01),(.23,1.68,.8),36,(.13,.17,-.09)),
 'shut':(9,32,(-.23,1.24,1.76),(.2,1.805,.856),38,(.018,.036,-.027)),
 'one':(32,51,(.68,1.05,1.54),(.20,1.75,.84),35,(-.05,.035,.04)),
 'two':(55,71,(.43,1.12,1.59),(.2,1.79,.86),37,(-.03,.01,0)),
 'plea':(20,55,(-.42,1.37,1.65),(.2,1.82,.86),37,(.14,.026,-.03)),
 'grief':(55,72,(-.16,1.21,1.83),(.2,1.758,.84),34,(-.058,-.051,.053))}
def night(name,start,n):
    s=scene('MIDNIGHT_Bedroom_Approach',n)
    visitor=s.objects['Visitor Rig']
    for ob in s.objects['creature_rig'].children_recursive:
        ob.hide_render=True
    first,last=bed.get(name,(21,60))[:2]
    for action in b.data.actions:
        lo,hi=(55,55.01) if action==visitor.animation_data.action else (first,last)
        scale=(n-1)/(hi-lo)
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for pt in fc.keyframe_points:
                            for p in (pt.handle_left,pt.co,pt.handle_right):
                                p.x=1+(p.x-lo)*scale
                        fc.update()
    s.frame_set(1)
    if name!='mother':
        for ob in visitor.children_recursive:ob.hide_render=True
    if name in bed:
        move(s,*bed[name][2:])
        face=s.objects['Acting V2 • Face']
        if name=='vigil':
            for f,x in [(1,.04),(35,.09),(40,.61),(84,.61),(91,.18),(n,.19)]:
                pose_ctrl(face,f,look_x=x)
        if name in ('one','plea','two','grief'):
            for f,tension in [(1,.4),(int(n*.41),.56),(int(n*.54),.91),(n,.72)]:
                pose_ctrl(face,f,strain_L=tension,strain_R=tension*.93)
    elif name=='mother':
        move(s,(.59,1.85,1.77),(1.045,.185,2.38),46,(.055,-.22,.015),(-.03,0,.021))
        L.light('Reflected moon',(.20,1.17,2.63),(1.04,.18,2.41),13,(.56,.71,1),.87)
        L.light('Cool bounce from the bedding',(1.42,1.38,1.79),(1.04,.23,2.46),16,(.63,.74,1),1.0)
        bones=visitor.pose.bones
        rest={k:bones[k].rotation_quaternion.copy() for k in ('Head','Jaw','Neck','Crown left','Crown right','Crown rear','Breath')}
        for f in range(1,n+1):
            strength=np.dot(speech[start+f-2:start+f+1,0],[.24,.52,.24])
            bend=ramp((f-3)/23)
            tilt=ramp((f-45)/36)
            for k,q in rest.items():
                axis=(1,0,0)
                if k=='Jaw':angle=-.17*strength-.032*bend
                elif k=='Head':angle=-.22*bend+.04*tilt
                elif k=='Neck':angle=-.16*bend
                elif k=='Breath':angle=.015*math.sin(f*.045)
                else:angle=.08*(ramp((f-9)/22)-bend)+.024*math.sin(f*.072)
                rot=q@Quaternion(axis,angle)
                if k=='Head':rot=rot@Quaternion((0,0,1),-.17*tilt)
                key(bones[k],'rotation_quaternion',f,rot)
    else:
        latch=name=='latch'
        move(s,(-.49,.28,1.17) if latch else (.19,.86,.79),(1.81,-1.07,1.03),38,(.15,-.12,.01))
        for f,angle,en in [(1,.05 if latch else -.27,0 if latch else 32),(n,-.27 if latch else -.93,32 if latch else 46)]:
            key(s.objects['door_hinge'],'rotation_euler',f,(0,0,angle))
            key(s.objects['hall'].data,'energy',f,en)
    save(s,name)

if __name__=='__main__':
    for a,z,name,_ in shots:
        if name in (*bed,'latch','threshold','mother') and (name in sys.argv or 'night' in sys.argv):
            night(name,a,z-a)

morning={
 'tell':((-.055,-.094,1.44),(-.39,-.66,1.025),25,(-.047,-.052,-.035)),
 'ask':((-.43,-.87,1.37),(.108,.11,1.40),34,(.022,.035,.018)),
 'yes':((-.127,-.128,1.44),(-.41,-.67,1.10),29,(.012,-.023,-.02)),
 'answer':((-.54,-1.19,1.50),(.10,.11,1.33),36,(.06,.154,-.01)),
 'human':((-.34,-.79,1.43),(.112,.11,1.433),38,(.012,.081,.025)),
 'shadow':((-.21,-2.14,1.44),(.68,1.25,1.41),32,(.07,.086,.014))}
def dawn(name,a,n):
    s=scene('Sculta_Boy_Rigged',n)
    boy=s.objects['boy_rig']
    boy.location=(-.41,-.67,0)
    boy.rotation_euler.z=math.pi-.57
    face=s.objects['Acting V2 • Face']
    def father():
        d=L.relative()
        d.rig.ob.location=(.18,.23,0)
        d.rig.ob.scale=(1.39,1.24,1.33)
        d.rig.ob.rotation_euler.z=-.50
        return d
    p=NS(scene=s,dad=father())
    L.landing(p)
    move(s,*morning[name])
    shadow=name=='shadow'
    if shadow:
        ghost=father()
        # Slide the caster away along the light rays so it cannot shade the visible face.
        light=Vector((-1.15,-3,1.14))
        ghost.rig.ob.location=light+1.22*(p.dad.rig.ob.location-light)
        ghost.rig.ob.scale*=1.22
        for ob in p.dad.rig.ob.children_recursive:ob.visible_shadow=False
        for ob in ghost.rig.ob.children_recursive:
            ob.visible_camera=ob.visible_diffuse=ob.visible_glossy=ob.visible_transmission=False
        boy.location.x=-1.1
        p.window.inputs['Strength'].default_value=.32
        s.world.node_tree.nodes['Background'].inputs[0].default_value=(.015,.018,.034,1)
        p.sun.data.size=.052
        p.sun.location=light
        p.sun.rotation_euler=(Vector((.2,.22,1.3))-p.sun.location).to_track_quat('-Z','Y').to_euler()
    for f in range(1,n+1):
        i=a+f-1
        t=i/30
        change=ramp((t-49.8)/6.9)
        e,mid,low,hi,fric=speech[i]
        blink=max(0,1-min(abs(t-bt) for bt in (42.62,44.38,47.82,49.28,53.23))*9)
        breath=.5+.4*math.sin(t*4.2)
        nod=math.exp(-((t-48.65)/.16)**2)
        for side in 'LR':
            op=1-blink**(1 if side=='L' else 1.3)
            pose_ctrl(face,f,**{'open_upper_'+side:op*(.82+.06*breath),'open_lower_'+side:op*.68,
                                'brow_inner_'+side:.83-.14*breath,'brow_down_'+side:.16})
        amp=e if name in ('tell','yes') else 0
        seal=max(max(0,1-abs(t-bt)*16) for bt in (45.29,45.64))
        pose_ctrl(face,f,look_z=.38-.4*nod,look_x=.09,pupil=1.06,mouth_frown=.36,
                  jaw=(1-seal)*(.058+.59*amp),seal=seal,mouth_wide=amp*(.23+hi*.55),
                  mouth_round=low*amp*.54,mouth_teeth=amp*(.16+fric*.45),
                  viseme_AI=mid*amp,viseme_O=low*amp,viseme_E=hi*amp,
                  viseme_FV=fric*amp,viseme_MBP=seal)
        for bone,deg in [('head',-15+nod*12+1.9*breath),('chest',-2.3*breath)]:
            key(boy.pose.bones[bone],'rotation_quaternion',f,Quaternion((1,0,0),math.radians(deg)))
        amp=e if name in ('ask','answer','human') else 0
        calm=1-change
        dadface=dict(brow_inner=.73*calm,eye_squint=.22*calm,look_z=-.45*calm,eye_wide=.12+.13*change,
                     mouth_open=.72*amp,mouth_teeth=amp*(.21+.44*fric),mouth_frown=.31*calm,
                     mouth_round=low*amp*.63,mouth_wide=.22+amp*(hi+.23),eye_blink=max(0,1-abs(t-46.62)*9))
        pose=dict(head_pitch=12*calm-1,head_roll=-3*calm,breath=.37+.32*math.sin(3*t)*calm,
                  face=dadface,grip=.31,elbow_R=10,elbow_L=7)
        B.pose(p.dad,pose)
        B.key(p.dad,f)
        if shadow:
            rise=ramp((t-57.61)/.99)
            tilt=ramp((t-58.48)/.58)
            pose.update(head_roll=34*tilt,grip_L=.25+.48*tilt)
            B.pose(ghost,pose)
            # Sweep a continuous arc without crossing the elbow pole.
            for part,angle in [('upper_arm.L',-118*rise),('forearm.L',-56*rise),('hand.L',12*tilt)]:
                ghost.rig.fk(part,Quaternion((0,1,0),math.radians(angle)))
            ghost.rig.apply()
            B.key(ghost,f)
        for lamp,w in [(p.sun,180 if shadow else 242-85*change),(p.fill,3 if shadow else 25-16*change),
                       (p.edge,6 if shadow else 112-83*change)]:
            key(lamp.data,'energy',f,w)
    save(s,name)
if __name__=='__main__':
    for a,z,name,_ in shots:
        if name in morning and (name in sys.argv or 'dawn' in sys.argv):
            dawn(name,a,z-a)

if __name__=='__main__' and 'footfall' in sys.argv:
    b.ops.wm.open_mainfile(filepath=str(V/'scenes/contact.blend'),use_scripts=False)
    s=b.context.scene
    face=s.objects['Acting V2 • Face']
    for f in range(1,31):
        pose_ctrl(face,f,**{k:0 for k in face.keys() if k.startswith('open_')})
    s.frame_end=29
    save(s,'footfall')
