# World map toolset

Prototype for the Balance RPG world map (8 Dec 2026). The designer draws the big shapes; the tools add
what nature would. Run from the repo root:

- `python3 tools/worldmap/coast.py [px_per_unit] [max_wiggle] [roughness]`: coastline only (fractal coast, pack ice).
- `python3 tools/worldmap/world.py [px_per_unit]`: the whole world, written to `out/` (git-ignored):
  `physical.png` (relief, shelves and deep water, rivers, ice), `biomes.png` (with legend),
  `climate.png` (temperature, rainfall), and a table of each city's latitude, temperature, rainfall,
  elevation and biome.

## Designer inputs (`outline.py`, `world.py`)

Continent outlines, mountain ranges (`RANGES`: points, height, width), the mid-ocean ridge (`RIDGE`),
designer rivers (`RIVERS`) and city positions (`CITIES`). Everything else is generated.

- **Torn coasts share one curve** (`outline.py`): coasts that were once joined are built from the same
  fractal curve, one copy moved by the drift, so they still fit like torn paper (the western and eastern
  continents' facing coasts, with the bite Pirate's Cove left; the eastern continent's east coast and the
  untouched continent's west coast across the ocean). Free coasts get their own curves, so the three
  continents differ in shape.
- **Designer rivers** are carved into a valley that falls steadily to the sea, so the generated water
  follows them. Where they cross dry land they get a ribbon of floodplain farmland (Cotyledon's river,
  like the Nile), widening into a delta.

## How real worlds do it, and what the tools copy

1. **Continent edges follow plate edges.** Where a plate boundary runs along a coast (an active margin)
   there are mountains near the shore, a narrow shelf and often a deep trench offshore; where the coast is
   far from any boundary (a passive margin) the shelf is wide and shallow and the coast free to wander.
   The tools call a coast active when a designer mountain range runs near it.
2. **Shallow and deep water.** The continental shelf is the flooded edge of the continent, averaging
   about 65-80 km wide and ending at a shelf break near 120-140 m deep; then the steeper continental slope
   (about 3 degrees) drops to the abyssal plain at about 4,000-5,000 m. Shelves range from almost nothing to
   1,500 km (the Siberian shelf). Here: shelf width depends on the margin, the latitude (glaciated polar
   shelves are wide) and the size of the landmass (small ocean islands get narrow shelves).
3. **Mountains** are ridged noise along the designer's ranges, with foothills; plains rise gently inland.
4. **Climate.** Temperature falls with latitude and with height (6.5 C per km). Rain falls in belts: wet at
   the equator, dry near 30 degrees (where the desert belts are), wet in the westerlies near 50-60, dry at
   the poles. The prevailing winds (trade winds below 30 degrees, westerlies from 30 to 60, polar easterlies
   above) carry moisture from the sea and lose it climbing mountains, leaving a rain shadow behind them.
5. **Rivers** run downhill after depressions are filled (priority flood), gathering the rain into larger
   rivers; they carve valleys, and a small sea-level rise drowns the river mouths into estuaries and rias.
   So the coast is shaped by the land behind it, as on Earth after the ice ages.
6. **Biomes** come from temperature and rainfall on a Whittaker diagram, plus alpine (high) and wetland
   (low, flat, wet ground).

References: Red Blob Games' mapgen4 and polygon map generation (simulate evaporation, wind and rainfall to
place biomes and rivers on a designer's painted mountains and oceans); procedural tectonic-plate
generators (Cortial et al. 2019, Red Blob Games' planet generation); physical-geography texts on
continental margins and climate belts.

## Known limits (next steps)

- Rivers are computed on a coarse grid and can look straight on flat ground.
- Sea currents are not modelled (cold currents make coastal deserts; warm ones mild winters).
- Seasons: temperatures are yearly means; the hemispheres' opposite seasons are in the Balance docs.
- The map is a sheet, not a globe: east and west edges wrap for wind, not yet for land.

## The Grime and the routes (8 Dec 2026)

- `grime.py` (after `world.py`): the day the Grime reaches every land cell, spreading from Coldspot over land, faster in heat, stopped below -6 C, seasons opposite in each hemisphere with a 16-day lag. Its constants are fitted to the story: the summer passage on Year 2, Summer 13 (hit) and Good Road on Year 3, Winter 13 (the model gives Winter 8). Writes `out/grime.png` (day / 4 per cell; 255 never) and `out/grime-days.json`.
- `routes.py`: roads between towns along the cheapest ground (climbing and high ground cost extra), timed at the agreed scale (Capital to Good Road 20 minutes walking); ships and Bird's pilots by hand. The north road (Capital to Crystal) splits twice on the way: a road west to Acorn, then a road to Ruby (owner, 10 Dec 2026). Writes `out/routes.json` (copied to `wireframes-rpg/routes.json`, the map in `wireframes-rpg.html`, and the game's `assets/worldmap/routes.json`).
- `world.py` also writes the unlabelled web maps and `out/layers.npz`; the world map wireframe (`wireframes-rpg.html`, section 12) reads `wireframes-rpg/`.
