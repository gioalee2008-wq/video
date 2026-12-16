from pathlib import Path
import sys,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
from dawn import marks,speak
from mathutils.bvhtree import BVHTree
import numpy as np
def tree(o):
    ob=o.evaluated_get(dg)
    return BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],[p.vertices[:] for p in ob.data.polygons])
with open(W/'qa/acting.csv','w') as out:
    w=csv.writer(out);w.writerow(['shot','index','eyes','mouth_height_mm','hand_triangle_pairs','notes'])
    for a,z,n,_ in shots:
        if n not in stage.bed and n not in marks:continue
        b.ops.wm.open_mainfile(filepath=str(W/'scenes'/(n+'.blend')),use_scripts=False)
        s=b.context.scene;dg=b.context.evaluated_depsgraph_get()
        face=s.objects['Acting V2 • Face']
        for f in (range(1,z-a+1) if n in marks and n!='mother' else [1,(z-a)//2,z-a]):
            s.frame_set(f);t=(a+f-1)/30
            eyes=max(face[k] for k in face.keys() if k.startswith('open_'))
            pairs=height=note=''
            if n in stage.bed:
                sheet=tree(s.objects['blanket'])
                pairs=sum(len(sheet.overlap(tree(s.objects['Hand_'+side]))) for side in 'LR')
            elif n!='mother':
                values=speak(n,t)
                boy=n in ('tell','yes')
                actor=s.objects['Mouth' if boy else 'mouth'].evaluated_get(dg)
                pts=np.asarray([v.co[:] for v in actor.data.vertices])
                height=round(np.ptp(pts[:,2])*1000,3)
                dad=s.objects['mouth'].data.shape_keys.key_blocks
                if abs((face['jaw'] if boy else dad['open'].value)-values[0])>.001:note='jaw'
                if abs(dad['open'].value if boy else face['jaw']-.058)>.001:note+=' offspeaker drift'
            w.writerow([n,a+f-1,round(eyes,4),height,pairs,note])
        out.flush()
