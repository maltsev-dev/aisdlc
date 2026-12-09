"""Records the executed lines of the plugin.

The module runs as the site customization of every process of the checks. It
records the line of every file of the plugin that the process executes. It
writes one file per process into the folder of the traces.

It uses the standard library only.
"""

import atexit
import json
import os
import sys
import threading

FOLDER = os.environ.get("AISDLC_TRACE_DIR", "")
MARK = "/aisdlc/"

records = {}
lock = threading.Lock()


def tracer(frame, event, arg):
    """Record the line of the frame. Return the tracer for the next call."""
    if event != "line":
        return tracer
    name = frame.f_code.co_filename.replace("\\", "/")
    if MARK not in name:
        return None
    tail = "aisdlc/" + name.split(MARK, 1)[-1]
    line = frame.f_lineno
    with lock:
        lines = records.get(tail)
        if lines is None:
            lines = set()
            records[tail] = lines
        lines.add(line)
    return tracer


def save():
    """Write the records of the process into the folder of the traces."""
    if not FOLDER:
        return
    with lock:
        payload = {name: sorted(lines) for name, lines in records.items()}
    path = os.path.join(FOLDER, f"{os.getpid()}.json")
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle)
    except OSError:
        pass


if FOLDER:
    sys.settrace(tracer)
    threading.settrace(tracer)
    atexit.register(save)
