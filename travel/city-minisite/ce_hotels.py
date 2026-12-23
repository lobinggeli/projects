"""Hotel search for a city page (18.11.2026, « ajouter la recherche d'hotel dans le process du city explorer »).

Same order as skills/travel/hotel-search.md: Time Out first, then the prices for the dates (Booking.com), then the
Google ratings, all cross-checked on one Google place id per hotel.

1. Time Out. The city's /hotels hub links its lists. We read the general ones (best, boutique, design, cheap,
   4-star) and every list named after one of the areas (best-hotels-in-soho, best-tribeca-hotels-in-nyc)
   → data/timeout_hotels.json. Sites that refuse plain HTTP (spain.timeout.com): read the lists in Chrome with
   template/timeout_sl_extract.js and save the dump as data/timeout_hotels_chrome.txt (used instead of the hub).
2. Booking.com refuses plain HTTP (it serves a JS challenge). Open each URL of booking_urls() in Chrome
   (Claude in Chrome), save the text of mcp__claude-in-chrome__get_page_text as data/booking/<anything>.txt
   and run the command again: parse_booking() reads name, score, reviews, price, cancellation and availability.
   Two searches catch most of it: the area sorted by review score, and the wider district with the price
   filter (the cheaper hotels are often just outside the area's own list).
3. Google Places: rating, reviews, position and Maps link for every hotel, cached in data/hotels_google.json.
   Every Time Out and Booking name is resolved to a Google place, so « NoMo Soho Hotel » (Time Out) and
   « NoMo SoHo » (Booking) end up on the same row.
4. data/hotels.json (merged rows) and data/hotels.txt (the digest Claude reads before writing
   curation sections.hotels, rendered by ce_render Page.hotels()).
"""
import datetime as dt
import glob
import os
import re
import urllib.parse

from ce_collect import parse_timeout, read_timeout_dump
from ce_common import clean, fetch, km, load
from ce_places import api_key, lookup

NOW = dt.datetime.now().isoformat(timespec='seconds')
GENERAL = r'/hotels/(the-)?(best-hotels-in-(nyc|new-york|[a-z]+)$|best-boutique-hotels|best-design-hotels|best-cheap-hotels|cheap-[a-z-]*hotels|best-4-star-hotels)'


def slug(s):
    s = re.sub(r'[^a-z0-9]+', '-', clean(s).lower().replace('&', 'and')).strip('-')
    return s


# ---------------------------------------------------------------- 1. Time Out

def collect_timeout_hotels(trip, areas):
    base = (trip.cfg.get('timeout') or '').rstrip('/')
    if not base:
        return [], 'timeout : pas de ville Time Out dans trip.json'
    path = urllib.parse.urlparse(base).path
    area_slugs = [slug(a) for a in areas]
    dump = trip.path('data', 'timeout_hotels_chrome.txt')
    if os.path.exists(dump):
        # sites that refuse plain HTTP (spain.timeout.com): lists read in Chrome with template/timeout_sl_extract.js
        site = (trip.cfg.get('timeout_site') or 'https://spain.timeout.com').rstrip('/')
        kind_of = lambda p: 'area' if any(a and a in p.rsplit('/', 1)[-1] for a in area_slugs) else (
            'general' if re.search(GENERAL, re.sub(r'_\d+$', '', p)) else 'pinned')
        lists = [L for L in read_timeout_dump(dump, site, kind_of) if L['items']]
        for L in lists:
            for it in L['items']:
                it['price_level'] = None
        trip.save_data('timeout_hotels.json', dict(fetched=NOW, url=base + '/hotels', via='chrome', lists=lists))
        n = sum(len(x['items']) for x in lists)
        return lists, f"timeout : {len(lists)} listes d'hôtels lues depuis Chrome (timeout_hotels_chrome.txt), {n} fiches"
    raw = trip.path('raw')
    try:
        hub = fetch(base + '/hotels', raw)
    except Exception as e:
        return [], f'timeout : hub /hotels illisible ({e})'
    links = []
    for href in re.findall(r'href="((?:https://www\.timeout\.com)?' + re.escape(path) + r'/hotels/[^"#?]+)"', hub):
        url = href if href.startswith('http') else 'https://www.timeout.com' + href
        if url not in links:
            links.append(url)
    want = []
    for url in links:
        tail = url.rsplit('/', 1)[-1]
        if any(a and a in tail for a in area_slugs):
            want.append(('area', url))
        elif re.search(GENERAL, url):
            want.append(('general', url))
    want += [('pinned', u) for u in (trip.cfg.get('timeout_hotel_lists') or []) if u not in [w[1] for w in want]]
    lists = []
    for kind, url in want:
        try:
            page = parse_timeout(fetch(url, raw))
        except Exception as e:
            lists.append(dict(kind=kind, url=url, error=str(e)[:120]))
            continue
        for it in page['items']:
            lvl = next((t for t in it['tags'] if re.search(r'price \d of 4', t, re.I)), None)
            it['price_level'] = int(re.search(r'(\d) of 4', lvl).group(1)) if lvl else None
        page.update(kind=kind, url=url)
        lists.append(page)
    trip.save_data('timeout_hotels.json', dict(fetched=NOW, url=base + '/hotels', lists=lists))
    n = sum(len(x.get('items', [])) for x in lists)
    return lists, f'timeout : {len(lists)} listes d\'hôtels ({sum(1 for x in lists if x["kind"] == "area")} du quartier), {n} fiches'


# ---------------------------------------------------------------- 2. Booking.com (page text saved from Chrome)

def booking_urls(s):
    """Two searches per stay: the main area by review score, the district around it under budget × 1.2."""
    q = dict(checkin=s['checkin'], checkout=s['checkout'], group_adults=s.get('adults', 2), no_rooms=1, group_children=0,
             selected_currency=s.get('currency', 'USD'), lang='en-us')
    city = s['city']
    a = dict(q, ss=f"{s['areas'][0]}, {city}", order='review_score_and_price')
    b = dict(q, ss=s.get('district') or f'{city}', order='bayesian_review_score',
             nflt=f"price={s.get('currency', 'USD')}-min-{int(s['budget'] * 1.2)}-1;ht_id=204")
    enc = lambda d: 'https://www.booking.com/searchresults.html?' + urllib.parse.urlencode(d)
    cur = '$' if s.get('currency', 'USD') == 'USD' else s.get('currency')
    return [(f"{s['areas'][0]}, par note", enc(a)), (f"{b['ss'].split(',')[0]} ≤ {int(s['budget'] * 1.2)} {cur}", enc(b))]


def booking_hotel_url(s, b=None, name=None):
    """One Booking link per hotel, with the stay's dates (18.12.2026, « liens google maps et booking à chaque fois »):
    the hotel's own page when the card dump gave it, else a Booking search for its Booking name + the city."""
    q = dict(checkin=s['checkin'], checkout=s['checkout'], group_adults=s.get('adults', 2), no_rooms=1, group_children=0)
    if b and b.get('url'):
        return b['url'] + '?' + urllib.parse.urlencode(q)
    q = dict(ss=f"{(b or {}).get('name') or name}, {s['city']}", **q)
    return 'https://www.booking.com/searchresults.html?' + urllib.parse.urlencode(q)


MONEY = r'(US\$|\$|€|£|CHF\s?)([\d,\'’\u202f\u00a0 ]*\d)'
NEW_WINDOW = ('Opens in new window', "Une nouvelle fenêtre va s'ouvrir")   # English or French account (18.12.2026)


def _num(x):
    return int(re.sub(r'[^\d]', '', x)) if x else None


def parse_booking(text, source=''):
    """Cards from the text of a Booking.com results page (get_page_text, or the innerText of the property cards).
    One card starts at the line before « Opens in new window » (the name) and ends where the next one starts.
    Reads English pages and French ones (his Booking account is in French and CHF, taxes included)."""
    lines = [x.strip() for x in text.splitlines()]
    starts = [i for i, x in enumerate(lines) if x in NEW_WINDOW and i > 0]
    out = []
    for j, i in enumerate(starts):
        end = starts[j + 1] - 1 if j + 1 < len(starts) else len(lines)
        block = lines[i + 1:end]
        blob = '\n'.join(block)
        name = lines[i - 1]
        card = dict(name=name, source=source)
        m = re.search(r'^(.*?)(?:Show on map|Indiquer sur la carte)', blob, re.M)
        card['area'] = m.group(1).strip() if m else None
        m = re.search(r'^([\d.,]+ (?:miles?|km) (?:from|du|de) [^\n]*?)(?:Subway Access|$)', blob, re.M)
        card['from_area'] = m.group(1).strip() if m else None
        m = re.search(r'^(?:Scored|Avec une note de) ([\d.,]+)$', blob, re.M)
        card['score'] = float(m.group(1).replace(',', '.')) if m else None
        m = re.search(r'^([\d,\u202f\u00a0 ]+) (?:reviews?|expériences? vécues?|commentaires?|avis)$', blob, re.M)
        card['reviews'] = _num(m.group(1)) if m else None
        card['unavailable'] = bool(re.search(r'unavailable|indisponible|n.est plus disponible|aucune disponibilité', blob, re.I))
        m = (re.search(r'(?:Current price|Tarif actuel\s?:) ' + MONEY, blob)
             or re.search(r'^(?:Price|Prix|Tarif\s?:) ' + MONEY + r'$', blob, re.M))
        if not m:   # French card without a discount: the price alone on its line, before « Taxes et frais compris »
            m = re.search(r'^' + MONEY + r'\n(?:Taxes et frais compris|Includes taxes and (?:fees|charges))', blob, re.M)
        card['currency'] = m.group(1).replace('US$', '$').strip() if m else None
        card['price'] = _num(m.group(2)) if m else None
        m = re.search(r'(?:Original price|Tarif initial\s?:) ' + MONEY, blob)
        card['original'] = _num(m.group(2)) if m else None
        m = re.search(r'^(?:Per night|Par nuit)\s?' + MONEY, blob, re.M)
        card['per_night'] = _num(m.group(2)) if m else None
        m = re.search(r'^(\d+) (?:nights?|nuits?), (\d+) (?:adults?|adultes?)', blob, re.M)
        card['nights'] = int(m.group(1)) if m else 1
        card['taxes_included'] = bool(re.search(r'Taxes et frais compris|Includes taxes and (?:fees|charges)', blob))
        card['free_cancel'] = bool(re.search(r'Free cancellation|Annulation gratuite', blob))
        card['pay_at_hotel'] = bool(re.search(r'No prepayment needed|Aucun prépaiement requis', blob))
        card['breakfast'] = bool(re.search(r'^(?:Breakfast included|Petit-déjeuner compris)$', blob, re.M))
        card['ad'] = bool(re.search(r'^(Ad|Featured|Annonce|Sponsorisé|Mis en avant)$', blob, re.M)) or 'Pub' in lines[max(0, i - 4):i - 1]
        bed = next((k for k, x in enumerate(block) if re.match(
            r'^(\d+ (queen|king|full|twin|double|bunk|(très )?(grands? )?lits?\b|canapé)|Types de lits|Plusieurs types de lits|Multiple bed types|Beds:)', x, re.I)), None)
        card['room'] = block[bed - 1] if bed and not re.match(r'(Location|Scored|Situation|Avec une note|\d)', block[bed - 1]) else None
        m = re.search(r'We have (\d+) left|Plus que (\d+)', blob)
        card['left'] = int(m.group(1) or m.group(2)) if m else None
        # the hotel's own Booking page, when the dump adds the card's link (template/booking_cards_extract.js)
        m = re.search(r'^(https?://(?:www\.)?booking\.com/hotel/[^\s?#]+)', blob, re.M)
        card['url'] = re.sub(r'\.[a-z]{2}(?:-[a-z]{2})?\.html$', '.html', m.group(1)) if m else None   # « .fr.html » → neutral
        out.append(card)
    return out


OFFER_KEYS = ('price', 'original', 'currency', 'nights', 'taxes_included', 'free_cancel', 'pay_at_hotel', 'breakfast',
              'room', 'left', 'unavailable', 'source')


def _offer(c):
    return {k: c.get(k) for k in OFFER_KEYS}


def _offers(*lists):
    out = []
    for o in (x for L in lists for x in (L or [])):
        if not any((o['price'], o['source'], o['free_cancel']) == (x['price'], x['source'], x['free_cancel']) for x in out):
            out.append(o)
    return out


def best_offer(b, free_cancel=False):
    """The Booking card with its cheapest offer, or its cheapest offer with free cancellation (None if there is none)."""
    if not b or not free_cancel or b.get('free_cancel'):
        return b
    ok = [o for o in b.get('offers') or [] if o['free_cancel'] and not o['unavailable'] and o['price']]
    return dict(b, **min(ok, key=lambda o: o['price'])) if ok else None


def read_booking(trip):
    cards = {}
    files = sorted(glob.glob(trip.path('data', 'booking', '*.txt')))
    for f in files:
        txt = open(f, encoding='utf-8').read()
        if not any(w in txt for w in NEW_WINDOW):
            continue
        for c in parse_booking(txt, os.path.basename(f)):
            k = slug(c['name'])
            old = cards.get(k)
            offers = _offers((old or {}).get('offers'), [_offer(c)])
            # keep the cheapest available offer seen for the same name; every offer stays in `offers` (19.12.2026:
            # a tab « annulation gratuite » shows the cheapest offer with free cancellation, not the cheapest of all)
            if not old or (old['unavailable'] and not c['unavailable']) or (
                    not c['unavailable'] and c['price'] and old.get('price') and c['price'] < old['price']):
                cards[k] = dict(c, url=c.get('url') or (old or {}).get('url'), offers=offers)
            else:
                old['offers'] = offers
                if c.get('url') and not old.get('url'):
                    old['url'] = c['url']
    # data/booking/links.tsv: « Booking card name <TAB> hotel page » for cards saved without their link (18.12.2026)
    lf = trip.path('data', 'booking', 'links.tsv')
    if os.path.exists(lf):
        for line in open(lf, encoding='utf-8'):
            if '\t' in line and not line.startswith('#'):
                n, u = line.rstrip('\n').split('\t', 1)
                if slug(n) in cards and not cards[slug(n)].get('url'):
                    cards[slug(n)]['url'] = u.strip()
    return list(cards.values()), files


# ---------------------------------------------------------------- 3. Google

def google(trip, queries, center, log=print):
    """{query: result}, cached in data/hotels_google.json (a query already asked is never asked again)."""
    cache = trip.data('hotels_google.json', {}) or {}
    key = None
    for q in queries:
        if q in cache:
            continue
        key = key or api_key()
        if not key:
            raise SystemExit('GOOGLE_PLACES_API_KEY introuvable (voir ~/.zshrc).')
        try:
            cache[q] = lookup(q, key, center, radius=8000)
        except Exception as e:
            log(f'  Google ERREUR « {q} » : {e}')
            cache[q] = None
    trip.save_data('hotels_google.json', cache)
    return cache


def query(name, city):
    """« 11 Howard » alone finds the street: name the kind of place unless the name already does."""
    n = re.sub(r'\s+-\s+' + re.escape(city) + r'$', '', name.strip())
    if not re.search(r'h[ôo]tel|inn\b|hostel|suites|lodge|house|motel|resort', n, re.I):
        n += ' hotel'
    return f'{n}, {city}'


def area_center(trip, area):
    q = f"{area}, {trip.cfg['city']}"
    res = google(trip, [q], None).get(q)
    return (res['location']['latitude'], res['location']['longitude']) if res and res.get('location') else None


# ---------------------------------------------------------------- 4. merge + digest

def run(trip, s, log=print):
    city = trip.cfg['city']
    center = area_center(trip, s['areas'][0])
    if not center:
        raise SystemExit(f"Quartier « {s['areas'][0]} » introuvable dans Google.")
    lists, msg = collect_timeout_hotels(trip, s['areas'])
    log('  ' + msg)
    cards, files = read_booking(trip)
    log(f'  booking : {len(cards)} hôtels lus dans {len(files)} page(s) de data/booking/')
    named = {}
    for L in lists:
        for it in L.get('items', []):
            named.setdefault(query(it['name'], city), []).append(('to', L, it))
    for c in cards:
        named.setdefault(query(c['name'], city), []).append(('bk', None, c))
    g = google(trip, list(named), center, log)
    rows = {}
    for q, refs in named.items():
        res = g.get(q)
        if not res or not res.get('location'):
            continue
        # Time Out tiles also link galleries or the city page; hostels are not what we look for
        kind = (res.get('primaryTypeDisplayName') or {}).get('text') or ''
        if not re.search(r'h[ôo]tel|inn\b|lodging|motel|resort', kind, re.I) or re.search(r'hostel|auberge de jeunesse', kind, re.I):
            continue
        pid = res['id']
        loc = (res['location']['latitude'], res['location']['longitude'])
        r = rows.setdefault(pid, dict(
            id=pid, key=slug(res['displayName']['text']), name=res['displayName']['text'],
            addr=res.get('shortFormattedAddress') or res.get('formattedAddress'), lat=loc[0], lng=loc[1],
            km=round(km(center, loc), 2), maps=res.get('googleMapsUri'), rating=res.get('rating'),
            reviews=res.get('userRatingCount'), status=res.get('businessStatus'), types=res.get('primaryTypeDisplayName', {}).get('text'),
            timeout=[], booking=None))
        for kind, L, it in refs:
            if kind == 'to':
                if not any(t['url'] == L['url'] or (t['title'], t['rank']) == (L['title'], it['rank']) for t in r['timeout']):
                    r['timeout'].append(dict(title=L['title'], url=L['url'], kind=L['kind'], rank=it['rank'], of=len(L['items']),
                                             name=it['name'], price_level=it.get('price_level'), desc=it['desc'][:300],
                                             modified=L.get('modified') or L.get('published')))
            else:
                b = r['booking']
                offers = _offers((b or {}).get('offers'), it.get('offers'))
                if not b or (b['unavailable'] and not it['unavailable']) or (
                        not it['unavailable'] and it['price'] and b.get('price') and it['price'] < b['price']):
                    r['booking'] = dict(it, offers=offers)
                else:
                    b['offers'] = offers
    keep = []
    for r in rows.values():
        in_area_list = any(t['kind'] == 'area' for t in r['timeout'])
        if r['km'] > s.get('max_km', 2.0) and not in_area_list:
            continue  # Booking's « outside your area » filler and Time Out's city-wide lists
        if r['status'] == 'CLOSED_PERMANENTLY':
            continue
        b = r['booking']
        price = b['price'] if b and not b['unavailable'] else None
        # Booking shows the total for the stay (« 3 nuits, 2 adultes ») : compare per night (18.12.2026, Barcelona 3 nights)
        nts = (b or {}).get('nights') or 1
        r['in_budget'] = bool(price and price / nts <= s['budget'] * 1.1)
        keep.append(r)
    keep.sort(key=lambda r: (not r['in_budget'], r['booking'] is None or r['booking']['unavailable'],
                             -(r['rating'] or 0), r['km']))
    out = dict(fetched=NOW, search=s, center=center, booking_files=[os.path.basename(f) for f in files],
               timeout_lists=[dict(title=L.get('title'), url=L['url'], kind=L['kind'], modified=L.get('modified') or L.get('published'),
                                   n=len(L.get('items', [])), error=L.get('error')) for L in lists],
               rows=keep)
    trip.save_data('hotels.json', out)
    txt = digest(out)
    with open(trip.path('data', 'hotels.txt'), 'w', encoding='utf-8') as f:
        f.write(txt)
    return out, txt


def _line(r, cur):
    b = r['booking']
    if not b:
        bk = 'Booking : pas trouvé'
    elif b['unavailable']:
        bk = 'Booking : COMPLET'
    else:
        bk = f"Booking : {cur}{b['price']}" + (f" (au lieu de {cur}{b['original']})" if b.get('original') else '') + \
             f" · {b['score'] or '—'}/10 ({b['reviews'] or 0})" + (' · annul. gratuite' if b['free_cancel'] else '') + \
             (' · paiement à l\'hôtel' if b['pay_at_hotel'] else '') + (f" · {b['room']}" if b.get('room') else '')
    to = '; '.join(f"TO « {t['title'][:40]} » #{t['rank']}/{t['of']}" + (f" ${t['price_level']}/4" if t['price_level'] else '') for t in r['timeout']) or 'pas dans Time Out'
    g = f"Google {r['rating']} ({r['reviews']})" if r['rating'] else 'Google —'
    return f"- {r['name']} [{r['key']}] · {r['km']} km · {r['addr']}\n    {bk}\n    {g} · {to}"


def digest(out):
    s = out['search']
    cur = '$' if s.get('currency', 'USD') == 'USD' else s.get('currency') + ' '
    head = [f"Hôtels {', '.join(s['areas'])} · {s['checkin']} → {s['checkout']} · {s.get('adults', 2)} adultes · budget {cur}{s['budget']}/nuit",
            f"Lu le {out['fetched'][:16]} · Booking : {', '.join(out['booking_files']) or 'AUCUNE PAGE (voir les URL ci-dessous)'}"]
    for label, url in booking_urls(s):
        head.append(f'  Booking ({label}) : {url}')
    rows = out['rows']
    groups = [('Dans le budget (≤ budget + 10 %)', [r for r in rows if r['in_budget']]),
              ('Au-dessus du budget', [r for r in rows if r['booking'] and not r['booking']['unavailable'] and not r['in_budget']]),
              ('Complet sur Booking pour ces dates', [r for r in rows if r['booking'] and r['booking']['unavailable']]),
              ('Pas vu sur Booking (prix à chercher ailleurs)', [r for r in rows if not r['booking']])]
    body = []
    for title, members in groups:
        if members:
            body.append(f'\n## {title} ({len(members)})')
            body += [_line(r, cur) for r in members]
    return '\n'.join(head + body) + '\n'


def load_search(trip):
    return load(trip.path('trip.json'), {}).get('hotel_search')
