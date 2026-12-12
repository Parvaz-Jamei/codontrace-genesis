#!/usr/bin/env bash
# Resume the Genesis heavy-run queue from the first unfinished stage.
# Safe to double-click again: a second copy only shows the status.
set -euo pipefail
export TZ=Asia/Amman
HOME_Q=/workspace/genesis-queue
REPO_URL=https://github.com/Parvaz-Jamei/codontrace-genesis.git
HERE="$(cd "$(dirname "$0")" && pwd)"
PIN_FILE="$HERE/jr5_launchers.pin"
PIN_TOOL="$HERE/jr5_launchers_pin.py"
if [ ! -f "$PIN_FILE" ]; then
  echo "resume-genesis-runs.sh: missing pin file $PIN_FILE" >&2
  exit 2
fi
if [ ! -f "$PIN_TOOL" ]; then
  echo "resume-genesis-runs.sh: missing pin tool $PIN_TOOL" >&2
  exit 2
fi
# The pin must be a reviewed 40-hex commit sha, never a branch or tag ref.
LAUNCHERS_SHA="$(python3 "$PIN_TOOL" load "$PIN_FILE")"
mkdir -p "$HOME_Q"
# The queue code itself comes from the pinned commit, rebuilt if the box was reset.
if [ ! -d "$HOME_Q/repo/.git" ]; then git clone -q "$REPO_URL" "$HOME_Q/repo"; fi
git -C "$HOME_Q/repo" fetch -q origin
python3 "$PIN_TOOL" verify-commit "$HOME_Q/repo" "$LAUNCHERS_SHA" >/dev/null
# Only a pin that reviewed, merged main contains may run; origin must be REPO_URL.
python3 "$PIN_TOOL" verify-reviewed "$HOME_Q/repo" "$LAUNCHERS_SHA" --repo-url "$REPO_URL" >/dev/null
WT="$HOME_Q/worktrees/launchers-${LAUNCHERS_SHA:0:12}"
if [ ! -d "$WT/.git" ] && [ ! -f "$WT/.git" ]; then
  mkdir -p "$HOME_Q/worktrees"
  # <sha>^{commit} cannot name a branch, so a 40-hex pin is always a commit.
  git -C "$HOME_Q/repo" worktree add -q --detach "$WT" "${LAUNCHERS_SHA}^{commit}"
fi
HEAD_SHA="$(git -C "$WT" rev-parse --verify HEAD^{commit})"
if [ "$HEAD_SHA" != "$LAUNCHERS_SHA" ]; then
  echo "resume-genesis-runs.sh: worktree HEAD $HEAD_SHA is not the pinned commit $LAUNCHERS_SHA" >&2
  exit 2
fi
python3 "$PIN_TOOL" verify-scripts "$HOME_Q/repo" "$LAUNCHERS_SHA" "$WT/scripts"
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
