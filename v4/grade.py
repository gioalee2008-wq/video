"""Editorial display transform for studio-lit shots. Camera and frame dimensions remain native."""
from PIL import Image
def table(rgb,lift):
    return [round(min(255,lift+gain*i*(.83+.17*i/255))) for gain in rgb for i in range(256)]
night=table((.77,.87,1.02),2)
street=table((.44,.57,.74),1)
warm=table((1.03,.988,.93),0)
def grade(im,n):
    if n in ('shadow','memory','black'):return im
    if n=='lane':return im.point(street)
    return im.point(warm if n in ('tell','ask','yes','answer','human') else night)
