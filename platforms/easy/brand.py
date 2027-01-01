"""Draw installer chrome at the native Debian banner and BIOS menu sizes."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import math,io,os
def banner(version,boot=False):
    factor=3
    w,h=(640,480) if boot else (800,75)
    im=Image.new("RGB",(w*factor,h*factor),'#101c30')
    d=ImageDraw.Draw(im)
    teal='#72ecda';white='#f3f8ff';orange='#ffab6d'
    def label(x,y,t,size,color,bold):
        name='DejaVuSans'+('-Bold' if bold else '')+'.ttf'
        path=Path(os.environ['OPPC_FONTS'])/name if 'OPPC_FONTS' in os.environ else name
        if isinstance(path,Path) and not path.exists():path=path.with_name('DejaVuSans-Bold.ttf')
        d.text((x*factor,y*factor),t,font=ImageFont.truetype(str(path),size*factor),fill=color,anchor='lm')
    def dot(cx,cy,r,c):
        d.ellipse(tuple(int(k*factor) for k in (cx-r,cy-r,cx+r,cy+r)),fill=c)
    x,y=(60,66) if boot else (48,37)
    for start,color in [(218,teal),(38,white)]:
        d.arc([(x-20)*factor,(y-20)*factor,(x+20)*factor,(y+20)*factor],start-64,start+102,fill=color,width=8*factor)
    dot(x,y,5,orange)
    label(x+34,y-1,'OPPC OS',23,white,True)
    label(x+176,y,'DEV 5',14,teal,True)
    if boot:
        for i in range(3):
            d.ellipse(((420-40*i)*factor,(325-26*i)*factor,(798+40*i)*factor,(610+26*i)*factor),outline='#253e59',width=3)
        dot(483,327,4,teal);dot(575,274,6,orange)
    else:
        label(502,37,'PC    /    Debian '+version,16,'#a8c2df',False)
        for i in range(3):dot(690+19*i,37,4,teal if i==0 else '#48657e')
    b=io.BytesIO()
    im.resize((w,h),Image.Resampling.LANCZOS).save(b,'PNG')
    return b.getvalue()
