#!/bin/bash
# program-only build, install and boot to the main menu: about 45 s. usage: go.sh [build options]
set -o pipefail; cd "$(dirname "$0")/.."; py -3.11 tools/emu.py stop | tail -1; py -3.11 -X utf8 tools/build.py --engine --install "$@" 2>&1 | tail -4 | cut -c1-200 || exit 1
py -3.11 tools/emu.py start | tail -1; timeout 40 py -3.11 tools/emu.py intro title | tail -1
