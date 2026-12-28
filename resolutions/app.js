'use strict';
const R = window.RESOLUTIONS;
const KEY = 'resolved.v1';
const THEMES = {glory:'God’s glory', time:'Time and eternity', exam:'Self-examination', soul:'The soul', word:'Scripture and prayer', speech:'Speech', temper:'Temper', love:'Love to others', body:'Food and drink'};
const MARKS = {kept:'Kept', partly:'Partly', not:'Not kept'};
// Questions come from the resolutions named beside them.
const NIGHT = {
  neglect:['Where was I negligent?', 'Resolution 37'],
  sin:['What sin did I commit?', 'Resolution 37'],
  deny:['Where did I deny myself?', 'Resolution 37'],
  eat:['Did I eat and drink in the best way I could?', 'Resolution 40'],
  better:['Where could I have done better?', 'Resolution 41'],
};
const REVIEW = {
  grow:['Have I gone further with God than before?', 'Resolution 30'],
  neglect:['Where was I negligent, and what sin did I commit?', 'Resolution 37'],
  better:['Where could I have done better?', 'Resolution 41'],
  temper:['Did I keep a kind, patient and peaceable temper?', 'Resolution 47'],
  next:['What will I give myself to next?', 'Resolution 2'],
};
const $ = s => document.querySelector(s);
const main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

/* ---------- Dates (local, and the day turns over at 4 am so late nights still count) ---------- */
const pad = n => String(n).padStart(2, '0');
const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parse = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d, 12); };
const addDays = (s, n) => { const d = parse(s); d.setDate(d.getDate() + n); return iso(d); };
const today = () => { const d = new Date(); d.setHours(d.getHours() - 4); return iso(d); };
const isDay = s => /^\d{4}-\d\d-\d\d$/.test(s) && iso(parse(s)) === s;
const say = (s, o = {weekday:'long', day:'numeric', month:'long'}) => parse(s).toLocaleDateString(undefined, o);
const weekOf = s => addDays(s, -((parse(s).getDay() + 6) % 7)); // Monday, so a week ends on the Lord's day
const periodKey = (p, s) => p === 'week' ? 'w:' + weekOf(s) : p === 'month' ? 'm:' + s.slice(0, 7) : 'y:' + s.slice(0, 4);

/* ---------- Storage ---------- */
const blank = () => ({v:1, name:'', begun:'', first:1, am:'06:30', pm:'21:30', days:{}, pins:[], own:[], reviews:{}, readings:{}});
const str = (v, n = 20000) => typeof v === 'string' ? v.slice(0, n) : '';
const isN = n => Number.isInteger(n) && n >= 1 && n <= 70;
const time = (v, d) => /^([01]\d|2[0-3]):[0-5]\d$/.test(v) ? v : d;
const pick = (o, keys) => Object.fromEntries(Object.keys(keys).filter(k => o && str(o[k])).map(k => [k, str(o[k])]));
function clean(x) { // rebuild stored or imported data field by field, so a damaged file cannot break the app
  const s = blank();
  if (!x || typeof x !== 'object' || x.v !== 1) return null;
  s.name = str(x.name, 60); s.begun = isDay(str(x.begun)) ? x.begun : '';
  s.first = isN(x.first) ? x.first : 1; s.am = time(x.am, s.am); s.pm = time(x.pm, s.pm);
  s.own = (Array.isArray(x.own) ? x.own : []).filter(o => o && /^o\w+$/.test(o.id) && str(o.text)).map(o => ({id:o.id, text:str(o.text, 2000)}));
  const known = id => isN(id) || s.own.some(o => o.id === id);
  s.pins = [...new Set(Array.isArray(x.pins) ? x.pins : [])].filter(known);
  for (const [d, v] of Object.entries(x.days || {})) {
    if (!isDay(d) || !v || !isN(v.r)) continue;
    const e = s.days[d] = {r:v.r, plan:str(v.plan), note:str(v.note), q:pick(v.q, NIGHT), pins:(Array.isArray(v.pins) ? v.pins : []).filter(known)};
    if (MARKS[v.mark]) e.mark = v.mark;
    if (isN(v.then)) e.then = v.then;
  }
  for (const [k, v] of Object.entries(x.reviews || {})) if (/^[wmy]:[\d-]+$/.test(k)) s.reviews[k] = pick(v, REVIEW);
  for (const [k, v] of Object.entries(x.readings || {})) if (isDay(k) && isDay(str(v))) s.readings[k] = v;
  return s;
}
function load() { try { return clean(JSON.parse(localStorage.getItem(KEY))) || blank(); } catch { return blank(); } }
let S = load();
let timer;
function tell(msg) { $('#status').textContent = msg; clearTimeout(timer); timer = setTimeout(() => $('#status').textContent = '', 3500); }
function save(msg) {
  try { localStorage.setItem(KEY, JSON.stringify(S)); if (msg) tell(msg); return true; }
  catch { tell('Not saved. This browser is blocking storage or is full. Copy your words somewhere safe.'); return false; }
}

/* ---------- Which resolution belongs to which day ---------- */
const after = n => n % 70 + 1;
function assigned(date) {
  if (S.days[date]) return S.days[date].r;
  const prev = Object.keys(S.days).filter(d => d < date).sort().pop();
  if (!prev) return S.first;
  const p = S.days[prev];
  return p.mark ? (p.then || after(p.r)) : p.r; // an unfinished resolution waits for you
}
const view = date => S.days[date] || {r:assigned(date), plan:'', note:'', q:{}, pins:[]};
const edit = date => S.days[date] ||= view(date);
const pinInfo = id => isN(id) ? {title:R[id - 1].title, href:'#all/' + id} : {title:S.own.find(o => o.id === id)?.text, href:'#all/own'};
const toId = v => /^\d+$/.test(v) ? Number(v) : v;
const lastMark = n => { const d = Object.keys(S.days).sort().reverse().find(d => S.days[d].r === n && S.days[d].mark); return d && S.days[d].mark; };

/* ---------- Screens ---------- */
const area = (scope, k, [label, hint], v) => `<div><label for="${scope}-${k}">${label} <span class="hint">${hint}</span></label><textarea id="${scope}-${k}" data-${scope}="${k}">${esc(v)}</textarea></div>`;

function welcome() {
  return `<div class="day-view"><section class="coat"><div class="coat-in">
    <div class="slip"><h1>Jonathan Edwards, aged nineteen</h1><blockquote>Being sensible that I am unable to do anything without God’s help, I do humbly entreat him by his grace to enable me to keep these Resolutions, so far as they are agreeable to his will, for Christ’s sake.</blockquote></div>
    </div></section>
    <form class="wrap" id="begin">
      <div class="stack"><h2>Work through his seventy resolutions, one each day</h2>
      <p>In the morning you read one and decide how to keep it. At night you examine the day with the questions he asked himself. What you write stays on this device.</p></div>
      <div><label for="name">Your name <span class="hint">Optional, used only to greet you</span></label><input type="text" id="name" maxlength="60" autocomplete="given-name"></div>
      <div><label for="first">Begin with</label><select id="first">${R.map(r => `<option value="${r.n}">${r.n}. ${r.title}</option>`).join('')}</select></div>
      <div><button class="main-btn">Begin today</button></div>
    </form></div>`;
}

function dayScreen(date) {
  const now = today(), d = view(date), r = R[d.r - 1], isToday = date === now;
  const hour = new Date().getHours(), yesterday = addDays(now, -1);
  const last = Object.keys(S.days).filter(x => x < now).sort().pop();
  let note = '';
  if (isToday && !d.mark && last && last < addDays(now, -2))
    note = `<div class="note"><p><strong>You have been away since ${say(last, {day:'numeric', month:'long'})}.</strong> Edwards planned for this in Resolution 3: repent of what you can remember, and begin again.</p></div>`;
  else if (isToday && !d.mark && S.begun <= yesterday && !S.days[yesterday]?.mark)
    note = `<div class="note"><p>Yesterday was not examined.</p><a class="btn" href="#day/${yesterday}">Finish yesterday</a></div>`;
  else if (isToday && parse(now).getDay() === 0 && !S.readings[weekOf(now)])
    note = `<div class="note"><p>Edwards told himself to read over all the resolutions once a week.</p><a class="btn" href="#read">Read all seventy</a></div>`;
  const greet = isToday ? `${hour < 4 || hour >= 17 ? 'Good evening' : hour < 12 ? 'Good morning' : 'Good afternoon'}${S.name ? ', ' + esc(S.name) : ''}` : 'Looking back';
  const pins = S.pins.filter(id => id !== d.r);
  return `<div class="day-view"><section class="coat" aria-label="Resolution for the day"><div class="coat-in">
      <div><p>${greet}</p><p><strong>${say(date)}</strong></p></div>
      <article class="slip"><h1>${r.n}. ${r.title}</h1><blockquote class="${r.text.length > 260 ? 'long' : ''}">${esc(r.text)}</blockquote>${r.date ? `<p class="when">${esc(r.date)}</p>` : ''}</article>
      <div class="row"><button data-pin="${r.n}">${S.pins.includes(r.n) ? 'Unpin' : 'Pin to keep every day'}</button></div>
      ${pins.length ? `<div class="stack"><p>Also pinned</p><ul class="scraps">${pins.map(id => { const p = pinInfo(id); return `<li><a class="own-text" href="${p.href}">${esc(p.title)}</a></li>`; }).join('')}</ul></div>` : ''}
    </div></section>
    <div class="wrap">${note}
      <section class="stack"><h2>In plain words</h2><p>${r.plain}</p></section>
      <section class="stack"><h2>To practise</h2><p>${r.practice}</p><p class="soft">Read with ${r.ref}</p></section>
      <div><label for="day-plan">How will I keep this today?</label><textarea id="day-plan" data-day="plan">${esc(d.plan)}</textarea></div>
      <section class="part" id="evening"><div class="stack"><h2>At night, examine the day</h2><p class="soft">Write as much or as little as is true. It saves as you type.</p></div>
        <fieldset><legend>Did I keep Resolution ${r.n}?</legend><div class="choice">${Object.entries(MARKS).map(([k, l]) => `<label><input type="radio" name="mark" value="${k}" ${d.mark === k ? 'checked' : ''}><span>${l}</span></label>`).join('')}</div></fieldset>
        ${pins.length ? `<fieldset><legend>Pinned resolutions I kept</legend>${pins.map(id => `<label class="check"><input type="checkbox" data-kept="${id}" ${d.pins.includes(id) ? 'checked' : ''}><span class="own-text">${esc(pinInfo(id).title)}</span></label>`).join('')}</fieldset>` : ''}
        ${Object.entries(NIGHT).map(([k, q]) => area('night', k, q, d.q[k])).join('')}
        <div><label for="day-note">Thanks, confession or prayer</label><textarea id="day-note" data-day="note">${esc(d.note)}</textarea></div>
        <div id="next">${nextChoice(date)}</div>
      </section></div></div>`;
}
function nextChoice(date) {
  const d = view(date);
  if (!d.mark) return '';
  const go = d.then && d.then !== d.r ? d.then : after(d.r), stay = d.then === d.r;
  return `<fieldset><legend>Next day</legend><div class="choice">
    <label><input type="radio" name="then" value="${go}" ${stay ? '' : 'checked'}><span>Go on to ${go}. ${R[go - 1].title}</span></label>
    <label><input type="radio" name="then" value="${d.r}" ${stay ? 'checked' : ''}><span>Stay with ${d.r}</span></label></div></fieldset>`;
}

let theme = '';
function allScreen(open) {
  const t = today(), cur = view(t);
  const pinBtn = id => `<button data-pin="${id}">${S.pins.includes(id) ? 'Unpin' : 'Pin to keep every day'}</button>`;
  return `<div class="wrap"><div class="stack"><h1>All seventy resolutions</h1><p>Pin the few you want in front of you every day.</p><div class="row"><a class="btn" href="#read">Read them straight through</a></div></div>
    <div><label for="theme">Show</label><select id="theme"><option value="">All subjects</option>${Object.entries(THEMES).map(([k, v]) => `<option value="${k}" ${theme === k ? 'selected' : ''}>${v}</option>`).join('')}</select></div>
    <ul class="list">${R.filter(r => !theme || r.theme === theme).map(r => `<li><details id="r${r.n}" ${open === String(r.n) ? 'open' : ''}><summary><span class="no">${r.n}</span><span>${r.title}</span><span class="state">${S.pins.includes(r.n) ? 'Pinned' : r.n === cur.r ? 'Today' : ''}</span></summary>
      <div class="inside"><blockquote>${esc(r.text)}</blockquote>${r.date ? `<p class="soft">${esc(r.date)}</p>` : ''}<p>${r.plain}</p><p><strong>To practise:</strong> ${r.practice}</p><p class="soft">Read with ${r.ref}</p>
      <div class="row">${r.n === cur.r && !cur.mark ? '' : `<button data-use="${r.n}">${cur.mark ? 'Work on this next' : 'Work on this today'}</button>`}${pinBtn(r.n)}</div></div></details></li>`).join('')}</ul>
    <section class="part" id="own"><div class="stack"><h2>My own resolutions</h2><p>Edwards wrote his for his own life. Add any that belong to yours, and they will be pinned to each day.</p></div>
      ${S.own.length ? `<ul class="list">${S.own.map(o => `<li class="stack" style="padding:.875rem 0"><p class="own-text">${esc(o.text)}</p><div class="row">${pinBtn(o.id)}<button data-remove="${o.id}">Delete</button></div></li>`).join('')}</ul>` : ''}
      <form id="own-form" class="stack"><div><label for="own-text">New resolution</label><textarea id="own-text" required maxlength="2000" placeholder="Resolved, to…"></textarea></div><div><button class="main-btn">Add resolution</button></div></form></section></div>`;
}

function readScreen() {
  const w = S.readings[weekOf(today())];
  return `<div class="wrap"><div class="stack"><h1>The weekly reading</h1><p class="soft">“Remember to read over these Resolutions once a week.”</p></div>
    <div class="reading">${R.map(r => `<p>${r.n}. ${esc(r.text)}</p>`).join('')}</div>
    <div class="row">${w ? `<p>Read this week, on ${say(w)}.</p>` : '<button class="main-btn" id="read-done">Mark as read this week</button>'}</div></div>`;
}

let period = 'week';
function recordScreen() {
  const dates = Object.keys(S.days).filter(d => S.days[d].mark || S.days[d].plan || S.days[d].note || Object.keys(S.days[d].q).length).sort().reverse();
  const k = periodKey(period, today()), rev = S.reviews[k] || {};
  const past = Object.keys(S.reviews).filter(x => x !== k && Object.keys(S.reviews[x]).length).sort((a, b) => b.slice(2).localeCompare(a.slice(2)));
  const title = x => x[0] === 'w' ? 'Week of ' + say(x.slice(2), {day:'numeric', month:'long', year:'numeric'}) : x[0] === 'm' ? say(x.slice(2) + '-01', {month:'long', year:'numeric'}) : x.slice(2);
  const pairs = (o, q) => Object.entries(q).filter(([i]) => o[i]).map(([i, [l]]) => `<div><dt>${l}</dt><dd>${esc(o[i])}</dd></div>`).join('');
  return `<div class="wrap"><section class="stack"><h1>My record</h1><p>Each square shows how it went the last time you worked on that resolution.</p>
      <ol class="grid">${R.map(r => { const m = lastMark(r.n); return `<li><a class="${m || ''}" href="#all/${r.n}" aria-label="${r.n}. ${r.title}${m ? ', ' + MARKS[m].toLowerCase() : ', not yet worked on'}">${r.n}</a></li>`; }).join('')}</ol>
      <ul class="key"><li><i class="kept"></i>Kept</li><li><i class="partly"></i>Partly</li><li><i class="not"></i>Not kept</li><li><i></i>Not yet</li></ul></section>
    <section class="part"><div class="stack"><h2>Review the ${period}</h2><p class="soft">${title(k)}</p></div>
      <fieldset><legend>Look back over</legend><div class="choice">${['week', 'month', 'year'].map(p => `<label><input type="radio" name="period" value="${p}" ${p === period ? 'checked' : ''}><span>This ${p}</span></label>`).join('')}</div></fieldset>
      ${Object.entries(REVIEW).map(([i, q]) => area('review', i, q, rev[i])).join('')}</section>
    <section class="part"><h2>Past days</h2>${dates.length ? `<ul class="list">${dates.map(d => { const e = S.days[d]; return `<li><details class="day"><summary><span>${say(d, {weekday:'short', day:'numeric', month:'short', year:'numeric'})}<br><span class="soft">${e.r}. ${R[e.r - 1].title}</span></span><span class="state">${MARKS[e.mark] || ''}</span></summary>
      <div class="inside"><dl>${e.plan ? `<div><dt>How I meant to keep it</dt><dd>${esc(e.plan)}</dd></div>` : ''}${pairs(e.q, NIGHT)}${e.note ? `<div><dt>Thanks, confession or prayer</dt><dd>${esc(e.note)}</dd></div>` : ''}</dl><div><a class="btn" href="#day/${d}">Open this day</a></div></div></details></li>`; }).join('')}</ul>` : '<p>Nothing yet. Tonight’s examination will be the first entry.</p>'}</section>
    ${past.length ? `<section class="part"><h2>Past reviews</h2><ul class="list">${past.map(x => `<li><details class="day"><summary><span>${title(x)}</span></summary><div class="inside"><dl>${pairs(S.reviews[x], REVIEW)}</dl></div></details></li>`).join('')}</ul></section>` : ''}</div>`;
}

function settingsScreen() {
  return `<div class="wrap"><h1>Settings</h1>
    <div><label for="set-name">Your name</label><input type="text" id="set-name" data-set="name" maxlength="60" value="${esc(S.name)}"></div>
    <section class="part"><div class="stack"><h2>Daily reminders</h2><p>Download a calendar file and open it to add two repeating reminders to your phone or computer calendar.</p></div>
      <div class="pair"><div><label for="am">Morning reading</label><input type="time" id="am" data-set="am" value="${S.am}"></div><div><label for="pm">Evening examination</label><input type="time" id="pm" data-set="pm" value="${S.pm}"></div></div>
      <div><button id="ics">Download reminders</button></div></section>
    <section class="part"><div class="stack"><h2>Your writing</h2><p>Everything you write is kept in this browser only. It is never sent anywhere, so it will not appear on your other devices, and clearing browser data erases it. Save a backup now and then.</p><p>On a phone, add this page to your home screen so that the browser keeps your record and the app opens offline.</p></div>
      <div class="row"><button class="main-btn" id="export">Save a backup</button><button id="import">Restore a backup</button><input type="file" id="file" accept="application/json,.json" hidden></div>
      <div><button id="erase">Erase everything</button></div></section>
    <section class="part"><h2>About the text</h2><p>The resolutions are in Edwards’s own words, written in 1722 and 1723, from your copy of <cite>92 Sermons of Jonathan Edwards</cite> (Monergism Books). One line of Resolution 67, misprinted there, follows the usual text. The titles, plain-words summaries, daily practices and Bible references were written for this app and are not his.</p></section></div>`;
}

/* ---------- Routing ---------- */
let shown;
function render(keep) {
  const [page, arg] = (location.hash.slice(1) || 'today').split('/');
  shown = today();
  const y = scrollY;
  let html, tab = page;
  if (!S.begun) { html = welcome(); tab = 'today'; }
  else if (page === 'all') html = allScreen(arg);
  else if (page === 'read') { html = readScreen(); tab = 'all'; }
  else if (page === 'record') html = recordScreen();
  else if (page === 'settings') html = settingsScreen();
  else if (page === 'day' && isDay(arg || '') && arg <= shown) { html = dayScreen(arg); tab = arg === shown ? 'today' : 'record'; }
  else { html = dayScreen(shown); tab = 'today'; }
  main.innerHTML = html;
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + tab ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  if (keep) scrollTo(0, y);
  else { const el = page === 'all' && arg && (arg === 'own' ? $('#own') : isN(Number(arg)) && document.getElementById('r' + arg)); el ? el.scrollIntoView() : scrollTo(0, 0); }
}
const dateShown = () => { const [p, a] = location.hash.slice(1).split('/'); return p === 'day' && isDay(a || '') && a <= shown ? a : shown; };
addEventListener('hashchange', () => { if (theme && /^#all\/\d/.test(location.hash)) theme = ''; render(); main.focus({preventScroll:true}); });
const refresh = () => { if (document.visibilityState === 'visible' && today() !== shown) render(); };
document.addEventListener('visibilitychange', refresh);
setInterval(refresh, 60000);
addEventListener('storage', e => { if (e.key === KEY || e.key === null) { S = load(); render(true); } });

/* ---------- Input ---------- */
main.addEventListener('input', e => {
  const t = e.target, d = t.dataset;
  if (d.day) edit(dateShown())[d.day] = t.value;
  else if (d.night) edit(dateShown()).q[d.night] = t.value;
  else if (d.review) (S.reviews[periodKey(period, shown)] ||= {})[d.review] = t.value;
  else if (d.set) { if (d.set !== 'name' && !t.value) return; S[d.set] = t.value; }
  else return;
  save();
});
main.addEventListener('change', e => {
  const t = e.target;
  if (t.name === 'mark') { const date = dateShown(); edit(date).mark = t.value; save('Recorded: ' + MARKS[t.value].toLowerCase()); $('#next').innerHTML = nextChoice(date); }
  else if (t.name === 'then') { edit(dateShown()).then = Number(t.value); save(); }
  else if (t.dataset.kept) { const day = edit(dateShown()), id = toId(t.dataset.kept); day.pins = day.pins.filter(x => x !== id); if (t.checked) day.pins.push(id); save(); }
  else if (t.name === 'period') { period = t.value; render(true); $(`[name=period][value=${period}]`).focus(); }
  else if (t.id === 'theme') { theme = t.value; if (location.hash !== '#all') history.replaceState(null, '', '#all'); render(true); $('#theme').focus(); }
  else if (t.id === 'file') restore(t);
});
main.addEventListener('submit', e => {
  e.preventDefault();
  if (e.target.id === 'begin') {
    S.name = $('#name').value.trim(); S.first = Number($('#first').value); S.begun = today();
    if (!save()) { S.begun = ''; return; }
    navigator.storage?.persist?.(); location.hash = '#today'; render(); $('.slip')?.classList.add('drop');
  } else if (e.target.id === 'own-form') {
    const text = $('#own-text').value.trim(); if (!text) return;
    const id = 'o' + Date.now().toString(36); S.own.push({id, text}); S.pins.push(id);
    save('Resolution added and pinned'); render(true); $('#own-text').focus();
  }
});
main.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  const d = b.dataset;
  if (d.pin) {
    const id = toId(d.pin), on = !S.pins.includes(id);
    S.pins = on ? [...S.pins, id] : S.pins.filter(x => x !== id);
    save(on ? 'Pinned' : 'Unpinned');
    if ($('.day-view')) render(true);
    else { b.textContent = on ? 'Unpin' : 'Pin to keep every day'; const st = b.closest('details')?.querySelector('.state'); if (st) st.textContent = on ? 'Pinned' : id === view(shown).r ? 'Today' : ''; }
    $(`[data-pin="${id}"]`)?.focus({preventScroll:true});
  } else if (d.use) {
    const n = Number(d.use), day = edit(today());
    if (day.mark) { day.then = n; save(`Resolution ${n} is next`); } else { day.r = n; save(); location.hash = '#today'; }
  } else if (d.remove) {
    if (!confirm('Delete this resolution? It cannot be undone.')) return;
    S.own = S.own.filter(o => o.id !== d.remove); S.pins = S.pins.filter(x => x !== d.remove);
    for (const x of Object.values(S.days)) x.pins = x.pins.filter(i => i !== d.remove);
    save('Resolution deleted'); render(true);
  } else if (b.id === 'read-done') { S.readings[weekOf(today())] = today(); save('Marked as read'); render(true); }
  else if (b.id === 'ics') download('resolved-reminders.ics', calendar(), 'text/calendar');
  else if (b.id === 'export') download(`resolved-backup-${iso(new Date())}.json`, JSON.stringify(S, null, 1), 'application/json');
  else if (b.id === 'import') $('#file').click();
  else if (b.id === 'erase' && confirm('Erase your whole record from this device? It cannot be undone. Save a backup first if you may want it.')) { S = blank(); save('Erased'); location.hash = '#today'; render(); }
});

/* ---------- Files ---------- */
function download(name, text, type) {
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], {type}));
  a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
}
async function restore(input) {
  let data = null;
  try { data = clean(JSON.parse(await input.files[0].text())); } catch {}
  input.value = '';
  if (!data) return tell('That file is not a Resolved backup. Choose the .json file you saved from this page.');
  if (!confirm(`Replace what is on this device with the backup (${Object.keys(data.days).length} days)?`)) return;
  S = data; if (save('Backup restored')) render();
}
function calendar() {
  const day = iso(new Date()).replace(/-/g, ''), stamp = new Date().toISOString().replace(/[-:]|\.\d+/g, '');
  const ev = (id, t, title) => ['BEGIN:VEVENT', `UID:resolved-${id}@resolutions`, `DTSTAMP:${stamp}`, `DTSTART:${day}T${t.replace(':', '')}00`, 'DURATION:PT10M', 'RRULE:FREQ=DAILY', `SUMMARY:${title}`, `URL:${location.origin}/`, 'BEGIN:VALARM', 'ACTION:DISPLAY', `DESCRIPTION:${title}`, 'TRIGGER:PT0M', 'END:VALARM', 'END:VEVENT'];
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Resolved//EN', ...ev('morning', S.am, 'Read today’s resolution'), ...ev('evening', S.pm, 'Examine the day'), 'END:VCALENDAR', ''].join('\r\n');
}

render();
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('/sw.js').catch(() => {});
