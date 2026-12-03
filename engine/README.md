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
