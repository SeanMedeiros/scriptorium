"""Start the prepared desktop runtime, run the smoke test against it, and stop it.

    python desktop/scripts/ci_smoke.py <path to bundled python> <backend dir> [--sample file]

Used by the desktop build workflow on Windows, macOS and Linux before the installers are made.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess  # nosec B404
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    py, backend = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    extra = sys.argv[3:]
    data = Path(tempfile.mkdtemp(prefix="scriptorium-ci-"))
    port = free_port()
    env = {**os.environ, "PYTHONPATH": str(backend), "PYTHONUTF8": "1"}
    t0 = time.monotonic()
    proc = subprocess.Popen(  # nosec B603
        [str(py), "-m", "app.desktop", "--data-dir", str(data), "--api-port", str(port)], cwd=backend, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    api = None
    for line in proc.stdout:
        print("launcher:", line.rstrip(), flush=True)
        ev = json.loads(line)
        if ev["event"] == "ready":
            api = ev["api"]
            break
        if ev["event"] == "error":
            break
    if not api:
        for log in sorted((data / "logs").glob("*.log")):
            print(f"----- {log.name}\n{log.read_text(errors='replace')[-4000:]}")
        proc.kill()
        return 1
    print(f"runtime ready in {time.monotonic() - t0:.0f} s", flush=True)
    rc = subprocess.run([str(py), str(HERE / "smoke_test.py"), "--api", api, *extra], env=env).returncode  # nosec B603
    if rc != 0:
        for log in sorted((data / "logs").glob("*.log")):
            print(f"----- {log.name}\n{log.read_text(errors='replace')[-4000:]}")
    try:
        out, _ = proc.communicate(timeout=60)  # closes stdin: the launcher stops the services
        print("launcher:", out.strip(), flush=True)
    except subprocess.TimeoutExpired:
        proc.kill()
        print("launcher did not stop within 60 s", flush=True)
        rc = rc or 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
