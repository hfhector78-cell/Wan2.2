'use strict';
const $ = id => document.getElementById(id);
const audio = $('audio');
const KEY = 'soundplayer';

// ---------- Gespeicherter Zustand ----------
// Liste: {id, name, tracks:[{id, title}]}; id 'local' = eigene Dateien, 'videos' = einzelne Videos
// Im Ordner heißen diese beiden 'local:<Ordner>' und 'videos:<Ordner>'. l.folder = Ordner-Id, S.folder = offener Ordner ('' = alle)
let S = { lists: [], folder: '', open: 'local', vol: 80, shuffle: false, repeat: false };
try { S = { ...S, ...JSON.parse(localStorage.getItem(KEY)) }; } catch {}
if (!S.lists.some(l => l.id === 'local')) S.lists.unshift({ id: 'local', name: 'Meine Dateien', tracks: [] });
S.folders ||= [['hiphop', '🎤', 'Hip-Hop'], ['xmas', '🎄', 'Weihnachten'], ['lofi', '🌙', 'Lofi & Chill'], ['reggae', '🌴', 'Reggae'],
  ['techno', '🎛️', 'Techno & House'], ['rock', '🎸', 'Rock'], ['pop', '⭐', 'Pop']].map(([id, icon, name]) => ({ id, icon, name }));
const isFiles = id => /^local(:|$)/.test(id || '');
const isVideos = id => /^videos(:|$)/.test(id || '');
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch {} };
const list = id => S.lists.find(l => l.id === id);

let now = null;       // {list, id} des laufenden Titels
let played = [];      // Verlauf für "Zurück"
let errors = 0;       // Fehler in Folge, damit eine kaputte Liste nicht endlos springt
let dragging = false;
const say = t => { $('msg').textContent = t; };

// ---------- Musikdateien (IndexedDB) ----------
const db = new Promise((ok, no) => {
  const r = indexedDB.open(KEY, 1);
  r.onupgradeneeded = () => r.result.createObjectStore('files');
  r.onsuccess = () => ok(r.result);
  r.onerror = () => no(r.error);
});
db.catch(() => {});
async function store(mode, fn) {
  const tx = (await db).transaction('files', mode);
  const req = fn(tx.objectStore('files'));
  return new Promise((ok, no) => {
    tx.oncomplete = () => ok(req.result);
    tx.onerror = tx.onabort = () => no(tx.error);
  });
}

// ---------- YouTube ----------
let ytPromise;
function youtube() {
  return ytPromise ||= new Promise((ok, no) => {
    if (location.protocol === 'file:') return no(new Error('Bitte über die Start-Datei öffnen, nicht per Doppelklick auf index.html. Sonst blockiert YouTube.'));
    const fail = () => no(new Error('YouTube ist nicht erreichbar. Internet oder Werbeblocker prüfen.'));
    const timer = setTimeout(fail, 15000);
    window.onYouTubeIframeAPIReady = () => {
      const p = new YT.Player('yt', {
        width: '100%', height: '100%',
        playerVars: { playsinline: 1, rel: 0, origin: location.origin },
        events: {
          onReady: () => { clearTimeout(timer); p.setVolume(S.vol); ok(p); },
          onStateChange: e => ytState(p, e.data),
          onError: e => ytError(e.data),
          onAutoplayBlocked: () => say('Zum Starten einmal ins Video tippen.'),
        },
      });
    };
    const s = document.createElement('script');
    s.src = 'https://www.youtube.com/iframe_api';
    s.onerror = fail;
    document.head.append(s);
  }).catch(e => { ytPromise = null; throw e; });
}
let yt = null;
let importing = false;

function ytState(p, state) {
  if (!now || isFiles(now.list)) return;
  if (state === 1) {
    errors = 0;
    const d = p.getVideoData();
    if (d?.title && d.video_id === now.id) setTitle(now.id, d.title);
  }
  if (state === 0) next(true);
  buttons();
}
function ytError(code) {
  if (!now || isFiles(now.list)) return;
  const why = code === 101 || code === 150 ? 'darf außerhalb von YouTube nicht laufen' : 'ist nicht abspielbar';
  skip(`„${titleOf(now)}“ ${why}, übersprungen.`);
}
// Eigener, frischer Player pro Einlesen: Ein benutzter liefert noch die Titel der vorigen Playlist.
function readPlaylist(id) {
  const box = document.createElement('div');
  box.style.cssText = 'position:fixed;left:-9999px;width:320px;height:200px';
  box.append(document.createElement('div'));
  document.body.append(box);
  let p, t;
  importing = true;
  return new Promise((ok, no) => {
    const bad = () => no(new Error('Playlist nicht lesbar. Sie muss auf YouTube „Öffentlich“ oder „Nicht gelistet“ sein, nicht „Privat“.'));
    t = setTimeout(bad, 15000);
    p = new YT.Player(box.firstChild, {
      playerVars: { origin: location.origin },
      events: {
        onReady: () => p.cuePlaylist({ list: id, listType: 'playlist' }),
        onStateChange: e => { const ids = p.getPlaylist(); if (e.data === 5 && ids?.length) ok(ids); },
        onError: bad,
      },
    });
  }).finally(() => { clearTimeout(t); importing = false; p?.destroy(); box.remove(); });
}

function parseLink(text) {
  text = text.trim();
  if (/^(PL|UU|OL|FL)[\w-]{10,}$/.test(text)) return { list: text };
  let u;
  try { u = new URL(/^https?:/.test(text) ? text : 'https://' + text); } catch { return null; }
  const host = u.hostname.replace(/^(www|m|music)\./, '');
  if (host !== 'youtube.com' && host !== 'youtu.be') return null;
  const l = u.searchParams.get('list');
  if (l && /^[\w-]+$/.test(l)) return { list: l };
  const v = host === 'youtu.be' ? u.pathname.slice(1) : u.searchParams.get('v') || u.pathname.match(/^\/(?:shorts|live|embed)\/([\w-]+)/)?.[1];
  return /^[\w-]{11}$/.test(v || '') ? { video: v } : null;
}

async function info(url) {
  const r = await fetch('https://www.youtube.com/oembed?format=json&url=' + encodeURIComponent(url));
  if (!r.ok) throw new Error(r.status);
  return (await r.json()).title;
}
function setTitle(id, title) {
  let changed = false;
  for (const l of S.lists) for (const t of l.tracks) if (t.id === id && t.title !== title) { t.title = title; changed = true; }
  if (changed) { save(); draw(); }
}
// Fehlende Titel nachladen; klappt das nicht, kommt der Name beim Abspielen.
async function fillTitles(l) {
  let misses = 0;
  const todo = l.tracks.filter(t => !t.title);
  const worker = async () => {
    for (let t; misses < 5 && (t = todo.shift());) {
      try { setTitle(t.id, await info('https://www.youtube.com/watch?v=' + t.id)); misses = 0; } catch { misses++; }
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
}

async function addPlaylist(id) {
  if (/^(LL|WL|LM)$/.test(id)) throw new Error('„Später ansehen“ und „Mag ich“ gibt YouTube nicht frei. Leg die Titel in eine eigene Playlist.');
  if (id.startsWith('RD')) throw new Error('Automatische YouTube-Mixe gehen nicht. Nimm eine eigene Playlist.');
  say('Playlist wird geladen …');
  yt = await youtube();
  const ids = await readPlaylist(id);
  let l = list(id);
  const known = new Map(S.lists.flatMap(x => x.tracks.map(t => [t.id, t.title])));
  const tracks = [...new Set(ids)].map(v => ({ id: v, title: known.get(v) || '' }));
  if (l) l.tracks = tracks;
  else S.lists.push(l = { id, name: 'YouTube-Playlist', tracks, folder: S.folder });
  if (S.folder && l.folder !== S.folder) S.folder = l.folder || '';
  S.open = id; save(); draw();
  say(`${tracks.length} Titel geladen.` + (ids.length >= 200 ? ' YouTube liefert höchstens 200 pro Playlist.' : ''));
  info('https://www.youtube.com/playlist?list=' + id).then(n => { if (n) { l.name = n; save(); draw(); } }).catch(() => {});
  fillTitles(l);
}
function addVideo(id) {
  const l = bucket('videos', S.folder);
  if (!l.tracks.some(t => t.id === id)) l.tracks.push({ id, title: '' });
  S.open = l.id; save(); draw(); say('Video hinzugefügt.');
  fillTitles(l);
}

// ---------- Abspielen ----------
const titleOf = n => list(n.list)?.tracks.find(t => t.id === n.id)?.title || 'YouTube-Titel';
let blobUrl = null;
let turn = 0; // verwirft Starts, die von einem neueren Klick überholt wurden

function stop() {
  turn++;
  audio.pause();
  if (yt && now && !isFiles(now.list)) yt.stopVideo();
  now = null; draw(); buttons();
}
async function start(listId, id, remember = true) {
  const my = ++turn;
  if (now && remember) played.push(now);
  audio.pause();
  const local = isFiles(listId);
  if (local && yt) yt.stopVideo();
  now = { list: listId, id };
  $('ytbox').hidden = local;
  $('cover').hidden = !local;
  $('ytbox').style.cssText = 'width:100%;height:100%';
  draw();
  try {
    if (local) {
      const file = await store('readonly', s => s.get(id));
      if (my !== turn) return;
      if (!file) throw new Error('Datei nicht mehr gespeichert.');
      if (blobUrl) URL.revokeObjectURL(blobUrl);
      audio.src = blobUrl = URL.createObjectURL(file);
      await audio.play();
    } else {
      const p = await youtube();
      if (my !== turn) return;
      yt = p;
      p.loadVideoById(id);
    }
  } catch (e) {
    if (my !== turn || e.name === 'AbortError') return;
    if (e.name === 'NotAllowedError') say('Zum Starten auf „Abspielen“ drücken.');
    else if (e.name !== 'NotSupportedError') say(e.message); // NotSupported meldet audio.onerror
  }
  buttons();
}
function next(auto) {
  if (!now) return;
  const t = list(now.list)?.tracks || [];
  const i = t.findIndex(x => x.id === now.id);
  let n;
  if (S.shuffle && t.length > 1) {
    const recent = new Set(played.slice(-Math.floor(t.length / 2)).map(p => p.id)).add(now.id);
    const pool = t.filter(x => !recent.has(x.id));
    n = pool[Math.floor(Math.random() * pool.length)];
  } else n = t[i + 1] || (S.repeat || !auto ? t[0] : null);
  if (n) start(now.list, n.id); else buttons();
}
function prev() {
  if (!now) return;
  if (time().cur > 4) return seekTo(0);
  while (played.length) {
    const p = played.pop();
    if (list(p.list)?.tracks.some(t => t.id === p.id)) return start(p.list, p.id, false);
  }
  seekTo(0);
}
function skip(text) {
  say(text);
  const n = list(now.list)?.tracks.length || 0;
  if (++errors >= Math.min(n, 10)) { errors = 0; say(text + ' Wiedergabe angehalten.'); return buttons(); }
  next(true);
}
const isLocal = () => isFiles(now?.list);
const playing = () => !!now && (isLocal() ? !audio.paused : [1, 3].includes(yt?.getPlayerState?.()));
const time = () => !now ? { cur: 0, dur: 0 } : isLocal()
  ? { cur: audio.currentTime, dur: audio.duration || 0 }
  : { cur: yt?.getCurrentTime?.() || 0, dur: yt?.getDuration?.() || 0 };
function seekTo(s) { if (isLocal()) audio.currentTime = s; else yt?.seekTo(s, true); }
function toggle() {
  if (!now) { const t = list(S.open)?.tracks[0]; return t ? start(S.open, t.id) : say('Füge zuerst Musik hinzu.'); }
  if (isLocal()) audio.paused ? audio.play().catch(() => {}) : audio.pause();
  else if (yt) playing() ? yt.pauseVideo() : yt.playVideo();
}

// ---------- Ordner ----------
const visible = () => S.folder ? S.lists.filter(l => l.folder === S.folder) : S.lists;
// Sammelliste für Dateien oder einzelne Videos, je Ordner eine eigene
function bucket(kind, folder) {
  const id = folder ? `${kind}:${folder}` : kind;
  let l = list(id);
  if (!l) S.lists.push(l = { id, name: kind === 'local' ? 'Meine Dateien' : 'Einzelne Videos', tracks: [], folder });
  return l;
}
function moveList(l, folder) {
  if ((l.folder || '') === folder) return l;
  const kind = isFiles(l.id) ? 'local' : isVideos(l.id) ? 'videos' : '';
  if (!kind) { l.folder = folder; return l; }
  const to = bucket(kind, folder);
  for (const t of l.tracks) if (!to.tracks.some(x => x.id === t.id)) to.tracks.push(t);
  l.tracks = [];
  for (const p of [now, ...played]) if (p?.list === l.id) p.list = to.id;
  if (l.id !== 'local') S.lists = S.lists.filter(x => x !== l);
  return to;
}
function openFolder(id) { S.folder = id; S.open = visible()[0]?.id; $('q').value = ''; save(); draw(); }
function drawFolders(l) {
  const count = ls => ls.reduce((n, x) => n + x.tracks.length, 0);
  const tile = (id, icon, name, n, i) => {
    const b = el('button', { className: 'folder', onclick: () => openFolder(id) });
    b.style.setProperty('--h', i * 47 % 360);
    b.setAttribute('aria-pressed', S.folder === id);
    b.append(el('span', { className: 'ico', textContent: icon }), el('b', { textContent: name }), el('small', { textContent: n === 1 ? '1 Titel' : n + ' Titel' }));
    return b;
  };
  const add = el('button', { className: 'folder new', onclick: newFolder });
  add.append(el('span', { className: 'ico', textContent: '+' }), el('b', { textContent: 'Neuer Ordner' }));
  $('folders').replaceChildren(tile('', '🎧', 'Alle', count(S.lists), 7),
    ...S.folders.map((f, i) => tile(f.id, f.icon, f.name, count(S.lists.filter(x => x.folder === f.id)), i)), add);
  $('ftools').hidden = !S.folder;
  $('move').replaceChildren(el('option', { value: '', textContent: 'Kein Ordner' }), ...S.folders.map(f => el('option', { value: f.id, textContent: f.name })));
  $('move').value = l?.folder || '';
}
function newFolder() {
  const name = prompt('Wie soll der Ordner heißen?')?.trim().slice(0, 30);
  if (!name) return;
  const id = 'f' + Date.now();
  S.folders.push({ id, icon: '🎵', name });
  openFolder(id);
}
$('move').onchange = e => {
  const l = list(S.open);
  if (!l) return;
  const to = moveList(l, e.target.value);
  if (S.folder) S.folder = to.folder || '';
  S.open = to.id; save(); draw();
  say(to.folder ? `Liegt jetzt in „${S.folders.find(f => f.id === to.folder).name}“.` : 'Aus dem Ordner genommen.');
};
$('frename').onclick = () => {
  const f = S.folders.find(x => x.id === S.folder);
  const name = prompt('Neuer Name für den Ordner:', f.name)?.trim().slice(0, 30);
  if (name) { f.name = name; save(); draw(); }
};
$('fdel').onclick = () => {
  if (!confirm('Ordner löschen? Die Musik darin bleibt unter „Alle“.')) return;
  for (const l of visible()) moveList(l, '');
  S.folders = S.folders.filter(f => f.id !== S.folder);
  openFolder('');
};

// ---------- Anzeige ----------
const fmt = s => { s = Math.floor(s || 0); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(s % 60).padStart(2, '0'); };
const el = (tag, props) => Object.assign(document.createElement(tag), props);
function draw() {
  const shown = visible();
  const l = shown.find(x => x.id === S.open) || shown[0];
  if (l) S.open = l.id; else S.open = null;
  drawFolders(l);
  $('lists').replaceChildren(...shown.map(x => {
    const b = el('button', { textContent: `${!S.folder && x.folder ? (S.folders.find(f => f.id === x.folder)?.icon || '') + ' ' : ''}${x.name} (${x.tracks.length})`, onclick: () => { S.open = x.id; $('q').value = ''; save(); draw(); } });
    b.setAttribute('aria-pressed', x === l);
    return b;
  }));
  const q = $('q').value.toLowerCase();
  $('tracks').replaceChildren(...(l?.tracks || []).flatMap((t, i) => {
    const name = t.title || `Titel ${i + 1}`;
    if (!name.toLowerCase().includes(q)) return [];
    const li = el('li', { className: now?.list === l.id && now.id === t.id ? 'now' : '' });
    const x = el('button', { className: 'x', textContent: '×', title: 'Aus der Liste nehmen', onclick: () => removeTrack(l, t) });
    x.setAttribute('aria-label', name + ' aus der Liste nehmen');
    li.append(el('button', { className: 't', textContent: name, title: name, onclick: () => { errors = 0; start(l.id, t.id); } }), x);
    return [li];
  }));
  if (!l?.tracks.length) $('tracks').append(el('li', { textContent: S.folder ? 'Noch leer. Neue Musik landet in diesem Ordner.' : 'Noch leer. Füge Musik hinzu.' }));
  $('tools').hidden = !l;
  if (l) $('del').hidden = isFiles(l.id);
  if (l) $('reload').hidden = isFiles(l.id) || isVideos(l.id);
  const name = now ? titleOf(now) : 'Nichts läuft';
  $('title').textContent = name;
  $('cover').textContent = now ? name : 'Noch nichts ausgewählt';
  document.title = now ? name + ' · Soundplayer' : 'Soundplayer';
  if ('mediaSession' in navigator) navigator.mediaSession.metadata = now ? new MediaMetadata({ title: name }) : null;
}
function buttons() {
  $('play').textContent = playing() ? 'Pause' : 'Abspielen';
  $('shuf').setAttribute('aria-pressed', S.shuffle);
  $('rep').setAttribute('aria-pressed', S.repeat);
}
function removeTrack(l, t) {
  if (now?.list === l.id && now.id === t.id) stop();
  l.tracks = l.tracks.filter(x => x !== t);
  if (isFiles(l.id) && !S.lists.some(x => isFiles(x.id) && x.tracks.some(y => y.id === t.id))) store('readwrite', s => s.delete(t.id)).catch(() => {});
  save(); draw();
}
setInterval(() => {
  const { cur, dur } = time();
  if (!dragging) { $('cur').textContent = fmt(cur); $('seek').value = dur ? cur / dur * 1000 : 0; }
  $('dur').textContent = fmt(dur);
  buttons();
}, 500);

// ---------- Bedienung ----------
$('add').onsubmit = async e => {
  e.preventDefault();
  if (importing) return;
  const link = parseLink($('url').value);
  if (!link) return say('Das ist kein YouTube-Link.');
  try {
    if (link.list) await addPlaylist(link.list); else addVideo(link.video);
    $('url').value = '';
  } catch (err) { say(err.message); }
};
$('pick').onclick = () => $('files').click();
async function addFiles(files) {
  let n = 0;
  const l = bucket('local', S.folder);
  for (const f of files) {
    if (!f.type.startsWith('audio/') && !/\.(mp3|m4a|flac|ogg|opus|wav|aac)$/i.test(f.name)) continue;
    const id = `${f.name}|${f.size}`;
    if (l.tracks.some(t => t.id === id)) continue;
    try { await store('readwrite', s => s.put(f, id)); }
    catch { say('Speicher im Browser ist voll oder gesperrt.'); break; }
    l.tracks.push({ id, title: f.name.replace(/\.[^.]+$/, '') });
    n++;
  }
  if (n) { S.open = l.id; save(); say(`${n} Datei(en) hinzugefügt.`); navigator.storage?.persist?.(); }
  draw();
}
$('files').onchange = async e => { await addFiles([...e.target.files]); e.target.value = ''; };
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => { e.preventDefault(); addFiles([...e.dataTransfer.files]); });
$('reload').onclick = () => { if (!importing) addPlaylist(S.open).catch(e => say(e.message)); };
$('del').onclick = () => {
  if (!confirm('Diese Liste aus dem Player entfernen? Auf YouTube bleibt sie.')) return;
  if (now?.list === S.open) stop();
  S.lists = S.lists.filter(l => l.id !== S.open);
  S.open = visible()[0]?.id; save(); draw();
};
$('q').oninput = draw;
$('play').onclick = toggle;
$('next').onclick = () => next(false);
$('prev').onclick = prev;
$('shuf').onclick = () => { S.shuffle = !S.shuffle; save(); buttons(); };
$('rep').onclick = () => { S.repeat = !S.repeat; save(); buttons(); };
$('seek').oninput = e => { dragging = true; $('cur').textContent = fmt(e.target.value / 1000 * time().dur); };
$('seek').onchange = e => { dragging = false; seekTo(e.target.value / 1000 * time().dur); };
$('vol').oninput = e => { S.vol = +e.target.value; audio.volume = S.vol / 100; yt?.setVolume(S.vol); save(); };
audio.onended = () => { if (isLocal()) next(true); };
audio.onplaying = () => { errors = 0; };
audio.onplay = audio.onpause = buttons;
audio.onerror = () => { if (isLocal()) skip(`„${titleOf(now)}“ ist nicht abspielbar, übersprungen.`); };
addEventListener('keydown', e => {
  if (e.code === 'Space' && !e.target.closest('input,button')) { e.preventDefault(); toggle(); }
});
if ('mediaSession' in navigator) {
  const m = navigator.mediaSession;
  m.setActionHandler('play', toggle);
  m.setActionHandler('pause', toggle);
  m.setActionHandler('nexttrack', () => next(false));
  m.setActionHandler('previoustrack', prev);
}
$('vol').value = S.vol;
// Vorab laden, damit am Handy schon der erste Fingertipp die Wiedergabe starten darf.
if (S.lists.some(l => !isFiles(l.id) && l.tracks.length)) youtube().then(p => { yt = p; }).catch(() => {});
audio.volume = S.vol / 100;
draw(); buttons();
