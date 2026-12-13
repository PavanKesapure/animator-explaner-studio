# Pipeline — step by step

## 1. Topic (30 min research)
Character/topic + timing hook (film/game/event release) + one emotional question.
Check: search demand in your language, competition gap (long animated version missing?),
release dates, advance booking / sales records. See TOPIC_RESEARCH.md.

## 2. Script
- Cold open: no greeting, no intro logo, start in the most powerful scene.
- Chronological life story, chapters every 50–115 seconds.
- ~155 words/minute Hinglish → 12 min ≈ 1,850 words, 25 min ≈ 3,900 words.
- One line per sentence. Add emotion tags: [dramatic] [whispers] [sad] [angry]
  [intense] [curious] [warmly] [pause] — ElevenLabs reads them; strip for other TTS.
- Each chapter: concrete scene → character choice → consequence → emotional meaning.
- End by returning to the opening image with a haunting final line, then soft CTA.

## 3. Voice
Options: ElevenLabs (best emotion control), your own recording, Kokoro Hindi
(offline, `install.sh --kokoro`, voices hm_omega / hf_alpha), Piper (light/fast).
Generate in parts of ~600–800 words. Master: loudnorm I=-14, TP=-1.5.
Polish: `python3 studio/scripts/studio.py polish in.wav out.wav`

## 4. Lip-sync
`python3 studio/scripts/studio.py lipsync voice.mp3 mouth.json`
Uses Rhubarb phonetic mode (works for Hinglish). Cues are A–H/X mouth shapes;
`studio.rig.character(..., mouth=cue)` consumes them directly.

## 5. Animation
- Scene list timed by cumulative word count against voice duration.
- Visual change every 8–12 s; major location change every ~30–60 s.
- Characters: blink, breathing, cape/cloth wave, walk cycle, poses, expressions.
- Camera: slow push-in on emotion, pan for scale, parallax layers for depth.
- Sparse in-world labels only (place names, years, prices). No burned-in captions.
- Render frames 1280×720 at 12 unique fps, encode 1920×1080 at 24 fps.

## 6. Music & SFX
Original synthesized pad + pulse under the voice, whoosh on cuts, scene SFX
(fire, rain, space hum). Keep music 18–24 dB below voice. CC0 SFX: Kenney.

## 7. Master encode
```bash
ffmpeg -framerate 12 -i frames/f%04d.png -i voice_music.wav \
  -vf "fps=24,scale=1920:1080:flags=lanczos,unsharp=5:5:0.6" \
  -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 256k -shortest final_1080p.mp4
```

## 8. Packaging
Title with curiosity gap. Thumbnail: one huge character, ONE lowercase word,
curved arrow, disaster/sunset background. Chapters from real timing, description,
pinned comment question, 8–12 hashtags. See templates/upload_pack_template.md.

## 9. QA (never skip)
ffprobe duration/resolution; contact sheet at 12+ timestamps and actually look;
check overlaps, mouth sync at start/middle/end, loudness −14 LUFS, no clipping.

## Studio v3 notes
- Use `beat_schedule(duration)` from rig.py: sub-beat every ~2.75s rotating
  gesture/prop/camera/effect/reaction/label — never let a scene sit static 8s+.
- Backgrounds: `backgrounds.scene(name,size,t)` 12 templates, 5 planes,
  atmospheric perspective; assign chapter palettes with `color_script([...])`.
- Effects: `fx.embers/fire/rain/snow/smoke/sparks/shockwave/speed_lines/aura`
  deterministic by time, capped for CPU.
- Lip-sync: `cue_at(rhubarb_cues, t, lead_frames=2)`; jaw drop is automatic
  by mouth shape. Close-ups must use cues.
- Thumbnail: `studio/scripts/thumbnail.py --variants` (3 A/B + 320px QA).
