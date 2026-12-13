# Animated Explainer Video — Agent Skill

Use for long-form flat 2D animated explainer videos (Hinglish/English):
topic research, script, voice, character animation, music, thumbnail, upload pack.
Read README.md, docs/PIPELINE.md and docs/STYLE_GUIDE.md in this repo first.

## Stack
- studio/rig.py — character rig (poses, expressions, blink, walk, Rhubarb mouth
  shapes, easing, parallax). Prefer this engine; add character palettes as needed.
- studio/scripts/studio.py — new project, lipsync, word timing, voice polish, icons.
- revideo/ — Revideo + GSAP/Three.js/PixiJS/HyperFrames for motion graphics & 3D.
- Rhubarb lip-sync (phonetic mode for Hinglish), Kokoro Hindi TTS (offline),
  Pedalboard + pyloudnorm audio master, Blender headless for small 3D shots.
- Assets: Kenney CC0, Google Fonts OFL; log licenses in assets/LICENSES.md.

## Workflow
1. Topic: famous character + timing hook + emotional question + language gap.
2. Script: cold open, chronological chapters, ~155 wpm, one line per sentence,
   emotion tags [dramatic][whispers][sad][angry][intense][curious][pause]. Original only.
3. Voice: ElevenLabs / user / Kokoro; parts of ~600-800 words; master -14 LUFS TP -1.5.
4. Animation: scenes timed by cumulative word count; visual change every 8-12s;
   lip-sync close-ups; parallax; sparse labels; no burned-in captions.
5. Music: original synth pad+pulse, whoosh at cuts, low under voice.
6. Output: 1920x1080 24fps H.264 CRF 18-19 AAC 256k; one-word thumbnail; upload pack.
7. QA: ffprobe, contact sheets at 12+ timestamps viewed, loudness/sync checks.

## Safety
Original script/art/music only. No clips, panels, logos or copied assets.
Copyrighted-character topics carry residual monetisation risk — warn once per series.
Avoid non-commercial/research AI models on monetised channels.
