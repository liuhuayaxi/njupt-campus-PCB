#!/bin/sh
# second queue: waits for the first one to leave the GPU, then renders the shots added later
cd "$(dirname "$0")"; while [ "$(ls "$PROMO_BUILD/frames/H" 2>/dev/null | wc -l)" -lt 120 ]; do sleep 5; done
SHOTS="P1 P2 P3 S1 S2 KP J K L" sh render.sh
