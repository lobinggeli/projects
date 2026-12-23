# Open BIM Workflow — IFC Model as the Single Source for Permit Plans and Incoming Data

Use this framework when a project has an IFC model (built by script or in Bonsai) and needs three things:
- architect-grade 2D sheets (plans, sections, elevations, site plan; permit colours; dimensions; levels; rooms; title block; true-scale PDF and DXF);
- new data folded into the model: scanned old plans, a géomètre's survey, measured corrections, cadastral data, point clouds, each with its provenance;
- versions compared and checked.

It is the « how » behind [Swiss Architectural Plans](swiss-architectural-plans.md) (what to draw, SIA 400) and the [Vaud Building Permit File](vaud-permit-file.md) (what the file must contain). Everything here uses open-source tools, run headless on macOS arm64. It was tested in November 2026 with ifcopenshell 0.9.0.post1, IfcConvert 0.9.0post1, Blender 5.2.2 with Bonsai 0.9.0-post1, ezdxf 1.4.5, PyMuPDF and Chrome.

## Core Concept

```
sources/ (registry: scans, géomètre, relevé, MO, point clouds — each with CRS, date, author, accuracy, transform)
      │
      ▼
model build (script) ──► IFC4 per version (A existing … H options) + one merged PERMIT model (existing + demolish + new)
      │                    · deterministic GlobalIds · Status on every element · Pset_<Project>Source provenance
      ▼
IDS check (ifctester) ──► gate: no drawing until the model passes
      ▼
views (ifcopenshell SVG serializer: plans, sections, elevations, site) ──► post-process (styles, dims, levels, rooms)
      ▼
sheet composer (mm, SIA 400 title block) ──► PDF (Chrome, true scale) + DXF (ezdxf, LV95, SIA 2014 layers)
      ▼
ifcdiff between builds ──► revision index + delivery note
```

**The model is the single source of truth.** Corrections go into the model's sources, never into the drawings or the IFC by hand. The next build would overwrite them.

## When to Apply

- Producing or updating a plan set from an IFC model.
- Receiving any new data about the building (plans, survey, measurements, cadastre, scans).
- Before handing files to an architect, engineer or géomètre: checks, diff, delivery note.

## Step 1 — Make the Model Fit for Drawings

1. **Deterministic GlobalIds.** Create every element with `ifcopenshell.guid.compress(uuid.uuid5(NAMESPACE, stable_key).hex)`. Use the same key for the same physical element in every version and build, e.g. `wall:rez_sup:axis_12-15`.
   - Random GUIDs make every rebuild look like a new building: `ifcdiff` finds 0 common elements.
   - They also break links to annotations, schedules and the architect's own work.
2. **A Status on every element**, in `Pset_WallCommon.Status` (and the matching Pset for other classes): EXISTING / DEMOLISH / NEW (also TEMPORARY, OTHER). Elements without a status fall out of the permit colours.
3. **A merged permit model**, alongside the per-version files: the project version plus the existing elements it removes, with Status=DEMOLISH. A plain project model has no demolished walls, so a grey/yellow/red plan needs both. Either build it directly, or add A's DEMOLISH elements to B with `model.add(...)`, `spatial.assign_container` and their Pset.
4. **Rooms**: `IfcSpace` with Name (number), LongName (use) and `Qto_SpaceBaseQuantities.NetFloorArea`.
   - Spaces are usually *aggregated* to the storey, not contained: use `ifcopenshell.util.element.get_aggregate`.
   - Areas come from the model. A checked SIA 416 calculation is a separate step.
5. **Georeference**: `IfcMapConversion` to EPSG:2056 (LV95) with the LN02 OrthogonalHeight of ±0.00, plus the rotation of the X axis. Every export uses it.
6. Exclude from plan cuts what clutters them: ceilings under roof slopes, terrain triangulation, tree crowns, IfcOpeningElement, IfcGeographicElement.

## Step 2 — Gate the Model with IDS

- Write an IDS file (Information Delivery Specification) with the requirements, e.g.:
  - every IfcWall has `Pset_WallCommon.Status` in the allowed values;
  - every IfcSpace has LongName and NetFloorArea;
  - every element has the provenance Pset.
- Check it: `ifctester` (pip), with an HTML report. Fix the build, not the IFC.
- A first run on the Galatry models found 4 walls (A) and 8 walls (B) without a Status (bands, parapets, low walls). These are exactly the elements that would print in the wrong colour.

## Step 3 — Produce the Views

**Recommended: the ifcopenshell in-process SVG serializer.** It gives full control and runs in about 5 s per storey.
- Use `ifcopenshell.geom.serializers.svg(buffer, settings)` with:
  - `section-height-from-storeys=True`, `section-height=1.0` (the plan cut, 1.0 m above each storey);
  - `svg-project` (hidden-line projection), `svg-xmlns`;
  - `scale=0.01` (1:100), `bounds=420x297` (A3 in mm), `door-arcs`.
- Feed it an iterator restricted to **one storey** (`include=[...]`). Elements carry `ifc:guid`, so post-processing can style them by Status.
- `ifcopenshell.draw` (module CLI) crashes in its default mode in 0.9.0.post1 (`'SwigPyObject' object has no attribute 'is_a'`). It works with `--no-cells`, but draws all storeys on one page and double-escapes « m² ». Use it only for quick looks.
- **IfcConvert** (official binary from the IfcOpenShell GitHub releases; there is no pip package) handles sections and elevations:
  ```
  IfcConvert -y -q --bounds 420x297 --scale 1:100 --section-height-from-storeys --section-height 1.0 \
    --print-space-names --print-space-areas --door-arcs --svg-xmlns --svg-project \
    --exclude=entities IfcOpeningElement IfcGeographicElement -- model.ifc plans.svg
  IfcConvert ... --auto-section --auto-elevation --svg-project ...   # Elevation N/S/E/W + Section N-S/E-W (~30 s)
  ```
  `--plan` means Plan/Axis representations, not floor plans. `--section-ref`, `--elevation-ref-guid` and `--draw-storey-heights` exist.

**Bonsai (Blender) headless** works, but it is fragile. Use it for interactive annotation and review, not as the batch engine.
- A drawing is an `IfcAnnotation` (ObjectType DRAWING) with `EPset_Drawing` (scale, stylesheet, Metadata, Include/Exclude); a sheet is an `IfcDocumentInformation`.
- Sequence that works: `bim.load_project` → set `target_view` and `location_hint` → `bim.add_drawing` → `bim.activate_drawing` → annotations via `bonsai.core.drawing.add_annotation(..., enable_editing=False)` + `bim.update_representation` → `bim.create_drawing` → `bim.add_sheet` → `bim.toggle_target_view(toggle_all=True, option='EXPAND')` → `bim.add_drawing_to_sheet` → `bim.create_sheets`.
- Permit colours: set `EPset_Drawing.Metadata = "Pset_WallCommon.Status"`, then add CSS rules on `.cut.PsetWallCommonStatus-NEW|EXISTING|DEMOLISH` in `drawings/assets/default.css`.
- Dimension splines become chains with computed values. Text tags take `{{Name}}` and `{{Qto_SpaceBaseQuantities.NetFloorArea}}`.
- Pitfalls:
  - `bpy.ops.bim.add_annotation` fails in background mode, and PLAN_LEVEL positions don't write back.
  - Default sheets use an English A1 title block.
  - Sheet PDF needs Inkscape. Bonsai's SVG→DXF writes polylines in paper mm, with no layers.
  - Bonsai 0.9.x changes often. Never call `bpy.ops.wm.read_factory_settings()`: it can delete extension wheels.

## Step 4 — Post-Process to Architect Grade (no tool does it automatically)

1. **Styles inline** (fill + stroke per Status). This keeps Chrome and PyMuPDF renderings identical.
   - Permit colours: EXISTING grey `#a0a0a0`, DEMOLISH yellow `#ffe600`, NEW red `#e30613`.
   - Cut surfaces at 1:100 get one uniform fill (SIA 400).
2. **Dimension chains**, computed with shapely from the union of the cut wall polygons: outer chains per façade (openings, piers, overall), interior chains, opening widths above the line and heights below (SIA 400 B.5).
3. **Level symbols**:
   - « ±0.00 = 483.35 », from the storey Elevation plus `IfcMapConversion.OrthogonalHeight`;
   - finished (open triangle) vs rough (filled);
   - TN dashed and TF continuous in sections.
4. **Rooms**: use name and area, with no collisions. Place them at the polygon's pole of inaccessibility, not its centroid.
5. **North arrow** rotated by the MapConversion X axis. **Scale bar**. Legend. **SIA 400 title block**: client, project, file (« demande de permis de construire »), plan title, plan number, scale, revision index and date, author, ±0.00 altitude, « cotes en m ».
6. Section marks on plans that match the section sheets. Stairs with way-up arrows and riser × tread.
7. **Transformation sheets**: one existing plan with the demolitions in yellow, then the project plan with the new work in red (SIA 400 B.8.11), or a single combined comparison plan.

## Step 5 — Export

- **PDF at true scale** with Chrome headless: a wrapper HTML with `@page { size: 420mm 297mm; margin: 0 }` and `<img src="sheet.svg" style="width:420mm;height:297mm">`, then
  ```
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --user-data-dir=<tmp> --print-to-pdf=out.pdf file:///.../wrap.html
  ```
  Measured output: A3 420.2 × 297.0 mm, A1 841.0 × 594.1 mm, vector. Cross-check with PyMuPDF (`pymupdf.open("x.svg").convert_to_pdf()`): it gives the exact size but needs inline styles. cairosvg needs libcairo, which this Mac lacks.
- **DXF** with ezdxf (R2018):
  - model space in **metres** (`$INSUNITS=6`);
  - coordinates in **LV95**: E = E0 + s·(x cos θ − y sin θ), N = N0 + s·(x sin θ + y cos θ), with θ and s from IfcMapConversion;
  - one layer per element and status, in the SIA 2014 / ISO 13567 pattern, e.g. `A1C2____E_E`;
  - ACI colours 8/2/1 for E/R/N, hatches, text on its own layer.
  - Use the architect's layer template as soon as they give one. Run `ezdxf audit` before sending.
- **IFC** to the architect: IFC4, georeferenced, plus the delivery note (see [Swiss Architectural Plans](swiss-architectural-plans.md) Step 1).

## Step 6 — Integrate Incoming Data (Intake)

Keep a versioned **sources registry** (`sources/sources.json` or similar). Each entry records:
- id and file;
- type: scan / survey / relevé / MO / point cloud / photo;
- date and author;
- CRS (EPSG:2056 + 5728, or local);
- transform and residuals;
- accuracy in metres;
- what it changes in the model.

| Source | How it enters the IFC | Notes |
|---|---|---|
| **Scanned old plans** (permit plans, classeur) | `IfcAnnotation` ObjectType IMAGE: a quad mesh sized by a scale fit, styled with `IfcSurfaceStyleWithTextures` + `IfcImageTexture` (relative URL, RepeatS/RepeatT set) | Calibrate the scan: 2 points give a similarity (m/pixel + rotation); with 3 or more, use a least-squares affine/Helmert fit and store the residual. IFC4 has no IfcRasterImage; this is Bonsai's convention. Bonsai's own operator writes the texture without RepeatS/T, which is schema-invalid; set them |
| **Géomètre survey** (DXF, Interlis) | Points as `IfcAnnotation` SURVEY_POINT, after converting LV95/LN02 to local with the inverse MapConversion; the source file as `IfcDocumentReference` on IfcSite | Ask for **DXF + Interlis**, not DWG (DWG needs the ODA converter or LibreDWG). Parcel lines from the official survey replace traced ones |
| **Cadastral data (MO)** | Parcel and building outlines | Vaud data on geodienste.ch (models DM01AVCH24LV95D / MD01MOCH24MN95F, weekly). Downloads need authorisation; WMS is free. DXF-Geobau is not offered for VD. The géomètre's extract is the authoritative one |
| **Measured corrections** (relevé, tape, laser) | Change the build's source data, keyed by the stable element ID; record them in `Pset_<Project>Source` (Source, SourceDate, Method, Accuracy_m, MeasuredLength_m, ModelLength_m) | Never patch the IFC by hand |
| **Point clouds** (e57/las) | Keep the file external, referenced by `IfcDocumentReference` from IfcSite, with its registration in the Pset. An inline `IfcCartesianPointList3D` is fine for control points or extracts only | Millions of points don't belong in the IFC |
| **Photos** | `IfcDocumentReference` on the element or space | With date and direction |

After each intake: rebuild, run IDS, run `ifcdiff` against the previous build, then bump the revision index and write what changed.

## Step 7 — Versions, Diffs and Revisions

- `python -m ifcdiff old.ifc new.ifc -o diff.json -r "attributes geometry property container"`. Only meaningful with deterministic GlobalIds.
- Every sheet carries a revision index with its date and purpose. The delivery note lists the files, plan numbers, revisions and changes.
- Keep the generator scripts and the sources registry in version control. The IFC, PDF and DXF are outputs.

## Applying It to Galatry 3

- **Model:** `personal/real-estate/galatry-bim/`. `build_ifc.py` builds versions A (existing) to H (options) from the maquette (`galatry-project/artifact/src/projet.html`). See its README.
- **Prototype tested on 08.11.2026:**
  - One A3 permit plan per storey, as PDF and DXF in LV95, from a merged B + A-DEMOLISH model.
  - Rez sup: 33 existing, 4 demolished and 6 new cut walls. Rez inf: 40, 4 and 1.
  - Prototype scripts: `permit_sheet.py` (view + post-process + title block + DXF), `intake.py` (scan underlay, survey points, provenance Pset, point-cloud reference), `galatry.ids`.
  - They were written in a session scratchpad: copy them into `galatry-bim/` before relying on them.
- **To do in `build_ifc.py`** (shared with other sessions; check mtimes and ask before editing):
  1. deterministic GlobalIds;
  2. a Status on the 4/8 walls that miss one;
  3. a merged permit variant;
  4. a reader for the sources registry.
- **Data still to come:** scans of the owners' construction binder (1963–64 plans, later works), the géomètre's plan and TN profiles, measured corrections.
- Claude's sheets are working drawings for the architect (REG A/B), who signs the permit plans.

## Common Pitfalls

- Random GlobalIds: every diff is « everything changed ».
- Drawing a project model without its demolished elements: the yellow is missing.
- Elements without Status: wrong colours, silently.
- Cutting ceilings under roof slopes at 1.0 m: thick black bands on the plan.
- CSS-class SVGs printed with a renderer that ignores CSS: solid black sheets.
- Exporting DXF in paper millimetres, or in local coordinates without the LV95 transform.
- Editing the IFC in Bonsai and then rebuilding: the manual work is lost. Save Bonsai work under a new name.

## Limitations

- The automatic dimensioning in the prototype is minimal: one chain per side plus overall, no opening heights, no SN EN ISO 7518 symbols. Label collision handling is basic.
- Not tested: Interlis reading (ili2gpkg, GDAL ILI driver), Inkscape/rsvg, e57/las readers, anonymous geodienste downloads.
- SIA 2014 layer codes are placeholders until the architect's template is known. NetFloorArea is not a checked SIA 416 area.

---

**Use in conjunction with**:
- [Swiss Architectural Plans](swiss-architectural-plans.md): what to draw and the graphic rules
- [Vaud Building Permit File](vaud-permit-file.md): the permit file around the plans

**Sources**: tests run on 08.11.2026. Tools: [IfcOpenShell](https://ifcopenshell.org) / [IfcConvert releases](https://github.com/IfcOpenShell/IfcOpenShell/releases), [Bonsai](https://bonsaibim.org), [ifctester / IDS (buildingSMART)](https://www.buildingsmart.org/standards/bsi-standards/information-delivery-specification-ids/), [ezdxf](https://ezdxf.readthedocs.io), [geodienste.ch](https://www.geodienste.ch) (Vaud MO availability).

**Framework version**: 1.0 (November 2026)
