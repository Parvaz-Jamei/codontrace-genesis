#!/bin/sh
cd "$(dirname "$0")" || exit 1
export PYTHONPATH="$PWD/src:${PYTHONPATH:-}"
exec python3 -m codontrace.console.studio
