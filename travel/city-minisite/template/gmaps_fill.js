// Google Maps saved lists, filled from Chrome (Claude in Chrome), 19.11.2026. Used by `city_explorer.py gmaps <slug> --queue`.
// Run on any google.com/maps page: stores three routines in localStorage (they survive page loads), plus the queue.
//   await eval(localStorage.step)()  saves the place at the head of the queue in its list, then opens the next one:
//                                     call it, wait 2 s, call it again… (≈ 12 calls per browser_batch, more times out).
//                                     Returns "NAV …" (opening a place), "OK|name|cid", "DEJA|…" (already there), "EMPTY".
//                                     A queue item [list, cid, 1] removes the place from that list instead (20.11.2026):
//                                     "RETIRE|…" (removed) or "ABSENT|…" (was not in it); only when the page is that cid.
//   localStorage.res                  one line per place: OK|name|cid|list → save to a file, `gmaps --results <file>`.
//   await eval(localStorage.nl)()     on a place page: opens « Save » → « New list » (then type the name, pick the emoji
//                                     with the picker's search: fork, bed (2nd result), cocktail, palette, shopping (2nd), shoe (👞), and « Create »).
// Each place is opened by its Maps cid (maps.google.com/?cid=…); the save only counts when the page URL carries the same
// cid (…:0x<cid in hex>), so a wrong place is never saved. A ticked list is never clicked again (that would remove it).
const ce = async (L, K, D) => {
  const S = ms => new Promise(r => setTimeout(r, ms)), M = () => document.querySelector('[role="main"]'),
    B = () => M() && [...M().querySelectorAll('button')].find(x => /^Save/.test(x.dataset.value || ''));
  const hex = ':0x' + BigInt(K).toString(16);
  let t = Date.now();
  while (Date.now() - t < 15e3 && !(B() && location.href.includes(hex))) await S(300);
  const n = (M()?.querySelector('h1') || {}).innerText;
  if (!B()) return 'NOBTN|' + n + '|' + K;
  const ok = location.href.includes(hex);
  await S(700);
  let i;
  for (let k = 0; k < 3 && !i; k++) {  // the first click is sometimes too early: retry
    B().click(); t = Date.now();
    while (Date.now() - t < 3e3) {
      const u = document.querySelector('[role="menu"]');
      i = u && [...u.querySelectorAll('[role="menuitemradio"]')].find(e => e.innerText.split('\n').map(s => s.trim()).includes(L));
      if (i) break;
      await S(250);
    }
  }
  if (!i) return 'NOLIST|' + n + '|' + K;
  const on = i.getAttribute('aria-checked') === 'true';
  if (D) {  // removal: only on the right place, and only if it is ticked
    if (!ok) return 'NOCID|' + n + '|' + K;
    if (!on) return 'ABSENT|' + n + '|' + K;
    i.click(); t = Date.now();
    while (Date.now() - t < 5e3) {
      await S(400);
      if (!M().innerText.includes(L)) return 'RETIRE|' + n + '|' + K;
    }
    return '??|' + n + '|' + K;
  }
  if (on) return 'DEJA|' + n + '|' + K;
  i.click(); t = Date.now();
  while (Date.now() - t < 5e3) {
    if (M().innerText.includes(L)) return (ok ? 'OK' : 'OK-nocid') + '|' + n + '|' + K;
    await S(300);
  }
  return '??|' + n + '|' + K;
};
const step = async () => {
  if (window.__ceDone) return 'WAIT';
  const q = JSON.parse(localStorage.q || '[]');
  if (!q.length) return 'EMPTY';
  const [L, K, D] = q[0];
  const go = k => { window.__ceDone = 1; localStorage.navTo = k; setTimeout(() => location.href = 'https://maps.google.com/?cid=' + k, 50); };
  if (localStorage.navTo !== K) { go(K); return 'NAV ' + K; }
  const r = await eval(localStorage.ce)(L, K, D);
  if (/^NOBTN|^NOLIST/.test(r)) {
    const tr = JSON.parse(localStorage.tries || '{}');
    tr[K] = (tr[K] || 0) + 1; localStorage.tries = JSON.stringify(tr);
    if (tr[K] < 2 && /^NOBTN/.test(r)) { localStorage.navTo = ''; go(K); return 'RETRY ' + r; }
  }
  localStorage.res = (localStorage.res || '') + r + '|' + L + '\n';
  q.shift(); localStorage.q = JSON.stringify(q);
  if (q.length) go(q[0][1]);
  return r + ' (' + q.length + ' left)';
};
const nl = async () => {
  const S = ms => new Promise(r => setTimeout(r, ms)), M = () => document.querySelector('[role="main"]'),
    B = () => M() && [...M().querySelectorAll('button')].find(x => /^Save/.test(x.dataset.value || ''));
  let t = Date.now();
  while (Date.now() - t < 15e3 && !B()) await S(300);
  await S(1000);
  let nb;
  for (let k = 0; k < 3 && !nb; k++) {
    B().click(); t = Date.now();
    while (Date.now() - t < 3e3) {
      const u = document.querySelector('[role="menu"]');
      nb = u && [...u.querySelectorAll('button')].find(e => /New list/.test(e.innerText));
      if (nb) break;
      await S(250);
    }
  }
  nb.click(); await S(1200);
  return 'open ' + (M().querySelector('h1') || {}).innerText;
};
localStorage.ce = '(' + ce.toString() + ')';
localStorage.step = '(' + step.toString() + ')';
localStorage.nl = '(' + nl.toString() + ')';
localStorage.q = JSON.stringify(__QUEUE__);
localStorage.res = ''; localStorage.navTo = ''; localStorage.tries = '{}';
JSON.parse(localStorage.q).length
