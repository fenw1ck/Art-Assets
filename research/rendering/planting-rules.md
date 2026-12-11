# Planting rules: where plants go (10 Dec 2026)

Owner's brief: plants must make orderly sense in planned human spaces and follow nature's rules on wild land. Used by the art engine's scenes, the wireframes and Balance-RPG's living layer (`game/scripts/nature.gd`, `chunk_data.gd` `plant_bed`).

## Planned spaces (gardens, beds, borders, kitchen gardens)

1. **Heights in tiers from the viewer.** Short plants at the front (the side people see it from: a path, a door), medium in the middle, tall at the back. A bed against a wall or fence puts the tall row against it; an island bed seen from all sides puts the tall plants in the middle.
2. **Break the rule a little.** A few tall, see-through plants (thin stems, airy flowers) may stand forward; the top line rises and falls along the bed instead of running flat.
3. **Groups in odd numbers.** Each kind in a group of 3, 5 or 7 (single plants only for big ones), as drifts (long groups that flow along the bed) or clumps (round groups).
4. **Repeat the groups** along the bed, so it reads as one planting rather than a collection.
5. **One colour scheme per bed.** Analogous (neighbours on the colour wheel: calm, blends from a distance), complementary (opposites, such as yellow and violet or orange and blue: lively; use sparingly, with calmer stretches between) or monochrome (one hue, light to dark). Greens and whites calm a scheme; cool colours at the back make a bed look deeper.
6. **No ruler-straight front edges** except in formal or working spaces. Working ground stays orderly on purpose: crops in straight rows, fields fenced, paths clear.
7. **Height no more than about two thirds of the bed's depth.**

## Wild land

1. **Water decides first.** Plants sort along the wetness gradient from open water to dry ground. Some are almost always in wetlands (obligate: cattail, bulrush, sedges, water lily, marsh marigold), some usually (willows, cottongrass), some either way, some almost never. So wetland plants show where water is, or was: a line of sedges and cattails marks a bank; willows mark a wet hollow; a band of mixed plants marks the transition, where wetland and meadow plants intermix.
2. **Plants grow in clumps, not evenly.** Many spread by runners and rhizomes as well as seed (fireweed, lupine, clover, sedges, cattail), making dense stands with edges; most seed falls near the parent, so even seeded plants cluster. Each species keeps to its own patches, which track the patches of ground that suit it.
3. **Edges are richest.** Where two patches or habitats meet (meadow and wood, bank and meadow) both sets of plants mix, and the edge holds more kinds than either side.
4. **Light and shelter.** Shade plants under trees, sun plants in the open; ground beside paths and homes is trodden and worked, so it is simpler (one short grass, few flowers).
5. **Grime is the exception:** one species, evenly spaced, the same everywhere (the living layer's monoculture).

## In Balance-RPG now

- Wetness from the distance to the sea, river or ford in each chunk (falling off over about six tiles), plus a little noise for damp hollows. Ground near water is darker and lusher.
- Wetland plants (cattail, sedge, marsh marigold, cottongrass) only where it is wet, in long broken bands along the water.
- Clonal plants (fireweed, lupine, clover) in dense stands inside their own drifting patches; yarrow, harebell, daisy and buttercup scattered singly where the ground suits.
- Planted beds (`ChunkData.plant_bed`): Quinn Tuple's front bed (analogous violets and blues) and Bud's kitchen-garden border (complementary yellow and violet), low, medium and tall rows from the path, odd groups repeated.

## Sources

- RHS, How to plan a border: rhs.org.uk/garden-design/how-to-plan-a-border
- University of Florida IFAS, Landscape Design: Arranging Plants in the Landscape (EP449): edis.ifas.ufl.edu/publication/EP449
- University of Arizona Extension, Perennial Border Design: extension.arizona.edu (PerennialBorderDesign.pdf)
- Burpee, Designing beds using layers in the garden; Proven Winners, How to design a flower bed; Walters Gardens, Garden design elements
- UGA Extension B1396, Landscape Basics: Color Theory; Fine Gardening, colour scheme rules
- USDA NRCS Alaska, Wetland Plants (indicator statuses); Vermont DEC, Hydrophytic vegetation; Indiana DEM, What are wetlands; US FWS, wetland indicator plants
- Studies of clonal plant patches and dispersal (PMC3906973; Leiden clonal clustering study; ecotone colonisation, WUR)
