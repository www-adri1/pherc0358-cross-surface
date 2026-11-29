#!/usr/bin/env bash
# Lance le tableau de bord (appele par Tableau-Vesuvius.bat)
source "$HOME/.local/bin/env" 2>/dev/null
ENV=$HOME/fl/envs/inksdk
"$ENV/bin/python" -c "import cv2" 2>/dev/null || uv pip install -q --python "$ENV/bin/python" opencv-python-headless
pgrep -f "[t]ableau.py" >/dev/null && { echo "Tableau deja ouvert : http://localhost:8765"; exit 0; }
exec python3 "/mnt/c/Users/adrie/Desktop/Vesuvius Challenge/relance/tableau.py"
