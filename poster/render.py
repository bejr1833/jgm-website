import random, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='/tmp/claude-0/s/418767463152/scratchpad/fonts/'
W,H=2400,3000
PAPER=(234,231,222); RED=(140,22,18)
random.seed(7); np.random.seed(7)
img=Image.new('RGB',(W,H),PAPER)

# ghost palimpsest text (Psalm 115:1, KJV, public domain)
ghost=("Not unto us, O LORD, not unto us, but unto thy name give glory, for thy mercy, and for thy truth's sake. "
       "Wherefore should the heathen say, Where is now their God? But our God is in the heavens: he hath done whatsoever he hath pleased. ")*8
g=Image.new('L',(W,H),0); gd=ImageDraw.Draw(g)
gf=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',58)
words=ghost.split(); y=140; x0=300
line=''
lines=[]
for w in words:
    t=(line+' '+w).strip()
    if gd.textlength(t,font=gf)>W-x0-120: lines.append(line); line=w
    else: line=t
for ln in lines:
    if y>H-120: break
    gd.text((x0+random.randint(-6,6),y),ln,font=gf,fill=255); y+=92
g=g.filter(ImageFilter.GaussianBlur(2.8))
ghostcol=np.array(img,dtype=float); a=np.array(g,dtype=float)[...,None]/255*0.045
ghostcol=ghostcol*(1-a)+np.array([60,55,50])*a
img=Image.fromarray(ghostcol.astype('uint8'))

d=ImageDraw.Draw(img)
big=ImageFont.truetype(F+'ArchivoExpandedBlack.ttf',100)
mono=ImageFont.truetype(F+'IBMPlexMono-Medium.ttf',54)
tiny=ImageFont.truetype(F+'IBMPlexMono-Regular.ttf',30)
M=150

def fit(word,width):
    s=100
    while True:
        f=ImageFont.truetype(F+'ArchivoExpandedBlack.ttf',s+4)
        b=f.getbbox(word)
        if b[2]-b[0]>width: return ImageFont.truetype(F+'ArchivoExpandedBlack.ttf',s)
        s+=4
def put(word,font,ytop):
    b=font.getbbox(word); w=b[2]-b[0]
    d.text(((W-w)/2-b[0],ytop-b[1]),word,font=font,fill=RED)
    return b[3]-b[1]

# headline: GLORY / TO GOD  ...  ALONE
f1=fit('GLORY',W-2*M); f2=fit('TO GOD',W-2*M); f3=fit('ALONE',W-2*M)
# unify size across top words to the smaller for consistent cap height
fs=min(f1.size,f2.size); f1=f2=ImageFont.truetype(F+'ArchivoExpandedBlack.ttf',fs)
top=190; gap=int(fs*0.06)
h1=put('GLORY',f1,top)
h2=put('TO GOD',f2,top+h1+gap)
f3=ImageFont.truetype(F+'ArchivoExpandedBlack.ttf',int(f3.size))
b3=f3.getbbox('ALONE'); h3=b3[3]-b3[1]
put('ALONE',f3,H-190-h3)

# body block, centered between masses
mono=ImageFont.truetype(F+'IBMPlexMono-Regular.ttf',52)
body=["EVERY OPEN DOOR, EVERY FINISHED","PROJECT AND EVERY BIT OF STRENGTH TO","KEEP GOING CAME FROM HIS HAND, NOT","MINE. BEFORE I CELEBRATE WHAT I'VE","DONE, I'M CHOOSING TO THANK HIM FOR","WHAT HE'S DONE."]
lh=68; bh=lh*len(body)
upper=top+h1+gap+h2; lower=H-190-h3
by=(upper+lower)/2-bh/2
for i,l in enumerate(body):
    w=d.textlength(l,font=mono); d.text(((W-w)/2,by+i*lh),l,font=mono,fill=RED)

# clinical marginalia
def small(t,x,y,anchor='la'): d.text((x,y),t,font=tiny,fill=RED,anchor=anchor)
mid=(upper+lower)/2
small("SOLI DEO GLORIA",M,by-110)
small('PS. 115:1',W-M,by-110,'ra')
small('Nº 01',M,by+bh+80)
small('NOT UNTO US',W-M,by+bh+80,'ra')
for yy in (by-140,by+bh+50):
    d.line([(M,yy),(M+60,yy)],fill=RED,width=3); d.line([(W-M-60,yy),(W-M,yy)],fill=RED,width=3)

# ink texture: slight porosity in red + paper grain
arr=np.array(img,dtype=float)
red=np.all(np.abs(arr-np.array(RED))<40,axis=-1)
speck=(np.random.rand(H,W)<0.018)&red
arr[speck]=arr[speck]*0.55+np.array(PAPER)*0.45
noise=np.random.normal(0,7,(H,W,1))
arr=np.clip(arr+noise,0,255)
img=Image.fromarray(arr.astype('uint8')).filter(ImageFilter.GaussianBlur(0.5))
img.save('/home/user/jgm-website/poster/glory-to-god-alone.png')
img.save('/home/user/jgm-website/poster/glory-to-god-alone.pdf',resolution=300)
print(fs,f3.size,upper,lower,by,bh)
