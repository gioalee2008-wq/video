"""Stream verified native RGB checkpoints into a 30 FPS review or delivery MP4."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from PIL import Image,ImageDraw,ImageFont
from archive import read_frame
from lift import picture
from rgb_batch import HEIGHT, WIDTH, MAX_FRAMES, PRESETS, need_space, open_batch, qa, range_data, read_timeline

Y = {'grip':474,'passage':82,'one':90,'two':90,'plea':95,'memory':67,
     'tell':91,'ask':89,'yes':94,'answer':94,'shadow':98}
DIALOGUE_FONT=ImageFont.truetype('DejaVuSans.ttf',42)
FICTION_FONT=ImageFont.truetype('DejaVuSans.ttf',28)
FINAL_EXPORT_BUDGET=120_000_000

def locked_audio_and_captions():
    verification=Path(__file__).resolve().parents[1]/'v6d/verification.json'
    source=json.loads(verification.read_text())
    audio=qa.parent/'audio/mix.flac'
    captions=qa.parent/'captions.srt'
    assert sha256(audio.read_bytes()).hexdigest()==source['mix_sha256']
    assert sha256(captions.read_bytes()).hexdigest()==source['srt_sha256']
    text={}
    for block in captions.read_text().strip().split('\n\n'):
        index,stamp,*lines=block.splitlines()
        assert ' --> ' in stamp
        text[index]=lines
    assert len(text)==24
    return audio,captions,text

def overlays(rgb, frame, text):
    shot=frame['shot']
    index=int(frame['index'])
    image=picture(Image.frombytes('RGB',(WIDTH,HEIGHT),rgb),shot)
    draw=ImageDraw.Draw(image)
    if index<97:
        for line,heading in enumerate(('Fiction inspired by','Georgian folklore')):
            draw.text((450,132+36*line),heading,anchor='mm',font=FICTION_FONT,
                      fill='#f8dfba',stroke_width=4,stroke_fill='#090d15')
    if frame['caption']:
        for line,heading in enumerate(text[frame['caption']]):
            center=(332,2*Y.get(shot,443)+52*line)
            style={'anchor':'mm','font':DIALOGUE_FONT,'stroke_width':4}
            box=draw.textbbox(center,heading,**style)
            assert box[0]>=44 and box[2]<=616 and box[1]>=100 and box[3]<=992, (index,box)
            draw.text(center,heading,fill='#fffaf1',stroke_fill='#040910',**style)
    return image.tobytes()

def plan(paths):
    spans=[]
    for path in paths:
        name=re.fullmatch(r'([a-z]+)-(\d+)-(\d+)',path.stem)
        if not name or path.parent.name not in PRESETS:
            raise ValueError(f'Unrecognized checkpoint name: {path}')
        shot, first, last=name.groups()
        first,stop=int(first),int(last)+1
        with ZipFile(path) as archive:
            names=set(archive.namelist())
            rgb='frames.json' in names
            cut,rows=range_data(shot,first,stop,MAX_FRAMES if rgb else 33)
            if rgb:
                manifest=json.loads(archive.read('frames.json'))
                assert [entry['spec']['index'] for entry in manifest['records']]==list(range(first,stop))
            else:
                assert names=={f'{index:04}.{suffix}' for index in range(first,stop) for suffix in ('json','webp')}
        spans.append((first,stop,path,cut,rows,rgb))
    spans.sort()
    for previous,current in zip(spans,spans[1:]):
        assert previous[1]==current[0], (previous[2],current[2])
    return spans

def check_delivery(path,count):
    probe=subprocess.check_output([
        'ffprobe','-v','error','-count_frames','-show_streams','-show_frames','-of','json',str(path),
    ])
    data=json.loads(probe)
    video,audio=data['streams']
    assert (video['codec_name'],video['pix_fmt'],video['width'],video['height'])==('h264','yuv420p',WIDTH,HEIGHT)
    assert video['r_frame_rate']==video['avg_frame_rate']=='30/1'
    assert int(video['nb_read_frames'])==count
    assert audio['codec_name']=='aac' and audio['sample_rate']=='48000' and audio['channels']==2
    assert Fraction(audio['start_time'])==0 and int(audio['duration_ts'])*Fraction(audio['time_base'])==Fraction(count,30)
    stamp=[int(f['best_effort_timestamp'])*Fraction(video['time_base']) for f in data['frames'] if f['media_type']=='video']
    assert stamp==[Fraction(i,30) for i in range(count)]
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path),'-f','null','-'],check=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('archives',nargs='+',type=Path)
    parser.add_argument('--full',action='store_true',help='assemble a complete, already rendered timeline')
    args=parser.parse_args()
    assert __debug__
    output=args.output
    if output.resolve().is_relative_to(qa.parent.resolve()):
        raise ValueError('Export outside the locked input directory.')
    if output.suffix!='.mp4' or output.exists():
        raise FileExistsError(f'Choose a new MP4 path: {output}')
    output.parent.mkdir(parents=True,exist_ok=True)
    temporary=output.with_suffix('.partial.mp4')
    if temporary.exists():
        raise FileExistsError(temporary)
    spans=plan(args.archives)
    first,stop=spans[0][0],spans[-1][1]
    _,timeline=read_timeline()
    if args.full:
        assert (first,stop)==(0,1794)
        assert [frame['shot'] for frame in timeline[1794:]]==['black']*6
        stop=1800
    else:
        assert stop-first<=300, 'Use --full only for all 1794 completed exposures.'
    count=stop-first
    audio,captions,text=locked_audio_and_captions()
    sidecar=output.with_suffix('.srt')
    if args.full and sidecar.exists() and sidecar.read_bytes()!=captions.read_bytes():
        raise FileExistsError(f'Conflicting subtitle file: {sidecar}')
    budget=(FINAL_EXPORT_BUDGET*count+1799)//1800
    need_space(output.parent,budget+4_000_000)
    command=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pixel_format','rgb24',
        '-video_size',f'{WIDTH}x{HEIGHT}','-framerate','30','-i','pipe:0',
        '-i',str(audio),'-map','0:v','-map','1:a',
        '-af',f'atrim=start_sample={first*1600}:end_sample={stop*1600},asetpts=PTS-STARTPTS',
        '-c:v','libx264','-preset','medium','-threads','2','-crf','15','-pix_fmt','yuv420p',
        '-c:a','aac','-b:a','256k','-movflags','+faststart','-fs',str(budget),str(temporary)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        with encoder.stdin:
            for _,_,path,cut,rows,rgb_archive in spans:
                if rgb_archive:
                    decoded=open_batch(path,cut,rows,path.parent.name)
                    for frame,(rgb,_,_) in zip(rows,decoded,strict=True):
                        encoder.stdin.write(overlays(rgb,frame,text))
                else:
                    with ZipFile(path) as archive:
                        for frame in rows:
                            _,image=read_frame(archive,frame,path.parent.name,cut['scene_sha256'])
                            assert image.size==(WIDTH,HEIGHT)
                            encoder.stdin.write(overlays(image.tobytes(),frame,text))
            if args.full:
                black=bytes(WIDTH*HEIGHT*3)
                for _ in range(6):
                    encoder.stdin.write(black)
        if encoder.wait()!=0:
            raise RuntimeError('FFmpeg export failed')
    check_delivery(temporary,count)
    if args.full:
        staged_caption=sidecar.with_suffix('.partial.srt')
        staged_caption.write_bytes(captions.read_bytes())
        staged_caption.replace(sidecar)
    temporary.replace(output)
    print(f'Encoded and verified {count} consecutive frames at 30 FPS in {output}')

if __name__=='__main__':
    main()
