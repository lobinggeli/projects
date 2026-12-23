// Time Out lists that refuse plain HTTP (spain.timeout.com: Barcelona, Madrid…; layout article.sl-item).
// 1. In a Chrome tab on the first list, run this file once with javascript_tool: it stores the extractor
//    in localStorage.ce_ex and reads the page into localStorage.ce_to.
// 2. For each other list: navigate, then run `eval(localStorage.ce_ex)`.
// 3. Run `eval(localStorage.ce_dump)` : the page is replaced by the dump; read it with get_page_text and save it
//    as data/timeout_chrome.txt, then `city_explorer.py collect <slug> --only timeout` (ce_collect.collect_timeout_dump).
localStorage.ce_ex = String.raw`
const items = [...document.querySelectorAll('article.sl-item')].map(a => {
  const t = (a.querySelector('.sl-item-title') || a.querySelector('h3'))?.innerText.trim() || '';
  const m = t.match(/^(\d+)\.\s*(.*?)(?:\s+[–—-]\s+(.*))?$/);
  const tx = a.innerText;
  const what = (tx.match(/What is it\?\s*([^\n]+)/) || [])[1] || (tx.match(/Why go\?\s*([^\n]+)/) || [])[1] || '';
  const addr = (tx.match(/(?:Address|Dirección|Adreça):?\s*([^\n]+)/i) || [])[1] || '';
  return {r: m ? +m[1] : null, n: m ? m[2] : t, t: (m && m[3]) || '', w: what.slice(0, 150), a: addr.slice(0, 80)};
}).filter(i => i.r);
const mod = (document.body.innerHTML.match(/"dateModified":"([^"]*)"/) || [])[1] || '';
const all = JSON.parse(localStorage.ce_to || '{}');
all[location.pathname] = {title: document.title, mod, items};
localStorage.ce_to = JSON.stringify(all);
location.pathname + ' ' + items.length + ' ' + mod`;
localStorage.ce_dump = String.raw`
const all = JSON.parse(localStorage.ce_to); const lines = [];
for (const [p, v] of Object.entries(all)) {
  lines.push('### ' + p + ' | ' + v.mod.slice(0, 10) + ' | ' + v.title);
  for (const i of v.items) lines.push([i.r, i.n, i.t, i.w.slice(0, 110), i.a].join(' | '));
}
document.body.innerHTML = '<pre id="dump"></pre>'; document.getElementById('dump').textContent = lines.join('\n');
localStorage.removeItem('ce_to'); lines.length`;
localStorage.removeItem('ce_to');
eval(localStorage.ce_ex);
