/**
 * NORA - Electron Main Process
 * Handles window management, backend communication, and first-run setup
 * Cross-platform support: Windows, Linux, macOS
 */

const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const http = require('http');
const fs = require('fs');
const os = require('os');

let mainWindow;
let backendProcess;
let backendStartedByUs = false;

// Backend URL
const BACKEND_URL = 'http://127.0.0.1:8000';

// Get app data directory (cross-platform)
function getAppDataPath() {
    switch (process.platform) {
        case 'win32':
            return path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local'), 'NORA');
        case 'darwin':
            return path.join(os.homedir(), 'Library', 'Application Support', 'NORA');
        default:
            return path.join(process.env.XDG_DATA_HOME || path.join(os.homedir(), '.local', 'share'), 'NORA');
    }
}

// Check if first-run setup is needed
function needsSetup() {
    // First check for bundled models in app resources (packaged app)
    if (app.isPackaged) {
        const bundledModels = path.join(process.resourcesPath, 'backend', 'models');
        if (fs.existsSync(bundledModels)) {
            // Bundled models exist - no setup needed
            console.log('Bundled models found, skipping setup');
            return false;
        }
    } else {
        // Development mode - check for local models folder
        const localModels = path.join(__dirname, '..', 'backend', 'models');
        if (fs.existsSync(localModels) && fs.readdirSync(localModels).length > 0) {
            console.log('Local models found, skipping setup');
            return false;
        }
    }

    // Fall back to checking user data directory
    const modelsStatusFile = path.join(getAppDataPath(), 'models', 'status.json');

    if (!fs.existsSync(modelsStatusFile)) {
        return true;
    }

    try {
        const status = JSON.parse(fs.readFileSync(modelsStatusFile, 'utf8'));
        // Check if all models are ready
        const allReady = ['sentence_transformers', 'clip', 'whisper'].every(
            key => status[key]?.status === 'ready' || status[key]?.status === 'downloaded'
        );
        return !allReady;
    } catch (e) {
        return true;
    }
}

function createWindow(showSetup = false) {
    mainWindow = new BrowserWindow({
        width: 1200,
        height: 800,
        minWidth: 900,
        minHeight: 600,
        frame: false, // Frameless for custom title bar
        transparent: false,
        backgroundColor: '#0a0a0f',
        webPreferences: {
            preload: path.join(__dirname, 'preload.js'),
            nodeIntegration: false,
            contextIsolation: true
        },
        icon: path.join(__dirname, 'assets', 'icon.png')
    });

    // Load setup or main page based on first-run check
    if (showSetup) {
        mainWindow.loadFile(path.join(__dirname, 'renderer', 'setup.html'));
    } else {
        mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));
    }

    // Open DevTools in development
    if (process.argv.includes('--dev')) {
        mainWindow.webContents.openDevTools();
    }

    mainWindow.on('closed', () => {
        mainWindow = null;
    });
}

// Check if backend is already running
function checkBackendRunning() {
    return new Promise((resolve) => {
        const req = http.get(BACKEND_URL, (res) => {
            resolve(true);
        });
        req.on('error', () => {
            resolve(false);
        });
        req.setTimeout(2000, () => {
            req.destroy();
            resolve(false);
        });
    });
}

// Get the Python executable path (cross-platform)
function getPythonPath() {
    // In packaged app, use bundled Python
    if (app.isPackaged) {
        const resourcesPath = process.resourcesPath;
        switch (process.platform) {
            case 'win32':
                return path.join(resourcesPath, 'backend', 'backend.exe');
            case 'darwin':
                return path.join(resourcesPath, 'backend', 'backend');
            default:
                return path.join(resourcesPath, 'backend', 'backend');
        }
    }
    // In development, use system Python
    return process.platform === 'win32' ? 'python' : 'python3';
}

// Get backend path
function getBackendPath() {
    if (app.isPackaged) {
        return path.join(process.resourcesPath, 'backend');
    }
    return path.join(__dirname, '..', 'backend');
}

async function startBackend() {
    // First check if backend is already running
    const isRunning = await checkBackendRunning();

    if (isRunning) {
        console.log('Backend already running on port 8000, skipping spawn');
        return;
    }

    console.log('Starting backend...');
    const backendPath = getBackendPath();
    const pythonPath = getPythonPath();

    if (app.isPackaged) {
        // Run the bundled executable
        backendProcess = spawn(pythonPath, [], {
            cwd: backendPath,
            shell: process.platform === 'win32'
        });
        
        backendStartedByUs = true;

        backendProcess.stdout.on('data', (data) => {
            console.log(`Backend: ${data}`);
        });

        backendProcess.stderr.on('data', (data) => {
            console.error(`Backend Error: ${data}`);
        });

        backendProcess.on('close', (code) => {
            console.log(`Backend process exited with code ${code}`);
            backendStartedByUs = false;
        });
    } else {
        // Development mode - do not auto start backend
        console.log('Development mode: Skipping backend auto-start so it can be run separately in the terminal.');
    }
}

// Window control handlers
ipcMain.handle('window-minimize', () => {
    mainWindow.minimize();
});

ipcMain.handle('window-maximize', () => {
    if (mainWindow.isMaximized()) {
        mainWindow.unmaximize();
    } else {
        mainWindow.maximize();
    }
});

ipcMain.handle('window-close', () => {
    mainWindow.close();
});

// Folder selection dialog
ipcMain.handle('select-folder', async () => {
    const result = await dialog.showOpenDialog(mainWindow, {
        properties: ['openDirectory'],
        title: 'Select Folder to Index'
    });

    if (result.canceled) {
        return null;
    }

    return result.filePaths[0];
});

// Launch main app (after setup complete)
ipcMain.handle('launch-main', () => {
    mainWindow.loadFile(path.join(__dirname, 'renderer', 'index.html'));
});

// Backend API proxy
ipcMain.handle('api-request', async (event, { method, endpoint, body }) => {
    const fetch = (await import('node-fetch')).default;

    try {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (body) {
            options.body = JSON.stringify(body);
        }

        const response = await fetch(`${BACKEND_URL}${endpoint}`, options);
        const data = await response.json();

        return { success: true, data };
    } catch (error) {
        return { success: false, error: error.message };
    }
});

app.whenReady().then(async () => {
    // Start backend first (will skip if already running)
    await startBackend();

    // Wait a bit for backend to start
    await new Promise(resolve => setTimeout(resolve, 2000));

    // Check if first-run setup is needed
    const showSetup = needsSetup();
    console.log(`First-run setup needed: ${showSetup}`);

    createWindow(showSetup);
});

app.on('window-all-closed', () => {
    // Only kill backend if we started it
    if (backendProcess && backendStartedByUs) {
        backendProcess.kill();
    }

    if (process.platform !== 'darwin') {
        app.quit();
    }
});

app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) {
        createWindow(needsSetup());
    }
});
