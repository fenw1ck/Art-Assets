# Art asset engine

Builds an accurate 3D model of a subject, grows and settles it with physics, lights it in
Blender, and only then draws it in a style. One model, any style. The architecture
whiteboard (10 components) is in the claude.ai project; this folder is the pilot.

```
python3.11 -m pip install bpy==5.0.1 OpenEXR numpy pillow
python3.11 engine/run.py nasturtium                     # all stages, plate + shadow styles
python3.11 engine/run.py nasturtium --stages mature --styles plate --res 1024 --samples 48
```

Output goes to `engine/out/<subject>/` (not committed): `<stage>-<style>.png`, 256 px
`cards/`, `passes/<stage>.exr` (the render passes), `graph/<stage>.json` (the grown plant),
`sheet.png` (every stage x style), `checks.txt` and `manifest.json` (seed, engine hash,
Blender version, render times, frame).

## The ten components and where they live

| # | Component | File |
|---|---|---|
| 1 | Subject schema: measured traits with units and sources | `subjects/plants/<id>.json` |
| 2 | Reference library: photos per stage and view, owner-approved | `references/<id>.json` |
| 3 | Structure generator: growth over days (nodes, phyllotaxis, branching, tip types) | `grow.py` |
| 4 | Physics: gravity sag vs stiffness, pot/soil/ground collision, tip gravitropism, leaf crowding, light-seeking blades | `grow.py` |
| 5 | Geometry: tapered stem tubes, peltate leaf sheets with cup and margin, petals, spur, buds, fruit | `scene.py` |
| 6 | Materials: per-vertex colour (age, senescence), vein texture, paler undersides | `scene.py` |
| 7 | Light and passes: sun + sky, Cycles, multilayer EXR (albedo, light, AO, normal, depth, part ids) | `scene.py` |
| 8 | Style layer: styles are rule sets on the passes (`plate`, `shadow`) | `style.py` |
| 9 | Validation: structure rules, then image rules | `validate.py` |
| 10 | Batch runner: caching, auto-framing, cards, sheet, manifest | `run.py` |

## Process for a new subject (so the first run comes out right)

1. **Schema.** Copy an existing schema. Fill every number from the infocard's measured
   ranges (`plant-art/garden-infocards.json`); mark estimates `[est]`.
2. **References.** List the photos needed per stage and view in `references/<id>.json`
   and get the owner's approval before rendering.
3. **Habit.** Pick the growth model's habit (trailing, upright branching, climbing,
   rosette...). Reuse a generator if the habit exists; write one only for a new habit.
4. **Skeleton first.** Run `grow.py` and plot the skeletons of every stage. Fix structure
   (direction, sag, spread, tips, flower height) here, where a run takes seconds.
5. **One part close up.** Render a single leaf and a single flower at large size and fix
   shape, veins and colour before the whole plant.
6. **Full run.** `run.py <id>`. Every check in `checks.txt` must pass.
7. **Review sheet.** Compare `sheet.png` with the approved references and the style rules.
   Only then show the owner.

Lessons from the nasturtium pilot, now built in: schema colours are sRGB (converted to
linear for shading); leaf meshes must face the camera with their upper side; fine detail
(veins) goes in textures, not vertex colours; one camera frame is fitted to the largest
stage; the past stage needs an explicit end-of-season decline.

## The reference (B0)

`engine/reference.json` records the approved art in `art/plants/` (every image, game model and
`index.json`, with triangle counts and whether the checks passed), made by `tools/art_reference.py record`.
Before merging any change to how the art is made, run `python3 tools/art_reference.py compare`: it fails
when an image differs in more than 0.5% of its pixels from the reference commit, a game model grows by more
than 5% in triangles, a file is missing, or a target's checks stop passing. Re-record only when the owner
approves new art.

## Export targets

A schema's `exports` lists where finished images go. `run.py <id>` renders every
target; `run.py <id> --target euclid` renders one. Each target sets the setting
(`pot` or open `ground`), stages, variants, styles, background and size. Finished images
go to the target's committed `folder` (for example `art/plants/<id>/euclid/`) with an
`index.json`. Working files (EXR passes, sheets, cards) stay in `engine/out/`, which git ignores.

| target | setting | stages | images | size |
|---|---|---|---|---|
| `library` | pot | seedling, young, mature, past | plate and shadow on paper, PNG | 900 px tall |
| `euclid` | ground | seedling, young, mature ×3, past, dead | plate on a transparent background, WebP @2x and @1x | game sprite scale |

**Euclid sizes come from the game code**: `game/halls.js` draws plants into a sprite box of
`PBIG = 384` px, and `PLANTS.drawFit` keeps a plant's width at most 1.3 × its height.
Mature plants have three variants (`seed % 3`), and `plantStage` also returns `dead`. The engine
sizes the mature plant to that box at 1x (768 at 2x). Every stage shares one canvas and one
scale, so a seedling is drawn small. `index.json` gives each scale's canvas size,
**anchor** (the pixel where the plant stands) and px per cm. To use an image in the game, draw it
with its anchor on the plant's spot, scaled by `s / 384` from the 1x size (or `s / 768` from the
2x size), where `s` is the box height the game already computes.

A new stage (such as `dead`) needs only a schema entry. `grow.py` handles `dead: true` by
browning leaves, dropping flowers, drying fruit and stiffening the stems less.

## Habits (growth types)

`schema.habit.type` picks the generator. `trailing` is built into `grow.py`; every other habit
lives in `habits/<type>.py` with three functions: `grow(P, day, seed, setting, dead)` → plant graph,
`build(P, plant, rng)` → Blender geometry, and `checks(P, plants)` → extra validation rules.
A new subject with an existing habit needs only a schema.

| habit | first subject | what it models |
|---|---|---|
| `trailing` | nasturtium | stems that grow over the rim or ground under gravity; peltate leaves on arching petioles |
| `climbing` | garden pea | a vine on a twine net: distichous compound leaves, giant stipules, tendrils that find a strand and coil around it (or coil freely), racemes → hanging pods; dries in place |
| `colony` | haircap moss | hundreds of separate leafy shoots from a protonema felt; a dome; male splash cups; one sporophyte per fertile female shoot (spear → capsule → inclined, calyptra falls); dry leaves fold to the stem |
| `vegetable` | carrot, parsnip, kohlrabi, celeriac, cauliflower, broccoli, romanesco | kitchen crops grown for one swollen part, in three forms: `taproot` (a rosette over a swollen root, shoulder at the soil, lenticel rings), `swollen` (kohlrabi's stem ball with leaf scars; celeriac's knobbly globe with rootlets), `head` (a thick stem to cauliflower's curd, broccoli's bud clusters or romanesco's cones of cones on Fibonacci spirals). Stages add `harvest` (the collectable part as the player gets it, drawn bulkier than measured by the schema's `organ.exaggerate`, 1.35–2.0: owner, 10 Dec 2026: the carrot's root and the broccoli's head are what to exaggerate most) and `past` (bolting: compound umbels or yellow racemes). `engine/game_sprites.py` re-styles the saved passes into transparent game sprites with anchors (no new render). Style: exaggerated, accurate, rounded tips (owner, 10 Dec 2026). Game models 50–100 KB |
| `tree` | weeping willow | a woody framework grown over years (trunk, limbs, secondaries, tertiaries that set their sag), annual branchlets that hang under gravity, ~100k leaves built in numpy; seasons (spring, summer, autumn colour and leaf fall, winter twigs and litter) |

Shared parts in `scene.py`: `blade()` (any flat organ from an outline function), `tube_geometry()`,
`MeshBatch` (many parts in one object), `mesh_fast()` (numpy → mesh for 10⁵–10⁶ parts),
`pinnate_vein_texture()`. Style rule added with the pea: petals are translucent, so they never
shade as dark as leaves and their inner lines are lighter.

## Roadmap

1. **Scene layer**: compose several subjects in one render by position (willow with nasturtiums
   around its base, haircap patches breaking up the roots and the nasturtium edge, bark moss on the
   trunk). Needs: other subjects' geometry as obstacles in growth physics; moss that grows over a
   surface (bark mesh), denser on the shaded side and in crevices; one shared light.
2. **Bark moss**: *Hypnum cupressiforme* (creeping plait-moss mats) on the willow trunk. Haircap
   (*Polytrichum*) is a ground moss and does not grow on bark.
3. **Fungi**: a new class (mushroom fruiting bodies and bracket fungi on wood).
4. Cosmos (upright branching), the 10 fruit trees on the tree habit, the rest of the garden list.
5. Euclid: load these images (anchor + `px_per_cm` from `index.json`); linked plants share one scale.

## Game models (glTF)

Each stage's first variant is also saved as `art/plants/<id>/gltf/<stage>.glb` (metres, y up) for Godot. Every model has a fixed budget by growth habit (`GAME_RULES` in `scene.py`; owner, 10 Dec 2026: interactable plants must be cheap enough for mixed woods): tree 500 KB and 6,000 triangles, shrub 250 KB, climber and trailing 200 KB, herb and colony 100 KB. The exporter reports any file over budget.

How the budget is met (the way games fake foliage):
- **Leaf-cluster cards**: one textured, cut-out card carries many leaves (`_card_texture` paints them). Weeping trees get crossed pairs of three-strand cards hanging along each branchlet and from the limbs; winter and dead stages get bare-twig cards.
- **Crown tufts** along the limbs from the base up, so the top and inside of the crown are leafy, in the same colours as the strands.
- **Darker inside**: card colours darken slightly toward the inside and bottom of the crown, a baked ambient occlusion.
- **Thinning to budget**: cards are dropped a whole branchlet at a time (so no strand hangs loose) and the kept ones widened; single leaves, hair-thin twigs and fallen-leaf litter are left out; the wood is decimated to its own budget.

Results (10 Dec 2026): willow 34 to 470 KB a stage (was up to 13 MB); pea 57 to 141 KB and nasturtium 57 to 100 KB (part-built plants: every part simplified on its own after merging its seams; image textures left out); haircap moss 47 to 73 KB (was 5.4 MB): its game model is a few textured shells over the colony's dome (four layers of shoot tips seen from above on a polar mesh, so the outline is smooth, darker toward the bottom, over an opaque floor) plus up to 40 sporophytes, instead of thousands of shoots (`_export_colony_shells`).
