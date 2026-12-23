"""Other languages for the city pages (added 16.11.2026: « crée une version EN du site »).

The content comes from translated files (curation.<lang>.json, shopping/shops.<lang>.json…). This module only
translates what the script itself writes: table heads, map controls, the detail sheet, status pills, the sommaire,
the Shop Finder labels, the « Pour en trouver d'autres » block. French stays the source; add a language by adding
a map below. Dates, hours and distances are formatted by ce_common.set_lang().
"""
import re

EN = [
    # header and sections
    ('Mis à jour le ', 'Updated '),
    (' avis Google</div>', ' Google reviews</div>'),
    ('<b>À vérifier</b>', '<b>To check</b>'),
    ('Une proposition, à piocher. Les numéros renvoient aux listes plus bas et à la carte.', 'A suggestion to pick from. Numbers point to the lists below and to the map.'),
    # tables
    ('<th scope="col">Adresse</th>', '<th scope="col">Place</th>'),
    ('<th scope="col">Liste Time Out</th>', '<th scope="col">Time Out list</th>'),
    ('<th scope="col">Depuis l\'hôtel</th>', '<th scope="col">From the hotel</th>'),
    ('<th scope="col">Pourquoi</th>', '<th scope="col">Why</th>'),
    ('<th scope="col">Quoi</th>', '<th scope="col">What</th>'),
    ('<th scope="col">Quand</th>', '<th scope="col">When</th>'),
    ('<th scope="col">Boutique</th>', '<th scope="col">Shop</th>'),
    ('<th scope="col">Correspond à</th>', '<th scope="col">Matches</th>'),
    ('<th scope="col">Source</th>', '<th scope="col">Source</th>'),
    ('<strong>—</strong><small>pas de note</small>', '<strong>—</strong><small>no rating</small>'),
    ('<span class="src">Google : ', '<span class="src">Google: '),
    ('>Ouvert pendant ton séjour<', '>Open during your stay<'),
    ('>Pas encore<', '>Not yet<'), ('>Terminé<', '>Over<'), ('>À confirmer<', '>To confirm<'),
    # map
    ('>Autour de l\'hôtel<', '>Around the hotel<'), ('>Toute la ville<', '>Whole city<'),
    ('aria-label="Vue de la carte"', 'aria-label="Map view"'),
    ('aria-label="Afficher ou masquer une catégorie"', 'aria-label="Show or hide a category"'),
    ('Fond de carte © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">contributeurs OpenStreetMap</a>',
     'Basemap © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>'),
    ('Points placés d\'après Google Maps', 'Pins placed from Google Maps'),
    ('<p class="eyebrow">Fiche</p>', '<p class="eyebrow">Details</p>'),
    ('Touche un point de la carte ou un numéro dans les listes.', 'Tap a pin on the map or a number in the lists.'),
    ('Touche un point pour voir la fiche. « Autour de l\'hôtel » couvre le quartier, « Toute la ville » ajoute le reste.',
     'Tap a pin to see its details. « Around the hotel » covers the neighbourhood, « Whole city » adds the rest.'),
    ('Clubs des soirées RA', 'Clubs from the RA nights'),
    # category labels in the map script
    ('"r": "Resto"', '"r": "Restaurant"'), ('"n": "Sortie"', '"n": "Outing"'), ('"s": "Boutique"', '"s": "Shop"'), ('"h": "Hôtel"', '"h": "Hotel"'),
    # map script (template/app.js)
    ('row("Depuis l\'hôtel"', 'row("From the hotel"'), ('" avis");', '" reviews");'), ('row("Adresse"', 'row("Address"'),
    ('"Ouvrir dans Google Maps ↗"', '"Open in Google Maps ↗"'), ('"Soirée sur RA ↗"', '"Night on RA ↗"'),
    ('(p.linkLabel || "Fiche")', '(p.linkLabel || "Page")'),
    # « Pour en trouver d'autres sur place » (sources.json)
    ('<h3>Pour en trouver d\'autres sur place</h3>', '<h3>Finding more while you are there</h3>'),
    ('Les listes à rouvrir pendant le séjour, en plus de Time Out.', 'Lists worth reopening during your stay, besides Time Out.'),
    ('>Expos et galeries<', '>Exhibitions and galleries<'), ('>Pop-ups et sorties<', '>Pop-ups and outings<'),
    ('>Soirées<', '>Nights out<'), ('>Food et mode<', '>Food and fashion<'),
    ('Galeries, musées, foires et biennales dans plus de 800 villes. Filtres « on view now » et « closing soon ».',
     'Galleries, museums, fairs and biennials in more than 800 cities. « On view now » and « closing soon » filters.'),
    ('Annonces ouvertes à tous, donc petits lieux, expos éphémères et vernissages. Filtre « tonight ».',
     'Anyone can post, so you get small venues, pop-up shows and openings. « Tonight » filter.'),
    ('Les grandes galeries, avec la newsletter « Weekender ».', 'The big galleries, with the « Weekender » newsletter.'),
    ('Pop-ups, ouvertures et bons plans de la semaine. Une partie pousse les billets Fever : trier.',
     'Pop-ups, openings and the week\'s tips. Part of it pushes Fever tickets: be selective.'),
    ('Billetterie d\'expériences et de pop-ups. Beaucoup de commercial.', 'Tickets for experiences and pop-ups. Very commercial.'),
    ('Time Out, cette semaine', 'Time Out, this week'),
    ('La liste « à faire » de la semaine, publiée le jeudi.', 'The week\'s things-to-do list, out on Thursdays.'),
    ('Musique électronique et clubs, classés par nombre de « going ».', 'Electronic music and clubs, ranked by « going » count.'),
    ('Concerts et clubs, une sélection plus resserrée que RA.', 'Concerts and clubs, a tighter selection than RA.'),
    ('Événements de communautés : culture, design, tech.', 'Community events: culture, design, tech.'),
    ('Ouvertures de restos et pop-ups food.', 'Restaurant openings and food pop-ups.'),
    ('Guides de restos par quartier.', 'Restaurant guides by neighbourhood.'),
    ('Pop-ups de marques et sorties de collections.', 'Brand pop-ups and collection drops.'),
    ('Hypebeast et Highsnobiety', 'Hypebeast and Highsnobiety'),
    ('La liste « things to do this month » de l\'office du tourisme, avec dates et lieux.',
     'The tourist office\'s « things to do this month » list, with dates and venues.'),
    ('Sorties gratuites ou pas chères, une liste par jour.', 'Free or cheap things to do, one list a day.'),
    ('Newsletter art, fêtes et événements underground, par e-mail seulement : regarder dans Gmail si tu y es abonné.',
     'Newsletter of art, parties and underground events, by e-mail only.'),
    ('Newsletter art, fêtes et événements underground.', 'Newsletter of art, parties and underground events.'),
    # sommaire (add_sommaire.py)
    ('<p class="eyebrow">Au sommaire</p>', '<p class="eyebrow">Contents</p>'),
    ('aria-label="Sommaire"', 'aria-label="Contents"'), ('<p class="eyebrow toc-title">Sommaire</p>', '<p class="eyebrow toc-title">Contents</p>'),
    ('↑ Haut de page', '↑ Back to top'), ('☰ Sommaire', '☰ Contents'), ('aria-label="Aller à une section"', 'aria-label="Jump to a section"'),
    # Shop Finder (ce_shops.py and the DC section kept as written)
    ('<h3 id="h-map">Cartes</h3>', '<h3 id="h-map">Maps</h3>'),
    ('Chiffres = meilleures correspondances, F = boutiques de marque, V = à voir. Clique sur un point pour aller à la fiche. Les points qui se touchent sont légèrement décalés.',
     'Numbers = best matches, F = brand stores, V = worth a look. Click a pin to jump to the shop. Pins that touch are nudged apart.'),
    ('Fonds de carte dessinés à partir des données © OpenStreetMap contributors (ODbL). Positions : Google Maps.',
     'Basemaps drawn from © OpenStreetMap contributors data (ODbL). Positions: Google Maps.'),
    ('<h3 id="h-main">Meilleures correspondances</h3>', '<h3 id="h-main">Best matches</h3>'),
    ('Score sur 100 : marques 50, vibe 25, style 25. Les marques en bleu sont dans ton profil. Note Google en orange : moins de 4,0 ou moins de 30 avis.',
     'Score out of 100: brands 50, vibe 25, style 25. Brands in blue are in your profile. Google rating in orange: below 4.0 or fewer than 30 reviews.'),
    ('aria-label="Filtrer par shop de référence"', 'aria-label="Filter by reference shop"'),
    ('<p>Filtrer par shop de référence</p>', '<p>Filter by reference shop</p>'),
    ('Aucune boutique à 50 ou plus pour ce shop de référence. Regarde les boutiques de marque plus bas.',
     'No shop at 50 or more for this reference shop. Look at the brand stores below.'),
    ('<h3 id="h-flag">Boutiques des marques de ton profil</h3>', '<h3 id="h-flag">Stores of your profile brands</h3>'),
    ('<h3 id="h-extra">À voir si tu as le temps</h3>', '<h3 id="h-extra">Worth a look if you have time</h3>'),
    ('Score 35 à 49 : un seul point commun, ou une seule marque.', 'Score 35 to 49: one thing in common, or a single brand.'),
    ('<h3 id="h-route">Itinéraire</h3>', '<h3 id="h-route">Itinerary</h3>'),
    ('<h4>Sur cette carte</h4>', '<h4>On this map</h4>'), ('aria-label="Légende ', 'aria-label="Legend '),
    ('boutique de la marque</small>', 'brand store</small>'), ('/100 · à voir</small>', '/100 · worth a look</small>'),
    ('<p>Sources : ', '<p>Sources: '),
    ('"Tous"', '"All"'),
]

EN_RE = [
    (r'aria-label="Voir (.*?) sur la carte"', r'aria-label="Show \1 on the map"'),
    (r'aria-label="(.*?) sur la carte"', r'aria-label="\1 on the map"'),
    (r'aria-label="(.*?) dans Google Maps"', r'aria-label="\1 in Google Maps"'),
    (r'(<small>[\d,]+) avis</small>', r'\1 reviews</small>'),
    (r'<small>dès le ([^<]*)</small>', r'<small>from \1</small>'),
    (r"<small>jusqu'au ([^<]*)</small>", r'<small>until \1</small>'),
    (r'(\d),(\d) (km|★)', r'\1.\2 \3'),
    (r'~(\d+) min à pied', r'~\1 min walk'),
    (r'métro ou Uber', 'subway or Uber'),
    (r'<span class="sf-ref">le <em>(.*?)</em> de ([^<]+)</span>', r"<span class=\"sf-ref\">\2's <em>\1</em></span>"),
    (r'(\d+/100) · le ([^<]+)</small>', r'\1 · like \2</small>'),
    (r'<p class="sf-why">2e boutique à ([^,]+), ', r'<p class="sf-why">Second shop in \1, '),
    (r'\(point (\w+)\) : ', r'(pin \1): '),
    (r'\bSam\. (\d|\?|fermé)', r'Sat \1'), (r'\bDim\. (\d|\?|fermé)', r'Sun \1'), (r'\bLun\. (\d|\?|fermé)', r'Mon \1'),
    (r'\bsam\. (\d|\?|fermé)', r'Sat \1'), (r'\bdim\. (\d|\?|fermé)', r'Sun \1'), (r'\blun\. (\d|\?|fermé)', r'Mon \1'),
    (r'(Sat|Sun|Mon) fermé', r'\1 closed'),
    (r"Magasins d(?:'|&#x27;)une seule marque \(F1 à F(\d+)\), classés selon la même grille, à titre indicatif\.",
     r'Single-brand stores (F1 to F\1), ranked on the same grid, as a guide.'),
]

LEFT = re.compile(r"\b(Ouvrir|Fermé|fermé le|jusqu'à|depuis l'hôtel|Réserver|Sans réservation|À vérifier|sur la carte|à pied|avis)\b")


def localize(html, lang):
    """French UI strings written by the script → the target language. Content must already be translated."""
    if lang == 'fr':
        return html
    if lang != 'en':
        raise SystemExit(f'langue « {lang} » non prise en charge (fr, en)')
    for a, b in EN:
        html = html.replace(a, b)
        if "'" in a:  # the same text once escaped by the page builder
            html = html.replace(a.replace("'", '&#x27;'), b.replace("'", '&#x27;'))
    for a, b in EN_RE:
        html = re.sub(a, b, html)
    return html


def leftovers(html):
    """French words still visible after translation, to review (not an error: names can contain them)."""
    text = re.sub(r'<script.*?</script>|<style.*?</style>|<svg.*?</svg>', ' ', html, flags=re.S)
    text = re.sub(r'<[^>]+>', ' ', text)
    return sorted({m.group(0) for m in LEFT.finditer(text)})
