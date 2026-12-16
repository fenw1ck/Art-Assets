# NOW: Art Assets

The quick read. Read this first; open the longer notes only for the part your work touches.

Updated: 15 Dec 2026 (sled dog block-out)

## Goal

All the art for fenw1ck's projects (the Euclid game, the Planting Guide and any future project) and the research behind it, in one place. The art library page draws every piece live; each project copies the files it needs at release.

## Rules

Done 15 Dec 2026: sled dogs, step one (Balance's dogsledding game). The Alaskan husky's measurements with sources (`engine/subjects/animals/alaskan_husky.json`: withers 0.58 to 0.66 m, 18 to 27 kg, Siberian standard proportions where the type has none, 10 coats, pink or black paw pads per dog), and a block-out built the owner's way in code (one side plus the centre line, metaball body, mirrored; `engine/animals/blockout.py`), 3,890 triangles (body and a lower jaw hinged at the corner of the smile, opening along the black line; tongue, mouth cavity, black lips on both jaws). Review: side, front, back, the sled camera and a team of 8 (`engine/animals/views.py`, images in `art/animals/alaskan_husky/blockout/`). Shape approved (owner, 15 Dec 2026). Coats: one model, 10 coats from a coat-region attribute and per-dog colours (a heart on the rear among them), pink or black pads spanning 90% of the sole, flat cartoon eyes (black lid border, brown or blue iris, pupil, glint; one of each possible) (`engine/animals/coats.py`, Godot shaders in `engine/animals/godot/`). Fur cards on the ruff, tail and pants (a start) and the X-back harness as a part that comes on and off, with the fur under its straps hidden while it is on (5,555 triangles; to trim). Fur option 1 chosen (painted strokes). Rigged; walk, trot and a rotary gallop with opposite leads and two flights a stride (`engine/animals/rig.py`, `art/animals/alaskan_husky/run/`).
Done 11 Dec 2026: Relationship maps › Quests: the one-line add (with | syntax) is gone. Each quest shows as an infocard (name; type, town, giver, season; needs and next as links; mechanic; reward; assigned through, why the player cares, description, complete when). Edit turns the same card into its form in place (Save, Cancel); Delete asks first. Below the map, "Add a quest" is the same card, empty; what you type stays put if the map redraws. Towns, givers and quest names are offered as you type.
- 10 Dec 2026: the quests map has the main mission to the end (owner): Closer Look → Fix the Road (Good Road to Cotyledon) → Capital Idea → Crystal Clarity (Carrie Drop, the Capital grocer) → Summer Passage → Retake the Research Station → Research Grime and Find the Source together → the finale, Reopen the Portals, which needs Portal Codes, Restore the Rings and A Power Source, and a test with an object before walking through. Every quest now has a way in (Research Grime was unreachable). The map's saved edits use a new key, so the new seed shows.
- 10 Dec 2026: section 14 has Bud's farm (Good Road's farms): the farm's shapes in Good Road's salvage (towns4.js budsFarmScene): patched farmhouse under seaweed thatch with real windows, a porch of driftwood posts, a faded-red gambrel barn patched with grey boards, tin and a tarp; driftwood fence with net floats, a root cellar under an upturned boat, hives, apple trees, the kitchen bed.
- 10 Dec 2026: the vegetables' harvest stage (owner: the collectable part is what to exaggerate): every crop has a harvest stage showing the item bulky and clear (carrot root 2x, broccoli head 1.45x, cauliflower curd of rounded floret lumps, romanesco's cones larger; brassicas cut with a stub, kohlrabi and celeriac trimmed, root crops with shortened tops). Game sprites from the saved passes (engine/game_sprites.py). Moss shells on a polar mesh: smooth outline, 47–73 KB. tools/trees-json.js exports the technique trees for the game.
- 10 Dec 2026: art engine `vegetable` habit: carrot, parsnip, kohlrabi, celeriac, cauliflower, broccoli, romanesco (taproot, swollen and head forms; stages seedling, young, mature, lifted, past), exaggerated-accurate with rounded tips; every check passes; game models 17–94 KB (budget 100). Sheet: art/plants/vegetables-sheet.png. Haircap moss rebuilt as shells for the game: 56–84 KB (was up to 220).
- All art lives here. Projects copy it; a change is made here and copied back, never made in a project's copy. After changing `engine.js` or an art file the Euclid game uses, copy it there and change its build stamp.
- Research comes first: look the subject up (`python3 tools/research.py lookup <name>`) and only research what is missing or listed as a gap. Add what you learn to `research/`.
- Styles by category: architecture "the sublime", objects "Tree of Life, carved and inlaid", plants "naturalist's plate", mythical creatures the shadow (house) style. Read `research/rendering/crafted-style.md` or `house-style.md` before drawing. Old art moves over when it is next worked on.
- Creatures: bodies from `ENGINE.skeleton`, painted by `ART_CORE.house`. Leave the finished drawing alone; parallax layers (`o.par`) are allowed (8 Dec 2026).
- Scenes follow the 60-30-10 colour rule: about 60% dominant, 30% secondary, 10% accent, the accent kept for what matters (README, style guide).
- `engine.js` is behaviour only: no drawing, numbers as named fields.
- Decline is realistic: no cartoon rot or flies.
- Every new piece gets a research entry (its branch), a card with `add(...)` in `index.html`, and tags from the fixed list in README.md. Check changes with `python3 tools/contact-sheet.py` (`--compare` for pixel changes).

## Next up (at most five)

When one is done, record it in README.md (or `art-process-plan.md`) and bring the next one up here.

1. Move `plants.js` onto `core.js`'s shared helpers, checked pixel for pixel with `contact-sheet.py --compare`.
2. Move `garden.js` onto `core.js` the same way.
3. The owner picks the next art (candidates in `art-process-plan.md` section 6: plant decline and abandoned greenhouses, corridor floors, moving other game art over, a new subject).

Done 10 Dec 2026 (afternoon): game-model rules and budgets per growth habit in the art engine (`GAME_RULES`: tree 500 KB / 6,000 triangles ... herb and colony 100 KB; leaf-cluster cards, crown tufts, a darker inside, thinning by whole branchlets); willow and moss re-exported (willow under 470 KB a stage); every garden infocard carries its `game_model` tier (`tools/game_model.py`); wireframes section 13 lists each family's game model; skill trees: every ability on 2 to 4 techniques, and a ladder of point unlocks for every technique and ability.

Done 10 Dec 2026 (later): RPG wireframes section 18, using plants (forage, harvest, cut, plant, archive as phone screens, `wireframes-rpg/plants-use.js`); Relationship maps → Skill trees (`relationship-maps-skills.js`: 24 professions, 14 techniques, 13 abilities from Balance-RPG docs/skills.md, with proposals dashed and checks); the art engine's glTF export keeps leaves in bulk as simple diamonds (up to 70,000) and decimates only the wood (`engine/scene.py` export_glb), so the willow model has about 40,000 leaves instead of a few hundred shreds, plus leaf-cluster cards (hanging strands on every branchlet, tufts along the limbs to fill the inside and top) shaded darker inside the crown; willow models re-exported.

Done 10 Dec 2026: RPG wireframes section 17, the owner's notes on every remaining town (`wireframes-rpg/towns4.js`): the Capital (concentric walls, castle, tall ornate houses, squares with stalls under the arcades and flats above, museum and university at cathedral scale without religious form, parks, the always-open board) seen from above and at street level; Coldspot redone like Al-Khazneh at Petra with a plan of the entry (1 in, 5 right, 2 forward, 3 left); Good Road as a run-down, well-insulated fishing village; Crystal as A-frames; Acorn's root doors on the tree; ten Research Station domes joined on the ground; the wagon's hanging step, taller walls and deeper roof; Bird's cliff (ladders up, one down to the water, outside paths, puffins, bonsai pines). All town cards in section 14 now show the owner's choices.

Done 9 Dec 2026 (later): RPG wireframes section 16, five towns third pass (owner's notes on the second pass): a reusable seaworthy ship (`ship()` in `wireframes-rpg/towns3.js`: keel, rudder, planked hull, copper bottom, two masts, rigging) and Tidal as that ship lived in on stilts; Cotyledon's hanging gardens; Basket's farmhouses far apart (wraparound porches, arches between posts, rocking chairs, gable windows) and its false-front store street, prairie-dog holes removed; Ruby in a blown-out volcanic cone (ledges, lava-tube slides, stalactites, mine mouth at the floor, a hidden tube to the deep mines); Coldspot carved into the glacier (blast zone, dogleg entrances, light shafts). Section 14's cards show these as a third pass. Previews in `wireframes-rpg/previews/`.

Done 9 Dec 2026: RPG wireframes section 14 second pass (owner's review: placeholders, not final): doors on every building and the wagon, the Acorn spiral stair drawn as a helix of treads with stringer, railing and shadow; the first pass stays behind a toggle. Section 15 designs Pirate's Cove (harbour with a cave, huts, stilt boats, cave dwellings, sea-glass windows and fences, a crow's nest above the palms). Previews in `wireframes-rpg/previews/`.

Done 8 Dec 2026 (evening): a Wireframes tab (`wireframes.html`) with the Euclid game's interface as built that day, linked from the site's tabs.

Done 8 Dec 2026: creatures can be drawn as three parallax layers (`CREATURES.draw(..., {par})`: shadow, far-side limbs, near body); `par` 0 or missing is pixel for pixel the old drawing (checked on all 5 creatures × 4 states). The 60-30-10 colour rule for scenes is in the style guide.

Art engine pilot (2 Dec 2026): `engine/` builds subjects as 3D models in Blender, grows them with physics and renders them through a style layer; the nasturtium runs end to end with all checks passing (see `engine/README.md`). Export step added (4 Dec 2026): `run.py` writes finished images per target; the nasturtium's Euclid set (ground, transparent, 384 px box, 3 mature variants, dead stage) is in `art/plants/nasturtium/euclid/` with `index.json`. Euclid does not load these images yet.
New habits (4-5 Dec 2026): climbing (garden pea), colony (haircap moss), tree (weeping willow); images in `art/plants/<id>/{library,euclid}`. 9 Dec 2026: the engine also saves a glTF model per stage (`art/plants/<id>/gltf/`, joined, under 60,000 triangles, metres, y up) for Godot. Haircap moss rendered on GitHub (images and models; PR #37). Weeping willow: the first render failed the engine's checks (the seedling is small in a frame shared by all stages; leaves flat at sprite size), fixed in `willow-fix` (sharper light for big plants drawn small; only the full-grown stage must fill a shared frame) and re-rendering. Still to do: the scene, `engine/compose.py willow_garden` (not yet in the Render art workflow). Roadmap in `engine/README.md`: scene layer (willow + nasturtium + moss together), bark moss (*Hypnum*), fungi.

Done 2 Dec 2026: all 57 garden plants have full-schema infocards (`plant-art/garden-infocards.json`, dossiers 01 and 02), and the eight flower plates were redrawn from them (`tools/flower_plates.py`). Still open: the 10 trees are researched only to genus level; `plants.js` (the game's live drawings) has not yet been updated to the corrected morphology.

## Where the rest lives

- `README.md`: every file and what it draws, how the library is organised (branch and tags), the style guide, tools.
- `art-process-plan.md`: the art process, decisions, order of work.
- `research/README.md`: how the research library and its traits work.
