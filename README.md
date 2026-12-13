<p align="center"><img src="assets/banner.svg" alt="Animated Explainer Studio banner" width="100%"></p>

<p align="center"><img src="assets/logo.svg" alt="Animated Explainer Studio logo" width="180"></p>

# Animated Explainer Studio

**Make long-form flat 2D animated explainer videos — Hinglish or English — with a complete open-source pipeline. No GPU required.**

![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Node](https://img.shields.io/badge/node-20%2B-green)
![Output](https://img.shields.io/badge/output-1920x1080%20MP4-red)

Ye setup ek real YouTube workflow se nikla hai: trending topic research → Hinglish script with emotion tags → cinematic voiceover → character-rig animation with lip-sync → music/SFX → 1080p master → one-word thumbnail + upload pack. Sab kuch code se banta hai, isliye ek AI agent (ya aap khud) poori video end-to-end bana sakta hai.

## Demo — Studio v3

![Animated demo preview](assets/demo-preview.svg)

15-second demo rendered with Rig v3: beat changes every 2.5s, effects, parallax backgrounds. Run `examples/example_scene.py` to render your own.

![Demo scenes](assets/demo-scenes.svg)

![Character rig v3](assets/characters.svg)

Thumbnail v2 — 3 A/B variants, one-word formula, mobile-checked:

![Thumbnail examples](assets/thumbnail-example.svg)

## What you can make

- 10–25 minute character-lore / explainer videos (Marvel/DC, gaming, history, mythology, tech)
- Flat 2D cartoon scenes with consistent characters, expressions, poses, walk cycles
- Lip-sync mouth movement from any voiceover (Rhubarb)
- 2.5D parallax backgrounds, camera push-ins, particles, glow effects
- Motion-graphics title cards (Revideo + GSAP), optional 3D shots (Three.js / Blender)
- Hindi voiceover offline (Kokoro) or your own / ElevenLabs voice
- Professional audio master: −14 LUFS, true peak −1.5 dB (YouTube standard)
- Final render: **1920×1080, 24 fps, H.264 CRF 18–19, AAC 256 kbps**

## Quick start

```bash
git clone https://github.com/PavanKesapure/animator-explaner-studio.git
cd animator-explaner-studio
./install.sh          # Python venv + Node packages + fonts + Rhubarb
python3 examples/example_scene.py   # renders a 10s demo clip
```

Requirements: Python 3.10+, Node 20+, ffmpeg. A 4-core CPU / 8 GB RAM machine works; renders are CPU-friendly (720p frames → 1080p encode).

## The pipeline

| Step | What happens | Tool |
|---|---|---|
| 1. Topic | Trending character/topic + timing hook + emotional question | [docs/TOPIC_RESEARCH.md](docs/TOPIC_RESEARCH.md) |
| 2. Script | One line per sentence, emotion tags, ~155 words/min | [templates/script_template.txt](templates/script_template.txt) |
| 3. Voice | ElevenLabs / your voice / Kokoro Hindi (offline) / Piper | `install.sh --kokoro` |
| 4. Lip-sync | Audio → mouth cues (A–H, X shapes) | Rhubarb via `studio/scripts/studio.py lipsync` |
| 5. Animation | Character rig, parallax, easing, camera | [studio/rig.py](studio/rig.py) |
| 6. Motion graphics | Title cards, diagrams, 3D shots | [revideo/](revideo/) (GSAP, Three.js, PixiJS, HyperFrames) |
| 7. Music/SFX | Original synth score + CC0 assets | Kenney (CC0), see [docs/ASSETS_AND_LICENSES.md](docs/ASSETS_AND_LICENSES.md) |
| 8. Master | Voice polish + loudness + encode | Pedalboard + pyloudnorm + ffmpeg |
| 9. Packaging | One-word thumbnail, title, chapters, description | [templates/upload_pack_template.md](templates/upload_pack_template.md) |

Full step-by-step: **[docs/PIPELINE.md](docs/PIPELINE.md)** · Style rules: **[docs/STYLE_GUIDE.md](docs/STYLE_GUIDE.md)**

## Repository layout

```
studio/rig.py            Character rig: 7 characters, poses, expressions, blink,
                         walk cycle, lip-sync mouth shapes, easing, parallax
studio/scripts/studio.py CLI: new project | lipsync | word timing | voice polish | icons
examples/                Runnable demo scene
revideo/                 Revideo + GSAP/Three/PixiJS motion-graphics project
templates/               Script, scene-list and upload-pack templates
docs/                    Pipeline, style guide, topic research, asset licenses
skills/                  Agent skill file (drop into your AI agent's skills folder)
install.sh               One-command setup (add --kokoro / --blender for extras)
```

## Character rig in 30 seconds

```python
from studio.rig import character, gradient_bg, silhouette_layer, parallax_compose

size = (1280, 720)
sky  = gradient_bg(size, (18, 26, 52), (120, 52, 40))
city = silhouette_layer(size, 560, (16, 18, 30), seed=7)
frame = parallax_compose([(sky, 0), (city, 0.8)], cam_x=0.01, zoom=1.05, size=size)

hero = character('hero', expr='angry', pose='point', mouth='D', t=1.2)
frame.paste(hero, (300, 150), hero)
frame.save('frame.png')
```

Characters: `doom, victor, hero, woman, oldman, child, villain` — add your own by copying a palette entry in `CHARACTERS`. Poses: `stand, point, arms_up, crossed, think, kneel, fly` + walk cycle. Mouth shapes follow the Rhubarb A–H/X standard, so lip-sync cues plug straight in.

## Using an AI agent?

Copy `skills/animated_explainer_video/SKILL.md` into your agent's skills folder. It teaches the agent the full workflow: research, script format, voice, rig animation, render settings, QA and packaging — the same playbook this studio was built with.

## Copyright & safety

- Write **original** scripts and draw **original** artwork. Do not use movie clips, comic panels, logos, or other channels' assets/music.
- Videos about copyrighted characters (Marvel, DC, games) carry residual copyright/monetisation risk even when transformative. Keep commentary original and transformative.
- Check every asset's license before monetised use; log it in `assets/LICENSES.md`. CC0/MIT/Apache/OFL sources are listed in [docs/ASSETS_AND_LICENSES.md](docs/ASSETS_AND_LICENSES.md).
- Avoid non-commercial/research-only AI models (e.g. MusicGen, XTTS, Wav2Lip) on a monetised channel.

## License

MIT for the code in this repository. Third-party tools and assets keep their own licenses — see [docs/ASSETS_AND_LICENSES.md](docs/ASSETS_AND_LICENSES.md).

---

Made with a CPU, open-source tools, and a lot of Hinglish. Agar aap bhi aisi videos banate ho, star kar do ⭐ aur apni pehli video ka link issue mein share karo!

## Studio v3 update
Rig v3 characters (9 cast incl. sentry/void, ~5-head proportions, IK limbs,
fingered hands, cel shading + rim light), `studio/fx.py` particle effects,
`studio/backgrounds.py` 12 layered scene templates with mood palettes +
color script, beat scheduler (visual change every ~2.75s), lip-sync cue
helper with lead frames, and `studio/scripts/thumbnail.py` one-word
thumbnail generator with 3 A/B variants + mobile QA previews.
