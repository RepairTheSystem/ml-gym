#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ ! -x runtime/bin/python3 ] || [ ! -f launch.py ]; then
    echo 'Распакуй весь архив ML Gym и запусти START.command из папки ML-Gym.' >&2
    exit 1
fi
if [ "$(basename "$0")" = "START-Codex.command" ]; then
    export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/Applications/Codex.app/Contents/Resources"
fi
exec ./runtime/bin/python3 -I -B -X utf8 launch.py "$@"
