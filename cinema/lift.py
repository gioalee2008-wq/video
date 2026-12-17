"""Apply the approved imitation grade during assembly. Preserve raw render files."""
from pathlib import Path
import os
import numpy as np
from PIL import Image

# Same 60% mix and 8-bit rounding as the approved mother-light PNG.
LUT=np.rint(np.interp(np.arange(256),[0,4,10,22,56,110,180,255],[0,10,24,44,79,132,194,255])).astype(int).tolist()*3

def picture(image, shot):
    if shot!='mother':
        return image
    assert image.mode=='RGB'
    return Image.blend(image,image.point(LUT),.6)

def grade_range(folder,frames):
    """Write approved, display-ready pictures separate from the hashed raw directory."""
    dest=folder.parent.parent/'graded'/folder.parent.name/'mother'
    dest.mkdir(parents=True,exist_ok=True)
    for frame in frames:
        name=f"{int(frame['index']):04}.png"
        with Image.open(folder/name) as im:
            rgb=picture(im.convert('RGB'),'mother')
            tmp=dest/(name+'.partial')
            rgb.save(tmp,format='PNG',compress_level=5)
            with Image.open(tmp) as check:assert check.tobytes()==rgb.tobytes()
            tmp.replace(dest/name)

if __name__=='__main__':
    out=Path(os.environ['MIDNIGHT_OUTPUT'])
    with Image.open(out/'native/mother/0855.png') as image:
        picture(image.convert('RGB'),'mother').save(out/'mother-light.png')
