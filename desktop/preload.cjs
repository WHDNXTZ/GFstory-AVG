const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld(
  'archiveDesktop',
  Object.freeze({
    read: () => ipcRenderer.invoke('profile:read'),
    write: (data) => ipcRenderer.invoke('profile:write', data),
    flush: (data) => ipcRenderer.sendSync('profile:flush', data),
    windowAction: (action) => ipcRenderer.invoke('window:action', action),
  })
);
