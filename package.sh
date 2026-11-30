#!/usr/bin/env bash
# package.sh — Zip the Smart Mirror project (excluding venv, __pycache__, .env)
# Usage: bash package.sh

set -e

OUT="smart_mirror_$(date +%Y%m%d_%H%M).zip"

zip -r "$OUT" . \
    --exclude ".venv/*" \
    --exclude "__pycache__/*" \
    --exclude "**/__pycache__/*" \
    --exclude "*.pyc" \
    --exclude ".env" \
    --exclude "*.zip" \
    --exclude "assets/photos/*" \
    --exclude ".git/*"

echo "✅  Packaged → $OUT  ($(du -sh "$OUT" | cut -f1))"
