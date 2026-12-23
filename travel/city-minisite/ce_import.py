"""Import a city page built before the script (NYC v8, DC v2…) into a trip's curation.json.

  python3 city_explorer.py import <slug> --page page.html [--places a.json,b.json] [--shops shops.json] [--maps maps.json]

Reads the page's registry (const REG), its sections and its markup, and writes curation.json so that `build`
gives back the same page. --places: Google results already fetched (matched by the Maps cid, so no new API calls).
--shops: the shop-scout JSON (positions, refs, brands). --maps: the old maps.json, for the same map frames.
Written 12.11.2026 when NYC and DC moved into the script (« la nouvelle, pour les 2 »).
"""
import datetime as dt
import html
import json
import os
import re

from ce_common import load, save

un = html.unescape
GM = r'<a class="gmx?" href="([^"]*)" target="_blank" rel="noopener" aria-label="([^"]*?) dans Google Maps">Maps ↗</a>'
SEC_COLOR = {'agenda': 'var(--c-n)', 'shopping': 'var(--c-s)'}


def text(x):
    return re.sub(r'\s+', ' ', un(re.sub(r'<[^>]+>', '', x))).strip()


def tok(h):
    """Page HTML → curation HTML with tokens."""
    h = re.sub(r'<button type="button" class="bul mini cat-\w" data-pin="(\w+)"[^>]*>[^<]*</button>\s*' + GM, lambda m: f'[[{m.group(1)}]]', h)
    h = re.sub(r'<button type="button" class="bul mini cat-\w" data-pin="(\w+)"[^>]*>[^<]*</button>', lambda m: f'[[{m.group(1)}]]', h)
    h = re.sub(GM, lambda m: f'[[maps:{un(m.group(2))}|{un(m.group(1))}]]', h)
    h = re.sub(r'<span class="lines">((?:<span class="line[^"]*">[^<]*</span>)+)</span>',
               lambda m: '[[lines:' + ' '.join(re.findall(r'>([^<]*)</span>', m.group(1))) + ']]', h)
    return h.strip()


def run(trip, page, places_files=(), shops_file=None, maps_file=None):
    s = open(page, encoding='utf-8').read()
    REG = json.loads(re.search(r'const REG = (\{.*?\});\n', s, re.S).group(1))
    city = trip.cfg['city']
    lo, hi = trip.start - dt.timedelta(days=10), trip.end + dt.timedelta(days=10)
    log = []

    def date_of(day):
        d = lo
        while d <= hi:
            if d.day == int(day):
                return d.isoformat()
            d += dt.timedelta(days=1)
        raise SystemExit(f'jour {day} hors des dates du voyage')

    def section(sid):
        i = s.index(f'<section id="{sid}"')
        return s[i:s.index('</section>', i)]

    def has(sid):
        return f'<section id="{sid}"' in s

    def head(sec):
        eb = re.search(r'<p class="eyebrow">(.*?)</p>', sec, re.S)
        h2 = re.search(r'<h2>(.*?)</h2>', sec, re.S)
        note = re.search(r'<p class="note">(.*?)</p>', sec, re.S)
        return {k: v for k, v in dict(eyebrow=eb.group(1) if eb else None, title=h2.group(1) if h2 else None,
                                       note=tok(note.group(1)) if note else None).items() if v is not None}

    css = s[s.index('<style>'):s.index('</style>')]
    var = dict(re.findall(r'--(l-[\w-]+):\s*(#[0-9A-Fa-f]{3,8})', css))
    ink = dict(re.findall(r'\.(l-[\w-]+)\{background:var\(--l-[\w-]+\);color:(#[0-9A-Fa-f]{3,6})\}', css))
    lines = {}
    for cls, name in re.findall(r'<span class="line (l-[\w-]+)">([^<]*)</span>', s):
        if cls in var:
            lines[name] = [var[cls], ink[cls]] if cls in ink else var[cls]
    catn = re.search(r'\bn:\s*"([^"]+)"', s)
    page_title = re.search(r'<title>(.*?)</title>', s)
    cur = {'page_title': un(page_title.group(1)) if page_title else city, 'lines': lines}
    if catn:
        cur['cats'] = {'n': catn.group(1)}

    # ---------------- header
    hd = s[s.index('<header id="top">'):s.index('</header>')]
    cur['eyebrow'] = re.search(r'<p class="eyebrow">(.*?)</p>', hd).group(1)
    cur['title'] = re.search(r'<h1>(.*?)</h1>', hd, re.S).group(1)
    cur['lede'] = re.search(r'<p class="lede">(.*?)</p>', hd, re.S).group(1)
    h = REG['h1']
    cur['hotel'] = {'q': f"{h['name']}, {h.get('addr', '')}, {city}", 'name': h['name'],
                    'meta': tok(re.search(r'<p class="meta">(.*?)</p>', hd, re.S).group(1))}
    cur['alerts'] = [tok(x) if b == 'À vérifier' else dict(label=b, html=tok(x))
                     for b, x in re.findall(r'<div class="alert"><b>(.*?)</b><p>(.*?)</p></div>', hd, re.S)]

    # ---------------- places from the tables
    places = {}
    for sid in ('restos', 'bars', 'noel', 'sorties', 'agenda'):
        if not has(sid):
            continue
        group = None
        for m in re.finditer(r'<tr class="grp-head"><th[^>]*><span>(.*?)</span>|<tr data-id="(\w+)"[^>]*>(.*?)</tr>', section(sid), re.S):
            if m.group(1):
                group = un(m.group(1))
                continue
            pid, row = m.group(2), m.group(3)
            r = REG[pid]
            why = re.search(r'<td class="c-why">(.*?)</td>', row, re.S).group(1)
            flag = re.search(r'<span class="flag (f-\w+)">(.*?)</span>', why)
            src = re.search(r'<span class="src">(.*?)</span>', why, re.S)
            why = re.sub(r'\s*<span class="(flag|src)[^"]*">.*?</span>', '', why, flags=re.S).strip()
            p = dict(name=r['name'], q=f"{r['name']}, {r.get('addr', '')}, {city}", group=group, why=tok(why), addr=r.get('addr'))
            if r.get('dist'):
                p['dist_text'] = [r['dist'], r.get('walk', '')]  # as shown on the page
            for k in ('cuisine', 'to'):
                if r.get(k):
                    p[k] = r[k]
            if flag:
                p['flag'], p['flag_class'] = un(flag.group(2)), flag.group(1)
            if src:
                a = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', src.group(1))
                if src.group(1).count('<a ') > 1 or (a and text(src.group(1)) != text(a.group(2))):
                    p['src_html'] = tok(src.group(1))
                elif a:
                    p['src'], p['src_url'] = un(a.group(2)), un(a.group(1))
                else:
                    p['src'] = un(src.group(1))
            if sid == 'agenda':
                p['table'] = 'agenda'
            if sid in ('noel', 'sorties', 'agenda'):
                to = re.search(r'<td class="c-to"><span class="status s-(\w+)">(.*?)</span>(?:<small>(.*?)</small>)?</td>', row, re.S)
                if to:
                    p['status'] = [to.group(1), un(to.group(2))]
                    p['sub'] = un(to.group(3) or '')
            places[pid] = p
    for pid, r in REG.items():
        if pid[0] == 'c' and pid not in places:
            places[pid] = dict(name=r['name'], q=f"{r['name']}, {r.get('addr', '')}, {city}", addr=r.get('addr'), to=r.get('to'), why=r.get('why'))
            if r.get('ra'):
                places[pid]['ra'] = r['ra']

    # ---------------- shops: same ids as the page (the text may point at them), details from shop-scout
    S = load(shops_file, {}) if shops_file else {}
    by_name = {x['name'].lower(): x for x in S.get('shops', []) + S.get('flagships', [])}

    def num(v, kind=float):  # shop-scout JSONs store « 4,6 » or 4.6, « 1 234 » or 1234
        if v is None or v == '':
            return None
        try:
            return kind(str(v).replace(',', '.').replace(' ', '').replace('\u202f', '')) if kind is float else int(re.sub(r'\D', '', str(v)))
        except ValueError:
            return None
    GL = {'match': 'Pour ton style', 'flagship': 'Les flagships', 'maybe': 'Si vous passez devant'}
    shop_sec = section('shopping') if has('shopping') else ''

    def shop_heading(pid):
        i = shop_sec.find(f'data-pin="{pid}"')
        hs = [m for m in re.finditer(r'<h3>(.*?)</h3>', shop_sec[:i])] if i > 0 else []
        return text(hs[-1].group(1)) if hs else None
    for pid, r in REG.items():
        if pid[0] != 's':
            continue
        x = by_name.get(r['name'].lower(), {})
        refs = x.get('refs') or [t.strip().replace('*', '') for t in re.split(r'\s*/\s*|\s+et\s+', x.get('ref') or '') if t.strip()]
        p = dict(name=r['name'], q=f"{r['name']}, {r.get('addr', '')}, {city}", group=shop_heading(pid) or GL.get(x.get('section'), 'Pour ton style'),
                 addr=r.get('addr') or re.sub(r',\s*' + re.escape(city) + '.*$', '', x.get('address') or x.get('addr') or ''), why=x.get('style') or x.get('vibe') or r.get('why'),
                 area=x.get('area') or x.get('hood') or r.get('cuisine'), refs=refs, score=x.get('score'), brands=x.get('brands', []))
        if x.get('lat') is not None:
            p.update(lat=x['lat'], lng=x['lng'], rating=num(x.get('rating')), reviews=num(x.get('reviews'), int),
                     url=x.get('mapsUrl') or x.get('url') or r.get('url'))
        elif not x:
            log.append(f'boutique {pid} {r["name"]} absente du JSON shop-scout : reprise du registre de la page')
        places[pid] = {k: v for k, v in p.items() if v not in (None, '', [])}
    if has('shopping') and 'class="sf"' in s[s.index('<section id="shopping"'):s.index('<section id="shopping"') + 60]:
        i = s.index('<section id="shopping"')
        depth = 0
        for t in re.finditer(r'<section\b|</section>', s[i:]):
            depth += 1 if t.group(0) == '<section' else -1
            if depth == 0:
                block = s[i:i + t.end()]
                break
        css_all = s[s.index('<style>') + 7:s.index('</style>')]
        heads = [(m.start(), m.group(0)) for m in re.finditer(r'/\* -{5,}[^*]*\*/', css_all)]
        keep = []
        for n, (pos, title) in enumerate(heads):
            if re.search(r'shopping|shop finder|boutique', title, re.I):
                end = heads[n + 1][0] if n + 1 < len(heads) else len(css_all)
                keep.append(css_all[pos:end].rstrip())
        js = next((m.group(1) for m in re.finditer(r'<script>(.*?)</script>', s, re.S) if 'const REFS' in m.group(1)), '')
        d = trip.path('shopping')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'section.html'), 'w', encoding='utf-8').write(block)
        open(os.path.join(d, 'style.css'), 'w', encoding='utf-8').write('\n'.join(keep) + '\n')
        open(os.path.join(d, 'script.js'), 'w', encoding='utf-8').write(js.strip() + '\n')
        log.append(f'Shop Finder repris tel quel : {len(block) // 1024} Ko de section, {len(keep)} blocs CSS, script {len(js) // 1024} Ko')
    missing = [k for k in REG if k not in places and k != 'h1']
    if missing:
        log.append(f'lieux du registre non repris : {missing}')
    cur['places'] = places

    # ---------------- programme
    secs = {}
    if has('programme'):
        sec = section('programme')
        days = []
        for m in re.finditer(r'<article class="day">(.*?)</article>', sec, re.S):
            a = m.group(1)
            num = re.search(r'<span class="num">(\d+)</span>', a).group(1)
            slots = [dict(t=li.group(1), tag=li.group(2) or 'x', label=un(li.group(3) or ''), html=tok(li.group(4)))
                     for li in re.finditer(r'<li><span class="t">(.*?)</span><span class="what">(?:<span class="tag t-(\w)">(.*?)</span>)?(.*?)</span></li>', a, re.S)]
            sub = re.search(r'<span class="sub">(.*?)</span>', a, re.S)
            days.append(dict(date=date_of(num), sub=sub.group(1) if sub else None, slots=slots))
        secs['programme'] = dict(head(sec), days=days)

    # ---------------- agenda
    if has('agenda'):
        sec = section('agenda')
        ag = dict(head(sec), days=[])
        for a in re.finditer(r'<article class="ag-day"><h3>\w+\.? (\d+)(?:<span>(.*?)</span>)?</h3><ul class="ag-list">(.*?)</ul></article>', sec, re.S):
            items = []
            for li in re.finditer(r'<li><span class="ag-t">(.*?)</span><div class="ag-w">(?:<p class="ag-h">(.*?)</p>)?(?:<p>(.*?)</p>)?(?:<small>(.*?)</small>)?</div></li>', a.group(3), re.S):
                it = dict(t=li.group(1))
                for k, g in (('head', 2), ('html', 3), ('small', 4)):
                    if li.group(g):
                        it[k] = tok(li.group(g))
                items.append(it)
            ag['days'].append(dict(date=date_of(a.group(1)), sub=a.group(2), items=items))
        st = re.search(r'<h3 class="ag-sub">(.*?)</h3>\s*(?:<p class="note">(.*?)</p>)?', sec, re.S)
        if st:
            ag['table_title'] = st.group(1)
            if st.group(2):
                ag['table_note'] = tok(st.group(2))
        secs['agenda'] = ag

    # ---------------- selection and walks
    def cards(sec):
        out = []
        for c in re.finditer(r'<article class="selcard cat-(\w)"><h3>(.*?)</h3><ul class="sellist">(.*?)</ul>(?:<p class="selfoot">(.*?)</p>)?</article>', sec, re.S):
            items = []
            for li in re.finditer(r'<li><span class="who"><button[^>]*data-pin="(\w+)"[^>]*>[^<]*</button> <b>(.*?)</b>.*?</span><span class="why">(.*?)</span><small>(.*?)</small></li>', c.group(3), re.S):
                parts = un(li.group(4)).split(' · ')
                cut = 2 if len(parts) > 1 and '★' in parts[1] else 1
                items.append(dict(id=li.group(1), name=un(li.group(2)), why=tok(li.group(3)), info=' · '.join(parts[cut:]), small=un(li.group(4))))
            card = dict(title=c.group(2), cat=c.group(1), items=items)
            if c.group(4):
                card['foot'] = tok(c.group(4))
            out.append(card)
        return out

    if has('selection'):
        sec = section('selection')
        notes = sec[sec.index('selnotes'):] if 'selnotes' in sec else ''
        secs['selection'] = dict(head(sec), cards=cards(sec),
                                 notes=[dict(title=text(m.group(1)).rstrip(' :'), html=tok(m.group(2))) for m in re.finditer(r'<p><b>(.*?)</b>(.*?)</p>', notes, re.S)])
    walks = []
    for m in re.finditer(r'<section id="(\w+)">', s):
        sec = section(m.group(1))
        if '<ol class="wb-steps">' not in sec:
            continue
        w = dict(head(sec), id=m.group(1), steps=[dict(b=x.group(1), html=tok(x.group(2))) for x in re.finditer(r'<li><b>(.*?)</b><p>(.*?)</p></li>', sec, re.S)],
                 cards=cards(sec))
        log.append(f'balade #{m.group(1)} : ajoute "from" (lat, lng, label) dans curation.json pour garder les distances depuis la station')
        walks.append(w)
    secs['walks'] = walks

    # ---------------- nights
    nights = {'dates': [], 'include': [], 'calendar': [], 'auto_top': 0, 'order': {}, 'events': {}, 'extra': [], 'notes': {}}
    if has('soirees'):
        sec = section('soirees')
        secs['soirees'] = head(sec)
        for chunk in sec.split('<div class="night">')[1:]:
            hm = re.search(r'<h3>\w+ (\d+)<span>', chunk)
            if not hm:
                continue
            d = date_of(hm.group(1))
            nights['dates'].append(d)
            nights['order'][d] = []
            for li in re.finditer(r'<li( class="hl")?><span class="time">(.*?)</span><span class="ttl"><a href="([^"]+)"[^>]*>(.*?)</a>(?:<span class="pick( cal)?">(.*?)</span>)?</span><span class="att">(.*?)</span><span class="meta">(.*?)</span></li>', chunk, re.S):
                hl, time_, url, title, cal, pick, att, meta = li.groups()
                gm_old = re.search(r'\s*·\s*' + GM + r'\s*$', meta)
                meta = re.sub(r'\s*·\s*' + GM + r'\s*$', '', meta)
                ra = re.search(r'ra\.co/events/(\d+)', url)
                if ra:
                    i = ra.group(1)
                    nights['include'].append(i)
                    nights['order'][d].append(i)
                    if cal:
                        nights['calendar'].append(i)
                    ev = dict(title=un(title), time=time_, pick=un(pick or ''), meta=tok(meta), hl=bool(hl), att=un(att))
                    if gm_old:
                        ev['gm'] = [un(gm_old.group(1)), un(gm_old.group(2))]
                    # the same event can be listed on two nights (a 24 h party): keep each night's version
                    nights.setdefault('events_by_date', {}).setdefault(d, {})[i] = ev
                    nights['events'][i] = ev
                else:
                    nights['extra'].append(dict(date=d, time=time_, title=un(title), url=un(url), att=att, meta=tok(meta), hl=bool(hl), pick=un(pick or '')))
            tail = chunk.split('</ul>', 1)[1] if '</ul>' in chunk else chunk
            ns = [tok(x) for x in re.findall(r'<p class="note">(.*?)</p>', tail, re.S)]
            if ns:
                nights['notes'][d] = ns[0] if len(ns) == 1 else ns
    cur['nights'] = nights

    # ---------------- other sections
    for sid in ('restos', 'bars'):
        if has(sid):
            secs[sid] = head(section(sid))
            ths = re.findall(r'<th scope="col">(.*?)</th>', section(sid))
            if len(ths) > 2 and ths[2] != 'Liste Time Out':
                secs[sid]['col_to'] = ths[2]
    for sid in ('noel', 'sorties'):
        if has(sid):
            secs['sorties'] = dict(head(section(sid)), id=sid)
    if has('shopping'):
        secs['shopping'] = dict(head(section('shopping')), embed='shopping') if os.path.exists(trip.path('shopping', 'section.html')) else head(section('shopping'))
    secs['row_hours'] = False  # the old pages had no automatic hours line in the lists
    nights['auto_clubs'] = False
    if has('carte'):
        car = section('carte')
        secs['carte'] = dict(head(car), legend={m.group(1): m.group(2) for m in re.finditer(r'<div class="cat-(\w)"><i></i>(.*?)</div>', car)},
                             chips={m.group(1): m.group(2) for m in re.finditer(r'data-cat="(\w)" aria-pressed="true"><i></i>(.*?)</button>', car)})
    if has('pratique'):
        tips, stations, at, st_title = [], [], None, 'Métro'
        for i, m in enumerate(re.finditer(r'<div class="tip">(.*?)</div>', section('pratique'), re.S)):
            t = m.group(1)
            k = re.search(r'<span class="k">(.*?)</span>', t).group(1)
            if 'stations' in t:
                at, st_title = i, k
                for li in re.finditer(r'<li>(?:<span class="lines">((?:<span class="line[^"]*">[^<]*</span>)+)</span>)?(.*?)<span class="m">(.*?)</span></li>', t, re.S):
                    stations.append(dict(lines=' '.join(re.findall(r'>([^<]*)</span>', li.group(1) or '')), name=un(li.group(2)), m=li.group(3)))
            else:
                p = re.search(r'<p>(.*?)</p>', t, re.S)
                tips.append(dict(k=k, html=tok(p.group(1)) if p else ''))
        secs['pratique'] = dict(tips=tips, stations=stations, stations_at=at, stations_title=st_title)
    if has('limites'):
        secs['limites'] = [tok(x) for x in re.findall(r'<li>(.*?)</li>', section('limites'), re.S)]
        secs['limites_no_auto'] = True
    to_urls = []
    if has('sources'):
        srcs = section('sources')
        src = re.findall(r'<li><a href="([^"]+)"[^>]*>(.*?)</a></li>', srcs)
        to_urls = [un(u) for u, _ in src if 'timeout.com' in u]
        secs['sources_extra'] = [dict(url=un(u), label=un(l)) for u, l in src if 'timeout.com' not in u]
        secs['sources_extra'] += [dict(url=None, label=un(x)) for x in re.findall(r'<li>(?!<a)(.*?)</li>', srcs)]
        cur['source_labels'] = {un(u): un(l) for u, l in src if 'timeout.com' in u}
        cur['sources_used'] = to_urls
        # the list exactly as on the page, in its order
        secs['sources_list'] = [dict(url=un(a.group(1)), label=un(a.group(2))) if a else dict(url=None, label=un(li))
                                for li in re.findall(r'<li>(.*?)</li>', srcs, re.S)
                                for a in [re.match(r'<a href="([^"]+)"[^>]*>(.*?)</a>$', li.strip(), re.S)]]
    cur['sections'] = secs

    # ---------------- sommaire as on the page (colours of the old pages mapped to the script's tokens)
    toc = {}
    for m in re.finditer(r'<li style="--toc-c:([^"]+)"><a href="#(\w+)">.*?<span class="toc-t">(.*?)</span>(?:<span class="toc-d">(.*?)</span>)?', hd, re.S):
        color = m.group(1)
        if color.startswith('var(--l-'):
            color = SEC_COLOR.get(m.group(2), 'var(--c-walk,var(--accent))')
        lv = re.match(r'var\(--(l-[\w-]+)\)$', color)
        if lv and lv.group(1) in var:
            color = var[lv.group(1)]  # old transit-line colour, written out
        toc[m.group(2)] = dict(color=color, label=un(m.group(3)), desc=un(m.group(4) or ''))
    # colours of the walk steps and agenda cards, as on the page
    cv = {}
    for name, pat in (('c-walk', r'\.wb-steps li::before\{[^}]*background:var\(--(l-[\w-]+)\)'), ('c-agenda', r'\.ag-day\{[^}]*border-top:4px solid var\(--(l-[\w-]+)\)')):
        m2 = re.search(pat, css)
        if m2 and m2.group(1) in var:
            cv[name] = var[m2.group(1)]
    if cv:
        cur['css_vars'] = cv
    cur['toc'] = toc
    cur['_doc'] = f'Imported from {os.path.basename(page)} on {dt.date.today():%d.%m.%Y} (ce_import.py); built by city_explorer.py since then.'
    save(trip.path('curation.json'), cur)

    # ---------------- trip.json: same Time Out lists and map frames
    cfg = trip.cfg
    cfg['timeout_lists'] = {'pinned': to_urls}
    m = load(maps_file, {}) if maps_file else {}
    for v in ('zoom', 'city'):
        mv = m.get(v) or {}
        if mv.get('lat'):
            cfg[f'map_{v}'] = [mv['lat'][0], mv['lon'][0], mv['lat'][1], mv['lon'][1]]
        elif mv.get('bbox'):
            cfg[f'map_{v}'] = mv['bbox']
        if mv.get('svg') and cfg.get(f'map_{v}'):  # reuse the old basemap: no Overpass call
            trip.save_data(f'map_{v}.json', dict(vw=mv.get('W') or mv.get('vw'), vh=mv.get('H') or mv.get('vh'), svg=mv['svg'], bbox=cfg[f'map_{v}']))
            log.append(f'fond de carte « {v} » repris de {os.path.basename(maps_file)}')
    save(trip.path('trip.json'), cfg)

    # ---------------- old basemaps (they carry the neighbourhood names) and pin order of the page
    if has('carte'):
        car = section('carte')
        for v in ('zoom', 'city'):
            m3 = re.search(r'<div class="mapinner" data-view="' + v + r'" style="aspect-ratio:(\d+)/(\d+)"[^>]*>(<svg class="basemap".*?</svg>)', car, re.S)
            if m3 and cfg.get(f'map_{v}') and not (maps_file and (load(maps_file, {}) or {}).get(v, {}).get('svg')):
                trip.save_data(f'map_{v}.json', dict(vw=int(m3.group(1)), vh=int(m3.group(2)), svg=m3.group(3), bbox=cfg[f'map_{v}']))
                log.append(f'fond de carte « {v} » repris de la page')
    cur['order'] = [k for k in REG if k != 'h1']
    # the pins exactly as drawn on the old page (position, order, label, off-map edge pins)
    if has('carte'):
        mp = {}
        for v in ('zoom', 'city'):
            m5 = re.search(r'<div class="mapinner" data-view="' + v + r'".*?</div>', section('carte'), re.S)
            mp[v] = [dict(id=pid, cls=cls, left=float(fx), top=float(fy), aria=un(ar), label=lab)
                     for cls, pid, fx, fy, ar, lab in re.findall(r'<button type="button" class="pin ([^"]*)" data-id="(\w+)" style="left:([\d.]+)%;top:([\d.]+)%" aria-label="([^"]*)"><span>(.*?)</span></button>', m5.group(0) if m5 else '')]
        cur['map_pins'] = mp
    save(trip.path('curation.json'), cur)

    # ---------------- Places cache from earlier lookups, matched on the Maps cid
    by_cid = {}
    for f in places_files:
        for k, v in (load(f, {}) or {}).items():
            v = v.get('result') if isinstance(v, dict) and 'result' in v else v
            if not v or not v.get('googleMapsUri'):
                continue
            cid = re.search(r'cid=(\d+)', v['googleMapsUri'])
            if cid and (cid.group(1) not in by_cid or v.get('regularOpeningHours')):
                by_cid[cid.group(1)] = v
    cache = trip.data('places.json', {}) or {}
    import math

    def unproject(view, fx, fy):
        S, W, N, E = cfg[f'map_{view}']
        merc = lambda la, lo: ((lo + 180) / 360, (1 - math.log(math.tan(math.radians(la)) + 1 / math.cos(math.radians(la))) / math.pi) / 2)
        x0, y0 = merc(N, W)
        x1, y1 = merc(S, E)
        x, y = x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)
        lng = x * 360 - 180
        lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))
        return lat, lng
    pos = {}
    if has('carte') and cfg.get('map_zoom'):
        for v in ('city', 'zoom'):  # zoom last: the more precise one wins
            m4 = re.search(r'<div class="mapinner" data-view="' + v + r'".*?</div>', section('carte'), re.S)
            for pid, fx, fy in re.findall(r'data-id="(\w+)" style="left:([\d.]+)%;top:([\d.]+)%"', m4.group(0) if m4 else ''):
                pos[pid] = unproject(v, float(fx) / 100, float(fy) / 100)
    for pid, r in REG.items():
        cid = re.search(r'cid=(\d+)', r.get('url', ''))
        v = by_cid.get(cid.group(1)) if cid else None
        if v and (pid == 'h1' or pid in places):
            cache[pid] = {'q': cur['hotel']['q'] if pid == 'h1' else places[pid]['q'], 'result': v}
        elif not cid and pid in places and pid in pos and places[pid].get('lat') is None:
            # placed on the old page without a Google match: keep its position, link and missing rating
            la, lo = pos[pid]
            places[pid].update(lat=round(la, 6), lng=round(lo, 6), url=r.get('url'), rating=None, reviews=0)
            log.append(f'{pid} {r["name"]} : position reprise de l\'ancienne carte (pas de fiche Google)')
    save(trip.path('curation.json'), cur)
    trip.save_data('places.json', cache)
    log.append(f"{len(places)} lieux, {len(cache)}/{len(REG)} déjà dans le cache Google, programme {len(secs.get('programme', {}).get('days', []))} j, "
               f"agenda {len(secs.get('agenda', {}).get('days', []))} j, sélection {len(secs.get('selection', {}).get('cards', []))} cartes, "
               f"nuits {len(nights['dates'])} ({len(nights['include'])} RA + {len(nights['extra'])} autres)")
    return log
