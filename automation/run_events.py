"""Private append-only event stream. Never pass CLI output or exception messages."""
from datetime import datetime, timezone
import json
import os


def event(base, run_id, mode, device, status, stage, error=None, changes=0):
    folder = base / "logs"
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    row = dict(time=datetime.now(timezone.utc).isoformat(), run_id=run_id,
               mode=mode, device=device, stage=stage, status=status,
               error=error, changes=changes)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(folder / "automation.log", flags, 0o600), "a") as log:
        os.fchmod(log.fileno(), 0o600)
        log.write(json.dumps(row) + "\n")
