"""Shared helpers for City explorer: paths, HTTP with a raw cache, French formatting, distances, sun times."""
import datetime as dt
import hashlib
import html
import json
import math
import os
import re
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
# Trip workspaces hold private data (dates, hotel, e-mail findings): keep them in the git-ignored personal/ tree.
TRIPS = os.environ.get('CE_TRIPS') or os.path.join(os.path.dirname(os.path.dirname(HERE)), 'personal', 'travel', 'city-explorer')
UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36'
TODAY = dt.date.today()

esc = lambda s: html.escape(str(s), quote=True)


def clean(t):
    """Strip tags and collapse whitespace."""
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t or ''))).strip()


# ---------------------------------------------------------------- files

class Trip:
    """A trip workspace: trip.json (settings), curation.json (what Claude writes), data/ (collected), out/ (page)."""

    def __init__(self, slug, root=None):
        self.slug = slug
        self.dir = os.path.join(root or TRIPS, slug)
        self.cfg = load(self.path('trip.json'), None)
        if self.cfg is None:
            raise SystemExit(f'Pas de voyage « {slug} » dans {root or TRIPS} : lance d\'abord « new ».')

    def path(self, *p):
        return os.path.join(self.dir, *p)

    def data(self, name, default=None):
        return load(self.path('data', name), default)

    def save_data(self, name, obj):
        save(self.path('data', name), obj)

    def curation(self, lang='fr'):
        """French content in curation.json; other languages in curation.<lang>.json (same structure, translated text)."""
        return load(self.path('curation.json' if lang == 'fr' else f'curation.{lang}.json'), {})

    @property
    def start(self):
        return dt.date.fromisoformat(self.cfg['dates']['from'])

    @property
    def end(self):
        return dt.date.fromisoformat(self.cfg['dates']['to'])

    def days(self):
        d, out = self.start, []
        while d <= self.end:
            out.append(d)
            d += dt.timedelta(days=1)
        return out


def load(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


# ---------------------------------------------------------------- HTTP

def fetch(url, cache_dir=None, max_age_h=12, headers=None, data=None, timeout=30):
    """GET (or POST when data is given) with a file cache. Returns text, or raises."""
    key = hashlib.md5((url + (data.decode() if isinstance(data, bytes) else str(data or ''))).encode()).hexdigest()[:16]
    cp = os.path.join(cache_dir, key) if cache_dir else None
    if cp and os.path.exists(cp) and (dt.datetime.now().timestamp() - os.path.getmtime(cp)) < max_age_h * 3600:
        with open(cp, encoding='utf-8') as f:
            return f.read()
    h = {'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9,fr;q=0.8'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read().decode('utf-8', 'replace')
    if cp:
        os.makedirs(cache_dir, exist_ok=True)
        with open(cp, 'w', encoding='utf-8') as f:
            f.write(text)
        idx = load(os.path.join(cache_dir, 'index.json'), {})
        idx[key] = {'url': url, 'fetched': dt.datetime.now().isoformat(timespec='seconds')}
        save(os.path.join(cache_dir, 'index.json'), idx)
    return text


def gmaps_search(query):
    return 'https://www.google.com/maps/search/?api=1&query=' + urllib.parse.quote(query)


# ---------------------------------------------------------------- distances

def km(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl = math.radians(b[1] - a[1])
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))


def dist_label(d):
    """Straight-line km → ('860 m', '~13 min à pied'); walking time = distance × 1.3 at 5 km/h (FORMAT.md)."""
    if d > 2.5:
        return fr_dec(d, 1) + ' km', ('subway or Uber' if LANG == 'en' else 'métro ou Uber')
    mins = max(1, round(d * 1.3 / 5 * 60))
    s = f'{round(d * 1000 / 10) * 10} m' if d < 1 else fr_dec(d, 1) + ' km'
    return s, (f'~{mins} min walk' if LANG == 'en' else f'~{mins} min à pied')


# ---------------------------------------------------------------- formatting (French by default, English with set_lang('en'))

LANG = 'fr'
DOW = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
DOW_S = ['lun.', 'mar.', 'mer.', 'jeu.', 'ven.', 'sam.', 'dim.']
MON = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
MON_L = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
_EN = dict(DOW=['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
           DOW_S=['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
           MON=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
           MON_L=['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])


def set_lang(lang):
    """Switch every formatter to that language (one build = one language). The lists change in place, so modules
    that imported them see the change."""
    global LANG
    LANG = lang
    if lang == 'en':
        for name, lst in (('DOW', DOW), ('DOW_S', DOW_S), ('MON', MON), ('MON_L', MON_L)):
            lst[:] = _EN[name]


def fr_dec(x, n=1):
    s = f'{x:.{n}f}'
    return s if LANG == 'en' else s.replace('.', ',')


def fr_int(n):
    s = f'{int(n):,}'
    return s if LANG == 'en' else s.replace(',', ' ')


def fr_day(d, dow=True, year=False):
    if LANG == 'en':
        s = f'{MON[d.month - 1]} {d.day}' + (f', {d.year}' if year else '')
    else:
        s = f'{d.day} {MON[d.month - 1]}' + (f' {d.year}' if year else '')
    return (DOW_S[d.weekday()] + ' ' + s) if dow else s


def fr_month_year(iso):
    """'2026-11-03T…' → 'nov. 2026' (list dates in sources and limits)."""
    if not iso:
        return ''
    try:
        d = dt.date.fromisoformat(iso[:10])
    except ValueError:
        return ''
    return f'{MON[d.month - 1]} {d.year}'


def fr_range(a, b):
    """Two dates → 'sam. 21 → lun. 23 nov. 2026' (or 'Sat 21 → Mon 23 Nov 2026')."""
    if a.month == b.month and a.year == b.year:
        return f'{DOW_S[a.weekday()]} {a.day} → {DOW_S[b.weekday()]} {b.day} {MON[b.month - 1]} {b.year}'
    return f'{fr_day(a)} → {fr_day(b)} {b.year}'


def fr_hm(h, m):
    if LANG == 'en':
        suf = 'am' if h < 12 or h == 24 else 'pm'
        h12 = h % 12 or 12
        return f'{h12} {suf}' if m == 0 else f'{h12}:{m:02d} {suf}'
    return f'{h} h' if m == 0 else f'{h} h {m:02d}'


# ---------------------------------------------------------------- sun (NOAA approximation, ±1 min)

def sun_times(lat, lng, day, utc_offset_min):
    """Local sunrise and sunset as 'H:MM' strings."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    lr = math.radians(lat)
    cos_ha = (math.cos(math.radians(90.833)) / (math.cos(lr) * math.cos(decl))) - math.tan(lr) * math.tan(decl)
    cos_ha = max(-1, min(1, cos_ha))
    ha = math.degrees(math.acos(cos_ha))

    def fmt(minutes_utc):
        t = (minutes_utc + utc_offset_min) % 1440
        return f'{int(t // 60)}:{int(round(t % 60)) % 60:02d}'

    return fmt(720 - 4 * (lng + ha) - eq), fmt(720 - 4 * (lng - ha) - eq)


def utc_offset(tzname, day):
    try:
        from zoneinfo import ZoneInfo
        off = dt.datetime(day.year, day.month, day.day, 12, tzinfo=ZoneInfo(tzname)).utcoffset()
        return int(off.total_seconds() // 60)
    except Exception:
        return None
