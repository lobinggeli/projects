#!/usr/bin/env python3
"""Add the sommaire (table of contents) to a city mini-site page.

Standard sommaire for every city trip page (decided 12.11.2026 on the NYC page):
  - Wide screens (>= 1240 px): a sticky column on the left. Each section is a
    numbered bullet on a vertical line, with its title and a one-line description.
    The section on screen is highlighted while you scroll.
  - Phone and tablet: an "Au sommaire" block at the end of the header (the same
    list as cards), then a bar fixed at the top once that block has scrolled away.
    The bar scrolls sideways and keeps the current section centred.

Usage:
  python3 add_sommaire.py page.html out.html [toc.json]

toc.json is a list of {"id", "label", "desc", "color"} in page order. "color" is
a CSS colour or var() for the bullet; text on a filled bullet uses var(--pin-ink),
falling back to white. Without toc.json the entries come from the page: every
<section id="..."> directly in .wrap, label = its .eyebrow (or h2), desc = its h2.

The page needs a <div class="wrap"> holding a <header> and the <section id>s,
and one <style> block, which is how the city mini-sites are built. Running the
script again on its own output replaces the previous sommaire.
"""
import html
import json
import re
import sys

BREAK = 1240  # px: from here on, the left column replaces the header block + bar

CSS = """
/* sommaire:start */
.toc-shell{display:block}
.toc{display:none}
.toc-b{display:inline-grid;place-items:center;flex:none;width:22px;height:22px;border-radius:50%;
  border:2px solid var(--toc-c);background:var(--surface);color:var(--toc-c);
  font:700 .66rem/1 var(--mono,ui-monospace,monospace);font-variant-numeric:tabular-nums}
.toc-t{font-weight:650;color:var(--ink);line-height:1.3}
.toc-d{color:var(--muted);font-size:.8rem;line-height:1.35}
/* header block (phone, tablet) */
.toc-sum{display:flex;flex-direction:column;gap:10px}
.toc-sum ol{list-style:none;margin:0;padding:0;display:grid;gap:8px;
  grid-template-columns:repeat(auto-fill,minmax(min(100%,250px),1fr))}
.toc-sum a{display:grid;grid-template-columns:22px minmax(0,1fr);column-gap:10px;align-items:start;height:100%;
  padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--surface);text-decoration:none}
.toc-sum a:hover{border-color:var(--ink)}
.toc-sum .toc-d{grid-column:2}
.toc-sum .toc-b{background:var(--toc-c);color:var(--pin-ink,#fff)}
@media (max-width:599px){
  .toc-sum ol{gap:0;border:1px solid var(--line);border-radius:12px;background:var(--surface);overflow:hidden}
  .toc-sum a{border:0;border-radius:0;background:none;padding:9px 12px}
  .toc-sum li + li a{border-top:1px solid var(--line)}
}
/* bar fixed at the top (phone, tablet) */
.tocbar{position:fixed;top:0;left:0;right:0;z-index:60;background:var(--bg);
  background:color-mix(in srgb,var(--bg) 90%,transparent);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--line);transform:translateY(-100%);visibility:hidden;
  transition:transform .2s ease,visibility 0s linear .2s}
.tocbar.on{transform:none;visibility:visible;transition:transform .2s ease}
.tocbar-in{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;overscroll-behavior-x:contain;
  padding:8px max(16px,env(safe-area-inset-right,0px)) 8px max(16px,env(safe-area-inset-left,0px));
  -webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 32px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 32px),transparent)}
.tocbar-in::-webkit-scrollbar{display:none}
.tocbar a{flex:none;display:inline-flex;align-items:center;gap:7px;min-height:34px;padding:4px 12px 4px 5px;border-radius:999px;
  border:1px solid var(--line);background:var(--surface);color:var(--ink);font-size:.86rem;font-weight:600;
  text-decoration:none;white-space:nowrap}
.tocbar .toc-b{width:22px;height:22px}
.tocbar a.toc-home{padding-left:12px}
.tocbar a[aria-current]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.tocbar a[aria-current] .toc-b{background:var(--toc-c);color:var(--pin-ink,#fff)}
@media (max-width:__BM1__px){ section[id]{scroll-margin-top:66px} }
/* left column (wide screens) */
@media (min-width:__B__px){
  .toc-shell{display:grid;grid-template-columns:220px minmax(0,1120px);column-gap:48px;justify-content:center;align-items:start}
  .toc-shell > .wrap{margin:0;min-width:0}
  .toc{display:block;position:sticky;top:0;max-height:100vh;overflow-y:auto;padding:36px 4px 32px 0;scrollbar-width:thin}
  .toc-sum,.tocbar{display:none}
}
.toc-title{margin:0 0 12px}
.toc ol{list-style:none;margin:0;padding:0;position:relative}
.toc ol::before{content:"";position:absolute;left:10px;top:14px;bottom:14px;width:2px;background:var(--line)}
.toc li a{position:relative;display:grid;grid-template-columns:22px minmax(0,1fr);column-gap:12px;align-items:start;
  padding:6px 6px 8px 0;text-decoration:none;border-radius:8px}
.toc .toc-b{grid-row:1 / span 2;position:relative;z-index:1}
.toc .toc-t{font-size:.92rem}
.toc .toc-d{grid-column:2;font-size:.78rem}
.toc li a:hover .toc-t{text-decoration:underline;text-underline-offset:3px}
.toc a[aria-current] .toc-b{background:var(--toc-c);color:var(--pin-ink,#fff);transform:scale(1.12)}
.toc a[aria-current] .toc-t{font-weight:800}
.toc a[aria-current] .toc-d{color:var(--ink)}
.toc-top{display:inline-block;margin-top:14px;font-size:.82rem;color:var(--muted)}
@media (prefers-reduced-motion:reduce){ .tocbar,.tocbar.on{transition:none} .toc a[aria-current] .toc-b{transform:none} }
/* sommaire:end */
"""

JS = """<script>/* sommaire:js */
(() => {
  const secs = [...document.querySelectorAll(__SEL__)]
    .sort((a, b) => (a.compareDocumentPosition(b) & 2) ? 1 : -1);
  const links = [...document.querySelectorAll(".toc a[href^='#'], .tocbar a[href^='#']")];
  const bar = document.querySelector(".tocbar");
  const strip = bar && bar.querySelector(".tocbar-in");
  const sum = document.getElementById("sommaire");
  let cur, queued = false;
  function update() {
    queued = false;
    const line = innerHeight * 0.3;
    let c = null;
    for (const s of secs) { if (s.getBoundingClientRect().top <= line) c = s.id; else break; }
    const se = document.scrollingElement || document.documentElement;
    if (secs.length && se.scrollTop + innerHeight >= se.scrollHeight - 4) c = secs[secs.length - 1].id;
    if (bar && sum) bar.classList.toggle("on", sum.getBoundingClientRect().bottom < 0);
    if (c === cur) return;
    cur = c;
    links.forEach(a => {
      if (c && a.getAttribute("href") === "#" + c) a.setAttribute("aria-current", "true");
      else a.removeAttribute("aria-current");
    });
    const chip = strip && strip.querySelector("a[aria-current]");
    if (chip && bar.classList.contains("on")) {
      strip.scrollTo({ left: chip.offsetLeft - (strip.clientWidth - chip.offsetWidth) / 2, behavior: "smooth" });
    }
  }
  const ask = () => { if (!queued) { queued = true; requestAnimationFrame(update); } };
  document.addEventListener("scroll", ask, { passive: true, capture: true });
  addEventListener("resize", ask);
  update();
})();
</script>"""


def esc(s):
    return html.escape(s, quote=True)


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def strip_old(page):
    page = re.sub(r"\n?/\* sommaire:start \*/.*?/\* sommaire:end \*/\n?", "", page, flags=re.S)
    page = re.sub(r"<script>/\* sommaire:js \*/.*?</script>\n?", "", page, flags=re.S)
    page = re.sub(r"<!--sommaire:bar-->.*?<!--/sommaire:bar-->\n?", "", page, flags=re.S)
    page = re.sub(r"<!--sommaire:aside-->.*?<!--/sommaire:aside-->\n?", "", page, flags=re.S)
    page = re.sub(r"<!--sommaire:sum-->.*?<!--/sommaire:sum-->", "<!--sommaire:sum-slot-->", page, flags=re.S)
    page = page.replace('<div class="toc-shell"><!--sommaire:shell-->\n', "")
    page = page.replace("</div><!--/sommaire:shell-->\n", "")
    return page


def wrap_span(page):
    """Start and end index of <div class="wrap">…</div>, by counting divs."""
    m = re.search(r'<div class="wrap"[^>]*>', page)
    if not m:
        sys.exit('No <div class="wrap"> in the page.')
    depth, i = 0, m.start()
    for t in re.finditer(r"<div\b|</div>", page[m.start():]):
        depth += 1 if t.group(0) == "<div" else -1
        if depth == 0:
            return m.start(), m.start() + t.end()
    sys.exit("Unbalanced <div> after .wrap.")


def auto_entries(page):
    s, e = wrap_span(page)
    body = page[s:e]
    out = []
    for m in re.finditer(r'<section id="([^"]+)"[^>]*>(.*?)(?=<section id="|</div>\s*$)', body, flags=re.S):
        sid, inner = m.group(1), m.group(2)
        eb = re.search(r'class="eyebrow"[^>]*>(.*?)</p>', inner, flags=re.S)
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>", inner, flags=re.S)
        label = text(h2.group(1)) if h2 else sid
        desc = ""
        if eb:
            label, desc = text(eb.group(1)), (text(h2.group(1)) if h2 else "")
        out.append({"id": sid, "label": label, "desc": desc, "color": "var(--accent)"})
    return out


def items(entries, kind):
    li = []
    for n, e in enumerate(entries, 1):
        c = esc(e.get("color") or "var(--accent)")
        b = f'<span class="toc-b" aria-hidden="true">{n:02d}</span>'
        t = f'<span class="toc-t">{esc(e["label"])}</span>'
        d = f'<span class="toc-d">{esc(e["desc"])}</span>' if e.get("desc") and kind != "bar" else ""
        li.append(f'<li style="--toc-c:{c}"><a href="#{esc(e["id"])}">{b}{t}{d}</a></li>'
                  if kind != "bar" else
                  f'<a href="#{esc(e["id"])}" style="--toc-c:{c}">{b}{esc(e["label"])}</a>')
    return "\n    ".join(li)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    page = strip_old(open(src, encoding="utf-8").read())
    entries = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else auto_entries(page)
    missing = [e["id"] for e in entries if f'id="{e["id"]}"' not in page]
    if missing:
        sys.exit(f"Sections not found in the page: {missing}")

    # 1. header block, in place of an existing nav.jump or at the end of the header
    summary = ('<!--sommaire:sum--><nav class="toc-sum" id="sommaire" aria-label="Sommaire">\n'
               '    <p class="eyebrow">Au sommaire</p>\n'
               f'    <ol>\n    {items(entries, "sum")}\n    </ol>\n  </nav><!--/sommaire:sum-->')
    if "<!--sommaire:sum-slot-->" in page:
        page = page.replace("<!--sommaire:sum-slot-->", summary, 1)
    elif re.search(r'<nav class="jump".*?</nav>', page, flags=re.S):
        page = re.sub(r'<nav class="jump".*?</nav>', lambda m: summary, page, count=1, flags=re.S)
    else:
        page = page.replace("</header>", f"  {summary}\n</header>", 1)
    if not re.search(r"<header[^>]*\bid=", page):
        page = page.replace("<header", '<header id="top"', 1)

    # 2. left column + top bar around .wrap
    s, e = wrap_span(page)
    aside = ('<!--sommaire:aside--><aside class="toc" aria-label="Sommaire">\n'
             '  <p class="eyebrow toc-title">Sommaire</p>\n'
             f'  <ol>\n    {items(entries, "aside")}\n  </ol>\n'
             '  <a class="toc-top" href="#top">↑ Haut de page</a>\n'
             '</aside><!--/sommaire:aside-->\n')
    bar = ('<!--sommaire:bar--><nav class="tocbar" aria-label="Aller à une section"><div class="tocbar-in">\n'
           '    <a class="toc-home" href="#sommaire">☰ Sommaire</a>\n'
           f'    {items(entries, "bar")}\n'
           '</div></nav><!--/sommaire:bar-->\n')
    page = (page[:s] + bar + '<div class="toc-shell"><!--sommaire:shell-->\n' + aside
            + page[s:e] + "</div><!--/sommaire:shell-->\n" + page[e:])

    # 3. styles and script
    css = CSS.replace("__BM1__", str(BREAK - 1)).replace("__B__", str(BREAK))
    i = page.find("</style>")
    if i < 0:
        sys.exit("No <style> block in the page.")
    page = page[:i] + css + page[i:]
    sel = json.dumps(", ".join(f"#{e['id']}" for e in entries))
    js = JS.replace("__SEL__", sel)
    j = page.rfind("</body>")
    page = page[:j] + js + "\n" + page[j:] if j >= 0 else page.rstrip("\n") + "\n" + js + "\n"

    open(dst, "w", encoding="utf-8").write(page)
    print(f"{dst}: sommaire with {len(entries)} sections")


if __name__ == "__main__":
    main()
