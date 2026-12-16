from pathlib import Path
from PIL import Image,ImageDraw
import sys
root=Path(__file__).resolve().parents[2]/'V4'
paths=sorted((root/'editorial'/sys.argv[1]).glob('*/*.png'))
if len(sys.argv)>2: paths=[p for p in paths if p.parent.name in sys.argv[2:]]
w=162;h=288
im=Image.new('RGB',(w*min(6,len(paths)),h*((len(paths)+5)//6)))
for j,p in enumerate(paths):
 a=Image.open(p).resize((w,h));ImageDraw.Draw(a).text((3,2),p.parent.name+p.stem);im.paste(a,(j%6*w,j//6*h))
im.save(root/'qa/sheet.jpg',quality=94)
