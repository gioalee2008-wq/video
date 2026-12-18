"""Keep at most one short raw batch in scratch. Production masters stay read-only."""
import argparse, fcntl, hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path

MINIMUM_FREE = 200_000_000

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot')
    parser.add_argument('first',type=int)
    parser.add_argument('stop',type=int)
    parser.add_argument('--preset',choices=['hd','hd8','hd4','native'],required=True)
    parser.add_argument('--test-restore',action='store_true',help='require a checkpoint, never render')
    arg=parser.parse_args()
    if not (arg.shot.isidentifier() and 0<=arg.first<arg.stop<=1794 and arg.stop-arg.first<=33):
        parser.error('Use a single shot with at most 33 animated frames.')
    store=Path(os.environ['MIDNIGHT_OUTPUT']).resolve()
    path=Path('checkpoints')/arg.preset/f'{arg.shot}-{arg.first}-{arg.stop-1}.zip'
    final=store/path
    final.parent.mkdir(parents=True,exist_ok=True)
    cmd=[sys.executable,str(Path(__file__).with_name('shot.py')),arg.shot,str(arg.first),str(arg.stop),'--preset',arg.preset]
    pixels=1080*1920*3 if arg.preset=='native' else 720*1280*3
    raw_reserve=(pixels+65536)*(arg.stop-arg.first)
    # No cleanup of an interrupted batch. A relaunch resumes from its individual frames.
    staging=store/'staging'/arg.preset/path.stem
    with (store/'.rolling.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if final.exists():
            if shutil.disk_usage(store).free < MINIMUM_FREE+raw_reserve:
                raise OSError('The restore needs room for its bounded PNGs beyond the 200 MB free-space floor.')
            with tempfile.TemporaryDirectory(dir=store) as scratch:
                dest=Path(scratch)/path
                dest.parent.mkdir(parents=True)
                os.link(final,dest)
                subprocess.run(cmd+['--restore'],env=dict(os.environ,MIDNIGHT_OUTPUT=scratch),check=True)
            print('Previously archived range passed a fresh decode.')
        else:
            if arg.test_restore:raise FileNotFoundError(final)
            if shutil.disk_usage(store).free < max(280_000_000,MINIMUM_FREE+2*raw_reserve+4_000_000):
                raise OSError('The batch needs room for its raw and packed outputs beyond the 200 MB free-space floor.')
            staging.mkdir(parents=True,exist_ok=True)
            if staging.is_symlink() or not staging.resolve().is_relative_to(store/'staging'):
                raise ValueError('Unsafe staging path')
            key=staging/'.owned'
            if not key.exists() and any(staging.iterdir()):raise RuntimeError('Unrecognized scratch contents')
            key.touch()
            subprocess.run(cmd+['--pack'],env=dict(os.environ,MIDNIGHT_OUTPUT=str(staging),MIDNIGHT_MIN_FREE_BYTES=str(MINIMUM_FREE)),check=True)
            # The packer just decoded every archive member and compared its RGB and ICC hashes.
            os.replace(staging/path,final)
            os.sync()
            shutil.rmtree(staging)
        print('Stored',final,hashlib.sha256(final.read_bytes()).hexdigest(),flush=True)
if __name__=='__main__':main()
