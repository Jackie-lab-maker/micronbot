"""Resolve the current macOS serial ports for this trial."""

import os
from pathlib import Path


def arm_port(arm):
    key = f"AM_ARM_{arm.upper()}_PORT"
    path = os.environ.get(key)
    if not path or not path.startswith("/dev/cu.") or not Path(path).exists():
        raise SystemExit(f"Set {key} to the arm's current /dev/cu.* serial port.")
    return path
