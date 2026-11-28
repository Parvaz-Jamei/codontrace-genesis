#!/usr/bin/env bash
# Resume the Genesis heavy-run queue from the first unfinished stage.
# Safe to double-click again: a second copy only shows the status.
set -euo pipefail
export TZ=Asia/Amman
HOME_Q=/workspace/genesis-queue
REPO_URL=https://github.com/Parvaz-Jamei/codontrace-genesis.git
LAUNCHERS_SHA=__LAUNCHERS_SHA__
mkdir -p "$HOME_Q"
# The queue code itself comes from a pinned commit, rebuilt if the box was reset.
if [ ! -d "$HOME_Q/repo/.git" ]; then git clone -q "$REPO_URL" "$HOME_Q/repo"; fi
git -C "$HOME_Q/repo" fetch -q origin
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
