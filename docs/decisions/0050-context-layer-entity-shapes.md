# 0050 — Entity types by shape as well as colour; a back trail; the 3D view redrawn (Context Layer v0.3.0)

Status: accepted    Date: 20261208T0151

## Context
The owner found the 3D view of ADR-0048 not good enough to show, asked for a better legend, a way
back when moving from entity to entity, and shapes for entity types, since colour alone carried
the type.

What is fundamentally true:
- Six hues are hard to tell apart for a colour-blind reader, in grey print, or when two hues are
  close; a shape survives all three. Size already means how connected an entity is, so shapes
  must have similar areas or size would read wrong.
- Reading the graph is following facts from one entity to the next. Without a way back the
  reader loses the entity they started from.
- In 3D, a hairball of same-looking marks with hover-only names says nothing at a glance. Depth
  needs a cue (a flat screen has none) and names need a fixed size, or far names vanish and near
  ones cover the view.

## Options
1. **Type encoding.** (a) Colour only. (b) Shape and colour, the same shape in 2D, 3D and the
   legend. (c) An icon inside each mark.
2. **Going back.** (a) Browser history (URL per selection). (b) A trail in the page, "← Back to
   <name>". (c) A breadcrumb of the whole path.
3. **3D drawing.** (a) The library's default spheres, tuned. (b) Our own solids, materials, name
   sprites, fog and lighting, changed in place on each repaint.

## Decision
1b: circle (company), square (debt), diamond (rating agency), triangle (bank, investor,
adviser), hexagon (person), pentagon (other), drawn in a 100-unit box with similar areas
(`shapes.ts`); in 2D as an SVG mask tinted by Sigma's image program, in 3D as the matching
solid. 1c was rejected: icons inside small marks are unreadable at the sizes most entities have.
2b, keeping the last 50; 2a would make the page's state part of its address, and 2c costs a row
the reader rarely needs. 3b: each entity is a lit solid; the ten best-connected are named at
rest and the selection's neighbours around a selection, names at one size on top of everything;
fog fades the far side; a selection is outlined; the view turns slowly until touched. Colours,
opacity and names change on the materials, so a hover rebuilds nothing.

The legend also gains counts with a description per kind on hover, "only" (one kind alone in its
group), "show all", and a key for the marks that are not kinds.

## Results
In Chrome on the simulated market: shapes read in both views and in the legend; R1 selected in
3D shows its rating facts and named neighbours with the rest dimmed; C62 then a fact, then Back
twice returns to C62 and R1; both themes. Two faults found while checking: names were invisible
(fog blended them into the background, and at the camera's distance they were about 7 px), and a
selected entity outside a hovered neighbourhood was drawn as a solid accent disc; both fixed. A review then found that the
library reset arrow colours after each date step, that "only" missed kinds not yet known by the
date shown, and that Back could reopen a closed selection; all three fixed and checked.

## Consequences
- A new entity type needs a shape as well as a colour (`shapes.ts`, `kinds.ts`).
- The 3D view depends on library internals for arrows (`__arrowObj`) and on its object cache;
  a library upgrade must be checked in the browser.
- Revisit 2b if readers ask for forward or for links to a selection.
