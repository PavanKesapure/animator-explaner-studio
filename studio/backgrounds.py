"""Layered backgrounds — 5-plane stack, atmospheric perspective, value
separation, foreground framing, mood palettes + color-script helper.
scene(name,size,t) -> RGB image ready to paste characters on."""
import math, random
from PIL import Image, ImageDraw, ImageFilter
try:
    from rig import gradient_bg, silhouette_layer, bez, shade, lighten
except ImportError:
    from studio.rig import gradient_bg, silhouette_layer, bez, shade, lighten

MOODS={
 'golden':dict(sky=((43,58,140),(255,138,91)),rim=(255,233,168),shadow=(59,58,122),accent=(255,200,61),far=(88,72,110),mid=(52,44,78),ground=(38,32,58)),
 'night': dict(sky=((11,14,42),(26,42,58)),rim=(47,224,200),shadow=(20,16,43),accent=(255,209,102),far=(30,38,66),mid=(20,26,48),ground=(14,18,34)),
 'hell':  dict(sky=((26,5,5),(92,20,16)),rim=(255,107,74),shadow=(42,10,26),accent=(255,179,71),far=(74,26,26),mid=(48,16,20),ground=(30,10,14)),
 'space': dict(sky=((5,5,16),(36,30,78)),rim=(191,227,255),shadow=(11,14,42),accent=(122,92,255),far=(34,30,72),mid=(24,22,54),ground=(16,14,40)),
 'void':  dict(sky=((0,0,0),(18,8,31)),rim=(139,92,246),shadow=(8,4,16),accent=(150,92,246),far=(24,16,40),mid=(16,10,30),ground=(10,6,20)),
 'snow':  dict(sky=((168,184,200),(232,238,242)),rim=(255,255,255),shadow=(107,122,138),accent=(255,138,91),far=(150,168,188),mid=(122,142,164),ground=(206,216,226)),
 'lab':   dict(sky=((10,22,32),(18,48,58)),rim=(47,224,200),shadow=(6,18,26),accent=(255,92,92),far=(22,44,56),mid=(16,34,44),ground=(12,26,34)),
 'village':dict(sky=((126,200,227),(255,243,214)),rim=(255,209,102),shadow=(90,122,90),accent=(255,138,91),far=(120,168,140),mid=(88,138,96),ground=(72,116,72)),
 'sunset_city':dict(sky=((24,26,62),(214,92,54)),rim=(255,214,140),shadow=(40,34,72),accent=(255,196,96),far=(86,58,86),mid=(48,40,72),ground=(30,26,50)),
 'throne':dict(sky=((20,18,44),(64,44,36)),rim=(255,214,140),shadow=(28,22,48),accent=(205,168,64),far=(54,44,66),mid=(40,34,54),ground=(30,26,44)),
}
TEMPLATE_MOOD={'city_sunset':'sunset_city','city_night':'night','throne':'throne','lab':'lab',
 'prison':'night','village':'village','space':'space','hell_void':'hell','beach':'golden',
 'battlefield':'hell','interior_room':'village','castle':'throne'}
def color_script(chapters):
    """chapters: list of mood names -> palette dicts with saturation/temp arc."""
    out=[]
    for i,m in enumerate(chapters):
        p=dict(MOODS.get(m,MOODS['golden'])); p['mood']=m
        p['saturation']=round(0.55+0.45*math.sin(math.pi*(i+0.5)/max(1,len(chapters))),2)
        out.append(p)
    return out
def _haze(img,color,alpha):
    ov=Image.new('RGBA',img.size,color+(alpha,)); img.alpha_composite(ov); return img
def _stars(d,W,H,n,seed,ymax=0.7):
    r=random.Random(seed)
    for _ in range(n):
        x,y=r.randint(0,W),r.randint(0,int(H*ymax)); s=r.choice([2,2,3])
        d.ellipse([x,y,x+s,y+s],fill=(240,244,255,r.randint(90,220)))
def _ground(d,W,H,color,y0=0.82):
    d.rectangle([0,H*y0,W,H],fill=color+(255,))
    d.rectangle([0,H*y0,W,H*y0+6],fill=lighten(color,1.35)+(120,))
def _foreground(d,W,H,color,seed=1):
    """Dark framing shapes at edges, never blocking centre action."""
    r=random.Random(seed)
    for sx in (0,1):
        x0=0 if sx==0 else W
        pts=[(x0,H),(x0,H*0.42)]
        for i in range(5):
            pts.append((x0+(1 if sx==0 else -1)*(14+r.randint(0,44)),H*(0.42+i*0.13)))
        pts.append((x0,H))
        d.polygon(pts,fill=color+(205,))
    d.rectangle([0,0,W,14],fill=color+(120,))
def scene(name='city_sunset',size=(1920,1080),t=0.0,mood=None,seed=7):
    W,H=size; m=MOODS.get(mood or TEMPLATE_MOOD.get(name,'golden'),MOODS['golden'])
    img=gradient_bg(size,m['sky'][0],m['sky'][1]).convert('RGBA'); d=ImageDraw.Draw(img,'RGBA')
    r=random.Random(seed)
    # sky elements
    if name in ('space','hell_void','city_night','castle','throne'):
        _stars(d,W,H,180,seed)
    if name in ('city_sunset','beach','village','battlefield'):
        sx,sy, sr = W*0.72,H*0.30,86
        for i in range(5,0,-1):
            rr=sr*i/2.2; d.ellipse([sx-rr,sy-rr,sx+rr,sy+rr],fill=m['accent']+(int(11*(6-i)),))
        d.ellipse([sx-sr*0.55,sy-sr*0.55,sx+sr*0.55,sy+sr*0.55],fill=(255,238,200,255))
    if name=='space':
        # planet with rim
        px,py,pr=W*0.78,H*0.34,150
        d.ellipse([px-pr,py-pr,px+pr,py+pr],fill=(58,66,128,255))
        d.arc([px-pr,py-pr,px+pr,py+pr],-70,80,fill=m['rim']+(255,),width=7)
        d.ellipse([px-pr*1.5,py+pr*0.18,px+pr*1.5,py+pr*0.52],outline=m['accent']+(150,),width=10)
    # far + mid planes (atmospheric: far hazier/lighter)
    far=silhouette_layer(size,int(H*0.62),m['far'],seed=seed,jag=int(H*0.20),windows=name.startswith('city'))
    far=_haze(far,m['sky'][1],52); img.alpha_composite(far)
    mid=silhouette_layer(size,int(H*0.74),m['mid'],seed=seed+3,jag=int(H*0.13),windows=name.startswith('city'))
    mid=_haze(mid,m['sky'][1],22); img.alpha_composite(mid)
    d=ImageDraw.Draw(img,'RGBA')
    # template props
    if name=='throne':
        for fx in (0.10,0.24,0.76,0.90):  # pillars
            x=W*fx; d.rectangle([x-34,H*0.14,x+34,H*0.84],fill=shade(m['mid'],1.15)+(255,))
            d.rectangle([x-46,H*0.11,x+46,H*0.17],fill=m['accent']+(255,))
            d.rectangle([x-46,H*0.80,x+46,H*0.86],fill=m['accent']+(200,))
        for fx in (0.38,0.62):  # banners
            x=W*fx; d.polygon([(x-52,H*0.10),(x+52,H*0.10),(x+52,H*0.44),(x,H*0.52),(x-52,H*0.44)],fill=(120,32,40,255))
            d.ellipse([x-22,H*0.20,x+22,H*0.20+44],outline=m['accent']+(255,),width=6)
        # window light shaft
        d.polygon([(W*0.46,0),(W*0.56,0),(W*0.72,H*0.86),(W*0.40,H*0.86)],fill=(255,230,170,42))
        # throne silhouette centre-back
        cx=W/2; d.rounded_rectangle([cx-95,H*0.40,cx+95,H*0.84],26,fill=shade(m['mid'],0.8)+(255,))
        d.polygon([(cx-95,H*0.42),(cx-60,H*0.30),(cx-24,H*0.42),(cx,H*0.28),(cx+24,H*0.42),(cx+60,H*0.30),(cx+95,H*0.42)],fill=m['accent']+(255,))
    elif name=='lab':
        for i in range(4):  # monitors
            x=W*(0.08+i*0.24); y=H*0.24+(i%2)*70
            d.rounded_rectangle([x,y,x+W*0.20,y+H*0.24],14,fill=(10,30,38,255),outline=m['rim']+(255,),width=5)
            for j in range(4):
                yy=y+30+j*34; d.line([x+20,yy,x+20+W*0.05+((j*53+i*31)%90),yy],fill=m['rim']+(170,),width=6)
        d.rectangle([0,H*0.70,W,H*0.74],fill=shade(m['mid'],1.2)+(255,))  # bench
        for i in range(6):
            x=W*(0.06+i*0.16); d.rounded_rectangle([x,H*0.60,x+54,H*0.70],8,fill=m['accent']+(190,))
    elif name=='prison':
        # barred window + light stripes
        d.rounded_rectangle([W*0.40,H*0.10,W*0.62,H*0.46],18,fill=(190,205,225,255))
        for i in range(6):
            x=W*0.40+i*(W*0.22/5); d.rectangle([x-9,H*0.10,x+9,H*0.46],fill=(24,28,40,255))
        for i in range(5):
            x=W*0.34+i*W*0.075
            d.polygon([(x,H*0.46),(x+34,H*0.46),(x+150,H*0.88),(x+90,H*0.88)],fill=(200,215,235,40))
        d.rectangle([W*0.06,H*0.72,W*0.34,H*0.80],fill=shade(m['mid'],1.15)+(255,))  # bunk
    elif name=='village':
        for i in range(5):
            x=W*(0.04+i*0.20); y=H*0.58; w,h=250,190
            d.rectangle([x,y,x+w,y+h],fill=(232,214,190,255))
            d.polygon([(x-24,y),(x+w/2,y-104),(x+w+24,y)],fill=(150,74,52,255))
            d.rectangle([x+w*0.38,y+h*0.42,x+w*0.62,y+h],fill=(96,64,44,255))
            d.rectangle([x+26,y+42,x+78,y+94],fill=(255,214,130,255))
        for i in range(7):  # trees
            x=W*(0.02+i*0.15); d.rectangle([x,H*0.62,x+20,H*0.84],fill=(84,58,40,255))
            d.ellipse([x-40,H*0.46,x+60,H*0.66],fill=(62,128,74,255))
    elif name=='castle':
        cx=W/2
        d.rectangle([cx-330,H*0.38,cx+330,H*0.84],fill=shade(m['mid'],1.12)+(255,))
        for fx in (-330,-120,120,330):
            x=cx+fx; d.rectangle([x-62,H*0.24,x+62,H*0.84],fill=shade(m['mid'],1.22)+(255,))
            d.polygon([(x-76,H*0.24),(x,H*0.10),(x+76,H*0.24)],fill=(96,40,54,255))
            d.rectangle([x-18,H*0.36,x+18,H*0.50],fill=(255,214,130,255))
        d.rounded_rectangle([cx-72,H*0.60,cx+72,H*0.84],60,fill=(24,20,36,255))
        d.polygon([(cx,H*0.10),(cx+86,H*0.14),(cx,H*0.19)],fill=m['accent']+(255,))
    elif name=='beach':
        d.rectangle([0,H*0.58,W,H*0.82],fill=(52,140,178,255))  # sea
        for i in range(26):
            y=H*0.60+r.random()*H*0.19; x=r.random()*W
            d.line([x,y,x+60+r.random()*90,y],fill=(220,244,252,150),width=4)
        for fx in (0.07,0.90):  # palms
            x=W*fx; pts=bez((x,H*0.86),(x+30,H*0.62),(x+70,H*0.44),(x+110,H*0.34),12)
            d.line(pts,fill=(96,70,48,255),width=22)
            for a in range(6):
                ang=-2.7+a*0.55
                d.line(bez((x+110,H*0.34),(x+110+math.cos(ang)*130,H*0.34+math.sin(ang)*70-40),
                           (x+110+math.cos(ang)*210,H*0.34+math.sin(ang)*90+30),(x+110+math.cos(ang)*250,H*0.34+math.sin(ang)*90+90),10),
                       fill=(52,140,84,255),width=13)
    elif name=='hell_void':
        for i in range(9):  # floating rocks
            x=r.random()*W; y=H*(0.18+r.random()*0.5); s=34+r.random()*80
            d.polygon([(x-s,y),(x-s*0.3,y-s*0.55),(x+s*0.6,y-s*0.3),(x+s,y+s*0.2),(x,y+s*0.62)],fill=shade(m['mid'],1.25)+(255,))
            d.line([(x-s*0.3,y-s*0.55),(x+s*0.6,y-s*0.3)],fill=m['rim']+(190,),width=4)
        d.ellipse([W*0.40,H*0.86,W*0.62,H*0.99],fill=(255,110,40,150))  # lava pool glow
    elif name=='battlefield':
        for i in range(6):  # broken spears/banners
            x=W*(0.06+i*0.17); d.line([x,H*0.86,x+40,H*0.52],fill=(70,52,40,255),width=10)
            d.polygon([(x+40,H*0.52),(x+118,H*0.56),(x+44,H*0.64)],fill=(140,36,40,230))
        for i in range(8):
            x=r.random()*W; y=H*(0.80+r.random()*0.08); s=26+r.random()*54
            d.polygon([(x-s,y),(x,y-s*0.6),(x+s,y)],fill=shade(m['ground'],1.3)+(255,))
    elif name=='interior_room':
        d.rectangle([W*0.08,H*0.12,W*0.40,H*0.58],fill=(214,232,244,255))  # window
        d.rectangle([W*0.08,H*0.12,W*0.40,H*0.58],outline=(120,92,70,255),width=14)
        d.line([W*0.24,H*0.12,W*0.24,H*0.58],fill=(120,92,70,255),width=10)
        d.polygon([(W*0.10,H*0.58),(W*0.38,H*0.58),(W*0.58,H*0.88),(W*0.24,H*0.88)],fill=(255,236,190,46))
        d.rounded_rectangle([W*0.62,H*0.56,W*0.94,H*0.82],24,fill=(122,84,96,255))  # sofa
        d.rounded_rectangle([W*0.62,H*0.44,W*0.94,H*0.62],24,fill=(142,100,112,255))
        # lamp pool
        lx,ly=W*0.88,H*0.34
        d.polygon([(lx-52,ly),(lx+52,ly),(lx+30,ly-74),(lx-30,ly-74)],fill=(255,214,130,255))
        d.line([lx,ly,lx,H*0.82],fill=(80,66,54,255),width=10)
    elif name.startswith('city'):
        for i in range(7):  # streetlight pools
            x=W*(0.06+i*0.145)
            d.line([x,H*0.84,x,H*0.58],fill=(26,28,42,255),width=9)
            d.ellipse([x-13,H*0.55,x+13,H*0.55+26],fill=m['accent']+(255,))
            d.ellipse([x-84,H*0.80,x+84,H*0.90],fill=m['accent']+(38,))
    _ground(d,W,H,m['ground'],0.84 if name!='beach' else 0.82)
    if name=='beach':
        d.rectangle([0,H*0.82,W,H],fill=(238,214,164,255))
    _foreground(d,W,H,shade(m['ground'],0.55),seed)
    # vignette: dark edges, clear centre
    mask=Image.new('L',size,0); md=ImageDraw.Draw(mask)
    md.ellipse([-W*0.18,-H*0.28,W*1.18,H*1.28],fill=255)
    mask=mask.filter(ImageFilter.GaussianBlur(90))
    dark=Image.new('RGBA',size,(0,0,0,255))
    dark.putalpha(mask.point(lambda a:int(96*(255-a)/255)))
    img.alpha_composite(dark)
    return img.convert('RGB')
TEMPLATES=list(TEMPLATE_MOOD.keys())
