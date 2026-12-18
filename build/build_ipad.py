"""Builds the iPad app from the desktop app.

Usage: python3 build_ipad.py <desktop index.html> <output index.html>

The iPad app is the desktop page plus ipad-shim.js (stands in for the PC server)
and a few text and layout changes. Re-run after the desktop app changes.
Each change must match exactly once, so a desktop change that breaks one stops the build.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
src_path, out_path = sys.argv[1], sys.argv[2]
s = pathlib.Path(src_path).read_text(encoding='utf-8')
shim = (HERE / 'ipad-shim.js').read_text(encoding='utf-8')


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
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
    '#qsRow{flex-wrap:wrap;row-gap:6px}#qs{flex:1 1 220px;min-width:0}#qsRow a{flex-shrink:0}\n'
    '@media(max-width:1500px){header{grid-template-columns:auto minmax(0,1fr)}#hdrRight{grid-column:1/-1;justify-content:flex-start}}\n'
    '#ipad{padding:0 24px 20px;max-width:1900px;margin:auto;scroll-margin-top:100px}\n'
    '#ipad .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px}\n'
    '#installTip{border:2px dashed var(--warn);border-radius:12px;padding:10px 14px;margin-bottom:12px}\n'
    '#voiceDlg{position:fixed;inset:0;background:#000c;display:none;z-index:25;padding:30px}\n'
    '#voiceDlg.open{display:flex;align-items:center;justify-content:center}\n'
    '#voiceBox{background:var(--panel);border-radius:18px;max-width:640px;padding:24px;font-size:calc(22px*var(--fs))}\n'
    '@media(max-width:700px){header{grid-template-columns:minmax(0,1fr)}h1{font-size:calc(26px*var(--fs))}#clock{font-size:calc(36px*var(--fs));min-width:0}}')

# ---- header: Setup instead of the Streamer.bot light ----
rep('<span id="sbState" class="pill" title="Streamer.bot link">Streamer.bot: not connected</span>',
    '<span id="sbState" style="display:none"></span><a href="#ipad" id="setupLink" class="pill go">iPad setup</a>')

# ---- Chat notes are a PC stream feature ----
rep('    <section>\n      <h2>Chat notes', '    <section style="display:none">\n      <h2>Chat notes')

rep("syncInfo = j.other ? 'iPad data from ' + (j.updated || 'the vault') : 'No iPad data in the vault yet';",
    "syncInfo = j.other ? 'PC data from ' + (j.updated || 'the vault') : 'No PC data loaded yet';")
rep("toast('Merged practice from your iPad.')", "toast('Merged practice from your PC.')")

# ---- iPad setup area and voice-note dialog, above Advanced search ----
rep('<div id="advanced">', '''<div id="ipad">
  <section>
    <h2>iPad setup</h2>
    <div id="installTip" style="display:none"><strong>Tip:</strong> tap Share, then <strong>Add to Home Screen</strong>. It then opens like an app.</div>
    <div class="grid">
      <div>
        <strong>Song list</strong>
        <p class="hint" id="listInfo"></p>
        <button id="listBtn">Load song list</button>
        <input type="file" id="listFile" multiple style="display:none">
        <p class="hint">Open your vault, then <strong>Karaoke Top-Level</strong>. Pick <strong>Karaoke Coach song list</strong>. Load it again after you add songs on the PC.</p>
      </div>
      <div>
        <strong>Shared progress with the PC</strong>
        <p class="hint" id="pcSyncState"></p>
        <div class="row"><button id="pcBtn">Load PC progress</button><button id="vaultBtn">Sync to vault</button></div>
        <p class="hint"><strong>Load PC progress:</strong> in your vault, open <strong>Karaoke Top-Level</strong>, then <strong>Karaoke Coach data</strong>. Pick <strong>PC</strong>. You can pick it together with the song list.</p>
        <p class="hint"><strong>Sync to vault:</strong> saves this iPad's progress for the PC. Obsidian opens for a moment.</p>
      </div>
      <div>
        <strong>YouTube key</strong>
        <p class="hint">Turns on YouTube search and playable versions.</p>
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
</div>

<div id="voiceDlg" role="dialog" aria-modal="true" aria-label="Add voice note">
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
rep("if (pop) heard('The ' + (role === 'k' ? 'karaoke' : 'original') + ' video blocks playing outside YouTube. Install the Karaoke Coach Helper to play it in a pop-up. See \"Helper setup\" in the Karaoke Coach folder.');",
    "if (pop) heard('The ' + (role === 'k' ? 'karaoke' : 'original') + ' video blocks playing outside YouTube. Pick a playable version on the right.');")
rep("embedding: ' + (extOk ? 'playing in the pop-up' : 'install the helper to play');",
    "embedding: pick a playable version';")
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
    """(vaultSongs.length ? '<div class="qsBtns hint">No match in your song list.</div>' : '<div class="qsBtns hint">Your song list is not loaded yet. <a href="#ipad">Load it in iPad setup</a>.</div>')""")
rep('<button data-run="yt">Search YouTube</button>', '<button data-run="yt">Search YouTube here</button>')
rep("'obsidian://open?vault=ObsidiVault&file='", "'obsidian://open?vault=' + encodeURIComponent(window.kpIpad.S.vault) + '&file='")

# ---- run history: Twitch posting is PC only ----
rep('<label><input type="checkbox" id="histTw"> Post new bests to Twitch chat</label>', '<label style="display:none"><input type="checkbox" id="histTw"> Post new bests to Twitch chat</label>')

# ---- no Streamer.bot or OBS link on iPad ----
rep("if (!rec.k) { toast('This note has no karaoke video link yet.'); return; }",
    "if (!rec.k) { toast('No karaoke link for this song in your saved song list. Reload the song list in iPad setup (bottom of the page).'); return; }")
rep('renderInbox(); sbConnect(); pollCheck();', 'renderInbox(); pollCheck();')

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
    const said = [];
    for (const f of fs) {
      const text = await f.text();
      try {
        if (K.isPcData(text)) said.push('PC progress for ' + K.loadPcData(text) + ' songs loaded.');
        else said.push(K.loadListFile(text) + ' songs loaded.');
      } catch { said.push('"' + f.name + '" is not the song list or PC progress.'); }
    }
    toast(said.join(' ')); if (said.some(x => /loaded/.test(x))) setTimeout(() => location.reload(), 1200);
  };
  $('pcBtn').onclick = () => $('listFile').click();
  const syncView = () => {
    $('pcSyncState').textContent = (S.pcDate ? 'PC progress from ' + S.pcDate.replace('T', ' ').slice(0, 16) + '. ' : 'No PC progress loaded yet. ') +
      (S.vaultSaved ? 'Last saved to vault ' + S.vaultSaved + '.' : 'Not saved to vault yet.') + (S.syncDirty ? ' New practice to save.' : '');
    $('vaultBtn').classList.toggle('go', !!S.syncDirty);
  };
  syncView(); window.addEventListener('kp-sync-dirty', syncView);
  $('vaultBtn').onclick = () => { S.syncDirty = false; K.saveToVault(JSON.parse(syncPayload())); syncView(); };
  const keyView = () => { $('keySet').style.display = S.ytKey ? '' : 'none'; $('keyAsk').style.display = S.ytKey ? 'none' : ''; $('ytKey').value = ''; };
  keyView();
  $('keySave').onclick = () => { const v = $('ytKey').value.trim(); if (!v) { toast('Paste the key first.'); return; } S.ytKey = v; K.saveS(); keyView(); toast('YouTube key saved on this iPad.'); };
  $('keyReplace').onclick = () => { $('keySet').style.display = 'none'; $('keyAsk').style.display = ''; $('ytKey').focus(); };
  $('keyRemove').onclick = () => { S.ytKey = ''; K.saveS(); keyView(); toast('YouTube key removed.'); };
  $('vaultName').value = S.vault;
  $('vaultName').onchange = () => { S.vault = $('vaultName').value.trim() || 'ObsidiVault'; K.saveS(); };
  const standalone = navigator.standalone || matchMedia('(display-mode: standalone)').matches;
  if (!standalone) $('installTip').style.display = '';
  if (!S.list.length) setTimeout(() => { heard('Start in iPad setup at the bottom: load your song list.'); }, 1500);
  // iPad will not start a video that was never tapped. Says what to do.
  $('playBtn').addEventListener('click', () => setTimeout(() => {
    if (song && !playing() && !waiting) heard('iPad needs one tap on the video itself to start it. Tap the video once.');
  }, 1800));
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
}""")

pathlib.Path(out_path).write_text(s, encoding='utf-8')
print('Built', out_path)
