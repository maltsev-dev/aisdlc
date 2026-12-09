#!/usr/bin/env python3
"""Writes the files of a task safely.

The module holds the lock of a task and the atomic write. The scripts that
change the state of a task import it. It uses the standard library only.
"""

import itertools
import json
import os
import time
from contextlib import contextmanager
from pathlib import Path

import aisdlc
import transition

LOCK_DIR = aisdlc.ROOT / ".claude" / "aisdlc" / "locks"
LOCK_TIMEOUT = 10.0
STALE_LOCK_SECONDS = 300.0
TEMP_COUNTER = itertools.count()


def _remove(path):
    """Delete the file. Ignore the error when the file is gone."""
    try:
        os.unlink(str(path))
    except OSError:
        pass


def _is_stale(path):
    """Return True when the lock file is old. A dead process leaves such a file."""
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > STALE_LOCK_SECONDS


@contextmanager
def task_lock(task_id, timeout=LOCK_TIMEOUT):
    """Hold the lock of the task. The lock file sits in the folder of the locks.

    The lock keeps two sessions from writing the state of the same task at the
    same time. The function waits for the lock. It raises TimeoutError when the
    lock is held longer than the timeout.
    """
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    lock_path = LOCK_DIR / f"{task_id}.lock"
    deadline = time.time() + timeout
    handle = None
    while True:
        try:
            handle = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(handle, f"{os.getpid()}\n".encode("utf-8"))
            break
        except FileExistsError:
            if _is_stale(lock_path):
                _remove(lock_path)
                continue
            if time.time() > deadline:
                raise TimeoutError(f"the lock of the task '{task_id}' is held")
            time.sleep(0.05)
    try:
        yield lock_path
    finally:
        os.close(handle)
        _remove(lock_path)


def write_text_atomic(path, text):
    """Write the file. The write replaces the old file in one step.

    The name of the temporary file holds the process and a counter, so that
    two sessions never write the same temporary file.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f"{path.name}.{os.getpid()}.{next(TEMP_COUNTER)}.tmp")
    try:
        temp.write_text(text, encoding="utf-8")
        os.replace(str(temp), str(path))
    except OSError:
        _remove(temp)
        raise


def write_state_atomic(state_path, state):
    """Write the state file. The write replaces the old file in one step.

    The function refuses a state that breaks the rule of the approval. The rule
    sits in the module `state`, so a path that writes the state without the
    script `advance-state.py` cannot skip it.
    """
    transition.write_state(state_path, state)
    write_text_atomic(state_path, json.dumps(state, indent=2, ensure_ascii=False) + "\n")
