"""Google Places (New) lookups with a cache, plus opening hours on the trip days.

Key: GOOGLE_PLACES_API_KEY (in ~/.zshrc). Each place in curation.json has a text query "q"; the result is cached in
data/places.json under the place id ("r12", "h1"…) together with the query, so changing "q" refetches it.
"""
import json
import os
import re
import subprocess
import urllib.request

import ce_common
from ce_common import DOW_S, fr_hm, gmaps_search

FIELDS = ('id,displayName,rating,userRatingCount,priceLevel,formattedAddress,shortFormattedAddress,location,googleMapsUri,'
          'businessStatus,primaryTypeDisplayName,regularOpeningHours,utcOffsetMinutes,reservable,websiteUri')


def api_key():
    k = os.environ.get('GOOGLE_PLACES_API_KEY')
    if k:
        return k
    try:  # Claude Code shells do not always load ~/.zshrc
        out = subprocess.run(['zsh', '-ic', 'echo $GOOGLE_PLACES_API_KEY'], capture_output=True, text=True, timeout=10).stdout.strip()
        return out.splitlines()[-1] if out else None
    except Exception:
        return None


def _post(url, body, key, mask):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={
        'Content-Type': 'application/json', 'X-Goog-Api-Key': key, 'X-Goog-FieldMask': mask})
    return json.load(urllib.request.urlopen(req, timeout=20))


def _get(url, key, mask):
    req = urllib.request.Request(url, headers={'X-Goog-Api-Key': key, 'X-Goog-FieldMask': mask})
    return json.load(urllib.request.urlopen(req, timeout=20))


def lookup(q, key, center=None, radius=30000):
    body = {'textQuery': q, 'languageCode': 'fr', 'maxResultCount': 1}
    if center:
        body['locationBias'] = {'circle': {'center': {'latitude': center[0], 'longitude': center[1]}, 'radius': radius}}
    r = _post('https://places.googleapis.com/v1/places:searchText', body, key, 'places.id')
    hits = r.get('places') or []
    if not hits:
        return None
    return _get(f"https://places.googleapis.com/v1/places/{hits[0]['id']}?languageCode=fr", key, FIELDS)


def refresh(trip, wanted, refresh_all=False, log=print):
    """wanted: {place_id: query}. Fetches what is missing or whose query changed."""
    cache = trip.data('places.json', {})
    key = None
    center = None
    h = cache.get('h1', {}).get('result')
    if h and h.get('location'):
        center = (h['location']['latitude'], h['location']['longitude'])
    todo = [(pid, q) for pid, q in wanted.items() if refresh_all or pid not in cache or cache[pid].get('q') != q]
    # the hotel first: it centres every other search
    todo.sort(key=lambda x: x[0] != 'h1')
    for pid, q in todo:
        key = key or api_key()
        if not key:
            raise SystemExit('GOOGLE_PLACES_API_KEY introuvable (voir ~/.zshrc).')
        try:
            res = lookup(q, key, center)
        except Exception as e:
            log(f'  {pid:5} ERREUR {e}')
            res = None
        cache[pid] = {'q': q, 'result': res}
        if pid == 'h1' and res:
            center = (res['location']['latitude'], res['location']['longitude'])
        if res:
            log(f"  {pid:5} {res['displayName']['text'][:40]:40} {res.get('rating', '—')} ({res.get('userRatingCount', 0)}) {res.get('businessStatus', '')}")
        else:
            log(f'  {pid:5} INTROUVABLE « {q} »')
    trip.save_data('places.json', cache)
    return cache, len(todo)


# ---------------------------------------------------------------- hours on the trip days

def day_intervals(res, day):
    """[(open_min, close_min)] for that date (Google day 0 = Sunday), [] when closed, None when unknown."""
    oh = (res or {}).get('regularOpeningHours') or {}
    periods = oh.get('periods')
    if not periods:
        return None
    # « Open 24 hours » every day: Google sends one period, opening Sunday 00:00, with no close
    if len(periods) == 1 and not periods[0].get('close') and (periods[0].get('open') or {}).get('hour', 0) == 0:
        return [(0, 1440)]
    gday = (day.weekday() + 1) % 7
    out = []
    for p in periods:
        o, c = p.get('open') or {}, p.get('close')
        if o.get('day') != gday:
            continue
        start = o.get('hour', 0) * 60 + o.get('minute', 0)
        if not c:  # open 24 h
            out.append((0, 1440))
            continue
        end = c.get('hour', 0) * 60 + c.get('minute', 0)
        if c.get('day') != gday:
            end += 1440
        out.append((start, end))
    return sorted(out)


def fmt_intervals(iv):
    en = ce_common.LANG == 'en'

    def t(m):
        m %= 1440
        return ('midnight' if en else 'minuit') if m == 0 else fr_hm(m // 60, m % 60)
    parts = []
    for a, b in iv:
        if a == 0 and b >= 1440:
            parts.append('open 24 h' if en else '24 h/24')
        elif en and (a % 1440) and (b % 1440) and (a % 1440 < 720) == (b % 1440 < 720) and (b % 1440) >= (a % 1440):
            # same half of the day: « 5–11 pm »
            parts.append(f"{t(a).rsplit(' ', 1)[0]}–{t(b)}")
        else:
            parts.append(f'{t(a)}–{t(b)}')
    return ', '.join(parts)


def hours_line(res, days):
    """Short French line for the trip days: 'tous les jours 17 h–22 h', 'sam. 11 h–23 h, dim. 12 h–20 h, fermé lun.'."""
    per = [(d, day_intervals(res, d)) for d in days]
    if all(iv is None for _, iv in per):
        return ''
    en = ce_common.LANG == 'en'
    closed = 'closed' if en else 'fermé'
    if len(days) == 1:  # a walk on one day: « mar. 17 h–22 h » or « fermé mar. »
        d, iv = per[0]
        return f'{DOW_S[d.weekday()]} {fmt_intervals(iv)}' if iv else f'{closed} {DOW_S[d.weekday()]}'
    known = [(d, iv) for d, iv in per if iv is not None]
    texts = [fmt_intervals(iv) if iv else closed for _, iv in known]
    if len(set(texts)) == 1:
        if texts[0] == closed:
            return 'closed during your stay' if en else 'fermé pendant le séjour'
        return texts[0] + ((' every day' if en else ' tous les jours') if len(known) == len(days) else '')
    out = []
    for d, iv in known:
        out.append((f'{closed} {DOW_S[d.weekday()]}' if not iv else f'{DOW_S[d.weekday()]} {fmt_intervals(iv)}'))
    return ', '.join(out)


def closed_days(res, days):
    return [d for d in days if day_intervals(res, d) == []]


def maps_url(res, fallback_query):
    return (res or {}).get('googleMapsUri') or gmaps_search(fallback_query)


def short_addr(res, city_words=()):
    a = (res or {}).get('shortFormattedAddress') or (res or {}).get('formattedAddress') or ''
    for w in city_words:
        a = re.sub(r',\s*' + re.escape(w) + r'\b', '', a)
    return a.strip(', ')
