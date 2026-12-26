"""Builds the iPad app from the desktop app.

Usage: python3 build_ipad.py <desktop index.html> <output index.html>

The iPad app is the desktop page plus ipad-shim.js (stands in for the PC server)
and a few text and layout changes. Re-run after the desktop app changes.
Each change must match exactly once, so a desktop change that breaks one stops the build.
"""
import pathlib
import os, sys

HERE = pathlib.Path(__file__).parent
src_path, out_path = sys.argv[1], sys.argv[2]
s = pathlib.Path(src_path).read_text(encoding='utf-8')
shim = (HERE / 'ipad-shim.js').read_text(encoding='utf-8')


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        if os.environ.get('KP_ALL'): print(f'MISS {n}/{count}: {old[:160]!r}'); return
        sys.exit(f'Build stopped: expected {count} match(es), found {n}, for:\n{old[:120]}')
    s = s.replace(old, new)


# ---- head: iPad home-screen app, and the stand-in server before the page code ----
rep('<meta name="viewport" content="width=device-width, initial-scale=1">',
    '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    '<meta name="apple-mobile-web-app-capable" content="yes">\n'
    '<meta name="apple-mobile-web-app-title" content="Karaoke Coach">\n'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">\n'
    '<meta name="theme-color" content="#16121c">\n'
    '<link rel="manifest" href="manifest.webmanifest">\n'
    '<link rel="apple-touch-icon" href="icon-180.png">')
rep('<script>\n{\nconst $ = id', '<script>\n' + shim + '\n</script>\n<script>\n{\nconst $ = id')

# ---- styles for iPad: touch, safe areas, setup area, voice-note dialog ----
rep('html{scroll-behavior:smooth}',
    'html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}\n'
    '*{-webkit-tap-highlight-color:transparent}\nbutton{touch-action:manipulation}\n'
    'body{padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}\n'
    'input,select,textarea{font-size:calc(20px*var(--fs))}\n'
    '#ipadTop .banner{margin:14px 24px 0;padding:16px 20px;border:2px solid var(--warn);border-radius:14px;background:var(--panel);font-size:calc(22px*var(--fs))}\n'
    '#ipadTop .banner p{margin:0 0 10px}#ipadTop .guide ol{margin:8px 0 0;padding-left:28px}#ipadTop .guide li{margin:0 0 18px;line-height:1.6}\n'
    '#ipadTop .guide li.done{opacity:.75}#ipadTop input{max-width:360px;display:inline-block}\n'
    'body:not(.home) #ipadTop .guide{display:none}\n'
    '#qsRow{flex-wrap:wrap;row-gap:6px}#qs{flex:1 1 220px;min-width:0}#qsRow a{flex-shrink:0}\n'
    '@media(max-width:1500px){header{grid-template-columns:auto minmax(0,1fr)}#hdrRight{grid-column:1/-1;justify-content:flex-start}}\n'
    '#ipad section{padding:0;border:0;background:none;margin:0}#ipad .grid{display:grid;grid-template-columns:minmax(0,1fr);gap:22px}\n'
    '#ipad .grid>div{border-top:1px solid var(--line);padding-top:16px}#ipad input{width:100%;box-sizing:border-box}\n'
    '#ipadTop .slim{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;padding:12px 18px}#ipadTop .slim p{margin:0}\n'
    '#installTip{border:2px dashed var(--warn);border-radius:12px;padding:10px 14px;margin-bottom:12px}\n'
    '#voiceDlg{position:fixed;inset:0;background:#000c;display:none;z-index:25;padding:30px}\n'
    '#voiceDlg.open{display:flex;align-items:center;justify-content:center}\n'
    '#voiceBox{background:var(--panel);border-radius:18px;max-width:640px;padding:24px;font-size:calc(22px*var(--fs))}\n'
    '@media(max-width:700px){.ctl #popWarn,.ctl #srcBadge,.ctl #pitchPill{grid-column:1/-1;justify-self:start}#ipadTop .banner{margin:10px 12px 0}}')

# ---- header: Setup instead of the Streamer.bot light ----
rep('<span id="sbState" class="pill" title="Streamer.bot link">Streamer.bot: not connected</span>',
    '<span id="sbState" style="display:none"></span>')
rep('<label class="toggle"><span><span>Stream tools</span>', '<label class="toggle" style="display:none"><span><span>Stream tools</span>')
# ---- PC-only parts of Home and the song tabs ----
rep('<button role="tab" data-tab="stream">', '<button role="tab" data-tab="stream" style="display:none">')
rep('<button id="hStop">Stop Karaoke Coach</button>', '<button id="hStop" style="display:none">Stop Karaoke Coach</button>')
rep("toast('Karaoke Coach stopped. Double-click Start Karaoke Coach to restart.')", "toast('Could not save on this iPad. Close and reopen the app.')")

# ---- Chat notes are a PC stream feature ----
rep('    <section>\n      <h2>Chat notes', '    <section style="display:none">\n      <h2>Chat notes')

rep("syncInfo = j.other ? 'iPad data from ' + (j.updated || 'the vault') : 'No iPad data in the vault yet';",
    "syncInfo = j.other ? 'PC data from ' + (j.updated || 'the vault') : 'No PC data loaded yet';")
rep("toast('Merged practice from your iPad.')", "toast('Merged practice from your PC.')")

# ---- automatic YouTube search only with a key; a pasted link is opened, not searched ----
rep("  if (q.length >= 3 && !vaultHits(q).length) ytAuto = setTimeout(",
    "  if (window.kpIpad.S.ytKey && !ytId(q) && q.length >= 3 && !vaultHits(q).length) ytAuto = setTimeout(")

# ---- PC-only stream overlay and overnight batch ----
rep('<button id="batchBtn">', '<button id="batchBtn" style="display:none">')
rep('<div class="checks" id="ovChecks" style="margin:10px 0 0">', '<div class="checks" id="ovChecks" style="display:none">')

# ---- top of page: first-run guide and banners ----
rep('</header>', '</header>\n<div id="ipadTop"></div>')

# ---- iPad setup area and voice-note dialog, above Advanced search ----
rep('  <div id="setupState" style="display:none"></div>', '''  <div id="setupState" style="display:none"></div>
<div id="ipad">
  <section>
    <h2>This iPad</h2>
    <div id="installTip" style="display:none"><strong>Tip:</strong> tap Share, then <strong>Add to Home Screen</strong>. It then opens like an app.</div>
    <div class="grid">
      <div>
        <strong>Songs and progress from the PC</strong>
        <p class="hint" id="listInfo"></p>
        <button id="listBtn" class="big">Update from PC</button>
        <input type="file" id="listFile" multiple style="display:none">
        <p class="hint">In your vault, open <strong>Karaoke Top-Level</strong>. Pick <strong>Karaoke Coach for iPad</strong>. Do this after you add songs or practice on the PC.</p>
        <p class="hint">Word checks made on the PC: open <strong>Karaoke Coach data</strong> and pick every file that starts with <strong>analysis</strong>.</p>
      </div>
      <div>
        <strong>Send this iPad's practice to the PC</strong>
        <p class="hint" id="pcSyncState"></p>
        <button id="vaultBtn" class="big">Send to PC</button>
        <p class="hint">Saves it in your vault. Obsidian opens for a moment, then come back here.</p>
      </div>
      <div>
        <strong>YouTube key (optional)</strong>
        <p class="hint">Only needed to search YouTube for songs not in your vault. Vault songs and pasted links work without it.</p>
        <div id="keySet" style="display:none"><p><span class="pill ok">YouTube key saved ✓</span></p><div class="row"><button id="keyReplace">Replace</button><button id="keyRemove">Remove</button></div></div>
        <div id="keyAsk"><input id="ytKey" type="password" placeholder="Paste your key here" autocomplete="off" autocapitalize="off" spellcheck="false"><div class="row" style="margin-top:8px"><button id="keySave">Save key</button></div></div>
        <p class="hint">Kept only on this iPad. It is never shown again.</p>
      </div>
      <div>
        <label class="hint">Vault name in Obsidian<input id="vaultName" autocapitalize="off"></label>
        <p class="hint">Notes open Obsidian for a moment to add them to the song note.</p>
      </div>
    </div>
  </section>
</div>''')
rep('<div id="advanced">', '''<div id="voiceDlg" role="dialog" aria-modal="true" aria-label="Add voice note">
  <div id="voiceBox">
    <p><strong>Step 2.</strong> Did you save the sound file in your vault's <strong>Attachments</strong> › <strong>Karaoke Coach</strong> folder?</p>
    <p class="hint">Obsidian opens for a moment and adds the note. Then come back here.</p>
    <div class="row"><button id="voiceAdd" class="big">Add to song note</button><button id="voiceCancel">Not now</button></div>
  </div>
</div>

<div id="advanced">''')

# ---- texts that talk about the PC pop-up helper ----
rep("toast(blockedErr ? 'The ' + which + ' video blocks playing outside YouTube. Install the Karaoke Coach Helper to play it in a pop-up.' : 'The ' + which + ' video could not load. Try another link.');",
    "if (blockedErr) { popNeed[role] = true; showPopWarn(); return; }\n  toast('The ' + which + ' video could not load. Try another link.');")
rep("' embedding' + (extOk ? '. Playing in the pop-up.' : '. Install the helper to play here.');",
    "' embedding. Pick a playable version.';")
rep('<button id="popSetup">Set up helper</button>', '<button id="popSetup">Use a playable version</button>')
rep("$('popSetup').onclick = () => toast('Open “Helper setup” in the Karaoke Coach folder. It takes about a minute in Chrome. Or pick a playable version below.');",
    "$('popSetup').onclick = () => { const a = $('altBox'); a.open = true; a.scrollIntoView({ behavior: 'smooth', block: 'center' }); };")
rep(" · opens in pop-up", " · blocked here", count=2)
rep("'Opens in pop-up'", "'Blocked here'")
rep('> Opens in pop-up</label>', '> Blocked here</label>')
rep("toast('Voice commands need Chrome.');", "toast('Voice commands are not available in this browser.');")
rep("toast('Microphone blocked. Allow it in Chrome to use voice commands.');", "toast('Microphone blocked. Allow it in Settings, then Safari, to use voice commands.');")
rep("toast('Microphone not available. Allow it in the browser and try again.');", "toast('Microphone not available. Allow it in Settings, then Safari, and try again.');")
rep("$('lyrics').textContent = noteLyrics || 'No lyrics in the song note.';",
    "$('lyrics').textContent = noteLyrics || 'Timed lyrics show here once line timing is on. Your vault lyrics show on the PC.';")
rep('Lyrics from your song note show here.', 'Timed lyrics show here once line timing is on.')
rep("toast('Note saved to your vault.'); loadNote();", "toast('Sent to Obsidian.'); loadNote();")

# ---- voice notes: save through the share sheet, then link from Obsidian ----
rep("""  const b64 = await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(fr.result.split(',')[1]); fr.readAsDataURL(recBlob); });
  const ext = /ogg/.test(recBlob.type) ? 'ogg' : /mp4/.test(recBlob.type) ? 'm4a' : 'webm';
  try {
    const r = await fetch('/api/note/audio', { method: 'POST', body: JSON.stringify({ path: song.path, audio: b64, ext, prefix: recPrefix }) });
    if (!r.ok) throw new Error(await r.text());
    recBlob = null; $('recPreview').style.display = 'none'; toast('Voice note saved to your vault.'); loadNote();
  } catch (e) { toast('Voice note not saved. ' + (e.message || '')); }""",
    """  heard('Step 1: choose Save to Files. Open your vault, then Attachments, then Karaoke Coach. Tap Save.');
  window.kpIpad.saveVoice(recBlob, song.path, recPrefix, () => { recBlob = null; $('recPreview').style.display = 'none'; loadNote(); });""")
rep("heard('Voice note ready. Say \"save note\" or press Save voice note in Notes.');",
    "heard('Voice note ready. Tap Save voice note in Notes.');")
rep("""    const r = await fetch('/api/note/append', { method: 'POST', body: JSON.stringify({ path: song.path, line: notePrefix() + t }) });""",
    """    const r = await fetch('/api/note/append', { method: 'POST', body: JSON.stringify({ path: song.path, line: notePrefix() + t }) });""")

# ---- search box on iPad: stay inside the app ----
rep("""  if (v.length) { renderQS(); return; }
  await runSearch('yt');""",
    """  if (v.length) { renderQS(); return; }
  if (window.kpIpad.S.ytKey) await runSearch('yt'); else renderQS();""")
rep("""'<div class="qsBtns hint">No vault match.</div>'""",
    """(vaultSongs.length ? '<div class="qsBtns hint">No match in your song list.</div>' : '<div class="qsBtns hint">Your song list is not loaded yet. Tap Update from PC in Settings.</div>')""")
rep("""  else h += '<div class="qsHead">YouTube</div><div class="qsBtns"><button data-run="yt">Search YouTube</button></div>';""",
    """  else if (window.kpIpad.S.ytKey) h += '<div class="qsHead">YouTube</div><div class="qsBtns"><button data-run="yt">Search YouTube here</button></div>';
  else h += '<div class="qsHead">Not in your vault?</div><div class="qsBtns"><input id="qsPaste" placeholder="Paste a YouTube link" autocomplete="off" autocapitalize="off" spellcheck="false"><button data-paste="1" class="go">Open it</button></div><div class="qsBtns hint">Optional: a YouTube key in Settings lets you search YouTube here.</div>';""")
rep("'obsidian://open?vault=ObsidiVault&file='", "'obsidian://open?vault=' + encodeURIComponent(window.kpIpad.S.vault) + '&file='")

# ---- run history: Twitch posting is PC only ----
rep('<label><input type="checkbox" id="histTw"> Post new bests to Twitch chat</label>', '<label style="display:none"><input type="checkbox" id="histTw"> Post new bests to Twitch chat</label>')

# ---- no Streamer.bot or OBS link on iPad ----
rep("if (!rec.k) { toast('This note has no karaoke video link yet.'); return; }",
    "if (!rec.k) { window.kpIpad.S.noLink = true; window.kpIpad.saveS(); window.kpIpad.topView(); toast('This song has no karaoke link in your song list. Tap Update from PC at the top.'); return; }")

# ---- iPad extras: setup area, install tip, "tap the video once" hint ----
rep("""  const s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; document.body.appendChild(s);
})();""", """  const s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; document.body.appendChild(s);
})();
{
  const K = window.kpIpad, S = K.S;
  const info = () => { $('listInfo').textContent = S.list.length ? S.list.length + ' songs, from ' + S.listDate + '.' : 'No song list yet.'; };
  info();
  $('listBtn').onclick = () => $('listFile').click();
  $('listFile').onchange = async () => {
    const fs = [...$('listFile').files]; $('listFile').value = ''; if (!fs.length) return;
    const said = []; let ok = false;
    for (const f of fs) {
      try {
        const r = await K.loadAny(await f.text()); ok = true;
        if (r.songs) said.push(r.songs + ' songs loaded.');
        if (r.pc) said.push('Practice for ' + r.pc + ' songs merged.');
        if (r.anAll !== undefined) said.push('Word checks: ' + r.an + ' new or updated.');
      } catch { said.push('"' + f.name.replace(/\\.md$/i, '') + '" is not a Karaoke Coach file. Pick "Karaoke Coach for iPad".'); }
    }
    toast(said.join(' ')); if (ok) setTimeout(() => location.reload(), 1400);
  };
  const syncView = () => {
    $('pcSyncState').textContent = (S.pcDate ? 'PC progress from ' + S.pcDate.replace('T', ' ').slice(0, 16) + '. ' : 'No PC progress loaded yet. ') +
      (S.vaultSaved ? 'Last saved to vault ' + S.vaultSaved + '.' : 'Not saved to vault yet.') + (S.syncDirty ? ' New practice to save.' : '');
    $('vaultBtn').classList.toggle('go', !!S.syncDirty);
  };
  const sendToPc = () => { S.syncDirty = false; S.sendLater = 0; K.saveToVault(JSON.parse(syncPayload())); syncView(); topView(); };
  window.addEventListener('kp-sync-dirty', () => { S.sendLater = 0; syncView(); topView(); });
  $('vaultBtn').onclick = sendToPc;
  // ---- the top of the page: first-run guide, old song list, unsent practice ----
  const listAge = () => { const d = new Date(String(S.listDate || '').replace(' ', 'T')); return isNaN(d) ? 0 : (Date.now() - d) / 864e5; };
  const nice = d => { const x = new Date(String(d).replace(' ', 'T')); return isNaN(x) ? d : x.toLocaleDateString(undefined, { month: 'long', day: 'numeric' }); };
  function topView() {
    const box = $('ipadTop');
    if (!S.list.length) {
      const one = !!S.list.length, two = !!S.vaultOk, three = S.ytKey ? 'key' : S.keySkipped ? 'skip' : '';
      const v = 'guide' + one + two + three;
      if (box.dataset.v === v) return;   // keep what is being typed
      box.dataset.v = v;
      box.innerHTML = `<section class="banner guide"><h2>Set up Karaoke Coach on this iPad</h2><ol>
        <li class="${one ? 'done' : ''}"><strong>Get your songs from the PC.</strong> ${one ? '<span class="pill ok">Done ✓</span>' : '<button data-top="update" class="big">Update from PC</button>'}<br>In your vault, open <strong>Karaoke Top-Level</strong>, then pick <strong>Karaoke Coach for iPad</strong>.</li>
        <li class="${two ? 'done' : ''}"><strong>Check your vault name.</strong> ${two ? '<strong>' + esc(S.vault) + '</strong> <span class="pill ok">Done ✓</span>' : 'It must match the name in Obsidian.<br><input id="gVault" value="' + esc(S.vault) + '" autocapitalize="off"> <button data-top="vault">Looks right</button>'}</li>
        <li class="${three ? 'done' : ''}"><strong>Optional: add a YouTube key</strong> to search YouTube for songs not in your vault. ${three === 'key' ? '<span class="pill ok">Key saved ✓</span>' : three === 'skip' ? '<span class="pill ok">Skipped ✓</span> You can add one later in Settings.' : '<br><input id="gKey" type="password" placeholder="Paste your key here" autocomplete="off" autocapitalize="off" spellcheck="false"> <button data-top="key">Save key</button> <button data-top="skip">Skip for now</button>'}</li>
      </ol></section>`;
      return;
    }
    let v = '', html = '';
    if (S.noLink || listAge() >= 7) {
      const days = Math.floor(listAge());
      v = 'old'; html = `<section class="banner slim"><p>${S.noLink ? 'Some songs are missing links.' : 'Your song list is ' + days + ' days old.'}</p><button data-top="update" class="go">Update it</button></section>`;
    } else if (S.syncDirty && !S.sendLater && !playing()) {
      v = 'send'; html = `<section class="banner"><p>You have new practice on this iPad. Send it to the PC?</p><div class="row"><button data-top="send" class="big">Send to PC</button><button data-top="later">Later</button></div></section>`;
    }
    if (box.dataset.v !== v) { box.dataset.v = v; box.innerHTML = html; }
  }
  $('ipadTop').onclick = e => {
    const b = e.target.closest('button[data-top]'); if (!b) return;
    const k = b.dataset.top;
    if (k === 'update') $('listFile').click();
    else if (k === 'send') sendToPc();
    else if (k === 'later') { S.sendLater = 1; K.saveS(); topView(); }
    else if (k === 'vault') { S.vault = $('gVault').value.trim() || 'ObsidiVault'; $('vaultName').value = S.vault; S.vaultOk = true; K.saveS(); toast('Vault name saved: ' + S.vault + '.'); topView(); }
    else if (k === 'key') { const v = $('gKey').value.trim(); if (!v) { toast('Paste the key first, or tap Skip for now.'); return; } S.ytKey = v; K.saveS(); keyView(); toast('YouTube key saved on this iPad.'); topView(); }
    else if (k === 'skip') { S.keySkipped = true; K.saveS(); toast('Skipped. You can add a key later in Settings.'); topView(); }
  };
  window.kpIpad.topView = topView;
  const openPasted = async raw => {
    const id = ytId(raw || ''); if (!id) { toast('That is not a YouTube link. Copy the link from YouTube, then paste it here.'); return; }
    let title = 'Pasted video';
    try { const r = await fetch('https://www.youtube.com/oembed?format=json&url=' + encodeURIComponent('https://www.youtube.com/watch?v=' + id)); if (r.ok) title = (await r.json()).title || title; } catch {}
    $('qsPanel').classList.remove('open'); openOutside(id, title, '');
  };
  $('qsPanel').addEventListener('click', e => { if (e.target.closest('[data-paste]')) { e.stopPropagation(); openPasted(($('qsPaste') || {}).value); } }, true);
  $('qsPanel').addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'qsPaste') { e.preventDefault(); openPasted(e.target.value); } });
  document.addEventListener('keydown', e => { if (e.target.id === 'qs' && e.key === 'Enter' && ytId($('qs').value.trim())) { e.preventDefault(); e.stopPropagation(); openPasted($('qs').value.trim()); } }, true);
  if (localStorage.getItem('kc-tab') === 'stream') localStorage.setItem('kc-tab', 'lyrics');
  syncView(); setTimeout(topView, 0); setInterval(topView, 5000);
  const keyView = () => { $('keySet').style.display = S.ytKey ? '' : 'none'; $('keyAsk').style.display = S.ytKey ? 'none' : ''; $('ytKey').value = ''; };
  keyView();
  $('keySave').onclick = () => { const v = $('ytKey').value.trim(); if (!v) { toast('Paste the key first.'); return; } S.ytKey = v; K.saveS(); keyView(); toast('YouTube key saved on this iPad.'); };
  $('keyReplace').onclick = () => { $('keySet').style.display = 'none'; $('keyAsk').style.display = ''; $('ytKey').focus(); };
  $('keyRemove').onclick = () => { S.ytKey = ''; K.saveS(); keyView(); toast('YouTube key removed.'); };
  $('vaultName').value = S.vault;
  $('vaultName').onchange = () => { S.vault = $('vaultName').value.trim() || 'ObsidiVault'; K.saveS(); };
  const standalone = navigator.standalone || matchMedia('(display-mode: standalone)').matches;
  if (!standalone) $('installTip').style.display = '';
  // iPad will not start a video that was never tapped. Says what to do.
  $('playBtn').addEventListener('click', () => setTimeout(() => {
    if (song && !playing() && !waiting) heard('iPad needs one tap on the video itself to start it. Tap the video once.');
  }, 1800));
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
}""")

pathlib.Path(out_path).write_text(s, encoding='utf-8')
print('Built', out_path)
