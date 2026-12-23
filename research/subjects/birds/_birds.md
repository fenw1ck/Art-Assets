---
id: birds
title: Birds
kind: subject
parent: none
aliases: [bird, aves]
depth: outline
updated: 2026-12-23
gaps: [photos, juvenile and seasonal plumage per family]
used_by: []
---

# Birds

Seeded from the research for the process plan; no bird has been drawn yet.

## Parts (bird topography)

- **Bill:** upper mandible (maxilla) and lower mandible. The culmen is the ridge of the upper mandible and the gonys is the ridge under the lower mandible. The tomia are the cutting edges, and the nostrils (nares) sit near the base of the upper mandible.
- **Head:** forehead, crown, nape, lores (between eye and bill), eye-ring, ear-coverts (auriculars), malar (cheek stripe area), chin and throat. Markings: supercilium (eyebrow), eyestripe, moustachial stripe.
- **Body:** mantle and back, scapulars (over the shoulder), rump, breast, belly, flanks, vent (crissum; the cloaca opens here), undertail coverts.
- **Wing:**
  - flight feathers (remiges): primaries on the "hand", usually 9–10, numbered P1–P10 outward; secondaries on the forearm; tertials nearest the body;
  - coverts over their bases: greater, median, lesser, primary coverts;
  - the alula, a small feather group at the bend of the wing.
- **Tail:** tail feathers (rectrices) attach at the base and fan out from it, with the uppertail and undertail coverts over the base.
- **Legs and feet:** tarsus, toes (the hind toe is the hallux), claws.
- **Feather types:** contour feathers form the smooth outer covering (flight feathers are contour feathers); down feathers are soft and fluffy, with no locked vane.
- **Feather parts:** the calamus (hollow quill base), the rachis (shaft) and the vanes, made of barbs. Pennaceous barbs lock together into a vane; plumulaceous (downy) barbs don't.
- Feathers grow in tracts and overlap like roof tiles. At rest, the closed wing often hides the lesser coverts and alula under the body feathers and scapulars.

## Distinguishing features (what separates species)

Bill shape, length and colour; head shape; body proportions (smaller birds tend to have relatively bigger heads); wing shape and length, and how far the primaries project past the tertials; tail shape and length; leg length; colours and markings, described feather group by feather group; typical posture.

## Construction order (John Muir Laws)

1. A line for the posture (the angle of head and body).
2. An oval for the body, then a smaller one for the head, sized against the body.
3. Carve in the angles where the head and tail join the body.
4. The eye-to-bill line, then the bill.
5. Lightly outline the feather groups (wing coverts, tertials, primaries, tail) before any markings, then place the markings on those groups.

## States (likely)

perched, flying (wings spread, so the primaries, secondaries and coverts all show), possibly juvenile vs adult plumage, and seasonal plumage.

## Families by silhouette (23 Dec 2026)

Field guides open with a page of family silhouettes, because the shape tells you the family before any colour
does (owner, 23 Dec 2026: the inside covers of *All the Birds of North America*). The engine's bird maker
(`engine/animals/bird.py`) builds by family for the same reason: a standing gull, a hummingbird and a
woodpecker are different shapes, not one shape resized. Each family below gives posture, body, neck and head,
bill, wings, tail and legs, in words (no silhouettes copied).

| Family | Posture at rest | Body and head | Bill | Wings | Tail | Legs and feet | bird.py |
|---|---|---|---|---|---|---|---|
| Penguins | upright, standing on the whole foot | torpedo, head small and flush | short to medium, stout | flippers, held out a little | short, stiff, on the ground | very short, set far back, webbed | `penguin` (upright) |
| Albatrosses and petrels (tubenoses) | level, standing or riding the sea | long, deep chest, heavy head | long, hooked, tube nostrils | very long and narrow; stiff-winged gliding | short, rounded | short, webbed | `seabird` |
| Gulls, terns and skuas | level, alert | stocky (gulls, skuas) or slim (terns) | medium, hooked (skua) or straight | long, angled at the wrist in flight | square or forked (terns) | medium, webbed | `seabird` |
| Auks and puffins | upright to leaning | compact, big head, no neck | short, deep (puffin) or dagger | short, fast whirring | very short | short, far back, webbed | `penguin` (leaning) |
| Woodpeckers | clinging upright on a trunk | body against the bark, head out | straight chisel | broad, rounded; bounding flight | stiff, propped against the trunk | short, two toes forward and two back | `woodpecker` (clinging) |
| Perching birds (songbirds, crows) | perched, body tilted about 30 degrees | rounded, head big for small birds | short cone (seed eaters) to thin (insect eaters) | rounded to pointed | medium, often cocked | thin, three toes forward one back | `perching` (to come) |
| Hawks, eagles and falcons | upright on a perch | deep chest, broad head | short, strongly hooked | broad and fingered (eagles), pointed (falcons) | medium to long | strong, feathered thighs, talons | `raptor` (to come) |
| Owls | upright | big round head, facial disc | short, hooked, half hidden | broad, rounded, silent | short | feathered, talons | `owl` (to come) |
| Ducks, geese and swans | level on water, upright on land | boat-shaped; long neck (swans) | flat, broad | pointed, fast | short | short, set back, webbed | `waterfowl` (to come) |
| Herons and cranes | tall, neck in an S | slim | long dagger | broad, slow beats; neck tucked in flight (herons) | short | very long | `wader` (to come) |
| Sandpipers and plovers | level, often running | small, round | thin, long or short | pointed | short | medium to long, thin | `shorebird` (to come) |
| Grouse and ptarmigan | ground, level | plump, small head | short, curved | short, rounded; explosive take-off | rounded fan | feathered (ptarmigan) | `gamebird` (to come) |
| Hummingbirds | perched upright, or hovering | tiny, big head | very long, thin | blade-like, a blur in flight | short to forked | tiny | `hummingbird` (to come) |

## Log

- 2026-12-23: families by silhouette, and the engine builds by family (bird.py).

- 2026-11-24: outline from glossaries and drawing guides.

## Sources

- Wikipedia, List of terms used in bird topography: https://en.wikipedia.org/wiki/List_of_terms_used_in_bird_topography
- USFWS Feather Atlas glossary: https://www.fws.gov/lab/featheratlas/glossary.html
- Patuxent Bird Glossary (USGS): https://www.mbr-pwrc.usgs.gov/id/framlst/Glossary/glossary.html
- C. H. Blake, The Topography of a Bird, Bird-Banding 27 (1956): https://sora.unm.edu/sites/default/files/journals/jfo/v027n01/p0022-p0031.pdf
- BTO News, Field craft: bird topography (Summer 2024): https://ociweb.bto.org/sites/default/files/field_craft_bto_news_summer_2024.pdf
- Audubon, How to draw a bird (John Muir Laws): https://audubon.org/magazine/how-draw-bird
- California Native Plant Society, Drawing birds (Laws): https://northinlet.sc.edu/wp-content/uploads/2022/04/cnps_drawing-birds.pdf
