"""Pack a bounded checkpoint with exact decoded pixels. No deletion of render files."""
from pathlib import Path
from zipfile import ZipFile,ZIP_STORED
from PIL import Image
from hashlib import sha256
import io,json,os

def pixel_hash(im):
    assert im.mode=='RGB'
    return sha256(im.tobytes()).hexdigest()

def read_frame(z,frame,preset,scene):
    name=f"{int(frame['index']):04}"
    data=json.loads(z.read(name+'.json'))
    spec=data['spec'];cfg=spec['config']
    assert cfg['preset']==preset and cfg['scene']==scene and cfg['shot']==frame['shot']
    assert spec['index']==int(frame['index']) and spec['local']==int(frame['local'])
    im=Image.open(io.BytesIO(z.read(name+'.webp')))
    assert list(im.size)==cfg['resolution'] and pixel_hash(im)==data['rgb_sha256']
    assert sha256(im.info.get('icc_profile',b'')).hexdigest()==data['profile_sha256']
    return data,im

def checkpoint(folder,rows,cut,preset,restore=False):
    archive=folder.parents[1]/'checkpoints'/preset/(cut['shot']+'-'+rows[0]['index']+'-'+rows[-1]['index']+'.zip')
    archive.parent.mkdir(parents=True,exist_ok=True)
    scene=cut['scene_sha256']
    if restore:
        with ZipFile(archive) as z:
            for frame in rows:
                data,im=read_frame(z,frame,preset,scene)
                png=folder/f"{int(frame['index']):04}.png"
                side=png.with_suffix('.json')
                if png.exists() and side.exists():
                    try:
                        old=json.loads(side.read_text())
                        if old['spec']==data['spec'] and sha256(png.read_bytes()).hexdigest()==old['sha256']:
                            with Image.open(png) as current:
                                if (pixel_hash(current)==data['rgb_sha256'] and
                                    sha256(current.info.get('icc_profile',b'')).hexdigest()==data['profile_sha256']):continue
                    except (OSError,ValueError,KeyError,TypeError):pass
                    raise RuntimeError(f'Conflicting pair {png}. Restore to a separate output root.')
                tmp=png.with_suffix('.pending.png')
                im.save(tmp,compress_level=3)
                data.update(source_png=data['sha256'],sha256=sha256(tmp.read_bytes()).hexdigest(),bytes=tmp.stat().st_size)
                note=side.with_suffix('.pending.json')
                note.write_text(json.dumps(data,indent=2)+'\n')
                tmp.replace(png);note.replace(side)
    else:
        tmp=archive.with_suffix('.pending')
        with ZipFile(tmp,'w',compression=ZIP_STORED) as z:
            for frame in rows:
                name=f"{int(frame['index']):04}"
                png=folder/(name+'.png')
                data=json.loads(png.with_suffix('.json').read_text())
                assert data['sha256']==sha256(png.read_bytes()).hexdigest()
                with Image.open(png) as im:
                    data['rgb_sha256']=pixel_hash(im)
                    profile=im.info.get('icc_profile',b'')
                    data['profile_sha256']=sha256(profile).hexdigest()
                    with z.open(name+'.webp','w') as stream:
                        im.save(stream,format='WEBP',lossless=True,method=4,icc_profile=profile)
                z.writestr(name+'.json',json.dumps(data))
        with ZipFile(tmp) as z:
            for frame in rows:read_frame(z,frame,preset,scene)
        with tmp.open('rb') as f:os.fsync(f.fileno())
        if archive.exists() and archive.read_bytes()!=tmp.read_bytes():
            with ZipFile(archive) as z:
                for frame in rows:
                    data,_=read_frame(z,frame,preset,scene)
                    png=folder/f"{int(frame['index']):04}.png"
                    with Image.open(png) as im:assert pixel_hash(im)==data['rgb_sha256']
            tmp.unlink()
        else:tmp.replace(archive)
    print('Verified checkpoint',archive,sha256(archive.read_bytes()).hexdigest(),flush=True)
