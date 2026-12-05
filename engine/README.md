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
