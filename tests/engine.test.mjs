import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { accessFor, choose, discover, routeFor, restoreProfile, spriteFor, titleArt } from '../game/engine.mjs';

const script = [
  { text: '交汇', bg: 'hall', music: 'theme' },
  {
    choices: [
      [1, '进门'],
      [2, '等候'],
    ],
  },
  { when: 1, bg: 'room', text: '屋内' },
  { when: 2, bg: 'garden', text: '花园' },
  { text: '回信' },
  {
    choices: [
      [1, '署名'],
      [2, '寄出'],
    ],
  },
  { when: 2, text: '送达' },
];
test('restoring a branch keeps the scene and prevents unchosen dialogue from leaking', () => {
  assert.equal(routeFor(script).length, 2);
  const decisions = choose({}, 1, 2);
  const route = routeFor(script, decisions);
  assert.deepEqual(
    route.filter((x) => !x.choices).map((x) => x.text),
    ['交汇', '花园', '回信']
  );
  assert.equal(route.at(-1).bg, 'garden');
  assert.deepEqual(choose({ ...decisions, 5: 1 }, 1, 1), { 1: 1 });
  const valid = restoreProfile(
    { version: 1, auto: { scene: 'a', at: 3, answers: decisions }, slots: [] },
    new Set(['a']),
    new Set()
  );
  assert.equal(routeFor(script, valid.auto.answers).find((x) => x.step === valid.auto.at).text, '花园');
  assert.equal(valid.slots.length, 6);
});
test('a pause and a cue to resume preserve the active music', () => {
  const route = routeFor([
    { music: 'a', text: '1' },
    { pauseMusic: true, text: '2' },
    { pauseMusic: false, text: '3' },
  ]);
  assert.deepEqual(
    route.map((x) => x.music),
    ['a', '', 'a']
  );
});

test('only a contiguous main route opens dated chapters; named encounters open costume stories independently', () => {
  const chapters = [
    {group:'main',scenes:[{id:'intro'},{id:'night',optional:true,after:'intro',gate:'second'},{id:'second'},{id:'third'}]},
    {group:'event',flow:'chain',scenes:[{id:'event1',gate:'second'},{id:'event2',gate:'second',after:'event1'}]},
    {group:'skin',flow:'collection',owner:55,scenes:[{id:'letter1'},{id:'letter2'}]},
  ];
  const profile = {finished:['third'],legacy:['bookmark'],met:[]};
  assert.deepEqual([...accessFor(chapters, profile)].sort(), ['bookmark','intro','third']);
  profile.finished.push('intro');
  profile.met.push(55);
  let available = accessFor(chapters,profile);
  assert.ok(available.has('second') && available.has('letter1') && available.has('letter2'));
  assert.ok(!available.has('night') && !available.has('event1'));
  profile.finished.push('second');
  available = accessFor(chapters,profile);
  assert.ok(available.has('night') && available.has('event1') && !available.has('event2'));
  profile.finished.push('event1');
  assert.ok(accessFor(chapters,profile).has('event2'));
});

test('art and encounters come from the chosen visible frame, including a named voice on a black screen', () => {
  const p={seen:[],met:[],origins:{}};
  const art=new Set(['left','right','farewell','hidden']);
  const frames=routeFor([{choices:[[1,'甲'],[2,'乙']]},{when:1,text:'甲',bg:'left',met:[1]},
    {when:2,text:'乙',bg:'right',met:[2]},{flags:['blank'],text:'声音',met:[3,4],voiceActor:3},
    {bg:'hidden',text:'暗场'},{bg:'farewell',flags:['blank'],text:'画面渐黑'}],{0:2});
  for (const f of frames) discover(p,f,'scene',art);
  assert.deepEqual(p,{seen:['right','farewell'],met:[2,3],origins:{right:'scene',farewell:'scene'}});
});

test('title art belongs to the furthest chapter with obtained art, prefers its illustrations and varies on return', () => {
  const scenes = new Map(['old','new'].map((id,era)=>[id,{chapter:{id,era}}]));
  const gallery = new Map(['a','b','c','d','e'].map(k=>[k,{scene:'old',featured:k!=='c'}]));
  const p={seen:[],origins:{a:'old',b:'new',c:'new',d:'new',e:'old'}};
  assert.equal(titleArt(p,scenes,gallery),'');
  p.seen=['a','c'];
  assert.equal(titleArt(p,scenes,gallery),'a');
  p.seen.push('b','d','e');
  assert.equal(titleArt(p,scenes,gallery,()=>0),'b');
  assert.equal(titleArt(p,scenes,gallery,()=>0,'b'),'d');
});

test('costume preferences and dossier return positions survive disk storage and old scene IDs', () => {
  const people=[{id:1,skins:[{id:10,scene:'s1',image:'one'}]},{id:2,skins:[{id:20,scene:'s2',image:'two'}]}];
  const scenes=new Set(['entry','s1','s2']);
  const save={scene:'old',at:1,answers:{0:2}};
  const p=restoreProfile({version:1,met:[1,2],finished:['s1','s2'],wardrobe:{1:{skin:10,custom:true},2:{skin:20,custom:false}},
    auto:{scene:'s1',at:0,trail:[{doll:1,tab:'装扮',skin:10,save,prior:save}]},slots:[save]},
    scenes,new Set(),people,{old:'entry'});
  assert.equal(p.slots[0].scene,'entry');
  assert.equal(p.auto.trail[0].save.scene,'entry');
  assert.equal(p.auto.trail[0].save.answers[0],2);
  const byId=new Map(people.map(x=>[x.id,x]));
  const sprite=(who)=>['default',false,true,false,who];
  assert.equal(spriteFor(sprite(1),p.wardrobe,byId,p.finished),'one');
  assert.equal(spriteFor(sprite(2),p.wardrobe,byId,p.finished),'default');
  assert.equal(spriteFor(sprite(1),p.wardrobe,byId,['s2']),'default');
});
test('M16A1 uses her original AR Team portrait in the dossier, prologue and wardrobe letters', () => {
  const read = name => JSON.parse(readFileSync(new URL('../game/data/' + name, import.meta.url)));
  const doll = read('dolls.json').find(d => d.id === 54);
  const original = createHash('sha256').update('/images/m16/pic_M16A1.png').digest('hex').slice(0,20) + '.webp';
  const {chapters} = read('catalog.json');
  assert.equal(doll.image, original);
  const opening = read('stories/' + chapters[0].id + '.json')[chapters[0].scenes[0].id];
  assert.ok(opening.some(e => e.sprites?.some(s => s[4] === doll.id && s[0] === original)));
  const wardrobe = chapters.find(c => c.group === 'skin' && c.owner === doll.id);
  const scripts = read('stories/' + wardrobe.id + '.json');
  for (const skin of doll.skins.filter(s => s.kind === '装扮寄语')) {
    assert.ok(scripts[skin.scene].every(e => e.sprites?.some(s => s[4] === doll.id && s[0] === original)));
  }
  const outfit = doll.skins.find(s => s.id === 4506);
  assert.notEqual(outfit.image, original);
  const preference = {54:{skin:4506, custom:true}};
  const sprite = [original,false,false,false,54];
  const people = new Map([[54,doll]]);
  assert.equal(spriteFor(sprite,preference,people,[]),original);
  assert.equal(spriteFor(sprite,preference,people,[outfit.scene]),outfit.image);
});

test('every packaged section plays, every collectible can appear, and each dossier has an independent encounter', () => {
  const catalog = JSON.parse(readFileSync(new URL('../game/data/catalog.json', import.meta.url)));
  const people = JSON.parse(readFileSync(new URL('../game/data/dolls.json', import.meta.url)));
  const visible = new Set(), encountered = new Set();
  let menuCount = 0;
  for (const chapter of catalog.chapters) {
    const scripts = JSON.parse(
      readFileSync(new URL('../game/data/stories/' + chapter.id + '.json', import.meta.url))
    );
    for (const [id, events] of Object.entries(scripts)) {
      const paths = [{}], expanded = new Set(), choices = new Set();
      while (paths.length) {
        const answers = paths.pop();
        const route = routeFor(events, answers);
        assert.ok(route.length, id);
        for (const frame of route) {
          const dark = frame.flags.includes('blank');
          if ((!dark || frame.fadeToBlack) && frame.bg) visible.add(frame.bg);
          if (!chapter.owner) {
            for (const who of dark ? [frame.voiceActor] : frame.met || []) if (who) encountered.add(who);
          }
        }
        const last = route.at(-1);
        if (!last.choices || last.choices.some(([v]) => v === answers[last.step])) continue;
        choices.add(last.step);
        // A branch writes the game's single branch register. At the same choice
        // with the same stage state, its suffix can be checked once.
        const state = JSON.stringify([last.step,last.bg,last.music,[...last.flags].sort()]);
        if (expanded.has(state)) continue;
        expanded.add(state);
        for (const [key] of last.choices) paths.push(choose(answers,last.step,key));
      }
      menuCount += choices.size;
    }
  }
  assert.equal(menuCount, catalog.counts.choices);
  assert.deepEqual(catalog.gallery.filter(g => !visible.has(g.image)).map(g => g.image), []);
  assert.deepEqual(people.filter(d => !encountered.has(d.id)).map(d => d.name), []);
});

test('the full campaign can be cleared in order without reading an optional story', () => {
  const {chapters} = JSON.parse(readFileSync(new URL('../game/data/catalog.json', import.meta.url)));
  const story = chapters.filter(c=>c.group==='main').flatMap(c=>c.scenes.filter(s=>!s.optional));
  const progress = {finished:[], met:[], legacy:[]};
  for (let i=0;i<story.length;i++) {
    const readable = accessFor(chapters,progress);
    assert.ok(readable.has(story[i].id),story[i].id);
    if (i+1<story.length) assert.ok(!readable.has(story[i+1].id),story[i+1].id);
    progress.finished.push(story[i].id);
  }
});
