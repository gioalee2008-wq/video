"""Run one explicitly requested V6D frame range, restarting once on worker failure."""
import argparse, csv, fcntl, hashlib, json, os, shutil, subprocess, time
from pathlib import Path
from PIL import Image

here=Path(__file__).resolve().parent
qa=Path(os.getenv('MIDNIGHT_INPUT',here.parents[1]/'RenderLock/input'))/'qa'
if not qa.is_dir():qa=here.parents[1]/'V6D/qa'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(folder,frame,cut,preset):
    i=int(frame['index'])
    p=folder/f'{i:04}.png'
    data=json.loads(p.with_suffix('.json').read_text())
    spec=data['spec'];config=spec['config']
    assert spec['index']==i and spec['local']==int(frame['local'])
    assert config['shot']==cut['shot'] and config['scene']==cut['scene_sha256'] and config['preset']==preset
    assert data['bytes']==p.stat().st_size and data['sha256']==digest(p)
    with Image.open(p) as im:
        im.load()
        assert im.size==((360,640) if preset=='proof' else (720,1280) if preset.startswith('hd') else (1080,1920)) and im.mode=='RGB'
        assert im.getbbox() and im.convert('L').getextrema()[1]>4
        return hashlib.sha256(im.tobytes()).hexdigest()

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('shot');arg.add_argument('first',type=int);arg.add_argument('stop',type=int,help='exclusive')
    arg.add_argument('--preset',default='native',choices=('native','hd','hd8','hd4','hd4-short','reference','proof'))
    arg.add_argument('--verify-only',action='store_true')
    mode=arg.add_mutually_exclusive_group()
    mode.add_argument('--pack',action='store_true',help='save and reopen a lossless render checkpoint')
    mode.add_argument('--restore',action='store_true',help='reconstruct without rendering')
    args=arg.parse_args()
    assert __debug__
    folder=Path(os.environ['MIDNIGHT_OUTPUT']).resolve()/args.preset/args.shot
    assert digest(qa/'timeline.csv')=='8c669e4711de57d4689cc8cccd488613e7d246f4fdc8290e48ca0f095c71efb2'
    assert digest(qa/'episode.csv')=='4a7e58bda21ec9f7274f5af6589ca59b48ae16345142c449a8c6419d8ec1f035'
    cut=next(r for r in csv.DictReader(open(qa/'timeline.csv')) if r['shot']==args.shot and r['shot']!='black')
    assert int(cut['start'])<=args.first<args.stop<=int(cut['stop_exclusive'])
    rows=list(csv.DictReader(open(qa/'episode.csv')))[args.first:args.stop]
    folder.mkdir(parents=True,exist_ok=True)
    with open(folder/'.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.restore:
            from archive import checkpoint
            checkpoint(folder,rows,cut,args.preset,restore=True)
        elif not args.verify_only:
            command=['run-bpy',str(here/'render.py'),args.shot,str(args.first),str(args.stop),args.preset]
            for attempt in range(2):
                if shutil.disk_usage(folder).free < 64*1024**2:raise OSError('Output volume below 64 MiB reserve')
                result=subprocess.run(command)
                if result.returncode==0:break
                if attempt:result.check_returncode()
                time.sleep(2)
        pixels=[verify(folder,row,cut,args.preset) for row in rows]
        assert len(set(pixels))==len(rows),'review identical source pictures before release'
        if args.pack:
            from archive import checkpoint
            checkpoint(folder,rows,cut,args.preset)
        if args.shot=='mother' and (not args.verify_only or args.pack):
            from lift import grade_range
            grade_range(folder,rows)
        print('Decoded and verified',len(rows),args.shot,args.preset)
if __name__=='__main__':main()
