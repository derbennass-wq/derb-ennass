#!/bin/bash
# Kay-wjjed l-machine f session jdida: fonts + check dyal l-adawat
set -e
D="$(cd "$(dirname "$0")" && pwd)"
mkdir -p ~/.fonts && cp "$D"/fonts/*.ttf ~/.fonts/ && fc-cache -f >/dev/null 2>&1 || true
for c in ffmpeg python3; do command -v $c >/dev/null || { echo "MISSING $c"; exit 1; }; done
python3 -c "import numpy, scipy, playwright" || { echo "MISSING python libs (numpy scipy playwright)"; exit 1; }
CH=$(command -v google-chrome || command -v chromium || command -v chromium-browser || true)
[ -n "$CH" ] || ls ~/.cache/ms-playwright >/dev/null 2>&1 || { echo "MISSING chrome"; exit 1; }
echo "setup ok chrome=${CH:-playwright-bundled}"
