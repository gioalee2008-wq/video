"""Check the locked V6D pair and export only the 33-frame reveal excerpt."""
from pathlib import Path
import csv, hashlib, json, os, subprocess as sp, sys
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from shot import qa,verify
from lift import picture

HERE=Path(__file__).resolve().parent
source=Path(os.environ['MIDNIGHT_OUTPUT'])
dest=source.parent/'review'
dest.mkdir(exist_ok=True)
pre=json.loads((HERE/'estimate.json').read_text())['by_scene']
frames=list(csv.DictReader((qa/'episode.csv').open()))
cuts={row['shot']:row for row in csv.DictReader((qa/'timeline.csv').open())}
dims={'hd':(720,1280),'native':(1080,1920)}
first,stop=1752,1785
def frame(mode,shot,i):
    folder=source/mode/shot
    verify(folder,frames[i],cuts[shot],mode)
    path=folder/f'{i:04d}.png'
    results=json.loads(path.with_suffix('.json').read_text())
    im=picture(Image.open(path).convert('RGB'),shot)
    config=results['spec']['config']
    assert config['resolution']==list(dims[mode]) and config['samples']==16
    assert config['threshold']==.085 and config['shutter']==.5 and config['minimum']==4
    return im,results

def total(row):
    return sum(row[k] for k in ('eval','render','save_verify'))

def stills():
    info={mode:{} for mode in dims}
    for shot,before in pre.items():
        i=before['index']
        images=[];configs=[]
        for mode in dims:
            im,r=frame(mode,shot,i)
            cfg=r['spec']['config'].copy()
            for k in ('preset','resolution'):cfg.pop(k)
            configs.append(cfg)
            images.append(im.resize(dims['hd'],Image.Resampling.LANCZOS).convert('L'))
            if shot=='mother':
                assert im.tobytes()==Image.open(source/'graded'/mode/shot/f'{i:04d}.png').tobytes()
            im.save(dest/f'{shot}-{mode}.png',compress_level=5)
            info[mode][shot]=dict(i=i,seconds=round(total(r),3),open=round(r['load'],3),
                                  peak_mib=round(r['peak_kib']/1024,1),bytes=r['bytes'],weight=before['n'])
        assert configs[0]==configs[1]
        for k in info:info[k][shot]['mean_abs_Y_at_720']=round(float(np.abs(np.subtract(*[np.asarray(im,dtype=float) for im in images])).mean()),3)
    assert sum(v['weight'] for v in info['hd'].values())==1794
    for mode in dims:
        rows=info[mode]
        hours=sum(v['weight']*v['seconds']+v['open']*len(pre[n]['shots']) for n,v in rows.items())/3600
        amount=sum(v['weight']*v['bytes'] for v in rows.values())
        rows['estimate']=dict(hours=round(hours,2),png_gb=round(amount/1e9,3))
    (dest/'stills.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)

def check_movie(movie,size):
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,r_frame_rate,width,height,duration,sample_rate:format=duration','-of','json',str(movie)]))
    v,a=meta['streams']
    assert (v['width'],v['height'])==size and v['r_frame_rate']=='30/1' and v['codec_name']=='h264'
    assert a['codec_name']=='aac' and a['sample_rate']=='48000' and abs(float(a['duration'])-1.1)<.001
    assert float(v['duration'])==float(meta['format']['duration'])==1.1
    times=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=pts_time','-of','json',str(movie)]))
    assert np.allclose([float(x['pts_time']) for x in times['frames']],np.arange(33)/30,atol=1e-6,rtol=0)
    raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(movie),'-map','0:v:0','-f','framemd5','-','-map','0:a:0','-f','null','-'])
    hashes=[x.split(',')[-1] for x in raw.decode().splitlines() if x and not x.startswith('#')]
    assert len(hashes)==len(set(hashes))==33
    return dict(file=movie.name,frames=len(hashes),sha256=hashlib.sha256(movie.read_bytes()).hexdigest())

def motion(single=False):
    snd=source.parent/'input/audio/mix.flac'
    lock=json.loads((HERE.parent/'v6d/verification.json').read_text())
    assert hashlib.sha256(snd.read_bytes()).hexdigest()==lock['mix_sha256']
    sub=source.parent/'input/captions.srt'
    assert hashlib.sha256(sub.read_bytes()).hexdigest()==lock['srt_sha256']
    cue=sub.read_text().strip().split('\n')[-1]
    result={}
    for mode,(w,h) in dims.items():
        if single and mode!='hd':continue
        movie=dest/f'shadow-{mode}.mp4'
        scale=w//360
        font=ImageFont.truetype('DejaVuSans.ttf',21*scale)
        proc=sp.Popen(['ffmpeg','-y','-nostdin','-v','error','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24',
           '-framerate','30','-i','-','-i',str(snd),'-af',f'atrim=start_sample={first*1600}:end_sample={stop*1600},asetpts=PTS-STARTPTS',
           '-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-preset','medium','-threads','2','-c:a','aac','-b:a','256k','-movflags','+faststart',str(movie)],stdin=sp.PIPE)
        patches=[];means=[];times=[];peaks=[];pixels=set();steps=[]
        for i in range(first,stop):
            im,r=frame(mode,'shadow',i)
            if i!=1777 and not r['load']:times.append(total(r))
            peaks.append(r['peak_kib']/1024)
            pixels.add(hashlib.sha256(im.tobytes()).hexdigest())
            y=np.asarray(im.convert('L'),np.float32)
            # Plain wall, above the character and the moving shadow, before captions.
            patches.append(y[24*scale:78*scale,40*scale:256*scale].copy())
            means.append(float(y.mean()))
            if i!=first:steps.append(float(np.abs(y-previous).mean()))
            previous=y
            if frames[i]['caption']:
                assert frames[i]['caption']=='24'
                ImageDraw.Draw(im).text((166*scale,98*scale),cue,anchor='mm',font=font,fill='#fffaf1',stroke_width=2*scale,stroke_fill='#040910')
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        assert proc.wait()==0 and len(pixels)==33
        result[mode]=dict(check_movie(movie,(w,h)),warm_frames=len(times),warm_median_s=float(np.median(times)),
           warm_mean_s=float(np.mean(times)),peak_mib=max(peaks),max_mean_luma_step=float(max(abs(np.diff(means)))),
           wall_mean_abs_step=float(np.abs(np.diff(np.stack(patches),axis=0)).mean()),min_motion=min(steps),
           median_motion=float(np.median(steps)),max_motion=max(steps),peak_step_frame=int(first+1+np.argmax(steps)))
    if single:
        print(result);return
    movie=dest/'comparison.mp4'
    graph=("[0:v]pad=720:1352:0:72:color=0x10171d,drawtext=text='720p':fontsize=34:fontcolor=white:x=(w-tw)/2:y=16[l];"
           "[1:v]scale=720:1280:flags=lanczos,pad=720:1352:0:72:color=0x10171d,drawtext=text='1080p':fontsize=34:fontcolor=white:x=(w-tw)/2:y=16[r];[l][r]hstack=inputs=2[v]")
    sp.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(dest/'shadow-hd.mp4'),'-i',str(dest/'shadow-native.mp4'),
        '-filter_complex',graph,'-map','[v]','-map','0:a','-c:v','libx264','-crf','15','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(movie)],check=True)
    result['pair']=check_movie(movie,(1440,1352))
    (dest/'motion.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':
    if 'stills' in sys.argv:stills()
    if 'motion' in sys.argv:motion()
    if 'hd' in sys.argv:motion(True)
