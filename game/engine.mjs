export const defaults = Object.freeze({
  speed: 26,
  delay: 3,
  volume: 55,
  effects: 45,
  textSize: 22,
  motion: true,
});

const bounded = (v, fallback, min, max) =>
  typeof v === 'number' && Number.isFinite(v) ? Math.max(min, Math.min(max, v)) : fallback;
export function restoreProfile(raw, sceneIds, artIds, people = [], aliases = {}) {
  const src = raw?.version === 1 ? raw : {};
  const settings = src.settings || {};
  const snapshot = (s, withTrail = true) => {
    if (!s || !sceneIds.has(aliases[s.scene] || s.scene) || !Number.isInteger(s.at) || s.at < 0) return null;
    const answers = {};
    for (const [k, v] of Object.entries(s.answers || {})) {
      if (/^\d{1,7}$/.test(k) && Number.isInteger(v) && v >= 0 && v <= 500) answers[k] = v;
    }
    const result = {
      scene: aliases[s.scene] || s.scene,
      at: s.at,
      answers,
      end: s.end === true,
      time: typeof s.time === 'number' && Number.isFinite(s.time) ? s.time : 0,
      preview: String(s.preview || '').slice(0, 150),
      image: /^[a-f0-9]{20}\.webp$/.test(s.image) ? s.image : '',
    };
    if (withTrail && Array.isArray(s.trail)) {
      result.trail = s.trail.slice(0,8).filter(e=>people.some(d=>d.id===e?.doll)).map(e=>({
        save:snapshot(e.save,false), prior:snapshot(e.prior,false), doll:e.doll,
        tab:['装扮','出场'].includes(e.tab)?e.tab:'简介', skin:Number.isInteger(e.skin)?e.skin:0,
      }));
    }
    return result;
  };
  const validIds = (list, ids) => [...new Set((Array.isArray(list) ? list : []).filter((x) => ids.has(x)))];
  const mapped = (list) => (Array.isArray(list) ? list : []).map(k => aliases[k] || k);
  const met = validIds(src.met, new Set(people.map(d => d.id)));
  const auto = snapshot(src.auto);
  const slots = Array.from({ length: 6 }, (_, i) => snapshot(src.slots?.[i]));
  const finished = validIds([...mapped(src.finished), ...[auto,...slots].filter(s=>s?.end).map(s=>s.scene)], sceneIds);
  const wardrobe = {};
  for (const d of people) {
    const pref = src.wardrobe?.[d.id];
    const costume = d.skins?.find(s => s.id === pref?.skin && finished.includes(s.scene));
    if (costume && met.includes(d.id)) wardrobe[d.id] = { skin: costume.id, custom: pref.custom === true };
  }
  const seen = validIds(src.seen, artIds);
  const origins = Object.fromEntries(seen.filter(k => sceneIds.has(aliases[src.origins?.[k]] || src.origins?.[k])).map(k => [k, aliases[src.origins[k]] || src.origins[k]]));
  return {
    version: 1,
    progression: 2, auto, slots, finished, seen, met, origins, wardrobe,
    legacy: validIds(src.progression === 2 ? mapped(src.legacy) : [auto, ...slots].filter(Boolean).map(s => s.scene), sceneIds),
    settings: {
      speed: bounded(settings.speed, defaults.speed, 0, 65),
      delay: bounded(settings.delay, defaults.delay, 1, 10),
      volume: bounded(settings.volume, defaults.volume, 0, 100),
      effects: bounded(settings.effects, defaults.effects, 0, 100),
      textSize: bounded(settings.textSize, defaults.textSize, 16, 32),
      motion: settings.motion !== false,
      muted: settings.muted === true,
    },
  };
}

// Replay stage changes and decisions from the start. Saves only need the stable script ID,
// instruction position and selected branches, including when restored on a choice screen.
export function routeFor(program, answers = {}) {
  let branch = null;
  let bg = '',
    music = '',
    paused = false;
  const flags = new Set();
  const route = [];
  for (let step = 0; step < program.length; step++) {
    const e = program[step];
    if (e.set !== undefined) {
      branch = e.set;
      continue;
    }
    if (e.when !== undefined && branch !== 0 && e.when !== branch) continue;
    if (e.choices) {
      const previous = route.at(-1);
      route.push({
        ...previous,
        step,
        bg,
        music: paused ? '' : music,
        flags: [...flags],
        fadeToBlack: false,
        sounds: [],
        choices: e.choices,
        text: previous?.text || '',
        speaker: previous?.speaker || '',
        sprites: previous?.sprites || [],
      });
      const selected = answers[step];
      if (!e.choices.some(([value]) => value === selected)) break;
      branch = selected;
      continue;
    }
    if (e.bg !== undefined) bg = e.bg;
    if (e.music !== undefined) {
      music = e.music;
      paused = false;
    }
    if (e.pauseMusic !== undefined) paused = e.pauseMusic;
    for (const f of e.flags || []) {
      if (f.startsWith('!')) flags.delete(f.slice(1));
      else flags.add(f);
    }
    route.push({
      step,
      bg,
      music: paused ? '' : music,
      flags: [...flags],
      fadeToBlack: !!e.bg && flags.has('blank') && (e.flags || []).includes('blank'),
      sounds: e.sounds || [],
      sprites: e.sprites || [],
      met: e.met || [],
      voiceActor: e.voiceActor || 0,
      speaker: e.speaker || '',
      text: e.text || '',
    });
  }
  return route;
}

export function choose(answers, step, value) {
  const prior = Object.fromEntries(Object.entries(answers).filter(([position]) => Number(position) < step));
  return { ...prior, [step]: value };
}

// A completed bookmark from the free-browsing edition can be revisited. Only a
// contiguous prefix of the main story opens later chapters and dated side stories.
export function accessFor(chapters, profile) {
  const finished = new Set(profile.finished), met = new Set(profile.met);
  const legacy = new Set(profile.legacy);
  const reached = new Set(), allowed = new Set();
  let mainOpen = true;
  for (const ch of chapters.filter(c => c.group === 'main')) {
    for (const s of ch.scenes) {
      if (s.optional) continue;
      if (mainOpen) {
        allowed.add(s.id);
        if (finished.has(s.id)) reached.add(s.id);
        else mainOpen = false;
      }
    }
  }
  for (const ch of chapters) {
    let chainOpen = true;
    for (const s of ch.scenes) {
      const gate = (!s.gate || reached.has(s.gate)) && (!ch.owner || met.has(ch.owner));
      if (ch.group === 'main') {
        if (s.optional && (!s.after || reached.has(s.after)) && gate) allowed.add(s.id);
      } else {
        if (gate && chainOpen && (!s.after || finished.has(s.after))) allowed.add(s.id);
        if (ch.flow === 'chain' && !s.optional && !finished.has(s.id)) chainOpen = false;
      }
    }
  }
  return new Set([...allowed, ...finished, ...legacy]);
}

export function discover(profile, frame, scene, gallery) {
  const dark = frame.flags.includes('blank');
  const encountered = dark ? [frame.voiceActor].filter(Boolean) : frame.met || [];
  for (const id of encountered) if (!profile.met.includes(id)) profile.met.push(id);
  if (dark && !frame.fadeToBlack) return;
  if (gallery.has(frame.bg) && !profile.seen.includes(frame.bg)) {
    profile.seen.push(frame.bg);
    profile.origins[frame.bg] = scene;
  }
}

export function titleArt(profile, scenes, gallery, random = Math.random, previous = '') {
  const owned = profile.seen.map(image => {
    const art = gallery.get(image);
    const ch = scenes.get(profile.origins[image] || art?.scene)?.chapter;
    return art?.featured && ch ? { image, chapter:ch } : null;
  }).filter(Boolean);
  if (!owned.length) return '';
  const newest = owned.reduce((latest, item) => {
    const era = (item.chapter.era ?? 0) - (latest.chapter.era ?? 0);
    if (era) return era > 0 ? item : latest;
    return (item.chapter.release || '') >= (latest.chapter.release || '') ? item : latest;
  });
  const candidates = owned.filter(x => x.chapter.id === newest.chapter.id);
  const pool = candidates.length > 1 ? candidates.filter(x=>x.image!==previous) : candidates;
  return pool[Math.floor(random() * pool.length)].image;
}

export function spriteFor(sprite, wardrobe, people, finished) {
  const [original, , , , actor] = sprite;
  const pref = wardrobe[actor];
  if (!pref?.custom) return original;
  const skin = people.get(actor)?.skins.find(s => s.id === pref.skin);
  return skin && finished.includes(skin.scene) ? skin.image : original;
}
