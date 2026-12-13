"""Character rig v2 — layered flat 2D rig with blink, lip-sync mouth shapes,
expressions, poses, walk cycle, easing and 2.5D parallax helpers.
Permanent studio engine for all future animated explainer videos.
Drawn at 2x supersample, downscaled for clean edges.
"""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SS = 2  # supersample

# ---------- easing (motion-design principles) ----------
def clamp01(x): return max(0.0, min(1.0, x))
def ease_out(t): t = clamp01(t); return 1 - (1 - t) ** 3
def ease_in(t): t = clamp01(t); return t ** 3
def ease_inout(t): t = clamp01(t); return 4*t**3 if t < .5 else 1 - (-2*t + 2)**3 / 2
def ease_out_back(t, s=1.70158): t = clamp01(t); return 1 + (s + 1) * (t - 1)**3 + s * (t - 1)**2
def ease_out_elastic(t):
    t = clamp01(t)
    return 1 if t == 1 else (2 ** (-10*t)) * math.sin((t*10 - .75) * (2*math.pi/3)) + 1
def anticipation(t, amt=0.12):
    """Pull back slightly before the main move. t in 0..1 over whole action."""
    if t < 0.25: return -amt * math.sin(t / 0.25 * math.pi / 2)
    return -amt + (1 + amt) * ease_out((t - 0.25) / 0.75)
def blink_amount(t, period=3.4, seed=0):
    """0 = eyes open, 1 = closed. Natural blink every ~period seconds."""
    ph = (t + seed * 1.7) % period
    if ph < 0.07: return ph / 0.07
    if ph < 0.16: return 1 - (ph - 0.07) / 0.09
    return 0.0

# ---------- mouth shapes (Rhubarb A-H, X) ----------
# A closed, B slight open teeth, C open, D wide open, E rounded, F puckered, G teeth bite, H tongue, X rest
MOUTH = {
    'A': (0.34, 0.03), 'B': (0.40, 0.10), 'C': (0.42, 0.20), 'D': (0.46, 0.34),
    'E': (0.30, 0.22), 'F': (0.18, 0.16), 'G': (0.44, 0.08), 'H': (0.40, 0.24),
    'X': (0.34, 0.02),
}
def draw_mouth(d, cx, cy, s, shape='X', expr='neutral', dark=(90, 40, 40)):
    w, h = MOUTH.get(shape, MOUTH['X'])
    w *= s; h *= s
    if expr == 'sad': cy += s * 0.04
    if h < s * 0.05:
        bend = s * (0.05 if expr == 'happy' else -0.05 if expr in ('sad', 'angry') else 0.0)
        y0, y1 = cy-h-bend, cy+h+bend+(s*0.08 if bend >= 0 else 0)
        if y1 <= y0: y1 = y0 + s*0.06
        d.arc([cx-w/2, y0, cx+w/2, y1],
              0 if bend >= 0 else 180, 180 if bend >= 0 else 360, fill=dark, width=max(2, int(s*0.035)))
    else:
        d.ellipse([cx-w/2, cy-h/2, cx+w/2, cy+h/2], fill=dark)
        if shape in ('B', 'G', 'H'):
            d.rectangle([cx-w/2+2, cy-h/2+1, cx+w/2-2, cy-h/2+h*0.38], fill=(245, 245, 240))
        if shape == 'H':
            d.ellipse([cx-w*0.28, cy, cx+w*0.28, cy+h*0.48], fill=(205, 110, 110))

def draw_eyes(d, cx, cy, s, expr='neutral', blink=0.0, col=(30, 26, 34), glow=None):
    dx = s * 0.34; ew, eh = s * 0.17, s * 0.24
    eh *= (1 - 0.92 * blink)
    for sx in (-1, 1):
        ex = cx + sx * dx
        if glow:
            d.ellipse([ex-ew*1.5, cy-eh*1.5, ex+ew*1.5, cy+eh*1.5], fill=glow)
        if eh < s * 0.03:
            d.line([ex-ew/2, cy, ex+ew/2, cy], fill=col, width=max(2, int(s*0.04)))
        else:
            d.ellipse([ex-ew/2, cy-eh/2, ex+ew/2, cy+eh/2], fill=col)
            d.ellipse([ex-ew*0.12, cy-eh*0.32, ex+ew*0.22, cy-eh*0.02], fill=(255, 255, 255))
    # brows
    bw, by = s * 0.30, cy - s * 0.34
    tilt = {'angry': 0.16, 'sad': -0.14, 'surprised': 0.0}.get(expr, 0.02)
    lift = s * (0.10 if expr == 'surprised' else 0.0)
    for sx in (-1, 1):
        ex = cx + sx * dx
        d.line([ex-bw/2, by-lift+sx*tilt*s*0.4, ex+bw/2, by-lift-sx*tilt*s*0.4],
               fill=col, width=max(2, int(s*0.055)))

# ---------- character ----------
CHARACTERS = {
    # name: skin, hair, outfit, accent, cape, mask
    'doom':    dict(skin=(176, 182, 190), hair=None, outfit=(24, 92, 52), accent=(196, 160, 60), cape=(18, 74, 42), mask=True),
    'victor':  dict(skin=(242, 199, 168), hair=(52, 40, 34), outfit=(58, 66, 84), accent=(150, 160, 180), cape=None, mask=False),
    'hero':    dict(skin=(238, 190, 160), hair=(30, 28, 36), outfit=(168, 42, 44), accent=(232, 190, 80), cape=(140, 32, 36), mask=False),
    'woman':   dict(skin=(246, 205, 178), hair=(70, 44, 30), outfit=(44, 84, 140), accent=(220, 220, 230), cape=None, mask=False),
    'oldman':  dict(skin=(236, 196, 168), hair=(215, 215, 215), outfit=(84, 72, 60), accent=(180, 170, 150), cape=None, mask=False),
    'child':   dict(skin=(244, 202, 172), hair=(44, 34, 28), outfit=(196, 120, 44), accent=(240, 220, 180), cape=None, mask=False),
    'villain': dict(skin=(214, 196, 220), hair=None, outfit=(52, 40, 78), accent=(150, 90, 200), cape=(40, 30, 62), mask=False),
}

def character(name='victor', expr='neutral', pose='stand', mouth='X', t=0.0,
              scale=1.0, walk_phase=None, seed=0):
    """Return RGBA sprite. Poses: stand, point, arms_up, crossed, think, kneel, fly.
    walk_phase 0..1 loops legs/arms. t drives blink + breathing + cape wave."""
    c = CHARACTERS.get(name, CHARACTERS['victor'])
    H = int(560 * scale); W = int(420 * scale)
    im = Image.new('RGBA', (W*SS, H*SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    def X(v): return v * SS
    cx = W / 2
    breathe = math.sin(t * 1.6 + seed) * 3 * scale
    head_r = 86 * scale
    head_cy = 118 * scale + breathe * 0.4
    shoulder_y = head_cy + head_r * 0.92
    hip_y = 372 * scale + breathe
    ground = 540 * scale
    # cape (behind, waving)
    if c['cape']:
        wave = math.sin(t * 2.2 + seed) * 14 * scale
        pts = [(cx-88*scale, shoulder_y), (cx+88*scale, shoulder_y),
               (cx+118*scale+wave, ground-30*scale), (cx+40*scale, ground-6*scale),
               (cx-40*scale, ground-6*scale), (cx-118*scale-wave, ground-30*scale)]
        d.polygon([(X(x), X(y)) for x, y in pts], fill=c['cape'] + (255,))
    # legs
    leg_col = tuple(max(0, v-28) for v in c['outfit'])
    if pose == 'kneel':
        d.rounded_rectangle([X(cx-78*scale), X(hip_y+40*scale), X(cx-6*scale), X(ground-8*scale)], X(26*scale), fill=leg_col+(255,))
        d.rounded_rectangle([X(cx+10*scale), X(hip_y), X(cx+72*scale), X(ground-70*scale)], X(26*scale), fill=leg_col+(255,))
        d.rounded_rectangle([X(cx+10*scale), X(ground-86*scale), X(cx+80*scale), X(ground-20*scale)], X(22*scale), fill=leg_col+(255,))
    elif pose == 'fly':
        for sx, off in ((-1, 0), (1, 26*scale)):
            d.rounded_rectangle([X(cx+sx*52*scale-26*scale), X(hip_y), X(cx+sx*52*scale+26*scale), X(ground-40*scale-off)], X(24*scale), fill=leg_col+(255,))
    else:
        swing = math.sin(walk_phase * 2 * math.pi) * 34 * scale if walk_phase is not None else 0
        lift = abs(math.cos(walk_phase * 2 * math.pi)) * 12 * scale if walk_phase is not None else 0
        for sx, sw, lf in ((-1, swing, lift), (1, -swing, 0 if walk_phase is None else abs(math.sin(walk_phase*2*math.pi))*12*scale)):
            fx = cx + sx * 44 * scale + sw
            d.line([X(cx+sx*36*scale), X(hip_y), X(fx), X(ground-16*scale-lf)], fill=leg_col+(255,), width=int(X(46*scale)))
            d.ellipse([X(fx-30*scale), X(ground-26*scale-lf), X(fx+34*scale), X(ground-2*scale-lf)], fill=(36, 32, 38, 255))
    # torso
    d.rounded_rectangle([X(cx-92*scale), X(shoulder_y-14*scale), X(cx+92*scale), X(hip_y+34*scale)],
                        X(44*scale), fill=c['outfit']+(255,))
    d.rectangle([X(cx-92*scale), X(hip_y+6*scale), X(cx+92*scale), X(hip_y+34*scale)], fill=c['accent']+(255,))
    d.ellipse([X(cx-20*scale), X(shoulder_y+34*scale), X(cx+20*scale), X(shoulder_y+74*scale)], fill=c['accent']+(255,))
    # arms
    arm = c['outfit']; hand = c['skin']
    def draw_arm(sx, ang_deg, bend=0.35):
        sh = (cx + sx*84*scale, shoulder_y + 26*scale)
        a = math.radians(ang_deg)
        el = (sh[0] + math.sin(a)*104*scale, sh[1] + math.cos(a)*104*scale)
        a2 = a + sx * bend
        ha = (el[0] + math.sin(a2)*92*scale, el[1] + math.cos(a2)*92*scale)
        d.line([X(sh[0]), X(sh[1]), X(el[0]), X(el[1])], fill=arm+(255,), width=int(X(42*scale)))
        d.line([X(el[0]), X(el[1]), X(ha[0]), X(ha[1])], fill=arm+(255,), width=int(X(36*scale)))
        d.ellipse([X(ha[0]-22*scale), X(ha[1]-22*scale), X(ha[0]+22*scale), X(ha[1]+22*scale)], fill=hand+(255,))
        return ha
    sway = math.sin(t*1.6+seed)*4
    if pose == 'point':   draw_arm(-1, -14+sway); draw_arm(1, 96, bend=0.05)
    elif pose == 'arms_up': draw_arm(-1, -158); draw_arm(1, 158)
    elif pose == 'crossed':
        dark_arm = tuple(max(0, v-34) for v in arm)
        for sx in (-1, 1):
            d.line([X(cx+sx*84*scale), X(shoulder_y+30*scale), X(cx-sx*56*scale), X(shoulder_y+122*scale)],
                   fill=dark_arm+(255,), width=int(X(42*scale)))
            hx, hy = cx-sx*56*scale, shoulder_y+122*scale
            d.ellipse([X(hx-20*scale), X(hy-20*scale), X(hx+20*scale), X(hy+20*scale)], fill=hand+(255,))
    elif pose == 'think':
        draw_arm(-1, -16+sway)
        ha = draw_arm(1, 52, bend=1.9)
    elif pose == 'fly':   draw_arm(-1, -120); draw_arm(1, 120)
    elif walk_phase is not None:
        sw = math.sin(walk_phase*2*math.pi)*26
        draw_arm(-1, -16-sw); draw_arm(1, 16+sw)
    else:                 draw_arm(-1, -15+sway); draw_arm(1, 15-sway)
    # head
    d.ellipse([X(cx-head_r), X(head_cy-head_r), X(cx+head_r), X(head_cy+head_r)], fill=c['skin']+(255,))
    if c['mask']:
        # metal mask: rivets, brow plate, mouth grill
        d.arc([X(cx-head_r), X(head_cy-head_r), X(cx+head_r), X(head_cy+head_r)], 0, 360,
              fill=(120, 128, 138, 255), width=int(X(5*scale)))
        d.rounded_rectangle([X(cx-head_r*0.78), X(head_cy-head_r*0.52), X(cx+head_r*0.78), X(head_cy-head_r*0.18)],
                            X(16*scale), fill=(150, 158, 168, 255))
        for i in range(-2, 3):
            d.ellipse([X(cx+i*30*scale-5*scale), X(head_cy-head_r*0.88), X(cx+i*30*scale+5*scale), X(head_cy-head_r*0.88+10*scale)],
                      fill=(110, 118, 128, 255))
        # hood
        d.arc([X(cx-head_r*1.14), X(head_cy-head_r*1.22), X(cx+head_r*1.14), X(head_cy+head_r*1.05)],
              180, 360, fill=c['cape']+(255,) if c['cape'] else (40, 40, 40, 255), width=int(X(30*scale)))
        draw_eyes(d, cx*SS, (head_cy-6*scale)*SS, head_r*SS*0.92, expr, blink_amount(t, seed=seed),
                  col=(20, 30, 24), glow=(120, 230, 170, 70))
        # grill mouth moves with lip-sync openness
        _, mh = MOUTH.get(mouth, MOUTH['X'])
        gy = head_cy + head_r*0.52
        for i in range(5):
            gx = cx + (i-2)*17*scale
            d.line([X(gx), X(gy-10*scale-mh*40*scale), X(gx), X(gy+10*scale+mh*40*scale)],
                   fill=(70, 76, 84, 255), width=int(X(6*scale)))
    else:
        if c['hair']:
            d.pieslice([X(cx-head_r*1.02), X(head_cy-head_r*1.12), X(cx+head_r*1.02), X(head_cy+head_r*0.55)],
                       180, 360, fill=c['hair']+(255,))
        draw_eyes(d, cx*SS, (head_cy+2*scale)*SS, head_r*SS*0.92, expr, blink_amount(t, seed=seed))
        draw_mouth(d, cx*SS, (head_cy+head_r*0.48)*SS, head_r*SS*0.95, mouth, expr)
        # cheeks
        for sx in (-1, 1):
            d.ellipse([X(cx+sx*head_r*0.66-11*scale), X(head_cy+head_r*0.30), X(cx+sx*head_r*0.66+11*scale), X(head_cy+head_r*0.30+18*scale)],
                      fill=(238, 172, 156, 255))
    return im.resize((W, H), Image.LANCZOS)

# ---------- 2.5D parallax ----------
def parallax_compose(layers, cam_x=0.0, cam_y=0.0, zoom=1.0, size=(1920, 1080)):
    """layers: [(image, depth)] depth 0=far .. 1=near. Camera moves shift near layers more."""
    W, H = size
    out = Image.new('RGB', size, (16, 20, 32))
    for img, depth in layers:
        scale = zoom * (1.06 + depth * 0.10)
        nw, nh = int(W*scale), int(H*scale)
        lay = img.resize((nw, nh), Image.LANCZOS)
        ox = int((W-nw)/2 - cam_x * (0.15 + depth*0.85) * W)
        oy = int((H-nh)/2 - cam_y * (0.15 + depth*0.85) * H)
        if lay.mode == 'RGBA': out.paste(lay, (ox, oy), lay)
        else: out.paste(lay, (ox, oy))
    return out

def gradient_bg(size, top, bottom):
    W, H = size
    im = Image.new('RGB', (1, H))
    for y in range(H):
        f = y / max(1, H-1)
        im.putpixel((0, y), tuple(int(top[i] + (bottom[i]-top[i])*f) for i in range(3)))
    return im.resize(size)

def silhouette_layer(size, base_y, color, seed=1, jag=90, alpha=255):
    W, H = size; rnd = random.Random(seed)
    im = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(0, H)]; x = 0
    while x < W:
        w = rnd.randint(60, 170); h = base_y - rnd.randint(0, jag)
        pts += [(x, h), (x+w, h)]; x += w
    pts += [(W, H)]
    d.polygon(pts, fill=color + (alpha,))
    # lit windows
    for _ in range(140):
        wx, wy = rnd.randint(0, W), rnd.randint(int(base_y), H-10)
        if rnd.random() < 0.7:
            d.rectangle([wx, wy, wx+5, wy+7], fill=(255, 196, 96, 160))
    return im

def glow_orb(size, cx, cy, r, color=(110, 230, 170), t=0.0):
    im = Image.new('RGBA', size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pulse = 1 + 0.08 * math.sin(t * 3)
    for i in range(6, 0, -1):
        rr = r * pulse * i / 3
        d.ellipse([cx-rr, cy-rr, cx+rr, cy+rr], fill=color + (int(26 * (7-i)),))
    d.ellipse([cx-r*0.42, cy-r*0.42, cx+r*0.42, cy+r*0.42], fill=(240, 255, 248, 255))
    return im.filter(ImageFilter.GaussianBlur(2))
