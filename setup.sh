#!/bin/bash
# Ставит всё для сборки роликов. Повторный запуск безопасен.
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip -q install "sherpa-onnx==2.0.4" soundfile numpy pillow opencv-python-headless
mkdir -p .models
B=https://github.com/k2-fsa/sherpa-onnx/releases/download
get(){ [ -f ".models/$2/.ok" ] || { curl -fsSL --retry 3 "$B/$1/$2.tar.bz2" | tar xj -C .models && touch ".models/$2/.ok"; }; }
set -o pipefail
get tts-models sherpa-onnx-supertonic-3-tts-int8-2026-05-11 & a=$!
get asr-models sherpa-onnx-whisper-base & b=$!
wait $a; wait $b
command -v ffmpeg >/dev/null || { echo "нужен ffmpeg"; exit 1; }
echo готово
