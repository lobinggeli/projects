# City check: the standard format

When Loïc asks for "un check pour une ville", "le mini-site" or "l'artefact habituel" for a trip, build
one private artifact page in this format. He confirmed it on 12.11.2026 (« garde le même format pour
toutes les prochaines fois que je te demande de faire un check pour une ville »).

**Reference page:** « City Explorer NYC », https://claude.ai/artifact/XWM2ZAivrLiXiyvpF1qd9Q, built by the script
(trip `nyc-2026-11`). Since 12.11.2026 (« la nouvelle, pour les 2 ») it replaces the hand-patched « NYC Nov trip »
(F93GUwwUCXnGJGchVeQJFw, frozen at v8). Washington is « City Explorer DC » (ABxE426pqAUuDDikzbgA7T, trip `dc-2026-11`).
The CDMX page (BiHHZJZwff3dSP7ETexV9v) is older; bring it in with `city_explorer.py import` if he asks.

**Build it with the script.** Since 12.11.2026 every new city goes through `city_explorer.py` (see
« Script » below). Its `template/` holds the v8 CSS and map JS, so you no longer copy them from the
artifact by hand. He asked for it on 12.11.2026: « crée un script qui le fasse pour chaque nouvelle ville,
et qui store toutes les améliorations que je fais ». **Every improvement he asks for on a city page goes
into the script, not into a one-off patch, and gets a line in `AMELIORATIONS.md`** (see « Improvements »).

## Before building

- Check the calendar and Gmail for dates, hotel, trains, flights and event tickets.
- Flag double bookings and confirmations you can't find in an « À vérifier » box in the header.
- Their taste: places that are « branché ou plutôt bon », not too exotic. The model is Manuela in New York
  (art gallery + restaurant). Keep the exotic places in the full lists, not in the selection.

## Sections, in this order

1. **Header.** Dates, title, short intro, hotel card with Google rating and a « Maps ↗ » link,
   the « À vérifier » box, then the « Au sommaire » block.
2. **Programme.** Day by day, with times, coloured tags, numbered pins and « Maps ↗ » links.
2b. **Agenda.** Covers every day of the stay, work evenings included.
   - Day cards: time · event · venue · price · source link.
   - Then a « Galeries et expos » table with pins, grouped as: around the hotel, gallery district, museums.
   - Galleries usually open Tue/Wed–Sat. Say which day suits.
   Account for night and day closures and sunset time.
3. **Notre sélection.** Cards: dîners avec du cachet, simplement bons, midi et brunch,
   **burgers et smash burgers**, bars, rooftops couverts in winter or terrasses in summer, and
   **expos et pop-ups**.
   - Each place: pin, name, « Maps ↗ », one line on why, then distance · Google rating · hours/closures.
   - Notes at the end: « À réserver maintenant » and « Pas gardés ».
4. **Balade dans un quartier** (when they mention one, e.g. Williamsburg).
   - Numbered steps: getting there, lunch, sights, sunset spot, a drink, dinner, the way back.
   - Two cards, « Manger là-bas » and « Boire un verre », with distances from the nearest station.
   - An « ou » option in the programme.
5. **Soirées électro.** From Resident Advisor (GraphQL), sorted by number « going ». Events in his
   calendar come first. Each night gets a « Maps ↗ » link to the venue.
6. **Carte.** OSM SVG map with two views (around the hotel / whole city). Numbered pins by category.
   Clicking one opens a sheet with « Ouvrir dans Google Maps ».
7. **Restos.** From Time Out lists, grouped by walking distance, plus added groups (atmosphere,
   burgers). Columns: Time Out list and rank, distance, Google rating, why.
8. **Bars.** Same columns, plus the rooftops group.
9. **Seasonal, expos d'art and pop-ups.** Each place shows whether it is open on the trip days.
   - **Seasonal:** Christmas or summer events.
   - **Art:** big museum shows that run on the trip dates. Check Time Out's « this week » list and each museum's season article.
   - **Pop-ups:** Time Out's pop-up bar list.
   - **Monday closures:** most museums close on Mondays; say so on each place.
   - **Beyond Time Out** (12.11.2026, « est-ce qu'il existe d'autres sources ? » then « ajoute cela dans le process »):
     - Also pick from artguide (must-sees, vernissages), ArtRabbit (small venues, one-night shows), GalleriesNow
       (big galleries) and Secret <city> (pop-ups; part of it pushes Fever tickets, so sort it).
     - Give each place its source as a link: `src`/`src_url`, or `links` for several.
     - End the section with the block « Pour en trouver d'autres sur place ». The script fills it from `sources.json`:
       art (artguide, ArtRabbit, GalleriesNow), pop-ups (Secret, Fever, Time Out this week, the city's local lists),
       nights (RA, DICE, Luma), food and fashion (Eater, The Infatuation, Hypebeast).
10. **Shopping.** Use the shop-scout profile (personal/lifestyle/shop-profile.md).
10b. **Hôtels** (18.11.2026, « ajouter la recherche d'hotel dans le process du city explorer »), when the hotel is
   not booked yet or he asks for one (« quel hôtel à SoHo de samedi à dimanche, ~350 USD ») :
   - Same order as skills/travel/hotel-search.md: Time Out lists first, then the price for the dates on Booking.com,
     then the Google rating, all cross-checked on one Google place per hotel. Run `hotels` (« Script », step 4b).
   - Table: rank, hotel (address, distance from the area's centre), Time Out lists and ranks, Booking price for the
     dates (struck-through original price, score /10, reviews), Google rating, why + free cancellation, pay at the
     hotel, breakfast, room type. One pick marked « Notre choix ». Two « Booking ↗ » links to redo the search.
   - Every hotel (18.12.2026, « liens google maps et booking à chaque fois »): a « Google Maps ↗ » and a « Booking ↗ »
     pill under the address. Booking opens the hotel's own page with the stay's dates when its link is known (card dump
     made with template/booking_cards_extract.js, or `data/booking/links.tsv` « card name <TAB> URL »), else a Booking
     search for its Booking name with the dates (the right hotel comes first).
   - Tabs (19.12.2026, « ajoute un onglet "<1000 CHF" … annulation gratuite et piscine ») : `sections.hotels.tabs`
     [{label, note, free_cancel, rows}] instead of `rows`, one table per tab. `free_cancel: true` shows the cheapest Booking
     offer with free cancellation (every offer is kept in `booking.offers`). For such a tab, search Booking with the filters
     in the URL: `nflt=fc=2;hotelfacility=433;ht_id=204;class=4;class=5;review_score=80;price=CHF-min-<per night>-1`
     (free cancellation, pool, hotels, 4–5★, 8+), load every card, dump them with template/booking_cards_extract.js.
   - « Piscine » column (18.12.2026) when curation rows have `pool` (short text; « Non… » / « Inconnu… » in grey) and
     `pool_src` (link « source ↗ »). Read pools on Booking, Michelin, Oyster…; say in the note they are to confirm.
   - Sits before Pratique, or right after the header with `"top": true` while the hotel is still to book.
   - Say what Booking shows as sold out, and that taxes may come on top of the price shown.
11. **Pratique**, then **À vérifier** (limits, list dates), then **Sources** (every link, with its date).

## Data

- **Time Out:** fetch the list pages with curl; the `<article class="tile">` blocks parse well.
  Use its burger list ("best-burgers-<city>") for the burgers group.
- **Google Places API** (key in ~/.zshrc, `GOOGLE_PLACES_API_KEY`):
  - Get rating, review count, hours, reservable and businessStatus.
  - Drop places that are `CLOSED_PERMANENTLY`.
  - Note closures on the trip days.
- **Distance from the hotel:** straight-line distance. Walking time ≈ distance × 1.3 at 5 km/h.
- **Art and event sources** (user's choice, 12.11.2026: « artguide, ArtRabbit, The Skint et Nonsense NYC au crible »):
  - **artguide** (artguide.artforum.com). The HTML is a JS shell; use the WP REST API instead.
    - Exhibitions: `/wp-json/wp/v2/ag-exhibition-event` (all pages). Filter `meta.location_id` (New York = 60) and the dates. `is_must_see` marks the must-sees.
    - Venues: `/wp/v2/ag-venue?include=`.
    - Check against `/wp-json/artguide/v1/cards/?city=<city>&context=exhibitions|events|must-see-single&per_page=-1`.
  - **ArtRabbit:**
    - Start from `/all-listings/<country>/<city>`, which has `?page=N`.
    - Load one page with a cookie jar, then `GET /events.ajax?…&map=true` (ids and coordinates) and `POST /events.ajax` with `eids=…` (cards).
    - Item pages hold hours and opening times.
  - **The Skint** (NYC only):
    - Daily WordPress posts; the API only shows the last 25.
    - The posts for the stay come out Thursday (Fri–Mon), Monday (Tue–Thu) and Thursday again, so run the search again after each.
  - **Nonsense NYC:** newsletter only, nothing public. Check Gmail if he subscribes.
  - Cross-check every venue with Google, and flag conflicting hours or dates rather than picking one silently.
- **Dates:** state every list's date. Flag old lists in « À vérifier ».
- **Thin Time Out cities** (e.g. DC: burgers 2017, rooftops 2016, no Christmas list): keep Time Out first,
  fill gaps with The Infatuation (curl works) and the tourist office's monthly page, and label each source.
- **OSM map:** Overpass is often saturated; fetch one layer per query with retries over several mirrors
  (`builds/dc-2026-11/fetch.sh`). Inland cities: draw land as the background and water as polygons.

## Components in this folder

- **Sommaire:** `add_sommaire.py page.html out.html toc.json`.
  - On wide screens: a left column with numbered bullets on a line and the current section highlighted.
  - On mobile: the header list, then a fixed top bar that scrolls sideways.
  - toc.json: `[{id, label, desc, color}]`, one desc of 45 characters or less per section.
- **Maps links:** `add_gmaps.py page.html out.html [city]` (city for fallback searches, default New York).
  Only for pages built by hand; `city_explorer.py build` adds the links itself.
  - Adds the « Maps ↗ » pills to the programme, the selection, the nights and the hotel.
  - It expects the page's `const REG = {...}` registry, where each place has a `url`.
- **Full generator:** `builds/dc-2026-11/` (DC page, 12.11.2026) rebuilds a whole page from `data.py`,
  a Places cache, the shop-scout JSON and OSM layers. Copy it for the next city and change `data.py`.
  - Frozen since 12.11.2026: the DC page was imported into `city_explorer.py` (`import` command, ce_import.py)
    and is rebuilt with `city_explorer.py all dc-2026-11`. Use the script for every city.

## Script (city_explorer.py)

The script does the mechanical work; Claude writes `curation.json` (programme, selection, why lines) in between.
Trips live in `personal/travel/city-explorer/<slug>/`, which is git-ignored because it holds dates, the hotel and
e-mail findings. Run everything from this folder with the system `python3`. Maps use `.venv/bin/python`, created
with `python3 -m venv .venv && .venv/bin/pip install shapely`.

1. `python3 city_explorer.py new <slug> --city "Paris" --from 2026-12-04 --to 2026-12-07 --hotel "<name, address>"`
   - Known city (in `sources.json`): its settings are copied.
   - New city: run `probe`. It guesses Time Out, Luma, Fever and The Infatuation, finds the RA area, then tests every URL.
   - Complete `trip.json` by hand: `artrabbit` (path), `galleriesnow` (+ `galleriesnow_city`), `artguide` (slug),
     `secret`, `dice`, `eater`, `local`.
   - Once confirmed, copy the city into `sources.json` so the next trip starts from it.
2. `collect` reads Time Out (lists found from the city hubs, plus any pinned in `timeout_lists`), RA, artguide,
   ArtRabbit, GalleriesNow, Secret, the local WordPress lists (`"wp": true`, e.g. The Skint), DICE and Luma.
   - Results go to `data/*.json`.
   - The Skint posts on Thursday, Monday and Thursday: rerun `collect --only local` after each.
3. `candidates` writes `data/candidates.txt`, a digest of everything collected, sorted by distance once the
   hotel is known. Read it, then write `curation.json`.
4. **Shop Finder** (12.11.2026, « inclus le shop finder dans le script »):
   - Run the shop-scout agent for the city.
   - Save its JSON as `shopping/shops.json`. Its fields: section match/flagship/maybe, score, scoreBrands, scoreVibe,
     scoreStyle, ref, brands, otherBrands, vibe, style, price, area, address, lat, lng, rating, reviews, mapsUrl, web,
     verified, note, hours per day; plus itinerary, notes, sources.
   - Write `shopping/config.json`: texts, district views with crop, areas and loops, `branches`, `strip`.
     See the docstring of ce_shops.py; NYC's config is the reference.
   - Then run `python3 city_explorer.py shops <slug>`.
   - It draws the same Shop Finder as the NYC v8 page: score /100 with bars, profile brands in blue, filters by
     reference shop, district maps with loops, brand stores (F), « à voir » (V), itinerary.
   - A district view on another basemap needs `data/map_<name>.json` (e.g. `map_bk` for Brooklyn).
   - **Every Shop Finder has its district maps with the loops drawn.** To add only the maps to a Shop Finder kept as
     written (DC), set `"maps_only": true`, give each shop `label` (the card number) and `legend_sub`, and keep the
     cards in `shopping/verbatim/`. Basemap names drawn into the SVG are removed when cropping. Centre each crop on
     its shops: on a phone the map scrolls sideways from its centre.
   - Never replace it with a plain table: he prefers this version (« j'aimais mieux le scoring des boutiques »,
     « tu as aussi perdu les propositions de tour »).
4b. **Hotel search** (18.11.2026): `python3 city_explorer.py hotels <slug> --area "SoHo,Tribeca,Nolita" --checkin 2026-11-21
   --checkout 2026-11-22 --budget 350 [--adults 2] [--currency USD] [--district "Lower Manhattan, New York"] [--max-km 2]`.
   - The search is saved in trip.json `hotel_search`; later runs need only the slug.
   - Several nights (18.12.2026, Barcelona): `--budget` stays per night (Booking shows the total for the stay, compared per
     night); `hotel_search.budget_total` [min, max] in trip.json prints « budget d'environ CHF 1 000–1 500 pour les 3 nuits ».
   - His Booking account answers in French and CHF, taxes included, whatever the URL says: the parser reads both languages.
     Time Out sites that refuse plain HTTP (spain.timeout.com): dump the hotel lists from Chrome with
     template/timeout_sl_extract.js into `data/timeout_hotels_chrome.txt`. Search the Time Out hotels by name on Booking too
     (one search each, first card): many show « indisponible » months ahead.
   - Time Out: the city's /hotels hub gives the lists. It reads the general ones (best, boutique, design, cheap, 4-star)
     and every list named after one of the areas → `data/timeout_hotels.json`. Pin others in trip.json `timeout_hotel_lists`.
   - Booking.com refuses plain HTTP. The command prints two searches (the area by rating, the district under budget × 1.2).
     Open each in Chrome (Claude in Chrome), save the text from `get_page_text` as `data/booking/<date>_<what>.txt`
     (the cards are enough, from « Browse the results » on; better: run template/booking_cards_extract.js first, it adds
     each hotel's own link), then run `hotels` again. A hotel searched by name that
     Booking shows as unavailable goes in its own file: it then shows as « complet ».
   - Google Places resolves every Time Out and Booking name to one place (« NoMo Soho Hotel » = « NoMo SoHo »), keeps
     hotels only (no galleries, no hostels) within `max_km` of the area, plus everything on the area's own Time Out lists.
   - Output: `data/hotels.json` and `data/hotels.txt` (in budget, over budget, sold out, not on Booking). Read the digest,
     then write `sections.hotels` in curation.json (and curation.en.json).
5. `all` = `places` (Google, cached by query) → `maps` (OSM, two views) → `build` (`out/index.html` to publish,
   `out/preview.html` to look at locally) → `check` (Playwright, screenshots in `checks/`).
   - `build` prints what to look at: places closed for good (dropped), places closed on a programme day, unknown tokens.
6. Publish `out/index.html` with the Artifact tool (private).
6b. **Google Maps lists** (18.11.2026, « créer une liste pour les city explorer, et par thème une sous-liste … dans google maps »):
   - Google Maps cannot nest lists: one saved list per city and theme, « NYC · Hôtels / Restos / Bars / Expos / Shops »,
     with every place of the page (he chose « tout le site » over the selection only). Clubs go in Bars; permanently closed places are left out.
   - Shops split (20.11.2026, « logo shoes pour chaussures only, et paquets dès que c'est chaussures + vêtements ou vêtement only »):
     « Chaussures » 👞 = shops whose Google store types are shoe_store alone (Leffot, Alden, Viberg); everything else
     (clothes, clothes + shoes) stays in « Shops » 🛍️. Types cached in data/gmaps_types.json; trip.json « gmaps_kind »
     {cid: "shoes"|"shops"} overrides a wrong one. When a place leaves a list, `gmaps` shows « à retirer » and
     `--queue` adds a removal ([list, cid, 1]).
   - Hôtels = the booked hotel only (19.11.2026, « éviter de sauver tous les hotel par défaut, ça ne sert à rien »);
     the hotel-search shortlist only with `--all-hotels`, when he asks.
   - `python3 city_explorer.py gmaps <slug>` writes `out/gmaps_lists.json` (list, emoji, items with Maps URL and cid) and prints what is left.
   - No API for saved lists: Claude fills them in Chrome (done for NYC 190 + DC 113 on 19.11.2026, 0 errors):
     1. Create each list once from its first place: `await eval(localStorage.nl)()` opens Save → New list; type « NYC · Restos »,
        click the smiley, search the emoji (fork 🍽️ = 2nd, bed 🛏️ = 2nd, cocktail 🍸, palette 🎨, shopping 🛍️ = 2nd, shoe 👞 = 4th, brown), pick it, Create.
        The place is then in the list; `gmaps <slug> --mark "NYC · Restos" --keys <cid>`.
     2. `gmaps <slug> --queue` prints the JS (template/gmaps_fill.js + what is left); run it once in the tab with javascript_tool.
     3. browser_batch of ~12 × [`await eval(localStorage.step)()`, wait 2 s]: each call saves one place and opens the next
        (≈ 5 s a place; a batch of 20 times out but keeps working). It only saves when the page URL has the place's cid.
     4. Save `localStorage.res` to a file → `gmaps <slug> --results <file>` marks the OK/DEJA lines in `data/gmaps_saved.json`.
     5. Check the counts in the Save menu (reload first: the count lags by one), then remove the localStorage keys
        (ce, step, nl, q, res, navTo, tries).
   - Google may answer with a « Je ne suis pas un robot » page (18.11.2026): stop, he ticks it himself.
   - To change a list's icon later: open the list (side rail or « Saved in … » on a place), click its icon → Choose icon.
7. `public <slug> --out <file>` makes the copy to share, only when he asks: no « À vérifier » box, nothing from his e-mails.
8. `import <slug> --page old.html [--places …] [--shops …] [--maps …]` brings in a page built before the script (curation.json,
   Google cache matched by Maps cid, old basemaps). Used for NYC v8 and DC v2 on 12.11.2026.
   - The imported page must come out **identical**; he checks (« c'est pas identique à la version d'avant… c'est nul »).
   - The import keeps the old sections word for word: Shop Finder (`shopping/`), the map's pins and basemaps,
     distance texts, RA « going » counts, the Maps links of the nights, sunrise and sunset lines, sources.
   - It also turns off what the script would add (`row_hours: false`, `nights.auto_clubs: false`).
   - Compare section by section with the old page before publishing.

**curation.json** (all text fields are HTML; ids: `r` restos, `b` bars, `n` outings/expos/pop-ups, `c` clubs,
`s` shops, `h1` the hotel):
- `title`, `lede`, `eyebrow`, `page_title`, `alerts` [html], `hotel` {q, name, meta}.
- `lines` {"J": "#996633", "N": ["#FCCC0A", "#111"]}: transit badge colours.
- `cats`: label overrides.
- `places` {id: {q (Google query), name, group, cuisine, to (source list and rank), why, flag (+ flag_class),
  addr, ra, link; outings: when {from, to} or status [ok|warn|unk, label] + sub, src / src_url / src_html / links,
  table ("agenda" puts it in the agenda's table); shops: lat, lng, rating, reviews, url, area, refs, score, brands}}.
  - Numbers on the map and in the lists come from the id (r12 → 12).
- `nights` {calendar [RA ids in his calendar], include [RA ids], auto_top (most-« going » events added per night),
  dates, order {date: [ids]}, events {id: {title, time, pick, meta, hl}}, extra [non-RA nights], notes {date: html}}.
  - Clubs of the nights shown go on the map by themselves.
- `sections`:
  - `programme` {note, days [{date, sub?, slots [{t, tag r/b/n/c/s/x, label, html}]}]}. Sunrise and sunset are computed.
  - `agenda` {eyebrow, title, note, days [{date, sub, items [{t, head, html, small}]}], table_title, table_note}.
  - `selection` {eyebrow, title, note, cards [{title, cat, items [{id, name?, why, info?}], foot?}], notes [{title, html}]}.
    Without `info`, the hours on the trip days are computed from Google.
  - `walks` [{id, eyebrow, title, note, toc_label, toc_desc, from {id | lat, lng, label}, steps [{b, html}], cards}].
  - `soirees`, `carte` {note, legend, chips}, `restos`, `bars`, `sorties` {id, eyebrow, title, note}, `shopping`.
  - `hotels` {eyebrow, title, note, top, rows [{key, why, pick}]}: `key` is the hotel's key in data/hotels.json
    (shown in brackets in hotels.txt); the price, ratings and Time Out ranks come from the data, not from curation.
  - `pratique` {tips [{k, html}], stations [{lines, name, m}], stations_at}.
  - `limites` [html], with `limites_no_auto` to drop the automatic lines.
  - `sources_extra` [{url|null, label, private?}].
- `source_labels` {url: French label} and `sources_used` [Time Out urls] for the Sources list.
- `toc` {section id: {label, desc, color}}.
- Tokens inside any HTML text:
  - `[[r12]]`: pin and « Maps ↗ » (write the name before it).
  - `[[maps:Label|query or Maps URL]]`: a « Maps ↗ » link for anything not in the registry.
  - `[[lines:J Z]]`: transit badges.

**Files:**
- `ce_collect.py`: sources.
- `ce_places.py`: Google, hours.
- `ce_map.py`: OSM.
- `ce_render.py`: sections, in the order above.
- `ce_check.py`: checks.
- `ce_hotels.py`: hotel search (Time Out hotel lists, Booking.com page text, Google).
- `ce_gmaps.py`: Google Maps saved lists per theme (what goes in which list, what is already saved).
- `template/style.css` and `template/app.js`: the v8 look and map script.
- `sources.json`: per-city settings and the « Pour en trouver d'autres » links.
- `add_sommaire.py`: run by `build`.

The test on 12.11.2026 rebuilt the NYC v8 page from an import of it:
- 99–100 % of the text matches in every section except the ones changed on purpose.
- After the import fixes, NYC and DC are 100 % identical, apart from three changes he asked for: the
  « Pour en trouver d'autres sur place » block, pins centred on the text line, and a « Maps ↗ » next to every pin.

## Other languages (16.11.2026, « crée une version EN du site », NYC and DC)

- French is the source. Another language is a translated copy of the content plus the `--lang` option:
  - `curation.en.json` next to `curation.json`, same structure, translated text;
  - `shopping/shops.en.json` and `config.en.json`;
  - for a Shop Finder kept as written, `shopping/verbatim/section.en.html`.
- Translate with the rules in the session's RULES.md and check with its validator (same keys, [[tokens]], URLs and
  HTML tags). The rules in short: US English, « you », proper names kept, `5–11 pm`, `$55`, `4.5 ★`, `1,095 reviews`.
- `python3 city_explorer.py shops <slug> --lang en`, then `build <slug> --lang en` (writes `out/index.en.html`),
  then `check <slug> --lang en`. Use `public <slug> --lang en --out …` for the public copy.
- `ce_i18n.py` translates what the script writes itself: table heads, map controls, the detail sheet, status
  pills, the sommaire, the Shop Finder labels, the « Pour en trouver d'autres » block. `ce_common.set_lang()`
  formats dates, hours, distances and numbers.
- `build --lang en` lists the French words still visible on the page. Review them before publishing.
- When the French content changes, update the English file too, or the two pages drift apart.

## Changer d'hôtel (21.11.2026, NYC : citizenM Bowery → Arlo SoHo)

1. `trip.json` « hotel » and `curation(.en).json` « hotel » {q, name, meta}: the meta gives the nearest subway
   stations with their distance (Google Places), and `lines` gets their colours.
2. Remove every `dist_text` (the build recomputes distances from the hotel). The build warns about any left that
   no longer match, and about « N min de l'hôtel » in a `why` that is off by more than 4 min.
3. Rewrite the texts that place things from the hotel (« à 3 min de l'hôtel », « juste derrière l'hôtel », the
   subway from the hotel's station, club-night distances stored in `nights` metas), in both languages.
4. Shop Finder: new `hotel` in shops(.en).json, remove `distanceKm`, update the shop notes, itineraries, `dna`,
   `hotel_title`/`hotel_label`, and each map view: an `edge` label when the hotel is outside the view, no
   `HOTEL` stop in a route that no longer starts there. Then `shops` (fr and en).
5. `places` (fetches the new hotel), `build` and `check` in both languages, then grep the page for the old name.

## Improvements

- When he asks for a change to a city page, make it in the script (`ce_render.py`, `template/`, `sources.json`
  or a collector) so the next city gets it. Then record it:
  `python3 city_explorer.py log "what changed" --quote "his words" --where "file, function"`.
- `AMELIORATIONS.md` is the list of everything he has asked for since 12.11.2026, with dates and quotes.
  Read it before building a new city. Its « À faire » part lists what the script does not do yet.
- A one-off patch on a published page is fine when he is in a hurry. Port it into the script in the same session.

## Checks before publishing

- Use Playwright with the system `python3`.
- Test at 1440, 1024 and 390 px, in light and dark mode.
- No JS errors, no horizontal overflow, and clicking a sommaire link lands just below the bar.

## Sharing

- The artifact stays private.
- Make a public copy (GitHub Pages, its own folder) only when he asks.
- Remove the « À vérifier » box and any line that comes from his e-mails.
- Wrap his bookings and e-mail facts in curation text as `[[private:…]]` (18.12.2026): shown on the artifact, dropped
  from the public copy. `public` refuses a page that still says « déjà réservé » or « tes e-mails ».
- Push only that folder.
