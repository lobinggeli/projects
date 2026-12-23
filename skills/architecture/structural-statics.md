# Structural Statics for Renovations: Will the House Still Stand Without This Wall? (SIA 260/261, Vaud)

Use this skill to learn the statics behind a renovation that removes or opens walls, and to apply it to a real house. It answers four questions. Which walls carry what? What must replace them? How big must the new beam, bearings, posts and footings be? Does the house keep enough bracing for wind and earthquake? Part 1 is a short course, Part 2 a step-by-step method, and Part 3 the calculator `scripts/statics/wall_removal.py`, which does the arithmetic.

The output is a **pre-dimensioning and a brief for the civil engineer**, never an execution design. In Switzerland, a change to the load-bearing structure is designed and signed by a civil engineer (SIA 260 series; SIA 269 for existing structures). This skill lets you check orders of magnitude, ask the right questions and spot a wrong answer. Nothing is cut or built on its numbers alone.

## Core Concept

A house stands as long as two paths stay complete after the work:

```
  GRAVITY (vertical)                            LATERAL (wind, earthquake)
  roof ──► rafters / purlins ──┐                horizontal force at each floor
  floor slab or joists ────────┤                          │
  wall of the storey above ────┤                floor slab = stiff plate (diaphragm)
                               ▼                          │
  WALL  ── or its replacement: beam ─► bearings ─► piers / posts    walls parallel to the force,
                               ▼                          ▼         in BOTH directions
  foundation strip ──► soil                     foundations ──► soil
```

Every wall is one of four things. Know which before touching it:

| The wall is… | What happens if it goes | What replaces it |
|---|---|---|
| **Neither support nor brace** (cloison) | Nothing, unless the slab has crept onto it over the decades | Remove, in stages if the slab bears on it. SIA 261 2.3.5 asks that the effects of removing non-structural elements be examined |
| **A support** (mur porteur, refend) | Whatever sits on it loses its support: slab, wall above, roof posts | Beam + bearings (+ posts + footings) + props during the work |
| **A brace** (mur de contreventement) | The storey loses stiffness and strength sideways, and may twist | Keep piers, add a steel frame or a new wall elsewhere: engineer |
| **Both** | Both of the above | Both of the above |

Removing an intermediate support of a floor is never "just a longer span". The span doubles. The bending moment where the wall stood flips from hogging (top of the slab in tension) to sagging (bottom in tension). It becomes about 4× the moment of each original span, with about 16× the deflection, because the moment grows with L² and the deflection with L⁴. The slab's reinforcement was not placed for that. The replacement beam must take the load **before** the wall goes.

## When to Apply

- Before buying or planning a renovation that opens the plan: kitchen to living room, stair opened, fireplace wall removed
- When someone says a wall "isn't load-bearing" or "a beam will do": check the claim and the size
- Before meeting the engineer: arrive with the load takedown, the options and the open questions
- When reviewing an engineer's proposal or a contractor's quote: beam size, bearings, props, posts

## Part 1: Statics in a Few Pages

### 1.1 Units and orders of magnitude

| Quantity | Unit | Feel |
|---|---|---|
| Force | kN | 1 kN ≈ 100 kg |
| Line load | kN/m | load per metre of wall or beam |
| Surface load | kN/m² | 2 kN/m² is the live load of a home (SIA 261) |
| Moment | kN·m | force × lever arm |
| Stress | N/mm² (= MPa) | old brick masonry takes a few N/mm²; steel S235 yields at 235 |

Typical values in a 1960s Swiss house, from SIA 261 unit weights:

- A 16 cm reinforced-concrete slab weighs 4.0 kN/m².
- With 5 cm screed, tiles, a plaster ceiling and 0.8 kN/m² for light partitions, it reaches about 6.3 kN/m², plus 2.0 kN/m² of live load.
- A 15 cm perforated-brick wall with render weighs about 2.4 kN/m² of wall, so about 5.8 kN/m for a 2.45 m storey.
- An interior wall under such a slab, with about 4 m of span on each side, receives about 38 kN/m permanent and 10 kN/m live load (see the worked example).

### 1.2 Equilibrium, supports and reactions

A structure at rest satisfies ΣH = 0, ΣV = 0 and ΣM = 0 about any point. Supports provide the reactions:

| Support | Blocks | Reactions | Example |
|---|---|---|---|
| Simple bearing (appui simple) | vertical movement | V | steel beam on a concrete pad |
| Pin (articulation) | both translations | H, V | bolted post base |
| Fixed (encastrement) | translations and rotation | H, V, M | cantilever balcony, RC wall–slab joint |

- **Statically determinate** (isostatic): equilibrium alone gives the reactions, as for a simply supported beam. A renovation beam is almost always designed this way because the result doesn't depend on how stiff the supports are.
- **Statically indeterminate** (hyperstatic): more supports than needed, as in a slab continuous over several walls. Loads share according to stiffness. The redundancy is a reserve, but changing one support redistributes loads to all the others. That includes removing a wall or replacing it with a beam that sags.

### 1.3 Moment, shear and deflection: the cases you need

L = span, q = uniform line load, P = point load, p = peak of a triangular load, E = modulus of elasticity, I = second moment of area.

| Case | Reactions | Max shear | Max moment | Max deflection |
|---|---|---|---|---|
| Simply supported, uniform q | qL/2 each | qL/2 | qL²/8 at mid-span | 5qL⁴/(384EI) |
| Simply supported, P at mid-span | P/2 each | P/2 | PL/4 | PL³/(48EI) |
| Simply supported, P at a (b = L − a) | Pb/L and Pa/L | the larger one | Pab/L under P | (calculator) |
| Simply supported, triangle with peak p at mid-span | pL/4 each | pL/4 | pL²/12 | pL⁴/(120EI) |
| Cantilever, uniform q | qL and M = qL²/2 at the root | qL | qL²/2 | qL⁴/(8EI) |
| Cantilever, P at the tip | P and M = PL | P | PL | PL³/(3EI) |
| Two equal continuous spans, uniform q | 0.375qL, **1.25qL**, 0.375qL | 0.625qL | qL²/8 (hogging, over the middle support) | (calculator) |
| Fixed at both ends, uniform q | qL/2 each | qL/2 | qL²/12 (hogging) at the ends, qL²/24 at mid-span | qL⁴/(384EI) |

The calculator's beam solver is checked against the first four rows (`selftest`).

### 1.4 Continuity: why the middle wall carries more than "half of each span"

The tributary rule (half the span on each side) is exact only for simple spans: timber joists that end on the wall, or precast planks. A reinforced-concrete slab cast continuously over an interior wall puts more load on it:

- **25 % more** with two equal spans (1.25qL instead of qL);
- 10 to 15 % more at the first interior support with three or more spans (1.10qL for three equal spans, 1.14qL for four).

For unequal spans the calculator applies the three-moment equation (`"distribution": "continuous"`). Use simple tributary widths only when you know the floor is made of simple spans.

When the wall becomes a beam, the beam sags a little. The slab then sheds some load to the façades, and its hogging moment over the old support drops. That is why the beam must be **stiff** (see the deflection limits below) and tightly **packed** (calé) against the slab. A beam that has to sag before it picks up the load lets the slab crack.

### 1.5 Strength and stiffness of a beam

- Bending stress is σ = M/W. The beam is strong enough when M_Ed ≤ M_Rd = W·f_d. For a rectangle b × h, I = bh³/12 and W = bh²/6: depth counts squared for strength and cubed for stiffness.
- **Steel:** E = 210,000 N/mm². S235 yields at 235 N/mm² and S355 at 355. Rolled HEB, HEA and IPE sections in bending usually work with the plastic modulus W_pl.
- **Glulam GL24h:** design values f_m,d = 16.0 N/mm², f_v,d = 1.8 N/mm², E = 11,500 N/mm² (SIA 265:2021 tab. 9).
- **Solid timber C24:** 14.1, 1.5 and 11,000 N/mm² (tab. 8). Timber creeps: the long-term deflection is (1 + φ) × the instant one, with φ = 0.6 indoors for conditioned timber (tab. 5).
- **Under masonry, stiffness governs, not strength.** SIA 260:2013 tab. 3 gives the indicative deflection limits and the load case for each:

| What the deflection affects | Limit | Load case (SIA 260) |
|---|---|---|
| Brittle elements carried: masonry, tiles, plaster | span/500 | rare: G + Q₁ + ψ₀Qᵢ, incl. long-term effects |
| Ductile elements carried | span/350 | frequent: G + ψ₁Q₁ + ψ₂Qᵢ, incl. long-term effects |
| Use and operation; comfort | span/350 | frequent, variable actions only |
| Appearance | span/300 | quasi-permanent: G + ψ₂Qᵢ, incl. long-term effects |

Sliding doors and large glazing under a beam tolerate far less than span/500: get the limit from the window maker. SIA 260 itself says that very sensitive elements need constructive measures, not only a stiffer beam.

**Pre-sizing chart.** This is calculator output, not a design: steel S235, simply supported, compression flange restrained, span/500 under the rare combination, live load category A. Each cell gives HEB / IPE; the letter in brackets is the governing check (w deflection, M bending).

| Line load g_k + q_k (kN/m) | L = 2 m | L = 3 m | L = 4 m | L = 5 m |
|---|---|---|---|---|
| light: 10 + 3 | HEB 100 (w) / IPE 140 (w) | HEB 140 (w) / IPE 180 (w) | HEB 180 (w) / IPE 220 (w) | HEB 200 (w) / IPE 270 (w) |
| medium: 25 + 6 | HEB 120 (w) / IPE 160 (w) | HEB 180 (w) / IPE 220 (w) | HEB 220 (w) / IPE 300 (w) | HEB 260 (w) / IPE 360 (w) |
| heavy: 40 + 10 | HEB 140 (w) / IPE 180 (w) | HEB 200 (w) / IPE 270 (w) | HEB 240 (w) / IPE 330 (w) | HEB 300 (w) / IPE 400 (w) |
| very heavy: 60 + 12 | HEB 160 (w) / IPE 220 (M) | HEB 220 (w) / IPE 300 (M) | HEB 260 (w) / IPE 360 (w) | HEB 320 (w) / IPE 450 (w) |

How to read it:

- Deflection governs almost everywhere.
- An IPE (narrow flange, fits inside a 15 cm wall) needs about 1.2 to 1.4 times the depth of an HEB.
- Glulam under the same loads becomes very deep. With 25 + 6 kN/m and at most 160 mm of width, the calculator gives GL24h 140×400 over 3 m and 100×760 over 4 m, the latter governed by shear. That is why steel is the usual choice under bearing walls.

### 1.6 Compression members: posts and piers

- A slender post fails by **buckling** long before its material crushes. The Euler load is N_cr = π²EI/L_cr². Steel design reduces the squash load A·f_y by a factor χ from the buckling curves of EN 1993-1-1, so N_Rd = χ·A·f_y/γ_M1.
- A post pinned at both ends, the usual assumption under a beam, has a buckling length equal to its height.
- An H-section buckles about its weak axis. A square hollow section (SHS) is equally stiff both ways, which is why SHS posts are common in renovations.
- A **masonry pier** (trumeau) left between two openings concentrates the load: σ = N/(l·t). Its resistance drops with slenderness and with eccentric load. SIA 266 has a reduction factor for that; the calculator does not include it.

### 1.7 Masonry: what it can and cannot do

- **Strength.** Masonry works in compression and hardly at all in tension. Today's "standard masonry" under SIA 266 is f_xk = 7.0 N/mm² and f_xd = 3.5 N/mm² for clay brick (MB) and calcium silicate (MK), per manufacturers' design guides. For 1960s masonry of unknown quality, the calculator assumes f_xd = 2.0 N/mm² until a probe or a test says otherwise. That value is an assumption of this skill.
- **Arching over openings** (effet de voûte). The lintel then carries only the triangle of masonry inside 45° lines from its ends. This works only if all three conditions hold:
  - the masonry above the opening is at least half the span high;
  - there is enough wall on both sides to take the thrust (not near a corner, an end or a movement joint);
  - the masonry is laid in running bond.

  This is US concrete-masonry practice. European practice often uses a 60° triangle, which is more conservative. A slab or a point load inside the triangle still bears on the beam. In a house where the slab is 30 to 60 cm above the door head, no opening wider than about 1 m has room to arch, so design for everything above.
- **Concentrated loads** spread at about 60° to the horizontal in bonded masonry (same source). The bearing under a beam end is often the weak point. In the worked example, 124 kN on 15 × 20 cm of old brick gives 4.1 N/mm², about twice what the masonry is assumed to take. The answer is a concrete bearing pad (sommier) or a post.

### 1.8 Lateral stability (bracing) and earthquakes

- Wind and earthquakes push sideways at every floor. Each slab acts as a stiff plate (diaphragm) and carries the force to the walls parallel to it. Each storey therefore needs enough wall **in both directions**, continuous down to the foundations, and spread out so that the stiffness centre stays near the mass centre. Otherwise the storey twists.
- The classic renovation failure is opening up the ground floor of a masonry house (open plan, large glazing) under an intact upper floor. That creates a **soft storey**.
- **Corseaux is in seismic zone Z2**, with a design ground acceleration a_gd = 1.0 m/s². Switzerland has five zones (Z1a 0.6, Z1b 0.8, Z2 1.0, Z3a 1.3, Z3b 1.6 m/s², SIA 261:2020 16.2.1.2). The zone was read from the federal map layer on 02.11.2026; Cully, further west, is Z1b.
- **Existing buildings** are assessed under SIA 269/8. Its compliance factor α_eff compares the building's resistance with what a new building must have. Minimum values α_min depend on the building class, and measures between α_min and 1.0 are judged on proportionality. These details come from secondary sources; the SIA 269/8 text was not read.
- The Federal Office for the Environment states that owners must have their buildings examined at the latest during a major transformation or renovation (SIA 269 §6.1.2).

## Part 2: The Method

### Step 1: Collect what exists

| Source | What it gives | Where |
|---|---|---|
| Original permit file (plans, sections) | wall layout, thicknesses, sometimes materials | commune archives (Vaud: the technical office) |
| Engineer's drawings (coffrage, armature) | slab thickness and spans, **top reinforcement over supports**, beams, lintels | same file, or the original engineer's office |
| Probes (sondages) | wall material and thickness, joint at the top of a partition, slab thickness, existing lintels | a few small openings, before any design |
| Construction date | the likely system (table below) | permit file |

Typical systems by era in Swiss houses. These are general patterns, not facts about a given house; always verify on site.

| Era | Floors | Walls |
|---|---|---|
| before about 1920 | timber joists (solivage), vaults in cellars | thick stone rubble; sometimes timber-framed partitions |
| about 1920–1950 | timber joists, early RC or ribbed slabs (hourdis) | brick or stone |
| about 1950–1980 | cast-in-place RC slabs, often 14–18 cm, continuous over walls | clay brick or concrete block; RC in basements |
| after about 1980 | RC slabs | clay brick, calcium silicate or RC walls; seismic rules much stricter since SIA 261 (2003) |

### Step 2: Is the wall load-bearing?

Weigh the evidence; no single clue is proof.

| Clue | Points to load-bearing | Points to partition |
|---|---|---|
| Position | exterior wall; central wall parallel to the long façades (refend); walls around the stair or the chimney | short walls between rooms; cupboard or WC walls |
| Continuity | same wall above and below, down to the basement and foundations | nothing under it: it stands on the slab |
| Finished thickness | about 17 cm or more, or concrete | about 10 cm or less (6–8 cm plaster blocks or bricks). 12–15 cm can be either |
| Slab | engineer's drawings show top reinforcement over it; joists end on it | slab spans past it; joists run parallel to it |
| Top of the wall | built tight under the slab; its doors have lintels | soft joint or gap under the slab; doors without lintels |
| Roof | a ridge purlin, a post or a strut stands on it | (none) |

The thickness thresholds are rules of thumb of this skill, not norms. A "non-load-bearing" wall may still carry load if the slab above has crept onto it since the 1960s; remove it in stages and watch for cracks. It may also still brace the house.

### Step 3: Load takedown (descente de charges)

Work from the top down. Turn each surface load into a line load on the wall (kN/m) or a point load (kN).

**Permanent loads**: unit weights from SIA 261:2020 annex A tab. 28, checked on the text.

| Material | kN/m³ | Material (masonry without render) | kN/m³ |
|---|---|---|---|
| Reinforced concrete | 25 | Clay brick, perforated | 13 |
| Plain concrete | 24 | Clay brick, solid | 18 |
| Steel | 78.5 | Calcium silicate, perforated / solid | 18 / 20 |
| Softwood, glulam | 5 | Concrete block, perforated / solid | 18 / 22 |
| Hardwood | 7.5 | Aerated concrete, normal / high grade | 6 / 7 |
| Limestone rubble masonry | 24 | Cement mortar (used for screeds) | 22 |
| Granite | 27 | Interior render / exterior render | 14 / 18 |
| Ceramic tiles | 20 | Gypsum plaster, plaster boards | 12 |
| Natural stone flooring | 30 | Glued parquet | 8 |

Roof coverings (tab. 29), in kN/m² of roof surface:

- clay tiles including battens: 0.47 (flemish) to 0.75 (plain tiles, double lap);
- concrete tiles: 0.48 to 0.55;
- fibre-cement slates: 0.23 to 0.30;
- 24 mm boarding with a membrane: 0.14.

**Live loads** (SIA 261:2020 tab. 8), q_k in kN/m²:

- homes (A1): 2.0; balconies (A2): 3.0; stairs (A3): 4.0;
- offices (B): 3.0;
- garages for vehicles under 3.5 t (F): 2.0, plus a 20 kN point load;
- roofs accessible only for maintenance (H): 0.4.

**Snow** (SIA 261:2020 §5.2 and fig. 2):

- On the ground: s_k = [1 + (h₀/350)²] × 0.4 kN/m², at least 0.9 kN/m².
- h₀ is the altitude plus a regional correction read on the map of annex D.
- On the roof: q = μ₁·C_e·C_t·s_k. μ₁ = 0.8 up to a 30° slope, falling linearly to 0 at 60°. It stays 0.8 at any slope if snow guards hold the snow.
- For Corseaux at about 450 m: annex D shows a −200 m band along the Lavaux and Riviera shore, but at the map's scale it is unclear whether Corseaux's slope falls inside it. With h₀ = 450 m, s_k = 1.06 kN/m²; with h₀ = 250 m, s_k = 0.90 kN/m². Use the altitude itself unless the engineer says otherwise; it is the safer choice.

**Partitions.** SIA 261 treats their weight as a permanent load taken from the plans (2.1.1, 2.3.1). When the layout is unknown, a uniform allowance like EN 1991-1-1 §6.3.1.2 is a common substitute (from memory, not checked against the text): 0.5, 0.8 or 1.2 kN/m² for partitions weighing up to 1, 2 or 3 kN per metre. That is Eurocode practice, not SIA.

**How a floor load reaches the wall** (calculator key `distribution`):

- `simple`: half of each span (joists, simple spans);
- `continuous`: the wall is the middle support of a two-span continuous slab (three-moment equation; ×1.25 for equal spans);
- `twoway`: two-way slab, half of each short span (the peak of the 45° trapezoid, conservative);
- `width`: a width you worked out yourself.

### Step 4: Combine the loads (SIA 260:2013)

- **Ultimate limit state** (type 2, structural resistance): E_d = 1.35·G + 1.5·Q₁ + Σ 1.5·ψ₀ᵢ·Qᵢ. Try each variable action in turn as the leading one (Q₁). Where the permanent load helps, as against uplift or overturning, its factor is 0.80; that is rare for a beam under a wall.
- **ψ factors** (tab. 2):
  - category A: ψ₀ = 0.7, ψ₁ = 0.5, ψ₂ = 0.3;
  - roofs H: 0, 0, 0;
  - snow: 1 − 60/h₀, 1 − 250/h₀, 1 − 1000/h₀ (h₀ in m, not below 0);
  - wind: 0.6, 0.5, 0.
- Roof maintenance load and snow are not combined.
- With several storeys of the same category and live load leading, SIA 261 8.3.3 allows the full value on two storeys and ψ₀ on the others. The calculator keeps the full value everywhere, which is conservative.

### Step 5: Choose the replacement

| Option | When | Watch |
|---|---|---|
| Steel beam under the slab (HEB, HEA, IPE), bearing on concrete pads in the remaining wall | most openings in a refend | the downstand (retombée) under the ceiling; bearing pockets; packing to the slab |
| Two beams side by side, one per wall face, bolted through (for example 2 IPE, or 2 UPN channels) | thick walls; the wall above stays in place | both beams must share the load: through-bolts, a common packing. A channel alone twists. UPN values are not in the calculator |
| Beam within the floor depth (flush) | no downstand allowed | means cutting into the slab: engineer only, often impossible in a 14–16 cm slab |
| Glulam beam | light loads: timber floors, lightly loaded partitions | deep; shear and compression across the grain at the bearings; creep |
| Keep piers or wall stubs (partial opening) | to shorten the span and keep bracing | each pier carries a beam end plus its own share of the wall load |
| Steel post on a new footing | no wall left to bear on | a post concentrates the load on a strip footing sized for a spread wall load: new local footing, base plate |
| Steel frame or new wall for bracing | the wall also braces the house | engineer, SIA 269/8 |

### Step 6: Size and check (run the calculator)

1. **Strength:** bending M_Ed ≤ M_Rd and shear V_Ed ≤ V_Rd.
2. **Deflection:** the three checks of SIA 260 tab. 3; span/500 under the rare combination when masonry or tiles sit on the beam.
3. **Lateral-torsional buckling:** the calculator assumes it is prevented when the slab or the masonry bears on the top flange and is packed tight. If not, set `"restrained": false`.
4. **Bearings:** stress on the masonry under each beam end, and the length of concrete pad needed.
5. **Piers and posts:** compression in each pier; buckling of each post.
6. **Footing:** area = N / q_Rd, with the soil value from the engineer or a geotechnical report.
7. **Props:** the line load to carry while the wall is cut.

### Step 7: Bracing and earthquake

Run the `bracing` command with the wall pieces of each storey and direction, before and after the work. It reports:

- the change in wall cross-section area and in relative stiffness, per direction;
- the shift of the stiffness centre against the mass centre.

It raises a flag for:

- a loss of more than 10 % in a direction;
- an eccentricity above 10 % of the building's width;
- slender piers (height/length above 2).

These thresholds are triage values of this skill, not SIA limits. Any flag means the engineer should check the change for earthquake (SIA 269/8). Corseaux is in zone Z2.

### Step 8: Temporary works and sequence

1. **Props:** set props (étais) on spreaders on both sides of the wall, under the slab above and close to the wall. Prop the floor below too, down to a stiff level such as the ground slab.
2. **Needles:** if a wall above stands directly on the wall to cut, pass needles (aiguilles, chevalements) through it and carry them on props.
3. **Bearing pads:** cut the bearing pockets, cast or set the pads, and let them harden.
4. **Beam:** set the beam or beams and pack the gap to the slab or wall above tight, with steel shims and non-shrink grout (mortier de calage sans retrait). Let the grout harden.
5. **Cut:** only then cut the wall under the beam. Remove the props progressively.

The calculator gives the load per prop for a chosen spacing. Compare it with the prop maker's table at the extension actually used (adjustable steel props are rated under EN 1065).

### Step 9: Permit and who signs

- **Permit.** In Vaud, the works exempt from a permit (RLATC art. 68a) are light renovation and upkeep "sans redistribution des volumes et des surfaces", as the City of Lausanne's permit brochure puts it. Opening bearing walls rearranges the rooms and touches the structure, so expect a permit. Ask the commune; see [Existing Building Modifications](existing-building-modifications.md) for the procedure.
- **Engineer.** The civil engineer designs the beam, bearings, props and sequence, and checks the slab, foundations and seismic safety. Get their written design before anything is cut.
- **Asbestos.** Buildings from before 1991 need an asbestos diagnostic before demolition (same skill).

## Output Format (one row per wall)

| Wall | Load-bearing? (evidence) | Bracing? | Loads g_k / q_k (kN/m) | Replacement | Bearings, posts, footing | Bracing change | Open questions |
|---|---|---|---|---|---|---|---|
| e.g. 3.0 m opening in the refend, ground floor | yes (refend, wall above, top reinforcement on drawings) | yes, direction x | 38 / 10 + roof post | HEB 220 S235, or IPE 300 inside the wall thickness | pads ≥ 41 cm or SHS post + footing | x: −30 % stiffness → engineer | masonry strength (probe); footing under the post |

## Part 3: The Calculator

`scripts/statics/wall_removal.py` needs Python 3.9 or later and only the standard library. Run `selftest` after any change. It checks:

- the section properties computed from the nominal dimensions, against steel catalogue values;
- the beam solver, against the closed-form cases of section 1.3;
- the snow formula, the ψ combinations, the critical moment of lateral-torsional buckling and the buckling factor χ.

| Command | What it does |
|---|---|
| `python3 scripts/statics/wall_removal.py case.json` | full analysis: load takedown, combinations, lightest passing beam, bearings, pier, post, footing, props, assumptions (`--json` for raw output) |
| `… beam --span 3.2 --g 38 --q 10 [--point X,G,Q] [--family IPE --max-width 150]` | quick beam sizing from line loads (x measured from the left bearing) |
| `… snow --altitude 450 [--h0-offset -200] --slope 30` | s_k, μ₁, roof snow, ψ for snow |
| `… bracing walls.json` | bracing triage, before and after |
| `… sections HEB` (or `IPE`, `HEA`, `SHS`, `SHS_HF`, `GL24h`, `C24`) | section table with class in S235 and S355 |

**Case file** (see `scripts/statics/examples/refend_opening.json`). All x positions are measured from the left jamb of the opening.

| Key | Content |
|---|---|
| `site` | `altitude_m`, `h0_offset_m` (annex D: −200 to +500), `Ce`, `Ct` |
| `opening` | `clear_span_m`, `bearing_m` (beam span = clear span + one bearing length) |
| `above[]` `slab` / `roof` | `layers` [{`material`, `thickness_m`} or {`kNm2`}], `g_kNm2`, `partitions_kNm2`, `use` (A1, A2, A3, B, C1–C3, D, F, H), `q_kNm2`, `spans_m`, `distribution`, `width_m`, `factor`; roofs also `slope_deg`, `snow`, `snow_guards` |
| `above[]` `wall` | `material`, `thickness_m`, `plaster_m`, `height_m` (or `g_kNm2` + `height_m`) |
| `above[]` `masonry_over_opening` | `material`, `thickness_m`, `height_m`, `arching` (`none`, `45`, `60`), `arching_ok` |
| `above[]` `line` / `point` / `area_point` | given line loads (`g_kNm`, `q_kNm`, `s_kNm`), point loads (`x_m`, `g_kN`, `q_kN`, `s_kN`), or a tributary area (`x_m`, `area_m2`, `layers`, `use`, `roof`, `slope_deg`) |
| any item | `x_from_m`, `x_to_m` to load only part of the beam |
| `beam` | `material` (`steel`, `GL24h`, `C24`), `family` (`HEB`, `HEA`, `IPE`, `any`), `grade`, `members` (side by side), `max_depth_mm`, `max_width_mm`, `width_mm`, `restrained`, `C1`, `deflection` (`brittle`, `ductile` or a number for span/x) |
| `supports` | one object for both ends, or `left` and `right`: `type` (`masonry`, `pier`, `post`), `wall_thickness_m`, `bearing_m`, `fxd_Nmm2`, `pier_length_m`, `height_m`, `family` (`SHS`, `SHS_HF`, `HEB`, …), `extra_N_Ed_kN`, `soil_qRd_kNm2` |
| `props` | `spacing_m`, `rows` |

Material names are the keys of `UNIT_WEIGHT` in the script, e.g. `reinforced_concrete`, `clay_brick_perforated`, `calcium_silicate_solid`, `concrete_block_perforated`, `stone_rubble_limestone`, `cement_screed`, `ceramic_tiles`, `parquet_glued`, `gypsum_plaster`, `interior_render`.

**Bracing file** (see `scripts/statics/examples/bracing_ground_floor.json`): `"kind": "bracing"`, `storey_height_m`, `plan_m` [x, y], optionally `mass_centre_m`, and `walls[]` with:

- `dir`: `x` or `y`;
- `pos_m`: the wall line's coordinate across its direction;
- `t_m`: the thickness;
- `before_m` and `after_m`: the lengths of the solid pieces between openings.

Keep case files for a real house next to its private notes, not in `scripts/statics/examples/`: the repository is public.

## Worked Example (generic, illustrative numbers)

`scripts/statics/examples/refend_opening.json` opens 3.0 m (span 3.2 m) in a 15 cm interior brick wall. The wall carries a 16 cm RC slab continuous over it (spans 4.2 m and 3.8 m), the wall of the storey above, and a roof post with 12 m² of roof on it. The calculator gives:

- **Load takedown:** g_k = 38.1 kN/m plus 14.1 kN from the roof post; q_k = 10.0 kN/m live load. The post also brings 10.2 kN of snow or 4.8 kN of roof maintenance load, never both. Continuity raised the slab's share by 25 %.
- **Beam:** HEB 220. Utilisation: deflection 0.76 (span/500, rare combination), bending 0.61, shear 0.34; HEB 200 fails on deflection. A beam that must fit the 15 cm wall thickness becomes an IPE 300, about 35 % deeper. An IPE 300 without lateral restraint still passes, at 0.97 (χ_LT = 0.82 with C1 = 1.13 for a uniform load).
- **Bearings:** R_Ed = 124 kN per end. On 15 × 20 cm of old brick (f_xd = 2.0 assumed), the stress is 4.1 N/mm², about twice too much. The fix is concrete pads covering at least 41 cm of wall, or a post: SHS 80×80×4 for 2.45 m, with a 0.62 m² footing if q_Rd = 200 kN/m².
- **Props:** 19 kN per prop (permanent load only) with two rows at 1 m spacing.

The lessons: deflection and bearings govern, not bending; continuity adds load; and the masonry under the beam ends needs as much attention as the beam itself.

## Applying It to Galatry 3

- **Where the facts are.** The planned structural work is in the private project files: `personal/real-estate/galatry-project/costs.py` (items `beam`, `ridge`, `pier`, `stairw`, `open`, `wdoor`, `north`, `bdoor`, `fdoor`). What is known about the structure is in `personal/real-estate/galatry-3-corseaux.md`. Both are gitignored. Write case files to a gitignored folder next to them (e.g. `personal/real-estate/galatry-project/statics/`), never into this public skill.
- **Item by item:**
  - for each opening, decide first whether the wall is load-bearing (Step 2), then run a case file;
  - for the ridge supports kept as piers, use `area_point` for the roof load and the `pier` check;
  - for the south façade band, probe it first: whether the band is a structural beam decides everything there.
- **Whole house.** Run `bracing` per storey with the wall list before and after: the project opens interior walls on both levels and adds glazing to the south façade. Corseaux is zone Z2.
- **Missing before any reliable number:**
  - the original engineer's drawings from the commune archives;
  - probes: wall materials and thicknesses, slab thicknesses on each level, the band;
  - where the roof structure bears;
  - the foundations.

## Common Pitfalls

- **Taking "not load-bearing" on trust**, or on wall thickness alone.
- **Using half-span widths for a continuous slab**: 25 % too low with two spans.
- **Sizing the beam for bending only**: under masonry, deflection usually governs.
- **Forgetting the bearings**: the beam is fine, but the wall end under it crushes.
- **Standing a post on an existing strip footing** without checking the point load.
- **No packing between beam and slab**: the slab has to sag onto the beam, and it cracks.
- **Cutting the wall too early**, before the beam is packed and the grout has hardened.
- **Forgetting the floor below the props**: it carries the props' loads.
- **Several "small" openings on the same storey**, especially combined with new large glazing: together they remove the storey's bracing (soft storey).
- **Removing at once a partition that the slab has crept onto** over sixty years.
- **Forgetting the roof**: purlin posts and struts often stand on interior walls.
- **Glass under a beam**: span/500 is not stiff enough for sliding doors.

## Limitations

- **Read:** SIA standards are sold by SIA. This skill relies on teaching copies of **SIA 260:2013** (tab. 1–3), **SIA 261:2020** (chapters 2, 5, 8, 16.2.1, annexes A, D, F) and **SIA 265:2021** (tab. 1, 5, 8, 9), read on 02.11.2026.
- **Not read:** SIA 262, 263, 266, 269 and 269/8. In particular:
  - the steel factor **γ_M1 = 1.05 is not checked** against the SIA 263 text;
  - section classification, flexural buckling curves and the lateral-torsional buckling method follow EN 1993-1-1;
  - masonry strengths come from manufacturers' design guides seen in search excerpts;
  - SIA 269/8 is described from secondary sources.
- **Assumptions of this skill:** f_xd = 2.0 N/mm² for unknown existing masonry; the wall-thickness thresholds; the bracing triage thresholds; arching rules taken from US masonry practice; the partition allowance from EN 1991-1-1.
- **What the calculator does not check:** the existing slab after the change of supports, punching, connections and base plates, fire resistance, vibrations, the foundations and soil, the earthquake verification, and the reduction of masonry piers for slenderness and eccentricity. It only handles simply supported beams.
- **Section data:** steel properties are computed from nominal dimensions (EN 10365, EN 10219/10210). They match catalogue values within 1.5 % on the sections tested. UPN channels are not included.

---

**Use in conjunction with**:
- [Existing Building Modifications](existing-building-modifications.md): whether the change is allowed (urbanism, permit) before sizing it
- [Swiss Architectural Plans](swiss-architectural-plans.md): drawing the transformation plans (grey, yellow, red) the permit needs
- [Renovation Permits & Costs in Vaud](../real-estate/renovation-permits-costs-vaud.md): CAMAC procedure and cost ranges

**Sources**:
- SIA 260:2013 *Bases pour l'élaboration des projets de structures porteuses*: tab. 1 (load factors), annex A tab. 2 (ψ), tab. 3 (deflections)
- SIA 261:2020 *Actions sur les structures porteuses*: 2.1–2.3 (self-weight, non-structural elements), 5.2–5.3 and fig. 2 (snow), tab. 8 (live loads), 16.2.1 (seismic zones, a_gd), annex A tab. 28–29 (unit weights, coverings), annex D (snow reference altitude), annex F (zone map)
- SIA 265:2021 *Construction en bois*: tab. 1 (γ_M/η_M), tab. 5 (creep), tab. 8 (C24), tab. 9 (GL24h)
- Seismic zone at Corseaux: federal layer "Erdbebenzonen SIA 261" (`ch.bafu.gefahren-gefaehrdungszonen`), WMS query on [map.geo.admin.ch](https://map.geo.admin.ch/?layers=ch.bafu.gefahren-gefaehrdungszonen), 02.11.2026: Corseaux Z2, Cully Z1b
- [OFEV/BAFU: Constructions existantes](https://www.bafu.admin.ch/fr/constructions-existantes) (27.07.2026): owners' duty to examine, SIA 269 §6.1.2, SIA 269/8 compliance factor
- [CMACN, *Masonry Chronicles*, winter 2008–09](https://cmacn.org/u/2021/05/Masonry_Chronicles_Winter_2008_09.pdf): arching (45° triangle, conditions), 60° spread of point loads
- [City of Lausanne, permit brochure](https://www.lausanne.ch/dam/jcr%3Ac7352426-4422-4327-9b7e-f7860f019b4c/Brochure-permis-de-construire.pdf): works exempt under RLATC art. 68a
- EN 1993-1-1 (classification tab. 5.2, buckling curves tab. 6.2, LTB 6.3.2.2); EN 1991-1-1 §6.3.1.2 (partition allowance, from memory); SIA 266 standard masonry values per manufacturers' design guides (AGZ, Xella), seen in search excerpts

**Framework version**: 1.0 (November 2026)
