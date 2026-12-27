#!/bin/bash
# test/run.sh <script.lua> <out dir> [key=value ... for mksave.py]   env: ROMF, TMO
W=$HOME/ff1-work; R=$(cd "$(dirname "$0")/.." && pwd)
s=$1; out=$2; shift 2
mkdir -p "$out"; rm -f "$out"/*.png "$out"/log.txt
# own emulator home per run, so runs do not share saves
h=$out/home; mkdir -p "$h/Saves" "$h/Firmware"
rom=$out/t.nes; cp "${ROMF:-$R/rom/Final Fantasy - Ultimate.nes}" "$rom"
[ -n "$KEEP" ] || rm -f "$h"/Saves/*
[ $# -gt 0 ] && python3 -I "$R/test/mksave.py" "$h/Saves/t.sav" "$@"
[ -n "$SAV" ] && cp "$SAV" "$h/Saves/t.sav"
export OUT=$out FF1T=$R/test LBL=${LBL:-$R/build/u/ff1-ult.lbl}
"$W/harness/mesenh" "$h" "$rom" "$s" "${TMO:-240}" 2>/dev/null >/dev/null
rc=$?; tail -${TAIL:-12} "$out/log.txt"; exit $rc
