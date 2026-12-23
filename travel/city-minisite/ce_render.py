"""Builds the city page from trip.json + curation.json + data/*.json, in the FORMAT.md section order.

Markup, CSS and map script are those of the NYC Nov trip v7 (12.11.2026), so every city page looks the same.
Text fields of curation.json are HTML and may hold tokens:
  [[r12]]                  pin button + « Maps ↗ » for place r12 (write the name before it, as in « Balthazar [[r5]] »)
  [[maps:Label|query]]     « Maps ↗ » to a Google Maps search (bridges, stations, anything not in the registry);
                           the query may be a full Google Maps URL
  [[lines:J Z]]            transit line badges, colours from curation["lines"]
"""
import datetime as dt
import json
import math
import os
import re

from ce_common import (DOW, DOW_S, HERE, MON, MON_L, TODAY, clean, dist_label, esc, fr_dec, fr_day, fr_int,
                       fr_month_year, fr_range, gmaps_search, km, sun_times, utc_offset)
from ce_places import closed_days, hours_line, maps_url, short_addr

CATS = {'r': 'Resto', 'b': 'Bar', 'n': 'Sortie', 'c': 'Club', 's': 'Boutique', 'h': 'Hôtel'}
CHIPS = {'r': 'Restos', 'b': 'Bars', 'n': 'Sorties', 'c': 'Clubs', 's': 'Shopping'}
FLAG_CLASS = [(r'serv', 'f-book'), (r'attente|queue|file', 'f-queue')]


class BuildError(Exception):
    pass


def place_ids(cur):
    """Curated place ids in order, hotel excluded."""
    return [k for k in (cur.get('places') or {}) if k != 'h1']


# ---------------------------------------------------------------- nights (shared with the places step)

def nights(trip, cur):
    """[(date, [event, …])] for the soirées section: RA events per night, plus extras written in curation."""
    cfg = cur.get('nights') or {}
    ra = trip.data('ra.json', {}) or {}
    by_id = {e['id']: e for e in ra.get('items', [])}
    include, calendar = [str(x) for x in cfg.get('include', [])], [str(x) for x in cfg.get('calendar', [])]
    top = cfg.get('auto_top', 6)
    dates = cfg.get('dates') or [d.isoformat() for d in trip.days()]
    out = []
    for d in dates:
        evs = [e for e in ra.get('items', []) if e['listingDate'] == d]
        evs.sort(key=lambda e: -e['attending'])
        chosen = [e for e in evs if e['id'] in calendar] + [e for e in evs if e['id'] in include and e['id'] not in calendar]
        for e in evs:
            if len([x for x in chosen if x['id'] not in calendar and x['id'] not in include]) >= top:
                break
            if e not in chosen:
                chosen.append(e)
        # explicit order from curation when given
        order = cfg.get('order', {}).get(d)
        if order:
            rank = {str(x): i for i, x in enumerate(order)}
            chosen.sort(key=lambda e: rank.get(e['id'], 999))
        extra = [x for x in cfg.get('extra', []) if x.get('date') == d]
        if chosen or extra or (cfg.get('notes') or {}).get(d):
            out.append((d, chosen, extra))
    for i in include + calendar:
        if i not in by_id:
            raise BuildError(f'soirée RA {i} absente de data/ra.json (relance collect --only ra)')
    return out


def venue_tba(name):
    """RA venue still unannounced (« TBA », « TBA - Barcelona (…) », « TBC »): no Maps link, no map pin."""
    return bool(re.match(r'\s*(TBA|TBC)\b', name or '', re.I))


def auto_clubs(trip, cur):
    """Club venues for the map, from the nights shown: [(id, name, query, ra_id)]. Curated c-places win."""
    if (cur.get('nights') or {}).get('auto_clubs') is False:
        return []
    taken = {str(p.get('ra')): k for k, p in (cur.get('places') or {}).items() if k.startswith('c') and p.get('ra')}
    names = {(p.get('venue') or p.get('name') or '').lower(): k for k, p in (cur.get('places') or {}).items() if k.startswith('c')}
    n = max([int(k[1:]) for k in (cur.get('places') or {}) if re.fullmatch(r'c\d+', k)] + [0])
    out, seen = [], set()
    for d, evs, _ in nights(trip, cur):
        for e in evs:
            v = e['venue']
            vn = (v.get('name') or '').strip()
            if not vn or venue_tba(vn) or e['id'] in taken or vn.lower() in names or vn.lower() in seen:
                continue
            seen.add(vn.lower())
            n += 1
            out.append((f'c{n}', vn, f"{vn}, {v.get('address') or trip.cfg['city']}", e['id']))
    return out


# ---------------------------------------------------------------- page

class Page:
    def __init__(self, trip, public=False, lang='fr'):
        self.trip = trip
        self.public = public  # copy to share (FORMAT.md, « Sharing »): no « À vérifier » box, nothing from his e-mails
        self.lang = lang      # 'en': content from curation.en.json, script labels through ce_i18n
        self.cfg = trip.cfg
        self.cur = trip.curation(lang)
        if not self.cur:
            raise BuildError(f'curation{"" if lang == "fr" else "." + lang}.json vide ou absent : écris d\'abord la sélection (voir FORMAT.md, « curation.json »).')
        self.places = trip.data('places.json', {}) or {}
        self.days = trip.days()
        self.warn = []
        self.city_words = self.cfg.get('addr_strip') or [self.cfg['city']]
        self.lines = self.cur.get('lines') or {}
        self.cats = dict(CATS, **(self.cur.get('cats') or {}))
        self.reg = {}
        self.order = []
        self.extra_css, self.extra_js = [], []
        self._registry()

    # ---------------- registry

    def res(self, pid):
        return (self.places.get(pid) or {}).get('result') or {}

    def _registry(self):
        hres = self.res('h1')
        if not hres:
            raise BuildError('hôtel absent de data/places.json : lance « places ».')
        self.hotel = (hres['location']['latitude'], hres['location']['longitude'])
        # Google's utcOffsetMinutes is today's offset, not the trip's: a June trip read in December lost an hour of
        # daylight saving (Barcelona, 18.12.2026). The city's tz on the trip's first day wins when known.
        self.utc_min = (self.cfg.get('utc_offset_min') or (self.cfg.get('tz') and utc_offset(self.cfg['tz'], self.days[0]))
                        or hres.get('utcOffsetMinutes') or 0)
        h = self.cur.get('hotel') or {}
        self._add('h1', 'h', 1, dict(name=h.get('name') or hres['displayName']['text'], q=h.get('q')), hres)
        for pid, p in (self.cur.get('places') or {}).items():
            if pid == 'h1':
                continue
            m = re.fullmatch(r'([rbncs])(\d+)', pid)
            if not m:
                raise BuildError(f'id de lieu « {pid} » : utilise r12, b3, n7, c2 ou s5')
            res = self.res(pid)
            if p.get('lat') is not None:  # shops from shop-scout carry their own position and rating
                res = dict(res or {}, location={'latitude': p['lat'], 'longitude': p['lng']},
                           rating=p.get('rating', (res or {}).get('rating')), userRatingCount=p.get('reviews', (res or {}).get('userRatingCount')),
                           googleMapsUri=p.get('url') or (res or {}).get('googleMapsUri'))
            if not res or not res.get('location'):
                self.warn.append(f'{pid} {p.get("name")} : pas trouvé dans Google Places, ignoré')
                continue
            if res.get('businessStatus') == 'CLOSED_PERMANENTLY':
                self.warn.append(f'{pid} {p.get("name")} : FERMÉ DÉFINITIVEMENT selon Google, ignoré')
                continue
            if res.get('businessStatus') == 'CLOSED_TEMPORARILY' and not p.get('ignore_closed'):
                self.warn.append(f'{pid} {p.get("name")} : fermé temporairement selon Google')
            self._add(pid, m.group(1), int(m.group(2)), p, res)
        for cid, name, q, ra_id in auto_clubs(self.trip, self.cur):
            res = self.res(cid)
            if res and res.get('location'):
                self._add(cid, 'c', int(cid[1:]), dict(name=name, ra=ra_id, to='Resident Advisor'), res)

    def _add(self, pid, cat, num, p, res):
        loc = (res['location']['latitude'], res['location']['longitude'])
        d = km(self.hotel, loc) if cat != 'h' else 0
        dist, walk = p.get('dist_text') or dist_label(d)
        # distances written by hand go stale when the hotel changes (NYC, citizenM → Arlo SoHo, 21.11.2026)
        if cat != 'h':
            if p.get('dist_text') and list(p['dist_text']) != list(dist_label(d)):
                self.warn.append(f"{pid} {p.get('name')} : dist_text {p['dist_text'][0]} ≠ {dist_label(d)[0]} calculé depuis l'hôtel")
            mm = re.search(r"(\d+) min (?:à pied )?(?:de l(?:'|’|&#x27;)hôtel|from the hotel)", p.get('why') or '')
            if mm and d <= 2.5 and abs(int(mm.group(1)) - d * 1.3 / 5 * 60) > 4:
                self.warn.append(f"{pid} {p.get('name')} : « {mm.group(0)} » dans why, ~{round(d * 1.3 / 5 * 60)} min calculé")
        r, n = res.get('rating'), res.get('userRatingCount') or 0
        e = dict(cat=cat, num=num, name=p.get('name') or res['displayName']['text'],
                 cuisine=p.get('cuisine'), to=p.get('to'), why=clean(p.get('why') or '') or None, flag=p.get('flag'),
                 dist=dist, walk=walk, km=d, rating=fr_dec(r, 1) if r else '—', reviews=fr_int(n),
                 url=p.get('url') or maps_url(res, p.get('q') or p.get('name')), addr=p.get('addr') or short_addr(res, self.city_words),
                 lat=loc[0], lng=loc[1], res=res, p=p)
        if p.get('ra'):
            e['ra'] = str(p['ra'])
        if p.get('link'):
            e['link'], e['linkLabel'] = p['link'], p.get('link_label') or 'Fiche'
        if p.get('src_label'):
            e['srcLabel'] = p['src_label']
        self.reg[pid] = e
        self.order.append(pid)

    def by_cat(self, cat):
        return sorted([k for k in self.order if self.reg[k]['cat'] == cat], key=lambda k: self.reg[k]['num'])

    # ---------------- tokens

    def gm(self, url, name):
        return (f'<a class="gm" href="{esc(url)}" target="_blank" rel="noopener" '
                f'aria-label="{esc(name)} dans Google Maps">Maps ↗</a>')

    def pin(self, pid, mini=True):
        e = self.reg[pid]
        label = '★' if e['cat'] == 'h' else str(e['num'])
        if mini:
            return (f'<button type="button" class="bul mini cat-{e["cat"]}" data-pin="{pid}" '
                    f'aria-label="{esc(e["name"])} sur la carte">{label}</button>')
        return (f'<button type="button" class="bul cat-{e["cat"]}" data-pin="{pid}" '
                f'aria-label="Voir {esc(e["name"])} sur la carte">{label}</button>')

    def line_badges(self, names):
        out = []
        for n in names.split():
            c = self.lines.get(n, '#55606D')
            bg, ink = (c, '#fff') if isinstance(c, str) else (c[0], c[1])
            out.append(f'<span class="line" style="background:{bg};color:{ink}">{esc(n)}</span>')
        return '<span class="lines">' + ''.join(out) + '</span>'

    def expand(self, s):
        if not s:
            return ''

        def rep(m):
            t = m.group(1)
            if t.startswith('private:'):   # 18.12.2026: his bookings / e-mails, kept out of the public copy
                return '' if self.public else t[8:]
            if t.startswith('lines:'):
                return self.line_badges(t[6:])
            if t.startswith('maps:'):
                label, _, q = t[5:].partition('|')
                return self.gm(q if q.startswith('http') else gmaps_search(q or label), label)
            if t not in self.reg:
                if t in (self.cur.get('places') or {}):
                    return ''  # place dropped (closed or not found): already reported
                raise BuildError(f'[[{t}]] : lieu inconnu')
            # number and « Maps ↗ » stay on the same line (12.11.2026, « les numéros ne sont pas super alignés »)
            return '<span class="pm">' + self.pin(t) + self.gm(self.reg[t]['url'], self.reg[t]['name']) + '</span>'
        return re.sub(r'\[\[([^\]]+)\]\]', rep, s)

    # ---------------- helpers

    def sechead(self, eyebrow, title=None, note=None):
        h = f'  <div class="sechead">\n    <p class="eyebrow">{eyebrow}</p>\n'
        if title:
            h += f'    <h2>{title}</h2>\n'
        if note:
            h += f'    <p class="note">{self.expand(note)}</p>\n'
        return h + '  </div>\n'

    def sec(self, name):
        return (self.cur.get('sections') or {}).get(name) or {}

    def hours(self, pid, days=None):
        return hours_line(self.reg[pid]['res'], days or self.days)

    def small_line(self, pid, info=None, origin=None, days=None):
        e = self.reg[pid]
        if origin:
            d = km(origin[0], (e['lat'], e['lng']))
            dist = dist_label(d)[0] + ' ' + origin[1]
        else:
            dist = e['dist']
        parts = [dist]
        if e['rating'] != '—':
            parts.append(e['rating'] + ' ★')
        info = info if info is not None else self.hours(pid, days)
        if info:
            parts.append(info)
        return ' · '.join(parts)

    # ---------------- sections

    def header(self):
        c = self.cur
        h = self.reg['h1']
        hc = c.get('hotel') or {}
        eyebrow = c.get('eyebrow') or f"{self.cfg['city']} · {fr_range(self.days[0], self.days[-1])}"
        alerts = '' if self.public else ''.join(
            f'<div class="alert"><b>{a.get("label", "À vérifier") if isinstance(a, dict) else "À vérifier"}</b><p>{self.expand(a["html"] if isinstance(a, dict) else a)}</p></div>'
            for a in c.get('alerts', []))
        return (f'<header id="top">\n  <div class="topline">\n    <p class="eyebrow">{eyebrow}</p>\n'
                f'    <p class="eyebrow">Mis à jour le {fr_day(TODAY, dow=False, year=True)}</p>\n  </div>\n'
                f'  <h1>{c.get("title") or esc(self.cfg["city"])}</h1>\n'
                f'  <p class="lede">{self.expand(c.get("lede", ""))}</p>\n\n'
                f'  <div class="hotel">\n    <div class="star" aria-hidden="true">★</div>\n    <div>\n'
                f'      <h3>{esc(h["name"])} {self.gm(h["url"], h["name"])}</h3>\n'
                f'      <p class="meta">{self.expand(hc.get("meta") or esc(h["addr"]))}</p>\n    </div>\n'
                f'    <div class="g"><strong>{h["rating"]} ★</strong>{h["reviews"]} avis Google</div>\n  </div>\n'
                + (f'\n  <div class="alerts">\n    {alerts}\n  </div>\n' if alerts else '')
                + '</header>\n')

    def programme(self):
        s = self.sec('programme')
        if not s.get('days'):
            return ''
        lat, lng = self.hotel
        days = []
        for d in s['days']:
            day = dt.date.fromisoformat(d['date'])
            rise, set_ = sun_times(lat, lng, day, self.utc_min)
            sub = d.get('sub') or f'lever {rise}<br>coucher {set_}'
            slots = []
            for sl in d.get('slots', []):
                tag = f'<span class="tag t-{sl.get("tag", "x")}">{sl["label"]}</span>' if sl.get('label') else ''
                cls = f' class="{sl["class"]}"' if sl.get('class') else ''
                slots.append(f'        <li{cls}><span class="t">{sl.get("t", "")}</span><span class="what">{tag}{self.expand(sl["html"])}</span></li>')
                for pid in re.findall(r'\[\[([rbncs]\d+)\]\]', sl['html']):
                    if pid in self.reg and day in closed_days(self.reg[pid]['res'], [day]):
                        self.warn.append(f'programme {d["date"]} {sl.get("t", "")} : {self.reg[pid]["name"]} est fermé ce jour-là selon Google')
            title = f'<h3>{d["title"]}</h3>' if d.get('title') else ''
            days.append(f'    <article class="day">\n      <div class="date"><span class="num">{day.day}</span>'
                        f'<span class="dow">{DOW[day.weekday()]}</span><span class="sub">{sub}</span></div>\n'
                        f'      {title}<ul class="slots">\n' + '\n'.join(slots) + '\n      </ul>\n    </article>')
        note = s.get('note')
        if note is None:
            note = 'Une proposition, à piocher. Les numéros renvoient aux listes plus bas et à la carte.'
        return ('<section id="programme">\n' + self.sechead(s.get('eyebrow', 'Programme'), s.get('title', 'Jour par jour'), note)
                + '  <div class="days">\n' + '\n'.join(days) + '\n  </div>\n</section>\n')

    def agenda(self):
        """Every day of the stay: vernissages, galleries, talks, cheap evening outings (artguide, ArtRabbit, local lists),
        then a table of the galleries and shows to see (outings whose place has "table": "agenda")."""
        s = self.sec('agenda')
        if not s.get('days'):
            return ''
        days = []
        for d in s['days']:
            day = dt.date.fromisoformat(d['date'])
            lis = []
            for it in d.get('items', []):
                small = self.expand(it.get('small', ''))
                head = f'<p class="ag-h">{self.expand(it["head"])}</p>' if it.get('head') else ''
                lis.append(f'<li><span class="ag-t">{it.get("t", "")}</span><div class="ag-w">{head}'
                           + (f'<p>{self.expand(it["html"])}</p>' if it.get('html') else '')
                           + (f'<small>{small}</small>' if small else '') + '</div></li>')
            sub = f'<span>{d["sub"]}</span>' if d.get('sub') else ''
            days.append(f'<article class="ag-day"><h3>{DOW_S[day.weekday()].capitalize()} {day.day}{sub}</h3><ul class="ag-list">{"".join(lis)}</ul></article>')
        table = ''
        if [k for k in self.by_cat('n') if self.reg[k]['p'].get('table') == 'agenda']:
            self.sorties()  # defines the outing row renderer
            table = (f'  <h3 class="ag-sub">{s.get("table_title", "Galeries et expos à voir")}</h3>\n'
                     + (f'  <p class="note">{self.expand(s["table_note"])}</p>\n' if s.get('table_note') else '')
                     + self.table('n', ['#', 'Quoi', 'Quand', "Depuis l'hôtel", 'Google', 'Pourquoi'], self._outing_row, where='agenda'))
        return ('<section id="agenda">\n' + self.sechead(s.get('eyebrow', 'Agenda'), s.get('title', 'Vernissages, galeries et sorties'), s.get('note'))
                + '  <div class="ag-days">\n' + '\n'.join(days) + '\n  </div>\n' + table + '</section>\n')

    def cards(self, cards, origin=None, days=None):
        out = []
        for card in cards:
            lis = []
            for it in card.get('items', []):
                pid = it['id']
                if pid not in self.reg:
                    continue
                e = self.reg[pid]
                why = self.expand(it.get('why') or e['why'] or '')
                small = esc(it['small']) if it.get('small') else self.small_line(pid, it.get('info'), origin, days)
                lis.append(f'<li><span class="who">{self.pin(pid)} <b>{esc(it.get("name") or e["name"])}</b> {self.gm(e["url"], e["name"])}</span>'
                           f'<span class="why">{why}</span><small>{small}</small></li>')
            foot = f'<p class="selfoot">{self.expand(card["foot"])}</p>' if card.get('foot') else ''
            out.append(f'<article class="selcard cat-{card.get("cat", "r")}"><h3>{card["title"]}</h3><ul class="sellist">{"".join(lis)}</ul>{foot}</article>')
        return '\n'.join(out)

    def selection(self):
        s = self.sec('selection')
        if not s.get('cards'):
            return ''
        notes = ''.join(f'\n    <p><b>{n["title"]} :</b> {self.expand(n["html"])}</p>' for n in s.get('notes', []))
        return ('<section id="selection">\n' + self.sechead(s.get('eyebrow', 'Notre sélection'), s.get('title', 'Où manger, boire et sortir'), s.get('note'))
                + '  <div class="sel">\n' + self.cards(s['cards']) + '\n  </div>'
                + (f'\n  <div class="selnotes">{notes}\n  </div>' if notes else '') + '\n</section>\n')

    def walks(self):
        out = []
        for w in (self.cur.get('sections') or {}).get('walks', []):
            origin = None
            if w.get('from'):
                a = w['from']
                if a.get('id') in self.reg:
                    e = self.reg[a['id']]
                    origin = ((e['lat'], e['lng']), a.get('label', 'de ' + e['name']))
                elif a.get('lat') is not None:
                    origin = ((a['lat'], a['lng']), a.get('label', ''))
            steps = ''.join(f'\n    <li><b>{st["b"]}</b><p>{self.expand(st["html"])}</p></li>' for st in w.get('steps', []))
            out.append(f'<section id="{w["id"]}">\n' + self.sechead(w.get('eyebrow', 'Balade'), w.get('title'), w.get('note'))
                       + f'  <ol class="wb-steps">{steps}\n  </ol>\n'
                       + (f'  <div class="sel">\n{self.cards(w.get("cards", []), origin, [dt.date.fromisoformat(x) for x in w.get("days", [])] or None)}\n  </div>\n' if w.get('cards') else '')
                       + '</section>\n')
        return '\n'.join(out)

    def soirees(self):
        s = self.sec('soirees')
        ns = nights(self.trip, self.cur)
        if not ns:
            return ''
        cfg = self.cur.get('nights') or {}
        ov = cfg.get('events') or {}
        cal = [str(x) for x in cfg.get('calendar', [])]
        club_by_ra = {e['ra']: k for k, e in self.reg.items() if e['cat'] == 'c' and e.get('ra')}
        club_by_name = {e['name'].lower(): k for k, e in self.reg.items() if e['cat'] == 'c'}
        out = []
        for d, evs, extra in ns:
            day = dt.date.fromisoformat(d)
            top = max([e['attending'] for e in evs] + [0])
            lis = []
            for e in evs:
                o = ((cfg.get('events_by_date') or {}).get(d) or {}).get(e['id']) or ov.get(e['id'], {})
                v = e['venue']
                hl = o['hl'] if 'hl' in o else (e['id'] in cal or (e['attending'] == top and top > 0))
                pick = o.get('pick')
                if pick is None:
                    pick = 'Dans ton agenda' if e['id'] in cal else ('Le plus suivi' if e['attending'] == top and top > 0 else '')
                pick_html = f'<span class="pick{" cal" if e["id"] in cal else ""}">{pick}</span>' if pick else ''
                cid = club_by_ra.get(e['id']) or club_by_name.get((v.get('name') or '').lower())
                if o.get('gm'):
                    gm = self.gm(o['gm'][0], o['gm'][1])
                elif venue_tba(v.get('name')):  # 19.12.2026 (Barcelona): a « TBA, Barcelona » search lands anywhere
                    gm = ''
                elif cid:
                    gm = self.gm(self.reg[cid]['url'], self.reg[cid]['name'])
                else:
                    gm = self.gm(gmaps_search(f"{v.get('name')}, {v.get('address') or self.cfg['city']}"), v.get('name') or e['title'])
                if o.get('meta'):
                    meta = self.expand(o['meta'])
                else:
                    bits = [('Lieu pas encore annoncé' if venue_tba(v.get('name')) else esc(v.get('name') or ''))
                            + (f", {esc(v['area'])}" if v.get('area') and v['area'] not in (self.cfg['city'], 'All') else '')]
                    if e.get('end'):
                        bits[0] += f", jusqu'à {int(e['end'][11:13])} h"
                    if e['artists']:
                        bits.append(esc(', '.join(e['artists'][:10])))
                    if e.get('cost'):
                        bits.append(esc(e['cost']))
                    if v.get('lat'):
                        bits.append('~' + dist_label(km(self.hotel, (v['lat'], v['lng'])))[0] + " de l'hôtel")
                    meta = ' · '.join(b for b in bits if b)
                time_ = o.get('time') or (e.get('start') or '')[11:16]
                hlc = ' class="hl"' if hl else ''
                lis.append(f'        <li{hlc}><span class="time">{time_}</span><span class="ttl">'
                           f'<a href="{esc(e["url"])}" target="_blank" rel="noopener">{esc(o.get("title") or e["title"])}</a>{pick_html}</span>'
                           f'<span class="att">{esc(o["att"]) if o.get("att") else fr_int(e["attending"])}</span><span class="meta">{" · ".join(x for x in (meta, gm) if x)}</span></li>')
            ra_lis, lis = lis, []
            for x in extra:
                hlc = ' class="hl"' if x.get('hl') else ''
                lis.append(f'        <li{hlc}><span class="time">{x.get("time", "")}</span><span class="ttl">'
                           f'<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x["title"])}</a>'
                           + (f'<span class="pick cal">{x["pick"]}</span>' if x.get('pick') else '')
                           + f'</span><span class="att">{x.get("att", "")}</span><span class="meta">{self.expand(x.get("meta", ""))}</span></li>')
            # extras (festival, non-RA nights) go first with "extra_first" (18.12.2026, Barcelona: Sónar before the RA list)
            lis = lis + ra_lis if cfg.get('extra_first') else ra_lis + lis
            notes = (cfg.get('notes') or {}).get(d) or []
            after = ''.join(f'\n      <p class="note">{self.expand(n)}</p>' for n in ([notes] if isinstance(notes, str) else notes))
            ul = ('      <ul class="ralist">\n' + '\n'.join(lis) + '\n      </ul>') if lis else ''
            out.append(f'    <div class="night">\n      <h3>{DOW[day.weekday()].capitalize()} {day.day}<span>{MON[day.month - 1]}</span></h3>\n'
                       f'{ul}{after}\n    </div>')
        ra = self.trip.data('ra.json', {}) or {}
        note = s.get('note') or (f'Liste RA au {fr_day(TODAY, dow=False, year=True)}, classée par nombre de personnes inscrites « going » (chiffre à droite).')
        eyebrow = s.get('eyebrow') or f'Resident Advisor · {DOW[self.days[0].weekday()]} → {DOW[self.days[-1].weekday()]}'
        return ('<section id="soirees">\n' + self.sechead(eyebrow, s.get('title', 'Les soirées électro'), note)
                + '  <div class="nights">\n' + '\n'.join(out) + '\n  </div>\n</section>\n')

    def carte(self):
        maps = {v: self.trip.data(f'map_{v}.json') for v in ('zoom', 'city')}
        if not maps['zoom'] or not maps['city']:
            self.warn.append('cartes absentes : lance « maps »')
            return ''
        s = self.sec('carte')

        def merc(lat, lng):
            return (lng + 180) / 360, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2

        def pins(view):
            m = maps[view]
            S, W, N, E = m['bbox']
            x0, y0 = merc(N, W)
            x1, y1 = merc(S, E)
            out = []
            # pins kept from an imported page: same place, order and label
            kept = (self.cur.get('map_pins') or {}).get(view) or []
            done = set()
            for x in kept:
                # the hotel is always placed from its position, so a hotel change moves the star (21.11.2026)
                if x['id'] not in self.reg or x['id'] == 'h1':
                    continue
                done.add(x['id'])
                out.append(f'<button type="button" class="pin {esc(x["cls"])}" data-id="{x["id"]}" style="left:{x["left"]:.2f}%;top:{x["top"]:.2f}%" '
                           f'aria-label="{esc(x["aria"])}"><span>{x["label"]}</span></button>')
            first = [k for k in (self.cur.get('order') or []) if k in self.reg and k != 'h1']
            ids = first + [k for k in self.order if k != 'h1' and k not in first] + ['h1']
            for k in ids:
                if k in done:
                    continue
                e = self.reg[k]
                x, y = merc(e['lat'], e['lng'])
                fx, fy = (x - x0) / (x1 - x0), (y - y0) / (y1 - y0)
                lab = '★' if e['cat'] == 'h' else str(e['num'])
                if not (0.005 <= fx <= 0.995 and 0.005 <= fy <= 0.995):
                    # off the whole-city map: a pin on the edge with direction and distance (DC page, 12.11.2026)
                    if view != 'city' or e['km'] > 60:
                        continue
                    arrow = '↓' if fy > 1 else '↑' if fy < 0 else '→' if fx > 1 else '←'
                    fx, fy = min(max(fx, 0.03), 0.97), min(max(fy, 0.03), 0.97)
                    where = e['p'].get('area') or e.get('cuisine') or e['name']
                    where = re.split(r'[(,/]', where)[0].strip()
                    out.append(f'<button type="button" class="pin pin-edge cat-{e["cat"]}" data-id="{k}" style="left:{fx * 100:.2f}%;top:{fy * 100:.2f}%" '
                               f'aria-label="{self.cats[e["cat"]]} {lab} : {esc(e["name"])}, hors carte"><span>{arrow} {lab} {esc(where)}, {e["dist"]}</span></button>')
                    continue
                out.append(f'<button type="button" class="pin cat-{e["cat"]}" data-id="{k}" style="left:{fx * 100:.2f}%;top:{fy * 100:.2f}%" '
                           f'aria-label="{self.cats[e["cat"]]} {lab} : {esc(e["name"])}"><span>{lab}</span></button>')
            return ''.join(out)
        present = [c for c in 'rbncs' if self.by_cat(c)]
        chips = '\n'.join(f'      <button type="button" class="chip cat-{c}" data-cat="{c}" aria-pressed="true"><i></i>{(s.get("chips") or {}).get(c, CHIPS[c])}</button>' for c in present)
        legend_txt = s.get('legend') or {}
        auto_leg = {'r': f'{len(self.by_cat("r"))} restos', 'b': f'{len(self.by_cat("b"))} bars', 'n': f'{len(self.by_cat("n"))} sorties, expos et pop-ups',
                    'c': 'Clubs des soirées RA', 's': f'{len(self.by_cat("s"))} boutiques'}
        legend = [f'        <div class="cat-h"><i></i>{legend_txt.get("h") or "Ton hôtel, " + esc(self.reg["h1"]["name"])}</div>']
        legend += [f'        <div class="cat-{c}"><i></i>{legend_txt.get(c) or auto_leg[c]}</div>' for c in present]
        inner = ''.join(
            f'<div class="mapinner" data-view="{v}" style="aspect-ratio:{maps[v]["vw"]}/{maps[v]["vh"]}"{" hidden" if v == "city" else ""}>{maps[v]["svg"]}{pins(v)}</div>\n'
            for v in ('zoom', 'city'))
        return ('<section id="carte">\n' + self.sechead('Carte', s.get('title', 'Tout ce qui est dans ce site'),
                                                        s.get('note', "Touche un point pour voir la fiche. « Autour de l'hôtel » couvre le quartier, « Toute la ville » ajoute le reste."))
                + '  <div class="maptools">\n    <div class="seg" role="group" aria-label="Vue de la carte">\n'
                  '      <button type="button" id="v-zoom" aria-pressed="true">Autour de l\'hôtel</button>\n'
                  '      <button type="button" id="v-city" aria-pressed="false">Toute la ville</button>\n    </div>\n'
                  f'    <div class="chips" role="group" aria-label="Afficher ou masquer une catégorie">\n{chips}\n    </div>\n  </div>\n'
                  '  <div class="mapgrid">\n    <div>\n      <div class="mapbox" id="mapbox">\n' + inner
                + '      </div>\n      <div class="mapfoot"><span>Fond de carte © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">contributeurs OpenStreetMap</a></span><span>Points placés d\'après Google Maps</span></div>\n'
                  '    </div>\n    <div class="side">\n      <div class="detail" id="detail" aria-live="polite">\n        <p class="eyebrow">Fiche</p>\n'
                  '        <p class="empty">Touche un point de la carte ou un numéro dans les listes.</p>\n      </div>\n      <div class="legend">\n'
                + '\n'.join(legend) + '\n      </div>\n    </div>\n  </div>\n</section>\n')

    def table(self, cat, cols, row_fn, where=None):
        ids = [k for k in self.by_cat(cat) if where is None or (self.reg[k]['p'].get('table') or '') == where]
        groups = []
        for k in sorted(ids, key=lambda k: self.reg[k]['num']):
            g = self.reg[k]['p'].get('group') or ''
            for name, members in groups:
                if name == g:
                    members.append(k)
                    break
            else:
                groups.append((g, [k]))
        head = ('<div class="tablebox"><table class="list cat-' + cat + '"><colgroup><col class="w-num"><col class="w-name"><col class="w-to">'
                '<col class="w-dist"><col class="w-g"><col class="w-why"></colgroup><thead><tr>'
                + ''.join(f'<th scope="col">{c}</th>' for c in cols) + '</tr></thead>')
        body = []
        for g, members in groups:
            rows = '\n'.join(row_fn(k) for k in members)
            gh = f'<tr class="grp-head"><th colspan="6" scope="rowgroup"><span>{esc(g)}</span><span class="cnt">{len(members)}</span></th></tr>\n' if g else ''
            body.append(f'<tbody class="grp">{gh}{rows}</tbody>')
        return head + ''.join(body) + '</table></div>\n'

    def row(self, k, to_cell, why_extra='', name_small=None, attrs=''):
        e = self.reg[k]
        # outings show the address only; their "cuisine" is the sheet's eyebrow (dates, hours)
        small = name_small if name_small is not None else ' · '.join(x for x in ((e.get('cuisine') if e['cat'] != 'n' else None), e['addr']) if x)
        flag = ''
        if e.get('flag'):
            cls = e['p'].get('flag_class') or next((c for pat, c in FLAG_CLASS if re.search(pat, e['flag'], re.I)), 'f-walk')
            flag = f' <span class="flag {cls}">{esc(e["flag"])}</span>'
        why = self.expand(e['p'].get('why') or '')
        p = e['p']
        if p.get('src_html'):
            why_extra = f'<span class="src">{self.expand(p["src_html"])}</span>' + why_extra
        elif p.get('src'):
            src = f'<a href="{esc(p["src_url"])}" target="_blank" rel="noopener">{esc(p["src"])}</a>' if p.get('src_url') else esc(p['src'])
            why_extra = f'<span class="src">{src}</span>' + why_extra
        elif e['cat'] in 'rb' and not p.get('no_hours') and (self.cur.get('sections') or {}).get('row_hours', True):
            hl = self.hours(k)
            if hl:
                why_extra = f'<span class="src">Google : {esc(hl)}</span>' + why_extra
        g = (f'<strong>{e["rating"]} ★</strong><small>{e["reviews"]} avis</small>' if e['rating'] != '—' else '<strong>—</strong><small>pas de note</small>')
        return (f'<tr data-id="{k}"{attrs}>\n<td class="c-num">{self.pin(k, mini=False)}</td>\n'
                f'<td class="c-name"><a href="{esc(e["url"])}" target="_blank" rel="noopener">{esc(e["name"])}</a><small>{esc(small)}</small></td>\n'
                f'<td class="c-to">{to_cell}</td>\n'
                f'<td class="c-dist fig"><strong>{e["dist"]}</strong><small>{e["walk"]}</small></td>\n'
                f'<td class="c-g fig">{g}</td>\n'
                f'<td class="c-why">{why}{flag}{why_extra}</td>\n</tr>')

    def list_section(self, sid, cat, default_eyebrow, default_title, cols):
        if not self.by_cat(cat):
            return ''
        s = self.sec(sid)

        cols = list(cols)
        if s.get('col_to'):
            cols[2] = s['col_to']

        def r(k):
            e = self.reg[k]
            return self.row(k, f'<span class="to">{esc(e.get("to") or "")}</span>')
        return (f'<section id="{sid}" class="cat-{cat}">\n' + self.sechead(s.get('eyebrow', default_eyebrow), s.get('title', default_title), s.get('note'))
                + self.table(cat, cols, r) + '</section>\n')

    def status(self, k):
        """Status pill for an outing: open during the stay, not yet, over, or to confirm."""
        e = self.reg[k]
        p = e['p']
        if p.get('status'):
            st, label = p['status']
        else:
            w = p.get('when') or {}
            a = dt.date.fromisoformat(w['from']) if w.get('from') else None
            b = dt.date.fromisoformat(w['to']) if w.get('to') else None
            if not w:
                st, label = 'unk', 'À confirmer'
            elif a and a > self.days[-1]:
                st, label = 'warn', 'Pas encore'
            elif b and b < self.days[0]:
                st, label = 'warn', 'Terminé'
            else:
                st, label = 'ok', 'Ouvert pendant ton séjour'
        sub = p.get('sub')
        if sub is None:
            w = p.get('when') or {}
            bits = []
            if w.get('from') or w.get('to'):
                fa = fr_day(dt.date.fromisoformat(w['from']), dow=False, year=True) if w.get('from') else ''
                fb = fr_day(dt.date.fromisoformat(w['to']), dow=False, year=True) if w.get('to') else ''
                bits.append(f'{fa} → {fb}' if fa and fb else (f'dès le {fa}' if fa else f"jusqu'au {fb}"))
            shut = closed_days(e['res'], self.days)
            if shut:
                bits.append('fermé ' + ', '.join(DOW_S[d.weekday()] for d in shut))
            sub = ' · '.join(bits)
        return f'<span class="status s-{st}">{label}</span>' + (f'<small>{esc(sub)}</small>' if sub else '')

    def sorties(self):
        if not self.by_cat('n'):
            return ''
        s = self.sec('sorties')
        sid = s.get('id', 'sorties')

        def r(k):
            p = self.reg[k]['p']
            extra = ''
            if p.get('links'):
                extra += '<span class="srcs">' + ''.join(f'<a href="{esc(l["url"])}" target="_blank" rel="noopener">{esc(l["label"])} ↗</a>' for l in p['links']) + '</span>'
            return self.row(k, self.status(k), why_extra=extra)
        self._outing_row = r
        if not [k for k in self.by_cat('n') if not self.reg[k]['p'].get('table')]:
            return ''
        return (f'<section id="{sid}" class="cat-n">\n' + self.sechead(s.get('eyebrow', 'Expos, pop-ups et sorties'), s.get('title', 'Ce qui se passe pendant ton séjour'),
                                                                  s.get('note', 'La pastille indique si c\'est ouvert pendant ton séjour.'))
                + self.table('n', ['#', 'Quoi', 'Quand', "Depuis l'hôtel", 'Google', 'Pourquoi'], r, where='')
                + self.more() + '</section>\n')

    def more(self):
        """« Pour en trouver d'autres sur place »: the sources registry, filled with this city's settings."""
        reg = json.load(open(os.path.join(HERE, 'sources.json'), encoding='utf-8'))
        vals = dict(self.cfg)
        to = self.trip.data('timeout.json', {}) or {}
        wk = next((L['url'] for L in to.get('lists', []) if L.get('kind') == 'week' and not L.get('error')), None)
        if wk:
            vals['timeout_week'] = wk
        vals.setdefault('secret_name', 'Secret ' + self.cfg['city'])
        groups = []
        for g in reg['more']:
            lis = []
            for it in g['items']:
                need = it.get('need')
                if need and not vals.get(need):
                    continue
                try:
                    url, name = it['url'].format(**vals), it['name'].format(**vals)
                except KeyError:
                    continue
                lis.append(f'<li><a href="{esc(url)}" target="_blank" rel="noopener"><b>{esc(name)} ↗</b></a><span>{esc(it["what"])}</span></li>')
            if g['group'] == 'Pop-ups et sorties':
                for loc in self.cfg.get('local', []):
                    lis.append(f'<li><a href="{esc(loc["url"])}" target="_blank" rel="noopener"><b>{esc(loc["name"])} ↗</b></a><span>{esc(loc["what"])}</span></li>')
            if lis:
                groups.append(f'<div class="tip"><span class="k">{g["group"]}</span><ul>{"".join(lis)}</ul></div>')
        if not groups:
            return ''
        return ('  <div class="sechead" style="margin-top:28px"><h3>Pour en trouver d\'autres sur place</h3>'
                '<p class="note">Les listes à rouvrir pendant le séjour, en plus de Time Out.</p></div>\n'
                '  <div class="more">' + ''.join(groups) + '</div>\n')

    def embedded(self, name):
        """A block kept as written (the Shop Finder): <trip>/<name>/section.html (section.<lang>.html), style.css, script.js."""
        d = self.trip.path(name)
        read = lambda f: open(os.path.join(d, f), encoding='utf-8').read() if os.path.exists(os.path.join(d, f)) else ''
        sec = read(f'section.{self.lang}.html') if self.lang != 'fr' else ''
        return sec or read('section.html'), read('style.css'), read('script.js')

    def shopping(self):
        s = self.sec('shopping')
        if s.get('embed'):
            html_, css, js = self.embedded(s['embed'])
            if html_:
                self.extra_css.append(css)
                self.extra_js.append(js)
                return html_.rstrip() + '\n'
        if not self.by_cat('s'):
            return ''
        refs = []
        for k in self.by_cat('s'):
            for r in self.reg[k]['p'].get('refs', []):
                if r not in refs:
                    refs.append(r)
        bar = ''
        if len(refs) > 1:
            bar = ('  <div class="maptools"><div class="seg" id="shop-refs" role="group" aria-label="Filtrer par boutique de référence">'
                   + ''.join(f'<button type="button" data-ref="{esc(r)}" aria-pressed="{str(r == "Tous").lower()}">{esc(r)}</button>' for r in ['Tous'] + refs)
                   + '</div></div>\n')

        def r(k):
            p = self.reg[k]['p']
            to = f'<span class="to">{esc(" · ".join(p.get("refs", [])))}</span>' + (f'<small>score {p["score"]}</small>' if p.get('score') else '')
            small = ' · '.join(x for x in (p.get('area'), self.reg[k]['addr']) if x)
            extra = f' <span class="src">{esc(", ".join(p.get("brands", [])))}</span>' if p.get('brands') else ''
            return self.row(k, to, why_extra=extra, name_small=small, attrs=f' data-refs="{esc("|".join(p.get("refs", [])))}"')
        return ('<section id="shopping" class="cat-s">\n' + self.sechead(s.get('eyebrow', 'Shopping'), s.get('title', 'Les boutiques pour ton style'), s.get('note'))
                + bar + self.table('s', ['#', 'Boutique', 'Correspond à', "Depuis l'hôtel", 'Google', 'Pourquoi'], r) + '</section>\n')

    def hotels(self):
        """Hotel search (18.11.2026, « ajouter la recherche d'hotel dans le process du city explorer »).
        Rows come from data/hotels.json (`city_explorer.py hotels`, ce_hotels.py: Time Out + Booking.com + Google);
        curation sections.hotels picks and explains them: {eyebrow, title, note, top, rows [{key, why, pick, pool, pool_src}]}.
        19.12.2026 (Barcelona, « ajoute un onglet "<1000 CHF" … avec annulation gratuite et piscine »): `tabs` instead of
        `rows`, [{label, note, free_cancel, rows}], one table per tab behind a segmented control; `free_cancel` shows the
        cheapest Booking offer with free cancellation (ce_hotels.best_offer)."""
        s = self.sec('hotels')
        data = self.trip.data('hotels.json') or {}
        tabs = [t for t in (s.get('tabs') or [dict(rows=s.get('rows') or [])]) if t.get('rows')]
        if not tabs or not data.get('rows'):
            return ''
        from ce_hotels import booking_urls, booking_hotel_url, best_offer
        en = self.lang == 'en'
        by_key = {r['key']: r for r in data['rows']}
        q = data['search']
        cur = '$' if q.get('currency', 'USD') == 'USD' else q['currency'] + ' '
        ci, co = dt.date.fromisoformat(q['checkin']), dt.date.fromisoformat(q['checkout'])
        n = (co - ci).days
        seen = dt.date.fromisoformat(data['fetched'][:10])
        area = q['areas'][0]
        short_title = lambda t: re.split(r'\s*[|:]\s*', t)[0]  # « 13 Best Soho Hotels 2025 | Hot to Trot… » → before the bar
        shown = []

        def table(tab):
            # 18.12.2026 (Barcelona, « est-ce qu'il y a une piscine ? »): a « Piscine » column when a curation row has `pool`
            # (short text, `pool_src` = where it was read); « Non… » / « Inconnu… » in grey
            has_pool = any(x.get('pool') for x in tab['rows'])
            rows = []
            for i, x in enumerate(tab['rows'], 1):
                r = by_key.get(x['key'])
                if not r:
                    self.warn.append(f"hôtel « {x['key']} » absent de data/hotels.json (relance « hotels »)")
                    continue
                b = r.get('booking')
                if tab.get('free_cancel'):
                    fb = best_offer(b, free_cancel=True)
                    if b and not fb:
                        self.warn.append(f"hôtel « {x['key']} » : aucune offre Booking avec annulation gratuite")
                    b = fb or b
                shown.append(b)
                to = '<br>'.join(
                    f'<a href="{esc(t["url"])}" target="_blank" rel="noopener">{esc(short_title(t["title"]))}</a> · '
                    + (f'#{t["rank"]}' if en else f'n° {t["rank"]}') for t in r['timeout'])
                to = to or ('<span class="to">not on Time Out</span>' if en else '<span class="to">pas dans Time Out</span>')
                if b and not b['unavailable']:
                    was = f' <s>{cur}{fr_int(b["original"])}</s>' if b.get('original') else ''
                    per = (f' · {n} nights' if en else f' · {n} nuits') if n > 1 else ''
                    price = (f'<strong>{cur}{fr_int(b["price"])}</strong><small>{was.strip()}{per}</small>'
                             f'<small>Booking {fr_dec(b["score"], 1) if b.get("score") else "—"}/10</small>'
                             f'<small>{fr_int(b.get("reviews") or 0)}' + (' reviews' if en else ' avis') + '</small>')
                elif b:
                    price = '<strong>sold out</strong><small>on Booking</small>' if en else '<strong>complet</strong><small>sur Booking</small>'
                else:
                    price = '<strong>—</strong><small>not on Booking</small>' if en else '<strong>—</strong><small>pas sur Booking</small>'
                g = (f'<strong>{fr_dec(r["rating"], 1)} ★</strong><small>{fr_int(r["reviews"] or 0)} ' + ('reviews' if en else 'avis') + '</small>'
                     if r.get('rating') else '<strong>—</strong><small>' + ('no rating' if en else 'pas de note') + '</small>')
                tags = []
                if x.get('pick'):
                    tags.append(f'<span class="flag f-book">{"Our pick" if en else "Notre choix"}</span>')
                if b and not b['unavailable']:
                    if b.get('free_cancel'):
                        tags.append('free cancellation' if en else 'annulation gratuite')
                    if b.get('pay_at_hotel'):
                        tags.append('pay at the hotel' if en else 'paiement à l\'hôtel')
                    if b.get('breakfast'):
                        tags.append('breakfast included' if en else 'petit-déjeuner compris')
                    if b.get('room'):
                        tags.append(esc(b['room']))
                extra = ' · '.join(t for t in tags if not t.startswith('<span'))
                flag = ''.join(t for t in tags if t.startswith('<span'))
                d, walk = dist_label(r['km'])
                # 18.12.2026: Google Maps and Booking links on every hotel (« liens google maps et booking à chaque fois »)
                maps = r['maps'] or gmaps_search(f"{r['name']}, {self.cfg['city']}")
                pill = lambda u, lab, al: (f'<a class="gm" href="{esc(u)}" target="_blank" rel="noopener" '
                                           f'aria-label="{esc(r["name"])} {al}">{lab} ↗</a>')
                hl = ('<small class="hlinks">' + pill(maps, 'Google Maps', 'in Google Maps' if en else 'dans Google Maps')
                      + pill(booking_hotel_url(q, b, r['name']), 'Booking', 'on Booking.com' if en else 'sur Booking.com') + '</small>')
                pool = ''
                if has_pool:
                    pv = x.get('pool') or ('Unknown' if en else 'Inconnu')
                    grey = re.match(r'(Non|No\b|Inconnu|Unknown)', pv)
                    pool = (f'<td class="c-pool" data-k="{"Pool" if en else "Piscine"}">'
                            + (f'<span class="pool-no">{self.expand(pv)}</span>' if grey else self.expand(pv))
                            + (f'<small><a href="{esc(x["pool_src"])}" target="_blank" rel="noopener">source ↗</a></small>' if x.get('pool_src') else '')
                            + '</td>\n')
                rows.append(
                    f'<tr data-id="hotel-{esc(r["key"])}">\n<td class="c-num"><span class="bul cat-h" aria-hidden="true">{i}</span></td>\n'
                    f'<td class="c-name"><a href="{esc(maps)}" target="_blank" rel="noopener">{esc(r["name"])}</a>'
                    f'<small>{esc(short_addr({"shortFormattedAddress": r["addr"]}, self.city_words))} · {d} ' + (f'from the centre of {esc(area)}' if en else f'du centre de {esc(area)}') + '</small>'
                    + hl + '</td>\n'
                    f'<td class="c-to">{to}</td>\n<td class="c-dist fig">{price}</td>\n<td class="c-g fig">{g}</td>\n' + pool +
                    f'<td class="c-why">{self.expand(x.get("why") or "")} {flag}' + (f'<span class="src">{extra}</span>' if extra else '') + '</td>\n</tr>')
            if not rows:
                return ''
            cols = (['#', 'Hotel' if en else 'Hôtel', 'Time Out', ('Price · ' if en else 'Prix · ') + (fr_day(ci, dow=True)), 'Google']
                    + (['Pool' if en else 'Piscine'] if has_pool else []) + ['Why' if en else 'Pourquoi'])
            return ('<div class="tablebox"><table class="list cat-h"><colgroup><col class="w-num"><col class="w-name"><col class="w-to">'
                    '<col class="w-dist"><col class="w-g">' + ('<col class="w-pool">' if has_pool else '') + '<col class="w-why"></colgroup><thead><tr>'
                    + ''.join(f'<th scope="col">{c}</th>' for c in cols) + '</tr></thead>'
                    + '<tbody class="grp">' + '\n'.join(rows) + '</tbody></table></div>\n')

        tables = [table(t) for t in tabs]
        if not any(tables):
            return ''
        if len(tabs) > 1:
            bar = ('  <div class="maptools"><div class="seg" id="hotel-tabs" role="group" aria-label="'
                   + ('Hotel lists' if en else 'Listes d\'hôtels') + '">'
                   + ''.join(f'<button type="button" data-tab="{k}" aria-pressed="{str(k == 0).lower()}">{esc(t.get("label") or str(k + 1))}</button>'
                             for k, t in enumerate(tabs)) + '</div></div>\n')
            body = bar + ''.join(f'  <div class="htab" data-tab="{k}"{" hidden" if k else ""}>\n'
                                 + (f'  <p class="note htab-note">{self.expand(t["note"])}</p>\n' if t.get('note') else '') + tb + '  </div>\n'
                                 for k, (t, tb) in enumerate(zip(tabs, tables)) if tb)
        else:
            body = tables[0]
        # 18.12.2026 (Barcelona, 3 nights): total budget for the stay (trip.json hotel_search.budget_total [min, max]),
        # « taxes comprises » when every Booking card shown says so (his account: French, CHF, taxes included).
        # With tabs, each tab's note gives its own budget.
        bt = None if len(tabs) > 1 else q.get('budget_total')
        live = [b for b in shown if b and not b['unavailable']]
        taxed = bool(live) and all(b.get('taxes_included') for b in live)
        if en:
            bud = '' if len(tabs) > 1 else ', ' + (f'budget about {cur}{fr_int(bt[0])}–{fr_int(bt[1])} for the {n} nights' if bt else f'budget about {cur}{fr_int(q["budget"])} a night')
            auto = (f'Night{"s" if n > 1 else ""} of {fr_range(ci, co - dt.timedelta(days=1)) if n > 1 else fr_day(ci)} → {fr_day(co)}, {q.get("adults", 2)} adults'
                    f'{bud}. Booking.com prices for the whole stay, seen on {fr_day(seen, dow=False)}; '
                    + ('taxes and fees included. ' if taxed else 'hotel taxes may come on top. ')
                    + 'Time Out first, then Google ratings, as for the restaurants.')
        else:
            bud = '' if len(tabs) > 1 else ', ' + (f'budget d\'environ {cur}{fr_int(bt[0])}–{fr_int(bt[1])} pour les {n} nuits' if bt else f'budget d\'environ {cur}{fr_int(q["budget"])} par nuit')
            nuits = f'Nuits du {fr_day(ci)} au {fr_day(co)}' if n > 1 else f'Nuit du {fr_day(ci)} au {fr_day(co)}'
            auto = (f'{nuits}, {q.get("adults", 2)} adultes{bud}. '
                    f'Prix Booking.com pour tout le séjour, relevés le {fr_day(seen, dow=False)} ; '
                    + ('taxes et frais compris. ' if taxed else 'les taxes hôtelières peuvent s\'y ajouter. ')
                    + 'Time Out d\'abord, puis les notes Google, comme pour les restos.')
        links = ' '.join(f'<a class="gm" style="white-space:normal" href="{esc(u)}" target="_blank" rel="noopener">Booking · {esc(lab if not en else lab.replace(", par note", ", by rating"))} ↗</a>'
                         for lab, u in booking_urls(q))
        return (f'<section id="hotels" class="cat-h">\n'
                + self.sechead(s.get('eyebrow', 'Time Out · Booking · Google' if en else 'Time Out · Booking · Google'),
                               s.get('title', 'Where to sleep' if en else 'Où dormir'), (s.get('note') + ' ' if s.get('note') else '') + auto)
                + body + f'  <p class="note">{links}</p>\n</section>\n')

    def pratique(self):
        s = self.sec('pratique')
        if not s.get('tips') and not s.get('stations'):
            return ''
        tips = [f'    <div class="tip"><span class="k">{t["k"]}</span><p>{self.expand(t["html"])}</p></div>' for t in s.get('tips', [])]
        if s.get('stations'):
            st = ''.join(f'\n        <li>{self.line_badges(x["lines"]) if x.get("lines") else ""}{esc(x["name"])}<span class="m">{x.get("m", "")}</span></li>' for x in s['stations'])
            tips.insert(s.get('stations_at', len(tips)), f'    <div class="tip">\n      <span class="k">{s.get("stations_title", "Métro")}</span>\n      <ul class="stations">{st}\n      </ul>\n    </div>')
        return ('<section id="pratique">\n' + self.sechead('Pratique', s.get('title', 'Avant de partir'))
                + '  <div class="tips">\n' + '\n'.join(tips) + '\n  </div>\n</section>\n')

    def limites(self):
        items = list((self.cur.get('sections') or {}).get('limites', []))
        if not (self.cur.get('sections') or {}).get('limites_no_auto'):
            items.append('Temps à pied estimés à partir de la distance à vol d\'oiseau × 1,3, à 5 km/h. Les trajets en métro et en taxi sont des ordres de grandeur.')
            if (self.trip.data('ra.json') or {}).get('items'):
                items.append('Le nombre de « going » sur RA change jusqu\'au jour J, et la liste va encore grossir.')
            to = self.trip.data('timeout.json', {}) or {}
            old = [L for L in to.get('lists', []) if not L.get('error') and L.get('items') and (L.get('modified') or L.get('published'))
                   and (TODAY - dt.date.fromisoformat((L.get('modified') or L.get('published'))[:10])).days > 180]
            if old:
                items.append('Listes Time Out de plus de six mois : ' + ', '.join(f'« {esc(L["title"])} » ({fr_month_year(L.get("modified") or L.get("published"))})' for L in old) + '.')
        if not items:
            return ''
        return ('<section id="limites">\n' + self.sechead('Limites', 'Ce qui reste à vérifier')
                + '  <ul class="limits">\n' + '\n'.join(f'    <li>{self.expand(x)}</li>' for x in items) + '\n  </ul>\n</section>\n')

    def sources(self):
        exact = (self.cur.get('sections') or {}).get('sources_list')
        if exact:
            lis = [(f'    <li><a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(x["label"])}</a></li>' if x.get('url') else f'    <li>{esc(x["label"])}</li>')
                   for x in exact if not (self.public and (x.get('private') or x['label'].startswith(('Tes e-mails', 'Your e-mails'))))]
            return ('<section id="sources">\n  <div class="sechead"><p class="eyebrow">Sources</p></div>\n  <ul class="sources">\n'
                    + '\n'.join(lis) + '\n  </ul>\n</section>\n')
        rows = []
        to = self.trip.data('timeout.json', {}) or {}
        pinned = set(u for L in (self.cfg.get('timeout_lists') or {}).values() for u in L)
        used = self.cur.get('sources_used')  # optional: only these Time Out URLs
        for L in to.get('lists', []):
            if L.get('error') or not (L.get('items') or L['url'] in pinned):
                continue
            if used is not None and L['url'] not in used and L['url'] not in pinned:
                continue
            date = fr_month_year(L.get('modified') or L.get('published'))
            label = (self.cur.get('source_labels') or {}).get(L['url'])
            rows.append((L['url'], label or (f'Time Out – {L["title"]}' + (f' ({date})' if date else ''))))
        secret = self.cfg.get('secret_name') or 'Secret ' + self.cfg['city']
        named = [('ra.json', 'Resident Advisor – soirées'), ('artrabbit.json', 'ArtRabbit – expos'), ('galleriesnow.json', 'GalleriesNow – expos'),
                 ('secret.json', f'{secret} – articles pop-ups et sorties'), ('dice.json', 'DICE – événements'), ('luma.json', 'Luma – événements')]
        for f, label in named:
            d = self.trip.data(f) or {}
            if d.get('items'):
                rows.append((d['url'], f'{label} (lu le {fr_day(dt.date.fromisoformat(d["fetched"][:10]), dow=False)})'))
        hd = self.trip.data('hotels.json') or {}
        if self.sec('hotels').get('rows') and hd.get('rows'):
            keys = {x['key'] for x in self.sec('hotels')['rows']}
            used_to = {t['url'] for r in hd['rows'] if r['key'] in keys for t in r['timeout']}
            for L in hd.get('timeout_lists', []):
                if L['url'] in used_to:
                    date = fr_month_year(L.get('modified'))
                    rows.append((L['url'], f'Time Out – {re.split(r"[|:]", L["title"])[0].strip()}' + (f' ({date})' if date else '')))
            rows.append((None, f"Booking.com – prix du {fr_day(dt.date.fromisoformat(hd['search']['checkin']), dow=False)}, "
                               f"relevés le {fr_day(dt.date.fromisoformat(hd['fetched'][:10]), dow=False)}"))
        extras = (self.cur.get('sections') or {}).get('sources_extra', [])
        if self.public:
            extras = [x for x in extras if not x.get('private') and not x['label'].startswith(('Tes e-mails', 'Your e-mails'))]
        for x in extras:
            rows.append((x.get('url'), x['label']))
        if not any('Google Maps' in x['label'] for x in extras):
            rows.append((None, f'Google Maps (Places API) – notes, avis, horaires et positions au {fr_day(TODAY, dow=False, year=True)}'))
        if not any('OpenStreetMap' in x['label'] for x in extras):
            rows.append(('https://www.openstreetmap.org/copyright', 'OpenStreetMap – fond de carte'))
        seen, lis = set(), []
        for url, label in rows:
            if (url or label) in seen:
                continue
            seen.add(url or label)
            lis.append(f'    <li><a href="{esc(url)}" target="_blank" rel="noopener">{esc(label)}</a></li>' if url else f'    <li>{esc(label)}</li>')
        return ('<section id="sources">\n  <div class="sechead"><p class="eyebrow">Sources</p></div>\n  <ul class="sources">\n'
                + '\n'.join(lis) + '\n  </ul>\n</section>\n')

    # ---------------- assembly

    def toc(self, html_body):
        t = self.cur.get('toc') or {}
        cnt = lambda c: len(self.by_cat(c))
        d0, d1 = self.days[0], self.days[-1]
        auto = [
            ('programme', 'Programme', f'Jour par jour, du {DOW_S[d0.weekday()]} {d0.day} au {DOW_S[d1.weekday()]} {d1.day}', 'var(--c-h)'),
            ('agenda', f'Agenda {d0.day}–{d1.day} {MON[d1.month - 1]}', 'Vernissages, galeries et sorties du soir', 'var(--c-n)'),
            ('selection', 'Notre sélection', 'Restos, burgers, bars, expos et pop-ups', 'var(--accent)'),
        ]
        for w in (self.cur.get('sections') or {}).get('walks', []):
            auto.append((w['id'], w.get('toc_label') or w.get('title') or w['id'], w.get('toc_desc') or 'Balade dans un quartier', 'var(--c-walk,var(--accent))'))
        sid = self.sec('sorties').get('id', 'sorties')
        auto += [
            ('soirees', 'Soirées électro', 'Les nuits RA, classées par « going »', 'var(--c-c)'),
            ('carte', 'Carte', "Tous les lieux, près de l'hôtel et en ville", 'var(--muted)'),
            ('restos', 'Restos', f'{cnt("r")} adresses', 'var(--c-r)'),
            ('bars', 'Bars', f'{cnt("b")} bars', 'var(--c-b)'),
            (sid, 'Expos et pop-ups', f'Ce qui est ouvert du {d0.day} au {d1.day} {MON[d1.month - 1]}', 'var(--c-n)'),
            ('shopping', 'Shopping', 'Boutiques pour ton style', 'var(--c-s)'),
            ('hotels', 'Hôtels', 'Où dormir, prix pour vos dates', 'var(--c-h)'),
            ('pratique', 'Pratique', 'Transports, taxe, réservations', 'var(--muted)'),
            ('limites', 'À vérifier', "Ce que je n'ai pas pu confirmer", 'var(--warn)'),
            ('sources', 'Sources', 'Toutes les listes, avec leur date', 'var(--muted)'),
        ]
        if self.sec('hotels').get('top'):
            auto.insert(0, next(a for a in auto if a[0] == 'hotels'))
            auto = [a for i, a in enumerate(auto) if a[0] != 'hotels' or i == 0]
        out = []
        for sid_, label, desc, color in auto:
            if f'<section id="{sid_}"' not in html_body:
                continue
            o = t.get(sid_) or {}
            out.append(dict(id=sid_, label=o.get('label', label), desc=o.get('desc', desc), color=o.get('color', color)))
        return out

    def build(self):
        css = open(os.path.join(HERE, 'template', 'style.css'), encoding='utf-8').read()
        js = open(os.path.join(HERE, 'template', 'app.js'), encoding='utf-8').read()
        parts = [self.header(), self.programme(), self.agenda(), self.selection(), self.walks(), self.soirees(), self.carte(),
                 self.list_section('restos', 'r', 'Time Out · restos', 'Où manger', ['#', 'Adresse', 'Liste Time Out', "Depuis l'hôtel", 'Google', 'Pourquoi']),
                 self.list_section('bars', 'b', 'Time Out · bars', 'Où boire un verre', ['#', 'Adresse', 'Liste Time Out', "Depuis l'hôtel", 'Google', 'Pourquoi']),
                 self.sorties(), self.shopping(), self.pratique(), self.limites(), self.sources()]
        # hotel search: before Pratique, or right after the header while the hotel is still to book (sections.hotels.top)
        ht = self.hotels()
        parts.insert(1 if self.sec('hotels').get('top') else len(parts) - 3, ht)
        body = '\n'.join(p for p in parts if p)
        if self.cur.get('css_vars'):
            css += ':root{' + ';'.join(f'--{k}:{v}' for k, v in self.cur['css_vars'].items()) + '}\n'
        css += '\n'.join(c for c in self.extra_css if c)
        # every pin used in the text must be on the map
        for pid in set(re.findall(r'data-pin="([^"]+)"', body)):
            if pid not in self.reg:
                raise BuildError(f'pastille {pid} sans lieu')
        reg = {k: {f: v for f, v in e.items() if f not in ('res', 'p', 'lat', 'lng', 'km') and v is not None} for k, e in self.reg.items()}
        cats = dict(self.cats)
        title = self.cur.get('page_title') or f"{self.cfg['city']} trip"
        # artifact search tag (18.12.2026): what the page is, in plain words; no names or e-mail findings
        search = self.cur.get('search') or (f"Guide de voyage pour {self.cfg['city']} : programme jour par jour, agenda, sélection de restos et de bars, "
                                            "soirées électro, carte interactive des lieux et boutiques. Une longue page avec sommaire, listes classées "
                                            "par distance de l'hôtel, notes Google et liens Maps, comme un city guide ou un carnet de voyage.")
        page = (f'<title>{esc(title)}</title>\n<meta name="claude:search" content="{esc(search)}">\n<meta name="claude:viewport-fit-sides" content="cover">\n<meta name="robots" content="noindex, nofollow">\n'
                '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..900&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;600&display=swap">\n'
                f'<style>\n{css}</style>\n<div class="wrap">\n{body}\n</div>\n'
                f'<script>\nconst REG = {json.dumps(reg, ensure_ascii=False)};\nconst CAT = {json.dumps(cats, ensure_ascii=False)};\n{js}</script>\n'
                + ''.join(f'<script>\n{x}</script>\n' for x in self.extra_js if x))
        from ce_i18n import localize
        return localize(page, self.lang), self.toc(body)
