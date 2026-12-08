# 0048 — The Context Layer page gets a 3D view, as a second view loaded on request

Status: accepted    Date: 20261208T0130

## Context
The owner asked whether the graph could be shown in three dimensions. The page draws with
Sigma.js, which is two-dimensional only.

What is fundamentally true:
- A third dimension gives a force layout more room: clusters that overlap in a plane separate,
  and a graph growing over a year reads as a shape. That is what a viewer of the whole graph
  wants, and what a demonstration shows.
- Depth also hides marks behind marks, and a label drawn in 3D faces the camera at a size that
  changes with distance. Reading a fact (its sentence, its ends) is easier flat.
- three.js is large. A page every reader opens should not pay for a view few will use.

## Options
1. **Whether.** (a) No 3D. (b) 3D instead of 2D. (c) 3D as a second view, 2D the default.
2. **How.** (a) 3d-force-graph (three.js with a d3-force layout in three dimensions, hover labels,
   clicks, camera moves built in). (b) Raw three.js with our own layout and picking. (c) Sigma
   with a fake depth (size by z).
3. **Layout.** (a) Keep the 2D positions and add a z. (b) Let the 3D view run its own layout.

## Decision
1c, 2a, 3b. A `3D` button in the drawing's toolbar swaps in `GraphCanvas3D`, which reads the same
props as the 2D drawing: the date, the legend's filters, search hits and the selection carry over,
and `2D` goes back. The library is imported when the button is pressed, so the page loads as
before. 2b would repeat what the library does; 2c gives no rotation. 3a was rejected because
ForceAtlas2's flat layout gives every z the same value; a 3D layout is what separates clusters.

The 3D drawing keeps the 2D rules where they still apply: colours by kind, an ended fact faint, a
fact first known in the last ten days lit while the timeline plays (with moving dots on it), and
around a selection everything else dimmed. Dimmed marks are see-through rather than grey, since
grey spheres in front would hide the selection. Names show on hover only. Selecting an entity or a
fact flies the camera to it; a selection made in 2D is flown to once the 3D layout settles.

## Results
In Chrome on the simulated bond market (622 entities, top 300 drawn): the view draws and
rotates; hover names an entity; selecting R1, R2 or R3 flies to it with its rating facts lit; the
timeline plays with the newest facts lit; switching to 2D and back keeps the selection; both
themes. A first try flew to the selection and was then pulled back by the first fit when the
layout settled; fixed. A review found that hiding an entity type in the legend left its facts
drawn to empty space (the library filters entities and facts apart); a fact now shows only with
both its entities, as in 2D. Seven 2D/3D switches in a row left no console error; each switch
releases its WebGL context. Without WebGL (a headless browser) the view says so instead of drawing
nothing. The static build puts three.js in its own chunk, 416 KB compressed, fetched only on
request.

## Consequences
- Entities sit in different places in 2D and 3D; a reader switching views must find them again
  (the selection helps).
- Two drawings to keep in step: a new rule for what is lit or dimmed goes into both files.
- Revisit if readers use 3D more than 2D, or ask for fact labels in 3D (then sprite labels for
  the selection's facts).
