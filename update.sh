#!/usr/bin/env bash
# Pull latest tracker data and regenerate the dashboard.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$DIR/generate.py" --sync --out "$DIR/dashboard.html"
echo "Open dashboard.html in your browser."
