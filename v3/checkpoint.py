"""Save an explicit private transfer set. Exclude caches and rejected frames."""
from plan import P,V
from finish import index,sha
from zipfile import ZipFile,ZIP_STORED
import subprocess,json
repo=P/'midnight'
frames,missing=index()
assert len(list((V/'scenes').glob('*.blend')))==20
assert 'STAGED' not in (V/'shots.csv').read_text()
paths=[V/'shots.csv',V/'frames.csv',V/'report.md',V/'MIDNIGHT-audio.m4a',P/'MIDNIGHT_Recovered_Checkpoint_v2.zip']
for directory,extensions in [('scenes',{'.blend','.png'}),('qa',{'.json','.log','.txt','.mp4'}),('audio',{'.npy','.csv','.srt','.json','.wav'})]:
    paths.extend(p for p in sorted((V/directory).iterdir()) if p.suffix in extensions and p.is_file())
for _,_,name,_,state,path,_ in frames:
    if state=='PNG':paths.extend([V/path,(V/path).with_suffix('.json')])
for directory in ['v3','midnight','v2/pipeline','v2/episodes']:
    paths.extend(sorted((repo/directory).glob('*.py')))
paths.extend([repo/'v3/review.html',repo/'v3/README.md',repo/'PRODUCTION_ASSETS.json',repo/'TOOLCHAIN.md',repo/'AGENTS.md'])
dst=V/'MIDNIGHT-V3.zip'
tmp=dst.with_suffix('.pending')
with ZipFile(tmp,'w',compression=ZIP_STORED) as z:
    hashes=[]
    for p in paths:
        relative=p.relative_to(P).as_posix()
        hashes.append(sha(p)+'  '+relative)
        z.write(p,relative)
    z.writestr('SHA256SUMS','\n'.join(hashes)+'\n')
    z.writestr('CODE_REVISION',subprocess.check_output(['git','-C',repo,'rev-parse','HEAD']))
with ZipFile(tmp) as z:
    assert z.testzip() is None and len(z.namelist())==len(paths)+2
tmp.replace(dst)
print(dst,dst.stat().st_size,sha(dst))
