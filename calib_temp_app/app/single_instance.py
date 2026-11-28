"""Prevent two copies from scanning and writing the store at the same time."""
from __future__ import annotations

import os
import sys
import tempfile

_handle = None  # keep the OS handle alive for the life of the process


def acquire(name: str = "CalibTempTracker") -> bool:
    """True if this is the only running instance."""
    global _handle
    if sys.platform == "win32":
        import ctypes
        k32 = ctypes.windll.kernel32
        _handle = k32.CreateMutexW(None, False, "Local\\" + name)
        return k32.GetLastError() != 183  # ERROR_ALREADY_EXISTS
    import fcntl
    _handle = open(os.path.join(tempfile.gettempdir(), name + ".lock"), "w")
    try:
        fcntl.flock(_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False
