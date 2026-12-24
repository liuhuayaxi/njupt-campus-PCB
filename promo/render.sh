#!/bin/sh
# renders every shot (resumable: existing frames are skipped)
cd "$(dirname "$0")"; BL="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
for s in ${SHOTS:-F B A C D1 D2 D3 G1 G2 G3 G4 E P1 P2 P3 S1 S2 H I}; do "$BL" -b -P shots.py -- $s --spp ${SPP:-20}; done
