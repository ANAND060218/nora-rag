/**
 * NORA - Preload Script
 * Secure bridge between main and renderer processes
 */

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
    // Window controls
    windowMinimize: () => ipcRenderer.invoke('window-minimize'),
    windowMaximize: () => ipcRenderer.invoke('window-maximize'),
    windowClose: () => ipcRenderer.invoke('window-close'),

    // Folder selection
    selectFolder: () => ipcRenderer.invoke('select-folder'),

    // API requests
    apiRequest: (options) => ipcRenderer.invoke('api-request', options),

    // Setup - launch main after first-run
    launchMain: () => ipcRenderer.invoke('launch-main')
});
