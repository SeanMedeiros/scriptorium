# SCRIPTORIUM Desktop

SCRIPTORIUM Desktop runs the whole platform on one computer for a single researcher. It is the same
software as the server edition, with the same interface, recognition, editor, evaluation and
exports, packaged as an ordinary application for Windows, macOS and Linux. It works offline
after the recognition models are installed, and nothing needs to be configured.

| | Desktop | Server (Docker Compose) |
|---|---|---|
| Users | one researcher on one computer (more accounts possible, same computer) | many users, institutions, roles |
| Installation | double-click an installer | Docker Compose on a server |
| Database | embedded PostgreSQL 16, started with the application | PostgreSQL 16 service |
| Task queue | PostgreSQL | Redis |
| Malware scanning | not included (files come from your own computer) | ClamAV, fail-closed |
| E-mail | not sent; messages are written to the `outbox` folder | SMTP |
| Network | services listen on 127.0.0.1 only; Internet needed only to download models | institutional network, TLS |

## Download and install

Installers are attached to every [release](https://github.com/SeanMedeiros/scriptorium/releases)
from 0.2.0 onwards:

| System | File | Requirements |
|---|---|---|
| Windows 10 and 11 (64-bit) | `SCRIPTORIUM-<version>-win-x64.exe` | 8 GB RAM, 4 GB free disk |
| macOS 13 or later, Apple silicon (M1 and later) | `SCRIPTORIUM-<version>-mac-arm64.dmg` | 8 GB RAM, 4 GB free disk |
| Linux x86-64 (Ubuntu 22.04 or later, Debian 12, Fedora 38…) | `SCRIPTORIUM-<version>-linux-x86_64.AppImage` or `…-linux-amd64.deb` | 8 GB RAM, 4 GB free disk |

Intel Macs are not supported: PyTorch, which Kraken needs, no longer publishes builds for them.
Installers are about 700 MB because they contain Python, PyTorch, Kraken and PostgreSQL. Each
installer has its SHA-256 checksum in a `.sha256` file next to it.

The installers are **not code-signed** yet, so the operating system warns before the first start.

### Windows

Run the `.exe`. If SmartScreen shows *Windows protected your PC*, choose **More info → Run anyway**.
The installer asks for an installation folder (no administrator rights needed) and creates Start
menu and desktop shortcuts.

### macOS

Open the `.dmg` and drag **SCRIPTORIUM** to **Applications**. Because the app is not notarised by
Apple, macOS reports it as coming from an unidentified developer (or as damaged). Allow it once:

1. Open **Terminal** and run: `xattr -dr com.apple.quarantine /Applications/SCRIPTORIUM.app`
2. Open SCRIPTORIUM from Applications.

Alternatively, try to open it once, then go to **System Settings → Privacy & Security** and choose
**Open Anyway**.

### Linux

AppImage: make it executable and run it.

```bash
chmod +x SCRIPTORIUM-*-linux-x86_64.AppImage
./SCRIPTORIUM-*-linux-x86_64.AppImage
```

On Ubuntu 22.04 and later, AppImages need `libfuse2` (`sudo apt install libfuse2`). Alternatively
install the `.deb` package: `sudo apt install ./SCRIPTORIUM-*-linux-amd64.deb`.

## First start

1. Start SCRIPTORIUM. The first start prepares the database and takes up to a minute; later
   starts take a few seconds.
2. Choose **Create account**. The first account on the computer becomes its administrator.
3. Install a recognition model: *Models → Install from Zenodo*, then TraPrInq or CATMuS Medieval
   (about 150 MB each). This is the only step that needs the Internet.
4. Continue with [Getting started](getting-started.md) from step 3.

On a recent laptop, recognising a page takes about 30 to 60 seconds. The application uses the CPU;
no graphics card is needed.

## Where your data is

Everything you create (documents, transcriptions, models, the database and logs) is stored in one
folder:

| System | Default data folder |
|---|---|
| Windows | `%LOCALAPPDATA%\SCRIPTORIUM\data` |
| macOS | `~/Library/Application Support/SCRIPTORIUM/data` |
| Linux | `~/.local/share/scriptorium` |

*File → Open Data Folder* opens it. *File → Change Data Folder…* uses another folder (for example
on a larger disk) from the next start; copy the existing folder there first to keep your work.
Uninstalling the application does not delete this folder.

The folder contains:

| Path | Content |
|---|---|
| `postgres/` | the database |
| `storage/` | original uploads, page images, exports (content-addressed, write-once) |
| `models/` | installed recognition models |
| `training/` | training data and checkpoints |
| `logs/` | log files of every service (*File → Open Logs Folder*) |
| `outbox/` | e-mails the platform would have sent (password reset links) |
| `secret.key` | the key that signs sessions on this computer; keep it private |

### Backups

Quit SCRIPTORIUM and copy the whole data folder to a backup disk or a synchronised folder. To
restore, quit SCRIPTORIUM and copy the folder back. Do not copy it while the application runs: the
database files would be inconsistent.

### Forgotten password

Choose **Forgot your password?** on the sign-in page. The reset message is written to the `outbox`
folder instead of being sent; open the newest `.eml` file and follow the link.

## Moving to a server

The desktop and server editions use the same database schema and storage format. To move your
work to an institutional installation, ask its administrator to restore a backup made with the
platform's backup tool (see [Backup and recovery](backup-recovery.md)); `pg_dump` is included in
the desktop runtime.

## Troubleshooting

| Problem | What to do |
|---|---|
| *SCRIPTORIUM could not start* | Choose **Open logs folder**. `launcher.log` and `api.log` name the cause. Report it with these files if needed |
| The database does not start after a crash | Quit SCRIPTORIUM, make sure no `postgres` process is left in the task manager, start again |
| Recognition jobs stay *queued* | See `worker-recognition.log`. Restarting the application restarts the workers; interrupted jobs are re-queued automatically |
| Not enough memory | Close other applications; recognition of large pages needs about 2 GB |
| Antivirus quarantines files | Allow the installation folder; the bundled Python and PostgreSQL are flagged by some heuristics |

## How it works

The application is an [Electron](https://www.electronjs.org/) window around the same web interface
as the server edition. At start it runs, from the installation folder:

```mermaid
flowchart LR
  E[Electron window] --> N[Next.js interface server<br/>127.0.0.1]
  N --> A[FastAPI API<br/>127.0.0.1]
  L[Launcher<br/>python -m app.desktop] --> P[(Embedded PostgreSQL 16)]
  L --> A
  L --> W1[Recognition worker<br/>Kraken]
  L --> W2[Models worker]
  L --> W3[Training worker]
  L --> S[Scheduler]
  A & W1 & W2 & W3 --> P
```

* The launcher ([`backend/app/desktop.py`](../backend/app/desktop.py)) starts PostgreSQL from the
  data folder, applies migrations, registers Kraken's default segmenter and starts the services,
  restarting any that stop. Closing the window stops them and shuts the database down cleanly.
* The task queue uses PostgreSQL (Celery's SQLAlchemy transport) instead of Redis, and login
  throttling is kept in memory. Both are standard configuration options
  (`SCRIPTORIUM_CELERY_BROKER_URL`, `SCRIPTORIUM_THROTTLE_BACKEND`).
* All services bind to 127.0.0.1 on free ports chosen at start, so other computers cannot connect.
* The bundled runtime is a relocatable CPython 3.12 with CPU-only PyTorch, Kraken 7.1.1 and
  PostgreSQL 16 ([pgserver](https://pypi.org/project/pgserver/)).

## Building the installers

The [desktop workflow](../.github/workflows/desktop.yml) builds the installers on GitHub's Windows,
macOS and Linux runners. On each system it prepares the runtime, runs an end-to-end test against it
(account creation, TraPrInq download from Zenodo, real Kraken recognition, TEI and PAGE export),
packages the installers and starts the packaged application in self-test mode. Pushing a `v*` tag
attaches the installers to the release.

To build on your own computer (the installer is for the system you build on):

```bash
python desktop/scripts/prepare.py      # needs uv, Node.js 22 and npm; about 10 minutes
cd desktop
npm ci
npm start                              # run from the prepared runtime, without packaging
npx electron-builder --publish never   # installers in desktop/dist/
```

`python desktop/scripts/ci_smoke.py desktop/build/python/bin/python3 desktop/build/backend` runs
the end-to-end test against the prepared runtime (use `desktop\build\python\python.exe` on Windows).

## Limitations

* No code signing yet: see the installation notes above for the one-time permission each system
  asks for.
* No automatic updates: download the new installer from the releases page. The data folder is
  kept and migrated at the next start.
* No malware scanning: only open files you trust.
* GPU acceleration is not enabled in the desktop runtime.

---

[← Documentation index](README.md)
