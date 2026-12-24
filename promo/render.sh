#!/bin/sh
# renders every shot (resumable: existing frames are skipped)
cd "$(dirname "$0")"; BL="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
for s in ${SHOTS:-B C D E F G1 G2 G3 G4 L P S K1 K2 J KP}; do "$BL" -b -P shots.py -- $s --spp ${SPP:-20}; done
