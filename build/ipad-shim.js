// Karaoke Coach for iPad: stands in for the PC app's local server (/api/...) inside the browser.
// The page code is the desktop app's, unchanged where possible. Everything here runs on the iPad.
(() => {
  const KEY = 'kp-ipad';
  const S = (() => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } })();
  S.vault = S.vault || 'ObsidiVault'; S.list = S.list || []; S.ranking = S.ranking || []; S.practice = S.practice || {}; S.notes = S.notes || {};
  const saveS = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch { alert('This iPad is out of space for Karaoke Coach data.'); } };
  const SONGS_DIR = 'Karaoke Top-Level/Songs/';
  const SYNC_DIR = 'Karaoke Top-Level/Karaoke Coach data/';
  const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { 'Content-Type': 'application/json' } });
  const fail = (msg, status = 500) => new Response(msg, { status, headers: { 'Content-Type': 'text/plain' } });
  const realFetch = window.fetch.bind(window);

  // ---------- helpers ----------
  const normName = s => String(s || '').toLowerCase().replace(/karaoke/g, '').replace(/[^a-z0-9]/g, '');
  function rankOf(names) {
    for (let i = 0; i < S.ranking.length; i++) { const r = normName(S.ranking[i]); if (names.some(n => n && normName(n) === r)) return i + 1; }
    return 0;
  }
  const embedMemo = {};
  async function testEmbed(id) {
    if (embedMemo[id]) return embedMemo[id];
    try {
      const r = await realFetch('https://www.youtube.com/oembed?format=json&url=' + encodeURIComponent('https://www.youtube.com/watch?v=' + id));
      embedMemo[id] = r.ok ? 'yes' : (r.status === 401 || r.status === 403) ? 'no' : 'unknown';
    } catch { embedMemo[id] = 'unknown'; }
    return embedMemo[id];
  }
  const decode = t => { const x = document.createElement('textarea'); x.innerHTML = t; return x.value; };
  async function ytSearch(q, embeddableOnly, max) {
    if (!S.ytKey) throw new Error('Not in your vault. Paste a YouTube link in the search box instead.');
    const u = 'https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=' + (max || 15) +
      (embeddableOnly ? '&videoEmbeddable=true' : '') + '&q=' + encodeURIComponent(q) + '&key=' + encodeURIComponent(S.ytKey);
    const r = await realFetch(u); const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error('YouTube search did not work. ' + ((j.error && j.error.message) || 'Check your YouTube key.'));
    return (j.items || []).filter(i => i.id && i.id.videoId).map(i => ({ id: i.id.videoId, title: decode(i.snippet.title), channel: decode(i.snippet.channelTitle), length: '' }));
  }
  const titleWords = t => String(t || '').toLowerCase().replace(/\(.*?\)|\[.*?\]/g, ' ').replace(/[^a-z0-9' ]/g, ' ').split(/\s+/).filter(w => w && !['the', 'a', 'an', 'and', 'of'].includes(w));
  // Same rules as the PC app: same song, karaoke words for karaoke, plays outside YouTube, your ranking first.
  async function alternatives(title, artist, role, exclude) {
    if (!S.ytKey) return [];   // finding other versions needs a YouTube key; without one, show none
    const words = titleWords(title);
    const q = (role === 'k' ? `${artist} ${title} karaoke` : `${artist} ${title} official audio`).trim();
    const found = await ytSearch(q, true, 25);
    const seen = { [exclude]: 1 }, cands = [];
    for (const r of found) {
      if (seen[r.id]) continue; seen[r.id] = 1;
      const low = r.title.toLowerCase(), miss = words.filter(w => !low.includes(w)).length;
      if (words.length && miss > Math.floor(words.length / 4)) continue;
      if (role === 'k' && !/karaoke|instrumental|backing|sing ?along|lyrics/.test(low)) continue;
      cands.push(r);
    }
    const ok = await Promise.all(cands.map(c => testEmbed(c.id)));
    return cands.filter((c, i) => ok[i] === 'yes')
      .map((c, i) => Object.assign(c, { order: i, rank: role === 'k' ? rankOf([c.channel]) : 0 }))
      .sort((a, b) => (a.rank || 1e5) - (b.rank || 1e5) || a.order - b.order).slice(0, 10);
  }

  // ---------- notes into the vault, through the Obsidian app ----------
  function notePath(path) { return SONGS_DIR + String(path).replace(/\\/g, '/').replace(/\.md$/i, ''); }
  function hasPractice(path) { if (S.practice[path] != null) return S.practice[path]; const v = S.list.find(x => x.path === path); return !!(v && v.practice); }
  function obsidianAppend(path, line) {
    const content = (hasPractice(path) ? '\n' : '\n\n## Practice notes\n') + '- ' + line;
    const u = 'obsidian://new?vault=' + encodeURIComponent(S.vault) + '&file=' + encodeURIComponent(notePath(path)) +
      '&append=true&silent=true&content=' + encodeURIComponent(content);
    S.practice[path] = true; (S.notes[path] = S.notes[path] || []).push(line); saveS();
    location.href = u;   // must run in the same tap, before any wait
  }

  function practiceSig(d) {
    const songs = (d && d.songs) || {};
    return JSON.stringify([Object.keys(songs).sort().map(k => [k, (songs[k].runs || []).map(r => r.id), (songs[k].spots || []).map(x => [x.id, x.reps, x.status, x.a, x.b])]),
      (d.setlists || []).map(x => [x.id, x.mod]), Object.keys(d.gone || {}).length]);
  }
  // ---------- word-check records (song analyses): IndexedDB, too big for localStorage ----------
  let anDb = null;
  const anOpen = () => anDb || (anDb = new Promise((ok, no) => {
    const r = indexedDB.open('kc-analysis', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('rec', { keyPath: 'k' });
    r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error);
  }));
  const anTx = async (mode, fn) => { const db = await anOpen(); return new Promise((ok, no) => { const t = db.transaction('rec', mode); const st = t.objectStore('rec'); const out = fn(st); t.oncomplete = () => ok(out && out.result !== undefined ? out.result : out); t.onerror = () => no(t.error); }); };
  const anGet = k => anTx('readonly', st => st.get(k));
  const anAll = () => anTx('readonly', st => st.getAll());
  async function anSave(rec, fromHere) {
    if (!rec || !rec.k || !/^[A-Za-z0-9_-]{6,20}$/.test(rec.k)) return false;
    const old = await anGet(rec.k);
    // Rank first, dates only on a tie: 0 = bad (under 30% of words heard) or redo, 1 = good without isolation, 2 = good with isolation.
    // Exception: the same record flagged redo (same made.at) still saves; that is how "A word's timing is wrong" works.
    const bad = r => { const m = r.made || {}, n = m.total || (r.words || []).length; return !n || (m.matched != null && m.matched / n < 0.3); };
    const rank = r => (r.redo || bad(r)) ? 0 : ((r.made && r.made.iso === false) ? 1 : 2);
    const at = r => (r.made && r.made.at) || 0;
    if (old) {
      const or = rank(old), nr = rank(rec);
      const flag = rec.redo && at(rec) === at(old);
      if (!flag && nr < or) return false;
      if (!flag && nr === or && at(old) > at(rec)) return false;
    }
    await anTx('readwrite', st => st.put(rec));
    if (fromHere) {   // made or changed on this iPad: goes to the PC with the next Send to PC
      let out = {}; try { out = JSON.parse(localStorage.getItem('kp-anout') || '{}'); } catch {}
      out[rec.k] = rec; try { localStorage.setItem('kp-anout', JSON.stringify(out)); } catch {}
      S.syncDirty = true; saveS(); window.dispatchEvent(new Event('kp-sync-dirty'));
    }
    return true;
  }

  // ---------- the stand-in server ----------
  window.fetch = function (input, init) {
    const url = typeof input === 'string' ? input : input.url;
    if (!url.startsWith('/api/')) return realFetch(input, init);
    const u = new URL(url, location.href), p = u.pathname, method = (init && init.method) || 'GET';
    let body = {}; try { body = init && init.body ? JSON.parse(init.body) : {}; } catch {}
    // Work that must happen inside the tap (opening Obsidian or another tab) is done before any wait.
    if (p === '/api/note/append') { try { obsidianAppend(body.path, String(body.line)); return Promise.resolve(json({ ok: true })); } catch (e) { return Promise.resolve(fail(e.message)); } }
    if (p === '/api/search' && body.where === 'kn') {
      window.open('https://karaokenerds.com/Search?query=' + encodeURIComponent(body.q || '').replace(/%20/g, '+'), '_blank', 'noopener');
      return Promise.resolve(json([]));
    }
    return (async () => {
      try {
        if (p === '/api/data') {
          if (method === 'POST') return json({ ok: true });     // the page already keeps its data on this iPad
          return json(JSON.parse(localStorage.getItem('kp-data') || '{}'));
        }
        if (p === '/api/sync' && method === 'POST') {
          // Kept here; the "Sync to vault" tap sends it to the vault as iPad.md.
          try { localStorage.setItem('kp-out', typeof body === 'string' ? body : JSON.stringify(body)); } catch {}
          // Only real practice counts: kept runs, spots, and setlists. Opening a song does not.
          const sig = practiceSig(body);
          if (S.mergeQuiet) { S.mergeQuiet = false; if (!S.syncDirty) S.sentSig = sig; saveS(); }
          if (sig !== S.sentSig) { S.syncDirty = true; saveS(); window.dispatchEvent(new Event('kp-sync-dirty')); }
          return json({ ok: true });
        }
        if (p === '/api/sync') {
          let other = null; try { other = JSON.parse(localStorage.getItem('kp-pc') || 'null'); } catch {}
          return json({ other, updated: S.pcDate || '' });
        }
        if (p === '/api/analysis/index') { const all = await anAll(); const o = {}; all.forEach(a => { o[a.k] = a.redo ? 0 : ((a.made && a.made.at) || 1); }); return json(o); }
        if (p === '/api/analysis' && method === 'POST') return json({ ok: true, saved: await anSave(body, true) });
        if (p === '/api/analysis') return json((await anGet(u.searchParams.get('k') || '')) || null);
        if (p === '/api/songs') return json(S.list);
        if (p === '/api/ranking') return json(S.ranking);
        if (p === '/api/embedstatus') return json({ running: false });
        if (p === '/api/status') return json({ ok: true });
        if (p === '/api/embeddable') return json({ embed: await testEmbed(String(body.id)) });
        if (p === '/api/lrc') {
          let q = 'https://lrclib.net/api/search?track_name=' + encodeURIComponent(body.track || '');
          if (body.artist) q += '&artist_name=' + encodeURIComponent(body.artist);
          const r = await realFetch(q); return r.ok ? json(await r.json()) : fail('LRCLIB did not answer.');
        }
        if (p === '/api/search') {
          const list = await ytSearch(body.q, false, 15);
          const e = await Promise.all(list.map(x => testEmbed(x.id)));
          return json(list.map((x, i) => Object.assign(x, { embed: e[i] })));
        }
        if (p === '/api/alternatives') return json(await alternatives(body.title || '', body.artist || '', body.role, body.exclude || ''));
        if (p === '/api/note') {
          // The iPad cannot open vault files itself. Shows the notes sent from this iPad.
          const lines = (S.notes[body.path] || []).map(l => '- ' + l).join('\n');
          return json({ text: lines ? '## Practice notes\n' + lines + '\n' : '' });
        }
        return fail('Not available on iPad.', 404);
      } catch (e) { return fail(e.message || 'Something went wrong.'); }
    })();
  };

  // ---------- iPad-only parts of the page ----------
  window.kpIpad = {
    S, saveS,
    // Voice note, step 1: the share sheet saves the sound file. Step 2: a tap adds it to the song note.
    saveVoice(blob, path, prefix, done) {
      const ext = /ogg/.test(blob.type) ? 'ogg' : /mp4|aac|m4a/.test(blob.type) ? 'm4a' : 'webm';
      const d = new Date(), z = n => String(n).padStart(2, '0');
      const base = String(path).replace(/\\/g, '/').split('/').pop().replace(/\.md$/i, '');
      const safe = base.replace(/[^A-Za-z0-9 \-]/g, '').trim();
      const name = `Practice ${safe} ${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())} ${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}.${ext}`;
      const file = new File([blob], name, { type: blob.type || 'audio/mp4' });
      const step2 = () => {
        const dlg = document.getElementById('voiceDlg');
        dlg.classList.add('open');
        document.getElementById('voiceAdd').onclick = () => { dlg.classList.remove('open'); obsidianAppend(path, prefix + '![[' + name + ']]'); done(); };
        document.getElementById('voiceCancel').onclick = () => dlg.classList.remove('open');
      };
      if (navigator.canShare && navigator.canShare({ files: [file] })) {
        navigator.share({ files: [file] }).then(step2).catch(err => {
          if (err && err.name === 'NotAllowedError') alert('Tap "Save voice note" to save it. iPad needs a tap for this.');
          else if (!err || err.name !== 'AbortError') alert('Could not open the save screen.');
        });
      } else {
        const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = name; a.click(); step2();
      }
    },
    // PC.md from the vault: the PC's practice data. Kept apart; the page merges it in.
    isPcData(text) {
      const m = text.match(/```json\s*\r?\n([\s\S]*?)\r?\n```/); if (!m) return false;
      try { const d = JSON.parse(m[1]); return !!d && !Array.isArray(d) && typeof d.songs === 'object'; } catch { return false; }
    },
    loadPcData(text) {
      const m = text.match(/```json\s*\r?\n([\s\S]*?)\r?\n```/); const d = JSON.parse(m ? m[1] : text);
      if (!d || typeof d.songs !== 'object' || Array.isArray(d.songs)) throw new Error('not practice data');
      localStorage.setItem('kp-pc', JSON.stringify(d));
      S.pcDate = (text.match(/^updated:\s*(.+)$/m) || [])[1] || ''; saveS();
      return Object.keys(d.songs).length;
    },
    // Writes this iPad's practice data to the vault as iPad.md, through the Obsidian app. Must run inside a tap.
    saveToVault(data) {
      const d = Object.assign({}, data); delete d.inbox;
      try { const out = JSON.parse(localStorage.getItem('kp-anout') || '{}'); if (Object.keys(out).length) d.analyses = out; } catch {}
      const z = n => String(n).padStart(2, '0'), n = new Date();
      const stamp = n.getFullYear() + '-' + z(n.getMonth() + 1) + '-' + z(n.getDate()) + ' ' + z(n.getHours()) + ':' + z(n.getMinutes());
      const md = '---\nupdated: ' + stamp + '\n---\nKaraoke Coach data from the iPad. Written by the app. Do not edit.\n\n```json\n' + JSON.stringify(d) + '\n```\n';
      S.vaultSaved = stamp; S.sentSig = practiceSig(d); saveS(); localStorage.removeItem('kp-anout');
      location.href = 'obsidian://new?vault=' + encodeURIComponent(S.vault) + '&file=' + encodeURIComponent(SYNC_DIR + 'iPad') +
        '&overwrite=true&silent=true&content=' + encodeURIComponent(md);
    },
    // Reads "Karaoke Coach for iPad" (songs + ranking + practice data), or the older single files.
    async loadAny(text) {
      const blocks = [...text.matchAll(/```json\s*\r?\n([\s\S]*?)\r?\n```/g)].map(x => { try { return JSON.parse(x[1]); } catch { return undefined; } });
      const songs = blocks.find(b => Array.isArray(b) && b.length && typeof b[0] === 'object');
      const rank = blocks.find(b => Array.isArray(b) && (!b.length || typeof b[0] === 'string'));
      const pc = blocks.find(b => b && !Array.isArray(b) && typeof b.songs === 'object');
      const an = blocks.find(b => b && !Array.isArray(b) && !b.songs && Object.values(b).some(r => r && r.k && Array.isArray(r.words)));
      const date = (text.match(/^updated:\s*(.+)$/m) || [])[1] || '';
      const out = { songs: 0, pc: 0 };
      if (songs) { S.list = songs; if (rank) S.ranking = rank; S.listDate = date.replace('T', ' ').slice(0, 16) || new Date().toISOString().slice(0, 10); S.noLink = false; out.songs = songs.length; }
      if (pc) { localStorage.setItem('kp-pc', JSON.stringify(pc)); S.pcDate = date; S.mergeQuiet = true; out.pc = Object.keys(pc.songs).length; }
      if (an) { let n = 0; for (const r of Object.values(an)) if (await anSave(r, false)) n++; out.an = n; out.anAll = Object.keys(an).length; }
      if (!songs && !pc && !an) throw new Error('not a Karaoke Coach file');
      saveS(); return out;
    },
    loadListFile(text) {
      const blocks = [...text.matchAll(/```json\s*\n([\s\S]*?)\n```/g)].map(x => JSON.parse(x[1]));
      const first = blocks.length ? blocks[0] : JSON.parse(text);
      const list = Array.isArray(first) ? first : first.songs;
      if (!Array.isArray(list) || !list.length) throw new Error('not a song list');
      const rank = !Array.isArray(first) && first.ranking ? first.ranking : blocks.slice(1).find(x => Array.isArray(x) && (!x.length || typeof x[0] === 'string'));
      S.list = list; if (rank) S.ranking = rank;
      S.listDate = (text.match(/^updated:\s*(.+)$/m) || [])[1] || new Date().toISOString().slice(0, 10);
      saveS();
      return list.length;
    }
  };
})();
