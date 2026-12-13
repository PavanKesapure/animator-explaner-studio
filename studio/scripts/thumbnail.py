#!/usr/bin/env python3
"""Thumbnail v2 — one lowercase word, face 40-60% frame, stroke+shadow text,
correct curved arrow, darkened/blurred bg, contrast pairs, 3 A/B variants,
mobile 320px QA preview. Usage:
  python3 thumbnail.py --char sentry --word void --bg hell_void --out thumb.jpg
  python3 thumbnail.py --char doom --word villain --variants --out-dir thumbs/
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'studio'))
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
try:
    from rig import character
    import backgrounds
except ImportError:
    from studio.rig import character
    from studio import backgrounds

FONT_CANDIDATES=[
 os.path.join(os.path.dirname(__file__),'..','assets','fonts','Anton-Regular.ttf'),
 os.path.join(os.path.dirname(__file__),'..','..','assets','fonts','Anton-Regular.ttf'),
 os.path.expanduser('~/workspace/tools/video-studio/assets/fonts/Anton-Regular.ttf'),
 'assets/fonts/Anton-Regular.ttf']
def _font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p): return ImageFont.truetype(p,size)
    return ImageFont.load_default()
PAIRS=[((255,255,255),(250,202,64)),((255,214,64),(20,16,40)),((255,255,255),(255,92,92))]
def make(char='sentry',word='void',bg='hell_void',expr='angry',pose='point',variant=0,size=(1280,720)):
    W,H=size
    img=backgrounds.scene(bg,(W,H),t=1.0).filter(ImageFilter.GaussianBlur(3))
    img=ImageEnhance.Brightness(img).enhance(0.72)
    img=ImageEnhance.Color(img).enhance(1.15).convert('RGBA')
    d=ImageDraw.Draw(img,'RGBA')
    # contrast glow behind character side
    left = variant!=1
    gx = W*0.26 if left else W*0.74
    glow=Image.new('RGBA',(W,H),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    for i in range(5,0,-1):
        rr=130+i*62
        gd.ellipse([gx-rr,H*0.46-rr,gx+rr,H*0.46+rr],fill=(255,180,80,int(10*(6-i))))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(46)))
    # character big: face ~50% frame height
    c=character(char,expr=expr,pose=pose,t=0.6,scale=2.55,seed=3,rim=(255,226,160))
    cx = int(-c.width*0.20) if left else int(W-c.width*0.80)
    cy = int(-H*0.02)
    img.paste(c,(cx,cy),c)
    d=ImageDraw.Draw(img,'RGBA')
    # one word, Anton, stroke+shadow, auto-fit
    word=word.lower()
    fs=int(H*0.30)
    while fs>40:
        f=_font(fs)
        if d.textlength(word,font=f) < W*0.46: break
        fs-=8
    f=_font(fs); tw=d.textlength(word,font=f)
    tx = W*0.53 if left else W*0.47-tw
    ty = H*0.34
    text_col,accent = PAIRS[variant%len(PAIRS)]
    d.text((tx+7,ty+9),word,font=f,fill=(0,0,0,220),stroke_width=max(4,fs//22),stroke_fill=(0,0,0,220))
    d.text((tx,ty),word,font=f,fill=text_col,stroke_width=max(3,fs//30),stroke_fill=(18,14,30))
    # accent underline bar
    d.rounded_rectangle([tx+4,ty+fs*1.16,tx+tw*0.92,ty+fs*1.16+16],8,fill=accent+(255,))
    # curved arrow: from word toward character face
    face_x = cx+c.width*(0.62 if left else 0.38); face_y=cy+c.height*0.20
    start_x = tx-26 if left else tx+tw+26; start_y=ty+fs*0.42
    # quadratic curve points
    ctrl_x=(start_x+face_x)/2; ctrl_y=min(start_y,face_y)-H*0.16
    pts=[]
    for i in range(25):
        u=i/24; v=1-u
        pts.append((v*v*start_x+2*v*u*ctrl_x+u*u*face_x, v*v*start_y+2*v*u*ctrl_y+u*u*face_y))
    d.line(pts,fill=accent+(255,),width=15,joint='curve')
    # arrowhead at face end, pointing along last segment
    import math
    (x1,y1),(x2,y2)=pts[-4],pts[-1]
    ang=math.atan2(y2-y1,x2-x1)
    for da in (2.65,-2.65):
        d.line([(x2,y2),(x2+math.cos(ang+da)*52,y2+math.sin(ang+da)*52)],fill=accent+(255,),width=15)
    return img.convert('RGB')
def variants(char,word,bg,out_dir,expr='angry',pose='point'):
    os.makedirs(out_dir,exist_ok=True); paths=[]
    for v in range(3):
        im=make(char,word,bg,expr,pose,variant=v)
        p=os.path.join(out_dir,f'thumbnail_v{v+1}.jpg'); im.save(p,quality=92); paths.append(p)
        im.resize((320,180)).save(os.path.join(out_dir,f'thumbnail_v{v+1}_mobile320.jpg'),quality=90)
    return paths
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--char',default='sentry'); ap.add_argument('--word',default='void')
    ap.add_argument('--bg',default='hell_void'); ap.add_argument('--expr',default='angry'); ap.add_argument('--pose',default='point')
    ap.add_argument('--out',default='thumbnail.jpg'); ap.add_argument('--variants',action='store_true'); ap.add_argument('--out-dir',default='thumbs')
    a=ap.parse_args()
    if a.variants: print('\n'.join(variants(a.char,a.word,a.bg,a.out_dir,a.expr,a.pose)))
    else:
        make(a.char,a.word,a.bg,a.expr,a.pose).save(a.out,quality=92)
        make(a.char,a.word,a.bg,a.expr,a.pose).resize((320,180)).save(a.out.replace('.jpg','_mobile320.jpg'),quality=90)
        print(a.out)
