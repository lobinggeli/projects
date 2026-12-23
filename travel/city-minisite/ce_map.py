"""OSM basemaps for the two map views (around the hotel / whole city), as inline SVG.

Runs with the folder's venv (needs shapely):  .venv/bin/python ce_map.py <trip_dir> <view> S W N E [width]
Writes <trip_dir>/data/map_<view>.json = {vw, vh, svg, bbox}. The Overpass answer is cached in <trip_dir>/osm/.
Taken from the NYC Nov trip render.py (12.11.2026): land from the coastline, water, parks, roads.
"""
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union

# overpass-api.de and private.coffee answered on 12.11.2026 (DC session); kumi.systems often times out
OVERPASS = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']


def query(view, S, W, N, E):
    b = f'({S},{W},{N},{E})'
    if view != 'city':  # zoom and every district basemap (map_<name>) get the detailed streets
        roads = 'motorway|trunk|primary|secondary|tertiary|residential|unclassified|living_street|pedestrian'
        parks = f'way["leisure"~"^(park|playground|garden)$"]{b}; relation["leisure"="park"]{b};'
    else:
        roads = 'motorway|trunk|primary|secondary'
        parks = f'way["leisure"="park"]["name"]{b}; relation["leisure"="park"]["name"]{b};'
    return (f'[out:json][timeout:180];(way["natural"="coastline"]{b}; way["natural"="water"]{b}; relation["natural"="water"]{b};'
            f'way["waterway"="riverbank"]{b}; relation["waterway"="riverbank"]{b};'
            f'{parks} way["highway"~"^({roads})$"]{b};);out geom;')


def overpass(q, cache):
    if os.path.exists(cache):
        with open(cache) as f:
            return json.load(f)['elements']
    last = None
    # busy mirrors answer with an HTML page (« at capacity ») instead of JSON: back off and go round the mirrors
    # (18.12.2026, Barcelona: overpass-api.de at capacity, the two others answered on the third round)
    for attempt, url in enumerate(OVERPASS * 4):
        if attempt and attempt % len(OVERPASS) == 0:
            time.sleep(15 * 2 ** (attempt // len(OVERPASS)))
        try:
            req = urllib.request.Request(url, data=('data=' + urllib.parse.quote(q)).encode(),
                                         headers={'User-Agent': 'city-explorer/1.0 (personal trip page)'})
            with urllib.request.urlopen(req, timeout=200) as r:
                txt = r.read().decode()
            els = json.loads(txt)['elements']  # parse first: an HTML error page must never reach the cache
            os.makedirs(os.path.dirname(cache), exist_ok=True)
            with open(cache, 'w') as f:
                f.write(txt)
            return els
        except Exception as e:  # busy server: wait and try the mirror
            last = f'{url.split("/")[2]}: {type(e).__name__} {str(e)[:80]}'
            print('  Overpass', last, file=sys.stderr)
            time.sleep(8)
    raise SystemExit(f'Overpass indisponible : {last}')


def render(elements, view, S, W, N, E, VW):
    def merc(lat, lng):
        x = (lng + 180) / 360
        y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2
        return x, y
    x0, y0 = merc(N, W)
    x1, y1 = merc(S, E)
    VH = round(VW * (y1 - y0) / (x1 - x0))

    def proj(lat, lng):
        x, y = merc(lat, lng)
        return ((x - x0) / (x1 - x0) * VW, (y - y0) / (y1 - y0) * VH)

    def pts(geom):
        return [proj(g['lat'], g['lon']) for g in geom]

    frame = box(-2, -2, VW + 2, VH + 2)
    coast = [LineString(pts(e['geometry'])) for e in elements
             if e['type'] == 'way' and e.get('tags', {}).get('natural') == 'coastline' and len(e.get('geometry', [])) > 1]
    if coast:
        merged = linemerge(unary_union(coast))
        lines = list(merged.geoms) if hasattr(merged, 'geoms') else [merged]
        segs = []
        for c in (l.intersection(frame) for l in lines):
            if c.is_empty:
                continue
            segs += list(c.geoms) if hasattr(c, 'geoms') else [c]
        segs = [s for s in segs if isinstance(s, LineString)]
        faces = list(polygonize(unary_union(segs + [frame.exterior])))
        # OSM coastline: land on the left in lat/lon; with y pointing down that is the right-hand side on screen
        land_pts, water_pts = [], []
        for l in segs:
            cs = list(l.coords)
            for i in range(0, len(cs) - 1, max(1, (len(cs) - 1) // 20 or 1)):
                (ax, ay), (bx, by) = cs[i], cs[i + 1]
                dx, dy = bx - ax, by - ay
                L = math.hypot(dx, dy)
                if L < 0.5:
                    continue
                mx, my = (ax + bx) / 2, (ay + by) / 2
                nx, ny = -dy / L, dx / L
                land_pts.append(Point(mx - nx * 0.6, my - ny * 0.6))
                water_pts.append(Point(mx + nx * 0.6, my + ny * 0.6))
        land = [f for f in faces if sum(f.contains(p) for p in land_pts) > sum(f.contains(p) for p in water_pts)]
        land_u = unary_union(land) if land else frame
    else:
        land_u = frame  # inland city: everything is land, rivers and lakes come from the water polygons

    def ring(coords, close=True, tol=0.8):
        out, last = [], None
        for x, y in coords:
            if last is None or math.hypot(x - last[0], y - last[1]) >= tol:
                out.append((x, y))
                last = (x, y)
        if len(out) < 2:
            return ''
        return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in out) + ('Z' if close else '')

    def gpath(g, tol=0.8):
        if g is None or g.is_empty:
            return ''
        if isinstance(g, MultiPolygon) or hasattr(g, 'geoms'):
            return ' '.join(gpath(x, tol) for x in g.geoms)
        if isinstance(g, Polygon):
            return ' '.join([ring(g.exterior.coords, True, tol)] + [ring(r.coords, True, tol) for r in g.interiors])
        return ''

    def poly_of(e):
        if e['type'] == 'way' and len(e.get('geometry', [])) > 3:
            p = Polygon(pts(e['geometry']))
            return p if p.is_valid else p.buffer(0)
        if e['type'] == 'relation':
            ls = [LineString(pts(m['geometry'])) for m in e.get('members', [])
                  if m.get('role') == 'outer' and m.get('geometry') and len(m['geometry']) > 1]
            polys = list(polygonize(unary_union(ls))) if ls else []
            if polys:
                return unary_union(polys)
        return None

    water, parks, major, minor = [], [], [], []
    for e in elements:
        t = e.get('tags', {})
        if t.get('natural') == 'water' or t.get('waterway') == 'riverbank':
            p = poly_of(e)
            if p is not None and not p.is_empty:
                water.append(p.intersection(frame))
        elif t.get('leisure') in ('park', 'playground', 'garden'):
            p = poly_of(e)
            if p is not None and not p.is_empty and p.area > (30 if view == 'city' else 4):
                parks.append(p.intersection(frame))
        elif 'highway' in t and e['type'] == 'way' and t.get('tunnel') != 'yes':
            tol = 1.5 if view == 'city' else 1.0
            cls = 'major' if t['highway'] in ('motorway', 'trunk', 'primary') else 'minor'
            (major if cls == 'major' else minor).append(ring(pts(e['geometry']), False, tol))
    water_u = unary_union([w for w in water if not w.is_empty]) if water else None
    parks_u = unary_union([p for p in parks if not p.is_empty]).intersection(land_u) if parks else None
    join = lambda xs: ' '.join(x for x in xs if x)
    svg = (f'<svg class="basemap" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VW} {VH}" preserveAspectRatio="xMidYMid meet" aria-hidden="true">'
           f'<rect width="{VW}" height="{VH}" class="m-water"/>'
           f'<path class="m-land" d="{gpath(land_u, 1.0)}"/>'
           + (f'<path class="m-park" d="{gpath(parks_u, 1.0)}"/>' if parks_u is not None else '')
           + (f'<path class="m-water" d="{gpath(water_u, 1.0)}"/>' if water_u is not None else '')
           + f'<path class="m-minor" d="{join(minor)}"/><path class="m-major" d="{join(major)}"/></svg>')
    return dict(vw=VW, vh=VH, svg=svg, bbox=[S, W, N, E])


if __name__ == '__main__':
    tdir, view = sys.argv[1], sys.argv[2]
    S, W, N, E = map(float, sys.argv[3:7])
    VW = int(sys.argv[7]) if len(sys.argv) > 7 else 1000
    els = overpass(query(view, S, W, N, E), os.path.join(tdir, 'osm', f'{view}_{S:.3f}_{W:.3f}_{N:.3f}_{E:.3f}.json'))
    m = render(els, view, S, W, N, E, VW)
    out = os.path.join(tdir, 'data', f'map_{view}.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w') as f:
        json.dump(m, f)
    print(f"carte {view}: {m['vw']}×{m['vh']}, {len(m['svg']) // 1024} Ko")
