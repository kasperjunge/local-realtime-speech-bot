import { app, BrowserWindow } from "electron";
import { join } from "path";
import { spawn, ChildProcess } from "child_process";

let mainWindow: BrowserWindow | null = null;
let pythonProcess: ChildProcess | null = null;

const BACKEND_URL = "http://localhost:8765";

function spawnBackend(): void {
  const backendDir = join(__dirname, "..", "..", "..", "backend");
  pythonProcess = spawn("uv", ["run", "python", "-m", "bot.main"], {
    cwd: backendDir,
    stdio: ["ignore", "pipe", "pipe"],
  });

  pythonProcess.stdout?.on("data", (data: Buffer) => {
    console.log(`[backend] ${data.toString().trim()}`);
  });

  pythonProcess.stderr?.on("data", (data: Buffer) => {
    console.error(`[backend] ${data.toString().trim()}`);
  });

  pythonProcess.on("exit", (code) => {
    console.log(`Backend exited with code ${code}`);
    pythonProcess = null;
  });
}

async function waitForBackend(
  maxRetries = 60,
  delayMs = 1000,
): Promise<boolean> {
  for (let i = 0; i < maxRetries; i++) {
    try {
      const response = await fetch(`${BACKEND_URL}/health`);
      if (response.ok) {
        console.log("Backend is ready");
        return true;
      }
    } catch {
      // Not ready yet
    }
    await new Promise((r) => setTimeout(r, delayMs));
  }
  console.error("Backend failed to start");
  return false;
}

function createWindow(): void {
  mainWindow = new BrowserWindow({
    width: 500,
    height: 700,
    minWidth: 400,
    minHeight: 500,
    webPreferences: {
      preload: join(__dirname, "..", "preload", "index.js"),
      contextIsolation: true,
      nodeIntegration: false,
    },
    titleBarStyle: "hiddenInset",
    title: "Danish Speech Bot",
  });

  if (process.env.ELECTRON_RENDERER_URL) {
    mainWindow.loadURL(process.env.ELECTRON_RENDERER_URL);
  } else {
    mainWindow.loadFile(
      join(__dirname, "..", "renderer", "index.html"),
    );
  }
}

app.whenReady().then(async () => {
  spawnBackend();
  await waitForBackend();
  createWindow();
});

app.on("window-all-closed", () => {
  app.quit();
});

app.on("before-quit", () => {
  if (pythonProcess) {
    pythonProcess.kill("SIGTERM");
    pythonProcess = null;
  }
});
