"""Assemble the complete editorial render with the revised mix and captions."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess

from PIL import Image
import sys
from grade import grade
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v3'))
from plan import P, offset, shots
V=P/'V4'

root = V / 'editorial'
width, height = 360, 640
movie = root / 'MIDNIGHT-V4-editorial.mp4'
pending = movie.with_suffix('.pending.mp4')
black = io.BytesIO()
Image.new('RGB', (width,height)).save(black,format='PNG')
manifest = []
for start,stop,name,_ in shots:
    for index in range(start,stop):
        if name == 'black':
            manifest.append((index,name,None))
        else:
            local = index - offset(name) + 1
            path = root / 'frames' / name / f'{local:04}.png'
            with Image.open(path) as im:
                assert im.size == (width,height) and im.mode == 'RGB', path
                im.verify()
            manifest.append((index,name,path))
assert len(manifest) == 1800 and sum(path is None for _,_,path in manifest) == 6
assert [i for i,n,p in manifest if not p] == list(range(1794,1800))
vf = ("scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
      "subtitles=audio/Dialogue.srt:force_style='FontName=DejaVu Sans,FontSize=15,Outline=1,"
      "Shadow=0.3,Alignment=2,MarginV=48,MarginL=11,MarginR=11'")
cmd = ['ffmpeg','-v','error','-nostdin','-y','-xerror','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-framerate',
       '30','-i','pipe:0','-i','audio/Mix.wav','-vf',vf,'-fps_mode','passthrough','-c:v','libx264',
       '-profile:v','high','-preset','medium','-crf','15','-maxrate','2200k','-bufsize','2200k',
       '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
       '-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',str(pending)]
with (root/'frames.csv').open('w',newline='') as out, subprocess.Popen(cmd,cwd=V,stdin=subprocess.PIPE) as encoder:
    rows=csv.writer(out)
    rows.writerow(['frame','shot','source','png_sha256'])
    for index,name,path in manifest:
        data = path.read_bytes() if path else black.getvalue()
        rows.writerow([index,name,str(path.relative_to(root)) if path else 'editorial black',hashlib.sha256(data).hexdigest()])
        with Image.open(io.BytesIO(data)) as frame:
            encoder.stdin.write(grade(frame,name).tobytes())
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError('FFmpeg export failed')
probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(pending)]))
v,a=probe['streams']
assert (v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'],v['codec_name'],v['pix_fmt']) == (
    width,height,'1800','30/1','h264','yuv420p')
assert a['codec_name']=='aac' and a['channels']==2 and int(a['sample_rate'])==48000
assert float(v['duration'])==float(a['duration'])==60
pts=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
    '-show_entries','frame=best_effort_timestamp_time','-of','json',str(pending)]))['frames']
assert len(pts)==1800 and all(abs(float(row['best_effort_timestamp_time'])-index/30)<.000001 for index,row in enumerate(pts))
subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(pending),'-f','null','-'],check=True)
pending.replace(movie)
(root/'export.json').write_text(json.dumps(probe,indent=2))
print(movie, movie.stat().st_size, hashlib.sha256(movie.read_bytes()).hexdigest())
