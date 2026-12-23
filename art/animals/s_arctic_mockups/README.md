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

Not mocked yet: Darwin's fox. The dog block-out (blockout.py) does not yet read a size from the subject file, so a
fox made from it comes out husky-sized; it needs that change first. Fish, plants and the fungus have free assets.
