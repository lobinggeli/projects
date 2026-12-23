# Swiss Architectural Plans — Drawing Like an Architect's Office (SIA 400 / SIA 2014 / Vaud)

Use this framework every time Claude draws a plan, section, elevation or site plan for a real Swiss building project, or exports one to CAD. The goal is a drawing that an architect, engineer or géomètre can read and import without redrawing it:
- the right plan for the phase,
- drawn to the Swiss graphic conventions (SIA 400),
- in the agreed data format (units, LV95/LN02, SIA 2014 layers),
- with the content the Vaud permit file asks for (RLATC art. 69).

It does **not** turn Claude's drawings into permit plans. In Vaud, permit plans are drawn and signed by a recognised architect, or by an engineer for plans in their own field (LATC art. 106–107a).

## Core Concept

A plan is "compatible" when it is right on three layers. A plan that gets only the first one right still has to be redrawn:

```
1. CONTENT   which plan, for which phase, at which scale, with which mandatory items
2. GRAPHICS  SIA 400: sheet & title block · 3 line weights · poché/colours · dimensions · levels · symbols
3. DATA      units · origin (LV95 + ±0.00 in LN02) · layers (SIA 2014) · PDF / DXF / IFC · delivery note
```

**The architect's conventions always win.** SIA 400 makes the "pilote d'opération" (normally the architect) set the drawing rules for everyone (§2.2.3). Ask for them first. Use the SIA defaults below only where the architect has none.

## When to Apply

- Drawing any variant, sketch or comparison plan for a real project (e.g. Galatry 3)
- Preparing a base drawing or brief for the architect, géomètre or engineer
- Reviewing plans received from the architect: what is missing, quick compliance checks
- Exporting the model to DXF/DWG, IFC or PDF for someone else
- Before the permit phase: checking that the file will contain what RLATC art. 69 requires

## Step 1 — Agree the Exchange Rules Before Drawing

SIA 400 (§2.2.6 and B.11.3.3) requires the parties to agree on: the file format, how files are exchanged, the layers actually used, the location and coordinates of the origin point, and the contents of a **delivery note (bordereau de livraison)** sent with every exchange. Ask the architect:

| Ask | Why it matters | Default if there is no answer |
|---|---|---|
| CAD/BIM software | Sets the formats that import cleanly (ArchiCAD, Vectorworks, Revit; Allplan is common at engineers) | — |
| 2D format and version | DWG/DXF for drawings, PDF for review | DXF (AutoCAD 2018) + vector PDF |
| 3D/BIM format | Model exchange | IFC4 (IFC 2x3 if their software prefers it) |
| Units | m vs mm mix-ups shift by a factor of 1000 | m. **Never exchange in cm** |
| Planimetric origin | Model must overlay the cadastre | LV95 (EPSG:2056) coordinates, or a local origin with its LV95 offset and rotation written in the delivery note |
| Height reference | Every level depends on it | ±0.00 = finished floor of the reference storey, with its altitude in m (LN02) stated on every sheet |
| Layer template | Their layers, or SIA 2014 | Pattern in Step 4 |
| Title block, plan numbering, pen table | Sheets must match theirs | SIA 400 B.1.3 content, 3 line weights |

**Delivery note** (one per exchange): project, sender, recipient, date, list of files with plan numbers and revision indices, phase, format and version, units, origin and height reference, layers used, what changed since the last exchange.

## Step 2 — Choose the Plan Set for the Phase

SIA 400 Annex A, mapped onto the SIA 102/112 phase numbers used in Swiss contracts. The mapping is an interpretation: SIA 400 refers to the older SIA LM 95 phase model.

| Phase (SIA 112) | SIA 400 file | Plans and usual scales | Main recipients |
|---|---|---|---|
| 31 Avant-projet | Avant-projet | Site plan 1:500/1:1000. Floor plans, sections, elevations 1:500/1:200/1:100 | Client, authorities (preliminary agreement), engineers |
| 32 Projet de l'ouvrage + 33 Demande d'autorisation | Projet définitif | Site plan 1:500 (géomètre). Every level, sections, all elevations 1:100 (or 1:50). Drainage 1:100. Exterior works | Authorities (permit), engineers, building physicist |
| 32 → 41 | Plans de détail | 1:20/1:10/1:5/1:1. Quantities and costs | Engineers, contractors |
| 41 Appel d'offres | Dessous d'exécution | 1:100/1:50/1:20. Basis for quantities and tender descriptions | Contractors, suppliers |
| 51–52 Projet d'exécution, exécution | Plans d'exécution | 1:50 general plans, 1:20 … 1:1 construction details. Engineer: formwork and reinforcement 1:50. CVSE (building services) coordination plans 1:50 | Contractors, authorities |
| 53 Mise en service | Plans de l'ouvrage achevé (as-built) | As the execution plans, updated with all site changes | Owner (operation, future works) |

**Usual scales (SIA 400 fig. 4)**: 1:10 000–1:2000 overview and zone plans · 1:1000–1:500 site and cadastral plans · 1:500–1:200 urban site plans, competitions, avant-projet · **1:100 projet définitif** · **1:50 general execution plans** · 1:20 and 1:10 execution · 1:5 and 1:1 details.

**Transformation of an existing building** (the Galatry case) adds three drawings:
1. **État existant**: the survey of the existing building. Take it from a measured survey (relevé), never from a model alone.
2. **Comparison plan** in the permit colours: grey = existing to keep, yellow = to demolish, red = new. SIA 400 B.8.11 suggests showing it as two plans for clarity: the existing building with the changes marked, then the transformed building.
3. **État projeté**: the building after the work.

### Vaud permit file checklist (RLATC art. 69, for new buildings, extensions, raised storeys, transformations and changes of use)

- [ ] File in **A4** format, plans **folded to A4** (210 × 297 mm)
- [ ] **Site plan** taken from the cadastral plan and **authenticated by a géomètre breveté**. It shows:
  - the owner and the neighbours' names
  - the building's map coordinates
  - building lines, zone limits, zoning use and servitudes
  - the project, using the architect's dimensions
  - distances to the boundaries (and to a lake or stream if under 20 m)
  - trees over 30 cm in diameter (measured at 1 m) that would be felled, and the forest limit
  - for transformations: the insurance number and the heritage-inventory rating (note au recensement)
  - vehicle accesses and water-protection sectors
  - every requested derogation (art. 71)
  - since 01.01.2026, for projects with several new buildings: the architect's reference for each building ("Bâtiment A"), also on the géomètre's plan
- [ ] **Plans of every level** (basements, ground floor, upper floors, attic) at **1:100 or 1:50**, with the **use of every room** and the **fire-protection measures**
- [ ] **Sections** needed to understand the project, with the **natural and finished ground profiles** (terrain naturel / aménagé)
- [ ] **All elevations**
- [ ] **Water and sewer drainage plan**: networks drawn with SIA 410 symbols (the wording of RLATC; SIA 400 cites SN 592 000 and VSA guidelines), with slopes and diameters up to the public connection
- [ ] **Exterior works** plan, with the exact connection to the road
- [ ] For transformations: **existing grey, demolition yellow, new red**
- [ ] Energy justifications, general questionnaire and special questionnaires (filled in on ACTIS-CAMAC), noise documents where relevant
- [ ] Signatures: plan author, landowner, promettant-acquéreur and client if any, power of attorney for the agent. Filing: **2 signed paper copies + 1 signed electronic copy, identical**, plus the **attestation de conformité**. Each special questionnaire goes in a separate PDF

## Step 3 — Apply the SIA 400 Graphic Conventions

### Sheet and title block (B.1)
- DIN A formats A0–A4 (A0 841 × 1189, A1 594 × 841, A2 420 × 594, A3 297 × 420, A4 210 × 297 mm). Keep the frame at least 5 mm from the paper edge. Fold to A4 with the title block visible.
- **Title block bottom right**, 5 mm from the right and bottom edges. Extra fields go above it: key plan, north arrow, scale bar, legend, layers.
- **Title block content**:
  - client: name, address
  - plan content: project; part of the project; file (e.g. "demande de permis de construire"); plan title; location (level, section, elevation); purpose of the last change
  - author: name, address, phone, e-mail
  - identification: mandate number, **plan number**, **scale(s)**, **revision index**, signatures, CAD information, **date**, sheet format
- Put a **graphic scale bar on every drawing** (plans get reduced). Label any enlargement or reduction as such.

### Presentation sheets (layout observed on a Vaud office's plan)
This layout comes from one real sales plan by a Vaud architecture office (2021, A4 landscape at 1:100, a flat in Corseaux) that the user gave as the example to follow. It is office practice, not a norm. Clients and agencies expect this look from a "plan d'architecte" used for presentation.
- **Title column on the left** (about 1/5 of the width), from top to bottom:
  1. the office's logo and address;
  2. the lot or sheet in big bold capitals (« LOT - 02 »), with the level under it (« REZ-DE-CHAUSSÉE INFÉRIEUR »);
  3. a **key plan**: the parcel dashed with its boundary points, roads and neighbours light grey, the building concerned dark grey with a thick outline, and « PARCELLE N° … »;
  4. a **north sign**: a circle with one needle pointing north;
  5. « ECH : 1/100 » at the bottom.
- **One line at the bottom right** instead of a boxed title block: « PHASE : … · DATE : 24 FEV. 2021 · PARCELLE : … · SITUATION : CORSEAUX - VD ». Labels are bold, values regular.
- **Wide capitals throughout**, in a Copperplate Gothic style. No dimensions.
- **Rooms**: one flat colour (lavender #AAAAFF), with the name in bold capitals and the area under it (« CUISINE / 18.42 M² »). Usual abbreviations: CH, SDB (bains), SDD (douche), WC.
- **Balcony or terrace**: a lighter tint (#D4D3FF) with a 50 cm slab grid.
- **Walls**: outer and load-bearing walls black, light partitions dark indigo (#4B4BA1).
- **Openings**: windows white in the wall with thin frame lines; sliding doors with an arrow.
- **Fittings and furniture**: thin outlines. Shared stairs and halls stay white.
- **Entrance**: « ENTRÉE » with a black triangle. The unit's label sits at its door (number, rooms, m²).
- For a permit or execution set, keep the SIA title-block content (author, plan number, revision index, ±0.00 altitude), the dimensions and the levels. Put them in the column or in the strip.

### Lines (B.3, table 4)
- **At most three line weights** per drawing, clearly different: **0.25 / 0.50 / 1.00** or **0.18 / 0.35 / 0.70 mm**. Not 0.25 / 0.35 / 0.50.
- If a sheet will be reduced, use at least: 0.35 mm for a ×2 linear reduction (A1 → A3), 0.50 mm for ×2.83, 0.70 mm for ×4.

| Line | Thin | Medium | Thick |
|---|---|---|---|
| Continuous | Coordinate grid, dimension lines, hatching, construction lines, visible edges | Cut lines, visible edges, graphic symbols, reference marks | Cut edges of the main structural elements, **section line of the finished ground** |
| Dashed | Hidden edges below or behind the cut plane | Same, **natural ground** | **Natural ground** |
| Dash-dot | Axes, contour lines, building lines | Important edges below or behind the cut plane | **Position of a section cut** |
| Dotted | Construction lines, axis grid | As dashed | As dashed |

In sections: **natural ground (TN) dashed, finished ground (TF/TA) continuous**.

### Text (B.2)
- Text must read **from the bottom or from the right** of the sheet. CAD text may use upper and lower case. Stroke width at least h/10. Size the text by scale.

### Cut surfaces and materials (B.8.3)
- Outline cut surfaces with a thick line.
- **At 1:100 and smaller, fill every cut surface the same way (solid black or one uniform fill), whatever the material.**
- At 1:50 and larger, add a material symbol only where the material could be unclear.
- Conventional colours (fig. 34):

| Material | Colour | Material | Colour |
|---|---|---|---|
| Clay brick | red (cinnabar) | Solid wood, glulam | yellow to brown |
| Refractory brick | dark red | Wood-based panels | light brown |
| Sand-lime brick | grey | Metal | light/sky blue |
| Cement blocks | olive green | Steel in section | black |
| **Concrete, reinforced or plain** | **green** | Insulation, absorbent | pink |
| Exposed concrete (béton de parement) | green + "Type" label | Waterproofing, membranes | black/white |
| Concrete blocks, artificial stone | blue-grey | Sealant | yellow |
| Mortar, plaster, render | violet | Glass | dark green |
| Natural stone | blue | Plastics | grey |

- Abbreviations: B béton, LB lightweight concrete, M masonry. MB = clay brick, MC = cement blocks, MK = sand-lime brick, MP = aerated concrete. BLC = glulam.

### Dimensions (B.5)
- **State the unit on the sheet** ("cotes en m").
- Swiss practice: dimensions under 1 m may be written in cm, with millimetres as a superscript (52 = 0.52 m; 2⁵ = 2.5 cm).
- The dimension figure sits **above** the line, half its height away, and reads from the bottom or the right. On oblique chains it is still written above the line.
- **A figure written below the line is a height**:
  - doors: from the threshold or finished floor to the underside of the rough lintel or rough slab
  - windows: from the top of the sill piece (pièce d'appui) to the underside of the rough lintel
  - So an opening reads width above the line, height below.
- Rectangular section: width × height (30 × 1.80). Round section: ø 12.
- Dimension ticks are twice as thick as dimension lines. Extension lines stop just short of the object and should not cross.
- **The figure prevails over the drawing.** If a dimension doesn't match the drawing, draw a short line above the figure.
- Angles in degrees. Slopes in % or ‰: a **drainage slope arrow points down**, a **stair or ramp arrow points up**.

### Levels (B.5.4, fig. 18–19)
- Levels are **always in metres**, signed: +3.25, −2.85, ±0.00.
- **±0.00** is usually the **finished floor of the ground floor**. Write its altitude on the sheet: "±0.00 = 483.35". A storey may exceptionally use its own ±0.00, but only if the title block says so.
- **Finished level (fini) = open triangle; rough level (brut) = filled triangle.**
  - Upper faces: the triangle sits under the figure, pointing down onto the line.
  - Lower faces (soffits): the triangle points up.
  - In plans, finished over rough can be written in a box (+3.30 / +3.25).

### Views, references and building elements (B.6, B.9)
- **Section marks**: an arrow shows the viewing direction, plus a letter ("Coupe A"). Add the plan number when the view is on another sheet. Detail circles work the same way ("Détail G, plan 147").
- **Stairs in plan**: cut at about **2/3 of the storey height**.
  - A continuous line with an arrowhead shows the **way up** (stairs and ramps alike).
  - Single-storey stair: draw the part above the cut in dash-dot.
  - Stair serving several storeys: draw the flight arriving from below and the flight leaving upwards.
- **Windows and doors**: use the B.9 symbols (opening type, hinge side, threshold). Abbreviations:

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| F | fenêtre (window) | VI3 | triple glazing |
| PF | porte-fenêtre (French window) | Vol. roul. | roller shutter |
| App. | appui (sill) | St. vén. | Venetian blind |
| Lint. | linteau (lintel) | | |

- **Transformations**: keep = **grey** (RLATC art. 69 ch. 10 for Vaud permit plans; SIA 400 says black), demolish = **yellow**, new = **red**. For filled-in or new openings, use the SN EN ISO 7518 symbols.
- **Openings for services (réservations, B.10)**:

| Opening | In a wall | In a slab | In a floor | In a foundation |
|---|---|---|---|---|
| Hole (percement) | PM | PD | PS | PF |
| Sleeve (manchon) | MIM | MID | MIS | MIF |
| Recess (évidement) | EM | ED | ES | EF |

  - Other codes: OR = filled-in opening; trade prefixes E (electrical), CH (heating), V (ventilation), CL (air conditioning), R (refrigeration), S (sanitary).
  - Show a slab opening on the plan of the level **below** that slab.
  - Dimension from fixed structural elements. Heights go from the finished floor to the top edge of the opening, or to the axis of a sleeve.
- **Plan abbreviations (B.8.10)**:
  - TN terrain naturel, TF terrain futur, S/M/P sol/mur/plafond (floor/wall/ceiling)
  - Drainage: EU eaux usées (wastewater), EM eaux ménagères (grey water), EV eaux vannes (WC), EC/EP eaux claires/pluviales (clean/rain water), Reg. regard (inspection chamber), DR drain, Siph. siphon (trap)
  - Engineer's reinforcement plans: s = bar spacing, inf. = bottom layers, sup. = top layers

## Step 4 — Data: Coordinates, Heights, Layers, Formats

### Coordinates and heights
- **Planimetry: LV95 (EPSG:2056)**, E ≈ 2 5xx xxx, N ≈ 1 1xx xxx. RLATC art. 69 requires the building's map coordinates on the site plan. SIA 400 B.4.3 suggests federal coordinates on site and floor plans of larger projects.
- **Heights: LN02 (EPSG:5728)** is the official frame of the official cadastral survey. LHN95 is a scientific frame that was never introduced officially. Raw GNSS ellipsoidal heights are not altitudes. For a 3D model, use EPSG:2056 + 5728.
- Some CAD programs lose precision with 7-digit coordinates. The usual fix is a local project origin plus a documented survey point with its LV95/LN02 values. Write the offset and rotation in the delivery note.

### Layers (SIA 2014)
- **SIA 2014:2017** "CAO/DAO – Échange de données – Structure et codification des calques" (in force since 01.09.2017) replaced the 1996 technical sheet.
  - It follows **ISO 13567-1**, implemented in a more up-to-date way.
  - It **leaves the element classification open**. Its examples use **eBKP-H (SN 506 511)** for buildings and eBKP-T (SN 506 512) for civil works. The 1996 sheet imposed the old CFE (EKG) codes.
  - It defines a **header for CAD files** and covers how 2D and 3D work together.
  - The code tables and sample structures are on the SIA website.
  - Two companion sheets cover the strategic and organisational sides of CAD exchange: **SIA 2035** and **SIA 2036** (2009).
  - Use the architect's template when there is one.
- ISO 13567 field pattern (as described in the 1996 sheet; the 2017 sub-keys may differ):

| # | Field | Length | Codes |
|---|---|---|---|
| 1 | Agent | 2 | A1 architect, KI structural engineer, HL heating/ventilation, S- sanitary, EV/ES electrical |
| 2 | Element | 6 | eBKP-H code |
| 3 | Presentation | 2 | E element, T text, H hatching, D dimensions, J section/detail marks, K revision marks, G grid, P sheet. Second character = language (F/D/E/I) on text layers |
| 4 | Status | 1 | **N new, E existing, R to remove, T temporary**, O/F moved (origin/final) |
| 5 | Sector | 4 | e.g. storey |
| 6 | Phase | 1 | |
| 7 | Projection | 1 | 0 plan, 1 elevation, 2 section, 3 3D |
| 8 | Scale | 1 | |

  - Fields 1–3 are compulsory. Unused fields in the middle are filled with "_".
  - **The status field gives the permit colours directly: E → grey, R → yellow, N → red.**
- SIA 400 table 7 gives a simple published example with the old codes: A-E4 exterior walls, A-E6 interior walls, A-E04 stairs, A-E44 cladding, A-P51 sanitary fittings, B-E411 load-bearing concrete walls, A-M1 partitions and doors, A-M3 floor finishes, A-R0 furniture. Each comes in three variants: -E elements, -T texts, -C dimensions.
- **Base plan rule** (SIA 400 B.11.3.2):
  - The architect's base plan (structure, façades, stairs, wet rooms, origin point) has **one author**. Only that author changes it.
  - Every specialist draws on their **own layers** on top of it.
  - Once an architect is appointed, Claude's proposals go on separate layers or overlays, never into the architect's base.

### Formats
- **PDF**: vector, at **true scale** on an A-format sheet, with the scale written and a scale bar (1:100 → 1 m = 10 mm on paper). For CAMAC, the electronic copy must be identical to the signed paper copy.
- **DXF/DWG**:
  - Model space 1:1, `$INSUNITS = 6` (metres).
  - Coordinates as agreed in Step 1.
  - One layer per element/status, lineweights set by layer (DXF stores 1/100 mm: 18/35/70 or 25/50/100).
  - Text heights sized for the plot scale.
  - Before sending, check that hatches, line types and fonts survive the export (SIA 400 B.11.2).
- **IFC**:
  - IFC4, georeferenced with `IfcMapConversion` + `IfcProjectedCRS` (EPSG:2056, vertical datum LN02).
  - Storeys (`IfcBuildingStorey`) at their elevations from ±0.00.
  - Elements typed (IfcWall, IfcSlab, IfcWindow, …), with the status (new/existing/demolish) as a property.

## Step 5 — Technical Checks on Every Residential Plan (Vaud)

| Topic | Rule | Source |
|---|---|---|
| Room height | ≥ **2.40 m** floor to ceiling in habitable or work rooms. Attics: 2.40 m over at least half the usable area, counted where the height is ≥ 1.30 m. Exceptions possible in transformations that keep the existing floors | RLATC art. 27 |
| Room volume | ≥ 20 m³. Bedrooms for more than one person: ≥ 15 m³ per occupant | RLATC art. 25 |
| Daylight & air | Windows ≥ **1/8 of the floor area** and ≥ 1 m². Dormers and roof windows: 1/15 and ≥ 0.80 m². Derogations possible for existing buildings | RLATC art. 28 |
| Guard needed | From **1.00 m** of fall height. Up to 1.50 m, making the edge hard to reach (planters, etc.) can replace it | SIA 358 via bfu 2.003 (2020) |
| Guard height | ≥ **1.00 m** above the walkable surface. Stair guards ≥ **0.90 m**. Windows: measured from the top of the lowest fixed frame part. A surface you can stand on (bfu: ledges over 12 cm wide) less than 65 cm above the floor counts as walkable, so measure from it | SIA 358 via bfu 2.003 |
| Gaps (children) | Up to 75 cm high, no opening may let a **12 cm sphere** through | bfu 2.003 |
| Stairs | Step rule **62 ≤ 2h + g ≤ 65 cm**, safety rule 45 ≤ g + h ≤ 47 cm, comfort rule g − h ≈ 12 cm. Tread **g ≥ 26 cm**. Private interior stairs: g 26–29, h 17–19 cm. Headroom **2.10 m**. Width in a single-family house ≥ **0.90 m**. Winders: at least 15 cm at the narrow end (AEAI) | bfu 2.007 (2020) |
| Areas | Surface tables per SIA 416 (2003): SP floor area = SN net + SC construction. SN = SU usable (SUP main + SUS secondary) + SD circulation + SI installations. VB built volume | SIA 416 |
| Fire | AEAI 2015 prescriptions apply. The PPI 2026 revision has slipped to autumn 2027 at the earliest; the date has been uncertain since the Crans-Montana fire | AEAI / ECA Vaud |
| Structure | Mark load-bearing vs non-load-bearing walls, use an axis grid (B.4.1), give rough (brut) dimensions and levels. The engineer works to SIA 260–267 (SIA 261 actions incl. seismic, 262 concrete, 266 masonry, 267 geotechnics) and SIA 269 for existing structures | SIA 400 + SIA 26x |

## Step 6 — Who Draws What, and What Claude Delivers

| Actor | Produces | Claude's role |
|---|---|---|
| Géomètre breveté | Authenticated site plan, cadastral survey data, terrain points, setting-out on site | Brief them; overlay their data on the model |
| Architect (pilote) | Base plan and all architectural plans; signs the permit plans | Sketch variants on their base (own layers), check them, compare versions |
| Civil engineer | Structural concept, formwork and reinforcement plans 1:50, bar lists | Prepare questions (load path, openings, seismic); see [Existing Building Modifications](existing-building-modifications.md) |
| CVSE engineers (building services) | Coordination plans 1:50, schematics | Check service openings and plant-room space |
| Claude | **Working drawings**: sketches, variants, comparisons, checks, quantities, exports | Mark every sheet "esquisse — non contractuel, à vérifier par relevé". Never present it as a survey, a permit plan or a structural design |

## Step 7 — Quality Check Before Sending (SIA 400 §2.2.7)

- [ ] Right plan type and scale for the phase. Scale written **and** scale bar. North arrow on plans and site plans
- [ ] Title block complete: plan number, revision index with date and purpose, author, file name, sheet format
- [ ] Unit stated. **±0.00 given as an absolute altitude (LN02)**. Finished and rough levels told apart (open vs filled triangle)
- [ ] Every dimension chain adds up to its overall dimension. Figures agree with the drawing, or are marked where they don't
- [ ] At most 3 line weights. Cut elements solid at 1:100. TN dashed and TF continuous in sections
- [ ] Section letters on the plans match the section sheets. Arrows show the viewing direction
- [ ] Stairs: way-up arrow, number of risers × riser height, tread, step-rule check
- [ ] Transformations: grey/yellow/red applied consistently (layer status E/R/N)
- [ ] Room names (use) and areas on every room. Legend for symbols and colours
- [ ] Export check: layers, units, origin and lineweights survive the DXF/IFC round trip. Delivery note written

## Applying It to the Galatry 3 Model

- The generator's plans are in **cm, x east, z south (north up)**, with signed levels relative to a ±0.00. The LN02 altitude of ±0.00 and the LV95 fit (offset + rotation) are in the project's private notes. Convert to **metres** and apply the fit on every export; never send cm.
- The geometry comes from the cadastre, swissALTI3D and drone photos, so it is accurate to decimetres at best. For the architect it is a **design intent**, not a survey: they will need a **relevé de l'existant** and the original permit file from the commune archives.
- The site already shows "Actuel / Projet". A permit-compatible set also needs the **grey/yellow/red comparison plan** and sections showing **TN dashed and TA continuous**.
- These sheets exist since 02.11.2026: `personal/real-estate/galatry-project/archi_plans.py` draws 8 A3 sheets (site plan, both levels, both transformation plans, two sections, four elevations) into the « Plans d’architecte » page of the Plans artifact. Rerun it through `artifact/build.py` after any plan change, and change drawing rules there, not in the HTML.
- Since the evening of 02.11.2026 these sheets use the presentation layout above, at the user's request: column, key plan, north needle, strip, lavender rooms. They keep the dimension chains, levels, section marks and grey/yellow/red transformation sheets. The office's logo is not copied; the column starts with the project's own name and address. The page borrows the project page's CSS, which already styles `.room`, `.rl`, `.tag` and `.key`, so the sheet classes carry a `g-` prefix. Its print CSS also has to cancel that CSS's flex gaps and figure borders: without it, the 8 sheets printed on 24 A3 pages.

## Common Pitfalls

- **Exchanging in centimetres**, or without stating units, origin and the ±0.00 altitude.
- **Hatching materials at 1:100**: cut surfaces should be one uniform fill at that scale.
- **Mixing finished and rough levels**, or using GNSS ellipsoidal heights instead of LN02 altitudes.
- **Black instead of grey** for "existing" on Vaud permit plans: SIA 400 says black, RLATC art. 69 says grey. For the permit, use grey.
- **Editing the architect's base plan** instead of drawing on separate layers.
- Forgetting the **drainage plan**, the **exterior works plan**, the **room uses** or the **fire measures**: all are explicit items of RLATC art. 69.
- Treating a model-derived plan as a survey, or as plans "conformes" (as-built).

## Limitations

- SIA standards are paid documents. This skill is based on the full French text of **SIA 400:2000** (1st edition 2001; no newer edition found, checked 11.2026) and of the **1996 SIA 2014 technical sheet** (its layer-structure part). For **SIA 2014:2017** only the foreword and table of contents were read, so the exact 2017 sub-key codes are not here. For SIA 416 and SIA 358 it relies on secondary sources: the bfu documentation on SIA 358 and published summaries. Check the current editions in the SIA shop before relying on a specific clause.
- The RLATC text comes from the lexfind consolidated version (file dated 2020), plus vd.ch notices on the 2022 filing rules (art. 73: paper + electronic copy) and the 2026 change to art. 69 (building references). Check the current BLV text before filing.
- **SIA 2051 (BIM, 2017)** was announced as withdrawn at the end of 2024 in favour of SN EN ISO 19650 (per Espazium; not checked directly). The IFC and DXF settings above are common practice, not a Swiss norm.
- Communal regulations can add requirements (e.g. altitudes at the building corners, gabarits/profiles). Check the commune's rules and the [Corseaux Planning & Zoning References](../real-estate/corseaux-planning-zoning-references.md).

---

**Use in conjunction with**:
- [Existing Building Modifications](existing-building-modifications.md): what a change may do (urbanism + structure) before drawing it
- [Renovation Permits & Costs in Vaud](../real-estate/renovation-permits-costs-vaud.md): CAMAC procedure and timelines
- [Corseaux Planning & Zoning References](../real-estate/corseaux-planning-zoning-references.md): zone rules that the plans must show compliance with

**Sources**:
- SIA 400:2000 *Élaboration des dossiers de plans dans le domaine du bâtiment*, French text ([HES-SO course copy](https://cyberlearn.hes-so.ch/pluginfile.php/843832/mod_resource/content/1/sia/400_f.pdf)): annex A (plan files by phase), annex B (formats, title block, scales, lines, dimensions, levels, symbols, transformations, service openings, CAD layers)
- SIA Cahier technique 2014 (1996) *Organisation des couches de CAO* ([HES-SO course copy](https://cyberlearn.hes-so.ch/pluginfile.php/843829/mod_resource/content/1/sia/2014_f.pdf)); SIA 2014:2017 front matter, foreword and table of contents ([irbnet](https://www.irbnet.de/daten/Inhaltsverzeichnisse/sia_815.pdf)); examples of authority layer rules: [Genève](https://www.geneve.ch/themes/amenagement-construction-energie/informations-professionnel/elaborations-plans/nomenclature-couches), [Basel-Stadt](https://www.hochbauamt.bs.ch/dam/jcr:72d95810-2ce7-4e7c-837c-64423fe7c792/Layerstruktur.pdf)
- [RLATC 700.11.1, lexfind](https://www.lexfind.ch/tolv/97127/fr): art. 25, 27, 28, 69–73
- [vd.ch: Réaliser son dossier de demande de permis de construire](https://www.vd.ch/territoire-et-construction/permis-de-construire/realiser-son-dossier-en-vue-dune-demande-de-permis-de-construire); [Révision de l'art. 69 RLATC 2026](https://www.vd.ch/actualites/actualite/news/25856-revision-69-rlatc-2026); [ACTIS-CAMAC access](https://www.vd.ch/territoire-et-construction/permis-de-construire/lacces-a-la-plateforme-actis-camac-passe-par-le-portail-securise)
- [bfu 2.003 Garde-corps (2020)](https://www.bfu.ch/sites/assets/Shop/bfu_2.003.02_Garde-corps.pdf); [bfu 2.007 Escaliers (2020)](https://www.bfu.ch/sites/assets/Shop/bfu_2.007.02_Escaliers.pdf)
- [swisstopo: national height network LHN95](https://www.swisstopo.admin.ch/en/national-height-network-lhn95) (LN02 remains the official frame); [EPSG:5728 LN02 height](https://epsg.io/5728)
- SIA 416:2003: [Vaud public-tender annex L9](https://www.vd.ch/fileadmin/user_upload/themes/economie_emploi/march%C3%A9s_publics/Guide_romand/Fran%C3%A7ais/Annexe_L9_2022.doc)
- AEAI PPI 2026 timing: [AEAI/AIET note of April 2026 (via commune of Gimel)](https://www.gimel.ch/files/1774437848-revision_prescriptions_suisses_protection_incendie_01-04-2026-49815.pdf), [AWP/ATS dispatch on the pause after Crans-Montana](https://allnews.ch/node/148273), [BFH project page](https://www.bfh.ch/fr/recherche-bfh/projets-de-recherche/2019-807-294-441/)
- SIA 102/112 phase names: [suissetec note on partial phases (2024)](https://suissetec.ch/files/PDFs/Merkblaetter/Alle%20Branchen/Franz/2024_05_NT_Phases_partielles_planification_execution_FR_editierbar.pdf)

**Framework version**: 1.0 (November 2026)
