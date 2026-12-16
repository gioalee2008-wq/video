from pathlib import Path
from PIL import Image,ImageDraw
import sys,subprocess as sp
P=Path(__file__).resolve().parents[2]; W=P/'V4'
sys.path.insert(0,str(P/'midnight/v3'))
from plan import shots,offset
from grade import grade
D=W/'editorial'
def sheet(frames,path,cols=5,w=153):
 h=w*16//9
 canvas=Image.new('RGB',(cols*w,((len(frames)+cols-1)//cols)*h))
 for j,(label,im) in enumerate(frames):
    tile=im.resize((w,h),Image.Resampling.LANCZOS)
    ImageDraw.Draw(tile).text((4,4),label,fill='white',stroke_width=1,stroke_fill='black')
    canvas.paste(tile,(j%cols*w,j//cols*h))
 canvas.save(W/'qa'/path,quality=94)
if 'movies' in sys.argv:
 picks=[(a+z)//2 for a,z,n,_ in shots[:-1]]+[1750,1772,1793,1794,1799]
 raw=sp.check_output(['ffmpeg','-v','error','-i',str(D/'MIDNIGHT-V4-editorial.mp4'),'-vf','select='+'+'.join(f'eq(n\\,{i})' for i in sorted(picks)),'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'])
 size=360*640*3
 assert len(raw)==size*len(picks)
 sheet([(str(i),Image.frombytes('RGB',(360,640),raw[j*size:(j+1)*size])) for j,i in enumerate(sorted(picks))],'screen.jpg')
else:
 shotlist=[]
 for n,ff in [('lane',[1,43,60,87,113,144,182]),('contact',[30,44,55]),('tell',[36,42,58,68,72]),('ask',[6,10,16,21,29]),('yes',[8,14,23,34,46])]:
    for f in ff:
        im=Image.open(D/'frames'/n/f'{f:04}.png')
        shotlist.append((n+str(f),grade(im,n)))
 sheet(shotlist,'preview.jpg')
 frames=sorted((W/'optimization/motion360/tell').glob('*.png'))
 sheet([(p.stem,Image.open(p)) for p in frames],'sequence.jpg',4)
