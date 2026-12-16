from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
import numpy as np,csv
with open(W/'qa/rotations.csv','w') as out:
 w=csv.writer(out)
 w.writerow(['shot','object','channel','max_rad','max_step_rad'])
 for a,z,n,_ in shots[:-1]:
    b.ops.wm.open_mainfile(filepath=str(W/'scenes'/(n+'.blend')),use_scripts=False)
    s=b.context.scene
    for o in s.objects:
        if o.type not in ('ARMATURE','CAMERA') or not o.animation_data or not o.animation_data.action:continue
        if o.name=='creature_rig':continue
        for layer in o.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves={}
                    for fc in bag.fcurves:
                        if fc.data_path.endswith('rotation_quaternion'):
                            curves.setdefault(fc.data_path,{})[fc.array_index]=fc
                    for path,ch in curves.items():
                        if len(ch)!=4:continue
                        q=np.asarray([[ch[j].evaluate(f) for j in range(4)] for f in range(a-offset(n)+1,z-offset(n)+1)])
                        q/=np.linalg.norm(q,axis=1,keepdims=True)
                        mx=2*np.arccos(np.clip(abs(q[:,0]),0,1)).max()
                        step=2*np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(axis=1)),0,1)).max()
                        w.writerow([n,o.name,path,round(mx,5),round(step,5)])
                        if n in stage.morning and n!='shadow' and o.name=='boy_rig' and 'forearm.R' in path:
                            assert mx<=.591 and step<.06,(n,mx,step)
    out.flush()
