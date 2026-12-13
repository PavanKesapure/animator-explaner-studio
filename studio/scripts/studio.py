#!/usr/bin/env python3
"""Video studio CLI — permanent pipeline for every new animated explainer video.
Usage:
  studio.py new <slug>            scaffold a new video project
  studio.py lipsync <audio> <out.json>   Rhubarb mouth cues (Hinglish phonetic)
  studio.py timing <audio> <out.json>    faster-whisper word timestamps
  studio.py polish <in.wav> <out.wav>    Pedalboard voice polish + -14 LUFS
  studio.py icon <set:name> <out.svg>    fetch icon from Iconify API
"""
import json, os, subprocess, sys, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
def _find_rhubarb():
    for base, _dirs, files in os.walk(os.path.join(ROOT, 'tools', 'rhubarb')):
        if 'rhubarb' in files:
            return os.path.join(base, 'rhubarb')
    return 'rhubarb'  # fall back to PATH
RHUBARB = _find_rhubarb()
VENV = os.path.join(ROOT, '.venv', 'bin', 'python')
if not os.path.exists(VENV):
    VENV = sys.executable
WHISPER_VENV = VENV  # pip install faster-whisper into the same venv

def new(slug):
    base = os.path.join(ROOT, 'projects', slug)
    for sub in ['script', 'voice', 'animation/frames', 'assets', 'output', 'thumbnail']:
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    readme = os.path.join(base, 'README.md')
    if not os.path.exists(readme):
        open(readme, 'w').write(f"""# {slug}
Pipeline (permanent studio setup): topic -> script (one line, emotion tags) ->
voice -> lipsync (studio.py lipsync) -> rig animation (video-studio/rig.py) ->
music/SFX -> polish (studio.py polish) -> 1920x1080 CRF18-19 AAC256k -14LUFS ->
thumbnail (Anton/Bebas, one word) + upload pack.
Style guide: docs/STYLE_GUIDE.md in this repo
""")
    print(base)

def lipsync(audio, out):
    wav = '/tmp/_lipsync_16k.wav'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', audio, '-ar', '16000', '-ac', '1', wav], check=True)
    subprocess.run([RHUBARB, '-r', 'phonetic', '-f', 'json', '-o', out, wav], check=True)
    print(out)

def timing(audio, out):
    code = f"""
import json
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
segs, info = m.transcribe({audio!r}, word_timestamps=True, language='hi')
words = [{{'w': w.word, 's': round(w.start,3), 'e': round(w.end,3)}} for s in segs for w in (s.words or [])]
json.dump(words, open({out!r},'w'), ensure_ascii=False, indent=1)
print(len(words), 'words')
"""
    subprocess.run([WHISPER_VENV, '-c', code], check=True)

def polish(inp, out):
    code = f"""
import soundfile as sf, numpy as np, pyloudnorm as pyln
from pedalboard import Pedalboard, HighpassFilter, Compressor, Gain, Limiter, Reverb
audio, sr = sf.read({inp!r}, always_2d=True)
board = Pedalboard([HighpassFilter(70), Compressor(threshold_db=-18, ratio=3),
                    Reverb(room_size=0.12, wet_level=0.06), Gain(2), Limiter(-1.5)])
y = board(audio.astype(np.float32), sr)
meter = pyln.Meter(sr)
loud = meter.integrated_loudness(y)
y = pyln.normalize.loudness(y, loud, -14.0)
y = Pedalboard([Limiter(-1.5)])(y.astype(np.float32), sr)
sf.write({out!r}, y, sr)
print('polished', {out!r}, 'was', round(loud,1), 'LUFS -> -14')
"""
    subprocess.run([VENV, '-c', code], check=True)

def icon(name, out):
    # name like lucide:zap / tabler:flame / mdi:castle
    url = f'https://api.iconify.design/{name.replace(":", "/")}.svg'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    open(out, 'wb').write(urllib.request.urlopen(req).read())
    print(out, os.path.getsize(out), 'bytes — check set license before monetized use')

if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    {'new': new, 'lipsync': lipsync, 'timing': timing, 'polish': polish, 'icon': icon}[cmd](*args)
