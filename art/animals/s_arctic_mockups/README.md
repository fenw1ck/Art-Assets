# S Arctic mock-ups (23 Dec 2026)

Shape mock-ups of the S Arctic species that had no art ("not made") or only a 2D stand-in, made for the owner's
step 2 ("mock ups of the rest of S arctic"). Each folder has the review sheet (true size written on it) and a GLB.
Not rigged yet; nothing here is in the game.

| Species (ecology.json) | Folder | Made with |
|---|---|---|
| Weddell seal | weddell_seal | engine/animals/creature.py weddell_seal --views |
| Krill | krill | creature.py (built at 1 m, scaled back) |
| Zooplankton (copepod) | copepod | creature.py |
| springtail | springtail | creature.py |
| flightless midge | flightless_midge | creature.py |
| Longhorn beetle | longhorn_beetle | creature.py |
| Phytoplankton (diatom chain) | diatom | creature.py |
| Guanaco | guanaco | engine/animals/ungulate.py guanaco --views (alpaca skeleton, no topknot, white belly) |
| Huemul | huemul | ungulate.py huemul --views (moose skeleton, no hump or bell, forked antlers) |
| Magellanic woodpecker | ../birds/magellanic_woodpecker | engine/animals/bird.py (cling family) |

| Darwin's fox | darwins_fox | engine/animals/blockout.py darwins_fox (the dog block-out now reads "shape": ears, tail "brush"; "sled_dog": false drops the harness; views.py scales its cameras and shows "mock_coat") |

Fish, plants and the fungus have free assets.

## The owner's review (23 Dec 2026) and what changed

- Mock-ups are shown beside a reference photo, two at a time, with labels large enough to read:
  engine/animals/review_sheet.py (python3 engine/animals/review_sheet.py krill copepod --out engine/out/_review/1.png).
  The photos come from Wikimedia Commons and stay out of the repo (engine/out/_refs, ignored); each sheet names its photo.
- Krill: thin from above, so widened.
- Copepod ("a bird with thin wings, a short red beak, a long tail, fewer legs"): rebuilt with a long front body,
  a short tail, five pairs of swimming legs and antennae as long as the body.
- Diatoms: drum-shaped cells on a central thread, not short diamonds (creature.py "solids").
- Longhorn beetle: recoloured from its photo (green head and pronotum, bronze wing cases) and reshaped long and
  parallel-sided. Rigged with the midge (creature.py --rig: idle, and walk in the tripod gait); see each rig/ folder.
- Huemul: the front legs read short; the withers now stand a little above the rump (withers_rise). The owner
  deferred to the data on its height.
- Guanaco: neck shortened and more upright, smaller tail; rigged (idle, walk, graze) in guanaco/rig.

## Rigged and in the game (23 Dec 2026)

The owner approved every mock-up and asked for them all rigged and put in the game. Each folder's rig/ has the
rigged GLB and its animation check sheet:

- huemul: ungulate.py --rig (idle, walk, graze).
- darwins_fox: rig.py darwins_fox walk (the dog rig, now reading "mock_coat"; walk, trot, run, breathe and the
  dog's other actions). Pass a gait name to render only that gait's sheets; the GLB has every action.
- weddell_seal: creature.py --rig with "anim": "seal" (idle: lifts its head; walk: the galumph).
- krill, copepod: "anim": "swim" (legs beating; the tail flicks).
- springtail, longhorn_beetle, flightless_midge: the insect walk (tripod gait) and idle.
- magellanic_woodpecker (../birds/magellanic_woodpecker/rig): bird.py --rig, cling family (idle, hop, peck).
- diatom: no moving parts; the mock GLB is used as it is.
