'use strict';
/* stattables.js - the "Stat tables" mode (2026-12-09; SS6.3 docs/superpowers/specs/2026-12-09-stat-tables-tab-design.md):
   edit the stat generator's tables, preview everything a write would change, save, write to the game, undo.
   Edits stay in the page (drafts, several tables at once) until Save; the server checks and writes them. */
(function(){
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const enc = encodeURIComponent;
const FIRST = 100;                 // changed units listed before "Show all"
const WAIT = 1000;                 // preview this long after the last edit

const T = { loaded: false, groups: [], tables: {}, history: [], edits: {}, cur: null, filter: '',
            gen: 0, pending: false, preview: null, timer: null, showAll: false, busy: false, wrote: false, on: false };

async function call(action, body){
  const r = await fetch('/api/stats/' + action, {method: 'POST', headers: {'Content-Type': 'application/json'},
                                                  body: JSON.stringify(body || {})});
  const d = await r.json().catch(() => ({error: `the server answered ${r.status} without JSON`}));
  return {status: r.status, d};
}

/* ---- tables and drafts ------------------------------------------------------------------------------------- */

async function load(){
  const r = await fetch('/api/stats/tables');
  const d = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(d.error || r.statusText);
  T.groups = d.groups; T.tables = d.tables; T.history = d.history || []; T.edits = {}; T.loaded = true;
  if(d.history_error) result(`<b>The undo history cannot be read:</b> ${esc(d.history_error)}`);
  renderSide();
  if(T.cur) open(T.cur);
}

const isJson = name => T.tables[name] && T.tables[name].kind === 'json';
const label = name => { for(const [, items] of T.groups) for(const [n, l] of items) if(n === name) return l; return name; };
// the row key the generator's reach uses: the first column; speciality who|gear, training tag|value; cells
// stripped, mount_words / ridden words in lower case (as tables.load reads them)
function keyOf(name, cells){
  const c = cells.map(x => String(x ?? '').trim());
  if(name === 'mount_words' || name === 'ridden') return c[0].toLowerCase();
  return (name === 'speciality' || name === 'training') ? `${c[0]}|${c[1]}` : c[0];
}
const lf = s => String(s ?? '').replace(/\r\n/g, '\n');   // a textarea gives LF; the server keeps the file's ending

function rows(name){                // the rows as the page shows them: the draft, else the file's
  return T.edits[name] || T.tables[name].rows.map((c, i) => ({cells: c.slice(), orig: i}));
}
function draft(name){               // the draft of a table, made on its first edit
  if(!T.edits[name]) T.edits[name] = isJson(name) ? {text: T.tables[name].text} : rows(name);
  return T.edits[name];
}
function isDirty(name){
  const e = T.edits[name], t = T.tables[name];
  if(!e) return false;
  if(isJson(name)) return lf(e.text) !== lf(t.text);
  return e.length !== t.rows.length || e.some((r, i) => r.orig !== i || r.cells.some((c, j) => c !== t.rows[i][j]));
}
const dirtyNames = () => Object.keys(T.edits).filter(isDirty);
function drafts(){
  const out = {};
  for(const n of dirtyNames()) out[n] = isJson(n) ? {text: T.edits[n].text} : {rows: T.edits[n].map(r => r.cells)};
  return out;
}

/* ---- the sidebar: tables by group, unsaved ones marked, units each table applies to ------------------------- */

function renderSide(){
  const units = (T.preview && T.preview.table_units) || {};
  $('stats-side').innerHTML = T.groups.map(([g, items]) => `<div class="st-group"><div class="st-gl">${esc(g)}</div>`
    + items.map(([n, l]) => `<div class="st-item${n === T.cur ? ' sel' : ''}${isDirty(n) ? ' dirty' : ''}" data-table="${esc(n)}">`
      + `<span>${esc(l)}</span><span class="st-n" title="units this table applies to">${units[n] ?? ''}</span></div>`).join('')
    + '</div>').join('');
}

/* ---- the main area: one table ------------------------------------------------------------------------------ */

function open(name){
  if(!T.tables[name]) name = T.groups[0][1][0][0];
  T.cur = name;
  const q = new URLSearchParams(location.search);
  q.set('mode', 'stats'); q.set('table', name);
  history.replaceState(null, '', '?' + q.toString());
  renderSide();
  const t = T.tables[name];
  $('st-title').textContent = label(name);
  $('st-file').textContent = name + (isJson(name) ? '.json' : '.csv');
  $('st-gridbar').hidden = isJson(name);
  $('st-grid-wrap').hidden = isJson(name);
  $('st-json-wrap').hidden = !isJson(name);
  if(isJson(name)){
    $('st-json').value = (T.edits[name] || t).text;
    jsonState();
  } else renderGrid();
  renderReach();
}

function renderGrid(){
  const name = T.cur, t = T.tables[name], list = rows(name);
  const words = T.filter.toLowerCase().split(/\s+/).filter(Boolean);
  const width = t.columns.map((c, j) => Math.min(48, Math.max(4, c.length,
      ...t.rows.map(r => (r[j] || '').length), ...list.map(r => (r.cells[j] || '').length))));
  const head = '<thead><tr><th title="units this row applies to (zero rows included)">units</th>'
    + t.columns.map(c => `<th>${esc(c)}</th>`).join('') + '<th></th></tr></thead>';
  const body = list.map((r, i) => {
    if(words.length && !words.every(w => r.cells.join(' ').toLowerCase().includes(w))) return '';
    return `<tr data-i="${i}" data-key="${esc(keyOf(name, r.cells))}"${r.orig === null ? ' class="st-new"' : ''}><td class="st-reach"></td>`
      + r.cells.map((c, j) => `<td${changed(name, r, j) ? ' class="changed"' : ''}><input data-c="${j}" size="${width[j]}" value="${esc(c)}"></td>`).join('')
      + `<td><button class="st-del" title="Delete this row (asks first)">&times;</button></td></tr>`;
  }).join('');
  $('st-grid').innerHTML = head + '<tbody>' + body + '</tbody>';
  const gone = t.rows.length - list.filter(r => r.orig !== null).length;
  $('st-rowinfo').textContent = `${list.length} rows` + (gone ? ` · ${gone} deleted` : '');
}

function changed(name, r, j){
  return r.orig === null || r.cells[j] !== T.tables[name].rows[r.orig][j];
}

function renderReach(){         // per row: units it applies to, from the newest preview
  const reach = (T.preview && T.preview.reach && T.preview.reach[T.cur]) || {};
  if(isJson(T.cur)){
    const items = Object.entries(reach).sort((a, b) => a[0].localeCompare(b[0]));
    $('st-json-reach').innerHTML = items.length ? '<b>Units each entry applies to</b><br>'
      + items.map(([k, n]) => `${esc(k)}: ${n}`).join('<br>') : '';
    return;
  }
  for(const tr of $('st-grid').querySelectorAll('tbody tr')){
    const n = reach[tr.dataset.key] || 0, td = tr.querySelector('.st-reach');
    td.textContent = T.preview && !T.preview.error ? n : '';
    td.classList.toggle('zero', !n);
    td.title = n ? `${n} units use this row` : 'no unit uses this row';
  }
}

function jsonState(){
  const e = T.edits[T.cur], text = $('st-json').value;
  let bad = '';
  try { JSON.parse(text); } catch(err){ bad = err.message; }
  $('st-json').classList.toggle('changed', !!e && lf(e.text) !== lf(T.tables[T.cur].text));
  $('st-json-err').textContent = bad ? 'Not valid JSON: ' + bad : '';
}

function edited(){
  T.gen++;
  renderSide();
  T.pending = true;
  setStatus('Edited: preview in a moment…');
  clearTimeout(T.timer);
  T.timer = setTimeout(() => { T.timer = null; preview(); }, WAIT);
  buttons();
}

function onGridInput(e){
  const inp = e.target.closest('input[data-c]');
  if(!inp) return;
  const tr = inp.closest('tr'), r = draft(T.cur)[+tr.dataset.i], j = +inp.dataset.c;
  r.cells[j] = inp.value;
  inp.closest('td').classList.toggle('changed', changed(T.cur, r, j));
  tr.dataset.key = keyOf(T.cur, r.cells);
  edited();
}

function onGridClick(e){
  const b = e.target.closest('.st-del');
  if(!b) return;
  const i = +b.closest('tr').dataset.i, list = draft(T.cur), r = list[i];
  const key = keyOf(T.cur, r.cells), n = (((T.preview || {}).reach || {})[T.cur] || {})[key] || 0;
  if(!confirm(`Delete the row "${key}" from ${T.cur}? ${n ? n + ' units use it now.' : 'No unit uses it now.'}`)) return;
  list.splice(i, 1);
  renderGrid(); renderReach(); edited();
}

function addRow(){
  const list = draft(T.cur);
  list.push({cells: T.tables[T.cur].columns.map(() => ''), orig: null});
  T.filter = ''; $('st-filter').value = '';
  renderGrid(); renderReach(); edited();
  const last = $('st-grid').querySelector('tbody tr:last-child input');
  if(last){ last.scrollIntoView({block: 'nearest'}); last.focus(); }
}

/* ---- the preview panel ------------------------------------------------------------------------------------- */

async function preview(){
  if(T.inflight){ T.again = true; return; }   // asked again when the running one comes back
  const g = ++T.gen;
  T.pending = true; T.inflight = true; buttons();
  setStatus('Previewing…');
  let r;
  try { r = (await call('preview', {drafts: drafts()})).d; }
  catch(err){ r = {error: 'the viewer did not answer: ' + err.message}; }
  finally { T.inflight = false; }
  if(T.again && T.on){ T.again = false; return preview(); }
  T.again = false;
  if(g !== T.gen || !T.on) return;           // a newer edit came after it was sent: this answer is old
  T.pending = !!T.timer;
  T.preview = r;
  renderPanel(); renderReach(); renderSide(); buttons();
}

const fmt = v => v === null || v === undefined ? '–' : Array.isArray(v) ? v.join(' ') : String(v);

function renderPanel(){
  const p = T.preview || {};
  const ds = dirtyNames();
  $('st-error').innerHTML = p.error ? `<b>The generator refused this:</b> ${esc(p.error)}`
    + (p.detail && p.detail !== p.error ? `<pre>${esc(p.detail)}</pre>` : '') : '';
  $('st-error').hidden = !p.error;
  const errs = p.errors || [];
  $('st-errors').hidden = !errs.length;
  $('st-errors').innerHTML = errs.length ? `<b>${errs.length} units would have no numbers: Save is off until they are fixed</b><ul>`
    + errs.map(e => `<li>${esc(e.name)}${e.name !== e.type ? ` <span class="muted">(${esc(e.type)})</span>` : ''}: ${esc(e.error)}</li>`).join('') + '</ul>' : '';
  $('st-blocked').hidden = !p.blocked;
  $('st-blocked').innerHTML = p.blocked ? `<b>A write would stop now:</b> ${esc(p.blocked)}` : '';
  const drift = p.drift || [];
  $('st-drift').hidden = !drift.length;
  $('st-drift').innerHTML = drift.length ? `<b>${drift.length} values were changed in the game files since the last write.</b> `
    + 'A write stops at them unless you choose "Write anyway" (which takes them over).'
    + `<details><summary>Show them</summary><pre>${esc(drift.join('\n'))}</pre></details>` : '';
  setStatus(p.error ? 'Preview failed' : `Preview: what ${ds.length ? 'Save + write' : 'a write'} would change now`
    + (ds.length ? ` (with your edits in ${ds.join(', ')})` : ''));
  if(p.error){ ['st-summary', 'st-units', 'st-mercs', 'st-checks', 'st-notes'].forEach(id => { $(id).innerHTML = ''; }); $('st-more').hidden = true; return; }
  const units = p.units || [], m = p.mercs || {count: 0, examples: []};
  $('st-summary').textContent = `${units.length} units would change · ${m.count} merc lines would change`;
  const shown = T.showAll ? units : units.slice(0, FIRST);
  $('st-units').innerHTML = shown.length ? '<thead><tr><th>Unit</th><th>Home</th><th>Old → new</th></tr></thead><tbody>'
    + shown.map(u => `<tr><td><a href="/?source=SS6.3&type=${enc(u.type)}" target="_blank" title="${esc(u.type)}">${esc(u.name)}</a></td>`
      + `<td class="muted">${esc(u.home)}</td><td>` + Object.entries(u.changes).map(([k, [a, b]]) =>
        `<span class="st-ch"><i>${esc(k)}</i> ${esc(fmt(a))} → <b>${esc(fmt(b))}</b></span>`).join(' ') + '</td></tr>').join('')
    + '</tbody>' : '';
  $('st-more').hidden = units.length <= FIRST;
  $('st-more').textContent = T.showAll ? `Show the first ${FIRST}` : `Show all ${units.length}`;
  $('st-mercs').innerHTML = m.count ? `<details><summary>${m.count} merc lines (pool|unit|exp|n: cost old → new)</summary><pre>`
    + esc(m.examples.map(([k, a, b]) => `${k}: ${a} → ${b}`).join('\n')) + (m.count > m.examples.length ? `\n… ${m.count - m.examples.length} more` : '') + '</pre></details>' : '';
  $('st-checks').innerHTML = (p.checks || []).map(c => `<div class="st-check ${c.holds ? 'ok' : 'miss'}"><b>${c.holds ? 'holds' : 'MISS'}</b> `
    + `${esc(c.name)}<span class="muted"> ${esc(c.detail)}</span></div>`).join('');
  const notes = p.notes || [];
  $('st-notes').innerHTML = notes.length ? `<details><summary>${notes.length} notes (armour levels and units put back)</summary><pre>${esc(notes.join('\n'))}</pre></details>` : '';
}

function setStatus(s){ $('st-status').textContent = s; }

function buttons(){
  const p = T.preview, bad = !p || !!p.error || !!(p.errors || []).length, dirty = dirtyNames().length > 0;
  $('st-discard').disabled = T.busy || !dirty;
  $('st-save').disabled = T.busy || !dirty || T.pending || bad;
  $('st-savewrite').disabled = T.busy || T.pending || bad || !!(p && p.blocked);
  // a save or undo reloads the tables when it comes back: typing meanwhile would be lost
  $('st-grid').inert = T.busy; $('st-json').readOnly = T.busy; $('st-add').disabled = T.busy;
  $('st-savewrite').textContent = dirty ? 'Save + write' : 'Write to the game';
  const last = T.history[T.history.length - 1];
  $('st-undo').disabled = T.busy || !last;
  $('st-undo').title = last ? `Put back ${last.tables.join(', ')} as they were before the save of ${when(last.time)}, then write`
                            : 'No saved change to undo';
  $('st-old').disabled = T.busy;
}

const when = iso => String(iso || '').replace('T', ' ').slice(0, 16);

/* ---- save, write, undo ------------------------------------------------------------------------------------- */

function result(html, again){       // again = [label, fn]: a button after the message (Write anyway, Reload…)
  $('st-result').innerHTML = html + (again ? ` <button id="st-again">${esc(again[0])}</button>` : '');
  $('st-result').hidden = false;
  if(again) $('st-again').addEventListener('click', again[1]);
}

// a generator run's answer: {code, out, err}, or the server's refusal {error, errors}
function runText(what, r, againLabel, again, undo){
  if(r.error) return result(`<b>${esc(what)} refused:</b> ${esc(r.error)}` + unitList(r.errors) + (r.detail ? `<pre>${esc(r.detail)}</pre>` : ''));
  const out = esc(((r.out || '') + (r.err ? '\n' + r.err : '')).trim());
  const pre = out ? `<pre>${out}</pre>` : '';
  if(r.code === 0) return result(`<b>${esc(what)}: done.</b>${pre}`);
  if(r.code === 2) return result(`<b>${esc(what)} stopped:</b> values in the game files were changed since the last write.${pre}`, [againLabel, again]);
  if(r.code === 3) return result(`<b>${esc(what)} stopped:</b> a stat test battle's numbers are in the unit file (remove it first: <code>python stat_battle.py --remove</code>).${pre}`);
  if(r.code === 1 && undo && !/Traceback/.test(r.err || '')) return result(`<b>${esc(what)}:</b> nothing to undo.${pre}`);
  result(`<b>${esc(what)} failed</b> (exit ${esc(r.code)}).${pre}`);
}

const unitList = errs => errs && errs.length ? '<ul>' + errs.map(e => `<li>${esc(e.name)}: ${esc(e.error)}</li>`).join('') + '</ul>' : '';

async function busy(fn){
  T.busy = true; buttons();
  try { await fn(); }
  catch(err){ result(`<b>Failed:</b> ${esc(err.message)}`); }
  finally { T.busy = false; buttons(); }
}

async function save(){              // true when saved
  const ds = dirtyNames(), hashes = {};
  ds.forEach(n => { hashes[n] = T.tables[n].hash; });
  setStatus('Saving…');
  const {status, d} = await call('save', {drafts: drafts(), hashes});
  if(status === 409){
    result(`<b>Not saved:</b> ${esc(d.error)}`, ['Reload the tables (drops your edits)', () => reload()]);
    return false;
  }
  if(d.error){
    result(`<b>Not saved:</b> ${esc(d.error)}` + unitList(d.errors) + (d.detail ? `<pre>${esc(d.detail)}</pre>` : ''));
    return false;
  }
  result(`<b>Saved</b> ${esc(d.saved.join(', '))} <span class="muted">(old files kept in ${esc(d.backup)})</span>`);
  await reload(true);
  return true;
}

async function reload(keepResult){
  if(!keepResult) $('st-result').hidden = true;
  await load();
  await preview();
}

async function write(force){
  setStatus('Writing to the game…');
  const {d} = await call('write', {force});
  if(d.code === 0) T.wrote = true;
  runText(force ? 'Write anyway' : 'Write', d, 'Write anyway', () => busy(async () => { await write(true); await preview(); }));
}

async function onSaveWrite(){
  await busy(async () => {
    let before = '';
    if(dirtyNames().length){
      if(!await save()) return;
      before = $('st-result').innerHTML;
    }
    await write(false);
    if(before) $('st-result').insertAdjacentHTML('afterbegin', before + '<br>');
    await preview();
  });
}

async function onUndo(){
  const last = T.history[T.history.length - 1];
  if(!last) return;
  const lose = dirtyNames().length ? `\n\nYour unsaved edits in ${dirtyNames().join(', ')} are dropped.` : '';
  if(!confirm(`Undo the last change: ${last.tables.join(', ')}, saved ${when(last.time)}?\n\nThose tables go back to `
      + `how they were before that save, then the generator writes again.${lose}`)) return;
  await busy(async () => {
    let {d} = await call('undo-change');
    if(d.changed && confirm(`${d.error}.\n\nUndo anyway? Those later changes are dropped (a copy is kept in the backups).`))
      d = (await call('undo-change', {force: true})).d;
    else if(d.missing && confirm(`${d.error}.\n\nForget this step so the older ones can be undone?`)){
      d = (await call('undo-change', {drop: true})).d;
      if(d.dropped){ await load(); return result(`<b>Forgot the step</b> ${esc(d.dropped.tables.join(', '))} (saved ${esc(when(d.dropped.time))}).`); }
    }
    if(d.error) return result(`<b>Not undone:</b> ${esc(d.error)}` + unitList(d.errors));
    if(d.write && d.write.code === 0) T.wrote = true;
    await load();
    runText('Write', d.write || {}, 'Write anyway', () => busy(async () => { await write(true); await preview(); }));
    $('st-result').insertAdjacentHTML('afterbegin', `<b>Undone:</b> ${esc(d.undone.tables.join(', '))} (saved ${esc(when(d.undone.time))}) `
      + `<span class="muted">tables from before the undo kept in ${esc(d.kept)}</span><br>`);
    await preview();
  });
}

async function oldStats(force){
  if(!force && !confirm('Back to the old stats: every unit back to its stats from before the generator.\n\n'
      + 'The tables stay as they are; a later write generates the numbers again. Go on?')) return;
  await busy(async () => {
    setStatus('Putting the old stats back…');
    const {d} = await call('old-stats', {force});
    if(d.error) return result(`<b>Failed:</b> ${esc(d.error)}`);
    if(d.code === 0) T.wrote = true;
    runText(force ? 'Undo anyway' : 'Back to the old stats', d, 'Undo anyway', () => oldStats(true), true);
    await preview();
  });
}

function discard(){
  const ds = dirtyNames();
  if(ds.length && !confirm(`Discard your unsaved edits in ${ds.join(', ')}?`)) return;
  T.edits = {};
  open(T.cur);
  preview();
}

/* ---- wiring ------------------------------------------------------------------------------------------------ */

let wired = false;
function wire(){
  if(wired) return;
  wired = true;
  $('stats-side').addEventListener('click', e => { const it = e.target.closest('.st-item'); if(it) open(it.dataset.table); });
  $('st-grid').addEventListener('input', onGridInput);
  $('st-grid').addEventListener('click', onGridClick);
  $('st-filter').addEventListener('input', () => { T.filter = $('st-filter').value; renderGrid(); renderReach(); });
  $('st-add').addEventListener('click', addRow);
  $('st-json').addEventListener('input', () => { draft(T.cur).text = $('st-json').value; jsonState(); edited(); });
  $('st-more').addEventListener('click', () => { T.showAll = !T.showAll; renderPanel(); });
  $('st-discard').addEventListener('click', discard);
  $('st-save').addEventListener('click', () => busy(save));
  $('st-savewrite').addEventListener('click', onSaveWrite);
  $('st-undo').addEventListener('click', onUndo);
  $('st-old').addEventListener('click', () => oldStats(false));
  window.addEventListener('beforeunload', e => { if(T.on && dirtyNames().length){ e.preventDefault(); e.returnValue = ''; } });
}

window.StatTables = {
  async show(table){
    wire();
    T.on = true;
    document.body.classList.add('stats-mode');
    $('stats').hidden = false;
    if(table) T.cur = table;
    try {
      await load();
      if(!T.cur) open(T.groups[0][1][0][0]);
    } catch(err){ buttons(); result(`<b>Could not read the stat tables:</b> ${esc(err.message)}`); return; }
    await preview();
  },
  hide(){                           // drops the drafts (the caller asked first); true when a write ran since show()
    T.on = false; T.gen++; clearTimeout(T.timer); T.timer = null; T.pending = false;
    T.edits = {};
    document.body.classList.remove('stats-mode');
    $('stats').hidden = true;
    history.replaceState(null, '', location.pathname);
    const wrote = T.wrote;
    T.wrote = false;
    return wrote;
  },
  dirty: () => dirtyNames().length > 0,
  dirtyNames,
  _test: {runText},                 // stattabletest.html
};
})();
