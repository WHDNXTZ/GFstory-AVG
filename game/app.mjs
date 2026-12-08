import { accessFor, choose, discover, restoreProfile, routeFor, spriteFor, titleArt } from './engine.mjs';
import {
  act,
  art,
  bg,
  button,
  date,
  dialogHead,
  empty,
  esc,
  fmt,
  header,
  homeView,
  icon,
  iconButton,
  img,
  pad,
  sectionTitle,
  select,
  toolbarSearch,
} from './ui.mjs';

const $ = (selector) => document.querySelector(selector);
const screen = $('#screen'),
  mast = $('#mast'),
  dialog = $('#dialog');
const desktop = window.archiveDesktop;
const music = new Audio();
music.loop = true;
let musicKey,
  currentSounds = [],
  soundReady = false,
  pendingWrite = Promise.resolve();
let data, dossiers, profile, sceneById, chapterById, galleryById, peopleById, allowed;
let view = 'home',
  pageBeforeSaves = 'home',
  modal = '',
  titleImage = '',
  readingLibrary = false,
  reader = null,
  loadTicket = 0;
let cgList = [],
  cgIndex = 0,
  autoPlay = false,
  hiddenText = false,
  typing = null,
  advanceTimer,
  noticeTimer;
let pendingConfirm, modalReturn, menuFocus;
let dossierTab = '简介', shownDoll = 0, previewSkin = 0;
const sideReturns = [];
const canRead = (id) => allowed.has(id);
const refreshLocks = () => { allowed = accessFor(data.chapters, profile); };
function earnedCover(ch) {
  return profile.seen.findLast(k => sceneById.get(profile.origins[k] || galleryById.get(k)?.scene)?.chapter.id === ch.id) || '';
}
const chapterFilter = { group: 'main', query: '', selected: '' };
const galleryFilter = { group: '', kind: '', page: 0 };
const dollFilter = { type: '', team: '', query: '', page: 0 };
const chapterCache = new Map();
const audioSettings = () => {
  music.volume = profile.settings.muted ? 0 : profile.settings.volume / 100;
  for (const s of currentSounds) s.volume = profile.settings.muted ? 0 : profile.settings.effects / 100;
};
async function localJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error('本地文件无法读取 ' + path);
  return response.json();
}
function toast(message) {
  const notice = $('#notice');
  notice.textContent = message;
  notice.classList.add('show');
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => notice.classList.remove('show'), 3000);
}
function persist() {
  const snapshot = structuredClone(profile);
  pendingWrite = pendingWrite.catch(() => {}).then(() => desktop.write(snapshot));
  pendingWrite.catch(() => toast('写入存档失败，请检查磁盘空间和用户目录权限。'));
  return pendingWrite;
}
function soundtrack(key) {
  if (key !== musicKey) {
    music.pause();
    musicKey = key;
    if (key) music.src = art(key);
    else {
      music.removeAttribute('src');
      music.load();
    }
  }
  audioSettings();
  if (key && soundReady && music.paused) music.play().catch(() => {});
}
function stopEffects() {
  for (const sound of currentSounds) sound.pause();
  currentSounds = [];
}
function playEffects(files) {
  stopEffects();
  if (!soundReady) return;
  for (const name of files) {
    const sound = new Audio(art(name));
    sound.volume = profile.settings.muted ? 0 : profile.settings.effects / 100;
    currentSounds.push(sound);
    sound.play().catch(() => {});
  }
}
function cancelTyping() {
  if (typing) cancelAnimationFrame(typing.handle);
  typing = null;
  clearTimeout(advanceTimer);
}
function head() {
  mast.innerHTML = header(view, profile.settings.muted, readingLibrary);
  document.body.dataset.view = view;
  document.body.classList.toggle('reduce-motion', !profile.settings.motion);
  document.documentElement.style.setProperty('--text-size', profile.settings.textSize + 'px');
}
function renderPage() {
  head();
  if (view === 'home') screen.innerHTML = homeView(data, profile, sceneById, titleImage);
  if (view === 'chapters') renderChapters();
  if (view === 'gallery') renderGallery();
  if (view === 'dolls') renderDolls();
  if (view === 'saves') renderSaves();
}
function navigate(destination) {
  loadTicket++;
  clearTimeout(noticeTimer);
  $('#notice').classList.remove('show');
  dismiss(false);
  cancelTyping();
  autoPlay = false;
  hiddenText = false;
  stopEffects();
  if (destination === 'saves' && view !== 'saves') pageBeforeSaves = view;
  readingLibrary = ['dolls','saves'].includes(destination) && (view === 'reader' || readingLibrary);
  if (destination === 'home') {
    titleImage = titleArt(profile, sceneById, galleryById, Math.random, titleImage);
    sideReturns.length = 0;
  }
  view = destination;
  if (view !== 'reader' && !readingLibrary) soundtrack(data.homeMusic);
  renderPage();
  if (view === 'reader' && reader) renderReader(false);
}
function showDialog(content, kind = 'normal', returnTo = null) {
  cancelTyping();
  if (view === 'reader') revealText(false);
  autoPlay = false;
  const auto = $('[data-act="auto"]');
  if (auto) {
    auto.classList.remove('active');
    auto.setAttribute('aria-pressed', 'false');
  }
  if (!dialog.open) menuFocus = document.activeElement;
  modal = kind;
  modalReturn = returnTo;
  dialog.className = 'modal modal-' + kind;
  dialog.innerHTML = content;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
  dialog.querySelector('button')?.focus({ preventScroll: true });
}
function dismiss(goBack = true) {
  const back = modalReturn;
  modalReturn = null;
  if (goBack && back) {
    back();
    return;
  }
  modal = '';
  if (dialog.open) {
    dialog.close();
    if (menuFocus?.isConnected) menuFocus.focus({ preventScroll: true });
  }
}
function confirmAction(title, detail, action, back) {
  pendingConfirm = action;
  showDialog(
    dialogHead(title, 'SAVE FILE') +
      '<p class="confirm-detail">' +
      esc(detail) +
      '</p><div class="dialog-foot">' +
      button('dialog-close', '取消') +
      button('confirm', '确认', 'check', 'primary') +
      '</div>',
    'confirm',
    back
  );
}
function pageShell(en, zh, detail, content) {
  return (
    '<section class="library-page"><div class="page-inner">' +
    sectionTitle(en, zh, detail) +
    content +
    '</div></section>'
  );
}
const normalized = (value) =>
  String(value)
    .toLocaleLowerCase()
    .replace(/[\s·.\-_]/g, '');
const includes = (text, query) => normalized(text).includes(normalized(query));
function chapterList() {
  const q = chapterFilter.query.trim();
  return data.chapters.filter(
    (c) =>
      (!chapterFilter.group || c.group === chapterFilter.group) &&
      (!c.owner || profile.met.includes(c.owner) || c.scenes.some(s => profile.finished.includes(s.id))) &&
      (!q || includes(c.name, q) || c.scenes.some((s) => canRead(s.id) && includes(s.title, q)))
  );
}
function chapterPanels() {
  const found = chapterList(),
    q = chapterFilter.query.trim();
  let ch = found.find((c) => c.id === chapterFilter.selected) || found[0];
  if (!ch) return empty(q ? '没有匹配的章节' : '暂无已开启的剧情', q ? '试试其他章节名。' : '随主线推进或遇见人形后开放。');
  chapterFilter.selected = ch.id;
  const finished = new Set(profile.finished);
  const progress = ch.scenes.filter((s) => finished.has(s.id)).length;
  const scenes = ch.scenes.filter((s) => !q || includes(ch.name + ch.description, q) || includes(s.title, q));
  return (
    '<aside class="chapter-list" aria-label="章节目录">' +
    found
      .map(
        (c) =>
          '<button class="chapter-item ' +
          (c.id === ch.id ? 'selected' : '') +
          '" ' +
          act('chapter', c.id) +
          '>' +
          '<span class="chapter-mini" ' +
          bg(earnedCover(c), true) +
          '></span><span><strong>' +
          esc(c.name) +
          '</strong><small>' +
          esc(data.groups[c.group]) +
          ' · ' +
          c.scenes.length +
          ' 节</small></span>' +
          icon('next', 14) +
          '</button>'
      )
      .join('') +
    '</aside><article class="chapter-contents"><div class="chapter-cover" ' +
    bg(earnedCover(ch)) +
    '><div><div class="eyebrow">' +
    esc(data.groups[ch.group]) +
    '</div><h2>' +
    esc(ch.name) +
    '</h2>' +
    (ch.release && ch.group !== 'skin' ? '<p>' + esc(ch.release.slice(0, 7)) + '</p>' : '') +
    '</div></div><div class="list-caption"><b>剧情目录</b><small>已读 ' +
    progress +
    ' / ' +
    ch.scenes.length +
    '</small></div><div class="scene-list">' +
    scenes
      .map(
        (s) =>
          '<button class="scene-row" ' +
          (canRead(s.id) ? act('play', s.id) : 'disabled aria-label="尚未解锁"') +
          '><span class="scene-num">' +
          pad(ch.scenes.indexOf(s) + 1) +
          '</span><span><b>' +
          (canRead(s.id) ? esc(s.title) : '未解锁') +
          '</b>' +
          (canRead(s.id) && s.optional ? '<small>选读</small>' : '') +
          '</span>' +
          icon(finished.has(s.id) ? 'check' : canRead(s.id) ? 'play' : 'lock', 15) +
          '</button>'
      )
      .join('') +
    '</div></article>'
  );
}
function renderChapters() {
  screen.innerHTML = pageShell(
    'CHAPTER SELECT',
    '章节选择',
    fmt(data.counts.scenes) + ' 节剧情',
    '<div class="toolbar">' +
      select(
        'chapter-group',
        [['', '全部分类'], ...Object.entries(data.groups)],
        chapterFilter.group,
        '剧情分类'
      ) +
      toolbarSearch('chapter-search', chapterFilter.query, '搜索章节或剧情') +
      '</div><div class="chapter-grid" id="chapter-panels">' +
      chapterPanels() +
      '</div>'
  );
}
function refreshChapters(resetScroll = false) {
  const top = resetScroll ? 0 : $('.chapter-list')?.scrollTop || 0;
  $('#chapter-panels').innerHTML = chapterPanels();
  if ($('.chapter-list')) $('.chapter-list').scrollTop = top;
}
function visitChapter(id) {
  const ch = chapterById.get(id);
  if (!ch) return;
  Object.assign(chapterFilter, { group: ch.group, selected: id, query: '' });
  navigate('chapters');
  $('.chapter-item.selected')?.scrollIntoView({ block: 'nearest' });
}
const perPage = 24;
function pager(page, total, action) {
  const pages = Math.ceil(total / perPage);
  if (pages <= 1) return '';
  return (
    '<div class="pager"><button ' +
    act(action, -1) +
    (page === 0 ? ' disabled' : '') +
    '>' +
    icon('back', 15) +
    ' 上一页</button><span>' +
    (page + 1) +
    ' / ' +
    pages +
    '</span><button ' +
    act(action, 1) +
    (page + 1 >= pages ? ' disabled' : '') +
    '>下一页 ' +
    icon('next', 15) +
    '</button></div>'
  );
}
function galleryGrid() {
  cgList = profile.seen.map(image => {
    const g = galleryById.get(image);
    const where = sceneById.get(profile.origins[image] || g?.scene);
    return g && where ? { ...g, title: g.featured && g.scene === where.id ? g.title : where.title,
      scene: where.id, chapter: where.chapter.id } : null;
  }).filter(g => g && (!galleryFilter.kind || g.featured === (galleryFilter.kind === 'featured')) &&
    (!galleryFilter.group || chapterById.get(g.chapter).group === galleryFilter.group));
  const start = galleryFilter.page * perPage;
  if (!cgList.length) return empty('这里还没有画面', '在剧情里见过的画面会收藏在这里。');
  return (
    '<div class="gallery-grid">' +
    cgList
      .slice(start, start + perPage)
      .map(
        (g, i) =>
          '<button class="cg-card" ' +
          act('cg', i + start) +
          '><div class="cg-picture">' +
          img(g.image, '', true, g.title) +
          '</div><div class="cg-caption"><small>' +
          esc(chapterById.get(g.chapter).name) +
          '</small><h3>' +
          esc(g.title) +
          '</h3></div></button>'
      )
      .join('') +
    '</div>' +
    pager(galleryFilter.page, cgList.length, 'gallery-page')
  );
}
function renderGallery() {
  const groups = new Set(profile.seen.map(k => sceneById.get(profile.origins[k] || galleryById.get(k)?.scene)?.chapter.group));
  screen.innerHTML = pageShell(
    'CG GALLERY',
    'CG 相册',
    '已收藏 ' + profile.seen.length + ' / ' + data.counts.cg,
    '<div class="toolbar">' +
      select(
        'gallery-kind',
        [
          ['', 'CG 与场景'],
          ['featured', '剧情插画'],
          ['scene', '剧情场景'],
        ],
        galleryFilter.kind,
        '画面类型'
      ) +
      select(
        'gallery-group',
        [
          ['', '全部分类'],
          ...Object.entries(data.groups).filter(([k]) => groups.has(k)),
        ],
        galleryFilter.group,
        '相册分类'
      ) +
      '</div><div class="scroll-area" id="gallery-grid">' +
      galleryGrid() +
      '</div>'
  );
}
function openCG(index) {
  if (!cgList.length) return;
  cgIndex = (index + cgList.length) % cgList.length;
  const g = cgList[cgIndex],
    ch = chapterById.get(g.chapter);
  const caption = sceneById.get(g.scene);
  showDialog(
    '<div class="lightbox-bar"><small>' +
      (cgIndex + 1) +
      ' / ' +
      cgList.length +
      '</small>' +
      iconButton('dialog-close', 'close', '关闭大图') +
      '</div><div class="lightbox-image">' +
      iconButton('cg-step', 'back', '上一幅', -1) +
      img(g.image, '', false, g.title, false) +
      iconButton('cg-step', 'next', '下一幅', 1) +
      '</div><div class="lightbox-caption"><div><small>' +
      esc(g.title === caption.title ? ch.name : ch.name + ' / ' + caption.title) +
      '</small><h2 id="dialog-title">' +
      esc(g.title) +
      '</h2></div>' +
      button('visit-chapter', '查看章节', 'chapter', 'secondary', ch.id) +
      '</div>',
    'lightbox'
  );
}
function dollGrid() {
  const hits = dossiers.filter(
    (d) =>
      profile.met.includes(d.id) &&
      (!dollFilter.type || d.type === dollFilter.type) &&
      (!dollFilter.team || d.team === dollFilter.team) &&
      includes(d.name + ' ' + d.en + ' ' + String(d.id).padStart(3, '0'), dollFilter.query)
  );
  const start = dollFilter.page * perPage;
  if (!hits.length) return empty(profile.met.length ? '没有匹配的人形' : '尚未遇见人形', profile.met.length ? '试试其他名称或编号。' : '在剧情中与人形相遇后，她的档案会在这里开放。');
  return (
    '<div class="doll-grid">' +
    hits
      .slice(start, start + perPage)
      .map(
        (d) =>
          '<button class="doll-card" ' +
          act('doll', d.id) +
          '><div class="doll-image"><small>' +
          esc(d.type) +
          '</small><span class="id-ghost">' +
          String(d.id).padStart(3, '0') +
          '</span>' +
          (d.image ? img(d.image, '', true, d.name) : '<span class="text-file">文字档案</span>') +
          '</div><div class="cg-caption"><small>NO. ' +
          String(d.id).padStart(3, '0') +
          (d.team ? ' / ' + esc(d.team) : '') +
          '</small><h3>' +
          esc(d.name) +
          '</h3></div></button>'
      )
      .join('') +
    '</div>' +
    pager(dollFilter.page, hits.length, 'doll-page')
  );
}
function renderDolls() {
  screen.innerHTML = pageShell(
    'T-DOLL DOSSIERS',
    '人形档案',
    '已相遇 ' + profile.met.length + ' / ' + dossiers.length,
    '<div class="toolbar">' +
      select(
        'doll-type',
        [['', '全部类型'], ...['HG', 'SMG', 'RF', 'AR', 'MG', 'SG'].map((s) => [s, s])],
        dollFilter.type,
        '人形类型'
      ) +
      select(
        'doll-team',
        [['', '全部小队'], ...['AR 小队', '404 小队', '忤逆小队'].map((s) => [s, s])],
        dollFilter.team,
        '所属小队'
      ) +
      toolbarSearch('doll-search', dollFilter.query, '搜索人形、代号或编号') +
      '</div><div class="scroll-area" id="doll-grid">' +
      dollGrid() +
      '</div>'
  );
}
function showDoll(id, tab = '简介', preview = undefined) {
  const d = peopleById.get(id);
  if (!d || !profile.met.includes(id)) return;
  const pref = profile.wardrobe[id] || {};
  const unlocked = skin => profile.finished.includes(skin.scene);
  shownDoll = id;
  dossierTab = tab;
  previewSkin = preview ?? pref.skin ?? 0;
  const costume = d.skins.find(s => s.id === previewSkin);
  const image = costume && unlocked(costume) ? costume.image : d.image;
  const tabs = ['简介','装扮','出场'];
  const facts = [['类型', d.type], ['所属', d.team || d.affiliation], ['画师', d.artist], ['配音', d.voice]];
  let content = '';
  if (tab === '简介') {
    content = '<p class="person-bio">' + esc(d.bio) + '</p><dl>' + facts.filter(([,v])=>v).map(([k,v]) =>
      '<div><dt>'+k+'</dt><dd>'+esc(v)+'</dd></div>').join('') + '</dl>' +
      (d.quote ? '<blockquote>'+esc(d.quote)+'</blockquote>' : '') + '<small class="source-note">'+esc(d.bioSource)+'</small>';
  } else if (tab === '出场') {
    const related = d.related.map(k=>sceneById.get(k)).filter(s=>s && canRead(s.id) && s.chapter.group !== 'skin');
    content = related.length ? '<div class="related-list">'+related.map(s=>button('dossier-story',s.chapter.name+' · '+s.title,'play','plain',s.id)).join('')+'</div>'
      : '<p>暂无可回看的出场章节。</p>';
  } else {
    const selected = d.skins.find(s=>s.id===pref.skin && unlocked(s));
    content = '<div class="costume-mode"><span>剧情立绘</span>' +
      '<button '+act('skin-mode','original')+' aria-pressed="'+(!pref.custom)+'">原立绘</button>' +
      '<button '+act('skin-mode','custom')+' '+(!selected?'disabled ':'')+'aria-pressed="'+!!pref.custom+'">自选皮肤</button></div>' +
      '<div class="wardrobe-list">' +
      '<button '+act('preview-skin',0)+' aria-pressed="'+(!previewSkin)+'">默认立绘</button>' +
      d.skins.map(k=>'<button '+act('preview-skin',k.id)+' aria-pressed="'+(previewSkin===k.id)+'">'+
        icon(unlocked(k)?'check':'lock',13)+esc(k.name)+'</button>').join('')+'</div>';
    if (!d.skins.length) content += '<p>国服尚未收录这名人形的装扮。</p>';
    if (costume) {
      const opened = unlocked(costume);
      const entry = sceneById.get(costume.scene);
      const first = costume.kind === '心智升级' && entry ? entry.chapter.scenes.find(s=>!profile.finished.includes(s.id)) : null;
      const target = first || entry;
      content += '<div class="skin-detail"><h3>'+esc(costume.name)+'</h3><span>'+
        (opened?'已解锁':'读完'+esc(costume.kind)+'后解锁')+'</span><div class="skin-actions">'+
        (target && canRead(target.id) ? button('dossier-story',costume.kind,'chapter','secondary',target.id) : '<small>随主线进度开放</small>')+
        (opened ? button('equip-skin',pref.custom && pref.skin===costume.id?'已使用':'用于剧情','check','primary',costume.id) : '') + '</div></div>';
    } else if (pref.custom) content += button('skin-mode','使用剧情原立绘','check','secondary','original');
  }
  showDialog('<div class="dossier-visual"><div class="dossier-stamp">NO. '+String(id).padStart(3,'0')+'</div>'+
    img(image,'',false,d.name,false)+'</div><div class="dossier-info">'+dialogHead(d.name,'')+
    '<div class="dossier-tabs" role="group" aria-label="档案分页">'+tabs.map(t=>
      '<button '+act('dossier-tab',t)+' aria-pressed="'+(tab===t)+'">'+t+'</button>').join('')+'</div>'+content+'</div>','dossier');
}
function setSkinMode(custom, skinId) {
  const d = peopleById.get(shownDoll);
  if (!d || !profile.met.includes(d.id)) return;
  const chosen = skinId || profile.wardrobe[d.id]?.skin;
  if (!d.skins.some(s=>s.id===chosen && profile.finished.includes(s.scene))) return;
  profile.wardrobe[d.id] = { skin:chosen, custom };
  persist().catch(()=>{});
  showDoll(d.id,'装扮',skinId || previewSkin);
}
function slotCard(s, i, canSave) {
  const auto = i === -1,
    info = sceneById.get(s?.scene);
  const title = auto ? '自动存档' : '存档 ' + pad(i + 1);
  const action = auto ? 'load-auto' : canSave ? 'write-slot' : 'load-slot';
  return (
    '<div class="save-card ' +
    (!info ? 'vacant' : '') +
    '"><button class="save-main" ' +
    act(action, i) +
    (!info && (!canSave || auto) ? ' disabled' : '') +
    '><span class="save-visual" ' +
    bg(s?.image && profile.seen.includes(s.image) ? s.image : '') +
    '>' +
    (!s ? icon('plus', 20) : '') +
    '</span><span class="save-body"><small>' +
    (auto ? 'AUTO' : 'SLOT ' + pad(i + 1)) +
    '</small><b>' +
    (info ? esc(info.title) : canSave ? '写入此位置' : '空存档位') +
    '</b>' +
    '<span>' +
    (info ? esc(info.chapter.name + ' · ' + date(s.time)) : esc(title)) +
    '</span>' +
    (info && s.preview ? '<em>' + esc(s.preview) + '</em>' : '') +
    '</span></button>' +
    (!auto && s && !canSave ? iconButton('delete-slot', 'trash', '删除' + title, i) : '') +
    '</div>'
  );
}
function renderSaves() {
  screen.innerHTML = pageShell(
    'SAVE FILES',
    '存档管理',
    ['reader','home'].includes(pageBeforeSaves) ? '' : button('return-saves', '返回', 'back'),
    '<div class="scroll-area"><div class="list-caption"><b>最近阅读</b></div>' +
      slotCard(profile.auto, -1, false) +
      '<div class="list-caption"><b>手动存档</b><small>' +
      profile.slots.filter(Boolean).length +
      ' / 6</small></div><div class="slots-grid">' +
      profile.slots.map((s, i) => slotCard(s, i, false)).join('') +
      '</div></div>'
  );
}
function saveMenu() {
  showDialog(
    dialogHead('保存进度', 'SAVE PROGRESS') +
      '<div class="slots-grid">' +
      profile.slots.map((s, i) => slotCard(s, i, true)).join('') +
      '</div>',
    'slots'
  );
}
async function manualSave(i) {
  const write = async () => {
    profile.slots[i] = currentSnapshot();
    await persist();
    dismiss(false);
    toast('已写入存档 ' + pad(i + 1));
  };
  if (profile.slots[i])
    confirmAction('覆盖存档 ' + pad(i + 1) + '？', '这个位置原有的阅读进度将被替换。', write, saveMenu);
  else await write();
}
function settings() {
  const prefs = profile.settings;
  const range = (id, label, min, max, unit) =>
    '<label class="range-row"><span>' +
    label +
    '</span><input type="range" data-pref="' +
    id +
    '" min="' +
    min +
    '" max="' +
    max +
    '" value="' +
    prefs[id] +
    '" aria-label="' +
    label +
    '"><output>' +
    prefs[id] +
    unit +
    '</output></label>';
  showDialog(
    dialogHead('阅读设置', 'PREFERENCES') +
      '<div class="settings-body">' +
      range('volume', '背景音乐', 0, 100, '%') +
      range('effects', '音效音量', 0, 100, '%') +
      range('speed', '逐字间隔', 0, 65, ' ms') +
      range('delay', '自动翻页间隔', 1, 10, ' 秒') +
      range('textSize', '对白字号', 16, 32, ' px') +
      '<label class="toggle-row"><span>画面动效</span><input type="checkbox" id="motion"' +
      (prefs.motion ? ' checked' : '') +
      '></label>' +
      '<div class="shortcuts"><span><kbd>空格</kbd> 推进对白</span><span><kbd>H</kbd> 隐藏对白</span><span><kbd>Esc</kbd> 菜单 / 返回</span></div></div>' +
      '<div class="dialog-foot">' +
      button('about', '制作与许可', 'info') +
      button('dialog-close', '完成', 'check', 'primary') +
      '</div>',
    'settings'
  );
}
function about() {
  showDialog(
    dialogHead('前线回响', 'GFSTORY / 1.1.0') +
      '<div class="about-copy"><p>《少女前线》非官方离线 AVG · 1.1.0</p><dl>' +
      '<dt>原创程序 · MIT</dt><dd>WHDNXTZ 与 GFstory-AVG 贡献者</dd>' +
      '<dt>原作与游戏素材</dt><dd>散爆网络／MICA Team 及相应权利人。联动内容归各自权利人。</dd>' +
      '<dt>剧情归档与演出资料</dt><dd>gudzpoz 与 gfStory 贡献者。解包子包 gfUnpack 标注 MIT。</dd>' +
      '<dt>人形资料与补充立绘</dt><dd>gf-data-tools、Griffin Archive、少前 Wiki（OGAS）及 IOP Wiki。' +
      '<br><small>社区改编文字依来源采用 CC BY-NC-SA 4.0（OGAS）或 CC BY-SA 3.0（IOP）。</small></dd>' +
      '<dt>本地存档</dt><dd>%APPDATA%\\GFStoryArchive\\profile.json</dd></dl></div>' +
      '<div class="dialog-foot">' + button('notices', '打开许可文件夹', 'archive') + '</div>',
    'about',
    settings
  );
}

function currentSnapshot(withTrail = true) {
  if (!reader) return null;
  const frame = reader.route[reader.pos];
  return {
    scene: reader.scene.id,
    at: frame.step,
    answers: { ...reader.answers },
    end: reader.ended,
    time: Date.now(),
    preview: (frame.text || '……').slice(0, 140),
    image: (!frame.flags.includes('blank') || frame.fadeToBlack) && galleryById.has(frame.bg) ? frame.bg : '',
    ...(withTrail && sideReturns.length ? {trail:structuredClone(sideReturns)} : {}),
  };
}
function checkpoint() {
  const frame = reader.route[reader.pos];
  const before = profile.met.length;
  const artBefore = profile.seen.length;
  discover(profile, frame, reader.scene.id, galleryById);
  if (profile.met.length !== before) {
    refreshLocks();
    toast('档案解锁 · ' + profile.met.slice(before).map(id=>peopleById.get(id)?.name).filter(Boolean).join('、'));
  } else if (profile.seen.length !== artBefore && galleryById.get(frame.bg)?.featured) {
    toast('CG 已收藏');
  }
  profile.auto = currentSnapshot();
  persist().catch(() => {});
}
async function readScene(id, saved = null, trail = saved?.trail || []) {
  const scene = sceneById.get(id);
  if (!scene || !canRead(id)) {
    toast('这节剧情尚未解锁。');
    return;
  }
  const ticket = ++loadTicket;
  const chId = scene.chapter.id;
  let bundle = chapterCache.get(chId);
  if (!bundle) {
    bundle = await localJson('data/stories/' + chId + '.json');
    if (ticket !== loadTicket) return;
    if (chapterCache.size >= 3) chapterCache.delete(chapterCache.keys().next().value);
    chapterCache.set(chId, bundle);
  }
  if (ticket !== loadTicket) return;
  const program = bundle[id],
    answers = { ...(saved?.answers || {}) };
  const route = routeFor(program, answers);
  if (!route.length) {
    toast('这份脚本没有可显示的对白。');
    return;
  }
  reader = {
    scene,
    program,
    answers,
    route,
    pos: Math.max(
      0,
      route.findLastIndex((f) => f.step <= (saved?.at ?? 0))
    ),
    ended: saved?.end === true,
  };
  autoPlay = false;
  sideReturns.splice(0, sideReturns.length, ...trail);
  hiddenText = false;
  dismiss(false);
  view = 'reader';
  readingLibrary = false;
  head();
  renderReader(!saved);
  checkpoint();
  if (reader.ended) endPanel();
}
function readerShell() {
  return (
    '<section class="player"><div class="stage-bg"></div><div class="stage-cast"></div><div class="stage-shade"></div>' +
    '<button class="stage-hit" ' +
    act('advance') +
    ' aria-label="推进剧情"></button><div class="player-heading"><button class="back-button" ' +
    act('reader-menu') +
    ' title="剧情菜单">' +
    icon('menu', 18) +
    ' 菜单</button><span class="scene-crumb"></span></div>' +
    '<div class="reader-bottom"><div class="choices"></div><div class="speech-panel"><div class="speech-top"><strong class="speaker"></strong>' +
    '</div><button class="dialogue-body" ' +
    act('advance') +
    ' aria-label="显示或推进对白"><span id="line"></span>' +
    '<i class="advance-mark"></i></button><div class="reader-tools"><div>' +
    button('auto', '自动', 'play', 'plain') +
    button('hide', '隐藏', 'eye', 'plain') +
    '</div></div></div></div>' +
    '<button class="restore-ui" ' +
    act('hide') +
    '>' +
    icon('eye', 16) +
    ' 显示对白</button></section>'
  );
}
function frameNow() {
  return reader.route[reader.pos];
}
function armAdvance() {
  clearTimeout(advanceTimer);
  if (view === 'reader' && autoPlay && !dialog.open && !hiddenText && !frameNow().choices && !reader.ended) {
    advanceTimer = setTimeout(advance, profile.settings.delay * 1000);
  }
}
function revealText(schedule = true) {
  if (!reader || !$('#line')) return;
  cancelTyping();
  $('#line').textContent = frameNow().text || '……';
  if (schedule) armAdvance();
}
function typeLine(animate) {
  const el = $('#line'),
    value = frameNow().text || '……';
  cancelTyping();
  if (!animate || profile.settings.speed === 0 || !profile.settings.motion || frameNow().choices) {
    el.textContent = value;
    armAdvance();
    return;
  }
  const chars = Array.from(value),
    start = performance.now(),
    delay = profile.settings.speed;
  const token = { handle: 0 };
  typing = token;
  function tick(now) {
    if (typing !== token) return;
    const n = Math.min(chars.length, 1 + Math.floor((now - start) / delay));
    el.textContent = chars.slice(0, n).join('');
    if (n === chars.length) {
      typing = null;
      armAdvance();
    } else token.handle = requestAnimationFrame(tick);
  }
  tick(start);
}
function renderReader(animate = true) {
  if (!reader || view !== 'reader') return;
  if (!$('.player')) screen.innerHTML = readerShell();
  const frame = frameNow(),
    stage = $('.stage-bg'),
    cast = $('.stage-cast');
  const flags = new Set(frame.flags);
  $('.player').className = [
    'player',
    flags.has('blank') ? 'blackout' : '',
    frame.fadeToBlack ? 'fade-to-black' : '',
    flags.has('night') ? 'night' : '',
    flags.has('memories') ? 'memory' : '',
    hiddenText ? 'hud-hidden' : '',
  ].join(' ');
  if (stage.dataset.key !== frame.bg) {
    stage.dataset.key = frame.bg;
    stage.style.backgroundImage = frame.bg ? 'url("' + art(frame.bg) + '")' : 'none';
  }
  const sprites = frame.sprites.map(s => [spriteFor(s, profile.wardrobe, peopleById, profile.finished), ...s.slice(1)]);
  const castKey = JSON.stringify(sprites);
  if (cast.dataset.key !== castKey) {
    cast.dataset.key = castKey;
    cast.innerHTML = sprites
      .map(
        ([asset, dim, remote, stealth]) =>
          '<div class="cast-member' +
          (dim ? ' dim' : '') +
          (remote ? ' remote' : '') +
          (stealth ? ' stealth' : '') +
          '">' +
          img(asset, '', false, '', false) +
          (remote ? '<small>通讯</small>' : '') +
          '</div>'
      )
      .join('');
  }
  const scene = reader.scene;
  $('.scene-crumb').textContent = scene.chapter.name + '  /  ' + scene.title;
  $('.speaker').textContent = frame.speaker || '旁白';
  $('.speaker').classList.toggle('narration', !frame.speaker);
  $('.choices').innerHTML = (frame.choices || [])
    .map(
      ([key, label]) =>
        '<button ' +
        act('choice', key) +
        '><span>' +
        pad(key) +
        '</span>' +
        esc(label) +
        icon('next', 15) +
        '</button>'
    )
    .join('');
  if (frame.choices || reader.ended) autoPlay = false;
  $('[data-act="auto"]').classList.toggle('active', autoPlay);
  $('[data-act="auto"]').setAttribute('aria-pressed', String(autoPlay));
  soundtrack(frame.music);
  if (animate) playEffects(frame.sounds);
  else stopEffects();
  typeLine(animate);
}
function advance() {
  if (view !== 'reader' || !reader || dialog.open) return;
  if (hiddenText) {
    toggleHud();
    return;
  }
  if (typing) {
    revealText();
    return;
  }
  if (reader.ended) {
    endPanel();
    return;
  }
  if (frameNow().choices) {
    $('.choices button')?.focus();
    return;
  }
  if (reader.pos + 1 >= reader.route.length) {
    finishScene();
    return;
  }
  reader.pos++;
  renderReader();
  checkpoint();
}
function pickChoice(value) {
  const frame = frameNow();
  if (!frame.choices?.some(([v]) => v === value)) return;
  reader.answers = choose(reader.answers, frame.step, value);
  reader.route = routeFor(reader.program, reader.answers);
  const here = reader.route.findIndex((f) => f.step === frame.step);
  if (here + 1 >= reader.route.length) {
    finishScene();
    return;
  }
  reader.pos = here + 1;
  renderReader();
  checkpoint();
}
function rewind() {
  if (reader.pos > 0) {
    reader.pos--;
    reader.ended = false;
    autoPlay = false;
    renderReader(false);
    checkpoint();
  }
}
function toggleHud() {
  hiddenText = !hiddenText;
  autoPlay = false;
  renderReader(false);
}
function readerMenu() {
  hiddenText = false;
  $('.player')?.classList.remove('hud-hidden');
  showDialog(
    '<h2 id="dialog-title">菜单</h2><div class="pause-options">' +
      button('save-menu', '存档', 'saves') +
      button('nav', '读档', 'archive', 'secondary', 'saves') +
      button('nav', '档案', 'dolls', 'secondary', 'dolls') +
      button('history', '历史log', 'log') +
      button('dialog-close', '继续', 'play', 'primary') +
      button('home', '返回主界面', 'home') +
      '</div>',
    'reader-menu'
  );
}
function history() {
  const log = reader.route
    .slice(0, reader.pos + 1)
    .map((f) => {
      if (f.choices) {
        const picked = f.choices.find(([k]) => k === reader.answers[f.step]);
        return picked ? '<div class="log-choice">选择 · ' + esc(picked[1]) + '</div>' : '';
      }
      return f.text
        ? '<div class="log-line"><b>' + esc(f.speaker || '旁白') + '</b><p>' + esc(f.text) + '</p></div>'
        : '';
    })
    .join('');
  showDialog(
    dialogHead('历史log', 'BACKLOG') +
      '<div class="log-scroll">' +
      (log || empty('暂无对白', '继续阅读后可以在这里回看。')) +
      '</div>',
    'history'
  );
  $('.log-scroll').scrollTop = $('.log-scroll').scrollHeight;
}
function nextScene() {
  const { chapter, id } = reader.scene;
  const chain = chapter.group === 'main' && !reader.scene.optional ?
    data.chapters.filter(c => c.group === 'main').flatMap(c => c.scenes.filter(s => !s.optional)) :
    chapter.scenes.filter(s => reader.scene.optional || !s.optional);
  const next = chain[chain.findIndex(s => s.id === id) + 1];
  return next && canRead(next.id) ? next : null;
}
function finishScene() {
  reader.ended = true;
  autoPlay = false;
  if (!profile.finished.includes(reader.scene.id)) {
    profile.finished.push(reader.scene.id);
    const owner = peopleById.get(reader.scene.chapter.owner);
    reader.reward = owner?.skins.find(s=>s.scene === reader.scene.id)?.name;
  }
  refreshLocks();
  checkpoint();
  endPanel();
}
function endPanel() {
  const next = nextScene();
  showDialog(
    dialogHead('本节已读完', 'END OF SECTION') +
      '<p class="end-title">' +
      esc(reader.reward ? '装扮解锁 · '+reader.reward : reader.scene.chapter.name + ' / ' + reader.scene.title) +
      '</p><div class="dialog-foot">' +
      (sideReturns.length ? button('finish-side','返回档案','dolls','primary') :
        button('visit-chapter', '返回章节', 'chapter', 'secondary', reader.scene.chapter.id)) +
      (sideReturns.length && reader.scene.chapter.group !== 'upgrading' ? '' : next
        ? button('play', '阅读下一节', 'arrow', 'primary', next.id)
        : button('home', '返回标题', 'home', 'primary')) +
      '</div>',
    'end'
  );
}
function readLast() {
  return profile.auto
    ? readScene(profile.auto.scene, profile.auto)
    : readScene(data.chapters[0].scenes[0].id);
}
const actions = {
  home: () => navigate('home'),
  nav: (value) => navigate(value),
  continue: readLast,
  'back-reader': () => navigate('reader'),
  'dossier-tab': (tab) => showDoll(shownDoll, tab, previewSkin),
  'preview-skin': (id) => showDoll(shownDoll, '装扮', Number(id)),
  'equip-skin': (id) => setSkinMode(true, Number(id)),
  'skin-mode': (mode) => setSkinMode(mode === 'custom'),
  'dossier-story': async (id) => {
    if (!canRead(id)) return;
    const prior = profile.auto ? {...profile.auto,trail:undefined} : null;
    const trail = [...sideReturns,{save: readingLibrary ? currentSnapshot(false) : null, prior, doll:shownDoll, tab:dossierTab, skin:previewSkin}];
    await readScene(id,null,trail.slice(-8));
  },
  'finish-side': async () => {
    const origin = sideReturns.pop();
    if (!origin) return;
    if (origin.save) await readScene(origin.save.scene, origin.save,[...sideReturns]);
    else if (origin.prior) {
      profile.auto = origin.prior;
      await persist();
    }
    navigate('dolls');
    readingLibrary = !!origin.save;
    if (!readingLibrary) soundtrack(data.homeMusic);
    head();
    showDoll(origin.doll, origin.tab, origin.skin);
  },
  min: () => desktop.windowAction('min'),
  max: () => desktop.windowAction('max'),
  full: () => desktop.windowAction('full'),
  notices: () => desktop.windowAction('notices'),
  close: async () => {
    await pendingWrite.catch(() => {});
    await desktop.windowAction('close');
  },
  mute: () => {
    profile.settings.muted = !profile.settings.muted;
    audioSettings();
    head();
    persist().catch(() => {});
  },
  settings,
  about,
  'dialog-close': () => dismiss(),
  chapter: (id) => {
    chapterFilter.selected = id;
    refreshChapters();
  },
  'visit-chapter': visitChapter,
  play: (id) => readScene(id, null, modal === 'end' && sideReturns.length ? [...sideReturns] : []),
  'gallery-page': (value) => {
    galleryFilter.page += Number(value);
    renderGallery();
  },
  'doll-page': (value) => {
    dollFilter.page += Number(value);
    renderDolls();
  },
  doll: (value) => showDoll(Number(value)),
  cg: (value) => openCG(Number(value)),
  'cg-step': (value) => openCG(cgIndex + Number(value)),
  'save-menu': saveMenu,
  'write-slot': (value) => manualSave(Number(value)),
  'load-slot': (value) => {
    const snap = profile.slots[Number(value)];
    if (snap) return readScene(snap.scene, snap);
  },
  'load-auto': () => {
    if (profile.auto) return readLast();
  },
  'delete-slot': (value) =>
    confirmAction(
      '删除存档 ' + pad(Number(value) + 1) + '？',
      '删除后，这个位置可以写入新的阅读进度。',
      async () => {
        profile.slots[Number(value)] = null;
        await persist();
        dismiss(false);
        renderSaves();
        toast('存档已删除');
      }
    ),
  'return-saves': () => navigate(pageBeforeSaves),
  confirm: () => pendingConfirm?.(),
  'reader-menu': readerMenu,
  advance,
  choice: (value) => pickChoice(Number(value)),
  history,
  hide: toggleHud,
  auto: () => {
    if (frameNow().choices || reader.ended) return;
    autoPlay = !autoPlay;
    renderReader(false);
  },
};
document.addEventListener('click', async (event) => {
  if (!data || !profile) return;
  if (!soundReady) {
    soundReady = true;
    soundtrack(view === 'reader' && reader ? frameNow().music : data.homeMusic);
  }
  const element = event.target.closest('[data-act]');
  if (!element || element.disabled) return;
  try {
    await actions[element.dataset.act]?.(element.dataset.value);
  } catch (error) {
    console.error(error);
    toast('操作失败。' + error.message);
  }
});
document.addEventListener('input', (event) => {
  const el = event.target;
  if (el.id === 'chapter-search') {
    chapterFilter.query = el.value;
    refreshChapters(true);
  }
  if (el.id === 'doll-search') {
    dollFilter.query = el.value;
    dollFilter.page = 0;
    $('#doll-grid').innerHTML = dollGrid();
    $('#doll-grid').scrollTop = 0;
  }
  if (el.dataset.pref) {
    const key = el.dataset.pref,
      unit = { volume: '%', effects: '%', speed: ' ms', delay: ' 秒', textSize: ' px' }[key];
    profile.settings[key] = Number(el.value);
    el.nextElementSibling.textContent = el.value + unit;
    audioSettings();
    document.documentElement.style.setProperty('--text-size', profile.settings.textSize + 'px');
  }
});
document.addEventListener('change', (event) => {
  const el = event.target;
  if (el.id === 'chapter-group') {
    chapterFilter.group = el.value;
    refreshChapters(true);
  }
  if (el.id === 'gallery-group') {
    galleryFilter.group = el.value;
    galleryFilter.page = 0;
    renderGallery();
  }
  if (el.id === 'gallery-kind') {
    galleryFilter.kind = el.value;
    galleryFilter.page = 0;
    renderGallery();
  }
  if (el.id === 'doll-team' || el.id === 'doll-type') {
    dollFilter[el.id.slice(5)] = el.value;
    dollFilter.page = 0;
    renderDolls();
  }
  if (el.id === 'motion') {
    profile.settings.motion = el.checked;
    head();
  }
  if (el.dataset.pref || el.id === 'motion') persist().catch(() => {});
});
dialog.addEventListener('cancel', (event) => {
  event.preventDefault();
  dismiss();
});
dialog.addEventListener('click', (event) => {
  if (event.target !== dialog) return;
  const r = dialog.getBoundingClientRect();
  if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom)
    dismiss();
});
document.addEventListener('keydown', (event) => {
  if (!profile || event.isComposing || event.repeat) return;
  const key = event.key;
  if (key === 'F11') {
    event.preventDefault();
    desktop.windowAction('full');
    return;
  }
  if (dialog.open) {
    if (modal === 'lightbox' && ['ArrowLeft', 'ArrowRight'].includes(key)) {
      event.preventDefault();
      openCG(cgIndex + (key === 'ArrowLeft' ? -1 : 1));
    }
    return;
  }
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(event.target.tagName)) {
    if (key === 'Escape') event.target.blur();
    return;
  }
  if (key === 'Escape') {
    event.preventDefault();
    if (view === 'reader') {
      if (hiddenText) toggleHud();
      else readerMenu();
    } else if (view !== 'home') navigate(readingLibrary ? 'reader' : view === 'saves' ? pageBeforeSaves : 'home');
    return;
  }
  if (view !== 'reader') return;
  if (key === ' ' || key === 'ArrowRight' || (key === 'Enter' && event.target.tagName !== 'BUTTON')) {
    if (key === ' ' && event.target.closest('.choices')) return;
    event.preventDefault();
    advance();
  } else if (key === 'ArrowLeft') {
    event.preventDefault();
    rewind();
  } else if (key.toLowerCase() === 'h') toggleHud();
  else if (key.toLowerCase() === 'l') history();
});
document.addEventListener('contextmenu', (event) => {
  if (view !== 'reader') return;
  event.preventDefault();
  if (dialog.open) dismiss();
  else readerMenu();
});
async function migrateOldSave() {
  const recorded = [profile.auto, ...profile.slots].filter(Boolean);
  const recordedByChapter = new Map();
  for (const id of new Set([...profile.finished, ...recorded.map(s => s.scene)])) {
    const ch = sceneById.get(id)?.chapter;
    if (!ch) continue;
    if (!recordedByChapter.has(ch.id)) recordedByChapter.set(ch.id, []);
    recordedByChapter.get(ch.id).push(id);
  }
  for (const [ch, ids] of recordedByChapter) {
    const bundle = await localJson('data/stories/'+ch+'.json');
    for (const id of ids) {
      const paths = recorded.filter(s => s.scene === id);
      if (profile.finished.includes(id)) paths.push({ at:Infinity, answers:{} });
      for (const save of paths) {
        // With no recorded answer routeFor stops at the first undecided branch.
        for (const frame of routeFor(bundle[id],save.answers)) {
          if (frame.step > save.at) break;
          discover(profile,frame,id,galleryById);
          if ((!frame.flags.includes('blank') || frame.fadeToBlack) && profile.seen.includes(frame.bg) && !profile.origins[frame.bg]) profile.origins[frame.bg] = id;
        }
      }
    }
  }
  await persist();
}
async function boot() {
  const splash = document.querySelector('#splash');
  const shown = new Promise(resolve => {
    splash.addEventListener('animationend', resolve, {once:true});
    setTimeout(resolve, 2500);
  });
  const [catalog, people, storage] = await Promise.all([
    localJson('data/catalog.json'),
    localJson('data/dolls.json'),
    desktop.read(),
  ]);
  data = catalog;
  const featured = [55, 54, 57, 56, 143, 103, 101, 65, 122];
  const sortWeight = (d) => (featured.includes(d.id) ? featured.indexOf(d.id) - 1000 : d.id);
  dossiers = people.sort((a, b) => sortWeight(a) - sortWeight(b));
  peopleById = new Map(dossiers.map(d=>[d.id,d]));
  chapterById = new Map(data.chapters.map((c) => [c.id, c]));
  sceneById = new Map(data.chapters.flatMap((c) => c.scenes.map((s) => [s.id, { ...s, chapter: c }])));
  galleryById = new Map(data.gallery.map((g) => [g.image, g]));
  profile = restoreProfile(storage.data, sceneById, galleryById, dossiers, data.aliases);
  if (storage.data && storage.data.progression !== 2) await migrateOldSave();
  refreshLocks();
  titleImage = titleArt(profile, sceneById, galleryById);
  await shown;
  splash.remove();
  renderPage();
  if (storage.recovered) toast('已从本地备份恢复存档。');
}
window.addEventListener('beforeunload', () => {
  if (profile) desktop.flush(profile);
});
boot().catch((error) => {
  console.error(error);
  document.querySelector('#splash')?.remove();
  screen.innerHTML =
    '<div class="boot"><strong>本地档案未能载入</strong><p>' +
    esc(error.message) +
    '</p><p>请使用安装程序修复游戏文件。</p></div>';
});
