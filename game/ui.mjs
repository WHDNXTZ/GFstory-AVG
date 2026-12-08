export const esc = (text) =>
  String(text ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])
  );
export const pad = (n) => String(n).padStart(2, '0');
export const fmt = (n) => n.toLocaleString('zh-CN');
export const art = (name, small = false) =>
  name ? (small ? 'thumbs/' : 'media/') + encodeURIComponent(name) : '';
export const bg = (file, small = false) => (file ? 'style="--art:url(\'' + art(file, small) + '\')"' : '');
export const img = (file, cls = '', small = false, alt = '', lazy = true) =>
  file
    ? '<img class="' +
      cls +
      '" src="' +
      art(file, small) +
      '" alt="' +
      esc(alt) +
      '" draggable="false"' +
      (lazy ? ' loading="lazy"' : '') +
      '>'
    : '';

const paths = {
  menu: 'M3 6h18M3 12h18M3 18h18',
  lock: 'M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3',
  arrow: 'M4 12h15m-6-6 6 6-6 6',
  back: 'm13 5-7 7 7 7',
  next: 'm9 5 7 7-7 7',
  chapter: 'M3 6h7l2 3h9v11H3z M3 6V4h7l2 2h8v3',
  saves: 'M4 3h14l3 3v15H3V3z M7 3v6h9V3 M7 21v-8h10v8',
  gallery: 'M3 4h18v16H3z M3 16l5-5 4 4 3-3 6 6 M16 8h.01',
  dolls: 'M2 5h20v14H2z M6 11a2 2 0 1 0 4 0 2 2 0 1 0-4 0 M5 16c1-3 6-3 7 0 M15 9h4m-4 4h4',
  settings: 'M4 6h6m4 0h6 M4 12h10m4 0h2 M4 18h2m4 0h10 M10 3v6m4 0V3 M14 9v6m4 0V9 M6 15v6m4 0v-6',
  volume: 'M3 10h4l5-4v12l-5-4H3z M15 9q4 3 0 6 M17 6q7 6 0 12',
  mute: 'M3 10h4l5-4v12l-5-4H3z M16 9l6 6m0-6-6 6',
  play: 'm7 4 13 8-13 8z',
  pause: 'M8 5v14m8-14v14',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18 M12 7v5l4 2',
  search: 'M10 3a7 7 0 1 0 0 14 7 7 0 1 0 0-14 M15 15l6 6',
  full: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  min: 'M5 12h14',
  max: 'M5 5h14v14H5z',
  close: 'm5 5 14 14m0-14L5 19',
  log: 'M3 5h18v13H9l-5 3v-3H3z M7 9h10m-10 4h7',
  check: 'm4 12 5 5L21 5',
  archive: 'M3 4h18v4H3z M5 8v12h14V8 M9 12h6',
  layers: 'm12 3 10 5-10 5L2 8z M3 12l9 5 9-5 M3 16l9 5 9-5',
  eye: 'M2 12q10-13 20 0-10 13-20 0z M12 9a3 3 0 1 0 0 6 3 3 0 1 0 0-6',
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  home: 'm3 11 9-8 9 8 M6 10v11h12V10',
  info: 'M12 3a9 9 0 1 0 .1 0z M12 11v6m0-10v1',
  plus: 'M12 5v14M5 12h14',
  trash: 'M4 7h16 M8 7V4h8v3 M6 7l1 14h10l1-14 M10 10v7m4-7v7',
};
export function icon(name, size = 20) {
  return (
    '<svg width="' +
    size +
    '" height="' +
    size +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
    paths[name] +
    '"/></svg>'
  );
}
export const act = (action, value = '') => 'data-act="' + action + '" data-value="' + esc(value) + '"';
export const iconButton = (action, name, label, value = '') =>
  '<button class="icon-btn" ' +
  act(action, value) +
  ' title="' +
  esc(label) +
  '" aria-label="' +
  esc(label) +
  '">' +
  icon(name) +
  '</button>';
export function button(action, label, name, kind = 'secondary', value = '') {
  return (
    '<button class="' +
    kind +
    '" ' +
    act(action, value) +
    '>' +
    (name ? icon(name, 17) : '') +
    esc(label) +
    '</button>'
  );
}
export const empty = (title, detail) =>
  '<div class="empty">' + icon('archive', 30) + '<h3>' + esc(title) + '</h3><p>' + esc(detail) + '</p></div>';
export const sectionTitle = (_en, zh, detail = '') =>
  '<div class="section-title"><h1>' + esc(zh) + '</h1>' +
  (detail ? '<div class="section-detail">' + detail + '</div>' : '') + '</div>';
export const date = (t) =>
  t
    ? new Intl.DateTimeFormat('zh-CN', {
        month: '2-digit',
        day: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      }).format(t)
    : '';
const nav = [
  ['chapters', '章节选择'],
  ['saves', '存档管理'],
  ['gallery', 'CG 相册'],
  ['dolls', '人形档案'],
];
export function header(view, muted, inStory = false) {
  const windowKeys = '<div class="window-keys">' + iconButton('min', 'min', '最小化') +
    iconButton('max', 'max', '最大化或还原') + iconButton('close', 'close', '关闭游戏') + '</div>';
  if (view === 'reader') return '';
  let back = '';
  if (view !== 'home') {
    back = '<button class="brand-return" ' + act(inStory ? 'back-reader' : 'home') + '>' +
      icon('back', 17) + (inStory ? '返回剧情' : '主界面') + '</button>';
  }
  return back + (view !== 'home' && !inStory ? '<nav>' + nav.map(([v,n]) =>
    '<button '+act('nav',v)+' class="'+(v===view?'active':'')+'">'+n+'</button>').join('')+'</nav>' : '') +
    '<div class="head-end">' + iconButton('mute', muted ? 'mute':'volume', muted?'开启声音':'静音') +
    iconButton('settings','settings','设置') + '<span class="head-sep"></span>' + windowKeys + '</div>';
}
export function homeView(_data, profile, lookup, cover) {
  const last = lookup.get(profile.auto?.scene);
  const menu = [['chapters','章节选择'],['saves','读档'],['gallery','CG 相册'],['dolls','人形档案']];
  return '<section class="title-screen'+(cover?' has-cg':'')+'"><div class="title-backdrop" '+bg(cover)+'></div>' +
    (cover ? '' : '<div class="title-map" aria-hidden="true"><i></i><b></b><span></span></div>') +
    '<div class="title-vignette"></div><div class="title-content"><img class="title-logo" src="logo.png" alt="少女前线">' +
    '<h1>前线<span>回响</span></h1><div class="title-rule"></div><div class="title-menu">' +
    '<button class="title-start" '+act('continue')+'>'+icon('play',16)+(last?'继续游戏':'开始游戏')+'</button>'+
    menu.map(([v,n])=>'<button '+act('nav',v)+'>'+n+icon('next',14)+'</button>').join('') +
    '</div></div></section>';
}
export function toolbarSearch(id, value, hint) {
  return (
    '<label class="search">' +
    icon('search', 17) +
    '<input id="' +
    id +
    '" type="search" placeholder="' +
    hint +
    '" aria-label="' +
    hint +
    '" value="' +
    esc(value) +
    '"></label>'
  );
}
export function select(id, options, current, label) {
  return (
    '<select id="' +
    id +
    '" aria-label="' +
    label +
    '">' +
    options
      .map(
        ([key, value]) =>
          '<option value="' +
          esc(key) +
          '"' +
          (key === current ? ' selected' : '') +
          '>' +
          esc(value) +
          '</option>'
      )
      .join('') +
    '</select>'
  );
}
export function dialogHead(title, _en, close = 'dialog-close') {
  return '<div class="dialog-head"><h2 id="dialog-title">' + esc(title) + '</h2>' +
    iconButton(close, 'close', '关闭面板') + '</div>';
}
