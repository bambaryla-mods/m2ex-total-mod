'use strict';
/* app.js - the unit list and the unit page. */

const $ = id => document.getElementById(id);
const enc = encodeURIComponent;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ROW_H = 56;

const S = { units: [], orphans: {}, shown: [], kinds: {}, sel: null, model: null, gen: 0,
            marks: new Set(), cur: null, members: null };
const markKey = u => `${u.source}|${String(u.type).toLowerCase()}`;
const sameKey = (source, type, i, action = 'same') => `${source}|${String(type).toLowerCase()}|${i}|${action}`;
const isMarked = u => S.marks.has(markKey(u));
let viewer = null;

async function getJSON(url){
  const r = await fetch(url);
  const d = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(d.error || r.statusText);
  return d;
}

async function boot(){
  // dark mode and the model light level are kept in this browser
  const dk = new URLSearchParams(location.search).get('dark');   // ?dark=1 / ?dark=0 sets it too
  if(dk === '1' || dk === '0') localStorage.setItem('uv-dark', dk);
  $('dark').checked = localStorage.getItem('uv-dark') === '1';
  document.documentElement.classList.toggle('dark', $('dark').checked);
  $('dark').addEventListener('change', () => {
    document.documentElement.classList.toggle('dark', $('dark').checked);
    localStorage.setItem('uv-dark', $('dark').checked ? '1' : '0');
  });
  $('m-light').value = localStorage.getItem('uv-light') || '100';
  $('m-light').addEventListener('input', () => {
    localStorage.setItem('uv-light', $('m-light').value);
    if(viewer){ viewer.light = +$('m-light').value / 100; viewer.draw(); }
  });
  const srcs = await getJSON('/api/sources');
  srcs.forEach(s => { S.kinds[s.name] = s.kind;
    $('src').insertAdjacentHTML('beforeend', `<option value="${esc(s.name)}">${esc(s.name)}</option>`); });
  // the stat tables tab (stattables.js) edits SS6.3's stat generator: only with an SS6.3 source
  if(!S.kinds['SS6.3']) $('mode').querySelector('option[value="stats"]').remove();
  $('mode').addEventListener('input', onMode);
  const p0 = new URLSearchParams(location.search);
  if(p0.get('mode') === 'stats' && S.kinds['SS6.3']){       // ?mode=stats&table=nation (the units load behind it)
    $('mode').value = S.mode = 'stats';
    StatTables.show(p0.get('table'));
  }
  await loadUnits();
  ['q','src','merge','f-group','f-sub','f-tier','f-tags'].forEach(id => $(id).addEventListener('input', filter));
  $('f-fac').addEventListener('input', () => { $('f-group').value = ''; $('f-sub').value = ''; filter(); });
  if(S.kinds['SS6.3'] === 'live') await loadSSFilters();
  try { (await getJSON('/api/marks')).to_delete.forEach(m => S.marks.add(markKey(m))); } catch(e){}
  S.same = new Map();
  try { (await getJSON('/api/same')).same.forEach(m => S.same.set(sameKey(m.source, m.type, m.index, m.action || 'same'), m)); } catch(e){}
  $('u-del').addEventListener('change', () => { if(S.cur) setMarks([S.cur], $('u-del').checked); });
  S.picks = new Map();                        // tiers picked with the unit page's checkboxes (config/tiers.json)
  try { (await getJSON('/api/tiers')).tiers.forEach(t => S.picks.set(markKey(t), t.tier)); } catch(e){}
  document.querySelectorAll('#u-tiers input').forEach(b => b.addEventListener('change', () => pickTier(b)));
  await loadTags();
  S.notes = new Map();
  try { (await getJSON('/api/notes')).comments.forEach(c => S.notes.set(markKey(c), c.comment)); } catch(e){}
  $('u-note').addEventListener('input', () => { clearTimeout(S.noteTimer); $('u-note-state').textContent = '…';
    S.noteTimer = setTimeout(saveNote, 500); });
  $('u-note').addEventListener('change', saveNote);
  $('list').addEventListener('scroll', () => paint(false));
  document.addEventListener('keydown', onKey);
  // clicks are handled on the list itself, by the row the button went DOWN on:
  // a redraw between press and release (scrolling) would otherwise eat the click
  let pressed = null;
  $('rows').addEventListener('pointerdown', e => {
    const el = e.target.closest('.item');
    pressed = el ? S.shown[+el.dataset.i] : null;
  });
  $('rows').addEventListener('click', e => {
    const el = e.target.closest('.item');
    const u = el ? S.shown[+el.dataset.i] : pressed;
    pressed = null;
    if(u) pick(u);
  });
  $('list').addEventListener('pointerup', e => {
    // released over the gap a redraw left: still pick the pressed row
    if(pressed && !e.target.closest('.item')){ const u = pressed; pressed = null; pick(u); }
  });
  window.addEventListener('resize', paint);
  $('u-fac').addEventListener('change', () => showCards(S.sel));
  $('m-lod').addEventListener('change', () => loadGeometry());
  $('m-skin').addEventListener('change', () => loadSkin());
  $('m-anim').addEventListener('change', () => loadAnim(true));
  $('m-play').addEventListener('click', () => setPlaying(!(viewer && viewer.playing)));
  $('m-speed').addEventListener('change', () => { if(viewer) viewer.speed = +$('m-speed').value; });
  $('m-time').addEventListener('input', () => {
    if(!viewer || !viewer.anim) return;
    setPlaying(false);
    viewer.seek(+$('m-time').value / 1000 * viewer.anim.length);
  });
  // ?source=X&type=Y opens that unit; ?source=X&entry=Y that model
  const p = new URLSearchParams(location.search);
  if(p.get('source') && p.get('entry')){
    $('src').value = p.get('source'); $('mode').value = 'orphans';
    await filter();
    pick({orphan: true, name: p.get('entry'), type: p.get('entry'), source: p.get('source')});
    return;
  }
  if(p.get('source')) $('src').value = p.get('source');
  if(p.get('q')) $('q').value = p.get('q');
  // SS6.3 filters: ?source=SS6.3&fac=commonwealth&group=polonus&sub=rohan
  [['fac', 'f-fac'], ['group', 'f-group'], ['sub', 'f-sub'], ['tier', 'f-tier'], ['tags', 'f-tags']].forEach(([k, id]) => { if(p.get(k)) $(id).value = p.get(k); });
  await filter();
  if(p.get('source') && p.get('type')){
    const u = S.units.find(u => u.source === p.get('source') && u.type.toLowerCase() === p.get('type').toLowerCase());
    if(u){
      const row = S.shown.find(r => r === u || (r.members && r.members.includes(u)));
      const i = S.shown.indexOf(row);
      if(i >= 0) $('list').scrollTop = Math.max(0, (i - 3) * ROW_H);
      S.wantAnim = p.get('anim') ? {name: p.get('anim'), t: p.get('t')} : null;
      if(row && row.members){ S.sel = row; paint(); showMembers(row.members, u); pick(u, true); }
      else pick(u);
    }
  }
}

async function loadUnits(){
  $('count').textContent = 'Loading units…';
  const r = await fetch('/api/units');
  S.units = await r.json();
  S.errors = JSON.parse(r.headers.get('X-Source-Errors') || '{}');
  S.units.forEach(u => { u._q = [u.name, u.type, u.dictionary, u.source, ...(u.factions||[])].join(' ').toLowerCase(); });
}

/* The mode menu. "Stat tables" hands the sidebar and the main area to stattables.js; leaving it with unsaved
   table edits asks first, and after a write there the unit list loads again (the numbers changed). */
async function onMode(){
  const m = $('mode').value;
  if(S.mode === 'stats' && m !== 'stats'){
    if(StatTables.dirty() && !confirm(`Leave the stat tables? Your unsaved edits in ${StatTables.dirtyNames().join(', ')} are dropped.`)){
      $('mode').value = 'stats';
      return;
    }
    const wrote = StatTables.hide();
    S.mode = m;
    if(!wrote) return filter();
    // the numbers changed: the list loads again and the unit that was open shows its new entry
    const was = S.cur && !S.cur.orphan ? {source: S.cur.source, type: String(S.cur.type).toLowerCase()} : null;
    await loadUnits();
    await filter();
    const u = was && S.units.find(x => x.source === was.source && String(x.type).toLowerCase() === was.type);
    if(u) pick(u);
  }
  S.mode = m;
  if(m === 'stats') return StatTables.show(new URLSearchParams(location.search).get('table'));
  filter();
}

/* SS6.3 only: faction (ownership), and for the Commonwealth its schools and
   peoples (one menu) and its protectorate subregions - from /api/ss63meta */
async function loadSSFilters(){
  try { S.ss = await getJSON('/api/ss63meta'); } catch(e){ S.ss = null; return; }
  const n = new Map();
  S.units.filter(u => u.source === 'SS6.3').forEach(u => (u.factions || []).forEach(f => n.set(f, (n.get(f) || 0) + 1)));
  $('f-fac').insertAdjacentHTML('beforeend', [...n.keys()].sort()
    .map(f => `<option value="${esc(f)}">${esc(f)} (${n.get(f)})</option>`).join(''));
  const cw = S.units.filter(u => u.source === 'SS6.3' && (u.factions || []).includes('commonwealth'));
  const count = pred => cw.filter(pred).length;
  const groups = S.ss.groups.map(g => [g.id, g.label, count(u => ssInfo(u).groups.includes(g.id))]);
  $('f-group').innerHTML = '<option value="">All schools &amp; peoples</option>'
    + groups.filter(g => g[2]).map(([id, label, k]) => `<option value="${esc(id)}">${esc(label)} (${k})</option>`).join('')
    + `<option value="-">no Commonwealth recruit line (${count(u => !ssInfo(u).groups.length)})</option>`;
  tierOptions();
  $('f-sub').innerHTML = '<option value="">All subregions</option>'
    + S.ss.subregions.map(s => [s, count(u => ssInfo(u).regions.includes(s.id))]).filter(x => x[1])
        .map(([s, k]) => `<option value="${esc(s.id)}" title="${esc(s.regions.join(', '))}">${esc(s.label)}`
          + `${s.regions.length ? ' – ' + esc(s.regions.join(', ').replace(/_/g, ' ')) : ''} (${k})</option>`).join('');
}
/* the tier menu, with counts (rebuilt after a pick; keeps the chosen value) */
function tierOptions(){
  if(!S.ss) return;
  const ssu = S.units.filter(u => u.source === 'SS6.3'), keep = $('f-tier').value;
  $('f-tier').innerHTML = '<option value="">All tiers</option>'
    + (S.ss.tiers || []).map(t => [t, ssu.filter(u => tierOf(u) === t.id).length]).filter(x => x[1] || x[0].id === keep)
        .map(([t, k]) => `<option value="${esc(t.id)}">${esc(t.label)} (${k})</option>`).join('')
    + `<option value="-">no tier (${ssu.filter(u => !tierOf(u)).length})</option>`;
  $('f-tier').value = keep;
}
const NO_SS = {groups: [], regions: [], tier: '', tier_src: ''};
const ssInfo = u => (S.ss && S.ss.units[String(u.type).toLowerCase()]) || NO_SS;
/* SS6.3 tier of a unit ('' when none, or not an SS6.3 unit) and its label */
/* a unit's tier: the one picked with the checkboxes, else what SS6.3's files say ('' = none) */
const picked = u => (S.picks && S.picks.get(markKey(u))) || '';
const tierOf = u => picked(u) || (u.source === 'SS6.3' ? (ssInfo(u).tier || '') : '');
const TIER_LABELS = {volunteer: 'Volunteers', militia: 'Militia', prof: 'Professional', elite: 'Elite', royal: 'Royal'};
const tierLabel = t => TIER_LABELS[t] || t;
const tierWhy = u => {
  const own = u.source === 'SS6.3' && ssInfo(u).tier ? `${tierLabel(ssInfo(u).tier)} from ${ssInfo(u).tier_src}` : '';
  return picked(u) ? `Your pick (config/tiers.json)${own ? `; SS6.3 says ${own}` : ''}` : `SS6.3 tier, from ${own ? ssInfo(u).tier_src : '?'}`;
};
const tierTag = u => ` <span class="tag tier-${esc(tierOf(u))}${picked(u) ? ' picked' : ''}" title="${esc(tierWhy(u))}">${esc(tierLabel(tierOf(u)))}</span>`;

function showTier(u){
  const tier = tierOf(u);
  $('u-tier').hidden = !tier;
  $('u-tier').className = `tag tier-${tier}${picked(u) ? ' picked' : ''}`;
  $('u-tier').textContent = tier ? tierLabel(tier) : '';
  $('u-tier').title = tier ? tierWhy(u) : '';
  document.querySelectorAll('#u-tiers input').forEach(b => { b.checked = b.dataset.tier === picked(u); });
}

/* a tier checkbox: ticking one picks that tier (the others untick), unticking clears the pick */
async function pickTier(box){
  const u = S.cur; if(!u) return;
  const tier = box.checked ? box.dataset.tier : '', k = markKey(u), was = picked(u);
  document.querySelectorAll('#u-tiers input').forEach(b => { if(b !== box) b.checked = false; });
  if(tier) S.picks.set(k, tier); else S.picks.delete(k);
  showTier(u); paint(); tierOptions();
  try {
    const r = await fetch('/api/tiers', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({source: u.source, type: u.type, name: u.name, tier})});
    if(!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
  } catch(e){
    if(was) S.picks.set(k, was); else S.picks.delete(k);
    if(S.cur === u) showTier(u);
    paint(); tierOptions();
    alert(`Tier not saved: ${e.message}`);
  }
}

function ssFilter(src){
  const on = src === 'SS6.3' && !!S.ss && $('mode').value !== 'orphans';
  $('ss-filters').hidden = !on;
  const fac = on ? $('f-fac').value : '';
  const cw = fac === 'commonwealth';
  $('ss-cw').hidden = !cw;
  const grp = cw ? $('f-group').value : '', sub = cw ? $('f-sub').value : '';
  const tier = on ? $('f-tier').value : '', tags = on ? $('f-tags').value : '';
  if(!fac && !tier && !tags) return null;
  return u => u.source === 'SS6.3' && (!fac || (u.factions || []).includes(fac))
    && (!tier || (tier === '-' ? !tierOf(u) : tierOf(u) === tier))
    && (!tags || tagState(u) === tags)
    && (!grp || (grp === '-' ? !ssInfo(u).groups.length : ssInfo(u).groups.includes(grp)))
    && (!sub || ssInfo(u).regions.includes(sub));
}

async function filter(){
  const q = $('q').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const src = $('src').value, mode = $('mode').value;
  const ss = ssFilter(src), keep = u => !ss || ss(u);
  if(mode === 'orphans'){
    if(!src){ S.shown = []; $('count').textContent = 'Pick a source to list its models without a unit.'; return paint(); }
    if(!S.orphans[src]) S.orphans[src] = (await getJSON(`/api/orphans?source=${enc(src)}`))
        .map(name => ({orphan: true, name, type: name, source: src, _q: name.toLowerCase()}));
    S.shown = S.orphans[src].filter(r => q.every(w => r._q.includes(w)));
  } else if(mode === 'marked'){
    S.shown = S.units.filter(u => isMarked(u) && (!src || u.source === src) && keep(u) && q.every(w => u._q.includes(w)));
    S.unitCount = S.shown.length;
  } else {
    const hits = S.units.filter(u => (!src || u.source === src) && keep(u) && q.every(w => u._q.includes(w)));
    S.shown = $('merge').checked ? mergeRows(hits) : hits;
    S.unitCount = hits.length;
  }
  const bad = Object.keys(S.errors || {});
  const merged = mode === 'units' && $('merge').checked && S.unitCount !== S.shown.length;
  $('count').textContent = `${S.shown.length.toLocaleString()} ${mode === 'orphans' ? 'models' : merged ? 'models' : mode === 'marked' ? 'units marked to delete' : 'units'}`
    + (merged ? ` (${S.unitCount.toLocaleString()} units)` : '')
    + (bad.length ? ` · could not read: ${bad.join(', ')}` : '');
  $('count').title = bad.map(k => `${k}: ${S.errors[k]}`).join('\n');
  $('list').scrollTop = 0;
  paint();
}

/* Units that look the same (same visible mesh, by content, across mods) share
   one row: the first unit stands for the row, the rest are its members. Ships
   and artillery carry no key and stay single. */
function mergeRows(units){
  const rows = [], byKey = new Map();
  for(const u of units){
    if(!u.vis){ rows.push(u); continue; }
    let g = byKey.get(u.vis);
    if(!g){ g = Object.assign({}, u, {members: [u]}); byKey.set(u.vis, g); rows.push(g); }
    else g.members.push(u);
  }
  return rows.map(r => r.members && r.members.length === 1 ? r.members[0] : r);
}

function paint(force){
  const list = $('list');
  $('spacer').style.height = (S.shown.length * ROW_H) + 'px';
  const first = Math.max(0, Math.floor(list.scrollTop / ROW_H) - 5);
  const last = Math.min(S.shown.length, first + Math.ceil(list.clientHeight / ROW_H) + 10);
  // a scroll that keeps the same rows on screen redraws nothing
  const sig = `${first}:${last}:${S.shown.length}`;
  if(force === false && sig === S.painted) return;
  S.painted = sig;
  const rows = $('rows');
  rows.style.top = (first * ROW_H) + 'px';
  rows.innerHTML = S.shown.slice(first, last).map((u, i) => {
    const k = S.kinds[u.source] || 'library';
    const img = u.orphan ? '' : (u.card ? `<img loading="lazy" src="/card?source=${enc(u.source)}&type=${enc(u.type)}&kind=card" alt="">` : '<img alt="">');
    const sel = S.sel && S.sel.source === u.source && S.sel.type === u.type ? ' sel' : '';
    const more = u.members ? u.members.length - 1 : 0;
    const srcs = u.members ? [...new Set(u.members.map(m => m.source))] : [u.source];
    const sub = more
      ? `${more} more: ${u.members.slice(1, 4).map(m => m.name).join(', ')}${more > 3 ? '…' : ''}`
      : `${u.orphan ? 'model entry' : u.type}${u.factions && u.factions.length ? ' · ' + u.factions.slice(0,4).join(', ') : ''}`;
    const kk = S.kinds[srcs[0]] || 'library';
    const tags = `<span class="tag ${kk === 'live' ? 'live' : kk === 'base' ? 'base' : ''}">${esc(srcs[0])}</span>`
      + (srcs.length > 1 ? `<span class="tag" title="${esc(srcs.slice(1).join(', '))}">+${srcs.length - 1} mod${srcs.length > 2 ? 's' : ''}</span>` : '');
    const nMarked = u.members ? u.members.filter(isMarked).length : (isMarked(u) ? 1 : 0);
    const all = nMarked && nMarked === (u.members ? u.members.length : 1);
    const delTag = nMarked && !all ? ` <span class="tag del" title="marked to delete">&#10007; ${nMarked}/${u.members.length}</span>` : '';
    const notes = (u.members || [u]).map(m => S.notes && S.notes.get(markKey(m))).filter(Boolean);
    const noteTag = notes.length ? ` <span class="tag note" title="${esc(notes.join(' | '))}">&#9998;</span>` : '';
    const tiers = [...new Map((u.members || [u]).filter(tierOf).map(m => [tierOf(m), m])).values()];
    return `<div class="item${sel}${all ? ' marked' : ''}" data-i="${first + i}">${img}<div class="t"><div class="n">${esc(u.name)}`
      + `${tiers.map(tierTag).join('')}${more ? ` <span class="tag">×${more + 1}</span>` : ''}${delTag}${noteTag}</div>`
      + `<div class="s muted">${esc(sub)}</div></div><div class="tags">${tags}</div></div>`;
  }).join('');
}

async function pick(u, keepMembers){
  if(u.members && !keepMembers){
    S.sel = u; paint();
    showMembers(u.members, u.members[0]);
    return pick(u.members[0], true);
  }
  if(!keepMembers){ S.sel = u; paint(); $('u-members').hidden = true; S.members = null; }
  $('empty').hidden = true;
  const gen = ++S.gen;
  if(u.orphan){
    $('unit').hidden = true; $('u-details').hidden = true; $('edu-wrap').hidden = true;
    return showModels(u.source, [u.name], gen);
  }
  const d = await getJSON(`/api/unit?source=${enc(u.source)}&type=${enc(u.type)}`);
  if(gen !== S.gen) return;
  S.cur = u;
  // the member bar always describes the unit on screen: kept (with this unit
  // highlighted) only when it is one of the members, else hidden - so a slow
  // answer can never leave one row's bar over another unit
  if(S.members && S.members.includes(u)) showMembers(S.members, u);
  else { $('u-members').hidden = true; S.members = null; }
  $('u-del').checked = isMarked(u);
  $('unit').hidden = false; $('u-details').hidden = false;
  $('u-name').textContent = d.name;
  showTier(u);
  showTags(u, d);
  showNote(u);
  $('u-meta').textContent = [d.type, d.source, d.category, d['class'], (d.factions || []).join(', ')].filter(Boolean).join(' · ');
  // the game's text files write line breaks as a literal \n
  $('u-descr').textContent = (d.descr || d.descr_short || '').replace(/\\n/g, '\n').trim();
  const facs = d.card_factions || [];
  $('u-fac-wrap').hidden = !facs.length;
  $('u-fac').innerHTML = '<option value="">Default</option>' + facs.map(f => `<option>${esc(f)}</option>`).join('');
  showCards(u);
  $('edu-wrap').hidden = false;
  $('u-raw').textContent = d.raw || '';
  let note = d.model_error ? `Model file unreadable: ${d.model_error}` : '';
  if(d.by_name)
    $('u-meta').textContent += ` · ${d.source} gives this unit a stand-in model shared by many units; the model named after the unit is shown first`;
  showModelGroups(u.source, d.groups, d.models || [], gen, note, d.by_name);
}

/* Tags (armour, helmet, social class, training kind and level, homeland, species, nation): one row of
   checkboxes per group under the unit's name, for the units of the source the guesses are for (SS6.3). A unit's
   value is your pick (config/tags.json) or, without one, Claude's guess: the guess shows as a pale tick, so a
   right guess needs no click. Ticking a guess keeps it as your pick; ticking another box picks that; unticking
   your pick goes back to the guess. Nation is free text with the known nations as suggestions.
   Armour and helmet repeat once per armour-upgrade model of the unit (rows "Armor L3", group "armour@<i>", i =
   the model's place in the unit file): the server guesses each upgrade from the level before it (one step better),
   so the guesses of the later levels follow what you pick on the earlier ones.
   Rows whose guess Claude is not sure of (the guesses file's "unsure") say so; the list's tag menu finds the units
   that still have one. Picking the row (also the guessed box itself) settles it.
   What you picked on one unit is the guess on every unit with the same body (the same model, or the same body
   with other weapons): armour and helmet per level, and class, training kind, homeland and nation. Such a row
   says "as on <that unit>" and is not unsure; the server works it out (tag_from / from, and the unsure list). */
const tagKey = (u, g) => `${markKey(u)}|${g}`;
const tagPick = (u, g) => S.tagPicks.get(tagKey(u, g)) || '';
const tagGuess = (u, g) => {
  if(u.source !== S.tagSource) return '';
  if(S.tagUnit === u && S.unitGuess[g]) return S.unitGuess[g];
  return (S.tagGuess[String(u.type).toLowerCase()] || {})[g] || '';
};

/* the unit whose pick this row's guess is (the same body), '' when the guess is Claude's */
const tagFrom = (u, g) => (S.tagUnit === u && S.unitFrom[g]) || '';
/* the rows of this unit whose guess still wants a look (unsure, and not picked) */
const tagDoubts = u => u.source !== S.tagSource ? []
  : (S.tagUnsure[String(u.type).toLowerCase()] || []).filter(g => !tagPick(u, g) && !tagFrom(u, g));
/* for the list's tag menu: 'unsure' (a guess wants a look), 'none' (no pick, nothing unsure), 'mine' (picked) */
const tagState = u => {
  if(u.source !== S.tagSource || !S.tagGuess[String(u.type).toLowerCase()]) return '';
  return tagDoubts(u).length ? 'unsure' : S.tagFilled.has(markKey(u)) ? 'mine' : 'none';
};
function tagOptions(){
  S.tagFilled = new Set([...S.tagPicks.keys()].map(k => k.slice(0, k.lastIndexOf('|'))));
  const n = {unsure: 0, none: 0, mine: 0}, keep = $('f-tags').value;
  S.units.forEach(u => { const s = tagState(u); if(s) n[s]++; });
  $('f-tags').innerHTML = '<option value="">All tags</option>'
    + `<option value="unsure">Guess to check (${n.unsure})</option>`
    + `<option value="none">Guessed, not touched (${n.none})</option>`
    + `<option value="mine">Filled by you (${n.mine})</option>`;
  $('f-tags').value = keep;
}

async function loadTags(){
  S.tagGroups = []; S.tagPicks = new Map(); S.tagGuess = {}; S.tagSource = 'SS6.3'; S.tagUnsure = {};
  S.tagFilled = new Set();
  S.tagUnit = null; S.tagLevels = []; S.unitGuess = {}; S.unitFrom = {};
  try {
    const d = await getJSON('/api/tags');
    S.tagGroups = d.groups;
    d.tags.forEach(t => S.tagPicks.set(tagKey(t, t.group), t.value));
    S.tagGuess = d.prefill.units || {};
    S.tagUnsure = d.prefill.unsure || {};
    S.tagSource = d.prefill.source || 'SS6.3';
  } catch(e){ tagOptions(); return; }
  tagOptions();
  $('u-tags').addEventListener('change', e => {
    const row = e.target.closest('.tagrow'), u = S.cur;
    if(!row || !u) return;
    const g = row.dataset.group;
    if(e.target.type === 'checkbox'){
      const v = e.target.dataset.value;
      setTag(u, g, tagPick(u, g) === v ? '' : v);        // your pick unticked = back to the guess
    } else setTag(u, g, e.target.value.trim().replace(/\s+/g, ' '));
  });
}

/* the suggestions of the free-text groups: every value guessed or picked so far */
function tagLists(){
  S.tagGroups.filter(g => !g.values).forEach(g => {
    const list = $('tags-' + g.id); if(!list) return;
    const seen = new Set(Object.values(S.tagGuess).map(t => t[g.id]).filter(Boolean));
    S.tagPicks.forEach((v, k) => { if(k.endsWith('|' + g.id)) seen.add(v); });
    list.innerHTML = [...seen].sort((a, b) => a.localeCompare(b)).map(v => `<option value="${esc(v)}">`).join('');
  });
}

/* the rows of this unit: every group once, armour and helmet once per armour-level model */
function tagRows(){
  const row = (g, id, label, title, lvl) => `<div class="tagrow${lvl ? ' lvl' : ''}" data-group="${esc(id)}">`
    + `<span class="tl"${title ? ` title="${esc(title)}"` : ''}>${esc(label)}</span><span class="tv">`
    + (g.values ? g.values.map(v => `<label><input type="checkbox" data-value="${esc(v.id)}"> ${esc(v.label)}</label>`).join('')
                : `<input type="text" maxlength="60" list="tags-${esc(g.id)}" placeholder="${esc(g.label)}…"><datalist id="tags-${esc(g.id)}"></datalist>`)
    + '</span><span class="ts muted"></span></div>';
  const runs = S.tagLevels;
  return S.tagGroups.map(g => {
    if(!g.per_level || runs.length < 2) return row(g, g.id, g.label);
    return runs.map((r, i) => row(g, i ? `${g.id}@${r.idx}` : g.id, `${g.label} L${r.level}`,
      `${i ? 'After the armour upgrade to level ' + r.level : 'Before any armour upgrade'}: model ${r.model}`, i > 0)).join('');
  }).join('');
}

/* d = the unit's /api/unit answer (its armour levels and its guesses) */
function showTags(u, d){
  const on = u.source === S.tagSource && S.tagGroups.length > 0;
  $('u-tags').hidden = !on;
  if(!on) return;
  S.tagUnit = u; S.tagLevels = (d && d.tag_levels) || []; S.unitGuess = (d && d.tag_guess) || {};
  S.unitFrom = (d && d.tag_from) || {};
  $('u-tags').innerHTML = tagRows();
  tagLists();
  paintTags(u);
}

function paintTags(u){
  document.querySelectorAll('#u-tags .tagrow').forEach(row => {
    const g = row.dataset.group, mine = tagPick(u, g), guess = tagGuess(u, g), value = mine || guess;
    const doubt = !mine && tagDoubts(u).includes(g), from = mine ? '' : tagFrom(u, g);
    row.classList.toggle('unpicked', !mine);
    row.classList.toggle('unsure', doubt);
    row.classList.toggle('shared', !!from);
    row.querySelectorAll('input[type=checkbox]').forEach(b => {
      b.checked = b.dataset.value === value;
      b.parentNode.classList.toggle('on', b.checked);
      b.parentNode.classList.toggle('guessed', b.dataset.value === guess);
      b.parentNode.title = b.dataset.value === guess ? (mine ? 'This was the guess' : 'The guess: tick it to keep it as your pick, or leave it') : '';
    });
    const box = row.querySelector('input[type=text]');
    if(box){ box.value = value; box.title = mine && guess && mine !== guess ? `The guess was: ${guess}` : ''; }
    const ts = row.querySelector('.ts');
    ts.textContent = mine ? (mine === guess ? 'yours (as guessed)' : 'yours')
      : (guess ? (from ? `as on ${from}` : doubt ? 'guess, not sure' : 'guess') : 'not set');
    ts.title = from ? `You picked this on ${from}, which has the same body: pick another box here if this unit differs`
      : doubt ? 'Claude was not sure of this one: tick the right box (the guessed one too) to settle it' : '';
  });
}

async function setTag(u, group, value){
  const k = tagKey(u, group), was = tagPick(u, group);
  if(value === was){ paintTags(u); return; }
  if(value) S.tagPicks.set(k, value); else S.tagPicks.delete(k);
  if(S.cur === u) paintTags(u);
  try {
    const r = await fetch('/api/tags', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({source: u.source, type: u.type, name: u.name, group, value})});
    const d = await r.json().catch(() => ({}));
    if(!r.ok) throw new Error(d.error || r.statusText);
    if(d.unsure) S.tagUnsure = d.unsure;                       // this pick settles rows of the units with its body
    if(d.guess && S.tagUnit === u){                            // later levels follow
      S.unitGuess = d.guess; S.unitFrom = d.from || {};
      if(S.cur === u) paintTags(u);
    }
    tagLists();
    tagOptions();
  } catch(e){
    if(was) S.tagPicks.set(k, was); else S.tagPicks.delete(k);
    if(S.cur === u) paintTags(u);
    alert(`Tag not saved: ${e.message}`);
  }
}

/* the comment box next to the name: one comment per unit (source + type),
   saved half a second after the last key and when the box loses focus */
function showNote(u){
  if(S.noteTimer) saveNote();                 // a comment still waiting to save belongs to the unit we leave
  S.noteFor = u;
  $('u-note').value = S.notes.get(markKey(u)) || '';
  $('u-note-state').textContent = '';
}

async function saveNote(){
  clearTimeout(S.noteTimer); S.noteTimer = null;
  const u = S.noteFor; if(!u) return;
  const text = $('u-note').value.trim(), k = markKey(u);      // read before any await: the box may move on
  if(text === (S.notes.get(k) || '')){ $('u-note-state').textContent = ''; return; }
  try {
    const r = await fetch('/api/notes', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({source: u.source, type: u.type, name: u.name, comment: text})});
    if(!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
    if(text) S.notes.set(k, text); else S.notes.delete(k);
    if(S.noteFor === u) $('u-note-state').textContent = 'saved';
    paint();
  } catch(e){ $('u-note-state').textContent = `not saved: ${e.message}`; }
}

function showMembers(members, current){
  S.members = members;
  const box = $('u-members');
  box.hidden = false;
  const allMarked = members.every(isMarked);
  box.innerHTML = `<span class="muted">${members.length} units share this model:</span> `
    + members.map((m, i) => `<button data-i="${i}" class="${m === current ? 'on' : ''}${isMarked(m) ? ' marked' : ''}">${esc(m.name)} <span class="muted">${esc(m.source)}</span></button>`).join('')
    + `<button class="markall">${allMarked ? 'Unmark all' : `Mark all ${members.length} to delete`}</button>`;
  box.querySelectorAll('button[data-i]').forEach(b => b.addEventListener('click', () => {
    const m = members[+b.dataset.i];
    box.querySelectorAll('button[data-i]').forEach(x => x.classList.toggle('on', x === b));
    pick(m, true);
  }));
  box.querySelector('.markall').addEventListener('click', () => setMarks(members, !allMarked));
}

/* Saved on every click to config/to_delete.json - nothing is deleted here. */
async function setMarks(units, on){
  for(const u of units){
    try {
      const r = await fetch('/api/marks', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({source: u.source, type: u.type, name: u.name, on})});
      if(!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
      if(on) S.marks.add(markKey(u)); else S.marks.delete(markKey(u));
    } catch(e){ $('count').textContent = `Could not save the mark: ${e.message}`; break; }
  }
  if(S.cur) $('u-del').checked = isMarked(S.cur);
  if(S.members && !$('u-members').hidden) showMembers(S.members, S.cur);
  if($('mode').value === 'marked') filter(); else paint();
}

/* Keyboard: Delete marks/unmarks the unit on screen and moves on; arrows walk
   the list (up/down) and a merged row's members (left/right). Typing in the
   search box or a menu is left alone. */
function onKey(e){
  if(S.mode === 'stats') return;                 // the stat tables tab has no unit list to walk
  const tag = (e.target.tagName || '').toLowerCase();
  if((tag === 'input' && e.target.type !== 'checkbox') || tag === 'select' || tag === 'textarea') return;
  if(e.ctrlKey || e.altKey || e.metaKey) return;
  if(e.key === 'Delete'){
    if(!S.cur || $('mode').value === 'orphans') return;
    e.preventDefault();
    const was = isMarked(S.cur);
    setMarks([S.cur], !was);
    if(!was) stepRow(+1);          // marking moves on; unmarking stays put
  } else if(e.key === 'ArrowDown' || e.key === 'ArrowUp'){
    e.preventDefault();
    stepRow(e.key === 'ArrowDown' ? 1 : -1);
  } else if((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && S.members && S.cur){
    e.preventDefault();
    const i = S.members.indexOf(S.cur), n = S.members.length;
    pick(S.members[(i + (e.key === 'ArrowRight' ? 1 : n - 1)) % n], true);
  }
}

function stepRow(d){
  if(!S.shown.length) return;
  let i = S.shown.indexOf(S.sel);
  if(i < 0) i = S.shown.findIndex(r => r === S.cur || (r.members && r.members.includes(S.cur)));
  const j = Math.max(0, Math.min(S.shown.length - 1, i + d));
  if(j === i && i >= 0) return;
  const list = $('list');
  if(j * ROW_H < list.scrollTop) list.scrollTop = j * ROW_H;
  else if((j + 1) * ROW_H > list.scrollTop + list.clientHeight) list.scrollTop = (j + 1) * ROW_H - list.clientHeight;
  pick(S.shown[j]);
}

function showCards(u){
  if(!u || u.orphan) return;
  const f = $('u-fac').value, base = `/card?source=${enc(u.source)}&type=${enc(u.type)}&faction=${enc(f)}`;
  for(const [id, kind] of [['u-card','card'], ['u-info','info']]){
    const img = $(id);
    img.style.visibility = 'visible';
    img.onerror = () => { img.style.visibility = 'hidden'; };
    img.src = `${base}&kind=${kind}`;
  }
}

/* Models by role. Clicking any armour level shows every level side by side,
   earliest left; clicking any officer shows every officer side by side; the
   mount and anything else show alone. LOD, skin and animation apply to all. */
function showModelGroups(source, groups, models, gen, note, byName){
  $('model').hidden = false;
  if(!viewer){
    try { viewer = new Model3D($('gl')); viewer.onLayout = placeCaptions; viewer.light = +$('m-light').value / 100; }
    catch(e){ $('m-note').textContent = e.message; return; }
  }
  groups = groups || {levels: [], officers: [], mount: ''};
  // neighbouring levels on one model show once, labelled with their range
  // ("L0–L3"); the unit file keeps every level (M2TW armour rules need them).
  // idx = the unit-file index of the run's first level.
  const levels = [];
  (groups.levels || []).forEach((x, i) => {
    const prev = levels[levels.length - 1];
    if(prev && prev.model.toLowerCase() === x.model.toLowerCase()){ prev.last = x.level; return; }
    levels.push({kind: 'levels', model: x.model, idx: i, first: x.level, last: x.level});
  });
  levels.forEach(x => { x.label = `L${x.first}${x.last !== x.first ? '–L' + x.last : ''} ${x.model}`; });
  const officers = (groups.officers || []).map(m => ({kind: 'officers', model: m, label: m}));
  const mount = groups.mount ? [{kind: 'mount', model: groups.mount, label: groups.mount}] : [];
  const known = new Set([...levels, ...officers, ...mount].map(x => x.model.toLowerCase()));
  const extra = (models || []).filter(m => !known.has(m.toLowerCase()))
                              .map(m => ({kind: 'extra:' + m, model: m, label: m}));
  const all = [...levels, ...officers, ...mount, ...extra];
  S.groups = {source, gen, all};
  $('m-pick').innerHTML = all.map((x, i) => `<button data-i="${i}" data-kind="${esc(x.kind)}">`
    + `${esc(x.label)}${byName && x.model === byName ? ' (by name)' : ''}</button>`).join('');
  $('m-pick').querySelectorAll('button').forEach(b =>
    b.addEventListener('click', () => loadGroup(all[+b.dataset.i].kind)));
  $('m-note').textContent = note || '';
  if(all.length) loadGroup(all[0].kind);
  else { viewer.clear(); $('m-cap').innerHTML = ''; $('m-note').textContent = note || 'This unit names no battle model.'; }
}

/* kept for the one-model callers (models without a unit) */
function showModels(source, models, gen, note, byName){
  showModelGroups(source, {levels: models.map((m, i) => ({level: i, model: m})), officers: [], mount: ''},
                  [], gen, note, byName);
}

async function loadGroup(kind){
  const G = S.groups; if(!G) return;
  const members = G.all.filter(x => x.kind === kind);
  $('m-pick').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.kind === kind));
  let views;
  try {
    views = await Promise.all(members.map(x =>
      getJSON(`/api/model?source=${enc(G.source)}&entry=${enc(x.model)}`).catch(() => null)));
  } catch(e){ views = members.map(() => null); }
  if(G !== S.groups || G.gen !== S.gen) return;
  const first = views.find(Boolean);
  if(!first){ viewer.clear(); $('m-cap').innerHTML = ''; $('m-note').textContent = 'model entry not found'; return; }
  S.model = {source: G.source, members, views, view: first, entry: members[views.indexOf(first)].model, gen: G.gen};
  $('m-anim').innerHTML = '<option value="">T-pose</option>';
  setPlaying(false);
  const nlod = Math.max(...views.filter(Boolean).map(v => v.lods.length));
  $('m-lod').innerHTML = Array.from({length: nlod}, (_, i) => `<option value="${i}">${i}</option>`).join('');
  // the skin menu offers factions; each model wears its own skin for that faction
  const facs = [...new Set(views.filter(Boolean).flatMap(v => v.skins.flatMap(s => s.factions || [])))];
  const own = ((S.cur && S.cur.source === G.source && S.cur.factions) || []).map(f => f.toLowerCase());
  $('m-skin').innerHTML = facs.map(f => `<option value="${esc(f)}">${esc(f)}</option>`).join('');
  // a real owner first: "slave, commonwealth" units (Triarii) would otherwise open in the rebel skin (2026-12-02)
  const pref = [...own.filter(f => f !== 'slave' && f !== 'merc'), ...own.filter(f => f === 'slave' || f === 'merc')];
  const wear = pref.find(f => facs.some(x => x.toLowerCase() === f));
  if(wear) $('m-skin').value = facs.find(x => x.toLowerCase() === wear);
  await loadGeometry();
  await loadAnimList();
}

async function loadGeometry(){
  const m = S.model; if(!m) return;
  $('m-note').textContent = '';
  const lod = +$('m-lod').value || 0;
  const bufs = await Promise.all(m.members.map(async (x, i) => {
    const v = m.views[i];
    if(!v || !v.lods.length) return null;
    const r = await fetch(`/api/model/geometry?source=${enc(m.source)}&entry=${enc(x.model)}&lod=${Math.min(lod, v.lods.length - 1)}`);
    return r.ok ? r.arrayBuffer() : null;
  }));
  if(m !== S.model) return;
  try { viewer.setItems(bufs); }
  catch(e){ viewer.clear(); $('m-note').textContent = `Mesh unreadable: ${e.message}`; return; }
  const missing = m.members.filter((x, i) => !bufs[i]).map(x => x.model);
  if(missing.length) $('m-note').textContent = `missing mesh: ${missing.join(', ')}`;
  captions();
  loadSkin();
  if($('m-anim').value) loadAnim(viewer.playing || $('m-play').dataset.on === '1');
  else setPlaying(false);
}

function captions(){
  const m = S.model; if(!m) return;
  // on SS6.3's upgrade rows, every level after the first can be marked as
  // looking the same as the one before it ("= previous")
  const canMark = m.members.length > 1 && m.members[0].kind === 'levels' && S.cur
                  && S.kinds[m.source] === 'live';
  $('m-cap').innerHTML = m.members.map((x, i) => {
    const lv = x.label.match(/^(L\d+(?:–L\d+)?) (.*)$/);
    let btn = '';
    if(canMark && i > 0){
      const on = S.same.has(sameKey(m.source, S.cur.type, x.idx));
      btn = `<button class="same${on ? ' on' : ''}" data-i="${i}" title="this level looks the same as the one before it">`
          + `${on ? '&#10003; same as' : '='} ${esc(m.members[i - 1].label.split(' ')[0])}</button>`;
    }
    if(canMark){
      // "remove model from unit": its levels go to the model before it (the first model's to the next one)
      const on = S.same.has(sameKey(m.source, S.cur.type, x.idx, 'remove'));
      btn += `<button class="rm${on ? ' on' : ''}" data-i="${i}" title="take this model off the unit: `
           + `${i ? 'the model before it' : 'the next model'} takes its levels (applied by gather.py --apply-same)">`
           + `${on ? '&#10003; to remove' : 'remove model from unit'}</button>`;
    }
    return lv ? `<span title="${esc(x.label)}"><b>${esc(lv[1])}</b><i>${esc(lv[2])}</i>${btn}</span>`
              : `<span title="${esc(x.label)}"><i>${esc(x.label)}</i>${btn}</span>`;
  }).join('');
  $('m-cap').querySelectorAll('button.same').forEach(b => b.addEventListener('click', () => toggleSame(+b.dataset.i)));
  $('m-cap').querySelectorAll('button.rm').forEach(b => b.addEventListener('click', () => toggleSame(+b.dataset.i, 'remove')));
  viewer.draw();
}

async function toggleSame(i, action = 'same'){
  const m = S.model, u = S.cur; if(!m || !u) return;
  const idx = m.members[i].idx;                       // unit-file index, not the merged position
  const k = sameKey(m.source, u.type, idx, action), on = !S.same.has(k);
  // same_as = the model that takes the levels over: the one before, or for the first the next one
  const body = {source: m.source, type: u.type, index: idx, model: m.members[i].model,
                same_as: m.members[i ? i - 1 : 1].model, action, on};
  try {
    const r = await fetch('/api/same', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
    if(!r.ok) throw new Error((await r.json().catch(() => ({}))).error || r.statusText);
    if(on) S.same.set(k, body); else S.same.delete(k);
  } catch(e){ $('m-note').textContent = `Could not save: ${e.message}`; return; }
  if(m === S.model) captions();
}

function placeCaptions(pos){
  const spans = $('m-cap').children, W = $('m-cap').clientWidth || 1;
  // each caption no wider than the gap to its neighbours
  const xs = pos.map(p => p ? p[0] * W : null).filter(x => x != null);
  const gap = xs.length > 1 ? Math.min(...xs.slice(1).map((x, i) => x - xs[i])) : W * 0.5;
  pos.forEach((p, i) => {
    const s = spans[i]; if(!s) return;
    if(!p){ s.style.display = 'none'; return; }
    s.style.display = '';
    s.style.left = (p[0] * 100) + '%';
    s.style.top = Math.min(94, p[1] * 100 + 1) + '%';
    s.style.maxWidth = Math.max(60, gap * 0.92) + 'px';
  });
}

/* Skeletons and filled slots of the group's first model; the chosen one
   drives every model in the row. */
async function loadAnimList(){
  const m = S.model; if(!m) return;
  $('m-anim').innerHTML = '<option value="">T-pose</option>';
  setPlaying(false);
  let d;
  try { d = await getJSON(`/api/model/anims?source=${enc(m.source)}&entry=${enc(m.entry)}`); }
  catch(e){ return; }
  if(m !== S.model) return;
  m.animSets = d.sets;
  $('m-anim').innerHTML = '<option value="">T-pose</option>' + d.sets.map((s, si) =>
    `<optgroup label="${esc(s.skeleton)}${s.mount && s.mount !== 'none' ? ' (' + esc(s.mount) + ')' : ''}${s.found ? '' : ' - not in packs'}">`
    + s.actions.map(a => `<option value="${si}:${a.slot}">${esc(a.name)}</option>`).join('')
    + '</optgroup>').join('');
  const want = S.wantAnim; S.wantAnim = null;
  if(want){
    const opt = [...$('m-anim').options].find(o => o.textContent === want.name);
    if(opt){ $('m-anim').value = opt.value; await loadAnim(want.t == null);
             if(want.t != null && viewer){ viewer.seek(+want.t); syncTime(); } }
    return;
  }
  // default: the first animation named like "walk" (user 2026-12-02), playing
  const walk = [...$('m-anim').options].find(o => o.value && /walk/i.test(o.textContent));
  if(walk){ $('m-anim').value = walk.value; await loadAnim(true); }
}

async function loadAnim(autoplay){
  const m = S.model; if(!m || !viewer) return;
  const v = $('m-anim').value;
  if(!v){ viewer.setAnimation(null); setPlaying(false); $('m-play').disabled = true; $('m-time').disabled = true; return; }
  const [si, slot] = v.split(':').map(Number);
  const set = (m.animSets || [])[si]; if(!set) return;
  let a;
  try { a = await getJSON(`/api/model/anim?source=${enc(m.source)}&skel=${enc(set.skeleton)}&slot=${slot}`); }
  catch(e){ $('m-note').textContent = `Animation unreadable: ${e.message}`; return; }
  if(m !== S.model || $('m-anim').value !== v) return;
  if(!viewer.setAnimation(a)){ $('m-note').textContent = 'These meshes have no skin to animate.'; return; }
  $('m-note').textContent = '';
  $('m-play').disabled = false; $('m-time').disabled = false;
  setPlaying(autoplay !== false);
}

function setPlaying(on){
  if(!viewer) return;
  viewer.speed = +$('m-speed').value;
  viewer.onTime = syncTime;
  viewer.play(on);
  $('m-play').dataset.on = viewer.playing ? '1' : '0';
  $('m-play').innerHTML = viewer.playing ? '&#10074;&#10074;' : '&#9654;';
}

function syncTime(){
  if(!viewer || !viewer.anim) return;
  $('m-time').value = Math.round(viewer.t / (viewer.anim.length || 1) * 1000);
}

/* Each model wears its own skin for the faction picked in the menu; a model
   with no skin for it wears its first. */
function loadSkin(){
  const m = S.model; if(!m) return;
  const fac = ($('m-skin').value || '').toLowerCase();
  m.members.forEach((x, i) => {
    const v = m.views[i]; if(!v || !viewer.items[i]) return;
    const s = v.skins.find(k => (k.factions || []).some(f => f.toLowerCase() === fac)) || v.skins[0];
    if(!s || !s.rel){ viewer.setTexture(i, null); return; }
    const img = new Image();
    img.onload = () => { if(m === S.model) viewer.setTexture(i, img, s.uscale); };
    img.onerror = () => { if(m === S.model) viewer.setTexture(i, null); };
    img.src = `/model_texture?source=${enc(m.source)}&main=${enc(s.rel)}&attach=${enc(s.glue || '')}`;
  });
}

boot().catch(e => { $('count').textContent = 'Failed to load: ' + e.message; });
