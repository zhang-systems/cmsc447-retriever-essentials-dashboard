/* UMBC Dean of Students Impact Dashboard — Sprint 2
   The dashboard starts empty. Staff upload three kinds of CSV files on the Upload page:
     Service Records     Student_Key, Unit, Date, Activity_Type        (one row per interaction; units upload)
     Student Attributes  Student_Key + de-identified attributes         (Institutional Research)
     Enrollment          Term, Dimension, Group, Enrolled              (denominators; Institutional Research)
   Everything is processed in the browser and saved in this browser's IndexedDB.
   "Load Sample Data" loads the synthetic files in data/sample/.                                   */

const $ = id => document.getElementById(id);
const SUPPRESS = 10;                       // groups under this size are shown as "<10"
const STORE_HISTORY = 'dosUploadHistory';  // upload log (localStorage, small)
const DB_NAME = 'dosDashboard', DB_STORE = 'data';
const SAMPLE = { records: 'data/sample/service_records.csv', students: 'data/sample/students.csv', enrollment: 'data/sample/enrollment.csv' };

const UNITS = [
  { name: 'Retriever Essentials',        area: 'Basic Needs' },
  { name: 'Retriever CARE',              area: 'Basic Needs' },
  { name: 'Off-Campus Student Services', area: 'Basic Needs' },
  { name: 'Mosaic Center',               area: 'Engagement & Belonging' },
  { name: 'Pride Center',                area: 'Engagement & Belonging' },
  { name: 'Graduate Student Life',       area: 'Engagement & Belonging' },
  { name: 'Student Organizations',       area: 'Engagement & Belonging' },
];
const UNIT_AREA = Object.fromEntries(UNITS.map(u => [u.name, u.area]));
const AREAS = [...new Set(UNITS.map(u => u.area))];
const DIMENSIONS = [
  ['Level', 'Level (Undergraduate / Graduate)'], ['Race_Ethnicity', 'Race / Ethnicity'], ['First_Gen', 'First-Generation'],
  ['Pell_Eligible', 'Pell Eligible'], ['Residency', 'Residency (On-Campus / Commuter)'], ['Transfer', 'Transfer Student'], ['College', 'College'],
];
const UPLOAD_TYPES = {
  records:    { label: 'Service Records',    required: ['Student_Key', 'Unit', 'Date', 'Activity_Type'] },
  students:   { label: 'Student Attributes', required: ['Student_Key', 'Level', 'College', 'First_Gen', 'Pell_Eligible', 'Race_Ethnicity', 'Residency', 'Transfer'] },
  enrollment: { label: 'Enrollment',         required: ['Term', 'Dimension', 'Group', 'Enrolled'] },
};
const KEY_RE = /^S[0-9a-f]{8}$/, CAMPUS_ID_RE = /^[A-Za-z]{2}\d{5}$/;
const PII_HEADERS = ['name', 'first name', 'last name', 'student name', 'full name', 'email', 'e-mail', 'email address', 'campus id',
  'student id', 'umbc id', 'id', 'ssn', 'phone', 'phone number', 'date of birth', 'dob', 'address'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

let RECORDS = [];            // {k, u, d (YYYY-MM-DD), t, term}
let STUDENTS = new Map();    // key -> attributes
let ENROLL = {};             // term -> dim -> group -> n
let TERMS = [];              // [{name, start, end}]
let MIN_DATE = '', MAX_DATE = '';
let FIRST_VISIT = new Map(); // `${unit}|${key}` or `*|${key}` -> first date
let VIEW = null;             // last computed view (used by reports/export)
let ME = null;               // signed-in user {email, name, role, unit}

// ------------------------------------------------------------------ helpers
const fmt = n => Number(n || 0).toLocaleString();
const pct = (x, digits = 1) => (x * 100).toFixed(digits) + '%';
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const isSmall = n => n > 0 && n < SUPPRESS;
const safeCount = n => (isSmall(n) ? '<10' : fmt(n));
/** Indexes of counts to hide. Hides every count from 1 to 9, and if only one is hidden, also hides the next
 *  smallest count so the hidden value cannot be worked out by subtracting from the total. */
function suppressedIdx(counts) {
  const hide = new Set(counts.map((c, i) => (isSmall(c) ? i : -1)).filter(i => i >= 0));
  if (hide.size === 1) {
    const next = counts.map((c, i) => [c, i]).filter(([c, i]) => c > 0 && !hide.has(i)).sort((a, b) => a[0] - b[0])[0];
    if (next) hide.add(next[1]);
  }
  return hide;
}

function splitCSVLine(line) {
  const out = []; let cur = '', q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === '"') { if (q && line[i + 1] === '"') { cur += '"'; i++; } else q = !q; }
    else if (c === ',' && !q) { out.push(cur); cur = ''; }
    else cur += c;
  }
  out.push(cur);
  return out;
}
function parseCSV(text) {
  const lines = text.replace(/^﻿/, '').split(/\r?\n/).filter(l => l.trim() !== '');
  if (!lines.length) return { headers: [], rows: [] };
  const headers = splitCSVLine(lines[0]).map(h => h.trim());
  const rows = lines.slice(1).map(line => {
    const v = splitCSVLine(line), o = {};
    headers.forEach((h, i) => (o[h] = (v[i] ?? '').trim()));
    return o;
  });
  return { headers, rows };
}
/** Returns YYYY-MM-DD or null. Accepts YYYY-MM-DD and M/D/YYYY. */
function normDate(s) {
  let y, m, d, mt;
  if ((mt = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s))) [, y, m, d] = mt;
  else if ((mt = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s))) [, m, d, y] = mt;
  else return null;
  const dt = new Date(Date.UTC(+y, +m - 1, +d));
  if (dt.getUTCFullYear() !== +y || dt.getUTCMonth() !== +m - 1 || dt.getUTCDate() !== +d) return null;
  return dt.toISOString().slice(0, 10);
}
function termOf(iso) {
  const y = iso.slice(0, 4), md = iso.slice(5);
  return md <= '05-31' ? `Spring ${y}` : md <= '08-15' ? `Summer ${y}` : `Fall ${y}`;
}
function termBounds(name) {
  const [season, y] = name.split(' ');
  return season === 'Spring' ? [`${y}-01-01`, `${y}-05-31`] : season === 'Summer' ? [`${y}-06-01`, `${y}-08-15`] : [`${y}-08-16`, `${y}-12-31`];
}
function shiftYear(iso, n) { return `${+iso.slice(0, 4) + n}${iso.slice(4)}`.replace(/-02-29$/, '-02-28'); }
function termsInRange(start, end) { return TERMS.filter(t => t.start <= end && t.end >= start).map(t => t.name); }
function unitMatch(u, sel) { return !sel || (sel.startsWith('area:') ? UNIT_AREA[u] === sel.slice(5) : u === sel); }
function selLabel(sel) { return !sel ? 'All units' : sel.startsWith('area:') ? `All ${sel.slice(5)} units` : sel; }
function recKey(r) { return `${r.k}|${r.u}|${r.d}|${r.t}`; }

// ------------------------------------------------------------------ storage (IndexedDB holds the data; localStorage only the log)
let _db = null;
function idb() {
  if (_db) return Promise.resolve(_db);
  return new Promise((res, rej) => {
    const r = indexedDB.open(DB_NAME, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(DB_STORE);
    r.onsuccess = () => res((_db = r.result));
    r.onerror = () => rej(r.error);
  });
}
async function idbReq(mode, fn) {
  const db = await idb();
  return new Promise((res, rej) => { const req = fn(db.transaction(DB_STORE, mode).objectStore(DB_STORE)); req.onsuccess = () => res(req.result); req.onerror = () => rej(req.error); });
}
const idbGet = key => idbReq('readonly', s => s.get(key));
const idbSet = (key, val) => idbReq('readwrite', s => s.put(val, key));
const idbClear = () => idbReq('readwrite', s => s.clear());

async function persist(which) {
  if (which === 'records') await idbSet('records', RECORDS.map(r => [r.k, r.u, r.d, r.t]));
  if (which === 'students') await idbSet('students', [...STUDENTS.values()]);
  if (which === 'enrollment') {
    const flat = [];
    for (const [t, dims] of Object.entries(ENROLL)) for (const [d, groups] of Object.entries(dims)) for (const [g, n] of Object.entries(groups)) flat.push([t, d, g, n]);
    await idbSet('enrollment', flat);
  }
}
function getUploadHistory() { try { return JSON.parse(localStorage.getItem(STORE_HISTORY) || '[]'); } catch { return []; } }
function saveUploadHistory(h) { try { localStorage.setItem(STORE_HISTORY, JSON.stringify(h)); } catch (e) { console.error(e); } }
function logUpload(type, name, records, status) {
  const h = getUploadHistory(); h.unshift({ date: new Date().toLocaleString(), type, name, records, status, by: ME?.email || '' }); saveUploadHistory(h); renderHistory();
}

// ------------------------------------------------------------------ load
async function init() {
  try { localStorage.removeItem('dosExtraRecords'); } catch {}   // key from an earlier draft
  const [recs, studs, enr] = await Promise.all([idbGet('records'), idbGet('students'), idbGet('enrollment')]);
  RECORDS = (recs || []).map(([k, u, d, t]) => ({ k, u, d, t, term: termOf(d) }));
  STUDENTS = new Map((studs || []).map(s => [s.Student_Key, s]));
  ENROLL = {};
  for (const [t, d, g, n] of enr || []) ((ENROLL[t] ??= {})[d] ??= {})[g] = n;
  bindEvents();
  refreshAll(true);
  renderHistory();
}

/** Re-index after data changes, rebuild menus, keep the user's selections where possible. */
function refreshAll(toLatest) {
  const keep = { term: $('termFilter').value, unit: $('unitFilter').value, month: $('monthlyUnit').value, dim: $('repDimension').value };
  rebuildIndexes(); buildControls();
  if (keep.unit !== undefined && [...$('unitFilter').options].some(o => o.value === keep.unit)) $('unitFilter').value = keep.unit;
  if (keep.month) $('monthlyUnit').value = keep.month;
  if (keep.dim) $('repDimension').value = keep.dim;
  renderDataStatus();
  if (!RECORDS.length) return applyFilters();
  setTerm(!toLatest && TERMS.some(t => t.name === keep.term) ? keep.term : termOf(MAX_DATE));
}

async function loadSampleData() {
  if (!(await allowed('sample'))) return;
  if ((RECORDS.length || STUDENTS.size || Object.keys(ENROLL).length) &&
      !window.confirm('Load Sample Data replaces all data currently in this browser with the synthetic sample. Continue?')) return;
  const btns = document.querySelectorAll('.sample-btn'); btns.forEach(b => { b.disabled = true; b.dataset.label ??= b.textContent; b.textContent = 'Loading…'; });
  try {
    const [svc, stu, enr] = await Promise.all(Object.values(SAMPLE).map(u => fetch(u, { cache: 'no-store' }).then(r => { if (!r.ok) throw new Error(u); return r.text(); })));
    RECORDS = []; STUDENTS = new Map(); ENROLL = {};
    importRecords(parseCSV(svc).rows); importStudents(parseCSV(stu).rows); importEnrollment(parseCSV(enr).rows);
    await Promise.all([persist('records'), persist('students'), persist('enrollment')]);
    logUpload('All', 'Sample data (synthetic)', RECORDS.length, 'Sample loaded');
    refreshAll(true);
  } catch (e) { console.error(e); alert('Could not load the sample files. Run the site through the local server.'); }
  finally { btns.forEach(b => { b.disabled = false; b.textContent = b.dataset.label; }); }
}
async function clearAllData() {
  if (!(await allowed('clear_all'))) return;
  if (!window.confirm('Delete ALL dashboard data stored in this browser (service records, student attributes, and enrollment)? This cannot be undone.')) return;
  RECORDS = []; STUDENTS = new Map(); ENROLL = {};
  await idbClear();
  logUpload('All', '—', 0, 'All data cleared');
  refreshAll(true);
}

/** Contributor: remove every service record for their own unit. */
async function clearUnitData() {
  const unit = ME?.unit, n = RECORDS.filter(r => r.u === unit).length;
  if (!(await allowed('clear_unit'))) return;
  if (!n) return alert(`There are no ${unit} records to remove.`);
  if (!window.confirm(`Remove all ${fmt(n)} ${unit} service records from this browser? Other units are not affected. This cannot be undone.`)) return;
  RECORDS = RECORDS.filter(r => r.u !== unit);
  await persist('records');
  logUpload('Service Records', '—', n, `Removed all ${unit} records`);
  refreshAll(false);
}

function rebuildIndexes() {
  RECORDS.sort((a, b) => (a.d < b.d ? -1 : a.d > b.d ? 1 : 0));
  MIN_DATE = RECORDS[0]?.d || ''; MAX_DATE = RECORDS[RECORDS.length - 1]?.d || '';
  FIRST_VISIT = new Map();
  for (const r of RECORDS) {
    const a = `${r.u}|${r.k}`, b = `*|${r.k}`;
    if (!FIRST_VISIT.has(a)) FIRST_VISIT.set(a, r.d);
    if (!FIRST_VISIT.has(b)) FIRST_VISIT.set(b, r.d);
  }
  const names = new Set([...RECORDS.map(r => r.term), ...Object.keys(ENROLL)]);
  const order = n => { const [s, y] = n.split(' '); return +y * 10 + { Spring: 1, Summer: 2, Fall: 3 }[s]; };
  TERMS = [...names].sort((a, b) => order(a) - order(b)).map(name => { const [start, end] = termBounds(name); return { name, start, end }; })
    .filter(t => MAX_DATE && t.start <= MAX_DATE);
}

function buildControls() {
  const opt = (v, l) => `<option value="${esc(v)}">${esc(l)}</option>`;
  $('termFilter').innerHTML = TERMS.length ? TERMS.slice().reverse().map(t => opt(t.name, t.name + (t.end >= MAX_DATE ? ' (to date)' : ''))).join('')
    + opt('all', 'All dates') + opt('custom', 'Custom range') : opt('', 'No data yet');
  $('unitFilter').innerHTML = opt('', 'All units') + AREAS.map(a =>
    `<optgroup label="${esc(a)}">${opt('area:' + a, 'All ' + a + ' units')}${UNITS.filter(u => u.area === a).map(u => opt(u.name, u.name)).join('')}</optgroup>`).join('');
  $('monthlyUnit').innerHTML = UNITS.map(u => opt(u.name, u.name)).join('') + opt('*', 'All units (portfolio)');
  $('repDimension').innerHTML = DIMENSIONS.map(([k, l]) => opt(k, l)).join('');
  $('programChildren').innerHTML = UNITS.map(u => `<button class="nav-child" data-unit="${esc(u.name)}">${esc(u.name)}</button>`).join('');
}

function setTerm(name) {
  $('termFilter').value = name;
  if (name === 'all') { $('startDate').value = MIN_DATE; $('endDate').value = MAX_DATE; }
  else if (name !== 'custom') { const [s, e] = termBounds(name); $('startDate').value = s; $('endDate').value = e < MAX_DATE ? e : MAX_DATE; }
  applyFilters();
}

// ------------------------------------------------------------------ compute
function uniqueIn(rows) { const s = new Set(); for (const r of rows) s.add(r.k); return s; }
function window_(start, end) { return RECORDS.filter(r => r.d >= start && r.d <= end); }

function applyFilters() {
  if (!RECORDS.length) { VIEW = null; renderEmpty(); return; }
  let start = $('startDate').value || MIN_DATE, end = $('endDate').value || MAX_DATE;
  if (start > end) [start, end] = [end, start];
  const sel = $('unitFilter').value;
  const winAll = window_(start, end);
  const win = winAll.filter(r => unitMatch(r.u, sel));
  const uniq = uniqueIn(win);
  const units = new Map();                       // student -> Set(units), all units in window
  for (const r of winAll) (units.get(r.k) || units.set(r.k, new Set()).get(r.k)).add(r.u);
  const terms = termsInRange(start, end);
  const singleTerm = terms.length === 1 ? terms[0] : null;
  const prevStart = shiftYear(start, -1), prevEnd = shiftYear(end < MAX_DATE ? end : MAX_DATE, -1);
  const hasPrev = prevStart >= MIN_DATE;
  const prevAll = hasPrev ? window_(prevStart, prevEnd) : [];
  VIEW = { start, end, sel, winAll, win, uniq, units, terms, singleTerm, prevAll, hasPrev };
  render();
}

// ------------------------------------------------------------------ render
function renderEmpty() {
  $('emptyState').hidden = false;
  $('overviewTitle').textContent = 'Portfolio Overview';
  $('overviewSubtitle').textContent = 'No data yet';
  ['kpiUnique', 'kpiMulti', 'kpiVisits'].forEach(id => ($(id).textContent = '0'));
  $('kpiRate').textContent = '0%';
  ['kpiUniqueNote', 'kpiMultiNote', 'kpiRateNote', 'kpiVisitsNote'].forEach(id => ($(id).textContent = ''));
  const msg = '<div class="empty">No data yet. Upload Service Records to see this chart.</div>';
  ['unitChart', 'overlapCounts', 'termChart', 'monthlyChart', 'repTable'].forEach(id => ($(id).innerHTML = msg));
  $('insights').hidden = true;
  $('overlapPairs').innerHTML = ''; $('monthlyNote').textContent = ''; $('pairsHead').hidden = true;
  $('startDate').value = ''; $('endDate').value = '';
  updateReportSummary();
}

function render() {
  const v = VIEW;
  $('emptyState').hidden = true; $('pairsHead').hidden = false;
  $('overviewTitle').textContent = v.sel ? selLabel(v.sel) : 'Portfolio Overview';
  $('overviewSubtitle').textContent = `${v.start} to ${v.end}` + (v.end === MAX_DATE ? ' (latest data)' : '') +
    ` · ${selLabel(v.sel)}`;
  renderInsights(); renderKPIs(); renderUnitChart(); renderOverlap(); renderTermChart(); renderMonthly(); renderRepresentation();
  updateReportSummary();
}

function changeNote(now, before, label) {
  if (!before) return '';
  const ch = (now - before) / before;
  return `<span class="${ch >= 0 ? 'up' : 'down'}">${ch >= 0 ? '▲' : '▼'} ${pct(Math.abs(ch), 0)}</span> vs same dates ${label}`;
}

/** "This month vs last month" strip. Numbers only — leaders draw their own conclusions. */
function renderInsights() {
  const v = VIEW, box = $('insights');
  const lastDay = (y, m) => new Date(Date.UTC(y, m, 0)).getUTCDate();
  let y = +v.end.slice(0, 4), m = +v.end.slice(5, 7);
  if (+v.end.slice(8) < lastDay(y, m)) { m--; if (!m) { m = 12; y--; } }      // use the last full month
  const key = (yy, mm) => `${yy}-${String(mm).padStart(2, '0')}`;
  const cur = key(y, m), prev = m === 1 ? key(y - 1, 12) : key(y, m - 1);
  if (prev < MIN_DATE.slice(0, 7)) { box.hidden = true; return; }
  const unit = v.sel && !v.sel.startsWith('area:') ? v.sel : '*';
  const stats = mo => {
    const rows = RECORDS.filter(r => r.d.slice(0, 7) === mo && unitMatch(r.u, v.sel)), u = uniqueIn(rows);
    let first = 0; for (const k of u) if (FIRST_VISIT.get(`${unit}|${k}`)?.slice(0, 7) === mo) first++;
    return { u: u.size, n: rows.length, f: first };
  };
  const a = stats(cur), b = stats(prev);
  const chip = (now, before, label) => {
    if (isSmall(now) || isSmall(before) || !before) return `<span class="insight"><b class="flat">—</b>${label} <small>(too few to compare)</small></span>`;
    const ch = (now - before) / before, cls = Math.abs(ch) < 0.005 ? 'flat' : ch > 0 ? 'up' : 'down';
    return `<span class="insight" title="${fmt(now)} vs ${fmt(before)}"><b class="${cls}">${cls === 'flat' ? '● 0%' : (ch > 0 ? '▲ +' : '▼ ') + pct(ch, 0).replace('-', '−')}</b>${label} <small>(${fmt(now)} vs ${fmt(before)})</small></span>`;
  };
  const mName = mo => `${MONTHS[+mo.slice(5) - 1]} ${mo.slice(0, 4)}`;
  box.innerHTML = `<div class="insights-title">${mName(cur)} vs ${mName(prev)}<small>${esc(selLabel(v.sel))} · last full month in the selected dates</small></div>
    ${chip(a.u, b.u, 'unique students')}${chip(a.n, b.n, 'interactions')}${chip(a.f, b.f, 'first-time students')}`;
  box.hidden = false;
}

function renderKPIs() {
  const v = VIEW;
  const n = v.uniq.size;
  let multi = 0; for (const k of v.uniq) if (v.units.get(k).size >= 2) multi++;
  const prevUniq = v.hasPrev ? uniqueIn(v.prevAll.filter(r => unitMatch(r.u, v.sel))).size : 0;
  const hideMulti = isSmall(multi) || isSmall(n - multi);
  $('kpiUnique').textContent = safeCount(n);
  $('kpiUniqueNote').innerHTML = (!isSmall(n) && !isSmall(prevUniq) && changeNote(n, prevUniq, 'last year')) || 'Each student counted once';
  $('kpiMulti').textContent = hideMulti && multi ? '<10' : fmt(multi);
  $('kpiMultiNote').textContent = n && !hideMulti ? `${pct(multi / n)} of students reached` : n ? 'Hidden to protect privacy' : '';
  const enrolled = v.singleTerm ? ENROLL[v.singleTerm]?.All?.['All Students'] : null;
  $('kpiRate').textContent = enrolled ? (isSmall(n) ? '<10 students' : pct(n / enrolled)) : '–';
  $('kpiRateNote').textContent = enrolled ? `of ${fmt(enrolled)} enrolled in ${v.singleTerm}`
    : !Object.keys(ENROLL).length ? 'Upload Enrollment to see this' : v.singleTerm ? `No enrollment for ${v.singleTerm}` : 'Pick dates within one semester';
  $('kpiVisits').textContent = fmt(v.win.length);
  $('kpiVisitsNote').textContent = n ? `${(v.win.length / n).toFixed(1)} per student` : '';
}

function renderUnitChart() {
  const v = VIEW;
  const now = {}, prev = {};
  for (const u of UNITS) { now[u.name] = new Set(); prev[u.name] = new Set(); }
  for (const r of v.winAll) now[r.u]?.add(r.k);
  for (const r of v.prevAll) prev[r.u]?.add(r.k);
  const rows = UNITS.map(u => ({ u: u.name, n: now[u.name].size, p: prev[u.name].size })).sort((a, b) => b.n - a.n);
  const max = Math.max(1, ...rows.map(r => r.n));
  $('unitChart').innerHTML = rows.map(r => {
    const ch = r.p && !isSmall(r.n) && !isSmall(r.p) ? (r.n - r.p) / r.p : null;
    const dim = v.sel && !unitMatch(r.u, v.sel) ? ' dim' : '';
    return `<button class="bar-row unit-row${dim}" data-unit="${esc(r.u)}" title="${esc(r.u)}: ${safeCount(r.n)} unique students${r.p ? `; ${safeCount(r.p)} same dates last year` : ''}">
      <span class="bar-label">${esc(r.u)}</span>
      <span class="bar-track"><span class="bar-fill" style="width:${(r.n / max) * 100}%"></span></span>
      <span class="bar-value">${safeCount(r.n)}</span>
      <span class="bar-change ${ch == null ? '' : ch >= 0 ? 'up' : 'down'}">${ch == null ? '—' : (ch >= 0 ? '▲ ' : '▼ ') + pct(Math.abs(ch), 0)}</span>
    </button>`;
  }).join('');
}

function renderOverlap() {
  const v = VIEW;
  const buckets = [0, 0, 0];
  const pairs = new Map();
  const focus = v.sel && !v.sel.startsWith('area:') ? v.sel : null;
  for (const k of v.uniq) {
    const set = [...v.units.get(k)].sort();
    buckets[Math.min(set.length, 3) - 1]++;
    for (let i = 0; i < set.length; i++) for (let j = i + 1; j < set.length; j++) {
      if (focus && set[i] !== focus && set[j] !== focus) continue;
      const key = set[i] + ' + ' + set[j];
      pairs.set(key, (pairs.get(key) || 0) + 1);
    }
  }
  const total = v.uniq.size || 1;
  const labels = ['1 unit', '2 units', '3 or more units'];
  const max = Math.max(1, ...buckets);
  $('overlapSubtitle').textContent = focus ? `${focus} students, by number of units used in the selected dates` : 'Students reached in the selected dates, by number of units used';
  const hideB = suppressedIdx(buckets);
  $('overlapCounts').innerHTML = buckets.map((b, i) => { const h = hideB.has(i);
    return `<div class="bar-row" title="${labels[i]}: ${h ? 'hidden to protect privacy' : `${fmt(b)} students (${pct(b / total)})`}">
      <span class="bar-label">${labels[i]}</span><span class="bar-track"><span class="bar-fill" style="width:${h ? 0 : (b / max) * 100}%"></span></span>
      <span class="bar-value">${h ? '<10*' : fmt(b)}</span><span class="bar-change">${h ? '—' : pct(b / total, 0)}</span></div>`; }).join('')
    + (hideB.size ? '<p class="chart-note">* Hidden to protect privacy (groups under 10, plus one more so the hidden number can\'t be worked out).</p>' : '');
  const top = [...pairs.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
  $('overlapPairs').innerHTML = top.length ? `<table class="pair-table"><tbody>${top.map(([p, n]) =>
    `<tr><td>${esc(p)}</td><td class="num">${safeCount(n)}</td></tr>`).join('')}</tbody></table>` : '<div class="empty">No students used more than one unit.</div>';
}

function renderTermChart() {
  const v = VIEW;
  const range = $('termChartRange').value || '2';

  let visibleTerms = [];

  // Monthly filters: include semesters overlapping the selected period.
  if (range.startsWith('m')) {
    const months = Number(range.substring(1));

    const today = new Date();
    today.setHours(23, 59, 59, 999);

    const cutoff = new Date(today);
    const originalDay = cutoff.getDate();

    cutoff.setDate(1);
    cutoff.setMonth(cutoff.getMonth() - months);

    const lastDay = new Date(
      cutoff.getFullYear(),
      cutoff.getMonth() + 1,
      0
    ).getDate();

    cutoff.setDate(Math.min(originalDay, lastDay));
    cutoff.setHours(0, 0, 0, 0);

    visibleTerms = TERMS.filter(t => {
      const termStart = new Date(t.start + 'T00:00:00');
      const termEnd = new Date(t.end + 'T23:59:59');

      return termEnd >= cutoff && termStart <= today;
    });

  } else {
    // Calendar-year filters
    const years = TERMS.map(t => {
      const match = t.name.match(/\d{4}/);
      return match ? Number(match[0]) : null;
    }).filter(year => year !== null);

    const latestYear = Math.max(...years);

    visibleTerms = TERMS.filter(t => {
      const match = t.name.match(/\d{4}/);
      if (!match) return false;

      const year = Number(match[0]);

      if (range === 'all') return true;

      const numberOfYears = Number(range);
      const firstYear = latestYear - numberOfYears + 1;

      return year >= firstYear && year <= latestYear;
    });
  }

  // Sort semesters chronologically
  visibleTerms.sort((a, b) => a.start.localeCompare(b.start));

  // Count unique students in each semester
  const by = new Map(
    visibleTerms.map(t => [t.name, new Set()])
  );

  for (const r of RECORDS) {
    if (unitMatch(r.u, v.sel) && by.has(r.term)) {
      by.get(r.term).add(r.k);
    }
  }

  const max = Math.max(
    1,
    ...[...by.values()].map(s => s.size)
  );

  // Time-range description
  const rangeLabels = {
    m1: 'Last 1 month',
    m3: 'Last 3 months',
    m6: 'Last 6 months',
    m12: 'Last 12 months',
    1: 'Latest calendar year',
    2: 'Last 2 calendar years',
    3: 'Last 3 calendar years',
    all: 'All available years'
  };

  $('termTrendSubtitle').textContent =
    `${selLabel(v.sel)} · ${rangeLabels[range]} · Unique students reached · Click a semester to select it`;

  if (!visibleTerms.length) {
    $('termChart').innerHTML =
      '<div class="empty">No semester data is available for this time range.</div>';
    return;
  }

  // Draw semester bars
  $('termChart').innerHTML = visibleTerms.map(t => {
    const n = by.get(t.name).size;
    const enr = ENROLL[t.name]?.All?.['All Students'];

    const active = v.singleTerm === t.name ? ' active' : '';

    // Include the selected department/unit in the hover tooltip
    const departmentName = selLabel(v.sel);

    const tooltip =
      `${departmentName} | ${t.name} | ${safeCount(n)} unique students`;

    return `
      <button class="col${active}"
        data-term="${esc(t.name)}"
        title="${esc(tooltip)}">

        <span class="col-value">${safeCount(n)}</span>

        <span class="col-bar"
          style="height:${(n / max) * 170}px">
        </span>

        <span class="col-label">
          ${esc(t.name.replace('Spring', 'Spr').replace('Summer', 'Sum'))}
        </span>

        <span class="col-sub">
          ${enr && !isSmall(n) ? pct(n / enr, 0) + ' reached' : ''}
        </span>

      </button>
    `;
  }).join('');
}

function renderMonthly() {
  if (!RECORDS.length) return;
  const unit = $('monthlyUnit').value || UNITS[0].name;
  const months = new Map();   // YYYY-MM -> {first:Set, ret:Set}
  for (let y = +MIN_DATE.slice(0, 4); y <= +MAX_DATE.slice(0, 4); y++)
    for (let m = 1; m <= 12; m++) { const key = `${y}-${String(m).padStart(2, '0')}`; if (key >= MIN_DATE.slice(0, 7) && key <= MAX_DATE.slice(0, 7)) months.set(key, { first: new Set(), ret: new Set() }); }
  for (const r of RECORDS) {
    if (unit !== '*' && r.u !== unit) continue;
    const m = months.get(r.d.slice(0, 7)); if (!m) continue;
    const first = FIRST_VISIT.get(`${unit === '*' ? '*' : r.u}|${r.k}`);
    if (first.slice(0, 7) === r.d.slice(0, 7)) m.first.add(r.k); else m.ret.add(r.k);
  }
  for (const m of months.values()) for (const k of m.first) m.ret.delete(k);
  const list = [...months.entries()];
  const max = Math.max(1, ...list.map(([, m]) => m.first.size + m.ret.size));
  let prevTerm = '';
  $('monthlyChart').innerHTML = list.map(([key, m]) => {
    const [y, mo] = key.split('-'); const f = m.first.size, rt = m.ret.size, tot = f + rt;
    const term = termOf(`${key}-20`); const start = term !== prevTerm; prevTerm = term;
    const partial = key === MAX_DATE.slice(0, 7) && MAX_DATE.slice(8) < '28';
    const hideSplit = isSmall(f) || isSmall(rt);
    return `<div class="col${start ? ' term-start' : ''}" title="${MONTHS[+mo - 1]} ${y}${partial ? ' (partial month)' : ''}: ${safeCount(tot)} students${isSmall(tot) || hideSplit ? '' : ` — ${fmt(f)} first-time, ${fmt(rt)} returning (${pct(rt / tot, 0)} returning)`}">
      <span class="col-value">${safeCount(tot)}</span>
      <span class="col-bar seg-a" style="height:${(hideSplit ? 0 : f / max) * 170}px"></span>
      <span class="col-bar seg-b${hideSplit ? ' seg-hidden' : ''}" style="height:${((hideSplit ? tot : rt) / max) * 170}px"></span>
      <span class="col-label">${MONTHS[+mo - 1]}${partial ? '*' : ''}</span>
      <span class="col-sub term-tag">${start ? esc(term.replace('Spring', 'Spr').replace('Summer', 'Sum')) : ''}</span></div>`;
  }).join('');
  const full = list.filter(([k]) => k < MAX_DATE.slice(0, 7) || MAX_DATE.slice(8) >= '28');
  const peak = full.reduce((a, b) => (b[1].first.size + b[1].ret.size > a[1].first.size + a[1].ret.size ? b : a), full[0]);
  const last = full[full.length - 1];
  if (peak && last) {
    const [py, pm] = peak[0].split('-'), [ly, lm] = last[0].split('-');
    const lt = last[1].first.size + last[1].ret.size;
    $('monthlyNote').textContent = `Peak month: ${MONTHS[+pm - 1]} ${py} (${fmt(peak[1].first.size + peak[1].ret.size)} students). ` +
      `${MONTHS[+lm - 1]} ${ly}: ${lt && !isSmall(last[1].ret.size) && !isSmall(last[1].first.size) ? pct(last[1].ret.size / lt, 0) + ' of students were returning' : 'returning share hidden (small numbers)'}. * = partial month.`;
  }
}

function representationRows() {
  const v = VIEW, dim = $('repDimension').value;
  const served = new Map(); let matched = 0, unmatched = 0;
  for (const k of v.uniq) {
    const s = STUDENTS.get(k);
    if (!s) { unmatched++; continue; }
    matched++; served.set(s[dim], (served.get(s[dim]) || 0) + 1);
  }
  const enrolled = new Map(); let enrTotal = 0;
  for (const t of v.terms) for (const [g, n] of Object.entries(ENROLL[t]?.[dim] || {})) { enrolled.set(g, (enrolled.get(g) || 0) + n); enrTotal += n; }
  const groups = [...new Set([...enrolled.keys(), ...served.keys()])];
  const termEnr = v.singleTerm ? ENROLL[v.singleTerm]?.[dim] || {} : null;
  const rows = groups.map(g => {
    const s = served.get(g) || 0, e = enrolled.get(g) || 0;
    const sShare = matched ? s / matched : 0, eShare = enrTotal ? e / enrTotal : 0;
    const rate = termEnr && termEnr[g] ? s / termEnr[g] : null;
    const idx = eShare ? sShare / eShare : null;
    return { g, s, e, sShare, eShare, rate, idx, small: false };
  }).sort((a, b) => b.eShare - a.eShare);
  const hide = suppressedIdx(rows.map(r => r.s));
  if (unmatched > 0 && unmatched < SUPPRESS && !hide.size) {   // the unmatched count is shown too, so protect it the same way
    const i = rows.map((r, i) => [r.s, i]).filter(([c]) => c > 0).sort((a, b) => a[0] - b[0])[0]; if (i) hide.add(i[1]);
  }
  hide.forEach(i => (rows[i].small = true));
  return { dim, rows, matched, unmatched };
}

function renderRepresentation() {
  if (!VIEW) return;
  const v = VIEW, dim = $('repDimension').value;
  const label = DIMENSIONS.find(d => d[0] === dim)?.[1] || dim;
  const hasDimensionEnrollment = v.terms.some(t => ENROLL[t]?.[dim] && Object.keys(ENROLL[t][dim]).length);
  const missing = [!STUDENTS.size && 'Student Attributes', !hasDimensionEnrollment && 'Enrollment for this demographic dimension'].filter(Boolean);
  if (missing.length) {
    $('repSubtitle').textContent = `${selLabel(v.sel)} · ${label}`;
    $('repTable').innerHTML = `<div class="empty">Upload ${missing.join(' and ')} to compare service users with enrolled students${missing.includes('Enrollment for this demographic dimension') && Object.keys(ENROLL).length ? ' for the selected semester and demographic dimension' : ''}.</div>`;
    return;
  }

  const { rows, unmatched } = representationRows();
  $('repSubtitle').textContent = `${selLabel(v.sel)} · ${label} · ${v.terms.length === 1 ? v.terms[0] : v.terms.length + ' semesters'} in selected date range`;
  if (!rows.length) {
    $('repTable').innerHTML = '<div class="empty">No demographic groups match the selected filters.</div>';
    return;
  }

  // Each bar uses a fixed 0–100% scale so the two percentages are directly comparable.
  $('repTable').innerHTML = `<div class="rep-visual">${rows.map(r => {
    const gap = (r.sShare - r.eShare) * 100;
    const gapText = r.small ? 'Gap unavailable' : `${gap > 0 ? '+' : ''}${gap.toFixed(1)} percentage points`;
    return `<section class="rep-group" aria-label="${esc(r.g)} demographic comparison">
      <div class="rep-group-heading"><strong>${esc(r.g)}</strong><span class="rep-gap ${r.small ? 'muted' : gap > 0.05 ? 'positive' : gap < -0.05 ? 'negative' : ''}">${gapText}</span></div>
      <div class="rep-measure"><span class="rep-measure-label">Service users</span><div class="rep-track"><span class="rep-track-fill served-fill" style="width:${r.small ? 0 : Math.max(0, Math.min(100, r.sShare * 100))}%"></span></div><strong class="rep-percent">${r.small ? '—' : pct(r.sShare)}</strong></div>
      <div class="rep-measure"><span class="rep-measure-label">Enrollment</span><div class="rep-track"><span class="rep-track-fill enrolled-fill" style="width:${Math.max(0, Math.min(100, r.eShare * 100))}%"></span></div><strong class="rep-percent">${pct(r.eShare)}</strong></div>
      <div class="rep-group-footer">Students served: <strong>${r.small ? (isSmall(r.s) ? '&lt;10*' : 'hidden*') : fmt(r.s)}</strong></div>
    </section>`;
  }).join('')}</div>${rows.some(r => r.small) ? '<p class="chart-note">* Groups with fewer than 10 students are hidden, along with an additional group when needed to protect privacy.</p>' : ''}${unmatched ? `<p class="chart-note">${safeCount(unmatched)} service users had no matching attribute record and are excluded from the service-user percentages.</p>` : ''}<p class="chart-note">The gap is the service-user share minus the enrollment share. A positive gap means the group makes up a larger share of service users than of enrolled students; it does not explain why.</p>${v.singleTerm ? '' : '<p class="chart-note">Enrollment shares combine the semesters touched by the selected date range. Service-user shares count each student once in that date range.</p>'}`;
}

// ------------------------------------------------------------------ pages
function showPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active-page'));
  if ((name === 'users' && ME?.role !== 'Admin') || (name === 'upload' && ME?.role === 'Viewer')) name = 'overview';
  $(name + 'Page').classList.add('active-page');
  if (name === 'users') loadUsers();
  document.querySelectorAll('.nav-item[data-page]').forEach(b => b.classList.toggle('active', b.dataset.page === name));
  if (innerWidth < 720) $('sidebar').classList.remove('open');
}
function selectUnit(u) { $('unitFilter').value = u; showPage('overview'); if (UNIT_AREA[u]) $('monthlyUnit').value = u; applyFilters(); }

// ------------------------------------------------------------------ import (shared by upload and sample loading)
/** Adds new service records; returns {added, dup, errors}. */
function importRecords(rows, dry = false) {
  const existing = new Set(RECORDS.map(recKey));
  let added = 0, dup = 0; const errors = [];
  rows.forEach((r, i) => {
    const k = r.Student_Key, d = normDate(r.Date);
    let err = null;
    if (CAMPUS_ID_RE.test(k)) err = `Student_Key "${k}" looks like a campus ID. Use the anonymous key instead.`;
    else if (!KEY_RE.test(k)) err = `Student_Key "${k}" is not a valid anonymous key (S + 8 characters 0-9/a-f).`;
    else if (!UNIT_AREA[r.Unit]) err = `Unit "${r.Unit}" is not one of the dashboard's units.`;
    else if (!d) err = `Date "${r.Date}" is not a valid date.`;
    else if (!r.Activity_Type) err = 'Activity_Type is empty.';
    if (err) { errors.push(`Row ${i + 2}: ${err}`); return; }
    const rec = { k, u: r.Unit, d, t: r.Activity_Type, term: termOf(d) }, key = recKey(rec);
    if (existing.has(key)) { dup++; return; }
    existing.add(key); if (!dry) RECORDS.push(rec); added++;
  });
  return { added, dup, errors };
}
/** Adds or replaces student attribute rows by Student_Key. */
function importStudents(rows, dry = false) {
  let added = 0, updated = 0; const errors = [], seen = new Set();
  rows.forEach((r, i) => {
    const k = r.Student_Key;
    let err = null;
    if (CAMPUS_ID_RE.test(k)) err = `Student_Key "${k}" looks like a campus ID. Use the anonymous key instead.`;
    else if (!KEY_RE.test(k)) err = `Student_Key "${k}" is not a valid anonymous key.`;
    else { const empty = DIMENSIONS.map(d => d[0]).filter(d => !r[d]); if (empty.length) err = `Empty value in ${empty.join(', ')}.`; }
    if (err) { errors.push(`Row ${i + 2}: ${err}`); return; }
    const rec = { Student_Key: k }; for (const [d] of DIMENSIONS) rec[d] = r[d];
    if (STUDENTS.has(k) || seen.has(k)) updated++; else added++;
    seen.add(k); if (!dry) STUDENTS.set(k, rec);
  });
  return { added, updated, errors };
}
/** Replaces enrollment for every term that appears in the file. */
function importEnrollment(rows, dry = false) {
  const valid = [], errors = [], dims = ['All', ...DIMENSIONS.map(d => d[0])];
  rows.forEach((r, i) => {
    let err = null;
    if (!/^(Spring|Summer|Fall) \d{4}$/.test(r.Term)) err = `Term "${r.Term}" must look like "Fall 2026".`;
    else if (!dims.includes(r.Dimension)) err = `Dimension "${r.Dimension}" must be one of: ${dims.join(', ')}.`;
    else if (!r.Group) err = 'Group is empty.';
    else if (!/^\d+$/.test(r.Enrolled)) err = `Enrolled "${r.Enrolled}" must be a whole number.`;
    if (err) errors.push(`Row ${i + 2}: ${err}`); else valid.push(r);
  });
  const terms = [...new Set(valid.map(r => r.Term))];
  const replaced = terms.filter(t => ENROLL[t]);
  const noAll = terms.filter(t => !valid.some(r => r.Term === t && r.Dimension === 'All'));
  if (!dry) {
    for (const t of terms) delete ENROLL[t];
    for (const r of valid) ((ENROLL[r.Term] ??= {})[r.Dimension] ??= {})[r.Group] = Number(r.Enrolled);
  }
  return { added: valid.length, terms, replaced, errors, noAll };
}

// ------------------------------------------------------------------ upload: drop → detect → preview → confirm
let PENDING = null;   // { name, type, rows, summary }
const TEMPLATES = {
  records: [UPLOAD_TYPES.records.required, ['S3fa91c0e', 'Retriever Essentials', '2026-10-01', 'Pantry Visit']],
  students: [UPLOAD_TYPES.students.required, ['S3fa91c0e', 'Undergraduate', 'COEIT', 'Yes', 'Yes', 'Asian', 'Commuter', 'No']],
  enrollment: [UPLOAD_TYPES.enrollment.required, ['Fall 2026', 'All', 'All Students', '14000']],
};
function detectType(headers) {
  return Object.keys(UPLOAD_TYPES).find(t => UPLOAD_TYPES[t].required.every(c => headers.includes(c))) || null;
}
function showResult(kind, html) {
  const el = $('uploadResult'); el.className = `upload-result ${kind}`; el.innerHTML = html; el.hidden = false;
}
const problemList = errors => !errors.length ? '' :
  `<details class="problems"><summary>Show ${fmt(errors.length)} problem${errors.length === 1 ? '' : 's'}</summary><ul>${errors.slice(0, 50).map(e => `<li>${esc(e)}</li>`).join('')}${errors.length > 50 ? `<li>…and ${fmt(errors.length - 50)} more</li>` : ''}</ul></details>`;

async function handleFile(f) {
  PENDING = null;
  if (!f) return;
  if (!/\.csv$/i.test(f.name)) { showResult('bad', `<strong>Not a CSV file.</strong> Please choose a .csv file.`); return; }
  const { headers, rows } = parseCSV(await f.text());
  const lower = headers.map(h => h.toLowerCase().replace(/_/g, ' ').trim());
  const pii = headers.filter((h, i) => PII_HEADERS.includes(lower[i]));
  if (pii.length) {
    showResult('bad', `<strong>File rejected: it has personal information columns</strong> (${esc(pii.join(', '))}). Remove them and use Student_Key instead. Nothing was added.`);
    logUpload('Unknown', f.name, 0, 'Rejected - personal information columns'); return;
  }
  const type = detectType(headers);
  if (!type) {
    showResult('bad', `<strong>We couldn't match this file.</strong> Its columns are: ${esc(headers.join(', ') || '(none)')}.<br>It needs one of these column sets:
      <ul>${Object.values(UPLOAD_TYPES).map(t => `<li><b>${t.label}:</b> ${t.required.join(', ')}</li>`).join('')}</ul>`);
    logUpload('Unknown', f.name, 0, 'Rejected - unknown file type'); return;
  }
  const label = UPLOAD_TYPES[type].label;
  const units = type === 'records' ? [...new Set(rows.map(r => r.Unit).filter(u => UNIT_AREA[u]))] : [];
  const auth = await authorize('upload', type, units);
  if (!auth.ok) {
    showResult('bad', `<strong>Not allowed: ${label}.</strong> ${esc(auth.message)} Nothing was added.`);
    logUpload(label, f.name, 0, 'Rejected - no permission'); $('csvFile').value = ''; return;
  }
  let lines = [], errors, ok;
  if (type === 'records') {
    const r = importRecords(rows, true); errors = r.errors; ok = r.added;
    lines = [`<b>${fmt(r.added)}</b> new`, `<b>${fmt(r.dup)}</b> duplicates skipped`, `<b>${fmt(r.errors.length)}</b> invalid`];
  } else if (type === 'students') {
    const r = importStudents(rows, true); errors = r.errors; ok = r.added + r.updated;
    lines = [`<b>${fmt(r.added)}</b> new`, `<b>${fmt(r.updated)}</b> updated`, `<b>${fmt(r.errors.length)}</b> invalid`];
  } else {
    const r = importEnrollment(rows, true); errors = [...r.errors]; ok = r.added;
    if (r.noAll.length) errors.unshift(`Warning: no "All, All Students" row for ${r.noAll.join(', ')}. Participation rate will not show for these semesters.`);
    lines = [`<b>${fmt(r.added)}</b> rows for ${esc(r.terms.join(', ') || 'no semesters')}`, `<b>${fmt(r.errors.length)}</b> invalid`];
    if (r.replaced.length) lines.push(`<span class="warn">Will replace ${esc(r.replaced.join(', '))}</span>`);
  }
  PENDING = { name: f.name, type, rows, ok };
  showResult(!ok ? 'bad' : errors.length ? 'warn' : 'good', `<div class="result-main"><span class="result-icon">${ok && !errors.length ? '✓' : '!'}</span><div>
      <strong>Detected: ${label}</strong> — ${fmt(rows.length)} rows · ${esc(f.name)}
      <div class="result-counts">${lines.join(' · ')}</div>${ok ? '' : '<div>Nothing to add from this file.</div>'}</div>
      <div class="result-actions"><button type="button" class="link-btn" id="cancelUploadBtn">Cancel</button>${ok ? '<button type="button" class="gold-btn" id="confirmUploadBtn">Confirm Upload</button>' : ''}</div></div>${problemList(errors)}`);
  $('cancelUploadBtn').onclick = cancelUpload;
  if (ok) $('confirmUploadBtn').onclick = confirmUpload;
}
function cancelUpload() { PENDING = null; $('uploadResult').hidden = true; $('csvFile').value = ''; }
async function confirmUpload() {
  if (!PENDING) return;
  const { name, type, rows } = PENDING, label = UPLOAD_TYPES[type].label;
  let status, count, msg;
  if (type === 'records') {
    const r = importRecords(rows); count = r.added; await persist('records');
    status = 'Success' + (r.dup ? ` (${r.dup} duplicates)` : '') + (r.errors.length ? ` (${r.errors.length} invalid)` : '');
    msg = `${fmt(r.added)} new records added`;
  } else if (type === 'students') {
    const r = importStudents(rows); count = r.added + r.updated; await persist('students');
    status = 'Success' + (r.updated ? ` (${r.updated} updated)` : '') + (r.errors.length ? ` (${r.errors.length} invalid)` : '');
    msg = `${fmt(r.added)} students added, ${fmt(r.updated)} updated`;
  } else {
    const r = importEnrollment(rows); count = r.added; await persist('enrollment');
    status = `Success - ${r.terms.join(', ')}` + (r.errors.length ? ` (${r.errors.length} invalid)` : '');
    msg = `Enrollment loaded for ${r.terms.join(', ')}`;
  }
  PENDING = null; $('csvFile').value = '';
  logUpload(label, name, count, status);
  refreshAll(false);
  showResult('good', `<div class="result-main"><span class="result-icon">✓</span><div><strong>Uploaded: ${label}</strong> — ${esc(msg)}.
    <div class="result-counts"><a href="#" id="goOverviewLink">View dashboard</a> · <a href="#" id="goHistoryLink">See Data History</a></div></div></div>`);
  $('goOverviewLink').onclick = e => { e.preventDefault(); showPage('overview'); };
  $('goHistoryLink').onclick = e => { e.preventDefault(); showPage('history'); };
}
function downloadTemplate(type) { downloadCSV(`template_${type}.csv`, TEMPLATES[type]); }

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const niceMonth = iso => `${MONTH_NAMES[+iso.slice(5, 7) - 1]} ${iso.slice(0, 4)}`;
function renderDataStatus() {
  const terms = Object.keys(ENROLL);
  const items = [
    ['Service Records', RECORDS.length ? `${fmt(RECORDS.length)} records` : '', RECORDS.length ? `${niceMonth(MIN_DATE)} – ${niceMonth(MAX_DATE)}` : ''],
    ['Students', STUDENTS.size ? `${fmt(STUDENTS.size)} students` : '', ''],
    ['Enrollment', terms.length ? `${terms.length} semesters` : '', ''],
  ];
  const loaded = items.filter(i => i[1]).length;
  $('dataStatus').innerHTML = items.map(([name, val, sub]) => `<div class="status-card ${val ? 'on' : 'off'}">
      <div class="status-top"><span class="status-dot">${val ? '✓' : '○'}</span><span>${name}</span></div>
      <strong>${val ? esc(val) : 'Not loaded'}</strong><small>${esc(sub)}</small></div>`).join('');
  const missing = items.filter(i => !i[1]).map(i => i[0]);
  $('readyBadge').className = `ready-badge ${loaded === 3 ? 'ok' : loaded ? 'part' : 'none'}`;
  $('readyBadge').textContent = loaded === 3 ? '✓ All files loaded' : loaded ? `Missing: ${missing.join(', ')}` : 'No data yet';
  $('sampleInline').hidden = loaded > 0;
}

function renderHistory() {
  const h = getUploadHistory();
  $('historyBody').innerHTML = h.length ? h.map((x, i) => `<tr><td>${esc(x.date)}</td><td>${esc(x.type || 'Service Records')}</td><td>${esc(x.name)}</td><td>${fmt(x.records)}</td><td>${esc(x.status)}</td><td>${esc(x.by || '—')}</td><td>${ME?.role === 'Admin' ? `<button class="delete-history-btn" type="button" data-history-index="${i}">Delete</button>` : ''}</td></tr>`).join('')
    : '<tr><td colspan="7" class="empty">No uploads yet.</td></tr>';
  document.querySelectorAll('.delete-history-btn').forEach(btn => (btn.onclick = () => deleteHistoryEntry(Number(btn.dataset.historyIndex))));
}
function deleteHistoryEntry(i) {
  const h = getUploadHistory(); const e = h[i]; if (!e) return;
  if (!window.confirm(`Delete this Data History entry?\n\n${e.name}\n${e.date}\n\nThis only deletes the history log. Dashboard data will NOT be removed.`)) return;
  h.splice(i, 1); saveUploadHistory(h); renderHistory();
}

// ------------------------------------------------------------------ reports
function updateReportSummary() {
  if (!$('reportSummary')) return;
  if (!VIEW) { $('reportSummary').innerHTML = '<div class="summary-item"><span>Status</span><strong>No data yet</strong></div>'; return; }
  const v = VIEW; let multi = 0; for (const k of v.uniq) if (v.units.get(k).size >= 2) multi++;
  const enr = v.singleTerm ? ENROLL[v.singleTerm]?.All?.['All Students'] : null;
  const pairs = [['Dates', `${v.start} to ${v.end}`], ['Unit', selLabel(v.sel)], ['Unique Students', safeCount(v.uniq.size)],
    ['Served by 2+ Units', isSmall(multi) || isSmall(v.uniq.size - multi) ? (multi ? '<10' : '0') : fmt(multi)], ['Participation Rate', enr && !isSmall(v.uniq.size) ? pct(v.uniq.size / enr) : '–'], ['Total Interactions', fmt(v.win.length)]];
  $('reportSummary').innerHTML = pairs.map(([a, b]) => `<div class="summary-item"><span>${a}</span><strong>${esc(b)}</strong></div>`).join('');
}
function downloadCSV(name, rows) {
  const cell = x => { const s = String(x ?? ''); return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s; };
  const blob = new Blob([rows.map(r => r.map(cell).join(',')).join('\n')], { type: 'text/csv' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); URL.revokeObjectURL(a.href);
}
const sup = n => (n > 0 && n < SUPPRESS ? '<10' : n);
function exportReach() {
  if (!VIEW) return alert('No data to export yet.');
  const v = VIEW; const out = [['Term', 'Unit', 'Unique Students', 'Interactions', 'Students Using 2+ Units', 'Enrolled', 'Participation Rate']];
  for (const term of v.terms) {
    const [ts, te] = termBounds(term), s = ts > v.start ? ts : v.start, e = te < v.end ? te : v.end;
    const rows = window_(s, e), units = new Map();
    for (const r of rows) (units.get(r.k) || units.set(r.k, new Set()).get(r.k)).add(r.u);
    const enr = ENROLL[term]?.All?.['All Students'] || '';
    const line = (label, rs) => { const u = uniqueIn(rs); let m = 0; for (const k of u) if (units.get(k).size >= 2) m++;
      out.push([term, label, sup(u.size), rs.length, isSmall(m) || isSmall(u.size - m) ? (m ? '<10' : 0) : m, enr, enr && u.size >= SUPPRESS ? pct(u.size / enr) : '']); };
    line(selLabel(v.sel), rows.filter(r => unitMatch(r.u, v.sel)));
    if (!v.sel || v.sel.startsWith('area:')) for (const u of UNITS) if (unitMatch(u.name, v.sel)) line(u.name, rows.filter(r => r.u === u.name));
  }
  downloadCSV(`dos-reach-summary_${v.start}_${v.end}.csv`, out);
}
function exportRepresentation() {
  if (!VIEW) return alert('No data to export yet.');
  const v = VIEW, { dim, rows } = representationRows();
  downloadCSV(`dos-representation_${dim}_${v.start}_${v.end}.csv`, [['Dates', 'Unit', 'Dimension', 'Group', 'Students Served', 'Share Served', 'Share Enrolled', 'Participation Rate', 'Index'],
    ...rows.map(r => [`${v.start} to ${v.end}`, selLabel(v.sel), dim, r.g, r.small ? (isSmall(r.s) ? '<10' : 'hidden') : r.s, r.small ? '' : pct(r.sShare), pct(r.eShare), r.small || r.rate == null ? '' : pct(r.rate), r.small || r.idx == null ? '' : r.idx.toFixed(2)])]);
}

// ------------------------------------------------------------------ events
function bindEvents() {
  $('applyBtn').onclick = () => { if ($('termFilter').value !== 'all') { const t = termsInRange($('startDate').value, $('endDate').value); const [s, e] = t.length === 1 ? termBounds(t[0]) : []; $('termFilter').value = t.length === 1 && $('startDate').value === s && ($('endDate').value === e || $('endDate').value === MAX_DATE) ? t[0] : 'custom'; } applyFilters(); };
  $('termFilter').onchange = e => { if (e.target.value !== 'custom') setTerm(e.target.value); };
  ['startDate', 'endDate'].forEach(id => $(id).addEventListener('change', () => ($('termFilter').value = 'custom')));
  $('unitFilter').onchange = e => { if (UNIT_AREA[e.target.value]) $('monthlyUnit').value = e.target.value; applyFilters(); };
  $('monthlyUnit').onchange = renderMonthly;
  $('termChartRange').onchange = renderTermChart;
  $('repDimension').onchange = renderRepresentation;
  $('programToggle').onclick = () => selectUnit('');
  document.querySelectorAll('[data-page]').forEach(b => (b.onclick = () => showPage(b.dataset.page)));
  document.addEventListener('click', e => {
    const u = e.target.closest('[data-unit]'); if (u) { selectUnit(u.dataset.unit); return; }
    const t = e.target.closest('[data-term]'); if (t) { setTerm(t.dataset.term); }
  });
  $('reportExportBtn').onclick = exportReach; $('repExportBtn').onclick = exportRepresentation;
  const drop = $('dropZone');
  $('csvFile').onchange = e => handleFile(e.target.files[0]);
  drop.onclick = e => { if (!e.target.closest('button')) $('csvFile').click(); };
  drop.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('csvFile').click(); } };
  ['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('drag'); }));
  drop.addEventListener('drop', e => handleFile(e.dataTransfer.files[0]));
  document.querySelectorAll('[data-template]').forEach(b => (b.onclick = () => downloadTemplate(b.dataset.template)));
  document.querySelectorAll('.sample-btn').forEach(b => (b.onclick = loadSampleData));
  $('clearDataBtn').onclick = clearAllData; $('clearUnitBtn').onclick = clearUnitData;
  $('goUploadBtn').onclick = () => showPage('upload'); $('menuBtn').onclick = () => $('sidebar').classList.toggle('open');
}
init().catch(err => { console.error(err); $('overviewSubtitle').textContent = 'Could not open browser storage. Use a normal (not private) browser window.'; });

// ------------------------------------------------------------------ authentication
async function checkSession() {
  try {
    const r = await fetch('/api/session', { credentials: 'same-origin', cache: 'no-store' });
    const j = await r.json(); setAuthenticated(Boolean(j.authenticated)); applyRole(j.user);
    if (!j.authenticated) { $('loginPassword').value = ''; showPage('overview'); }
  } catch { setAuthenticated(false); }
}
function setAuthenticated(ok) { $('loginPage').classList.toggle('hidden', ok); $('appShell').classList.toggle('hidden-app', !ok); }

async function logout() {
  const btn = $('signOutBtn'); btn.disabled = true; btn.textContent = 'Signing Out...';
  try {
    const r = await fetch('/api/logout', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}', credentials: 'same-origin', cache: 'no-store' });
    if (!r.ok) throw new Error('Logout request failed');
    setAuthenticated(false); window.location.replace('/?signedout=1');
  } catch (err) { console.error(err); setAuthenticated(false); $('loginMessage').textContent = 'Signed out locally. Refresh to confirm the session ended.'; }
  finally { btn.disabled = false; btn.textContent = 'Sign Out'; }
}

// ------------------------------------------------------------------ roles & permissions
/** Asks the server whether the signed-in user may do this. The server makes the decision. */
async function authorize(action, type, units = []) {
  try {
    const r = await fetch('/api/authorize', { method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin', cache: 'no-store', body: JSON.stringify({ action, type, units }) });
    const j = await r.json(); return { ok: r.ok && j.ok, message: j.message || 'Please sign in again.' };
  } catch { return { ok: false, message: 'Could not reach the server.' }; }
}
async function allowed(action) { const a = await authorize(action); if (!a.ok) alert(a.message); return a.ok; }

function applyRole(user) {
  ME = user || null;
  document.body.dataset.role = ME?.role || '';
  $('userChip').innerHTML = ME ? `${esc(ME.name)} · <b>${esc(ME.role)}</b>${ME.role === 'Contributor' ? ` · ${esc(ME.unit)}` : ''}` : '';
  $('roleNote').innerHTML = !ME ? '' : ME.role === 'Admin' ? ''
    : ME.role === 'Contributor' ? `You can upload records for ${esc(ME.unit)} only.` : '';
  renderHistory();
  if (document.querySelector('#usersPage.active-page, #uploadPage.active-page')) showPage(document.querySelector('.active-page').id.replace('Page', ''));
}

// ------------------------------------------------------------------ manage users (Admin)
let USER_META = { roles: [], units: [] };
async function api(path, body) {
  const r = await fetch(path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin', body: JSON.stringify(body) } : { credentials: 'same-origin', cache: 'no-store' });
  const j = await r.json().catch(() => ({})); return { ok: r.ok && j.ok !== false, ...j };
}
function usersMsg(ok, text) { const el = $('usersMessage'); el.className = `upload-result ${ok ? 'good' : 'bad'}`; el.textContent = text; el.hidden = false; }
const opts = (list, sel) => list.map(x => `<option${x === sel ? ' selected' : ''}>${esc(x)}</option>`).join('');
async function loadUsers() {
  const j = await api('/api/users');
  if (!j.ok) { usersMsg(false, j.message || 'Could not load users.'); return; }
  USER_META = { roles: j.roles, units: j.units };
  $('newRole').innerHTML = opts(j.roles, 'Viewer'); $('newUnit').innerHTML = opts(['All units', ...j.units], 'All units');
  const unitCell = u => `<select class="unit-select" data-field="unit" data-want="${esc(u.unit)}">${opts(['All units', ...j.units], u.unit)}</select>`;
  const pending = j.users.filter(u => u.status === 'Pending'), active = j.users.filter(u => u.status !== 'Pending');
  $('pendingCard').hidden = !pending.length;
  $('pendingBody').innerHTML = pending.map(u => `<tr data-email="${esc(u.email)}"><td><b>${esc(u.name)}</b><small>${esc(u.title)}</small></td><td>${esc(u.email)}</td><td>${unitCell(u)}</td>
    <td><select class="role-select" data-field="role">${opts(j.roles, 'Viewer')}</select></td>
    <td><div class="user-actions"><button type="button" class="gold-btn" data-act="update">Approve</button><button type="button" class="outline-btn" data-act="delete">Reject</button></div></td></tr>`).join('');
  $('usersBody').innerHTML = active.map(u => { const me = u.email === ME?.email;
    return `<tr data-email="${esc(u.email)}"><td><b>${esc(u.name)}</b>${me ? '<span class="badge-you">You</span>' : ''}<small>${esc(u.title)}</small></td><td>${esc(u.email)}</td>
    <td>${me ? esc(u.role) : `<select class="role-select" data-field="role">${opts(j.roles, u.role)}</select>`}</td>
    <td>${me ? esc(u.unit) : unitCell(u)}</td>
    <td>${me ? '' : '<div class="user-actions"><button type="button" class="gold-btn" data-act="update">Save</button><button type="button" class="outline-btn" data-act="delete">Delete</button></div>'}</td></tr>`; }).join('');
  document.querySelectorAll('#usersPage tr[data-email]').forEach(syncUnitSelect);
}
/** A Contributor needs one unit; Admin and Viewer see all units. */
function syncUnitSelect(row) {
  const role = row.querySelector('[data-field="role"]')?.value || $('newRole').value, unit = row.querySelector('[data-field="unit"]') || $('newUnit');
  if (!unit) return;
  if (role === 'Contributor') { if (unit.value === 'All units') unit.value = USER_META.units.includes(unit.dataset.want) ? unit.dataset.want : USER_META.units[0]; unit.querySelector('option').disabled = true; unit.disabled = false; }
  else { unit.querySelector('option').disabled = false; unit.value = 'All units'; unit.disabled = true; }
}
async function userAction(row, act) {
  const email = row.dataset.email;
  if (act === 'delete' && !window.confirm(`Remove ${email}? They will no longer be able to sign in.`)) return;
  const body = { email, role: row.querySelector('[data-field="role"]')?.value, unit: row.querySelector('[data-field="unit"]')?.value };
  const j = await api(`/api/users/${act}`, body);
  usersMsg(j.ok, j.message || 'Something went wrong.'); if (j.ok) loadUsers();
}
async function addUser(e) {
  e.preventDefault();
  const j = await api('/api/users/add', { name: $('newName').value, title: $('newTitle').value, email: $('newEmail').value, role: $('newRole').value, unit: $('newUnit').value });
  usersMsg(j.ok, j.message || 'Could not add user.');
  if (j.ok) { $('addUserForm').reset(); $('addUserForm').hidden = true; loadUsers(); }
}

function bindUserEvents() {
  $('reqUnit').innerHTML = UNITS.map(u => `<option>${esc(u.name)}</option>`).join('');
 

  $('addUserToggle').onclick = () => { $('addUserForm').hidden = !$('addUserForm').hidden; syncUnitSelect($('addUserForm')); };
  $('addUserCancel').onclick = () => { $('addUserForm').reset(); $('addUserForm').hidden = true; };
  $('addUserForm').onsubmit = addUser;
  $('usersPage').addEventListener('change', e => { if (e.target.matches('[data-field="role"], #newRole')) syncUnitSelect(e.target.closest('tr') || $('addUserForm')); });
  $('usersPage').addEventListener('click', e => { const b = e.target.closest('[data-act]'); if (b) userAction(b.closest('tr'), b.dataset.act); });
}
bindUserEvents();

// ------------------------------------------------------------------ search
const SEARCH_ITEMS = () => [
  ...[['Portfolio Overview', 'overview'], ME?.role !== 'Viewer' && ['Upload Data', 'upload'], ['Data History', 'history'], ['Reports', 'reports'], ME?.role === 'Admin' && ['Manage Users', 'users'], ['Help', 'help']].filter(Boolean).map(([label, value]) => ({ label, detail: 'Page', type: 'page', value })),
  ...UNITS.map(u => ({ label: u.name, detail: `Unit · ${u.area}`, type: 'unit', value: u.name })),
  ...TERMS.map(t => ({ label: t.name, detail: 'Semester', type: 'term', value: t.name })),
];
let activeSearchHits = [];
function runSearchResult(item) {
  if (!item) return;
  document.querySelector('.search-results')?.remove(); $('searchInput').value = '';
  if (item.type === 'page') showPage(item.value);
  else if (item.type === 'unit') selectUnit(item.value);
  else { showPage('overview'); setTerm(item.value); }
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
function renderSearch(q) {
  document.querySelector('.search-results')?.remove();
  const term = q.trim().toLowerCase(); if (!term) { activeSearchHits = []; return; }
  activeSearchHits = SEARCH_ITEMS().filter(x => `${x.label} ${x.detail}`.toLowerCase().includes(term)).slice(0, 7);
  const box = document.createElement('div'); box.className = 'search-results'; box.setAttribute('role', 'listbox');
  box.innerHTML = activeSearchHits.length ? activeSearchHits.map((x, i) => `<button type="button" class="search-result" data-search-index="${i}" role="option"><strong>${esc(x.label)}</strong><small>${esc(x.detail)} · click to open</small></button>`).join('')
    : '<div class="search-result search-empty">No matching page, unit, or semester.</div>';
  document.body.appendChild(box);
}


$('signOutBtn').addEventListener('click', e => { e.preventDefault(); logout(); });
$('searchInput').oninput = e => renderSearch(e.target.value);
$('searchInput').addEventListener('keydown', e => { if (e.key === 'Enter' && activeSearchHits.length) { e.preventDefault(); runSearchResult(activeSearchHits[0]); } if (e.key === 'Escape') document.querySelector('.search-results')?.remove(); });
document.addEventListener('click', e => {
  const hit = e.target.closest('[data-search-index]'); if (hit) { e.preventDefault(); runSearchResult(activeSearchHits[Number(hit.dataset.searchIndex)]); return; }
  if (!e.target.closest('.search') && !e.target.closest('.search-results')) document.querySelector('.search-results')?.remove();
});
checkSession();
