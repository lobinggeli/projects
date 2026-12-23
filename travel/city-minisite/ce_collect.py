"""Collectors: Time Out lists, Resident Advisor, ArtRabbit, GalleriesNow, Secret <city>, DICE, Luma.

Each collector writes data/<name>.json as {"fetched", "url", "items": [...]} and returns a short log line.
Every source used ends up in the page's Sources section with its date (FORMAT.md, « Data »).
"""
import datetime as dt
import json
import os
import re
import urllib.parse

from ce_common import clean, fetch, km, TODAY

NOW = dt.datetime.now().isoformat(timespec='seconds')


def _raw(trip):
    return trip.path('raw')


def _overlaps(a, b, start, end):
    """True when [a, b] (dates, either may be None) overlaps the trip."""
    return (a is None or a <= end) and (b is None or b >= start)


MONTHS = {m: i + 1 for i, m in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


def parse_en_range(s, default_year):
    """'18 May 2021 – 30 Aug 2030', 'Sat 24 Oct - Sun 29 Nov 2026', '12 Nov – 3 Jan 2027' → (date|None, date|None)."""
    s = s.replace('–', '-').replace('&#8211;', '-')
    parts = [p.strip() for p in re.split(r'\s+-\s+', s) if p.strip()]
    out = []
    for p in parts[:2]:
        m = re.search(r'(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?(?:\s+(\d{4}))?', p)
        if not m:
            out.append(None)
            continue
        out.append([int(m.group(1)), MONTHS.get(m.group(2).lower()[:3]), int(m.group(3)) if m.group(3) else None])
    if not out or out[0] is None or out[0][1] is None:
        return None, None
    if len(out) == 1:
        out.append(None)
    # missing years: take the end's year, else the default; a start month after the end month is the year before
    end_y = out[1][2] if out[1] and out[1][2] else default_year
    if out[1] and out[1][1]:
        if out[1][2] is None:
            out[1][2] = end_y
    if out[0][2] is None:
        out[0][2] = end_y - (1 if out[1] and out[1][1] and out[0][1] > out[1][1] else 0)
    try:
        a = dt.date(out[0][2], out[0][1], out[0][0])
        b = dt.date(out[1][2], out[1][1], out[1][0]) if out[1] and out[1][1] else None
    except ValueError:
        return None, None
    return a, b


# ---------------------------------------------------------------- Time Out

# Which Time Out pages to read, by kind. Order = priority. Patterns run on the URL path.
TO_KINDS = [
    ('restos', r'/restaurants/(best-restaurants|\d+-best[a-z-]*restaurants|the-best-new-restaurants|best-new-restaurants)'),
    ('burgers', r'/restaurants/(the-)?best-burgers'),
    ('brunch', r'/restaurants/(the-)?best-brunch'),
    ('bars', r'/bars/(the-)?(best-bars|\d+-best[a-z-]*bars|best-cocktail-bars)'),
    ('rooftops', r'rooftop'),
    ('week', r'things-to-do[a-z-]*this-(week|weekend)'),
    ('calendar', r'events-calendar/'),
    ('popups', r'pop-?up'),
    ('art', r'(/art/|art-exhibitions|best-exhibitions|museum-exhibitions|exhibitions-in)'),
    ('seasonal', r'(christmas|holiday-markets|holiday-windows|winter-|summer-|advent|halloween)'),
    ('things', r'/things-to-do/(\d+-)?(best-)?things-to-do-in'),
]
TO_HUBS = ['', '/restaurants', '/bars', '/nightlife', '/things-to-do', '/art', '/museums', '/shopping', '/news']


def parse_timeout(s):
    title = re.search(r'<title>(.*?)</title>', s, re.S)
    title = clean(title.group(1)) if title else ''
    mod = re.search(r'"dateModified":"([^"]*)"', s)
    pub = re.search(r'"datePublished":"([^"]*)"', s)
    items = []
    for p in re.split(r'<article class="tile', s)[1:]:
        p = p.split('</article>')[0]
        h = re.search(r'<h3[^>]*>(.*?)</h3>', p, re.S)
        if not h:
            continue
        name = re.sub(r'^\d+\.\s*', '', clean(h.group(1)))
        link = re.search(r'href="([^"]+)"', p)
        tags = [clean(t) for t in re.findall(r'<span class="_text_[^"]*">(.*?)</span>', p, re.S)]
        desc = re.search(r'<div class="_summary[^"]*"[^>]*>(.*?)</div>\s*(?:</div>|<a|<div class="_)', p, re.S)
        d = clean(desc.group(1)) if desc else ''
        if not d:
            d = ' '.join(x for x in (clean(y) for y in re.findall(r'<p[^>]*>(.*?)</p>', p, re.S)) if x)
        items.append(dict(rank=len(items) + 1, name=name, link=link.group(1) if link else None, tags=tags, desc=d[:600]))
    return dict(title=re.sub(r'\s*[|–-]\s*Time Out.*$', '', title), modified=mod.group(1) if mod else None,
                published=pub.group(1) if pub else None, items=items)


TO_DUMP_KINDS = [('burgers', r'burger'), ('brunch', r'brunch'), ('rooftops', r'rooftop|terrace'),
                 ('restos', r'restaurant|tapas'), ('bars', r'bars'), ('clubs', r'clubs'), ('things', r'things-to-do')]


def read_timeout_dump(p, base, kind_of):
    """Lists of a Chrome dump made with template/timeout_sl_extract.js (also used by ce_hotels for the hotel lists)."""
    lists, cur = [], None
    for line in open(p, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('### '):
            path, mod, title = (x.strip() for x in (line[4:].split(' | ', 2) + ['', ''])[:3])
            cur = dict(kind=kind_of(path), url=base + path, title=title, modified=mod or None, published=None, items=[])
            lists.append(cur)
        elif cur is not None and line.strip():
            f = [x.strip() for x in (line.split(' | ') + [''] * 5)[:5]]
            if not f[1]:
                continue
            cur['items'].append(dict(rank=int(f[0]) if f[0].isdigit() else len(cur['items']) + 1, name=f[1],
                                     link=None, tags=[f[2]] if f[2] else [], desc=f[3], address=f[4] or None))
    return lists


def collect_timeout_dump(trip):
    """Time Out sites that refuse plain HTTP (Barcelona = spain.timeout.com, 403 since 2026, different HTML:
    article.sl-item). Run template/timeout_sl_extract.js in a Chrome tab on each list, then copy the dump to
    data/timeout_chrome.txt: '### <path> | <modified> | <title>' then 'rank | name | tagline | what | address'."""
    base = (trip.cfg.get('timeout_site') or 'https://spain.timeout.com').rstrip('/')
    lists = read_timeout_dump(trip.path('data', 'timeout_chrome.txt'), base,
                              lambda path: next((k for k, pat in TO_DUMP_KINDS if re.search(pat, path)), 'pinned'))
    trip.save_data('timeout.json', dict(fetched=NOW, url=base, via='chrome', lists=lists))
    n = sum(len(x['items']) for x in lists)
    return f'timeout: {len(lists)} pages lues depuis Chrome (timeout_chrome.txt), {n} fiches'


def collect_timeout(trip, max_per_kind=3):
    if os.path.exists(trip.path('data', 'timeout_chrome.txt')):
        return collect_timeout_dump(trip)
    base = trip.cfg.get('timeout')
    if not base:
        return 'timeout: pas de ville Time Out dans trip.json'
    base = base.rstrip('/')
    path = urllib.parse.urlparse(base).path
    found = {}
    for hub in TO_HUBS:
        try:
            s = fetch(base + hub, _raw(trip))
        except Exception:
            continue
        for href in re.findall(r'href="((?:https://www\.timeout\.com)?' + re.escape(path) + r'/[^"#?]+)"', s):
            url = href if href.startswith('http') else 'https://www.timeout.com' + href
            for kind, pat in TO_KINDS:
                if re.search(pat, url):
                    found.setdefault(kind, [])
                    if url not in found[kind]:
                        found[kind].append(url)
                    break
    # {"kind" or any label: [url, ...]}: always read, before what the hubs link to
    pinned = trip.cfg.get('timeout_lists') or {}
    kinds = [k for k, _ in TO_KINDS]

    def kind_of(url, label):
        if label in kinds:
            return label
        return next((k for k, pat in TO_KINDS if re.search(pat, url)), 'pinned')
    todo = [(kind_of(u, lab), u) for lab, urls in pinned.items() for u in urls]
    todo += [(k, u) for k in kinds for u in found.get(k, [])[:max_per_kind]]
    lists = []
    seen = set()
    for kind, url in todo:
        if url in seen:
            continue
        seen.add(url)
        try:
            page = parse_timeout(fetch(url, _raw(trip)))
        except Exception as e:
            lists.append(dict(kind=kind, url=url, error=str(e)[:120]))
            continue
        page.update(kind=kind, url=url)
        lists.append(page)
    trip.save_data('timeout.json', dict(fetched=NOW, url=base, lists=lists))
    n = sum(len(x.get('items', [])) for x in lists)
    return f'timeout: {len(lists)} pages, {n} fiches (' + ', '.join(f'{k} {len([x for x in lists if x["kind"] == k])}' for k in kinds + ['pinned'] if any(x['kind'] == k for x in lists)) + ')'


# ---------------------------------------------------------------- Resident Advisor (GraphQL)

RA_H = {'Content-Type': 'application/json', 'Referer': 'https://ra.co/events', 'Origin': 'https://ra.co', 'ra-content-language': 'en'}
RA_Q = '''query GET_EVENT_LISTINGS($filters: FilterInputDtoInput, $pageSize: Int, $page: Int) {
  eventListings(filters: $filters, pageSize: $pageSize, page: $page, sort:{attending:{priority:1,order:DESCENDING}}) {
    data { id listingDate event { id title date startTime endTime attending isTicketed contentUrl cost
      venue { id name address area { name } location { latitude longitude } }
      artists { name } pick { blurb } } }
    totalResults } }'''


def ra_gql(query, variables, trip=None):
    body = json.dumps({'query': query, 'variables': variables}).encode()
    return json.loads(fetch('https://ra.co/graphql', _raw(trip) if trip else None, max_age_h=6, headers=RA_H, data=body))


def ra_area(name):
    r = ra_gql('query($q:String){ areas(searchTerm:$q, limit:8){ id name urlName country{ name urlCode } } }', {'q': name})
    return (r.get('data') or {}).get('areas') or []


def collect_ra(trip):
    area = trip.cfg.get('ra_area')
    if not area:
        hits = ra_area(trip.cfg['city'])
        if not hits:
            return 'ra: zone introuvable, mets "ra_area" dans trip.json'
        area = int(hits[0]['id'])
        trip.cfg['ra_area'] = area
        trip.cfg.setdefault('ra_url', f"{hits[0]['country']['urlCode'].lower()}/{hits[0]['urlName']}")
    gte = trip.start.isoformat() + 'T00:00:00.000Z'
    lte = (trip.end + dt.timedelta(days=1)).isoformat() + 'T23:59:59.000Z'
    events, total = [], 0
    for page in range(1, 4):
        r = ra_gql(RA_Q, {'filters': {'areas': {'eq': int(area)}, 'listingDate': {'gte': gte, 'lte': lte}}, 'pageSize': 100, 'page': page}, trip)
        d = (r.get('data') or {}).get('eventListings') or {}
        total = d.get('totalResults') or 0
        for x in d.get('data') or []:
            e = x['event']
            v = e.get('venue') or {}
            loc = v.get('location') or {}
            events.append(dict(id=e['id'], listingDate=x['listingDate'][:10], title=e['title'], date=e['date'][:10],
                               start=e.get('startTime'), end=e.get('endTime'), attending=e.get('attending') or 0,
                               cost=e.get('cost'), url='https://ra.co' + (e.get('contentUrl') or f"/events/{e['id']}"),
                               venue=dict(name=v.get('name'), address=v.get('address'), area=(v.get('area') or {}).get('name'),
                                          lat=loc.get('latitude'), lng=loc.get('longitude')),
                               artists=[a['name'] for a in e.get('artists') or []], pick=(e.get('pick') or {}).get('blurb')))
        if len(events) >= total:
            break
    trip.save_data('ra.json', dict(fetched=NOW, url=f"https://ra.co/events/{trip.cfg.get('ra_url', '')}", area=area, total=total, items=events))
    return f'ra: {len(events)} soirées (zone {area})'


# ---------------------------------------------------------------- ArtRabbit

def collect_artrabbit(trip):
    p = trip.cfg.get('artrabbit')
    if not p:
        return 'artrabbit: pas de chemin de ville (ex. "united-states/new-york")'
    items, seen = [], set()
    urls = [f'https://www.artrabbit.com/all-listings/{p}/{v}' for v in ('current-popular', 'upcoming', 'tonight')]
    urls += [f'https://www.artrabbit.com/all-listings/{p}?page={n}' for n in range(1, 6)]
    for url in urls:
        view = url.rsplit('/', 1)[-1]
        try:
            s = fetch(url, _raw(trip))
        except Exception:
            continue
        for a in re.split(r'<article class="m_listing-item', s)[1:]:
            a = a.split('</article>')[0]
            ident = re.search(r'data-ident="(\d+)"', a)
            if not ident or ident.group(1) in seen:
                continue
            seen.add(ident.group(1))
            lat, lng = re.search(r'data-lat="([-\d.]+)"', a), re.search(r'data-lon="([-\d.]+)"', a)
            link = re.search(r'class="m_listing-link" href="([^"]+)"', a)
            ps = [clean(x) for x in re.findall(r'<p class="b_[^"]*"[^>]*>(.*?)</p>', a, re.S)]
            cat = ps[0] if ps else ''
            title = ps[1] if len(ps) > 1 else ''
            dates = ps[2] if len(ps) > 2 else ''
            where = ' · '.join(x for x in ps[3:] if x)
            d0, d1 = parse_en_range(dates, TODAY.year)
            items.append(dict(id=ident.group(1), view=view, kind=cat, title=title, dates=dates, where=where,
                              start=d0.isoformat() if d0 else None, end=d1.isoformat() if d1 else None,
                              on_trip=_overlaps(d0, d1, trip.start, trip.end),
                              lat=float(lat.group(1)) if lat else None, lng=float(lng.group(1)) if lng else None,
                              url='https://www.artrabbit.com' + link.group(1) if link else url))
    trip.save_data('artrabbit.json', dict(fetched=NOW, url=f'https://www.artrabbit.com/all-listings/{p}', items=items))
    return f"artrabbit: {len(items)} annonces, {sum(1 for x in items if x['on_trip'])} pendant le séjour"


# ---------------------------------------------------------------- GalleriesNow

def collect_galleriesnow(trip):
    slug, city = trip.cfg.get('galleriesnow'), trip.cfg.get('galleriesnow_city') or trip.cfg['city']
    if not slug:
        return 'galleriesnow: ville non couverte'
    url = f'https://www.galleriesnow.net/exhibitions/{slug}'
    s = fetch(url, _raw(trip))
    rails = [(m.start(), clean(m.group(1))) for m in re.finditer(r'section-title">(.*?)</h2>', s, re.S)]
    items, seen = [], set()
    for m in re.finditer(r'<div class="exhibition-panel ', s):
        chunk = s[m.start():m.start() + 6000].split('<div class="exhibition-panel ', 2)
        chunk = '<div class="exhibition-panel ' + (chunk[1] if len(chunk) > 1 else chunk[0])
        eid = re.search(r'data-exhibition-id="(\d+)"', chunk)
        if not eid or eid.group(1) in seen:
            continue
        where = re.search(r'__logo__text">.*?<small>(.*?)</small>', chunk, re.S)
        if not where or clean(where.group(1)).lower() != city.lower():
            continue
        seen.add(eid.group(1))
        gal = re.search(r'__logo__text">\s*<a href="[^"]*"[^>]*>(.*?)</a>', chunk, re.S)
        title = re.search(r'__main__text__title[^"]*"[^>]*>(.*?)</a>|class="exhibition-panel__info__main__text__title[^>]*>(.*?)</a>', chunk, re.S)
        link = re.search(r'href="(https://www\.galleriesnow\.net/shows/[^"]+)"', chunk)
        date = re.search(r'__text__date">(.*?)</p>', chunk, re.S)
        addr = re.search(r'__text__address[^"]*">(.*?)</p>', chunk, re.S)
        hours = re.search(r'__text__opening-times">(.*?)</p>', chunk, re.S)
        rail = [r for pos, r in rails if pos < m.start()]
        d0, d1 = parse_en_range(clean(date.group(1)) if date else '', TODAY.year)
        items.append(dict(id=eid.group(1), rail=rail[-1] if rail else '', gallery=clean(gal.group(1)) if gal else '',
                          title=clean((title.group(1) or title.group(2)) if title else ''), dates=clean(date.group(1)) if date else '',
                          start=d0.isoformat() if d0 else None, end=d1.isoformat() if d1 else None,
                          on_trip=_overlaps(d0, d1, trip.start, trip.end) if d0 else None,
                          address=clean(addr.group(1)) if addr else '', hours=clean(hours.group(1)) if hours else '',
                          url=link.group(1) if link else url))
    trip.save_data('galleriesnow.json', dict(fetched=NOW, url=url, items=items))
    return f"galleriesnow: {len(items)} expos à {city}, {sum(1 for x in items if x['on_trip'])} pendant le séjour"


# ---------------------------------------------------------------- Secret <city> (WordPress REST API)

SECRET_SEARCH = ['pop-up', 'exhibition', 'things to do', 'art']


def collect_secret(trip):
    site = (trip.cfg.get('secret') or '').rstrip('/')
    if not site:
        return 'secret: pas de site Secret pour cette ville'
    after = (trip.start - dt.timedelta(days=60)).isoformat() + 'T00:00:00'
    items, seen = [], set()
    for q in SECRET_SEARCH:
        url = f'{site}/wp-json/wp/v2/posts?' + urllib.parse.urlencode({'search': q, 'per_page': 30, 'after': after, '_fields': 'id,date,link,title,excerpt'})
        try:
            posts = json.loads(fetch(url, _raw(trip)))
        except Exception:
            continue
        for p in posts:
            link = p.get('link', '')
            # translated copies live under /pt/, /es/, /it/, /fr/…: keep the original only
            if p['id'] in seen or re.search(r'^https?://[^/]+/[a-z]{2}/', link):
                continue
            seen.add(p['id'])
            items.append(dict(id=p['id'], date=p['date'][:10], q=q, title=clean(p['title']['rendered']),
                              excerpt=clean((p.get('excerpt') or {}).get('rendered', ''))[:300], url=link))
    items.sort(key=lambda x: x['date'], reverse=True)
    trip.save_data('secret.json', dict(fetched=NOW, url=site, items=items))
    return f'secret: {len(items)} articles depuis le {after[:10]}'


# ---------------------------------------------------------------- DICE and Luma (Next.js pages)

def _next_data(s):
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', s, re.S)
    return json.loads(m.group(1))['props']['pageProps'] if m else {}


def collect_dice(trip):
    url = trip.cfg.get('dice')
    if not url:
        return 'dice: pas de page ville (lien « browse » de dice.fm)'
    pp = _next_data(fetch(url, _raw(trip)))
    items = []
    for e in pp.get('events') or []:
        d = (e.get('dates') or {}).get('event_start_date') or ''
        v = (e.get('venues') or [{}])[0]
        loc = ((v.get('city') or {}).get('location') or {})
        day = d[:10]
        items.append(dict(id=e['id'], title=e.get('name'), start=d, venue=v.get('name'), address=v.get('address'),
                          price=((e.get('price') or {}).get('amount') or 0) / 100, currency=(e.get('price') or {}).get('currency'),
                          on_trip=bool(day) and trip.start.isoformat() <= day <= (trip.end + dt.timedelta(days=1)).isoformat(),
                          url='https://dice.fm/event/' + e['id']))
    trip.save_data('dice.json', dict(fetched=NOW, url=url, items=items))
    return f"dice: {len(items)} événements à venir, {sum(1 for x in items if x['on_trip'])} pendant le séjour (la page ne montre que les prochains)"


def collect_luma(trip):
    slug = trip.cfg.get('luma')
    if not slug:
        return 'luma: pas de page ville'
    url = f'https://luma.com/{slug}'
    pp = _next_data(fetch(url, _raw(trip)))
    data = ((pp.get('initialData') or {}).get('data') or {})
    items = []
    for x in data.get('events') or []:
        e = x.get('event') or {}
        day = (e.get('start_at') or '')[:10]
        geo = e.get('geo_address_info') or {}
        items.append(dict(id=x.get('api_id'), title=e.get('name'), start=e.get('start_at'), end=e.get('end_at'),
                          where=geo.get('sublocality') or geo.get('city') or '', guests=x.get('guest_count') or 0,
                          on_trip=bool(day) and trip.start.isoformat() <= day <= trip.end.isoformat(),
                          url='https://luma.com/' + (e.get('url') or '')))
    trip.save_data('luma.json', dict(fetched=NOW, url=url, items=items))
    return f"luma: {len(items)} événements, {sum(1 for x in items if x['on_trip'])} pendant le séjour"


# ---------------------------------------------------------------- artguide (Artforum), city cards from its WP REST API

def collect_artguide(trip):
    """Exhibitions and events for the city, with must-sees, openings during the stay and positions.
    The site is a JS shell; /wp-json/artguide/v1/cards/ answers per city slug (found by the NYC session, 12.11.2026)."""
    city = trip.cfg.get('artguide')
    if not city:
        return 'artguide: pas de ville (slug artguide, ex. "new-york", "washington-dc", "london")'
    items, seen = [], set()
    for ctx in ('exhibitions', 'events', 'must-see-single'):
        url = f'https://artguide.artforum.com/wp-json/artguide/v1/cards/?city={city}&context={ctx}&per_page=-1'
        try:
            cards = json.loads(fetch(url, _raw(trip)))
        except Exception:
            continue
        for c in cards if isinstance(cards, list) else []:
            pid = c.get('post_id')
            if pid in seen:
                if ctx == 'must-see-single':
                    for x in items:
                        if x['id'] == pid:
                            x['must_see'] = True
                continue
            seen.add(pid)
            body = c.get('exhibition_event_body') or {}
            ven = c.get('venue_body') or {}
            a = dt.date.fromisoformat(c['start_date']) if c.get('start_date') else None
            b = dt.date.fromisoformat(c['end_date']) if c.get('end_date') and c['end_date'][:4] < '2090' else None
            rec = c.get('reception_date')
            items.append(dict(id=pid, kind=c.get('card_type'), title=clean((body.get('title') or {}).get('text', '')),
                              venue=clean((ven.get('title') or {}).get('text', '')), address=clean(ven.get('address') or ''),
                              start=c.get('start_date'), end=b.isoformat() if b else None, reception=rec,
                              opening_on_trip=bool(rec) and trip.start.isoformat() <= rec <= trip.end.isoformat(),
                              closing_on_trip=bool(b) and trip.start <= b <= trip.end,
                              on_trip=_overlaps(a, b, trip.start, trip.end), must_see=bool(c.get('isMustSee')) or ctx == 'must-see-single',
                              lat=c.get('latitude'), lng=c.get('longitude'),
                              url=(body.get('title') or {}).get('href') or (ven.get('title') or {}).get('href')))
    trip.save_data('artguide.json', dict(fetched=NOW, url=f'https://artguide.artforum.com/', items=items))
    on = [x for x in items if x['on_trip']]
    return (f"artguide: {len(items)} fiches, {len(on)} pendant le séjour, dont {sum(1 for x in on if x['must_see'])} must-see "
            f"et {sum(1 for x in on if x['opening_on_trip'])} vernissages")


# ---------------------------------------------------------------- local WordPress lists (The Skint…)

def collect_local(trip):
    """Latest posts of the city's WordPress newsletters ("wp": true in the city's "local" list).
    The Skint posts on Thursday (Fri–Mon), Monday (Tue–Thu) and Thursday again: rerun after each (NYC session, 12.11.2026)."""
    out, logs = [], []
    for loc in trip.cfg.get('local', []):
        if not loc.get('wp'):
            continue
        site = loc['url'].rstrip('/')
        url = f'{site}/wp-json/wp/v2/posts?' + urllib.parse.urlencode({'per_page': 25, '_fields': 'id,date,link,title,content'})
        try:
            posts = json.loads(fetch(url, _raw(trip), max_age_h=6))
        except Exception as e:
            logs.append(f"{loc['name']} ERREUR {str(e)[:60]}")
            continue
        for p in posts:
            body = (p.get('content') or {}).get('rendered', '')
            # one paragraph per event in these daily lists
            paras = [clean(x) for x in re.findall(r'<p[^>]*>(.*?)</p>', body, re.S)]
            links = re.findall(r'href="(https?://[^"]+)"', body)
            out.append(dict(source=loc['name'], id=p['id'], date=p['date'][:10], title=clean(p['title']['rendered']),
                            url=p['link'], events=[x for x in paras if len(x) > 40][:40], links=links[:60]))
        logs.append(f"{loc['name']} {len([x for x in out if x['source'] == loc['name']])} billets")
    if not logs:
        return 'local: aucune liste WordPress pour cette ville'
    trip.save_data('local.json', dict(fetched=NOW, url=', '.join(l['url'] for l in trip.cfg.get('local', []) if l.get('wp')), items=out))
    return 'local: ' + ', '.join(logs)


# ---------------- The Infatuation guides (JSON-LD ItemList: name, address, position, short review)

def collect_infatuation(trip):
    """Guides listed in trip.json « infatuation_guides » (URLs). Added 12.11.2026 for the Flatiron and FiDi picks."""
    urls = trip.cfg.get('infatuation_guides') or []
    if not urls:
        return 'infatuation: aucun guide dans trip.json (« infatuation_guides »)'
    guides = []
    for url in urls:
        try:
            s = fetch(url, _raw(trip))
        except Exception as e:
            guides.append(dict(url=url, error=str(e)[:120]))
            continue
        mod = re.search(r'"dateModified":\s*"([^"]+)"', s)
        items, title = [], ''
        for m in re.finditer(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S):
            try:
                d = json.loads(m.group(1))
            except ValueError:
                continue
            if isinstance(d, dict) and d.get('@type') == 'ItemList':
                title = d.get('name', '')
                for n, el in enumerate(d.get('itemListElement', []), 1):
                    it = el.get('item') or {}
                    geo = it.get('geo') or {}
                    rv = (it.get('review') or {}).get('reviewRating') or {}
                    items.append(dict(rank=n, name=it.get('name'), address=(it.get('address') or {}).get('streetAddress'),
                                      lat=geo.get('latitude'), lng=geo.get('longitude'), price=it.get('priceRange'),
                                      rating=rv.get('ratingValue'), desc=clean(el.get('description') or it.get('description') or '')[:400],
                                      cuisine=it.get('servesCuisine')))
        guides.append(dict(url=url, title=title, modified=mod.group(1) if mod else None, items=items))
    trip.save_data('infatuation.json', dict(fetched=NOW, url=urls[0], guides=guides))
    return 'infatuation: ' + ', '.join(f"{g.get('title') or g['url']} ({len(g.get('items', []))})" for g in guides)


COLLECTORS = dict(timeout=collect_timeout, ra=collect_ra, artguide=collect_artguide, artrabbit=collect_artrabbit,
                  galleriesnow=collect_galleriesnow, secret=collect_secret, local=collect_local, infatuation=collect_infatuation, dice=collect_dice, luma=collect_luma)


def collect(trip, only=None):
    out = []
    for name, fn in COLLECTORS.items():
        if only and name not in only:
            continue
        try:
            out.append(fn(trip))
        except Exception as e:
            out.append(f'{name}: ERREUR {type(e).__name__}: {str(e)[:160]}')
    return out


# ---------------------------------------------------------------- digest for curation

def candidates(trip, hotel=None, limit=12):
    """Text digest Claude reads before writing curation.json: what each source has, closest first."""
    lines = []
    to = trip.data('timeout.json', {})
    for L in to.get('lists', []):
        if L.get('error'):
            lines.append(f"\n## Time Out [{L['kind']}] ERREUR {L['url']}")
            continue
        lines.append(f"\n## Time Out [{L['kind']}] {L['title']} · modifié {(L.get('modified') or '')[:10]} · {L['url']}")
        for it in L['items'][:40]:
            lines.append(f"  {it['rank']:>2}. {it['name']} | {', '.join(it['tags'][:3])} | {it['desc'][:150]}")
    ra = trip.data('ra.json', {})
    if ra:
        lines.append(f"\n## Resident Advisor · {len(ra['items'])} soirées")
        by_day = {}
        for e in ra['items']:
            by_day.setdefault(e['listingDate'], []).append(e)
        for d in sorted(by_day):
            lines.append(f'  {d}')
            for e in sorted(by_day[d], key=lambda e: -e['attending'])[:limit]:
                v = e['venue']
                dist = f" · {km(hotel, (v['lat'], v['lng'])):.1f} km" if hotel and v.get('lat') else ''
                lines.append(f"    {e['id']} | {e['attending']:>5} going | {e['title'][:60]} | {v['name']}{dist} | {', '.join(e['artists'][:5])}")
    ag = trip.data('artguide.json', {})
    if ag:
        on = [x for x in ag['items'] if x.get('on_trip')]
        on.sort(key=lambda x: (not x['must_see'], not x['opening_on_trip'], km(hotel, (x['lat'], x['lng'])) if hotel and x.get('lat') else 99))
        lines.append(f"\n## artguide · {len(on)} pendant le séjour (must-see et vernissages d'abord, puis par distance)")
        for x in on[:60]:
            tags = ' '.join(t for t, ok in (('MUST-SEE', x['must_see']), (f"VERNISSAGE {x['reception']}", x['opening_on_trip']), (f"FIN {x['end']}", x['closing_on_trip'])) if ok)
            dist = f" · {km(hotel, (x['lat'], x['lng'])):.1f} km" if hotel and x.get('lat') else ''
            lines.append(f"  {x['title'][:70]} | {x['venue']}{dist} | {x['start']} → {x['end'] or '…'} {tags} | {x['url']}")
    loc = trip.data('local.json', {})
    for post in (loc or {}).get('items', [])[:12]:
        lines.append(f"\n## {post['source']} · {post['date']} · {post['title']} · {post['url']}")
        for e in post['events'][:15]:
            lines.append(f'  - {e[:220]}')
    for name, label in (('artrabbit', 'ArtRabbit'), ('galleriesnow', 'GalleriesNow')):
        d = trip.data(name + '.json', {})
        if not d:
            continue
        on = [x for x in d['items'] if x.get('on_trip') is not False]
        lines.append(f"\n## {label} · {len(on)} pendant le séjour sur {len(d['items'])}")
        for x in on[:30]:
            dist = f" · {km(hotel, (x['lat'], x['lng'])):.1f} km" if hotel and x.get('lat') else ''
            lines.append(f"  {x.get('title')} | {x.get('gallery') or x.get('kind', '')} | {x.get('dates')}{dist} | {x.get('address') or x.get('where', '')} | {x['url']}")
    for name, label in (('secret', 'Secret'), ('dice', 'DICE'), ('luma', 'Luma')):
        d = trip.data(name + '.json', {})
        if not d:
            continue
        rows = d['items'] if name == 'secret' else [x for x in d['items'] if x.get('on_trip')]
        lines.append(f"\n## {label} · {len(rows)} lignes · {d['url']}")
        for x in rows[:25]:
            lines.append(f"  {x.get('date') or (x.get('start') or '')[:16]} | {x['title'][:110]} | {x.get('venue') or x.get('where') or ''} | {x['url']}")
    return '\n'.join(lines)
