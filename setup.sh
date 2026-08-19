#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────
#  Subtitles-RO  –  One-time setup (Linux / macOS)
# ─────────────────────────────────────────────────────────
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
WHISPER_DIR="$ROOT/whisper.cpp"
MODELS_DIR="$ROOT/models"

echo ""
echo "  Subtitles-RO – Setup"
echo "  ════════════════════"
echo ""

# ── System dependencies ───────────────────────────────────
echo "▶ Checking system dependencies..."

if ! command -v ffmpeg &>/dev/null; then
  echo "  ffmpeg not found – install it:"
  echo "    Ubuntu/Debian: sudo apt install ffmpeg"
  echo "    macOS:         brew install ffmpeg"
  exit 1
fi
echo "  ✓ ffmpeg"

if ! command -v cmake &>/dev/null && ! command -v make &>/dev/null; then
  echo "  cmake / make not found – install build tools:"
  echo "    Ubuntu/Debian: sudo apt install build-essential cmake"
  echo "    macOS:         xcode-select --install && brew install cmake"
  exit 1
fi
echo "  ✓ build tools"

# ── Python dependencies ───────────────────────────────────
echo ""
echo "▶ Installing Python dependencies..."
pip install -r "$ROOT/requirements.txt" --quiet
echo "  ✓ flask, yt-dlp"

# ── Build whisper.cpp ─────────────────────────────────────
echo ""
echo "▶ Building whisper.cpp..."

if [ ! -d "$WHISPER_DIR/.git" ]; then
  echo "  Cloning whisper.cpp..."
  # Remove placeholder dir if it exists
  rm -rf "$WHISPER_DIR"
  git clone https://github.com/ggerganov/whisper.cpp "$WHISPER_DIR" --depth=1
fi

cd "$WHISPER_DIR"

if command -v cmake &>/dev/null; then
  cmake -B build -DCMAKE_BUILD_TYPE=Release
  cmake --build build --config Release -j"$(nproc 2>/dev/null || sysctl -n hw.logicalcpu 2>/dev/null || echo 4)"
else
  make -j"$(nproc 2>/dev/null || sysctl -n hw.logicalcpu 2>/dev/null || echo 4)"
fi

echo "  ✓ whisper.cpp built"

# ── Download model ────────────────────────────────────────
echo ""
echo "▶ Downloading ggml-base model (~142 MB)..."
mkdir -p "$MODELS_DIR"

MODEL="$MODELS_DIR/ggml-base.bin"
if [ ! -f "$MODEL" ]; then
  # Use whisper.cpp's own download helper if available
  if [ -f "$WHISPER_DIR/models/download-ggml-model.sh" ]; then
    bash "$WHISPER_DIR/models/download-ggml-model.sh" base "$MODELS_DIR"
  else
    curl -L \
      "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin" \
      -o "$MODEL" \
      --progress-bar
  fi
  echo "  ✓ model downloaded"
else
  echo "  ✓ model already present"
fi

# ── Done ──────────────────────────────────────────────────
echo ""
echo "  ✅  Setup complete!"
echo ""
echo "  Start the app:"
echo "    python app.py"
echo ""
