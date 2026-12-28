#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
if ! command -v python3 >/dev/null 2>&1; then
    echo "Camera Takes requires Python 3.9 or newer." >&2
    exit 1
fi
exec python3 -I -B takes.py
