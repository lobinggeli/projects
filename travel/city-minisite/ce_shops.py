"""Shop Finder section of the city page, from the shop-scout results. Port of the NYC build_shops.py (12.11.2026).

  python3 city_explorer.py shops <slug>

Reads <trip>/shopping/shops.json (shop-scout output) and <trip>/shopping/config.json (what Claude writes for the
city: texts, map views, loops), writes <trip>/shopping/section.html, style.css and script.js, which `build` embeds.
Same look as the NYC v8 page: score /100 with marques/vibe/style bars, profile brands in blue, filter by reference
shop, district maps with numbered pins and shopping loops, brand stores (F) and « à voir » (V), itinerary, notes.

shops.json (shop-scout): {"shops": [{id, section: match|flagship|maybe, name, score, scoreBrands, scoreVibe,
  scoreStyle, ref ("Monsieur Alain" or "A / B"), brands [profile brands], otherBrands, vibe, style, price, area,
  address, lat, lng, rating, reviews, mapsUrl, web, verified, note, hoursSat, hoursSun, hoursMon…}],
  "itinerary": [{title, stops [ids], text}], "notes": [text], "sources": [{label, url}]}
config.json: {eyebrow, title, note, dna, summary [{b, span}], city_label, hotel_title, hotel_label,
  maps_note, main_note, flag_note, extra_note, route_note, nomatch, attr,
  hours [["Sam.", "hoursSat"], …], route_hours [["sam.", "hoursSat"], …], branches {"cuevagp": "cueva"},
  refs_order [...], strip ([", New York", …]), maps_only (true: keep shopping/verbatim/ and only add the maps),
  views [{id, title, sub, base: "zoom"|"city"|other map name, crop [S, W, N, E], areas [[name, lat, lng]],
          routes [["route-1", ["HOTEL", id, …]]], routelab [["route-1", "Boucle 1 · …"]], edge ["text", "css"]}]}
"""
import html
import json
import math
import os
import re

from ce_common import HERE, km as km_between, load

esc = lambda s: html.escape(str(s), quote=True)


def merc(lat, lng):
    return (lng + 180) / 360, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2


def build(trip, hotel, lang='fr'):
    d = trip.path('shopping')
    suf = '' if lang == 'fr' else f'.{lang}'
    # other languages: shops.<lang>.json / config.<lang>.json (translated text), written to section.<lang>.html
    S = load(os.path.join(d, f'shops{suf}.json')) or load(os.path.join(d, 'shops.json'))
    C = load(os.path.join(d, f'config{suf}.json'), {}) or load(os.path.join(d, 'config.json'), {}) or {}
    if not S:
        raise SystemExit(f'{d}/shops.json manquant : lance le shop-scout et enregistre son JSON.')
    shops = {x['id']: x for x in S['shops']}
    branches = C.get('branches', {})  # second shop of the same business: shown as « 1b » on the maps, line in the card
    city_label = C.get('city_label') or trip.cfg['city']
    strip = C.get('strip') or [', ' + trip.cfg['city']]

    for x in S['shops']:
        if x.get('distanceKm') is None:
            x['distanceKm'] = round(km_between(hotel, (x['lat'], x['lng'])), 1)
        x.setdefault('weightedRating', (x.get('reviews', 0) * x.get('rating', 0) + 50 * 4.3) / (x.get('reviews', 0) + 50))
        x.setdefault('otherBrands', [])
        x.setdefault('brands', [])

    order = lambda xs: sorted(xs, key=lambda x: (-x['score'], -x['weightedRating']))
    matches = order([x for x in S['shops'] if x['section'] == 'match' and x['id'] not in branches])
    flags = order([x for x in S['shops'] if x['section'] == 'flagship'])
    extras = order([x for x in S['shops'] if x['section'] == 'maybe'])
    LABEL, KIND = {}, {}
    for i, x in enumerate(matches, 1):
        LABEL[x['id']], KIND[x['id']] = str(i), 'main'
    for b, main in branches.items():
        if main in LABEL:
            LABEL[b], KIND[b] = LABEL[main] + 'b', 'main'
    for i, x in enumerate(flags, 1):
        LABEL[x['id']], KIND[x['id']] = f'F{i}', 'flag'
    for i, x in enumerate(extras, 1):
        LABEL[x['id']], KIND[x['id']] = f'V{i}', 'extra'
    for x in S['shops']:
        if x.get('label'):
            LABEL[x['id']] = x['label']
    CARD = {x['id']: branches.get(x['id'], x['id']) for x in S['shops']}

    def hrs(h):
        if not h:
            return '?'
        if 'ferm' in h.lower():
            return 'fermé'
        return re.sub(r':00', '', h).replace(':', ' h ')

    def dist(x):
        dd = x['distanceKm']
        if dd <= 2.5:
            return f"{str(dd).replace('.', ',')} km · ~{round(dd * 1.3 / 5 * 60)} min à pied"
        return f"{str(dd).replace('.', ',')} km · métro ou Uber"

    def g(x):
        return f"{str(x['rating']).replace('.', ',')} ★ ({x['reviews']})"

    def refs(x):
        return [r.strip().replace('*', '') for r in re.split(r'\s*/\s*|\s+et\s+', x.get('ref') or '') if r.strip()]

    def addr(x):
        a = x['address']
        for w in strip:
            a = a.replace(w, '')
        return a

    HOURS = C.get('hours') or [['Sam.', 'hoursSat'], ['Dim.', 'hoursSun'], ['Lun.', 'hoursMon']]
    RHOURS = C.get('route_hours') or [['sam.', 'hoursSat'], ['dim.', 'hoursSun']]
    hours_line = lambda x: ' · '.join(f'{lab} {hrs(x.get(k))}' for lab, k in HOURS)

    # ---------------- maps
    def view_html(v):
        base = trip.data(f"map_{v.get('base', 'zoom')}.json")
        if not base:
            raise SystemExit(f"fond de carte data/map_{v.get('base', 'zoom')}.json manquant pour la vue {v['id']}")
        Sb, W, N, E = base['bbox']
        x0, y0 = merc(N, W)
        x1, y1 = merc(Sb, E)

        def proj(lat, lng):
            x, y = merc(lat, lng)
            return (x - x0) / (x1 - x0) * base['vw'], (y - y0) / (y1 - y0) * base['vh']
        s_, w_, n_, e_ = v['crop']
        xa, ya = proj(n_, w_)
        xb, yb = proj(s_, e_)
        vb = dict(x=xa, y=ya, w=xb - xa, h=yb - ya)
        inside = lambda p: vb['x'] <= p[0] <= vb['x'] + vb['w'] and vb['y'] <= p[1] <= vb['y'] + vb['h']
        pts = {}
        for x in S['shops']:
            p = proj(x['lat'], x['lng'])
            if inside(p) and x['id'] in LABEL:
                pts[x['id']] = p
        hp = proj(*hotel)
        # pins that touch are nudged apart
        dd = vb['w'] * 0.034
        rank = {'main': 0, 'flag': 1, 'extra': 2}
        ordr = sorted(pts, key=lambda k: (rank[KIND[k]], k))
        placed = {}
        if inside(hp):
            placed['HOTEL'] = hp
        cands = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1), (2, 0), (-2, 0), (0, 2), (0, -2)]
        for k in ordr:
            px, py = pts[k]
            for cx, cy in cands:
                c = (px + cx * dd, py + cy * dd)
                if all(math.hypot(c[0] - q[0], c[1] - q[1]) >= dd * 0.95 for q in placed.values()):
                    break
            placed[k] = c
        pct = lambda p: f"left:{(p[0] - vb['x']) / vb['w'] * 100:.2f}%;top:{(p[1] - vb['y']) / vb['h'] * 100:.2f}%"
        svg = (base['svg'].replace(f'viewBox="0 0 {base["vw"]} {base["vh"]}"', f'viewBox="{vb["x"]:.1f} {vb["y"]:.1f} {vb["w"]:.1f} {vb["h"]:.1f}"')
               .replace('preserveAspectRatio="xMidYMid meet"', 'preserveAspectRatio="xMidYMid slice"')
               .replace('class="basemap"', 'class="sf-basemap"').replace(' class="m-', ' class="sf-m-'))
        # names drawn into the basemap are sized for the whole map: too big once cropped; the view has its own labels
        svg = re.sub(r'<text\b.*?</text>', '', svg, flags=re.S)
        fs = vb['w'] / 48
        labels = ''.join(f'<text class="sf-area-label" x="{proj(a[1], a[2])[0]:.1f}" y="{proj(a[1], a[2])[1]:.1f}" style="font-size:{fs:.1f}px" text-anchor="middle">{esc(a[0])}</text>'
                         for a in v.get('areas', []))
        lines = ''
        for cls, stops in v.get('routes', []):
            ps = [p for p in (hp if k == 'HOTEL' else pts.get(k) for k in stops) if p]
            if len(ps) > 1:
                lines += f'<polyline class="sf-route-line sf-{cls}" style="stroke-width:{vb["w"] / 300:.2f}" points="{" ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in ps)}"/>'
        overlay = f'<svg class="sf-overlay" viewBox="{vb["x"]:.1f} {vb["y"]:.1f} {vb["w"]:.1f} {vb["h"]:.1f}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{lines}{labels}</svg>'
        pins = ''
        if 'HOTEL' in placed:
            pins += (f'<span class="sf-pin sf-hotel" style="{pct(placed["HOTEL"])}" title="{esc(C.get("hotel_title", ""))}"><span>★</span>'
                     f'<span class="sf-tip">{esc(C.get("hotel_label", "Ton hôtel"))}</span></span>')
        for k in ordr:
            x, kind = shops[k], KIND[k]
            cls = '' if kind == 'main' else f' sf-{kind}'
            pins += (f'<button type="button" class="sf-pin{cls}" data-shop="{CARD[k]}" style="{pct(placed[k])}" aria-label="{esc(LABEL[k])} : {esc(x["name"])}">'
                     f'<span>{esc(LABEL[k])}</span><span class="sf-tip">{esc(x["name"])}</span></button>')
        edge = f'<span class="sf-edge" style="{v["edge"][1]};right:auto;transform:none">{esc(v["edge"][0])}</span>' if v.get('edge') else ''
        items = ''
        for k in sorted(ordr, key=lambda k: (rank[KIND[k]], int(re.sub(r'\D', '', LABEL[k]) or 0), LABEL[k])):
            x, kind = shops[k], KIND[k]
            sub = x.get('legend_sub') or (f"{x['score']}/100 · le {x.get('ref', '')}" if kind == 'main' else ('boutique de la marque' if kind == 'flag' else f"{x['score']}/100 · à voir"))
            kc = '' if kind == 'main' else f' sf-{kind}'
            items += (f'<li><button type="button" data-shop="{CARD[k]}"><span class="sf-key{kc}">{esc(LABEL[k])}</span>'
                      f'<span>{esc(x["name"])}<small>{esc(sub)}</small></span></button></li>')
        rl = ''.join(f'<div class="sf-line"><i style="color:var(--{"selvedge" if c == "route-1" else "indigo"})"></i>{esc(t)}</div>' for c, t in v.get('routelab', []))
        return (f'<div>\n  <h4 class="sf-map-title">{esc(v["title"])} <span>{esc(v.get("sub", ""))}</span></h4>\n  <div class="sf-mapgrid">\n'
                f'    <div class="sf-mapwrap"><div class="sf-map" id="map-{v["id"]}">{svg}{overlay}{pins}{edge}</div></div>\n'
                f'    <aside class="sf-legend" aria-label="Légende {esc(v["title"])}"><div><h4>Sur cette carte</h4><ul>{items}</ul></div>{rl}</aside>\n'
                f'  </div>\n</div>')

    MAPS = '\n'.join(view_html(v) for v in C.get('views', []))
    map_block = ('\n  <section aria-labelledby="h-map">\n    <div class="sf-section-head">\n      <h3 id="h-map">Cartes</h3>\n      <p>'
                 + C.get('maps_note', 'Chiffres = meilleures correspondances, F = boutiques de marque, V = à voir. Clique sur un point pour aller à la fiche. Les points qui se touchent sont légèrement décalés.')
                 + f'</p>\n    </div>\n    <div class="sf-maps">\n{MAPS}\n    </div>\n    <p class="sf-attr">'
                 + C.get('attr', 'Fonds de carte dessinés à partir des données © OpenStreetMap contributors (ODbL). Positions : Google Maps.') + '</p>\n  </section>\n') if MAPS else ''
    if C.get('maps_only'):
        vb = os.path.join(d, 'verbatim', f'section{suf}.html')
        base = open(vb if os.path.exists(vb) else os.path.join(d, 'verbatim', 'section.html'), encoding='utf-8').read()
        i = base.index('</div>', base.index('<div class="sechead">')) + len('</div>\n')
        with open(os.path.join(d, f'section{suf}.html'), 'w', encoding='utf-8') as f:
            f.write(base[:i] + map_block + '\n' + base[i:])
        for name in ('style.css', 'script.js'):
            with open(os.path.join(d, 'verbatim', name), encoding='utf-8') as src, open(os.path.join(d, name), 'w', encoding='utf-8') as dst:
                dst.write(src.read())
        return f'Shop Finder gardé tel quel, {len(C.get("views", []))} cartes de quartier ajoutées'

    # ---------------- cards
    def bar(label, v, mx):
        return f'<div class="sf-bar"><span><span>{label}</span><span>{v}/{mx}</span></span><i><b style="width:{round(v / mx * 100)}%"></b></i></div>'
    cards = []
    for i, x in enumerate(matches, 1):
        rf = refs(x)
        low = ' sf-warn' if x['rating'] < 4.0 or x['reviews'] < 30 else ''
        extra = ''
        for b, main in branches.items():
            if main == x['id'] and b in shops:
                gp = shops[b]
                where = gp.get('branch_area') or re.split(r'[ (]', gp.get('area', ''))[0]
                extra += f'\n    <p class="sf-why">2e boutique à {esc(where)}, {esc(addr(gp))} (point {LABEL[b]}) : {g(gp)}, {hours_line(gp)}.</p>'
        bars = (bar('Marques', x['scoreBrands'], 50) + bar('Vibe', x['scoreVibe'], 25) + bar('Style', x['scoreStyle'], 25)) if x.get('scoreBrands') is not None else ''
        cards.append(f'''<article class="sf-tag" id="shop-{x['id']}" data-refs="{esc('|'.join(rf))}">
  <div class="sf-score"><div class="sf-hole" aria-hidden="true"></div><div class="sf-rank">#{i}</div><div class="sf-num">{x['score']}</div><div class="sf-of">/100</div></div>
  <div class="sf-body">
    <div class="sf-title-row"><h4>{esc(x['name'])}</h4><span class="sf-ref">le <em>{esc(x.get('ref', ''))}</em> de {esc(city_label)}</span></div>
    <div class="sf-meta"><span>{esc(x.get('area', ''))} · {esc(addr(x))}</span><span>{dist(x)}</span><span class="sf-g{low}">{g(x)}</span></div>
    <div class="sf-bars">{bars}</div>
    <div class="sf-brands">{''.join(f'<span class="sf-chip sf-match">{esc(b)}</span>' for b in x['brands'])}{''.join(f'<span class="sf-chip">{esc(b)}</span>' for b in x['otherBrands'])}</div>
    <p class="sf-why">{esc(x.get('style', ''))} {esc(x.get('vibe', ''))}</p>{extra}
    <div class="sf-meta"><span>{hours_line(x)}</span><span>{esc(x.get('price', ''))}</span></div>
    {f'<p class="sf-why sf-note">{esc(x["note"])}</p>' if x.get('note') else ''}
    <div class="sf-links">{f'<a href="{esc(x["web"])}" target="_blank" rel="noopener">Site</a>' if x.get('web') else ''}<a href="{esc(x.get('mapsUrl', ''))}" target="_blank" rel="noopener">Google Maps</a><span class="sf-src">{esc(x.get('verified', ''))}</span></div>
  </div>
</article>''')
    TAGS = '\n'.join(cards)

    def mini(x, kind):
        lab = LABEL[x['id']]
        head = f'{esc(x["name"])} <span class="sf-src">· {lab}{" · " + str(x["score"]) + "/100 · " + esc(x.get("ref", "")) if kind == "extra" else ""}</span>'
        brands = ', '.join(x['brands'] + x['otherBrands'][:3])
        low = ' class="sf-warn"' if x['rating'] < 4.0 or x['reviews'] < 30 else ''
        site = f'<a href="{esc(x["web"])}" target="_blank" rel="noopener">Site</a>' if x.get('web') else ''
        return (f'<div class="sf-mini" id="shop-{x["id"]}"><h4>{head}</h4>\n<p><b>{esc(brands)}</b></p>\n'
                f'<p>{esc(x.get("area", ""))} · {esc(addr(x))} · {dist(x)}</p>\n<p><span{low}>{g(x)}</span> · {hours_line(x)}</p>\n'
                f'<p>{esc(x.get("note") or x.get("vibe", ""))}</p>\n'
                f'<div class="sf-links"><a href="{esc(x.get("mapsUrl", ""))}" target="_blank" rel="noopener">Google Maps</a>{site}</div></div>')
    FLAGS = '\n'.join(mini(x, 'flag') for x in flags)
    EXTRAS = '\n'.join(mini(x, 'extra') for x in extras)

    legs = []
    for it in S.get('itinerary', []):
        lis = ''.join(f'<li><button type="button" class="sf-stop" data-shop="{CARD[k]}">{esc(shops[k]["name"])}</button>, {esc(addr(shops[k]))} '
                      f'<span class="sf-src">· {" · ".join(f"{lab} {hrs(shops[k].get(key))}" for lab, key in RHOURS)}</span></li>' for k in it['stops'] if k in shops)
        legs.append(f'<div class="sf-leg"><h4>{esc(it["title"])}</h4><ol>{lis}</ol><p>{esc(it.get("text", ""))}</p></div>')
    ROUTE = '\n'.join(legs)
    NOTES = ''.join(f'<p>{esc(n)}</p>' for n in S.get('notes', []))
    SOURCES = ', '.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["label"])}</a>' for s in S.get('sources', []))
    ro = C.get('refs_order') or ['Royalcheese', 'Monsieur Alain', 'WP Store', 'Slowear', 'Huckberry', 'END.', 'Osklen']
    REFS = ['Tous'] + sorted({r for x in matches for r in refs(x)}, key=lambda r: ro.index(r) if r in ro else 99)

    summary = ''.join(f'\n      <div><b>{s_["b"]}</b><span>{s_["span"]}</span></div>' for s_ in C.get('summary', []))

    def head(hid, title, note):
        return f'    <div class="sf-section-head">\n      <h3 id="{hid}">{title}</h3>\n      <p>{note}</p>\n    </div>\n'
    section = (f'<section id="shopping" class="sf">\n  <div class="sechead">\n    <p class="eyebrow">{C.get("eyebrow", "Shop finder")}</p>\n'
               f'    <h2>{C.get("title", "Les boutiques pour ton style")}</h2>\n    <p class="note">{C.get("note", "")}</p>\n  </div>\n'
               + (f'  <p class="sf-dna">{C["dna"]}</p>\n' if C.get('dna') else '')
               + (f'  <div class="sf-summary">{summary}\n    </div>\n' if summary else '')
               + ('\n' + map_block if map_block else '')
               + '\n  <section aria-labelledby="h-main">\n' + head('h-main', 'Meilleures correspondances', C.get('main_note', 'Score sur 100 : marques 50, vibe 25, style 25. Les marques en bleu sont dans ton profil. Note Google en orange : moins de 4,0 ou moins de 30 avis.'))
               + '    <div class="sf-filters" id="filters" role="group" aria-label="Filtrer par shop de référence"></div>\n'
               + f'    <div class="sf-tags" id="tags" style="margin-top:14px">\n{TAGS}\n</div>\n'
               + f'    <p class="sf-dna" id="nomatch" hidden>{C.get("nomatch", "Aucune boutique à 50 ou plus pour ce shop de référence. Regarde les boutiques de marque plus bas.")}</p>\n  </section>\n'
               + (('\n  <section aria-labelledby="h-flag">\n' + head('h-flag', C.get('flag_title', 'Boutiques des marques de ton profil'), C.get('flag_note', f'Magasins d\'une seule marque (F1 à F{len(flags)}), classés selon la même grille, à titre indicatif.'))
                   + f'    <div class="sf-grid2">\n{FLAGS}\n</div>\n  </section>\n') if flags else '')
               + (('\n  <section aria-labelledby="h-extra">\n' + head('h-extra', C.get('extra_title', 'À voir si tu as le temps'), C.get('extra_note', 'Score 35 à 49 : un seul point commun, ou une seule marque.'))
                   + f'    <div class="sf-grid2">\n{EXTRAS}\n</div>\n  </section>\n') if extras else '')
               + (('\n  <section aria-labelledby="h-route">\n' + head('h-route', C.get('route_title', 'Itinéraire'), C.get('route_note', ''))
                   + f'    <div class="sf-route">\n{ROUTE}\n</div>\n  </section>\n') if legs else '')
               + f'\n  <div class="sf-notes">\n{NOTES}\n    <p>Sources : {SOURCES}.</p>\n  </div>\n\n</section>')
    css = open(os.path.join(HERE, 'template', 'shopfinder.css'), encoding='utf-8').read()
    js = (open(os.path.join(HERE, 'template', 'shopfinder.js'), encoding='utf-8').read()
          .replace('__REFS__', json.dumps(REFS, ensure_ascii=False)).replace('__KEY__', json.dumps(f'sf-{trip.slug}-ref')))
    for name, text in ((f'section{suf}.html', section), ('style.css', css), ('script.js', js)):
        with open(os.path.join(d, name), 'w', encoding='utf-8') as f:
            f.write(text)
    return f'Shop Finder : {len(matches)} correspondances, {len(flags)} boutiques de marque, {len(extras)} à voir, {len(C.get("views", []))} cartes, {len(legs)} boucles'
