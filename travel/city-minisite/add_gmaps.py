# Ajoute un lien Google Maps à chaque recommandation : programme, sélection, soirées et hôtel.
# Les tableaux, la fiche de la carte et le shopping en ont déjà un.
# Usage : python add_gmaps.py <page.html> <sortie.html> [ville]   (ville des recherches Google Maps de secours, « New York » par défaut)
import html, json, re, sys, urllib.parse
SRC, OUT = sys.argv[1], sys.argv[2]
CITY = sys.argv[3] if len(sys.argv) > 3 else 'New York'
s = open(SRC, encoding='utf-8').read()
assert 'class="gm"' not in s, 'liens déjà ajoutés'
REG = json.loads(re.search(r'^const REG = (\{.*\});$', s, re.M).group(1))
esc = lambda x: html.escape(str(x), quote=True)
def gm(url, name):
    return (f'<a class="gm" href="{esc(url)}" target="_blank" rel="noopener" '
            f'aria-label="{esc(name)} dans Google Maps">Maps ↗</a>')
def section(sid):
    i = s.index(f'<section id="{sid}"'); return i, s.index('</section>', i)
def in_section(sid, fn):
    global s
    i, j = section(sid); s = s[:i] + fn(s[i:j]) + s[j:]

PIN = re.compile(r'(<button type="button" class="bul mini cat-\w" data-pin="(\w+)"[^>]*>\d+</button>)')
# programme : le lien suit chaque pastille numérotée
in_section('programme', lambda t: PIN.sub(lambda m: m.group(1) + gm(REG[m.group(2)]['url'], REG[m.group(2)]['name']), t))
# sélection : le lien suit le nom
def sel(t):
    return re.sub(r'(<span class="who">)' + PIN.pattern + r' <b>(.*?)</b></span>',
                  lambda m: f'{m.group(1)}{m.group(2)} <b>{m.group(4)}</b> {gm(REG[m.group(3)]["url"], REG[m.group(3)]["name"])}</span>', t)
in_section('selection', sel)
# soirées : la salle, par l'événement RA ou le nom, sinon une recherche Google Maps
CLUBS = {v['ra']: v for k, v in REG.items() if k[0] == 'c' and v.get('ra')}
VENUES = {v['name'].split(' · ')[-1 if ' · ' in v['name'] and v['name'].startswith('Time Warp') else 0].lower(): v
          for k, v in REG.items() if k[0] == 'c'}
log = []
def night(m):
    li = m.group(0)
    ra = re.search(r'ra\.co/events/(\d+)', li); meta = re.search(r'<span class="meta">(.*?)</span>', li, re.S)
    first = html.unescape(re.split(r' · |, jusqu', meta.group(1))[0]).strip()
    club = CLUBS.get(ra.group(1)) if ra else None
    if not club:
        club = next((v for n, v in VENUES.items() if first.lower().startswith(n)), None)
    if club:
        url, name = club['url'], club['name']
    else:
        url = 'https://www.google.com/maps/search/?api=1&query=' + urllib.parse.quote(first + ', ' + CITY); name = first
    log.append((first[:45], name[:40], 'place' if club else 'recherche'))
    return li.replace('</span></li>', f' · {gm(url, name)}</span></li>', 1) if li.rstrip().endswith('</span></li>') else li
in_section('soirees', lambda t: re.sub(r'<li[^>]*><span class="time">.*?</li>', night, t, flags=re.S))
# hôtel
h = REG['h1']
old = f'<h3>{h["name"]}</h3>'
assert s.count(old) == 1
s = s.replace(old, f'<h3>{h["name"]} {gm(h["url"], h["name"])}</h3>')

CSS = '''
/* ---------- liens Google Maps */
a.gm{display:inline-flex;align-items:center;gap:2px;margin-left:4px;padding:1px 7px;border:1px solid var(--line);border-radius:999px;
  background:var(--surface);color:var(--accent);font:600 .68rem/1.5 var(--mono);letter-spacing:.02em;text-decoration:none;white-space:nowrap;vertical-align:1px}
a.gm:hover{border-color:var(--accent)}
.hotel h3 a.gm{font-size:.66rem;vertical-align:3px}
'''
i = s.index('</style>'); s = s[:i] + CSS + s[i:]
open(OUT, 'w', encoding='utf-8').write(s)
for l in log: print(*l, sep=' | ')
print('liens Maps :', s.count('class="gm"'))
