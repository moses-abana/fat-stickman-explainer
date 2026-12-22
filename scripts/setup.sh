#!/usr/bin/env bash
# Installs dependencies and the free local voice (~120 MB). Needs ffmpeg and Python 3.10+.
set -e
pip install pycairo numpy kokoro-onnx ${PIP_FLAGS:-}   # pycairo may need libcairo2-dev / `brew install cairo`
D="${1:-$HOME/.cache/kokoro}"; mkdir -p "$D"
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
  [ -s "$D/$f" ] || { curl -fL "$B/$f" -o "$D/$f.part" && mv "$D/$f.part" "$D/$f"; }
done
echo ready
