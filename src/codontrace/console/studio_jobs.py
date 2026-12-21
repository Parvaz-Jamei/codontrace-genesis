"""One local studio worker per console process. No user-supplied commands."""

from __future__ import annotations

import json
import secrets
import subprocess
import sys
import threading
from typing import Any

_lock = threading.Lock()
_job: dict[str, Any] = {}
_process: subprocess.Popen[bytes] | None = None


def _stop(key: str, reason: str) -> None:
    with _lock:
        if _job.get("id") == key and _job.get("state") == "running":
            _job.update(state=reason)
            if _process is not None and _process.poll() is None:
                _process.kill()


def _run(key: str, data: bytes) -> None:
    global _process
    timer = threading.Timer(900, _stop, args=(key, "timeout"))
    timer.daemon = True
    try:
        with _lock:
            if _job.get("id") != key or _job["state"] != "running":
                return
            child = subprocess.Popen(
                [sys.executable, "-m", "codontrace.lab.worker"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            _process = child
        timer.start()
        report = None
        error = "worker failed"
        with child:
            assert child.stdin is not None and child.stdout is not None
            child.stdin.write(data + b"\n")
            child.stdin.close()
            for line in child.stdout:
                message = json.loads(line)
                if "error" in message:
                    error = message["error"]
                elif "report" in message:
                    report = message["report"]
                else:
                    with _lock:
                        if _job.get("id") == key:
                            _job.update(done=message["done"], total=message["total"])
        with _lock:
            if _job.get("id") == key and _job["state"] == "running":
                if child.returncode == 0 and report is not None:
                    _job.update(state="complete", report=json.dumps(report, allow_nan=False, sort_keys=True))
                else:
                    _job.update(state="failed", error=error)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        _stop(key, "failed")
    finally:
        timer.cancel()
        with _lock:
            if _job.get("id") == key:
                _process = None


def request(body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    action = body.get("action")
    if action == "start" and set(body) == {"action", "plan"} and isinstance(body["plan"], dict):
        try:
            data = json.dumps(body["plan"], allow_nan=False).encode()
        except (ValueError, OverflowError):
            return 400, {"error": "invalid number"}
        if len(data) > 65535:
            return 413, {"error": "plan too large"}
        with _lock:
            if _job.get("state") == "running":
                return 409, {"error": "busy"}
            key = secrets.token_urlsafe(24)
            _job.clear()
            _job.update(id=key, state="running", done=0)
            threading.Thread(target=_run, args=(key, data), daemon=True).start()
            return 202, _job.copy()
    if action in ("poll", "cancel") and type(body.get("id")) is str:
        key = body["id"]
        if action == "cancel":
            _stop(key, "cancelled")
        with _lock:
            if key != _job.get("id"):
                return 404, {"error": "unknown job"}
            return 200, _job.copy()
    return 400, {"error": "invalid request"}
