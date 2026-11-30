#!/usr/bin/env bash
# setup.sh — One-command Smart Mirror setup
# Usage: bash setup.sh

set -e

echo ""
echo "╔═══════════════════════════════════════╗"
echo "║       Smart Mirror — Setup            ║"
echo "╚═══════════════════════════════════════╝"
echo ""

# ── Python version check ──────────────────────────────────────────────────────
MIN_PYTHON="3.10"
PYTHON_CMD="python3"

ver=$("$PYTHON_CMD" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null || echo "0.0")
required=$(echo "$MIN_PYTHON" | awk -F. '{print $1*100+$2}')
current=$(echo "$ver" | awk -F. '{print $1*100+$2}')

if [ "$current" -lt "$required" ]; then
    echo "❌  Python $MIN_PYTHON+ required (found $ver)."
    exit 1
fi
echo "✅  Python $ver detected."

# ── Virtual environment ───────────────────────────────────────────────────────
VENV_DIR=".venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "→  Creating virtual environment…"
    "$PYTHON_CMD" -m venv "$VENV_DIR"
fi
source "$VENV_DIR/bin/activate"
echo "✅  Virtual environment active."

# ── Pip upgrade ───────────────────────────────────────────────────────────────
pip install --upgrade pip --quiet

# ── System dependencies (Linux) ───────────────────────────────────────────────
if command -v apt-get &>/dev/null; then
    echo "→  Installing system dependencies (apt)…"
    sudo apt-get install -y \
        portaudio19-dev \
        python3-pyaudio \
        libespeak1 \
        libespeak-dev \
        ffmpeg \
        libxcb-xinerama0 \
        --quiet
fi

# ── Python packages ───────────────────────────────────────────────────────────
echo "→  Installing Python packages…"
pip install -r requirements.txt --quiet
echo "✅  Python packages installed."

# ── .env setup ────────────────────────────────────────────────────────────────
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "⚠️   .env file created from .env.example"
    echo "    Please edit .env and add your API keys before running."
else
    echo "✅  .env already exists."
fi

# ── Assets directories ────────────────────────────────────────────────────────
mkdir -p assets/music assets/images assets/photos
echo "✅  Asset directories ready."

echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║  Setup complete! Next steps:                              ║"
echo "║                                                           ║"
echo "║  1. Edit .env with your Azure, Groq & Weather API keys   ║"
echo "║  2. Add music files to assets/music/ (for Antakshari)    ║"
echo "║     Name them like: A_Aashiqui.mp3, B_Bahut_Pyaar.mp3   ║"
echo "║  3. Run: source .venv/bin/activate && python main.py      ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
