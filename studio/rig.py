"""Character rig v3 — studio flat-2D rig.
Backward-compatible character() API with new design: ~5-head proportions,
shape-language per character, bezier bodies, jointed tapered limbs (elbow+knee),
fingered hands, 7 hair styles, cel shading + rim light + contact shadow,
expressions, lip-sync mouths + jaw, walk/gesture acting, easing table,
beat scheduler, 2.5D parallax helpers. Pure Pillow, drawn 2x supersampled.
"""
import math, random
from PIL import Image, ImageDraw, ImageFilter

SS = 2

# ---------- easing ----------
def clamp01(x): return max(0.0, min(1.0, x))
def cubic_bezier(x1,y1,x2,y2):
    def f(t):
        t=clamp01(t)
        if t in (0.0,1.0): return t
        lo,hi=0.0,1.0
        for _ in range(24):
            u=(lo+hi)/2; v=1-u
            x=3*v*v*u*x1+3*v*u*u*x2+u**3
            if x<t: lo=u
            else: hi=u
        u=(lo+hi)/2; v=1-u
        return 3*v*v*u*y1+3*v*u*u*y2+u**3
    return f
EASE = {
 'out_back': cubic_bezier(.34,1.56,.64,1), 'inout_cubic': cubic_bezier(.65,0,.35,1),
 'out_expo': cubic_bezier(.16,1,.3,1), 'in_cubic': cubic_bezier(.32,0,.67,0),
 'anticipation_curve': cubic_bezier(.36,0,.66,-.56), 'inout_back': cubic_bezier(.68,-.6,.32,1.6),
}
def ease_out(t): return 1-(1-clamp01(t))**3
def ease_in(t): return clamp01(t)**3
def ease_inout(t): return EASE['inout_cubic'](t)
def ease_out_back(t,s=1.70158): return EASE['out_back'](t)
def ease_out_elastic(t):
    t=clamp01(t); return 1 if t==1 else (2**(-10*t))*math.sin((t*10-.75)*(2*math.pi/3))+1
def anticipation(t,amt=0.12):
    t=clamp01(t)
    if t<0.25: return -amt*math.sin(t/0.25*math.pi/2)
    return -amt+(1+amt)*ease_out((t-0.25)/0.75)
def overshoot(t,amt=0.10):
    """0->1 with amt overshoot then settle (prop pops, gestures)."""
    return 1+ (EASE['out_back'](t)-1)*(amt/0.10)*0.10/0.10 if False else EASE['out_back'](t)
def spring_lag(t,freq=2.2,lag=0.12,damping=0.7):
    """Follow-through value: delayed damped sine for cape/hair/coat."""
    return math.sin((t-lag)*freq)*damping + 0.3*math.sin((t-lag*2)*freq*1.7)*(1-damping)
def blink_amount(t,period=3.4,seed=0):
    ph=(t+seed*1.7)%period
    if ph<0.07: return ph/0.07
    if ph<0.16: return 1-(ph-0.07)/0.09
    return 0.0

# ---------- beat layer ----------
BEAT_TYPES=['gesture','prop','camera','effect','reaction','label']
def beat_schedule(duration,start=0.0,interval=2.75):
    """Sub-beats every ~2.5-3s so visual change matches pro retention pacing.
    Returns [{'t':sec,'type':...,'index':n}] rotating types, never repeating."""
    out=[]; t=start; i=0
    while t < start+duration:
        out.append({'t':round(t,3),'type':BEAT_TYPES[i%len(BEAT_TYPES)],'index':i})
        t+=interval; i+=1
    return out
def beat_at(beats,t):
    cur=None
    for b in beats:
        if b['t']<=t: cur=b
        else: break
    return cur

# ---------- mouth / lip-sync ----------
MOUTH={'A':(0.34,0.03),'B':(0.40,0.10),'C':(0.42,0.20),'D':(0.46,0.34),
       'E':(0.30,0.22),'F':(0.18,0.16),'G':(0.44,0.08),'H':(0.40,0.24),'X':(0.34,0.02)}
JAW_DROP={'A':0.0,'B':0.15,'C':0.45,'D':1.0,'E':0.55,'F':0.3,'G':0.1,'H':0.6,'X':0.0}
def cue_at(cues,t,fps=24,lead_frames=2):
    """Rhubarb cue lookup with mouth leading sound by lead_frames.
    cues: [{'start':s,'end':s,'value':'D'}] (Rhubarb JSON mouthCues)."""
    tt=t+lead_frames/fps
    for c in cues:
        if c.get('start',0)<=tt<c.get('end',0): return c.get('value','X')
    return 'X'
def draw_mouth(d,cx,cy,s,shape='X',expr='neutral',dark=(96,42,44)):
    w,h=MOUTH.get(shape,MOUTH['X']); w*=s; h*=s
    if expr in ('sad','evil'): cy+=s*0.03
    smile={'happy':1,'evil':0.55,'determined':-0.25,'angry':-0.7,'sad':-1,'surprised':0}.get(expr,0.15)
    if h<s*0.05:
        bend=s*0.055*smile
        pts=[]
        for i in range(13):
            f=i/12; pts.append((cx-w/2+w*f, cy+bend*(1-(2*f-1)**2)*(1 if smile>=0 else -1)*-1 + (bend if smile<0 else 0)))
        # simpler: arc via polyline, smile curves down at ends
        pts=[(cx-w/2+w*(i/12), cy - bend*(1-(2*(i/12)-1)**2)) for i in range(13)]
        if expr=='evil': pts=[(x, y+ (s*0.05 if x>cx else 0)) for x,y in pts]  # smirk
        d.line(pts,fill=dark,width=max(2,int(s*0.038)),joint='curve')
    else:
        d.ellipse([cx-w/2,cy-h/2,cx+w/2,cy+h/2],fill=dark)
        if shape in ('B','G','H','D'):
            d.chord([cx-w/2+2,cy-h/2+1,cx+w/2-2,cy+h*0.25],180,360,fill=(248,248,242))
        if shape in ('H','D'):
            d.ellipse([cx-w*0.27,cy+h*0.05,cx+w*0.27,cy+h*0.46],fill=(208,112,112))

EXPR={
 'neutral':dict(brow=0.02,lift=0,lid=0.08), 'happy':dict(brow=0.05,lift=0.06,lid=0.22),
 'angry':dict(brow=0.34,lift=-0.05,lid=0.30), 'sad':dict(brow=-0.30,lift=0.03,lid=0.28),
 'surprised':dict(brow=0.0,lift=0.16,lid=0.0), 'evil':dict(brow=0.42,lift=-0.02,lid=0.42),
 'determined':dict(brow=0.22,lift=-0.03,lid=0.20), 'curious':dict(brow=-0.10,lift=0.10,lid=0.05),
 'tired':dict(brow=0.0,lift=-0.04,lid=0.55), 'scared':dict(brow=-0.22,lift=0.14,lid=0.0),
}
def draw_eyes(d,cx,cy,s,expr='neutral',blink=0.0,iris=(52,40,34),glow=None,mask=False):
    e=EXPR.get(expr,EXPR['neutral'])
    dx=s*0.36; ew,eh=s*0.30,s*0.34
    open_amt=max(0.04,(1-e['lid'])*(1-0.94*blink)); eh*=open_amt
    for sx in (-1,1):
        ex=cx+sx*dx
        if glow: d.ellipse([ex-ew*0.95,cy-eh*1.15,ex+ew*0.95,cy+eh*1.15],fill=glow)
        if mask:
            d.ellipse([ex-ew/2,cy-eh/2,ex+ew/2,cy+eh/2],fill=(18,26,22))
            d.ellipse([ex-ew*0.30,cy-eh*0.30,ex+ew*0.30,cy+eh*0.30],fill=(150,240,190))
        else:
            # almond sclera
            pts=[]
            for i in range(17):
                a=math.pi*i/16; pts.append((ex-ew/2+ew*i/16, cy-math.sin(a)*eh/2))
            for i in range(16,-1,-1):
                a=math.pi*i/16; pts.append((ex-ew/2+ew*i/16, cy+math.sin(a)*eh*0.36))
            d.polygon(pts,fill=(252,250,246))
            ir=eh*0.62
            d.ellipse([ex-ir/2,cy-ir/2,ex+ir/2,cy+ir/2],fill=iris)
            d.ellipse([ex-ir*0.22,cy-ir*0.22,ex+ir*0.22,cy+ir*0.22],fill=(18,16,20))
            d.ellipse([ex-ir*0.05,cy-ir*0.34,ex+ir*0.24,cy-ir*0.05],fill=(255,255,255))
            # upper lid line
            lid=[(ex-ew/2+ew*i/12, cy-math.sin(math.pi*i/12)*eh/2) for i in range(13)]
            d.line(lid,fill=(40,32,30),width=max(2,int(s*0.028)))
    # thick tapered brows
    bw=s*0.34; by=cy-s*0.34-e['lift']*s
    for sx in (-1,1):
        ex=cx+sx*dx; tilt=e['brow']*s*0.55
        inner=(ex-sx*bw/2, by+tilt); outer=(ex+sx*bw/2, by-tilt*0.35)
        th=s*0.075
        d.polygon([inner,(outer[0],outer[1]-th*0.4),(outer[0],outer[1]+th*0.6),(inner[0],inner[1]+th)],
                  fill=(38,30,28))

# ---------- geometry helpers ----------
def bez(p0,p1,p2,p3,n=16):
    pts=[]
    for i in range(n+1):
        t=i/n; v=1-t
        pts.append((v**3*p0[0]+3*v*v*t*p1[0]+3*v*t*t*p2[0]+t**3*p3[0],
                    v**3*p0[1]+3*v*v*t*p1[1]+3*v*t*t*p2[1]+t**3*p3[1]))
    return pts
def capsule(d,p1,p2,w1,w2,fill):
    """Tapered limb segment between joints."""
    dx,dy=p2[0]-p1[0],p2[1]-p1[1]; L=max(1,math.hypot(dx,dy)); nx,ny=-dy/L,dx/L
    pts=[(p1[0]+nx*w1/2,p1[1]+ny*w1/2),(p2[0]+nx*w2/2,p2[1]+ny*w2/2),
         (p2[0]-nx*w2/2,p2[1]-ny*w2/2),(p1[0]-nx*w1/2,p1[1]-ny*w1/2)]
    d.polygon(pts,fill=fill)
    d.ellipse([p1[0]-w1/2,p1[1]-w1/2,p1[0]+w1/2,p1[1]+w1/2],fill=fill)
    d.ellipse([p2[0]-w2/2,p2[1]-w2/2,p2[0]+w2/2,p2[1]+w2/2],fill=fill)
def shade(col,f=0.74,cool=14):
    return (max(0,int(col[0]*f)),max(0,int(col[1]*f)),min(255,int(col[2]*f)+cool))
def lighten(col,f=1.22):
    return tuple(min(255,int(v*f)) for v in col)
def ik2(root,target,l1,l2,bend=1):
    """2-bone IK: returns elbow/knee joint."""
    dx,dy=target[0]-root[0],target[1]-root[1]; dist=max(1,min(math.hypot(dx,dy),l1+l2-1))
    a=(l1*l1-l2*l2+dist*dist)/(2*dist); h=math.sqrt(max(0,l1*l1-a*a))
    ux,uy=dx/math.hypot(dx,dy),dy/math.hypot(dx,dy)
    return (root[0]+a*ux-bend*h*uy, root[1]+a*uy+bend*h*ux)

CHARACTERS={
 'doom':   dict(skin=(176,182,190),hair=None,hair_style='hood',outfit=(26,96,54),accent=(205,168,64),cape=(18,74,42),mask=True,heads=5.5,shoulder=205,iris=(40,90,60),emblem='diamond',armor=True),
 'victor': dict(skin=(242,199,168),hair=(52,40,34),hair_style='side',outfit=(58,66,88),accent=(150,162,185),cape=None,mask=False,heads=5.0,shoulder=185,iris=(70,48,34),emblem='none'),
 'hero':   dict(skin=(238,190,160),hair=(28,26,36),hair_style='spiky',outfit=(172,40,44),accent=(238,196,84),cape=(138,30,36),mask=False,heads=5.5,shoulder=218,iris=(52,44,40),emblem='star'),
 'woman':  dict(skin=(246,205,178),hair=(72,44,30),hair_style='long',outfit=(44,86,146),accent=(226,228,238),cape=None,mask=False,heads=5.0,shoulder=168,iris=(62,42,32),emblem='circle'),
 'oldman': dict(skin=(236,196,168),hair=(216,216,216),hair_style='bald_beard',outfit=(88,74,60),accent=(186,174,152),cape=None,mask=False,heads=4.8,shoulder=178,iris=(80,70,60),emblem='none'),
 'child':  dict(skin=(244,202,172),hair=(44,34,28),hair_style='spiky',outfit=(202,124,44),accent=(244,224,184),cape=None,mask=False,heads=3.0,shoulder=150,iris=(60,42,32),emblem='circle'),
 'villain':dict(skin=(216,198,224),hair=(30,22,44),hair_style='mane',outfit=(54,40,82),accent=(168,96,222),cape=(38,28,60),mask=False,heads=5.5,shoulder=166,iris=(120,40,60),emblem='triangle',armor=True,sharp=True),
 'sentry': dict(skin=(240,196,166),hair=(222,178,84),hair_style='side',outfit=(36,72,158),accent=(250,202,64),cape=(250,202,64),mask=False,heads=5.5,shoulder=220,iris=(44,84,150),emblem='sun'),
 'void':   dict(skin=(26,20,38),hair=None,hair_style='none',outfit=(16,12,28),accent=(150,92,246),cape=(10,8,20),mask=False,heads=5.5,shoulder=190,iris=(255,255,255),emblem='void',glow_eyes=True,sharp=True),
}

def _hand(d,pos,s,skin,pose='relaxed',sx=1):
    x,y=pos; r=21*s
    if pose=='fist':
        d.rounded_rectangle([x-r,y-r*0.85,x+r,y+r*0.9],r*0.55,fill=skin)
        for i in range(3):
            fx=x-r*0.55+i*r*0.55
            d.arc([fx-r*0.28,y-r*0.85,fx+r*0.28,y-r*0.1],180,360,fill=shade(skin,0.8),width=max(2,int(3*s)))
        d.ellipse([min(x+sx*r*0.35,x+sx*r*1.05),y-r*0.2,max(x+sx*r*0.35,x+sx*r*1.05),y+r*0.55],fill=skin)  # thumb
    elif pose=='point':
        d.ellipse([x-r*0.9,y-r*0.8,x+r*0.9,y+r*0.9],fill=skin)
        d.rounded_rectangle([min(x+sx*r*0.4,x+sx*r*2.5),y-r*0.42,max(x+sx*r*0.4,x+sx*r*2.5),y+r*0.05],r*0.24,fill=skin)  # index
        for i in range(2):
            d.arc([x-r*0.5+i*r*0.55,y-r*0.75,x+r*0.05+i*r*0.55,y],180,360,fill=shade(skin,0.8),width=max(2,int(3*s)))
    elif pose=='open':
        d.ellipse([x-r*0.85,y-r*0.6,x+r*0.85,y+r*1.0],fill=skin)
        for i,ang in enumerate((-0.7,-0.25,0.2,0.65)):
            fx=x+math.sin(ang)*r*1.15; fy=y-r*1.45+abs(ang)*r*0.35
            capsule(d,(x+math.sin(ang)*r*0.6,y-r*0.4),(fx,fy),r*0.42,r*0.34,skin)
        capsule(d,(x-sx*r*0.7,y+r*0.1),(x-sx*r*1.45,y-r*0.45),r*0.45,r*0.36,skin)
    else:  # relaxed mitten+thumb+finger separations
        d.ellipse([x-r*0.85,y-r,x+r*0.85,y+r*1.05],fill=skin)
        d.ellipse([min(x-sx*r*1.25,x-sx*r*0.35),y-r*0.35,max(x-sx*r*1.25,x-sx*r*0.35),y+r*0.6],fill=skin)
        for i in range(2):
            fx=x-r*0.3+i*r*0.55
            d.line([fx,y+r*0.35,fx,y+r*0.95],fill=shade(skin,0.78),width=max(2,int(3*s)))

def character(name='victor',expr='neutral',pose='stand',mouth='X',t=0.0,scale=1.0,
              walk_phase=None,seed=0,squash=0.0,head_tilt=0.0,rim=(255,214,140),
              hair_style=None,hand_pose=None,shadow=True):
    """RGBA sprite 480x640*scale. Poses: stand,point,arms_up,crossed,think,kneel,
    fly,shrug,wave,run. squash -0.15..0.15 (volume-preserved), head_tilt degrees."""
    if scale!=1.0:
        base=character(name,expr,pose,mouth,t,1.0,walk_phase,seed,squash,head_tilt,rim,hair_style,hand_pose,shadow)
        return base.resize((int(480*scale),int(640*scale)),Image.LANCZOS)
    c=dict(CHARACTERS.get(name,CHARACTERS['victor']))
    if hair_style: c['hair_style']=hair_style
    W,H=int(480*scale),int(640*scale)
    im=Image.new('RGBA',(W*SS,H*SS),(0,0,0,0)); d=ImageDraw.Draw(im,'RGBA')
    s=scale*SS; cx=W*SS/2
    total=600*scale if name!='child' else 440*scale
    head_h=total/c['heads']; head_w=head_h*(0.84 if c.get('sharp') else 0.94)
    ground=(622 if name!='child' else 600)*SS
    breathe=math.sin(t*1.6+seed)*2.4*SS
    # walk body bob: down/up poses
    bob=0.0; hip_tilt=0.0
    if walk_phase is not None:
        bob=-abs(math.sin(walk_phase*2*math.pi))*9*SS + math.sin(walk_phase*4*math.pi)*3*SS
        hip_tilt=math.sin(walk_phase*2*math.pi)*4
    top=ground-total*SS+bob+breathe*0.3
    head_cy=top+head_h*SS/2
    jaw=JAW_DROP.get(mouth,0)*head_h*0.055*SS
    neck_y=top+head_h*SS*0.94+jaw*0.4
    shoulder_y=neck_y+16*SS
    hip_y=ground-(total*0.40)*SS+bob
    sh_w=c['shoulder']*SS*(0.82 if name=='child' else 1)
    waist_w=sh_w*0.68
    # contact shadow
    if shadow and pose!='fly':
        d.ellipse([cx-105*SS,ground-13*SS,cx+105*SS,ground+9*SS],fill=(10,10,24,86))
    # cape with follow-through + scalloped hem + inner tone
    if c.get('cape'):
        lag=spring_lag(t,2.0,0.13)*13*SS
        sway=math.sin(t*2.1+seed)*8*SS
        cape_col=c['cape']+(255,)
        pts=bez((cx-sh_w*0.52,shoulder_y),(cx-sh_w*0.78,hip_y),(cx-sh_w*0.72+lag,ground-70*SS),(cx-sh_w*0.55+lag,ground-26*SS),14)
        for i in range(5):  # scallops
            x0=cx-sh_w*0.55+lag+i*(sh_w*1.1/5); x1=x0+sh_w*1.1/5
            pts+=bez((x0,ground-26*SS),(x0+sh_w*0.11,ground-2*SS),(x1-sh_w*0.11,ground-2*SS),(x1,ground-26*SS),6)[1:]
        pts+=bez((cx+sh_w*0.55+lag,ground-26*SS),(cx+sh_w*0.72+lag,ground-70*SS),(cx+sh_w*0.78,hip_y),(cx+sh_w*0.52,shoulder_y),14)[1:]
        d.polygon(pts,fill=cape_col)
        inner=[(x+(cx-x)*0.16,y-8*SS) for x,y in pts]
        d.polygon(inner,fill=shade(c['cape'],0.8)+(255,))
        d.line(pts[:15],fill=lighten(c['cape'],1.25)+(160,),width=max(2,int(3*SS)))
    # legs (far darker)
    leg_col=shade(c['outfit'],0.72); shoe=(34,30,38,255)
    def leg(sx,foot,knee_bend=0.5,far=False):
        hip=(cx+sx*sh_w*0.24,hip_y)
        dist=math.hypot(foot[0]-hip[0],foot[1]-hip[1]); l1=l2=dist*0.508
        knee=ik2(hip,foot,l1,l2,bend=1)
        col=shade(leg_col,0.82) if far else leg_col
        capsule(d,hip,knee,44*SS,34*SS,col+(255,))
        capsule(d,knee,foot,34*SS,26*SS,col+(255,))
        # shoe
        fx,fy=foot
        d.polygon([(fx-17*SS,fy),(fx+30*SS,fy),(fx+34*SS,fy+11*SS),(fx-18*SS,fy+11*SS)],fill=shoe)
        d.line([(fx-17*SS,fy+11*SS),(fx+34*SS,fy+11*SS)],fill=c['accent']+(255,),width=max(2,int(4*SS)))
    if pose=='kneel':
        leg(-1,(cx-58*SS,ground-12*SS),far=True); leg(1,(cx+66*SS,ground-14*SS))
    elif pose=='fly':
        leg(-1,(cx-46*SS,ground-58*SS),far=True); leg(1,(cx+52*SS,ground-86*SS))
    elif walk_phase is not None or pose=='run':
        ph=walk_phase if walk_phase is not None else (t*1.6)%1
        stride=(64 if pose=='run' else 52)*SS
        for sx,off,far in ((-1,0,True),(1,0.5,False)):
            p=(ph+off)%1; sw=math.sin(p*2*math.pi)*stride
            lift=max(0,math.sin(p*2*math.pi+0.6))*(26 if pose=='run' else 17)*SS
            leg(sx,(cx+sx*34*SS+sw,ground-13*SS-lift),far=far)
    else:
        leg(-1,(cx-46*SS,ground-13*SS),far=True); leg(1,(cx+48*SS,ground-13*SS))
    # torso tapered bezier + cel shadow + folds
    torso=[]
    torso+=bez((cx-sh_w/2,shoulder_y),(cx-sh_w/2,hip_y-70*SS),(cx-waist_w/2,hip_y-36*SS),(cx-waist_w/2,hip_y+16*SS),12)
    torso+=bez((cx-waist_w/2,hip_y+16*SS),(cx,hip_y+30*SS),(cx,hip_y+30*SS),(cx+waist_w/2,hip_y+16*SS),8)[1:]
    torso+=bez((cx+waist_w/2,hip_y+16*SS),(cx+waist_w/2,hip_y-36*SS),(cx+sh_w/2,hip_y-70*SS),(cx+sh_w/2,shoulder_y),12)[1:]
    torso+=bez((cx+sh_w/2,shoulder_y),(cx+sh_w*0.25,shoulder_y-20*SS),(cx-sh_w*0.25,shoulder_y-20*SS),(cx-sh_w/2,shoulder_y),8)[1:]
    d.polygon(torso,fill=c['outfit']+(255,))
    shadow_pts=[(cx+sh_w*0.08,shoulder_y-8*SS),(cx+sh_w/2,shoulder_y),(cx+waist_w/2,hip_y+16*SS),(cx+waist_w*0.10,hip_y+22*SS)]
    d.polygon(shadow_pts,fill=shade(c['outfit'],0.80)+(54,))
    for fx in (-0.22,0.18):  # cloth folds
        d.line(bez((cx+fx*sh_w,shoulder_y+46*SS),(cx+fx*sh_w*0.8,hip_y-60*SS),(cx+fx*waist_w,hip_y-20*SS),(cx+fx*waist_w,hip_y+8*SS),10),
               fill=shade(c['outfit'],0.8)+(130,),width=max(2,int(4*SS)))
    # collar + belt + emblem + armor
    d.polygon([(cx-42*SS,shoulder_y-16*SS),(cx+42*SS,shoulder_y-16*SS),(cx+26*SS,shoulder_y+16*SS),(cx,shoulder_y+30*SS),(cx-26*SS,shoulder_y+16*SS)],
              fill=shade(c['outfit'],0.82)+(255,))
    d.polygon([(cx-waist_w*0.50,hip_y-22*SS),(cx+waist_w*0.50,hip_y-22*SS),(cx+waist_w*0.44,hip_y+2*SS),(cx-waist_w*0.44,hip_y+2*SS)],fill=c['accent']+(255,))
    d.rounded_rectangle([cx-16*SS,hip_y-17*SS,cx+16*SS,hip_y-1*SS],5*SS,fill=shade(c['accent'],0.75)+(255,))
    ey=shoulder_y+62*SS
    if c['emblem']=='star':
        pts=[]
        for i in range(10):
            a=-math.pi/2+i*math.pi/5; r=(30 if i%2==0 else 13)*SS
            pts.append((cx+math.cos(a)*r,ey+math.sin(a)*r))
        d.polygon(pts,fill=c['accent']+(255,))
    elif c['emblem']=='sun':
        d.ellipse([cx-24*SS,ey-24*SS,cx+24*SS,ey+24*SS],fill=c['accent']+(255,))
        for i in range(8):
            a=i*math.pi/4
            d.line([(cx+math.cos(a)*30*SS,ey+math.sin(a)*30*SS),(cx+math.cos(a)*44*SS,ey+math.sin(a)*44*SS)],fill=c['accent']+(255,),width=max(2,int(7*SS)))
    elif c['emblem']=='diamond':
        d.polygon([(cx,ey-32*SS),(cx+24*SS,ey),(cx,ey+32*SS),(cx-24*SS,ey)],fill=c['accent']+(255,))
    elif c['emblem']=='triangle':
        d.polygon([(cx,ey-30*SS),(cx+28*SS,ey+24*SS),(cx-28*SS,ey+24*SS)],fill=c['accent']+(255,))
    elif c['emblem']=='circle':
        d.ellipse([cx-22*SS,ey-22*SS,cx+22*SS,ey+22*SS],outline=c['accent']+(255,),width=max(2,int(7*SS)))
    elif c['emblem']=='void':
        for i in range(3):
            d.arc([cx-(16+i*11)*SS,ey-(16+i*11)*SS,cx+(16+i*11)*SS,ey+(16+i*11)*SS],i*70,i*70+240,fill=c['accent']+(220,),width=max(2,int(5*SS)))
    if c.get('armor'):
        for sx in (-1,1):
            d.arc([cx+sx*sh_w*0.30-34*SS,shoulder_y+6*SS,cx+sx*sh_w*0.30+34*SS,shoulder_y+74*SS],
                  200 if sx<0 else 250,340 if sx<0 else 30,fill=lighten(c['outfit'],1.3)+(200,),width=max(2,int(6*SS)))
            d.line([(cx+sx*sh_w*0.42,shoulder_y+96*SS),(cx+sx*waist_w*0.42,hip_y-8*SS)],fill=shade(c['outfit'],0.66)+(180,),width=max(2,int(5*SS)))
    # rim light torso right edge
    d.line(bez((cx+sh_w/2,shoulder_y+4*SS),(cx+sh_w/2,hip_y-70*SS),(cx+waist_w/2,hip_y-30*SS),(cx+waist_w/2,hip_y+10*SS),12),
           fill=rim+(150,),width=max(2,int(4*SS)))
    # arms via IK targets
    sway=math.sin(t*1.6+seed)*5*SS
    targets={}
    hp=hand_pose
    if pose=='point': targets={-1:(cx-sh_w*0.72,hip_y-6*SS+sway),1:(cx+sh_w*0.94,shoulder_y+30*SS)}; hp=hp or 'point'
    elif pose=='arms_up': targets={-1:(cx-sh_w*0.78,shoulder_y-118*SS),1:(cx+sh_w*0.78,shoulder_y-118*SS)}; hp=hp or 'open'
    elif pose=='shrug': targets={-1:(cx-sh_w*0.82,shoulder_y+66*SS),1:(cx+sh_w*0.82,shoulder_y+66*SS)}; hp=hp or 'open'
    elif pose=='wave': targets={-1:(cx-sh_w*0.70,hip_y+sway),1:(cx+sh_w*0.72,shoulder_y-104*SS+math.sin(t*7)*10*SS)}; hp=hp or 'open'
    elif pose=='think': targets={-1:(cx-sh_w*0.72,hip_y+sway),1:(cx+34*SS,head_cy+head_h*SS*0.42)}; hp=hp or 'fist'
    elif pose=='fly': targets={-1:(cx-sh_w*0.95,shoulder_y-44*SS),1:(cx+sh_w*0.95,shoulder_y-44*SS)}; hp=hp or 'fist'
    elif walk_phase is not None or pose=='run':
        ph=walk_phase if walk_phase is not None else (t*1.6)%1
        sw=math.sin(ph*2*math.pi)*(54 if pose=='run' else 38)*SS
        targets={-1:(cx-sh_w*0.68-sw,hip_y-16*SS),1:(cx+sh_w*0.68+sw,hip_y-16*SS)}; hp=hp or 'fist'
    elif pose=='crossed': targets={-1:(cx+52*SS,shoulder_y+92*SS),1:(cx-52*SS,shoulder_y+112*SS)}; hp=hp or 'relaxed'
    else: targets={-1:(cx-sh_w*0.70,hip_y+4*SS+sway),1:(cx+sh_w*0.70,hip_y+4*SS-sway)}; hp=hp or 'relaxed'
    for sx in (-1,1):
        sh=(cx+sx*sh_w*0.46,shoulder_y+22*SS)
        tgt=targets[sx]; _d=math.hypot(tgt[0]-sh[0],tgt[1]-sh[1]); l1=l2=max(_d*0.54,60*SS)
        el=ik2(sh,tgt,l1,l2,bend=(-sx if pose!='think' or sx<0 else 1))
        col=c['outfit'] if sx>0 else shade(c['outfit'],0.84)
        capsule(d,sh,el,46*SS,36*SS,col+(255,))
        capsule(d,el,tgt,36*SS,28*SS,col+(255,))
        # cuff
        capsule(d,(tgt[0]-(tgt[0]-el[0])*0.14,tgt[1]-(tgt[1]-el[1])*0.14),tgt,32*SS,30*SS,c['accent']+(255,))
        _hand(d,tgt,SS,c['skin']+(255,),pose=(hp if sx>0 else ('fist' if hp=='point' else hp)),sx=sx)
    # neck + head (tilt via offset)
    tilt=head_tilt + (8 if pose=='shrug' else 0) + (6 if expr=='curious' else 0)
    hx=cx+math.sin(math.radians(tilt))*head_h*SS*0.22
    d.rounded_rectangle([cx-19*SS,neck_y-26*SS,cx+19*SS,shoulder_y+8*SS],10*SS,fill=shade(c['skin'],0.88)+(255,))
    # back hair (long/mane) behind head
    hs=c['hair_style']
    if hs=='long' and c['hair']:
        lag=spring_lag(t,2.4,0.1)*7*SS
        for sx in (-1,1):
            pts=bez((hx+sx*head_w*SS*0.30,top+6*SS),(hx+sx*head_w*SS*0.62,head_cy),(hx+sx*head_w*SS*0.60+lag,shoulder_y+66*SS),(hx+sx*head_w*SS*0.40+lag,shoulder_y+96*SS),12)
            pts+=bez((hx+sx*head_w*SS*0.40+lag,shoulder_y+96*SS),(hx+sx*head_w*SS*0.30,shoulder_y+40*SS),(hx+sx*head_w*SS*0.28,head_cy),(hx+sx*head_w*SS*0.30,top+6*SS),10)[1:]
            d.polygon(pts,fill=c['hair']+(255,))
    # head outline: oval + jaw taper
    chin_w=head_w*(0.30 if c.get('sharp') else 0.52)
    head_pts=[]
    head_pts+=bez((hx,top),(hx+head_w*SS*0.52,top),(hx+head_w*SS*0.54,head_cy),(hx+head_w*SS*0.44,head_cy+head_h*SS*0.30),12)
    head_pts+=bez((hx+head_w*SS*0.44,head_cy+head_h*SS*0.30),(hx+chin_w*SS,head_cy+head_h*SS*0.48+jaw),(hx+chin_w*SS*0.5,head_cy+head_h*SS*0.52+jaw),(hx,head_cy+head_h*SS*0.52+jaw),8)[1:]
    head_pts+=bez((hx,head_cy+head_h*SS*0.52+jaw),(hx-chin_w*SS*0.5,head_cy+head_h*SS*0.52+jaw),(hx-chin_w*SS,head_cy+head_h*SS*0.48+jaw),(hx-head_w*SS*0.44,head_cy+head_h*SS*0.30),8)[1:]
    head_pts+=bez((hx-head_w*SS*0.44,head_cy+head_h*SS*0.30),(hx-head_w*SS*0.54,head_cy),(hx-head_w*SS*0.52,top),(hx,top),12)[1:]
    # ears
    for sx in (-1,1):
        ex=hx+sx*head_w*SS*0.50
        d.ellipse([ex-11*SS,head_cy-4*SS,ex+11*SS,head_cy+24*SS],fill=shade(c['skin'],0.92)+(255,))
    d.polygon(head_pts,fill=c['skin']+(255,))
    # cel shadow right side of face + rim arc
    d.polygon([(hx+head_w*SS*0.38,top+16*SS),(hx+head_w*SS*0.50,head_cy-head_h*SS*0.06),(hx+head_w*SS*0.42,head_cy+head_h*SS*0.30),(hx+chin_w*SS*0.7,head_cy+head_h*SS*0.48+jaw),(hx+head_w*SS*0.34,head_cy+head_h*SS*0.30)],fill=shade(c['skin'],0.88)+(52,))
    d.arc([hx-head_w*SS*0.54,top+2*SS,hx+head_w*SS*0.54,head_cy+head_h*SS*0.56],-58,52,fill=rim+(170,),width=max(2,int(4*SS)))
    blink=blink_amount(t,seed=seed)
    if c.get('mask'):
        # metal mask plates over face
        d.polygon(head_pts,outline=(112,120,130,255),width=max(2,int(4*SS)))
        d.rounded_rectangle([hx-head_w*SS*0.46,head_cy-head_h*SS*0.34,hx+head_w*SS*0.46,head_cy-head_h*SS*0.10],14*SS,fill=(154,162,172,255))
        for i in range(-2,3):
            d.ellipse([hx+i*26*SS-5*SS,top+14*SS,hx+i*26*SS+5*SS,top+24*SS],fill=(104,112,122,255))
        d.line([(hx,head_cy-head_h*SS*0.06),(hx-7*SS,head_cy+head_h*SS*0.16),(hx+5*SS,head_cy+head_h*SS*0.18)],fill=(104,112,122,255),width=max(2,int(5*SS)))
        draw_eyes(d,hx,head_cy+2*SS,head_h*SS*0.52,expr,blink,glow=(120,230,170,66),mask=True)
        _,mh=MOUTH.get(mouth,MOUTH['X']); gy=head_cy+head_h*SS*0.36
        d.rounded_rectangle([hx-38*SS,gy-16*SS-mh*22*SS,hx+38*SS,gy+16*SS+mh*22*SS],10*SS,fill=(128,136,146,255))
        for i in range(5):
            gx=hx+(i-2)*15*SS
            d.line([(gx,gy-11*SS-mh*18*SS),(gx,gy+11*SS+mh*18*SS)],fill=(58,64,72,255),width=max(2,int(6*SS)))
        # hood
        d.arc([hx-head_w*SS*0.66,top-head_h*SS*0.10,hx+head_w*SS*0.66,head_cy+head_h*SS*0.62],178,362,
              fill=(c['cape'] or (30,60,40))+(255,),width=int(26*SS))
    else:
        # nose L-curve + cheeks (child/woman)
        d.line(bez((hx+3*SS,head_cy+head_h*SS*0.08),(hx+10*SS,head_cy+head_h*SS*0.18),(hx+9*SS,head_cy+head_h*SS*0.23),(hx-2*SS,head_cy+head_h*SS*0.25),8),
               fill=shade(c['skin'],0.72)+(255,),width=max(2,int(4*SS)))
        if name in ('child','woman'):
            for sx in (-1,1):
                d.ellipse([hx+sx*head_w*SS*0.34-12*SS,head_cy+head_h*SS*0.20,hx+sx*head_w*SS*0.34+12*SS,head_cy+head_h*SS*0.20+16*SS],fill=(240,170,152,150))
        glow=(150,92,246,90) if c.get('glow_eyes') else None
        draw_eyes(d,hx,head_cy+head_h*SS*0.02,head_h*SS*0.52,expr,blink,iris=c['iris'],glow=glow)
        draw_mouth(d,hx,head_cy+head_h*SS*0.34+jaw*0.55,head_h*SS*0.50,mouth,expr,
                   dark=(220,220,235) if name=='void' else (96,42,44))
        # hair front styles
        if c['hair'] and hs!='none':
            hc=c['hair']+(255,); hl=lighten(c['hair'],1.45)+(170,)
            if hs=='spiky':
                for i,fx in enumerate((-0.42,-0.22,0.0,0.22,0.42)):
                    bx=hx+fx*head_w*SS; hgt=(52-abs(fx)*46)*SS
                    d.polygon([(bx-24*SS,top+30*SS),(bx+6*SS,top+30*SS-hgt),(bx+26*SS,top+34*SS)],fill=hc)
                d.chord([hx-head_w*SS*0.54,top-6*SS,hx+head_w*SS*0.54,head_cy+head_h*SS*0.16],180,360,fill=hc)
            elif hs=='side':
                pts=bez((hx-head_w*SS*0.54,head_cy-head_h*SS*0.06),(hx-head_w*SS*0.55,top-head_h*SS*0.10),(hx+head_w*SS*0.30,top-head_h*SS*0.12),(hx+head_w*SS*0.54,head_cy-head_h*SS*0.20),14)
                pts+=bez((hx+head_w*SS*0.54,head_cy-head_h*SS*0.20),(hx+head_w*SS*0.10,head_cy-head_h*SS*0.30),(hx-head_w*SS*0.30,head_cy-head_h*SS*0.22),(hx-head_w*SS*0.54,head_cy-head_h*SS*0.06),10)[1:]
                d.polygon(pts,fill=hc)
                d.line(bez((hx-head_w*SS*0.36,top+12*SS),(hx,top-2*SS),(hx+head_w*SS*0.30,top+8*SS),(hx+head_w*SS*0.44,head_cy-head_h*SS*0.22),10),fill=hl,width=max(2,int(6*SS)))
            elif hs=='long':
                d.chord([hx-head_w*SS*0.56,top-8*SS,hx+head_w*SS*0.56,head_cy+head_h*SS*0.20],180,360,fill=hc)
            elif hs=='bun':
                d.ellipse([hx-24*SS,top-42*SS,hx+24*SS,top+6*SS],fill=hc)
                d.chord([hx-head_w*SS*0.54,top-4*SS,hx+head_w*SS*0.54,head_cy+head_h*SS*0.10],180,360,fill=hc)
            elif hs=='mane':
                for i,fx in enumerate((-0.44,-0.24,0.0,0.24,0.44)):
                    bx=hx+fx*head_w*SS; hgt=(64-abs(fx)*52)*SS
                    d.polygon([(bx-26*SS,top+36*SS),(bx+4*SS,top+36*SS-hgt),(bx+28*SS,top+40*SS)],fill=hc)
                d.chord([hx-head_w*SS*0.54,top-4*SS,hx+head_w*SS*0.54,head_cy-head_h*SS*0.16],180,360,fill=hc)
            elif hs=='bald_beard':
                for sx in (-1,1):
                    d.ellipse([hx+sx*head_w*SS*0.46-13*SS,head_cy-head_h*SS*0.24,hx+sx*head_w*SS*0.46+13*SS,head_cy+head_h*SS*0.12],fill=hc)
                pts=bez((hx-head_w*SS*0.40,head_cy+head_h*SS*0.16),(hx-head_w*SS*0.38,head_cy+head_h*SS*0.62),(hx,head_cy+head_h*SS*0.78),(hx+head_w*SS*0.38,head_cy+head_h*SS*0.62),12)
                pts+=bez((hx+head_w*SS*0.38,head_cy+head_h*SS*0.62),(hx+head_w*SS*0.40,head_cy+head_h*SS*0.16),(hx+head_w*SS*0.18,head_cy+head_h*SS*0.30),(hx,head_cy+head_h*SS*0.30),8)[1:]
                pts+=bez((hx,head_cy+head_h*SS*0.30),(hx-head_w*SS*0.18,head_cy+head_h*SS*0.30),(hx-head_w*SS*0.40,head_cy+head_h*SS*0.16),(hx-head_w*SS*0.40,head_cy+head_h*SS*0.16),4)[1:]
                d.polygon(pts,fill=hc)
                draw_mouth(d,hx,head_cy+head_h*SS*0.34+jaw*0.55,head_h*SS*0.44,mouth,expr)
    out=im.resize((W,H),Image.LANCZOS)
    if squash:
        nw=int(W*(1+squash)); nh=int(H*(1-squash))
        sq=out.resize((nw,nh),Image.LANCZOS)
        canvas=Image.new('RGBA',(W,H),(0,0,0,0))
        canvas.paste(sq,((W-nw)//2,H-nh),sq); out=canvas
    return out

# ---------- 2.5D parallax ----------
def parallax_compose(layers,cam_x=0.0,cam_y=0.0,zoom=1.0,size=(1920,1080)):
    W,H=size; out=Image.new('RGB',size,(16,20,32))
    for img,depth in layers:
        scale=zoom*(1.06+depth*0.10); nw,nh=int(W*scale),int(H*scale)
        lay=img.resize((nw,nh),Image.LANCZOS)
        ox=int((W-nw)/2-cam_x*(0.15+depth*0.85)*W); oy=int((H-nh)/2-cam_y*(0.15+depth*0.85)*H)
        if lay.mode=='RGBA': out.paste(lay,(ox,oy),lay)
        else: out.paste(lay,(ox,oy))
    return out
def gradient_bg(size,top,bottom):
    W,H=size; im=Image.new('RGB',(1,H))
    for y in range(H):
        f=y/max(1,H-1); im.putpixel((0,y),tuple(int(top[i]+(bottom[i]-top[i])*f) for i in range(3)))
    return im.resize(size)
def silhouette_layer(size,base_y,color,seed=1,jag=90,alpha=255,windows=True):
    W,H=size; rnd=random.Random(seed)
    im=Image.new('RGBA',size,(0,0,0,0)); d=ImageDraw.Draw(im)
    pts=[(0,H)]; x=0
    while x<W:
        w=rnd.randint(60,170); h=base_y-rnd.randint(0,jag)
        pts+=[(x,h),(x+w,h)]; x+=w
    pts+=[(W,H)]; d.polygon(pts,fill=color+(alpha,))
    if windows:
        for _ in range(140):
            wx,wy=rnd.randint(0,W),rnd.randint(int(base_y),max(int(base_y)+1,H-10))
            if rnd.random()<0.7: d.rectangle([wx,wy,wx+5,wy+7],fill=(255,196,96,160))
    return im
def glow_orb(size,cx,cy,r,color=(110,230,170),t=0.0):
    im=Image.new('RGBA',size,(0,0,0,0)); d=ImageDraw.Draw(im)
    pulse=1+0.08*math.sin(t*3)
    for i in range(6,0,-1):
        rr=r*pulse*i/3; d.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],fill=color+(int(26*(7-i)),))
    d.ellipse([cx-r*0.42,cy-r*0.42,cx+r*0.42,cy+r*0.42],fill=(240,255,248,255))
    return im.filter(ImageFilter.GaussianBlur(2))
