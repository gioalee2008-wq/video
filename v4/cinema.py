from pathlib import Path
import sys
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'midnight/v3'))
import render_capacity as rc
W=P/'V4'
rc.V=W
rc.CAPACITY_PRESETS['motion360']=(360,640,10,4,.13)
if 'motion' in sys.argv:
    rc.profile('motion360','tell',1327,1339,False)
else:
    for n,f in [('answer',1528),('mother',861),('contact',736),('lane',288)]:
        if n not in sys.argv:continue
        rc.profile('review540',n,f,f+1,False)
        if n=='answer':
            rc.V=P/'V3'
            rc.CAPACITY_PRESETS['before']=(540,960,12,4,.13)
            # Store comparison under the new checkpoint, with the V3 scene as source.
            rc.V=W/'baseline'
            (rc.V/'scenes').mkdir(parents=True,exist_ok=True)
            import shutil
            shutil.copyfile(P/'V3/scenes/answer.blend',rc.V/'scenes/answer.blend')
            rc.profile('before',n,f,f+1,False)
            rc.V=W
