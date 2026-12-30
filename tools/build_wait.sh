#!/bin/bash
# build in the background and wait up to 112 s for it
cd "$(dirname "$0")/.."; F="$TEMP/bo.txt"; rm -f "$F"; (timeout 400 py -3.11 -X utf8 tools/build.py "$@" > "$F" 2>&1; echo "=== done" >> "$F") &
for i in $(seq 1 56); do sleep 2; grep -q "^=== done" "$F" && break; done; tail -${N:-25} "$F" | cut -c1-220
