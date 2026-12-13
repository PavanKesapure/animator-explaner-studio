#!/usr/bin/env bash
# Animated Explainer Studio — one-command setup (Linux/macOS)
# Usage: ./install.sh [--kokoro] [--blender] [--assets]
set -e
cd "$(dirname "$0")"
echo "== Python venv =="
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
echo "== Node packages (Revideo, GSAP, Three.js, PixiJS, HyperFrames) =="
npm install --no-audit --no-fund
echo "== Fonts (OFL, Google Fonts) =="
mkdir -p assets/fonts tools
cd assets/fonts
for f in "ofl/anton/Anton-Regular.ttf" "ofl/bebasneue/BebasNeue-Regular.ttf" \
         "ofl/cinzel/Cinzel%5Bwght%5D.ttf" "ofl/notosansdevanagari/NotoSansDevanagari%5Bwdth%2Cwght%5D.ttf"; do
  curl -sL -O "https://github.com/google/fonts/raw/main/$f" || true
done
cd ../..
echo "== Rhubarb Lip Sync =="
if [ ! -d tools/rhubarb ]; then
  case "$(uname -s)" in
    Linux)  RH=Rhubarb-Lip-Sync-1.14.0-Linux.zip ;;
    Darwin) RH=Rhubarb-Lip-Sync-1.14.0-macOS.zip ;;
    *)      RH="" ;;
  esac
  if [ -n "$RH" ]; then
    curl -sL -o /tmp/rhubarb.zip "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/$RH"
    mkdir -p tools/rhubarb && unzip -o -q /tmp/rhubarb.zip -d tools/rhubarb
  fi
fi
for arg in "$@"; do
  case "$arg" in
    --kokoro)
      echo "== Kokoro Hindi TTS (ONNX, ~340 MB) =="
      .venv/bin/pip install -q kokoro-onnx
      mkdir -p tools/kokoro
      curl -sL -o tools/kokoro/kokoro-v1.0.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx
      curl -sL -o tools/kokoro/voices-v1.0.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin
      ;;
    --blender)
      echo "Blender: download the official tarball for your OS from https://www.blender.org/download/"
      echo "Extract it into tools/blender/ — headless Cycles CPU renders work for small 3D shots."
      ;;
    --assets)
      echo "== Kenney CC0 assets (via OpenGameArt) =="
      mkdir -p assets/kenney
      curl -sL -A 'Mozilla/5.0' -o /tmp/kenney_ui.zip https://opengameart.org/sites/default/files/kenney_ui-pack.zip
      unzip -o -q /tmp/kenney_ui.zip -d assets/kenney/ui-pack || true
      ;;
  esac
done
echo "Done. Try: python3 examples/example_scene.py"
