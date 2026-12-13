#!/usr/bin/env python3
"""10-second demo: rig characters + parallax + easing -> 1080p MP4.
Run from repo root:  python3 examples/example_scene.py
Needs: Pillow, ffmpeg. No voice file required (synth music bed included).
"""
import math, os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from studio.rig import (character, gradient_bg, silhouette_layer,
                        parallax_compose, glow_orb, anticipation,
                        ease_out, ease_inout, clamp01)

SIZE = (1280, 720)
FPS, DUR = 12, 10
FRAMES = '/tmp/explainer_demo_frames'
os.makedirs(FRAMES, exist_ok=True)

sky = gradient_bg(SIZE, (18, 26, 52), (150, 60, 44))
far = silhouette_layer(SIZE, 430, (34, 40, 66), seed=3, jag=150)
near = silhouette_layer(SIZE, 560, (16, 18, 30), seed=7, jag=90)
mouths = ['X', 'B', 'C', 'D', 'C', 'E', 'B', 'A']  # fake lip-sync cycle

for f in range(FPS * DUR):
    t = f / FPS
    frame = parallax_compose([(sky, 0), (far, .35), (near, .8)],
                             cam_x=math.sin(t * .35) * .02,
                             zoom=1 + .05 * ease_inout(t / DUR), size=SIZE)
    p = anticipation(clamp01(t / 1.6))
    hero = character('hero', expr='angry', pose='point' if t > 4 else 'stand',
                     mouth=mouths[f % len(mouths)], t=t, scale=1.05, seed=1)
    frame.paste(hero, (int(180 - (1 - p) * 420), 150), hero)
    friend = character('woman', expr='surprised', mouth=mouths[(f + 3) % len(mouths)],
                       t=t, scale=.92, walk_phase=(t * .55) % 1 if t < 6 else None, seed=2)
    frame.paste(friend, (int(1250 - ease_out(clamp01(t / 6)) * 430), 190), friend)
    orb = glow_orb(SIZE, 640, 200, 54, t=t)
    frame.paste(orb, (0, 0), orb)
    frame.save(f'{FRAMES}/f{f:04d}.png')

out = os.path.join(os.path.dirname(__file__), 'demo_1080p.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS),
                '-i', f'{FRAMES}/f%04d.png',
                '-f', 'lavfi', '-i', 'sine=frequency=110:duration=10',
                '-vf', 'fps=24,scale=1920:1080:flags=lanczos,unsharp=5:5:0.6',
                '-c:v', 'libx264', '-crf', '19', '-preset', 'medium',
                '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
print('Demo ready:', out)
