# City explorer : journal des améliorations

Tout ce que Loïc a demandé pour les pages « check pour une ville », avec la date, ses mots et l'endroit du
script où c'est fait. On le lit avant de construire une nouvelle ville. On ajoute une ligne à chaque
demande avec `python3 city_explorer.py log "…" --quote "…" --where "…"`. Les règles du format sont dans `FORMAT.md`.

## Fait

- **12.11.2026** Un seul format pour toutes les villes, celui de la page NYC (« garde le même format pour toutes les prochaines fois que je te demande de faire un check pour une ville »).
  Où : FORMAT.md, ordre des sections dans ce_render.py `Page.build()`.
- **12.11.2026** Sommaire : colonne à gauche sur grand écran, liste dans l'en-tête puis barre fixe sur mobile (« tu gardes ce template pour toutes les prochaines fois »).
  Où : add_sommaire.py, lancé par `build` avec les entrées de `Page.toc()`.
- **12.11.2026** Un lien « Maps ↗ » sur chaque recommandation (« ajoute les liens gmaps pour chaque recommandation »).
  Où : jeton `[[r12]]` et `Page.gm()` dans ce_render.py.
- **12.11.2026** Groupe burgers et smash burgers, tiré du classement burgers de Time Out.
  Où : collecteur Time Out (type `burgers`), carte « Burgers et smash burgers » de la sélection.
- **12.11.2026** Section « Notre sélection » selon leurs goûts, sur le modèle de Manuela (« branché ou plutôt bon, pas besoin super exotique »).
  Où : `sections.selection` dans curation.json, `Page.selection()`.
- **12.11.2026** Rooftops couverts en hiver, terrasses en été.
  Où : groupe dans les bars et carte de la sélection (Time Out, type `rooftops`).
- **12.11.2026** Balade dans un quartier, avec ses étapes et deux cartes « Manger là-bas » et « Boire un verre » (« peut-être aller se promener à Williamsburg »).
  Où : `sections.walks`, `Page.walks()`, distances depuis `from`.
- **12.11.2026** Expos d'art et pop-ups pendant le séjour, avec une pastille ouvert / pas encore / à confirmer (« des expos d'art, ou des popup temporaires cool »).
  Où : catégorie `n`, `Page.sorties()` et `Page.status()`.
- **12.11.2026** Le Shop Finder fusionné dans la page (« merge le shop finder et le NYC november dans le même artifact »).
  Où : `Page.shopping()`, tableau filtré par boutique de référence, boutiques sur la carte principale.
- **12.11.2026** Agenda de tous les jours du séjour, soirs de semaine compris, avec un tableau « Galeries et expos » (« artguide, ArtRabbit, The Skint et Nonsense NYC au crible »). Page NYC v8, faite par la session NYC.
  Où : `sections.agenda`, `Page.agenda()`, lieux avec `"table": "agenda"`, collecteurs `collect_artguide` et `collect_local`.
- **12.11.2026** D'autres sources que Time Out pour les expos et les pop-ups, plus un bloc « Pour en trouver d'autres sur place » (« est-ce qu'il existe d'autres globalement ? », puis « ajoute cela dans le process »).
  Où : sources.json (`more`, `cities`), `Page.more()`, collecteurs artguide, ArtRabbit, GalleriesNow, Secret, DICE et Luma.
- **12.11.2026** Le script City explorer, qui fait la page pour chaque nouvelle ville et garde chaque amélioration (« crée un script qui le fasse pour chaque nouvelle ville, et que store toutes les amélioration que je fais »).
  Où : city_explorer.py, ce journal, la règle « Improvements » de FORMAT.md.
- **12.11.2026** Copie publique pour Audrey, sans l'encadré « À vérifier » ni ce qui vient des e-mails (« ajuste la copie pour Audrey »).
  Où : `city_explorer.py public`, `Page(public=True)`.
- **12.11.2026** Pastilles numérotées centrées sur la ligne de texte (programme, agenda, balade, sélection), et le numéro reste sur la même ligne que son « Maps ↗ » (« pr NYC les numéros ne sont pas super alignés, possible de corriger? »)
  Où : template/style.css .bul.mini et .pm, ce_render.py expand().
- **12.11.2026** Horaires Google des jours du séjour dans chaque ligne de resto et de bar (« Google : jeu. et ven. 17 h–23 h »), repris de la page DC
  Où : ce_render.py row().
- **12.11.2026** Encadrés de l'en-tête avec leur propre titre (« À vérifier », « Agenda »…), et soirées sans événement mais avec une note (le soir où tu changes de ville), repris de la page DC
  Où : ce_render.py header() et soirees(), curation alerts [{label, html}], nights.notes.
- **12.11.2026** Pages NYC et DC passées dans le script : les pages faites par le script remplacent les anciennes (« la nouvelle, pour les 2 »)
  Où : ce_import.py, city_explorer.py import.
- **12.11.2026** Shop Finder d'origine (score sur 100, barres marques/vibe/style, filtres par boutique de référence, cartes de quartier et boucles de shopping) repris tel quel dans les pages NYC et DC ; pages importées identiques à l'ancienne version (carte, positions, distances, soirées, sources) (« j'aimais mieux le scoring des boutique dans la version d'avant / tu as aussi perdu les propositions de tour / inclus le shop finder dans le script et corrige »)
  Où : ce_import.py (shopping/section.html, style.css, script.js ; map_pins ; sources_list), ce_render.py Page.embedded() et shopping().
- **12.11.2026** Générateur du Shop Finder intégré au script (ce_shops.py, commande « shops ») : même rendu que NYC v8 à partir du JSON du shop-scout ; testé sur NYC : texte identique à 100 % (« yes, inclus le shop finder dans le script et corrige »)
  Où : ce_shops.py, template/shopfinder.css et shopfinder.js, city_explorer.py shops.
- **12.11.2026** Cartes de quartier du Shop Finder ajoutées à DC (Georgetown ; Dupont, 14th St et Downtown) avec les deux boucles tracées et l'hôtel ; Alexandria et Navy Yard signalés au bord (« il manque encore la map »)
  Où : ce_shops.py maps_only, label et legend_sub ; dc-2026-11/shopping/config.json.
- **13.11.2026** Balades datées : « days » dans une balade limite les horaires des cartes à ce jour-là (« mer. 17 h–23 h ») ; minuit écrit en toutes lettres
  Où : ce_render.py walks()/cards(), ce_places.py hours_line().
- **13.11.2026** Collecteur The Infatuation (guides par quartier, données structurées avec position) pour compléter Time Out quand ses listes sont anciennes (« Pr NYC, on sera dans le quartier de flatiron mercredi. trouve des spots cool labas, meme chose pour mardi soir dans le fidi »)
  Où : ce_collect.py collect_infatuation, trip.json infatuation_guides.
- **16.11.2026** Versions anglaises des pages (option --lang en : curation.en.json, Shop Finder traduit, libellés du script via ce_i18n.py, dates, heures, distances et nombres à l'anglaise) (« et crée une version EN du site / la copie Github aussi »)
  Où : ce_i18n.py, ce_common.set_lang(), city_explorer.py --lang, ce_shops.build(lang).
- **18.11.2026** Recherche d'hôtel : commande « hotels » (listes d'hôtels Time Out, prix Booking.com pour les dates lus depuis Chrome, notes Google, le tout recoupé sur un lieu Google par hôtel) et section « Hôtels » de la page avec « Notre choix », les prix barrés, les complets et deux liens Booking (« est-ce que tu peux crosser check avec les notes google et timeout? ajouter la recherche d'hotel dans le process du city explorer »)
  Où : ce_hotels.py, city_explorer.py hotels, ce_render.py Page.hotels(), FORMAT.md 10b et 4b.
- **18.11.2026** Listes Google Maps par ville et par thème (« NYC · Hôtels / Restos / Bars / Expos / Shops »), avec toutes les adresses de la page : commande « gmaps » (out/gmaps_lists.json), remplies dans Chrome, suivi dans data/gmaps_saved.json (« Peut tu créer un liste pour les city explorer? et ensuite pas theme une sous liste avec les différents point d'interet? Hotels, Resto, bars, expos, shops - dans google maps »)
  Où : ce_gmaps.py, city_explorer.py gmaps, FORMAT.md 6b.
- **19.11.2026** Listes Google Maps remplies pour NYC (190 adresses) et DC (113) : 10 listes avec emoji ; remplissage automatique dans Chrome par une file dans localStorage (gmaps --queue / --results) (« pick up / after this, can you add DC too? »)
  Où : template/gmaps_fill.js, city_explorer.py gmaps --queue --results, FORMAT.md 6b.
- **19.11.2026** Listes Google Maps : seulement l'hôtel réservé dans « Hôtels » par défaut, la liste de la recherche d'hôtels avec --all-hotels (« j'aimerai éviter de sauver tous les hotel par défault, ca ne sert à rien »)
  Où : ce_gmaps.py lists(all_hotels), city_explorer.py gmaps --all-hotels, FORMAT.md 6b.
- **19.11.2026** Icône 🛏️ (lit) pour les listes Google Maps « Hôtels » au lieu de 🏨 ; les 8 hôtels de la recherche retirés de « NYC · Hôtels » (gardés dans ses autres listes) (« change l'icone hotel / retire, mais garde les autres hotel deja présents »)
  Où : ce_gmaps.py THEMES, FORMAT.md 6b, template/gmaps_fill.js.
- **20.11.2026** Listes Google Maps : boutiques de chaussures seules dans « Chaussures » 👞 (types Google), vêtements et vêtements + chaussures dans « Shops » 🛍️ ; retraits gérés par la file (gmaps --queue) (« regarde pour split les shop, logo shoes pour chaussures only, et paquets dès que c'est chaussures + vetements ou vetement only »)
  Où : ce_gmaps.py is_shoes/refresh_types/extra, city_explorer.py gmaps, template/gmaps_fill.js, FORMAT.md 6b.
- **21.11.2026** Changement d'hôtel en cours de voyage (NYC : citizenM Bowery → Arlo SoHo). L'étoile de l'hôtel sur la carte est toujours placée depuis sa position, même quand la page vient d'un import (map_pins). Le build signale les dist_text écrits à la main qui ne correspondent plus à la distance calculée depuis l'hôtel, et les « N min de l'hôtel » d'un why qui s'écartent de plus de 4 min. Procédure dans FORMAT.md, « Changer d'hôtel ». (« je vais rester à l'Arlo soho et pas au citizen M pour finir »)
  Où : ce_render.py _add() et carte(), FORMAT.md.
- **18.12.2026** Time Out Barcelone (spain.timeout.com) refuse curl (403) et a un autre HTML (article.sl-item) : template/timeout_sl_extract.js lit les listes dans Chrome, data/timeout_chrome.txt est repris par collect_timeout_dump ; Barcelone ajoutée à sources.json
  Où : ce_collect.py, template/timeout_sl_extract.js, sources.json.
- **18.12.2026** Overpass saturé : ce_map.py fait le tour des miroirs avec attente croissante, et ne met plus en cache une page d'erreur HTML
  Où : ce_map.py.
- **18.12.2026** Soirées : nights.extra_first met le festival (Sónar, OFFSónar) avant la liste RA
  Où : ce_render.py.
- **18.12.2026** Lever et coucher du soleil : le décalage horaire vient du fuseau de la ville au premier jour du séjour (tz), plus de Google qui donne celui d'aujourd'hui (Barcelone en juin lue en décembre : 1 h d'écart) ; balise claude:search ajoutée à la page
  Où : ce_render.py.
- **18.12.2026** Shop Finder : Osklen (style été, Brésil) ajouté aux shops de référence par défaut (refs_order) et règle « style été » dans l'agent shop-scout (mai–septembre ou bord de mer)
  Où : ce_shops.py, ~/.claude/agents/shop-scout.md.
- **18.12.2026** Hotel check : listes hôtels Time Out lues dans Chrome (data/timeout_hotels_chrome.txt, même dump que timeout_sl_extract.js, read_timeout_dump partagé) ; Booking en français et en CHF lu (compte de Loïc : « Une nouvelle fenêtre va s'ouvrir », « Tarif actuel », « Tarif : », taxes comprises) ; budget comparé par nuit (Booking affiche le total du séjour) ; trip.json hotel_search.budget_total [min,max] affiché en budget total et « taxes et frais compris » quand Booking le dit
  Où : ce_hotels.py, ce_collect.py, ce_render.py.
- **18.12.2026** Hôtels : liens « Google Maps ↗ » et « Booking ↗ » sur chaque hôtel (page de l'hôtel avec les dates, sinon recherche par nom), colonne « Piscine » avec source (curation pool / pool_src), extracteur Chrome des cartes Booking avec le lien de l'hôtel, data/booking/links.tsv
  Où : ce_hotels.py (booking_hotel_url, parse_booking url, read_booking links.tsv), ce_render.py hotels(), template/style.css, template/booking_cards_extract.js, FORMAT.md.
- **19.12.2026** Hôtels : onglets (sections.hotels.tabs [{label, note, free_cancel, rows}]), un tableau par onglet ; free_cancel = l'offre Booking la moins chère avec annulation gratuite (toutes les offres gardées dans booking.offers) ; filtres Booking piscine + annulation gratuite documentés
  Où : ce_hotels.py (offers, best_offer), ce_render.py hotels(), template/app.js, template/style.css, FORMAT.md.
- **19.12.2026** Soirées RA dont le lieu n'est pas encore annoncé (« TBA », « TBC ») : plus de lien Maps ni d'épingle sur la carte, la ligne dit « Lieu pas encore annoncé » (Barcelone, 19.12.2026 : une recherche « TBA, Barcelona » tombait n'importe où).
  Où : ce_render.py (venue_tba, auto_clubs, soirees).
<!-- new entries above this line -->

## À faire (ce que le script ne fait pas encore)

- Le Shop Finder de DC est repris tel quel (`shopping/verbatim`) : son JSON boutiques n'a pas le format du shop-scout (pas de score marques/vibe/style). Pour le régénérer avec `shops`, il faudra relancer le shop-scout pour DC.
- ArtRabbit : le script lit les pages HTML (1 à 5 et les vues « current », « upcoming », « tonight »). La session NYC passait par `events.ajax`, qui donne toute la liste.
- artguide : le script lit les cartes de la ville (titre, lieu, adresse, dates, must-see, vernissage). Il ne lit ni les horaires ni les descriptions, qui demandent `/wp/v2/ag-exhibition-event` et `/wp/v2/ag-venue`.
- The Skint : le script garde les paragraphes bruts de chaque billet. Le tri par jour du séjour se fait à la main dans curation.json.
- Overpass (fonds de carte OSM) sature souvent : couper la requête par couche avec des reprises, comme la session DC.
- DICE et Luma ne montrent que les prochains événements. Pour un voyage dans plus de deux semaines, il faut les relancer peu avant.

## Pistes proposées (23.11.2026, gardées pour plus tard)

Proposées par Claude après le voyage NYC/DC. Loïc : « garde ca en mémoire, je vais bosser dessus plus tard » (24.11).
Rien n'est validé. Ordre conseillé : 4, puis 2, puis 1.

1. **« Près de moi, ouvert maintenant ».** La page utilise la position du téléphone (avec accord) et l'heure pour trier les restos, bars et expos ouverts autour de soi. Aujourd'hui les distances partent de l'hôtel et les horaires sont figés. Effort moyen (capacité « location » des artefacts).
2. **Marquer « fait » ou « aimé » sur chaque adresse**, mémorisé dans la page, et partagé avec Audrey sur la copie publique. Sert aux pistes 4 et 7. Effort moyen (état persistant ou partagé des artefacts).
3. **Vrais temps de trajet** à pied et en métro depuis l'hôtel (Google Routes) au lieu de la distance à vol d'oiseau × 1,3. Effort faible, quelques appels API.
4. **Bilan après le voyage : les listes de ville rejoignent les listes par type.** Une commande verse les listes « NYC · … » / « DC · … » dans les listes par type de Loïc (Restos, Italien, Bars…, voir personal/lifestyle/google-maps-lists/RUNBOOK.md), met ❤️ Favorites sur les adresses « aimé », puis supprime les listes de ville. Écritures une à une et vérifiées (règles du RUNBOOK). À noter : un lieu dans deux listes personnalisées n'affiche qu'une icône sur la carte, et on ne sait pas laquelle. Effort faible.
5. **Repartir des adresses déjà enregistrées.** Pour une nouvelle ville, reprendre d'abord les lieux de ses listes Google Maps (Favorites, Restos…) avec une pastille « déjà dans tes listes ». La sauvegarde du 18.11 (backup-2026-11-18.json) a les positions et les catégories. Effort faible.
6. **Mise à jour automatique avant le départ et chaque matin** : relancer DICE, Luma, RA et The Skint, détecter les lieux fermés définitivement (drapeau Google, comme les 112 lieux du 18.11) et les horaires changés, puis les signaler dans « À vérifier ». Effort moyen.
7. **Profil de goûts qui s'affine** : les adresses « aimé » enrichissent shop-profile.md et un profil restos, pour viser plus juste dans « Notre sélection ». Effort faible si la piste 2 existe.
8. **Plan B météo** : prévisions des jours du séjour ; un jour de pluie, la balade ou le rooftop bascule vers une expo. Effort faible.
9. **Liens de réservation** (Resy, OpenTable) remplis avec la date et 2 personnes pour les dîners de la sélection, avec le délai conseillé pour réserver. Effort faible à moyen.
10. **Un seul texte à écrire** : écrire la curation en français seulement et traduire l'anglais au build avec un glossaire, au lieu de tenir curation.json, curation.en.json et la copie publique. Effort moyen.
