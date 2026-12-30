#!/bin/sh
# cycle.sh, then open the dictionary on the linked word two lines on, then the text log one line later. usage: tools/cycle_log.sh OUT.png [--no-build]
cd "$(dirname "$0")/.." || exit 1
sh tools/cycle.sh "$2" || exit 1
timeout 60 py -3.11 tools/emu.py play "$TEMP/adv.png" circle wait:2 circle wait:2 >/dev/null
timeout 90 py -3.11 tools/emu.py play "$1" - square wait:1.5 - tap:38,515 wait:2 - circle wait:2 circle wait:2 start wait:2 -
