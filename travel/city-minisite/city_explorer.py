#!/usr/bin/env python3
"""City explorer: the « check pour une ville » page, for any city, in the FORMAT.md format.

The script does everything mechanical; Claude writes curation.json (programme, sélection, why lines) in between.

  python3 city_explorer.py new <slug> --city "New York" --from 2026-11-21 --to 2026-11-23 --hotel "citizenM New York Bowery, 189 Bowery"
  python3 city_explorer.py probe <slug>         check every source URL for this city (Time Out, RA, ArtRabbit…)
  python3 city_explorer.py collect <slug>       Time Out, Resident Advisor, ArtRabbit, GalleriesNow, Secret, DICE, Luma
  python3 city_explorer.py candidates <slug>    digest of what was collected, to write curation.json from
  python3 city_explorer.py places <slug>        Google ratings, hours, positions for every place in curation.json
  python3 city_explorer.py maps <slug>          OSM basemaps (around the hotel / whole city)
  python3 city_explorer.py shops <slug>         Shop Finder section from the shop-scout JSON (shopping/shops.json + config.json)
  python3 city_explorer.py build <slug> [--lang en]   the page: out/index.html (artifact) and out/preview.html (local);
                                                 --lang en reads curation.en.json and writes out/index.en.html
  python3 city_explorer.py check <slug>         Playwright at 1440/1024/390 px, light and dark
  python3 city_explorer.py gmaps <slug> [--queue] [--results res.txt] [--mark LIST --keys a,b] [--todo] [--all-hotels]
                                                 Google Maps lists per theme (« NYC · Restos »…): out/gmaps_lists.json;
                                                 Claude fills them in Chrome with --queue (template/gmaps_fill.js),
                                                 then --results records what is saved (ce_gmaps.py)
  python3 city_explorer.py all <slug>           places + maps + build + check
  python3 city_explorer.py public <slug> [--out f]  copy to share, without « À vérifier » nor e-mail lines (only when he asks)
  python3 city_explorer.py import <slug> --page old.html [--places a.json] [--shops shops.json] [--maps maps.json]
                                                 bring a page built before the script into the trip (NYC v8, DC v2)
  python3 city_explorer.py status <slug>
  python3 city_explorer.py log "what changed" --quote "his words" --where "ce_render.py selection()"
                                                 record an improvement in AMELIORATIONS.md (do it for every change he asks for)

Trips live in personal/travel/city-explorer/<slug>/ (git-ignored: dates, hotel and e-mail findings are private).
--root <dir> puts a trip elsewhere (tests).
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ce_common import HERE, TRIPS, UA, Trip, km, load, save  # noqa: E402

VENV_PY = os.path.join(HERE, '.venv', 'bin', 'python')


def registry():
    return load(os.path.join(HERE, 'sources.json'))


def find_city(name):
    reg = registry()['cities']
    key = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    if key in reg:
        return key, reg[key]
    for k, v in reg.items():
        if v['name'].lower() == name.lower():
            return k, v
    return key, None


# ---------------------------------------------------------------- commands

def cmd_new(a):
    d = os.path.join(a.root or TRIPS, a.slug)
    if os.path.exists(os.path.join(d, 'trip.json')) and not a.force:
        sys.exit(f'{d} existe déjà (--force pour écraser trip.json).')
    key, known = find_city(a.city)
    cfg = dict(known or {'name': a.city})
    cfg.pop('_checked', None)
    cfg['city'] = cfg.pop('name')
    cfg['city_key'] = key
    cfg['dates'] = {'from': getattr(a, 'from'), 'to': a.to}
    cfg['hotel'] = a.hotel
    cfg['created'] = dt.date.today().isoformat()
    save(os.path.join(d, 'trip.json'), cfg)
    if not os.path.exists(os.path.join(d, 'curation.json')):
        save(os.path.join(d, 'curation.json'), {
            '_doc': 'Written by Claude after « candidates ». Schema: FORMAT.md, « curation.json ». Ids: r = restos, b = bars, n = sorties/expos/pop-ups, c = clubs, s = shops.',
            'title': '', 'lede': '', 'hotel': {'q': a.hotel, 'meta': ''}, 'alerts': [], 'lines': {},
            'places': {}, 'nights': {'calendar': [], 'include': [], 'auto_top': 6},
            'sections': {'programme': {'days': []}, 'selection': {'cards': [], 'notes': []}, 'walks': [],
                         'pratique': {'tips': []}, 'limites': [], 'sources_extra': []}})
    print(f'Voyage créé : {d}')
    print('Ville connue dans sources.json' if known else 'Ville NOUVELLE : lance « probe » puis complète trip.json (Time Out, ArtRabbit, Secret…)')
    print(f'Suite : probe → collect → candidates → (curation.json) → all')


def guesses(cfg):
    """Settings to try for a city not yet in sources.json."""
    c = cfg['city']
    slug = re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-')
    g = {}
    if not cfg.get('timeout'):
        g['timeout'] = [f'https://www.timeout.com/{slug.replace("-", "")}', f'https://www.timeout.com/{slug}']
    if not cfg.get('luma'):
        g['luma'] = [slug.replace('-', ''), slug]
    if not cfg.get('fever'):
        g['fever'] = [slug]
    if not cfg.get('infatuation'):
        g['infatuation'] = [slug]
    return g


def head_ok(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            final = r.geturl()
            return r.status == 200 and final.rstrip('/').lower() == url.rstrip('/').lower(), final
    except Exception as e:
        return False, str(e)[:80]


def cmd_probe(a):
    t = Trip(a.slug, a.root)
    cfg = t.cfg
    for k, opts in guesses(cfg).items():
        for o in opts:
            url = {'timeout': o, 'luma': f'https://luma.com/{o}', 'fever': f'https://feverup.com/en/{o}', 'infatuation': f'https://www.theinfatuation.com/{o}'}[k]
            ok, final = head_ok(url)
            if ok:
                cfg[k] = o
                print(f'  trouvé {k} = {o}')
                break
        else:
            print(f'  pas trouvé : {k}')
    if not cfg.get('ra_area'):
        from ce_collect import ra_area
        hits = ra_area(cfg['city'])
        if hits:
            h = hits[0]
            cfg['ra_area'], cfg['ra_url'] = int(h['id']), f"{h['country']['urlCode'].lower()}/{h['urlName']}"
            print(f"  RA : {h['name']} (zone {h['id']}) — autres : {', '.join(x['name'] for x in hits[1:4])}")
    checks = {
        'timeout': cfg.get('timeout'),
        'artrabbit': cfg.get('artrabbit') and f"https://www.artrabbit.com/all-listings/{cfg['artrabbit']}",
        'galleriesnow': cfg.get('galleriesnow') and f"https://www.galleriesnow.net/exhibitions/{cfg['galleriesnow']}",
        'secret': cfg.get('secret') and cfg['secret'].rstrip('/') + '/wp-json/wp/v2/posts?per_page=1',
        'dice': cfg.get('dice'), 'luma': cfg.get('luma') and f"https://luma.com/{cfg['luma']}",
        'eater': cfg.get('eater'),
    }
    for k, url in checks.items():
        if not url:
            print(f'  —  {k:12} non réglé')
            continue
        ok, final = head_ok(url)
        print(f"  {'OK' if ok else 'KO'}  {k:12} {url}" + ('' if ok else f'  → {final}'))
    save(t.path('trip.json'), cfg)


def cmd_collect(a):
    from ce_collect import collect
    t = Trip(a.slug, a.root)
    for line in collect(t, a.only.split(',') if a.only else None):
        print(' ', line)
    save(t.path('trip.json'), t.cfg)  # RA area found on the way


def hotel_pos(t):
    h = ((t.data('places.json', {}) or {}).get('h1') or {}).get('result')
    return (h['location']['latitude'], h['location']['longitude']) if h else None


def cmd_candidates(a):
    from ce_collect import candidates
    t = Trip(a.slug, a.root)
    txt = candidates(t, hotel_pos(t))
    p = t.path('data', 'candidates.txt')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(txt)
    print(txt if a.print else f'{p} ({len(txt.splitlines())} lignes)')


def wanted_places(t):
    from ce_render import auto_clubs
    cur = t.curation()
    w = {'h1': (cur.get('hotel') or {}).get('q') or t.cfg['hotel']}
    for pid, p in (cur.get('places') or {}).items():
        if pid == 'h1' or p.get('lat') is not None:
            continue
        w[pid] = p.get('q') or f"{p['name']}, {t.cfg['city']}"
    return w, auto_clubs


def cmd_places(a):
    from ce_places import refresh
    t = Trip(a.slug, a.root)
    w, auto_clubs = wanted_places(t)
    cache, n = refresh(t, w, a.refresh)
    # club venues of the nights shown, once the hotel is known
    extra = {cid: q for cid, name, q, ra in auto_clubs(t, t.curation())}
    if extra:
        cache, m = refresh(t, extra, a.refresh)
        n += m
    print(f'places : {n} requêtes Google, {len(cache)} lieux en cache')


def bboxes(t):
    """Zoom = the hotel's neighbourhood, city = every place (far-away ones such as airports left out)."""
    cfg = t.cfg
    if cfg.get('map_zoom') and cfg.get('map_city'):
        return cfg['map_zoom'], cfg['map_city']
    cache = t.data('places.json', {}) or {}
    hotel = hotel_pos(t)
    pts = []
    for pid, v in cache.items():
        r = v.get('result') or {}
        if r.get('location'):
            pts.append((r['location']['latitude'], r['location']['longitude']))
    cur = t.curation()
    for p in (cur.get('places') or {}).values():
        if p.get('lat') is not None:
            pts.append((p['lat'], p['lng']))
    zk, ck = cfg.get('zoom_km', 2.0), cfg.get('city_max_km', 20)

    def box(points, margin_km, min_half_km):
        la = [p[0] for p in points] + [hotel[0]]
        lo = [p[1] for p in points] + [hotel[1]]
        dlat = 1 / 111.0
        dlng = 1 / (111.0 * max(0.2, abs(math.cos(math.radians(hotel[0])))))
        S, N = min(la) - margin_km * dlat, max(la) + margin_km * dlat
        W, E = min(lo) - margin_km * dlng, max(lo) + margin_km * dlng
        S, N = min(S, hotel[0] - min_half_km * dlat), max(N, hotel[0] + min_half_km * dlat)
        W, E = min(W, hotel[1] - min_half_km * dlng), max(E, hotel[1] + min_half_km * dlng)
        return [round(S, 4), round(W, 4), round(N, 4), round(E, 4)]
    near = [p for p in pts if km(hotel, p) <= zk]
    city = [p for p in pts if km(hotel, p) <= ck]
    return cfg.get('map_zoom') or box(near, 0.25, 1.2), cfg.get('map_city') or box(city, 0.8, 3.0)


def cmd_maps(a):
    t = Trip(a.slug, a.root)
    if not os.path.exists(VENV_PY):
        sys.exit(f'Il manque le venv : python3 -m venv {HERE}/.venv && {HERE}/.venv/bin/pip install shapely')
    if not hotel_pos(t):
        sys.exit('Lance « places » avant « maps » (il faut la position de l\'hôtel).')
    z, c = bboxes(t)
    for view, bb in (('zoom', z), ('city', c)):
        subprocess.run([VENV_PY, os.path.join(HERE, 'ce_map.py'), t.dir, view, *map(str, bb)], check=True)


# same skeleton as the artifact host adds (safe-area padding, body margin), so local previews and public copies match
PREVIEW = ('<!doctype html>\n<html lang="fr">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
           '<style>html{color-scheme:light}:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
           'body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>\n')


def lang_of(a):
    import ce_common
    lang = getattr(a, 'lang', None) or 'fr'
    ce_common.set_lang(lang)
    return lang, ('' if lang == 'fr' else f'.{lang}')


def cmd_build(a):
    from ce_render import BuildError, Page
    from ce_i18n import leftovers, localize
    lang, suf = lang_of(a)
    t = Trip(a.slug, a.root)
    try:
        pg = Page(t, lang=lang)
        page, toc = pg.build()
    except BuildError as e:
        sys.exit(f'build arrêté : {e}')
    os.makedirs(t.path('out'), exist_ok=True)
    raw, out = t.path('out', f'page_raw{suf}.html'), t.path('out', f'index{suf}.html')
    with open(raw, 'w', encoding='utf-8') as f:
        f.write(page)
    save(t.path('out', f'toc{suf}.json'), toc)
    subprocess.run([sys.executable, os.path.join(HERE, 'add_sommaire.py'), raw, out, t.path('out', f'toc{suf}.json')], check=True)
    final = localize(open(out, encoding='utf-8').read(), lang)
    with open(out, 'w', encoding='utf-8') as f:
        f.write(final)
    if lang != 'fr':
        left = leftovers(final)
        if left:
            print('  mots français restés dans la page :', ', '.join(left))
    # local preview: the artifact host adds the document skeleton, a browser needs it
    i = final.index('<div class="wrap">') if '<!--sommaire:bar-->' not in final else final.index('<!--sommaire:bar-->')
    prev = PREVIEW + final[:i] + '</head>\n<body>\n' + final[i:] + '\n</body>\n</html>\n'
    with open(t.path('out', f'preview{suf}.html'), 'w', encoding='utf-8') as f:
        f.write(prev.replace('<html lang="fr">', f'<html lang="{lang}">'))
    size = len(final.encode())
    print(f"page : {out} ({size / 1e6:.2f} Mo, {len(pg.reg)} lieux, {len(toc)} sections)")
    if size > 15e6:
        print('  ATTENTION : plus de 15 Mo, la limite des artifacts est 16 Mo')
    for w in pg.warn:
        print('  à voir :', w)


def cmd_public(a):
    """Copy to share (only when he asks): same page without the « À vérifier » box nor anything from his e-mails,
    as a full HTML document for GitHub Pages. Push only that folder (FORMAT.md, « Sharing »)."""
    from ce_render import BuildError, Page
    from ce_i18n import localize
    lang, suf = lang_of(a)
    t = Trip(a.slug, a.root)
    try:
        page, toc = Page(t, public=True, lang=lang).build()
    except BuildError as e:
        sys.exit(f'build arrêté : {e}')
    raw = t.path('out', f'public_raw{suf}.html')
    with open(raw, 'w', encoding='utf-8') as f:
        f.write(page)
    save(t.path('out', f'toc_public{suf}.json'), toc)
    tmp = t.path('out', f'public_body{suf}.html')
    subprocess.run([sys.executable, os.path.join(HERE, 'add_sommaire.py'), raw, tmp, t.path('out', f'toc_public{suf}.json')], check=True)
    s = localize(open(tmp, encoding='utf-8').read(), lang)
    i = s.index('<!--sommaire:bar-->')
    out = (PREVIEW + s[:i] + '</head>\n<body>\n' + s[i:] + '\n</body>\n</html>\n').replace('<html lang="fr">', f'<html lang="{lang}">')
    for bad in ('class="alerts"', 'tes e-mails', 'your e-mails', 'gmail', 'déjà réservé', 'already booked', '[[private'):
        if bad in out.lower():
            sys.exit(f'copie publique refusée : « {bad} » est encore dans la page (entoure-le de [[private:…]] dans la curation)')
    dst = a.out or t.path('out', f'public{suf}.html')
    with open(dst, 'w', encoding='utf-8') as f:
        f.write(out)
    print(f'copie publique : {dst} ({len(out) // 1024} Ko)')


def cmd_import(a):
    """Bring a page built before the script into this trip (curation.json, Places cache, map frames)."""
    from ce_import import run
    t = Trip(a.slug, a.root)
    files = [x for x in (a.places or '').split(',') if x]
    for line in run(t, a.page, files, a.shops, a.maps):
        print(' ', line)
    print('Suite : places → maps → build → check (ou « all »)')


def cmd_shops(a):
    """Shop Finder section from shopping/shops.json (shop-scout) + shopping/config.json; `build` embeds it."""
    from ce_shops import build
    lang, suf = lang_of(a)
    t = Trip(a.slug, a.root)
    h = hotel_pos(t)
    if not h:
        sys.exit('Lance « places » avant « shops » (il faut la position de l\'hôtel).')
    print(build(t, h, lang))
    cur = t.curation(lang)
    sec = cur.setdefault('sections', {}).setdefault('shopping', {})
    if sec.get('embed') != 'shopping':
        sec['embed'] = 'shopping'
        save(t.path('curation.json' if lang == 'fr' else f'curation.{lang}.json'), cur)


def cmd_hotels(a):
    """Hotel search (18.11.2026): Time Out hotel lists + Booking.com pages saved from Chrome + Google, see ce_hotels.py.
    The search is kept in trip.json « hotel_search », so later runs need only the slug."""
    from ce_hotels import booking_urls, run
    t = Trip(a.slug, a.root)
    s = dict(t.cfg.get('hotel_search') or {})
    for k, v in (('checkin', a.checkin), ('checkout', a.checkout), ('budget', a.budget), ('adults', a.adults),
                 ('currency', a.currency), ('district', a.district), ('max_km', a.max_km)):
        if v is not None:
            s[k] = v
    if a.area:
        s['areas'] = [x.strip() for x in a.area.split(',') if x.strip()]
    s.setdefault('adults', 2)
    s.setdefault('currency', 'USD')
    s['city'] = t.cfg['city']
    missing = [k for k in ('areas', 'checkin', 'checkout', 'budget') if not s.get(k)]
    if missing:
        sys.exit('hotels : il manque ' + ', '.join('--' + m.rstrip('s') if m == 'areas' else '--' + m for m in missing))
    t.cfg['hotel_search'] = s
    save(t.path('trip.json'), t.cfg)
    os.makedirs(t.path('data', 'booking'), exist_ok=True)
    out, txt = run(t, s)
    print(txt if a.print else f"{t.path('data', 'hotels.txt')} ({len(out['rows'])} hôtels)")
    if not out['booking_files']:
        print("\nAucune page Booking dans data/booking/. Ouvre ces recherches dans Chrome, enregistre le texte de chaque page\n"
              "(get_page_text) dans data/booking/<nom>.txt, puis relance « hotels » :")
        for label, url in booking_urls(s):
            print(f'  {label} : {url}')


def cmd_gmaps(a):
    """Google Maps saved lists per theme (18.11.2026), see ce_gmaps.py."""
    from ce_gmaps import extra, lists, mark, refresh_types, todo, unmark
    t = Trip(a.slug, a.root)
    if a.mark:
        n = mark(t, a.mark, [k for k in (a.keys or '').split(',') if k])
        print(f'{a.mark} : {n} adresses enregistrées')
        return
    refresh_types(t)
    ls = lists(t, a.all_hotels)
    save(t.path('out', 'gmaps_lists.json'), ls)
    rest, gone = todo(t, ls), extra(t, ls)
    if a.todo:
        print(json.dumps([{'list': n, **it} for n, it in rest] + [{'list': n, 'cid': k, 'remove': True} for n, k in gone], ensure_ascii=False))
        return
    if a.queue:  # the script to run in Chrome on a google.com/maps page (template/gmaps_fill.js): additions, then removals
        js = open(os.path.join(HERE, 'template', 'gmaps_fill.js'), encoding='utf-8').read()
        q = [[n, it['cid']] for n, it in rest if it['cid']] + [[n, k, 1] for n, k in gone if k.isdigit()]
        print(js.replace('__QUEUE__', json.dumps(q, ensure_ascii=False)))
        return
    if a.results:  # localStorage.res copied from Chrome: OK|name|cid|list per line (RETIRE/ABSENT for removals)
        add, rem, bad = {}, {}, []
        for line in open(a.results, encoding='utf-8').read().splitlines():
            p = [x.strip() for x in line.split('|')]
            if len(p) >= 4 and p[0] in ('OK', 'DEJA'):
                add.setdefault(p[-1], []).append(p[2])
            elif len(p) >= 4 and p[0] in ('RETIRE', 'ABSENT'):
                rem.setdefault(p[-1], []).append(p[2])
            elif line.strip():
                bad.append(line.strip())
        for lst, keys in add.items():
            print(f'{lst} : {mark(t, lst, keys)} adresses enregistrées')
        for lst, keys in rem.items():
            print(f'{lst} : {len(keys)} retirées, {unmark(t, lst, keys)} restent')
        for b in bad:
            print('  à revoir :', b)
        rest, gone = todo(t, ls), extra(t, ls)
    for l in ls:
        left = sum(1 for n, _ in rest if n == l['name'])
        out = sum(1 for n, _ in gone if n == l['name'])
        print(f"  {l['emoji']} {l['name']:18} {len(l['items']):4} adresses, {left} à ajouter" + (f', {out} à retirer' if out else ''))
    print(f"{t.path('out', 'gmaps_lists.json')} : {sum(len(l['items']) for l in ls)} adresses, {len(rest)} à ajouter, {len(gone)} à retirer")


def cmd_check(a):
    lang, suf = lang_of(a)
    t = Trip(a.slug, a.root)
    r = subprocess.run(['/usr/bin/python3', os.path.join(HERE, 'ce_check.py'), t.path('out', f'preview{suf}.html'), t.path('checks' + suf.replace('.', '-'))])
    if r.returncode:
        sys.exit('contrôles : au moins un KO (voir checks/report.json et les captures)')


def cmd_all(a):
    cmd_places(a)
    cmd_maps(a)
    cmd_build(a)
    cmd_check(a)


def cmd_status(a):
    t = Trip(a.slug, a.root)
    print(f"{t.cfg['city']} · {t.cfg['dates']['from']} → {t.cfg['dates']['to']} · {t.dir}")
    for f in sorted(os.listdir(t.path('data'))) if os.path.isdir(t.path('data')) else []:
        d = t.data(f) if f.endswith('.json') else None
        n = len(d.get('items') or d.get('lists') or []) if isinstance(d, dict) else ''
        print(f"  data/{f:22} {dt.datetime.fromtimestamp(os.path.getmtime(t.path('data', f))):%d.%m %H:%M}  {n}")
    cur = t.curation()
    ids = list((cur.get('places') or {}))
    print('  curation :', ', '.join(f"{c} {sum(1 for i in ids if i.startswith(c))}" for c in 'rbncs'))
    if os.path.exists(t.path('out', 'index.html')):
        print(f"  page : out/index.html, {dt.datetime.fromtimestamp(os.path.getmtime(t.path('out', 'index.html'))):%d.%m %H:%M}")


def cmd_log(a):
    p = os.path.join(HERE, 'AMELIORATIONS.md')
    s = open(p, encoding='utf-8').read()
    today = dt.date.today().strftime('%d.%m.%Y')
    entry = f'\n- **{today}** {a.text}'
    if a.quote:
        entry += f' (« {a.quote} »)'
    if a.where:
        entry += f'\n  Où : {a.where}.'
    marker = '<!-- new entries above this line -->'
    s = s.replace(marker, entry.strip('\n') + '\n' + marker, 1) if marker in s else s + entry + '\n'
    open(p, 'w', encoding='utf-8').write(s)
    print('noté dans', p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)

    def add(name, fn, *extra):
        p = sub.add_parser(name)
        if name != 'log':
            p.add_argument('slug')
            p.add_argument('--root')
        for e in extra:
            e(p)
        p.set_defaults(fn=fn)
        return p
    add('new', cmd_new, lambda p: p.add_argument('--city', required=True), lambda p: p.add_argument('--from', required=True),
        lambda p: p.add_argument('--to', required=True), lambda p: p.add_argument('--hotel', required=True),
        lambda p: p.add_argument('--force', action='store_true'))
    add('probe', cmd_probe)
    add('collect', cmd_collect, lambda p: p.add_argument('--only', help='timeout,ra,artrabbit,galleriesnow,secret,dice,luma'))
    add('candidates', cmd_candidates, lambda p: p.add_argument('--print', action='store_true'))
    add('places', cmd_places, lambda p: p.add_argument('--refresh', action='store_true'))
    add('maps', cmd_maps)
    lang = lambda p: p.add_argument('--lang', default='fr', help='fr (default) or en: content from curation.<lang>.json')
    add('build', cmd_build, lang)
    add('check', cmd_check, lang)
    add('shops', cmd_shops, lang)
    add('hotels', cmd_hotels, lambda p: p.add_argument('--area', help='main area first, then neighbours: "SoHo,Tribeca,Nolita"'),
        lambda p: p.add_argument('--checkin'), lambda p: p.add_argument('--checkout'),
        lambda p: p.add_argument('--budget', type=int, help='per night'), lambda p: p.add_argument('--adults', type=int),
        lambda p: p.add_argument('--currency'), lambda p: p.add_argument('--district', help='wider Booking search, e.g. "Lower Manhattan, New York"'),
        lambda p: p.add_argument('--max-km', type=float, dest='max_km', help='rows kept within this distance of the area (default 2)'),
        lambda p: p.add_argument('--print', action='store_true'))
    add('import', cmd_import, lambda p: p.add_argument('--page', required=True), lambda p: p.add_argument('--places', help='a.json,b.json'),
        lambda p: p.add_argument('--shops'), lambda p: p.add_argument('--maps'))
    add('public', cmd_public, lambda p: p.add_argument('--out', help='ex. ~/Github/lobinggeli.github.io/projects/<ville>/index.html'), lang)
    add('gmaps', cmd_gmaps, lambda p: p.add_argument('--mark', help='list name, e.g. "NYC · Restos"'),
        lambda p: p.add_argument('--keys', help='cid (or url) of the places now saved, comma-separated'),
        lambda p: p.add_argument('--todo', action='store_true', help='JSON of what is not saved yet'),
        lambda p: p.add_argument('--queue', action='store_true', help='JS to paste in Chrome: routines + queue of what is left'),
        lambda p: p.add_argument('--results', help='file with localStorage.res from Chrome, marks the OK lines'),
        lambda p: p.add_argument('--all-hotels', action='store_true', dest='all_hotels',
                                 help='also the hotels of the « Hôtels » section (default: only the booked hotel)'))
    add('all', cmd_all, lambda p: p.add_argument('--refresh', action='store_true'))
    add('status', cmd_status)
    add('log', cmd_log, lambda p: p.add_argument('text'), lambda p: p.add_argument('--quote'), lambda p: p.add_argument('--where'))
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
