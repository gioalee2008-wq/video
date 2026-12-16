from pathlib import Path
from PIL import Image
import subprocess
from grade import grade
P=Path(__file__).resolve().parents[2]
A=P/'V3';B=P/'V4';D=B/'qa'
def read(n):
    return Image.open(n)
cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x640','-framerate','30','-i','pipe:0','-i',str(B/'audio/Mix.wav'),'-filter_complex','[1:a]atrim=start_sample=288000:end_sample=579200,asetpts=PTS-STARTPTS[a]','-map','0:v','-map','[a]','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(D/'entrance.mp4')]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    for f in range(1,183):
        frame=Image.new('RGB',(720,640))
        for j,path in enumerate([A,B]):
            with read(path/'editorial/frames/lane'/f'{f:04}.png') as im:
                frame.paste(im if not j else grade(im,'lane'),(j*360,0))
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    assert p.wait()==0
