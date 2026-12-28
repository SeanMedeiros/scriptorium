"""Prepare the runtime bundled in SCRIPTORIUM Desktop, for the operating system it runs on.

Creates, under desktop/build/:

* python/   a relocatable CPython 3.12 (python-build-standalone, installed with uv) with PyTorch (CPU),
            Kraken, the backend's dependencies and an embedded PostgreSQL 16 (pgserver);
* backend/  the FastAPI application, Alembic migrations and configuration;
* web/      the Next.js interface built as a standalone Node.js server.

Requirements: uv (https://docs.astral.sh/uv/), Node.js 22 and npm. Run from any directory:

    python desktop/scripts/prepare.py [--skip-web] [--skip-python]
"""
from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess  # nosec B404
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = ROOT / "desktop"
BUILD = DESKTOP / "build"
PY_VERSION = "3.12"
TORCH = ["torch>=2.9,<=2.14", "torchvision"]
CPU_INDEX = "https://download.pytorch.org/whl/cpu"
EXTRA = ["pgserver==0.1.4"]
# Security: kraken 7.1.1 pins lightning==2.6.1 (CVE-2026-58659); 2.6.6 is installed over the pin.
LIGHTNING_FIX = "lightning==2.6.6"
WINDOWS = sys.platform == "win32"


def run(*cmd, cwd=None, env=None):
    print("+", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, check=True, shell=False)  # nosec B603


def python_exe(base: Path) -> Path:
    return base / "python.exe" if WINDOWS else base / "bin" / "python3"


def build_python() -> None:
    target = BUILD / "python"
    tmp = BUILD / "_python-install"
    shutil.rmtree(target, ignore_errors=True)
    shutil.rmtree(tmp, ignore_errors=True)
    run("uv", "python", "install", PY_VERSION, "--install-dir", tmp, "--no-bin")
    # uv creates the full-version directory plus a minor-version link to it; take the real directory
    installed = [p for p in tmp.iterdir() if re.match(r"cpython-\d+\.\d+\.\d+", p.name) and p.is_dir()]
    shutil.move(str(installed[0]), str(target))
    shutil.rmtree(tmp, ignore_errors=True)
    py = python_exe(target)

    pip = ["uv", "pip", "install", "--python", py, "--break-system-packages", "--no-cache"]
    if sys.platform != "darwin":  # Linux and Windows: CPU-only PyTorch (macOS wheels already are; MPS included)
        pip += ["--index-strategy", "unsafe-best-match", "--extra-index-url", CPU_INDEX]
    run(*pip, *TORCH)
    run(*pip, f"{ROOT / 'backend'}[worker]", *EXTRA)
    run("uv", "pip", "uninstall", "--python", py, "--break-system-packages", "scriptorium")
    run("uv", "pip", "install", "--python", py, "--break-system-packages", "--no-cache", "--no-deps", LIGHTNING_FIX)
    run(py, "-c", "import torch, kraken, pgserver; print('torch', torch.__version__)")
    prune(target)
    run(py, "-m", "compileall", "-q", "-j", "0", target / ("Lib" if WINDOWS else "lib"))


def prune(target: Path) -> None:
    """Remove files the runtime never uses (headers, CMake files, test suites of the standard library)."""
    lib = target / ("Lib" if WINDOWS else f"lib/python{PY_VERSION}")
    site = lib / "site-packages"
    remove = [lib / "test", lib / "idlelib", lib / "ensurepip", lib / "lib2to3" / "tests",
              site / "torch" / "include", site / "torch" / "share" / "cmake", site / "torch" / "test", target / "include"]
    remove += list(site.glob("*/tests")) + list(site.glob("*/*/tests"))
    keep = {"torch", "numpy", "scipy"}  # their test helpers are imported at run time
    freed = 0
    for p in remove:
        if not p.exists():
            continue
        rel = p.relative_to(site).parts if p.is_relative_to(site) else ()
        if rel and rel[0] in keep and "tests" in rel:
            continue
        freed += sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        shutil.rmtree(p, ignore_errors=True)
    for c in target.rglob("__pycache__"):
        shutil.rmtree(c, ignore_errors=True)
    print(f"pruned {freed / 1e6:.0f} MB", flush=True)


def copy_backend() -> None:
    target = BUILD / "backend"
    shutil.rmtree(target, ignore_errors=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache")
    shutil.copytree(ROOT / "backend" / "app", target / "app", ignore=ignore)
    shutil.copytree(ROOT / "backend" / "alembic", target / "alembic", ignore=ignore)
    shutil.copy2(ROOT / "backend" / "alembic.ini", target / "alembic.ini")
    for f in ("LICENSE", "NOTICE"):
        shutil.copy2(ROOT / f, target / f)
    py = python_exe(BUILD / "python")
    if py.exists():
        run(py, "-m", "compileall", "-q", "-j", "0", target)


def build_web() -> None:
    fe = ROOT / "frontend"
    npm = "npm.cmd" if WINDOWS else "npm"
    env = {**os.environ, "NEXT_TELEMETRY_DISABLED": "1", "NODE_ENV": "production"}
    run(npm, "ci", "--no-audit", "--no-fund", cwd=fe, env={**env, "NODE_ENV": "development"})
    run(npm, "run", "build", cwd=fe, env=env)
    target = BUILD / "web"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(fe / ".next" / "standalone", target, symlinks=False)
    shutil.copytree(fe / ".next" / "static", target / ".next" / "static")
    if (fe / "public").exists():
        shutil.copytree(fe / "public", target / "public")
    if not (target / "server.js").exists():
        raise SystemExit("Next.js standalone server.js not found")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-python", action="store_true")
    ap.add_argument("--skip-web", action="store_true")
    a = ap.parse_args()
    BUILD.mkdir(parents=True, exist_ok=True)
    print(f"Preparing SCRIPTORIUM Desktop runtime for {platform.system()} {platform.machine()}", flush=True)
    if not a.skip_python:
        build_python()
    copy_backend()
    if not a.skip_web:
        build_web()
    for d in ("python", "backend", "web"):
        p = BUILD / d
        if p.exists():
            size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink())
            print(f"{d:8s} {size / 1e6:8.0f} MB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
