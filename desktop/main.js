const { app, BrowserWindow, shell } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const net = require("net");
const path = require("path");

let mainWindow = null;
let backendProc = null;

function findFreePort(startPort = 18765) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.unref();
    server.on("error", () => resolve(findFreePort(startPort + 1)));
    server.listen(startPort, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function resolvePaths() {
  const isPackaged = app.isPackaged;
  const rootDir = isPackaged ? process.resourcesPath : path.resolve(__dirname, "..");
  const backendDir = path.join(rootDir, "backend");
  const dataDir = path.join(app.getPath("userData"), "data");
  return { rootDir, backendDir, dataDir };
}

function resolvePythonExecutable(backendDir) {
  if (process.env.CUTSCRIPT_PYTHON && fs.existsSync(process.env.CUTSCRIPT_PYTHON)) {
    return process.env.CUTSCRIPT_PYTHON;
  }
  const venvWin = path.join(backendDir, ".venv", "Scripts", "python.exe");
  if (fs.existsSync(venvWin)) return venvWin;
  const venvUnix = path.join(backendDir, ".venv", "bin", "python");
  if (fs.existsSync(venvUnix)) return venvUnix;
  if (process.env.CONDA_PREFIX) {
    const condaWin = path.join(process.env.CONDA_PREFIX, "python.exe");
    if (fs.existsSync(condaWin)) return condaWin;
    const condaUnix = path.join(process.env.CONDA_PREFIX, "bin", "python");
    if (fs.existsSync(condaUnix)) return condaUnix;
  }
  return process.platform === "win32" ? "python" : "python3";
}

function waitForHealth(url, timeoutMs = 25000) {
  const started = Date.now();
  return new Promise((resolve, reject) => {
    const ping = () => {
      const req = http.get(url, (res) => {
        res.resume();
        if (res.statusCode === 200) return resolve();
        retry();
      });
      req.on("error", retry);
      req.setTimeout(1500, () => {
        req.destroy();
        retry();
      });
    };
    const retry = () => {
      if (Date.now() - started > timeoutMs) {
        return reject(new Error("CutScript backend timed out starting."));
      }
      setTimeout(ping, 350);
    };
    ping();
  });
}

async function startBackend(port) {
  const { backendDir, dataDir } = resolvePaths();
  fs.mkdirSync(dataDir, { recursive: true });
  const pyExe = resolvePythonExecutable(backendDir);

  backendProc = spawn(
    pyExe,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(port)],
    {
      cwd: backendDir,
      env: {
        ...process.env,
        CUTSCRIPT_DATA_DIR: dataDir,
        PYTHONUNBUFFERED: "1",
      },
      stdio: "pipe",
    }
  );

  backendProc.stderr.on("data", (chunk) => {
    process.stderr.write(`[CutScript Backend] ${chunk}`);
  });

  await waitForHealth(`http://127.0.0.1:${port}/api/health`);
}

function stopBackend() {
  if (backendProc && !backendProc.killed) {
    backendProc.kill();
    backendProc = null;
  }
}

async function createWindow() {
  const devUrl = process.env.CUTSCRIPT_DEV_URL;
  let targetUrl = devUrl;

  if (!targetUrl) {
    const port = await findFreePort();
    await startBackend(port);
    targetUrl = `http://127.0.0.1:${port}`;
  }

  mainWindow = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1080,
    minHeight: 680,
    title: "CutScript — Local Rough-Cut Studio",
    backgroundColor: "#111214",
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  await mainWindow.loadURL(targetUrl);
  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(createWindow).catch((err) => {
  console.error("Failed to launch CutScript Desktop:", err);
  stopBackend();
  app.quit();
});

app.on("window-all-closed", () => {
  stopBackend();
  if (process.platform !== "darwin") app.quit();
});

app.on("before-quit", stopBackend);
