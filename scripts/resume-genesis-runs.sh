#!/usr/bin/env bash
# Resume the Genesis heavy-run queue from the first unfinished stage.
# Safe to double-click again: a second copy only shows the status.
set -euo pipefail
export TZ=Asia/Amman
HOME_Q=/workspace/genesis-queue
REPO_URL=https://github.com/Parvaz-Jamei/codontrace-genesis.git
HERE="$(cd "$(dirname "$0")" && pwd)"
PIN_FILE="$HERE/jr5_launchers.pin"
if [ ! -f "$PIN_FILE" ]; then
  echo "resume-genesis-runs.sh: missing pin file $PIN_FILE" >&2
  exit 2
fi
# The first "ref=<git-ref>" line is the reviewed pin. A 40-hex sha is also accepted.
LAUNCHERS_REF=""
LAUNCHERS_SHA=""
while IFS= read -r line || [ -n "$line" ]; do
  case "$line" in
    \#*|"") continue ;;
    ref=*) LAUNCHERS_REF="${line#ref=}" ;;
    sha=*|[0-9a-f][0-9a-f]*)
      token="${line#sha=}"
      if printf '%s' "$token" | grep -Eq '^[0-9a-f]{40}$'; then LAUNCHERS_SHA="$token"; fi
      ;;
  esac
done < "$PIN_FILE"
if [ -z "$LAUNCHERS_REF" ] && [ -z "$LAUNCHERS_SHA" ]; then
  echo "resume-genesis-runs.sh: $PIN_FILE names no ref or 40-hex sha" >&2
  exit 2
fi
mkdir -p "$HOME_Q"
# The queue code itself comes from the pinned ref, rebuilt if the box was reset.
if [ ! -d "$HOME_Q/repo/.git" ]; then git clone -q "$REPO_URL" "$HOME_Q/repo"; fi
git -C "$HOME_Q/repo" fetch -q origin
if [ -z "$LAUNCHERS_SHA" ]; then
  LAUNCHERS_SHA="$(git -C "$HOME_Q/repo" rev-parse "$LAUNCHERS_REF")"
fi
WT="$HOME_Q/worktrees/launchers-${LAUNCHERS_SHA:0:12}"
if [ ! -d "$WT/.git" ] && [ ! -f "$WT/.git" ]; then
  mkdir -p "$HOME_Q/worktrees"
  git -C "$HOME_Q/repo" worktree add -q --detach "$WT" "$LAUNCHERS_SHA"
fi
PY=/workspace/jr5-venv/bin/python
if [ ! -x "$PY" ]; then
  PY="$HOME_Q/venv/bin/python"
  if [ ! -x "$PY" ]; then
    python3 -m venv "$HOME_Q/venv"
    "$PY" -m pip install -q --upgrade pip
    "$PY" -m pip install -q "$WT[dev]"
  fi
fi
exec "$PY" "$WT/scripts/genesis_queue.py" --python "$PY" "$@"
