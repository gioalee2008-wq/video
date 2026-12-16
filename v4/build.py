"""V4 non-destructive overlay for the V3 production copies."""
from pathlib import Path
import sys,math,shutil
import bpy as b
from mathutils import Vector,Quaternion
P=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(P/'midnight'/d) for d in ('v4','v3')]
import stage,editorial
from stage import L,key,pose_ctrl,ramp,move
from plan import V,shots,offset
W=P/'V4'
def camera(s,pos,target,lens,track=(0,0,0),drift=(0,0,0)):
    s.timeline_markers.clear()
    c=s.camera;c.animation_data_clear()
    c.rotation_mode='QUATERNION'
    move(s,pos,target,lens,track,drift)
    for fc in c.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for pt in fc.keyframe_points:
            pt.interpolation='BEZIER'
            pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
        fc.update()
views={
 'grip':((-.65,.78,1.91),(.17,1.62,.81),37,(.14,.16,-.09)),
 'latch':((-.84,1.03,1.27),(1.77,-1,1.06),34),
 'vigil':((-1.49,.38,1.88),(.22,1.42,.89),32,(.21,-.08,-.08)),
 'shut':((-.35,1.12,1.78),(.2,1.8,.84),37,(.04,.04,-.035)),
 'threshold':((-.84,1.22,.96),(1.59,-1.08,1.13),31,(.18,-.16,.06)),
 'one':((1.53,.22,1.37),(.13,1.5,.96),33,(-.07,.15,.01)),
 'footfall':((-.18,-2.16,.51),(.91,-.04,.68),33),
 'contact':((-.26,-1.99,1.4),(.43,.78,1.05),37,(.055,.11,-.03)),
 'two':((1.04,.99,1.68),(.22,1.76,.86),36),
 'mother':((.26,2.12,1.57),(1.05,.25,2.29),42,(.14,-.29,.08),(0,.035,.09)),
 'plea':((-1.29,1.37,1.47),(.16,1.72,.83),38,(.16,.08,-.03)),
 'grief':((-.6,.56,2.5),(.14,1.57,.8),35,(-.12,-.14,.13))}
def tint(n,c):
    return L.M.principled(n,c)[0]
def night(s,n):
    # Extend the wall tops together. The 2.60m ceiling cannot cover a standing 2.90m crown.
    for o in list(s.objects):
        if o.name=='ceiling' or o.name.startswith('crown_'):o.location.z+=.36
        if o.name.startswith('wall_') and abs(o.location.z+o.dimensions.z/2-2.6)<.001:
            o.dimensions.z+=.36;o.location.z+=.18
    colors=[tint('Storybook '+str(j),c) for j,c in enumerate([(.35,.1,.045),(.62,.41,.18),(.07,.19,.24)])]
    for i in range(3):
        L.box((.24,.16,.035),(-.81,2.05,.018+.035*i),colors[i],.005,(0,0,.15*i))
    for i in range(6):
        L.box((.034,.008,.034),(-1.29+.054*i,2.378,1.56+.135*math.sin(2*i)),colors[1],.004,(0,.78,0))
    for i in range(3):
        L.box((.34-.064*i,.009,.045),(.95,2.377,1.48+.076*i),colors[i],.004)
    if n=='contact':s.camera=s.objects['Approach | Bedside']
    camera(s,*views[n])
    face=s.objects['Acting V2 • Face'];rig=s.objects['boy_rig']
    vis=s.objects['Visitor Rig']
    # Snapshot all sparse paths before inserting dense keys to avoid additive drift.
    base={}
    if n in ('footfall','contact','mother'):
        for f in range(1,s.frame_end+1):
            s.frame_set(f)
            base[f]={k:vis.pose.bones[k].rotation_quaternion.copy() for k in ('Neck','Head')}
            base[f]['ankle']=vis.pose.bones['Plant.L'].location.copy()
    for f in range(1,s.frame_end+1):
        s.frame_set(f);u=f/s.frame_end
        if n in ('footfall','contact','mother'):
            ankle=vis.pose.bones['Plant.L']
            shift=(vis.matrix_world@ankle.bone.matrix_local).to_3x3().inverted()@Vector((.052,0,0))
            key(ankle,'location',f,base[f]['ankle']+shift)
            if n=='mother':
                from dawn import speak
                op,wide,rnd,teeth,seal=speak(n,27+(f-1)/30)
                key(vis.pose.bones['Jaw'],'rotation_quaternion',f,Quaternion((1,0,0),-.045-.24*op-.095*rnd+.085*seal-.05*wide))
            # Neck folds into the lower sightline while preserving the keyed reach.
            for bone,angle in [('Neck',-.165),('Head',.09 if n=='mother' else -.045)]:
                k=vis.pose.bones[bone]
                key(k,'rotation_quaternion',f,base[f][bone]@Quaternion((1,0,0),angle))
        if n not in ('vigil','shut'):
            pose_ctrl(face,f,**{k:0. for k in face.keys() if k.startswith('open_')})
        elif n=='shut' and f>=21:
            pose_ctrl(face,f,**{k:0. for k in face.keys() if k.startswith('open_')})
        if n in stage.bed:
            react={'one':.39,'two':.19,'plea':.35,'shut':.32,'grip':.17,'grief':.68,'vigil':.58}[n]
            start=(u-react)*s.frame_end
            catch=ramp((start+3)/5)*(1-.72*ramp((start-4)/18))
            trem=math.sin(1.15*f)*catch
            head=rig.pose.bones['head']
            key(head,'rotation_quaternion',f,head.rotation_quaternion@Quaternion((1,0,0),.07*catch+.009*trem)@Quaternion((0,1,0),.022*math.sin(4*u)+.04*catch))
            pose_ctrl(face,f,brow_inner_L=.64+.33*catch,brow_inner_R=.58+.36*catch,mouth_frown=.55+.27*catch,jaw=.06+.1*catch+.029*math.sin(.12*f))
    s.frame_set(1)
def configure(s,n):
    old(s,n)
    if n not in ('memory','shadow'):
        s.view_settings.exposure=.30 if n in stage.morning else .12
        sh=s.display.shading
        sh.studio_light='paint.sl'
        if n in stage.morning:
            for m in b.data.materials:
                if m.name.startswith('boy_face'):m.diffuse_color=(.80,.53,.38,1)
        if n=='lane':
            for m in b.data.materials:
                if m.name.startswith('Cold white'):m.diffuse_color=(1,1,1,1)
old=editorial.configure
editorial.configure=configure;editorial.V=W;editorial.root=W/'editorial'
if __name__=='__main__':
    b.context.preferences.filepaths.save_version=0
    for a,z,n,_ in shots:
        if n not in sys.argv:continue
        src=V/'scenes'/(n+'.blend');dst=W/'scenes'/src.name
        if 'render' in sys.argv:
            editorial.render_shot(n,a,z);continue
        if n in ('memory','shadow'):
            shutil.copy2(src,dst)
            shutil.copytree(V/'editorial/frames'/n,W/'editorial/frames'/n,dirs_exist_ok=True)
            continue
        if 'proof' not in sys.argv:
            b.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
            s=b.context.scene
            if n in views:night(s,n)
            elif n=='lane':
                from lane import entrance
                entrance(s)
            else:
                from dawn import morning
                s=morning(n,a,z-a)
            s.frame_set(1)
            b.ops.wm.save_as_mainfile(filepath=str(dst),compress=True)
        if 'save' not in sys.argv:
            i=(a+z)//2
            editorial.render_shot(n,i,i+1,True)
