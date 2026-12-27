# default wallpaper from the supplied artwork, plus a night version mapped colour by colour
from PIL import Image
import functools
B='/home/claude/he/root/usr/share/helium'
im=Image.open('/home/claude/he/src/dunes.jpg').convert('RGB').resize((1920,1097),Image.LANCZOS).crop((0,8,1920,1088))
im.save(B+'/wall-dunes-light.png')
PAIRS=[((233,227,212),(27,33,47)),((218,205,181),(48,55,73)),((123,138,117),(70,88,79)),((145,156,139),(88,104,92)),
       ((45,62,80),(42,58,80)),((33,45,66),(17,23,37)),((193,98,70),(196,104,78)),((209,113,88),(200,112,90)),((60,82,104),(70,96,124))]
@functools.lru_cache(maxsize=None)
def night(r,g,b):
    ws=[(1/(((r-a)**2+(g-c)**2+(b-d)**2)**3+1.0),t,(r-a,g-c,b-d)) for (a,c,d),t in PAIRS]
    s=sum(w for w,_,_ in ws)
    return tuple(max(0,min(255,int(sum(w*(t[i]+o[i]*0.5) for w,t,o in ws)/s+0.5))) for i in range(3))
d=Image.new('RGB',im.size); d.putdata([night(*p) for p in im.getdata()]); d.save(B+'/wall-dunes-dark.png')
from PIL import ImageFilter
d.filter(ImageFilter.MedianFilter(5)).save(B+'/wall-dunes-dark.png')
