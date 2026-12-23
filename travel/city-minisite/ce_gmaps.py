"""Google Maps saved lists for a trip (18.11.2026): one list per theme, « NYC · Restos », « NYC · Bars »…

Google Maps cannot nest lists, so the « sub-lists » are one list per city and theme, with an emoji icon.
There is no API for saved lists: `city_explorer.py gmaps <slug>` writes out/gmaps_lists.json, and Claude fills
the lists in Chrome (one place page per address, « Enregistrer » → tick the list). What is already in a list is
kept in data/gmaps_saved.json, so a run can stop and resume.

Themes (every place on the page, except the permanently closed ones):
  Hôtels  h1, the booked hotel only (19.11.2026: « éviter de sauver tous les hotel par défaut, ça ne sert à rien »);
          the rows of the « Hôtels » section only with --all-hotels
  Restos  r…
  Bars    b… and the clubs c… of the « Soirées »
  Expos   n… (art, pop-ups, galleries of the agenda)
  Shops   s… and the Shop Finder (shopping/shops.json): clothes, or clothes + shoes (🛍️)
  Chaussures  the shoe-only shops (👞, 20.11.2026: « logo shoes pour chaussures only, et paquets dès que c'est
          chaussures + vêtements ou vêtement only »): Google types of the place have shoe_store and no other *_store,
          kept in data/gmaps_types.json; trip.json « gmaps_kind » {cid: "shoes"|"shops"} overrides.
"""
import re

from ce_common import load

THEMES = [  # key, list label, emoji, place-id prefixes
    ('hotels', 'Hôtels', '🛏️', 'h'),  # bed, 19.11.2026 (« change l'icone hotel »)
    ('restos', 'Restos', '🍽️', 'r'),
    ('bars', 'Bars', '🍸', 'bc'),
    ('expos', 'Expos', '🎨', 'n'),
    ('shops', 'Shops', '🛍️', 's'),
    ('shoes', 'Chaussures', '👞', ''),  # split out of the shops, see is_shoes()
]


def cid(url):
    m = re.search(r'[?&]cid=(\d+)', url or '')
    return m.group(1) if m else None


def short_name(trip):
    return trip.cfg.get('short') or trip.slug.split('-')[0].upper()


def lists(trip, all_hotels=False):
    """[{key, name, emoji, description, items [{id, name, url, cid}]}], in THEMES order."""
    cur = trip.curation()
    cache = trip.data('places.json', {}) or {}
    city = short_name(trip)
    out = {k: [] for k, *_ in THEMES}
    seen = {k: set() for k, *_ in THEMES}

    def add(theme, pid, name, url, status=None):
        if not url or status == 'CLOSED_PERMANENTLY':
            return
        key = cid(url) or url
        if key in seen[theme]:
            return
        seen[theme].add(key)
        out[theme].append({'id': pid, 'name': name, 'url': url, 'cid': cid(url)})

    def theme_of(pid):
        return next((k for k, _, _, pre in THEMES if pid[0] in pre), None)

    # every place of the page, in the page's order, then the auto clubs (only in the cache)
    ids = ['h1'] + [p for p in (cur.get('places') or {}) if p != 'h1'] + [p for p in cache if p not in (cur.get('places') or {}) and p != 'h1']
    for pid in ids:
        th = theme_of(pid)
        r = (cache.get(pid) or {}).get('result')
        if not th or not r:
            continue
        name = ((cur.get('places') or {}).get(pid) or {}).get('name') or r['displayName']['text']
        add(th, pid, name, r.get('googleMapsUri'), r.get('businessStatus'))

    hotels = {x['key']: x for x in (trip.data('hotels.json') or {}).get('rows') or []} if all_hotels else {}
    for x in ((cur.get('sections') or {}).get('hotels') or {}).get('rows') or []:
        h = hotels.get(x['key'])
        if h:
            add('hotels', 'hotel-' + h['key'], h['name'], h.get('maps'))

    for s in (load(trip.path('shopping', 'shops.json'), {}) or {}).get('shops') or []:
        add('shops', 'shop-' + str(s['id']), s['name'], s.get('mapsUrl'), s.get('businessStatus'))

    types = trip.data('gmaps_types.json', {}) or {}
    force = trip.cfg.get('gmaps_kind') or {}
    clothes = []
    for it in out['shops']:
        kind = force.get(it['cid']) or ('shoes' if is_shoes(types.get(it['cid']) or []) else 'shops')
        (out['shoes'] if kind == 'shoes' else clothes).append(it)
    out['shops'] = clothes

    title = (cur.get('page_title') or f'City Explorer {city}')
    return [{'key': k, 'name': f'{city} · {label}', 'emoji': emoji,
             'description': f'{title} · {label.lower()}',
             'items': out[k]} for k, label, emoji, _ in THEMES if out[k]]


def is_shoes(types):
    """Shoe shop only: its Google store types are shoe_store alone (Leffot, Alden, Viberg), not clothing + shoes."""
    st = {x for x in types if x.endswith('_store')}
    return bool(st) and st <= {'shoe_store'}


def refresh_types(trip, log=print):
    """Google types of every shop (Places text search, matched on the Maps cid), cached in data/gmaps_types.json."""
    from ce_places import _post, api_key
    cache = trip.data('gmaps_types.json', {}) or {}
    items = [it for l in lists(trip) if l['key'] in ('shops', 'shoes') for it in l['items'] if it['cid'] and it['cid'] not in cache]
    key = api_key() if items else None
    for it in items:
        r = _post('https://places.googleapis.com/v1/places:searchText', {'textQuery': f"{it['name']}, {trip.cfg['city']}", 'maxResultCount': 5},
                  key, 'places.primaryType,places.types,places.googleMapsUri')
        hit = next((p for p in r.get('places') or [] if f"cid={it['cid']}" in p.get('googleMapsUri', '')), None)
        cache[it['cid']] = (hit or {}).get('types') or []
        log(f"  {it['name'][:36]:36} {'chaussures' if is_shoes(cache[it['cid']]) else 'vêtements'}" + ('' if hit else ' (lieu Google introuvable : vêtements)'))
    if items:
        trip.save_data('gmaps_types.json', cache)
    return cache


def extra(trip, ls):
    """Saved earlier in a list but no longer meant for it (e.g. shoe shops moved out of Shops): [(list name, key)]."""
    done = trip.data('gmaps_saved.json', {}) or {}
    want = {l['name']: {it['cid'] or it['url'] for it in l['items']} for l in ls}
    return [(n, k) for n, ks in done.items() if n in want for k in ks if k not in want[n]]


def unmark(trip, list_name, keys):
    done = trip.data('gmaps_saved.json', {}) or {}
    done[list_name] = [k for k in done.get(list_name, []) if k not in set(keys)]
    trip.save_data('gmaps_saved.json', done)
    return len(done[list_name])


def todo(trip, ls):
    """What is not yet saved: [(list name, item)], from data/gmaps_saved.json {list name: [cid or url]}."""
    done = trip.data('gmaps_saved.json', {}) or {}
    return [(l['name'], it) for l in ls for it in l['items'] if (it['cid'] or it['url']) not in set(done.get(l['name'], []))]


def mark(trip, list_name, keys):
    done = trip.data('gmaps_saved.json', {}) or {}
    have = done.setdefault(list_name, [])
    have += [k for k in keys if k not in have]
    trip.save_data('gmaps_saved.json', done)
    return len(have)
