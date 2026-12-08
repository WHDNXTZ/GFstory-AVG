const { app, BrowserWindow, ipcMain, Menu, net, protocol, session, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const gameRoot = path.resolve(__dirname, '../game');
const origin = 'archive://game';
protocol.registerSchemesAsPrivileged([
  {
    scheme: 'archive',
    privileges: {
      standard: true,
      secure: true,
      supportFetchAPI: true,
      stream: true,
      corsEnabled: true,
    },
  },
]);
app.setAppUserModelId('GFStory.FrontlineArchive');
app.setPath(
  'userData',
  app.commandLine.getSwitchValue('user-data-dir') || path.join(app.getPath('appData'), 'GFStoryArchive')
);
app.commandLine.appendSwitch('disable-background-networking');
app.commandLine.appendSwitch('disable-component-update');
app.commandLine.appendSwitch('lang', 'zh-CN');

let window;
const profilePath = path.join(app.getPath('userData'), 'profile.json');
function readProfile() {
  for (const candidate of [profilePath, profilePath + '.bak']) {
    try {
      const data = JSON.parse(fs.readFileSync(candidate, 'utf8'));
      if (data.version === 1 && Array.isArray(data.slots)) {
        return { data, recovered: candidate !== profilePath };
      }
    } catch (error) {
      if (error.code && error.code !== 'ENOENT') throw error;
    }
  }
  return { data: null, recovered: false };
}
function saveProfile(data) {
  if (!data || data.version !== 1 || !Array.isArray(data.slots) || data.slots.length !== 6) {
    throw new Error('无效的存档格式');
  }
  const json = JSON.stringify(data);
  if (Buffer.byteLength(json) > 4 * 1024 * 1024) throw new Error('存档超出大小限制');
  const previous = readProfile();
  fs.mkdirSync(path.dirname(profilePath), { recursive: true });
  const fd = fs.openSync(profilePath + '.tmp', 'w');
  try {
    fs.writeFileSync(fd, json, 'utf8');
    fs.fsyncSync(fd);
  } finally {
    fs.closeSync(fd);
  }
  if (previous.data && !previous.recovered) {
    fs.copyFileSync(profilePath, profilePath + '.bak.tmp');
    fs.renameSync(profilePath + '.bak.tmp', profilePath + '.bak');
  }
  fs.renameSync(profilePath + '.tmp', profilePath);
  return true;
}

function installProtocol() {
  const localSession = session.defaultSession;
  localSession.setPermissionRequestHandler((_wc, _permission, done) => done(false));
  localSession.setPermissionCheckHandler(() => false);
  localSession.webRequest.onBeforeRequest(
    { urls: ['http://*/*', 'https://*/*', 'ws://*/*', 'wss://*/*'] },
    (_details, done) => done({ cancel: true })
  );
  protocol.handle('archive', async (request) => {
    const url = new URL(request.url);
    if (url.host !== 'game' || !['GET', 'HEAD'].includes(request.method))
      return new Response(null, { status: 403 });
    try {
      const rel = decodeURIComponent(url.pathname).replace(/^\/+/, '') || 'index.html';
      const target = path.resolve(gameRoot, rel);
      if (!target.startsWith(gameRoot + path.sep) || !fs.statSync(target).isFile()) {
        return new Response(null, { status: 404 });
      }
      return await net.fetch(pathToFileURL(target).href, {
        method: request.method,
        headers: request.headers,
      });
    } catch {
      return new Response(null, { status: 404 });
    }
  });
}
function openWindow() {
  Menu.setApplicationMenu(null);
  window = new BrowserWindow({
    title: '前线回响 · GFStory',
    width: 1440,
    height: 900,
    minWidth: 820,
    minHeight: 550,
    backgroundColor: '#000000',
    frame: false,
    show: false,
    icon: path.join(gameRoot, 'icon.ico'),
    webPreferences: {
      preload: path.join(__dirname, 'preload.cjs'),
      sandbox: true,
      offscreen: app.commandLine.hasSwitch('headless'),
      backgroundThrottling: !app.commandLine.hasSwitch('headless'),
      contextIsolation: true,
      nodeIntegration: false,
      spellcheck: false,
    },
  });
  window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
  window.webContents.on('will-navigate', (event, url) => {
    if (url !== origin + '/index.html') event.preventDefault();
  });
  window.once('ready-to-show', () => {
    if (!app.commandLine.hasSwitch('headless')) window.show();
  });
  window.on('closed', () => {
    window = null;
  });
  window.loadURL(origin + '/index.html');
}
function trusted(event) {
  if (!window || event.sender !== window.webContents || event.senderFrame?.url !== origin + '/index.html') {
    throw new Error('无效的游戏窗口');
  }
}
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (window?.isMinimized()) window.restore();
    window?.focus();
  });
  app.whenReady().then(() => {
    installProtocol();
    ipcMain.handle('profile:read', (event) => {
      trusted(event);
      return readProfile();
    });
    ipcMain.handle('profile:write', (event, data) => {
      trusted(event);
      return saveProfile(data);
    });
    ipcMain.on('profile:flush', (event, data) => {
      try {
        trusted(event);
        event.returnValue = saveProfile(data);
      } catch {
        event.returnValue = false;
      }
    });
    ipcMain.handle('window:action', (event, action) => {
      trusted(event);
      if (action === 'notices') shell.showItemInFolder(path.join(__dirname, '..', 'THIRD_PARTY_NOTICES.md'));
      if (action === 'full') window.setFullScreen(!window.isFullScreen());
      if (action === 'min') window.minimize();
      if (action === 'max') window.isMaximized() ? window.unmaximize() : window.maximize();
      if (action === 'close') window.close();
    });
    openWindow();
  });
  app.on('window-all-closed', () => app.quit());
}
