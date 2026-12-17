"""Create one reversible viewing option for the imitation. Preserve all raw files."""
import os
from pathlib import Path
import numpy as np
from PIL import Image
out=Path(os.environ['MIDNIGHT_OUTPUT'])
source=Image.open(out/'native/mother/0855.png').convert('RGB')
assert source.size==(1080,1920)
# Mix 60 percent of the existing threshold proof curve with the source.
lut=np.rint(np.interp(np.arange(256),[0,4,10,22,56,110,180,255],[0,10,24,44,79,132,194,255])).astype(int).tolist()
Image.blend(source,source.point(lut*3),.6).save(out/'mother-light.png')
