#!/bin/sh
# renders every shot (resumable: existing frames are skipped)
cd "$(dirname "$0")"; BL="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
for s in ${SHOTS:-A B C D1 D2 D3 E F G1 G2 G3 G4 L P1 P2 P3 S1 S2 K H J KP}; do "$BL" -b -P shots.py -- $s --spp ${SPP:-20}; done
