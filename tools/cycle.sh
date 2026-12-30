#!/bin/sh
# Rebuild, install, cold boot and load the newest story save (the game preselects it; work/emulator/refs/newest.png must show the first screen after it). usage: tools/cycle.sh [--no-build]  (leaves the game at the first line after loading)
cd "$(dirname "$0")/.." || exit 1
py -3.11 tools/emu.py stop
[ "$1" = "--no-build" ] || py -3.11 -X utf8 tools/build.py --install || exit 1
cp work/build/build_id "$(cat work/playtests/current)/build"
py -3.11 tools/emu.py start || exit 1
n=0; until timeout 60 py -3.11 tools/emu.py intro title 2>/dev/null; do n=$((n+1)); [ $n -ge 8 ] && { echo "no title screen"; exit 1; }; sleep 5; done     # loading is slow when the disk is busy
n=0; until timeout 30 py -3.11 tools/emu.py play "$TEMP/cycle.png" start see:menu >/dev/null; do n=$((n+1)); [ $n -ge 4 ] && exit 1; done
timeout 400 py -3.11 tools/emu.py play "$TEMP/cycle.png" circle see:load circle see:load_ok right see:load_yes circle see:loaded circle see:newest && echo loaded
