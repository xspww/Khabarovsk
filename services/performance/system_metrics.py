"""Process-wide CPU sampling shared by every consumer.

psutil.cpu_percent keeps a single global baseline per process: each call
reports utilisation since the *previous* call, no matter which caller made it.
With two independent pollers (the dashboard gauge and the machine supervisor)
stealing each other's sample window, the second caller measures a few
milliseconds and reads 0%, so the gauge bounces back to 0 and recovers on the
next poll. This module owns the only psutil baseline and serves every caller
from one sample.
"""

from __future__ import annotations

import threading
import time

_MIN_INTERVAL = 1.5  # seconds between real samples

_lock = threading.Lock()
_last_value = 0.0
_last_at = 0.0


def _now() -> float:
    return time.monotonic()


def _sample() -> float:
    import psutil

    return float(psutil.cpu_percent(interval=None) or 0.0)


def cpu_percent() -> float:
    """Return system-wide CPU utilisation, sampled at most every 1.5 s.

    Calls closer together than _MIN_INTERVAL get the previous reading instead
    of resetting psutil's baseline (which is what produced the 0% dips).
    """
    global _last_value, _last_at
    now = _now()
    with _lock:
        if _last_at and now - _last_at < _MIN_INTERVAL:
            return _last_value
        try:
            value = _sample()
        except Exception:
            "intentional: a failed sample keeps the previous reading"
            return _last_value
        _last_value = max(0.0, min(100.0, value))
        _last_at = now
        return _last_value
