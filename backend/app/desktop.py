"""SCRIPTORIUM Desktop launcher.

Runs the whole platform on one computer for a single user, without Docker, Redis or ClamAV:

* an embedded PostgreSQL 16 server (``pgserver``) whose data lives in the data directory;
* Celery on PostgreSQL (kombu SQLAlchemy transport) instead of Redis;
* the FastAPI API on 127.0.0.1 only;
* recognition, models and training workers and the scheduler, each in its own process.

The desktop shell (``desktop/`` in the repository) starts this module with the bundled Python, reads
one JSON line per event from its standard output, and closes its standard input to stop it. It can
also be run by hand for testing::

    python -m app.desktop --data-dir ~/scriptorium-data --api-port 8765

Events: ``{"event": "status", "message": ...}``, ``{"event": "ready", "api": url}``,
``{"event": "error", "message": ...}``, ``{"event": "stopped"}``.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import signal
import subprocess  # nosec B404 — fixed argument lists, no shell
import sys
import threading
import time
import urllib.request
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
WINDOWS = sys.platform == "win32"
NO_WINDOW = 0x08000000 if WINDOWS else 0  # CREATE_NO_WINDOW: no console window per process
DATABASES = ("scriptorium", "scriptorium_queue")
_PREPARE_QUEUE = """
from app.worker.celery_app import celery_app
with celery_app.connection() as conn:
    ch = conn.default_channel
    for q in ("default", "recognition", "models", "training"):
        ch.queue_declare(q)
celery_app.backend.ResultSession().close()
"""


def emit(event: str, **data) -> None:
    sys.stdout.write(json.dumps({"event": event, **data}) + "\n")
    sys.stdout.flush()


def secret_key(data: Path) -> str:
    f = data / "secret.key"
    if not f.exists():
        f.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        try:
            os.chmod(f, 0o600)
        except OSError:
            pass
    return f.read_text(encoding="utf-8").strip()


def start_postgres(data: Path):
    import pgserver

    srv = pgserver.get_server(data / "postgres", cleanup_mode="stop")
    for name in DATABASES:  # fixed names, not user input
        if "(0 rows)" in srv.psql(f"SELECT 1 FROM pg_database WHERE datname = '{name}';"):  # nosec B608
            srv.psql(f"CREATE DATABASE {name};")
    return srv


def sqlalchemy_uri(srv, database: str, scheme: str) -> str:
    uri = srv.get_uri(database)  # postgresql://postgres:@/db?host=/socket or postgresql://postgres:@host:port/db
    return scheme + uri[len("postgresql"):]


class Supervisor:
    """Starts the platform's processes, restarts them if they exit, and stops them on request."""

    def __init__(self, env: dict, logs: Path):
        self.env, self.logs = env, logs
        self.specs: dict[str, list[str]] = {}
        self.procs: dict[str, subprocess.Popen] = {}
        self.restarts: dict[str, int] = {}
        self.stopping = threading.Event()

    def add(self, name: str, args: list[str]) -> None:
        self.specs[name] = [sys.executable, *args]
        self._spawn(name)

    def _spawn(self, name: str) -> None:
        log = open(self.logs / f"{name}.log", "ab", buffering=0)  # noqa: SIM115 — owned by the child
        self.procs[name] = subprocess.Popen(  # nosec B603 — fixed arguments
            self.specs[name], cwd=BACKEND_DIR, env=self.env, stdin=subprocess.DEVNULL, stdout=log,
            stderr=subprocess.STDOUT, creationflags=NO_WINDOW)

    def watch(self) -> None:
        while not self.stopping.wait(2):
            for name, p in list(self.procs.items()):
                if p.poll() is not None and not self.stopping.is_set():
                    n = self.restarts.get(name, 0) + 1
                    self.restarts[name] = n
                    if n > 5:
                        emit("error", message=f"{name} stopped repeatedly; see logs/{name}.log")
                        del self.procs[name]
                        continue
                    emit("status", message=f"restarting {name} (exit code {p.returncode})")
                    self._spawn(name)

    def stop(self) -> None:
        self.stopping.set()
        for p in self.procs.values():
            if p.poll() is None:
                p.terminate()
        deadline = time.monotonic() + 15
        for p in self.procs.values():
            try:
                p.wait(max(0.1, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                p.kill()


def wait_http(url: str, timeout: float, proc: subprocess.Popen | None = None) -> None:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if proc is not None and proc.poll() is not None:
            raise RuntimeError(f"process exited with code {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=2) as r:  # nosec B310 — loopback URL built here
                if r.status == 200:
                    return
        except OSError:
            pass
        time.sleep(0.3)
    raise TimeoutError(url)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", required=True, type=Path)
    ap.add_argument("--api-port", required=True, type=int)
    ap.add_argument("--web-origin", default="http://127.0.0.1:3000")
    a = ap.parse_args(argv)

    data = a.data_dir.expanduser().resolve()
    logs = data / "logs"
    for sub in ("storage", "models", "training", "outbox", "logs"):
        (data / sub).mkdir(parents=True, exist_ok=True)

    emit("status", message="Starting the database")
    try:
        pg = start_postgres(data)
    except Exception as e:  # noqa: BLE001 — reported to the shell
        emit("error", message=f"The database could not start: {e}")
        return 1

    import pgserver

    pg_bin = Path(pgserver.__file__).parent / "pginstall" / "bin"  # pg_dump/pg_restore for `app.cli backup`
    env = dict(os.environ)
    env["PATH"] = str(pg_bin) + os.pathsep + env.get("PATH", "")
    env.update({
        "PYTHONPATH": str(BACKEND_DIR),
        "PYTHONUNBUFFERED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "SCRIPTORIUM_ENVIRONMENT": "desktop",
        "SCRIPTORIUM_SECRET_KEY": secret_key(data),
        "SCRIPTORIUM_DATABASE_URL": sqlalchemy_uri(pg, "scriptorium", "postgresql+psycopg"),
        "SCRIPTORIUM_CELERY_BROKER_URL": sqlalchemy_uri(pg, "scriptorium_queue", "sqla+postgresql+psycopg"),
        "SCRIPTORIUM_CELERY_RESULT_BACKEND": sqlalchemy_uri(pg, "scriptorium_queue", "db+postgresql+psycopg"),
        "SCRIPTORIUM_THROTTLE_BACKEND": "memory",
        "SCRIPTORIUM_REDIS_URL": "",
        "SCRIPTORIUM_STORAGE_BACKEND": "local",
        "SCRIPTORIUM_STORAGE_LOCAL_ROOT": str(data / "storage"),
        "SCRIPTORIUM_MODEL_DIR": str(data / "models"),
        "SCRIPTORIUM_TRAINING_DIR": str(data / "training"),
        "SCRIPTORIUM_MAIL_BACKEND": "file",
        "SCRIPTORIUM_MAIL_OUTBOX_DIR": str(data / "outbox"),
        "SCRIPTORIUM_MALWARE_SCANNER": "none",
        "SCRIPTORIUM_PUBLIC_BASE_URL": a.web_origin,
        "SCRIPTORIUM_CORS_ORIGINS": json.dumps([a.web_origin]),
        "SCRIPTORIUM_COOKIE_SECURE": "false",
        "SCRIPTORIUM_ALLOW_SELF_REGISTRATION": "true",
        "SCRIPTORIUM_RECOGNITION_DEVICE": os.environ.get("SCRIPTORIUM_RECOGNITION_DEVICE", "cpu"),
    })

    emit("status", message="Updating the database schema")
    mig = subprocess.run(  # nosec B603
        [sys.executable, "-m", "alembic", "-c", str(BACKEND_DIR / "alembic.ini"), "upgrade", "head"],
        cwd=BACKEND_DIR, env=env, capture_output=True, text=True, creationflags=NO_WINDOW)
    (logs / "migrations.log").write_text(mig.stdout + mig.stderr, encoding="utf-8")
    if mig.returncode != 0:
        emit("error", message="The database schema could not be updated; see logs/migrations.log")
        pg.cleanup()
        return 1

    # Kraken's default baseline segmenter ships with Kraken itself; register it (idempotent).
    seg = subprocess.run(  # nosec B603
        [sys.executable, "-m", "app.cli", "register-bundled"], cwd=BACKEND_DIR, env=env, capture_output=True,
        text=True, creationflags=NO_WINDOW)
    if seg.returncode != 0:
        (logs / "segmenter.log").write_text(seg.stdout + seg.stderr, encoding="utf-8")
        emit("status", message="Kraken's default segmenter could not be registered; see logs/segmenter.log")

    # Create the queue and result tables once, before several workers race to create them.
    prep = subprocess.run(  # nosec B603
        [sys.executable, "-c", _PREPARE_QUEUE], cwd=BACKEND_DIR, env=env, capture_output=True, text=True,
        creationflags=NO_WINDOW)
    if prep.returncode != 0:
        (logs / "queue.log").write_text(prep.stdout + prep.stderr, encoding="utf-8")
        emit("error", message="The task queue could not be prepared; see logs/queue.log")
        pg.cleanup()
        return 1

    sup = Supervisor(env, logs)
    celery = ["-m", "celery", "-A", "app.worker.celery_app"]
    worker = ["worker", "--pool", "solo", "--loglevel", "INFO", "--without-mingle", "--without-gossip"]
    emit("status", message="Starting the services")
    sup.add("api", ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(a.api_port),
                    "--no-server-header", "--log-level", "info"])
    sup.add("worker-recognition", [*celery, *worker, "-Q", "default,recognition", "-n", "recognition@desktop"])
    sup.add("worker-models", [*celery, *worker, "-Q", "models", "-n", "models@desktop"])
    sup.add("worker-training", [*celery, *worker, "-Q", "training", "-n", "training@desktop"])
    sup.add("scheduler", [*celery, "beat", "--loglevel", "INFO", "-s", str(data / "celerybeat-schedule")])

    api = f"http://127.0.0.1:{a.api_port}"
    try:
        wait_http(api + "/api/health/live", 120, sup.procs["api"])
    except Exception as e:  # noqa: BLE001
        emit("error", message=f"The API did not start ({e}); see logs/api.log")
        sup.stop()
        pg.cleanup()
        return 1
    emit("ready", api=api, data_dir=str(data))

    done = threading.Event()

    def _stdin_closed() -> None:  # the shell closes our stdin (or exits) to stop the platform
        try:
            while sys.stdin.readline():
                pass
        except (OSError, ValueError):
            pass
        done.set()

    threading.Thread(target=_stdin_closed, daemon=True).start()
    threading.Thread(target=sup.watch, daemon=True).start()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, lambda *_: done.set())
        except (ValueError, OSError):
            pass
    while not done.wait(1):
        pass

    sup.stop()
    pg.cleanup()
    emit("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
