"""Pack, verify and resume bounded native 720p batches without losing RGB pixels."""
import argparse
from base64 import b64decode, b64encode
import csv
from fractions import Fraction
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile, ZIP_STORED

from PIL import Image
from shot import qa, verify

WIDTH, HEIGHT = 720, 1280
PIXELS = WIDTH * HEIGHT * 3
FREE_FLOOR = 200_000_000
MAX_FRAMES = 16
PRESETS = ('hd', 'hd4', 'hd8')
CODECS = {
    'rgb264': ('libx264rgb-crf0-nut-v1', 'h264',
               ('-c:v','libx264rgb','-crf','0','-preset','veryfast',
                '-g',str(MAX_FRAMES),'-bf','0')),
    'ffv1': ('ffv1-level3-nut-v1', 'ffv1',
             ('-c:v','ffv1','-level','3','-pix_fmt','bgr0')),
}
TIMELINE = '8c669e4711de57d4689cc8cccd488613e7d246f4fdc8290e48ca0f095c71efb2'
EPISODE = '4a7e58bda21ec9f7274f5af6589ca59b48ae16345142c449a8c6419d8ec1f035'

def need_space(directory, additional):
    free = shutil.disk_usage(directory).free
    if free < FREE_FLOOR + additional:
        raise OSError(f'Only {free:,} bytes are free on {directory}. Keep {FREE_FLOOR:,} bytes beyond this write.')

def read_timeline():
    result = []
    for name, expected in (('timeline.csv', TIMELINE), ('episode.csv', EPISODE)):
        path = qa / name
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Locked timing file changed: {path}')
        with path.open() as stream:
            result.append(list(csv.DictReader(stream)))
    return result

def range_data(shot, first, stop, limit=MAX_FRAMES):
    cuts, episode = read_timeline()
    cut = next(row for row in cuts if row['shot'] == shot and shot != 'black')
    if not int(cut['start']) <= first < stop <= int(cut['stop_exclusive']) or stop-first > limit:
        raise ValueError(f'Choose up to {limit} consecutive exposures within one shot.')
    rows = episode[first:stop]
    assert [int(row['index']) for row in rows] == list(range(first,stop))
    assert all(row['shot']==shot for row in rows)
    return cut, rows

def ffmpeg(*args, data):
    return subprocess.run(
        ['ffmpeg','-nostdin','-v','error',*args],
        input=data,stdout=subprocess.PIPE,check=True,
    ).stdout

def video_stream(raw, codec='rgb264'):
    return ffmpeg(
        '-f','rawvideo','-pixel_format','rgb24','-video_size',f'{WIDTH}x{HEIGHT}',
        '-framerate','30','-i','pipe:0','-an',*CODECS[codec][2],
        '-threads','2','-f','nut','pipe:1',data=raw,
    )

def open_batch(path, cut, rows, preset):
    assert __debug__
    with ZipFile(path) as archive:
        manifest = json.loads(archive.read('frames.json'))
        video = archive.read('frames.nut')
    records = manifest['records']
    expected_codec=next((value[1] for value in CODECS.values() if value[0]==manifest['codec']),None)
    if expected_codec is None or manifest['sha256']!=sha256(video).hexdigest() or len(records)!=len(rows):
        raise ValueError(f'Invalid batch: {path}')
    probe = subprocess.run([
        'ffprobe','-v','error','-show_frames','-show_streams','-of','json','-i','pipe:0',
    ],input=video,stdout=subprocess.PIPE,check=True)
    info = json.loads(probe.stdout)
    (track,) = info['streams']
    assert track['codec_name']==expected_codec
    stamps = [Fraction(track['time_base']) * int(frame['best_effort_timestamp']) for frame in info['frames']]
    assert (track['width'],track['height'],track['r_frame_rate'])==(WIDTH,HEIGHT,'30/1')
    assert stamps==[Fraction(n,30) for n in range(len(rows))]
    decoded = ffmpeg('-xerror','-i','pipe:0','-map','0:v:0','-pix_fmt','rgb24','-f','rawvideo','pipe:1',data=video)
    assert len(decoded)==len(rows)*PIXELS
    profiles = {digest:b64decode(value,validate=True) for digest,value in manifest['profiles'].items()}
    for digest,value in profiles.items():
        assert sha256(value).hexdigest()==digest
    frames = []
    for index,(record,row) in enumerate(zip(records,rows,strict=True)):
        spec = record['spec']
        cfg = spec['config']
        assert spec['index']==int(row['index']) and spec['local']==int(row['local'])
        assert cfg['scene']==cut['scene_sha256'] and cfg['shot']==row['shot'] and cfg['preset']==preset
        assert cfg['resolution']==[WIDTH,HEIGHT]
        rgb = decoded[index*PIXELS:(index+1)*PIXELS]
        assert sha256(rgb).hexdigest()==record['rgb_sha256']
        frames.append((rgb,profiles[record['icc_sha256']],record))
    return frames

def pack(folder, destination, cut, rows, preset, codec):
    profiles, records, rgb = {}, [], []
    for row in rows:
        expected = verify(folder,row,cut,preset)
        path = folder / f"{int(row['index']):04}.png"
        record = json.loads(path.with_suffix('.json').read_text())
        with Image.open(path) as image:
            pixels = image.tobytes()
            profile = image.info.get('icc_profile',b'')
        icc = sha256(profile).hexdigest()
        assert sha256(pixels).hexdigest()==expected
        profiles[icc] = b64encode(profile).decode('ascii')
        records.append(dict(record,rgb_sha256=expected,icc_sha256=icc))
        rgb.append(pixels)
    raw=b''.join(rgb)
    if codec=='auto':
        codec,video=min(((name,video_stream(raw,name)) for name in CODECS),key=lambda result:len(result[1]))
    else:
        video=video_stream(raw,codec)
    metadata = json.dumps({'codec':CODECS[codec][0],'sha256':sha256(video).hexdigest(),
        'profiles':profiles,'records':records},separators=(',',':')).encode()
    need_space(destination.parent,len(video)+len(metadata)+4096)
    staged = destination.with_suffix('.partial')
    with ZipFile(staged,'w',ZIP_STORED) as archive:
        archive.writestr('frames.nut',video)
        archive.writestr('frames.json',metadata)
    # Reopen and decode before making the checkpoint visible to other processes.
    verified=open_batch(staged,cut,rows,preset)
    with staged.open('rb') as stream:
        os.fsync(stream.fileno())
    staged.replace(destination)
    descriptor=os.open(destination.parent,os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return verified

def restore(frames, directory):
    directory.mkdir(parents=True,exist_ok=True)
    for pixels,icc,record in frames:
        png=directory/f"{record['spec']['index']:04}.png"
        sidecar=png.with_suffix('.json')
        if png.exists():
            with Image.open(png) as image:
                same=image.mode=='RGB' and image.size==(WIDTH,HEIGHT) and image.tobytes()==pixels and image.info.get('icc_profile',b'')==icc
            if not same:
                raise FileExistsError(f'Conflicting restored frame {png}')
            if sidecar.exists():
                side=json.loads(sidecar.read_text())
                if side['sha256']!=sha256(png.read_bytes()).hexdigest() or side['spec']!=record['spec']:
                    raise FileExistsError(f'Conflicting restored metadata {sidecar}')
                continue
            # Recover cleanly when a prior restore installed the PNG before its sidecar.
            need_space(directory,65536)
        else:
            if sidecar.exists():
                raise FileExistsError(f'Unexpected metadata without its image: {sidecar}')
            need_space(directory,PIXELS+65536)
            staged=png.with_suffix('.pending.png')
            Image.frombytes('RGB',(WIDTH,HEIGHT),pixels).save(staged,format='PNG',icc_profile=icc)
            with Image.open(staged) as image:
                assert image.tobytes()==pixels and image.info.get('icc_profile',b'')==icc
            staged.replace(png)
        updated=dict(record,source_png=record['sha256'],sha256=sha256(png.read_bytes()).hexdigest(),bytes=png.stat().st_size)
        note=sidecar.with_suffix('.pending.json')
        note.write_text(json.dumps(updated,indent=2)+'\n')
        note.replace(sidecar)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shot')
    parser.add_argument('first',type=int)
    parser.add_argument('stop',type=int)
    parser.add_argument('--preset',required=True,choices=PRESETS)
    parser.add_argument('--codec',choices=('auto',*CODECS),default='auto',
                        help='auto keeps the smaller CPU lossless stream when creating a batch')
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--raw',type=Path,help='pack an existing shot folder without rendering')
    mode.add_argument('--render-batch',action='store_true',help='render this explicitly requested range only')
    mode.add_argument('--verify-only',action='store_true')
    mode.add_argument('--restore-directory',type=Path)
    args=parser.parse_args()
    cut,rows=range_data(args.shot,args.first,args.stop)
    assert __debug__
    store=Path(os.environ['MIDNIGHT_OUTPUT']).resolve()
    if store.is_relative_to(qa.parent.resolve()) or (
            args.restore_directory and args.restore_directory.resolve().is_relative_to(qa.parent.resolve())):
        raise ValueError('Keep batch output and restoration outside the locked input directory.')
    destination=store/'checkpoints-rgb'/args.preset/f'{args.shot}-{args.first}-{args.stop-1}.zip'
    destination.parent.mkdir(parents=True,exist_ok=True)
    with (store/'.rolling.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        frames=None
        if not destination.exists():
            if args.verify_only or args.restore_directory is not None:
                raise FileNotFoundError(destination)
            folder=args.raw
            if args.render_batch:
                # Budget two raw-sized copies plus overhead beyond the required free-space floor.
                need_space(store,2*len(rows)*(PIXELS+65536)+4_000_000)
                staging=store/'staging-rgb'/args.preset/destination.stem
                staging.mkdir(parents=True,exist_ok=True)
                marker=staging/'.owned'
                if staging.is_symlink() or not staging.resolve().is_relative_to(store/'staging-rgb'):
                    raise ValueError('Unsafe staging directory')
                if not marker.exists() and any(staging.iterdir()):
                    raise ValueError('Unrecognized files in staging directory')
                marker.touch()
                subprocess.run([
                    'run-bpy',str(Path(__file__).with_name('render.py')),
                    args.shot,str(args.first),str(args.stop),args.preset,
                ],env=dict(os.environ,MIDNIGHT_OUTPUT=str(staging),MIDNIGHT_MIN_FREE_BYTES=str(FREE_FLOOR)),check=True)
                folder=staging/args.preset/args.shot
            frames=pack(folder,destination,cut,rows,args.preset,args.codec)
        if frames is None:
            frames=open_batch(destination,cut,rows,args.preset)
        if args.render_batch:
            staging=store/'staging-rgb'/args.preset/destination.stem
            if staging.is_dir() and not staging.is_symlink() and (staging/'.owned').is_file() and staging.resolve().is_relative_to(store/'staging-rgb'):
                shutil.rmtree(staging)
        if args.restore_directory is not None:
            restore(frames,args.restore_directory)
    print(f'Verified {len(frames)} frames in {destination}',flush=True)

if __name__=='__main__':
    main()
