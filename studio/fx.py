"""Effects module — deterministic particle FX for flat-2D explainer.
All functions draw on RGBA overlay, seeded by time so renders are reproducible.
Particle counts capped for CPU. Energy = additive-style bright alpha."""
import math, random
from PIL import Image, ImageDraw, ImageFilter

MAX_PARTICLES=420
def _overlay(size): return Image.new('RGBA',size,(0,0,0,0))
def _rng(seed,t): return random.Random(int(seed*1000)+int(t*24))

def embers(size,t,count=90,color=(255,170,70),rise=90,seed=1):
    im=_overlay(size); d=ImageDraw.Draw(im); W,H=size; r=_rng(seed,0)
    for i in range(min(count,MAX_PARTICLES)):
        x0,y0=r.random()*W,r.random()*H; sp=rise*(0.5+r.random()); ph=r.random()*6.28; sz=1.5+r.random()*3.5
        y=(y0-t*sp)%H; x=x0+math.sin(t*1.7+ph)*16
        a=int(90+120*abs(math.sin(t*3+ph)))
        d.ellipse([x-sz,y-sz,x+sz,y+sz],fill=color+(a,))
    return im.filter(ImageFilter.GaussianBlur(1))
def fire(size,cx,cy,t,scale=1.0,seed=2):
    im=_overlay(size); d=ImageDraw.Draw(im); r=_rng(seed,0)
    for i in range(46):
        ph=r.random()*6.28; hgt=(70+r.random()*130)*scale
        flick=1+0.22*math.sin(t*11+ph)
        x=cx+math.sin(ph)*52*scale+math.sin(t*5+ph)*7*scale
        w=(26-abs(math.sin(ph))*12)*scale; col=[(255,110,40),(255,160,50),(255,205,90)][i%3]
        d.polygon([(x-w,cy),(x,cy-hgt*flick),(x+w,cy)],fill=col+(150,))
    return im.filter(ImageFilter.GaussianBlur(3))
def rain(size,t,count=220,seed=3,alpha=110):
    im=_overlay(size); d=ImageDraw.Draw(im); W,H=size; r=_rng(seed,0)
    for i in range(min(count,MAX_PARTICLES)):
        x0,y0=r.random()*W,r.random()*H; sp=520+r.random()*260; ln=18+r.random()*22
        y=(y0+t*sp)%(H+40)-20; x=x0+y*0.08
        d.line([x,y,x-4,y+ln],fill=(180,205,235,alpha),width=2)
    return im
def snow(size,t,count=130,seed=4):
    im=_overlay(size); d=ImageDraw.Draw(im); W,H=size; r=_rng(seed,0)
    for i in range(min(count,MAX_PARTICLES)):
        x0,y0=r.random()*W,r.random()*H; sp=34+r.random()*52; ph=r.random()*6.28; sz=1.6+r.random()*3.4
        y=(y0+t*sp)%H; x=x0+math.sin(t*0.9+ph)*24
        d.ellipse([x-sz,y-sz,x+sz,y+sz],fill=(245,248,255,190))
    return im
def smoke(size,cx,cy,t,scale=1.0,seed=5,color=(120,118,130)):
    im=_overlay(size); d=ImageDraw.Draw(im); r=_rng(seed,0)
    for i in range(26):
        ph=r.random(); life=(t*0.14+ph)%1
        x=cx+math.sin(ph*40+t)*30*scale*life; y=cy-life*190*scale
        rad=(18+life*66)*scale; a=int(88*(1-life))
        d.ellipse([x-rad,y-rad*0.72,x+rad,y+rad*0.72],fill=color+(a,))
    return im.filter(ImageFilter.GaussianBlur(8))
def sparks(size,cx,cy,t0,t,count=42,color=(255,214,110),seed=6):
    """Burst starting t0, life ~0.45s."""
    age=t-t0
    if age<0 or age>0.6: return _overlay(size)
    im=_overlay(size); d=ImageDraw.Draw(im); r=_rng(seed,t0)
    for i in range(count):
        a=r.random()*6.283; sp=240+r.random()*520
        x=cx+math.cos(a)*sp*age; y=cy+math.sin(a)*sp*age+320*age*age
        a8=int(255*(1-age/0.6)); ln=8+sp*0.02
        d.line([x,y,x-math.cos(a)*ln,y-math.sin(a)*ln],fill=color+(a8,),width=3)
    if age<0.05: d.ellipse([cx-46,cy-46,cx+46,cy+46],fill=(255,255,240,190))
    return im
def shockwave(size,cx,cy,t0,t,color=(255,230,170),max_r=340):
    age=t-t0
    if age<0 or age>0.45: return _overlay(size)
    f=age/0.45; r=30+(max_r-30)*(1-(1-f)**3); a=int(210*(1-f))
    im=_overlay(size); d=ImageDraw.Draw(im)
    d.ellipse([cx-r,cy-r*0.62,cx+r,cy+r*0.62],outline=color+(a,),width=max(2,int(12*(1-f)+2)))
    return im.filter(ImageFilter.GaussianBlur(2))
def speed_lines(size,cx,cy,t,count=42,color=(255,255,255),seed=7):
    im=_overlay(size); d=ImageDraw.Draw(im); r=_rng(seed,int(t*8))
    for i in range(count):
        a=r.random()*6.283; r0=150+r.random()*260; ln=60+r.random()*150
        d.line([cx+math.cos(a)*r0,cy+math.sin(a)*r0*0.72,cx+math.cos(a)*(r0+ln),cy+math.sin(a)*(r0+ln)*0.72],
               fill=color+(120,),width=3)
    return im
def aura(size,cx,cy,t,scale=1.0,color=(250,202,64),seed=8):
    im=_overlay(size); d=ImageDraw.Draw(im); r=_rng(seed,0)
    pulse=1+0.07*math.sin(t*5)
    for i in range(5,0,-1):
        rr=(120+i*34)*scale*pulse
        d.ellipse([cx-rr,cy-rr*1.25,cx+rr,cy+rr*1.25],fill=color+(int(15*(6-i)),))
    for i in range(60):
        ph=r.random()*6.28; life=(t*0.5+r.random())%1
        x=cx+math.sin(ph)*(70+life*46)*scale; y=cy+170*scale-life*380*scale
        sz=2+life*4; d.ellipse([x-sz,y-sz,x+sz,y+sz],fill=color+(int(190*(1-life)),))
    return im.filter(ImageFilter.GaussianBlur(4))
def impact_flash(size,t0,t):
    age=t-t0
    if 0<=age<0.045:
        return Image.new('RGBA',size,(255,255,255,150))
    return _overlay(size)
FX={'embers':embers,'rain':rain,'snow':snow}
