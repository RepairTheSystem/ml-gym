#!/bin/sh
set -eu
cd "$(dirname "$0")"
for p in python3.13 python3.12 python3.11 python3; do
  if command -v "$p" >/dev/null 2>&1; then
    exec "$p" -I -B -X utf8 launch.py "$@"
  fi
done
echo 'ML Gym needs Python 3.11, 3.12 or 3.13 with venv.' >&2
exit 1
