// SCRIPTORIUM Desktop — Electron shell.
//
// Starts the bundled runtime (Python launcher → embedded PostgreSQL, API, workers; Next.js server),
// shows the interface in a window, and stops everything when the window closes. All services listen
// on 127.0.0.1 only. See docs/desktop.md.
"use strict";

const { app, BrowserWindow, Menu, dialog, shell } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const http = require("node:http");
const net = require("node:net");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");

const PRODUCT = "SCRIPTORIUM";
const DOCS = "https://github.com/SeanMedeiros/scriptorium/blob/main/docs/desktop.md";
const ISSUES = "https://github.com/SeanMedeiros/scriptorium/issues";
const SELFTEST = process.argv.includes("--selftest");
const WIN = process.platform === "win32";

// Resources: packaged app → process.resourcesPath; development → desktop/build.
const RES = app.isPackaged ? process.resourcesPath : path.join(__dirname, "build");
const PYTHON = WIN ? path.join(RES, "python", "python.exe") : path.join(RES, "python", "bin", "python3");
const BACKEND = path.join(RES, "backend");
const WEB = path.join(RES, "web");

let splash = null;
let win = null;
let runtime = null; // Python launcher
let web = null; // Next.js server
let quitting = false;
let webOrigin = null;

// ---------------------------------------------------------------- data folder

function defaultDataDir() {
  if (process.env.SCRIPTORIUM_DATA_DIR) return process.env.SCRIPTORIUM_DATA_DIR;
  if (WIN) return path.join(process.env.LOCALAPPDATA || app.getPath("userData"), PRODUCT, "data");
  if (process.platform === "darwin") return path.join(app.getPath("userData"), "data");
  return path.join(process.env.XDG_DATA_HOME || path.join(os.homedir(), ".local", "share"), "scriptorium");
}

const settingsFile = () => path.join(app.getPath("userData"), "desktop-settings.json");

function readSettings() {
  try {
    return JSON.parse(fs.readFileSync(settingsFile(), "utf8"));
  } catch {
    return {};
  }
}

function writeSettings(s) {
  fs.mkdirSync(path.dirname(settingsFile()), { recursive: true });
  fs.writeFileSync(settingsFile(), JSON.stringify(s, null, 2));
}

const dataDir = () => readSettings().dataDir || defaultDataDir();
const logsDir = () => path.join(dataDir(), "logs");

// ---------------------------------------------------------------- helpers

function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on("error", reject);
    srv.listen(0, "127.0.0.1", () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

function waitHttp(url, timeoutMs) {
  const end = Date.now() + timeoutMs;
  return new Promise((resolve, reject) => {
    const attempt = () => {
      const req = http.get(url, (res) => {
        res.resume();
        resolve(res.statusCode);
      });
      req.on("error", () => {
        if (Date.now() > end) reject(new Error(`no response from ${url}`));
        else setTimeout(attempt, 300);
      });
      req.setTimeout(3000, () => req.destroy());
    };
    attempt();
  });
}

function status(message) {
  if (splash && !splash.isDestroyed()) {
    splash.webContents.executeJavaScript(`window.setStatus(${JSON.stringify(message)})`).catch(() => {});
  }
  if (SELFTEST) console.log(`[status] ${message}`);
}

async function fail(message) {
  if (SELFTEST) {
    console.error(`[error] ${message}`);
    await shutdown();
    app.exit(1);
    return;
  }
  if (splash && !splash.isDestroyed()) splash.hide();
  const { response } = await dialog.showMessageBox({
    type: "error",
    title: PRODUCT,
    message: `${PRODUCT} could not start`,
    detail: `${message}\n\nThe log files are in ${logsDir()}.`,
    buttons: ["Open logs folder", "Quit"],
    defaultId: 1,
  });
  if (response === 0) await shell.openPath(logsDir());
  await shutdown();
  app.exit(1);
}

// ---------------------------------------------------------------- runtime

function startRuntime(apiPort) {
  return new Promise((resolve, reject) => {
    if (!fs.existsSync(PYTHON)) {
      reject(new Error(`The bundled runtime is missing (${PYTHON}). Reinstall ${PRODUCT}.`));
      return;
    }
    fs.mkdirSync(logsDir(), { recursive: true });
    const env = {
      ...process.env,
      PYTHONPATH: BACKEND,
      PYTHONDONTWRITEBYTECODE: "1",
      PYTHONUNBUFFERED: "1",
      PYTHONUTF8: "1",
    };
    delete env.PYTHONHOME;
    runtime = spawn(
      PYTHON,
      ["-m", "app.desktop", "--data-dir", dataDir(), "--api-port", String(apiPort), "--web-origin", webOrigin],
      { cwd: BACKEND, env, stdio: ["pipe", "pipe", "pipe"], windowsHide: true },
    );
    const errLog = fs.createWriteStream(path.join(logsDir(), "launcher.log"), { flags: "a" });
    runtime.stderr.pipe(errLog);
    let ready = false;
    readline.createInterface({ input: runtime.stdout }).on("line", (line) => {
      let ev;
      try {
        ev = JSON.parse(line);
      } catch {
        errLog.write(line + "\n");
        return;
      }
      if (ev.event === "status") status(ev.message);
      else if (ev.event === "ready") {
        ready = true;
        resolve(ev.api);
      } else if (ev.event === "error") {
        if (!ready) reject(new Error(ev.message));
        else if (win) dialog.showMessageBox(win, { type: "warning", title: PRODUCT, message: ev.message });
      }
    });
    runtime.on("exit", (code) => {
      runtime = null;
      if (!ready) reject(new Error(`The runtime stopped during start-up (exit code ${code}); see launcher.log.`));
      else if (!quitting) fail(`The ${PRODUCT} services stopped unexpectedly (exit code ${code}).`);
    });
  });
}

function startWeb(webPort, api) {
  const out = fs.createWriteStream(path.join(logsDir(), "web.log"), { flags: "a" });
  web = spawn(process.execPath, [path.join(WEB, "server.js")], {
    cwd: WEB,
    env: {
      ...process.env,
      ELECTRON_RUN_AS_NODE: "1",
      NODE_ENV: "production",
      NEXT_TELEMETRY_DISABLED: "1",
      PORT: String(webPort),
      HOSTNAME: "127.0.0.1",
      SCRIPTORIUM_API_ORIGIN: api,
    },
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
  web.stdout.pipe(out);
  web.stderr.pipe(out);
  web.on("exit", (code) => {
    web = null;
    if (!quitting) fail(`The interface server stopped unexpectedly (exit code ${code}); see web.log.`);
  });
  return waitHttp(`${webOrigin}/login`, 60000);
}

function shutdown() {
  quitting = true;
  const waits = [];
  if (web) {
    waits.push(new Promise((r) => web.once("exit", r)));
    web.kill();
  }
  if (runtime) {
    // Closing stdin asks the launcher to stop the services and the database cleanly.
    waits.push(new Promise((r) => runtime.once("exit", r)));
    runtime.stdin.end();
    const proc = runtime;
    setTimeout(() => proc && proc.exitCode === null && proc.kill(), 30000);
  }
  return Promise.all(waits);
}

// ---------------------------------------------------------------- windows

function createSplash() {
  splash = new BrowserWindow({
    width: 460,
    height: 300,
    frame: false,
    resizable: false,
    show: !SELFTEST,
    backgroundColor: "#f7f5f0",
    webPreferences: { contextIsolation: true, sandbox: true },
  });
  splash.loadFile(path.join(__dirname, "splash.html"));
}

function createWindow() {
  win = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 680,
    show: false,
    title: PRODUCT,
    backgroundColor: "#f7f5f0",
    icon: path.join(__dirname, "assets", "icon-256.png"),
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false, spellcheck: false },
  });
  // Pages of the platform stay in the window; any other address opens in the default browser.
  const internal = (url) => url.startsWith(webOrigin + "/") || url === webOrigin;
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (internal(url)) return { action: "allow" };
    if (/^https?:/.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  win.webContents.on("will-navigate", (e, url) => {
    if (!internal(url)) {
      e.preventDefault();
      if (/^https?:/.test(url)) shell.openExternal(url);
    }
  });
  win.once("ready-to-show", () => {
    if (splash && !splash.isDestroyed()) splash.destroy();
    if (!SELFTEST) win.show();
  });
  win.on("closed", () => {
    win = null;
  });
  return win.loadURL(webOrigin);
}

function buildMenu() {
  const isMac = process.platform === "darwin";
  const template = [
    ...(isMac ? [{ role: "appMenu" }] : []),
    {
      label: "File",
      submenu: [
        { label: "Open Data Folder", click: () => shell.openPath(dataDir()) },
        { label: "Open Logs Folder", click: () => shell.openPath(logsDir()) },
        { type: "separator" },
        { label: "Change Data Folder…", click: changeDataFolder },
        { type: "separator" },
        isMac ? { role: "close" } : { role: "quit" },
      ],
    },
    { role: "editMenu" },
    {
      label: "View",
      submenu: [
        { role: "reload" },
        { type: "separator" },
        { role: "resetZoom" },
        { role: "zoomIn" },
        { role: "zoomOut" },
        { type: "separator" },
        { role: "togglefullscreen" },
        ...(app.isPackaged ? [] : [{ role: "toggleDevTools" }]),
      ],
    },
    { role: "windowMenu" },
    {
      role: "help",
      submenu: [
        { label: "Desktop Guide", click: () => shell.openExternal(DOCS) },
        { label: "Report a Problem", click: () => shell.openExternal(ISSUES) },
        { type: "separator" },
        {
          label: `About ${PRODUCT}`,
          click: () =>
            dialog.showMessageBox(win, {
              type: "info",
              title: PRODUCT,
              message: `${PRODUCT} Desktop ${app.getVersion()}`,
              detail:
                "Historical Document Intelligence Platform.\nApache License 2.0 · doi:10.5281/zenodo.24371825\n\n" +
                `Data folder: ${dataDir()}`,
            }),
        },
      ],
    },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

async function changeDataFolder() {
  const { canceled, filePaths } = await dialog.showOpenDialog(win, {
    title: "Choose the folder for SCRIPTORIUM data",
    properties: ["openDirectory", "createDirectory"],
  });
  if (canceled || !filePaths.length) return;
  const { response } = await dialog.showMessageBox(win, {
    type: "question",
    title: PRODUCT,
    message: "Use this folder from the next start?",
    detail:
      `${filePaths[0]}\n\nExisting data is not moved. To keep your work, quit ${PRODUCT} and copy the current ` +
      `folder (${dataDir()}) there first.`,
    buttons: ["Use folder and restart", "Cancel"],
    defaultId: 0,
  });
  if (response !== 0) return;
  writeSettings({ ...readSettings(), dataDir: filePaths[0] });
  await shutdown();
  app.relaunch();
  app.exit(0);
}

// ---------------------------------------------------------------- start-up

async function start() {
  buildMenu();
  createSplash();
  try {
    const [apiPort, webPort] = [await freePort(), await freePort()];
    webOrigin = `http://127.0.0.1:${webPort}`;
    status("Starting");
    const api = await startRuntime(apiPort);
    status("Opening the interface");
    await startWeb(webPort, api);
    await createWindow();
    if (SELFTEST) {
      // Wait until the client-side redirect (to /login on a fresh start) has rendered a form.
      const end = Date.now() + 30000;
      let ok = false;
      while (!ok && Date.now() < end) {
        await new Promise((r) => setTimeout(r, 500));
        ok = await win.webContents.executeJavaScript("!!document.querySelector('form, main')").catch(() => false);
      }
      const title = await win.webContents.executeJavaScript("document.title");
      console.log(`[selftest] window loaded: ${title} ${win.webContents.getURL()} (rendered: ${ok})`);
      const shot = process.argv.find((a) => a.startsWith("--selftest-shot="));
      if (shot) {
        await new Promise((r) => setTimeout(r, 1500));
        fs.writeFileSync(shot.split("=")[1], (await win.webContents.capturePage()).toPNG());
      }
      if (!ok) {
        await fail("The interface did not render.");
        return;
      }
      await shutdown();
      console.log("[selftest] passed");
      app.exit(0);
    }
  } catch (e) {
    await fail(e.message || String(e));
  }
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (win) {
      if (win.isMinimized()) win.restore();
      win.focus();
    }
  });
  app.whenReady().then(start);
  app.on("window-all-closed", () => app.quit());
  app.on("before-quit", (e) => {
    if (quitting) return;
    e.preventDefault();
    if (splash && !splash.isDestroyed()) splash.destroy();
    shutdown().then(() => app.exit(0));
  });
}
