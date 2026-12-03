---
id: tomato
title: Tomato
kind: subject
parent: solanaceae
aliases: [Solanum lycopersicum, cherry tomato, tomato_cherry, tomato_indeterminate, tomato_determinate]
depth: outline
updated: 2026-11-24
gaps: [seedling true-leaf shape, decline photos]
used_by: [plants.js drawTomato]
traits:
  leaf: pinnate
  leaf_shape: ovate
  margin: serrate
  surface: puckered
  branching: axillary-shoots
  repeats: recursive-shoot
  inflorescence: truss
  flower_colour: "#f2c21c"
  fruit: berry
  fruit_per_group: 3-7 (cherry 7-16)
  fruit_ripening: ["#8dbb4a", "#f0a030", "#e0483b"]
  foliage_colour: "#3f7f3a"
---

# Tomato

## Distinguishing features

- **Stem:** green and slightly hairy.
- **Leaves:** compound, alternating up the stem. Each has pairs of ovate, toothed, puckered leaflets, small leaflets between the pairs, and one leaflet at the tip.
- **Trusses** (flower and fruit clusters) grow between the nodes, on alternating sides. Each holds 3–7 fruit, or 7–16 for cherry tomatoes. Earlier in the season they hold yellow flowers.
- **Suckers:** a sucker grows in the angle between each leaf and the stem and repeats the whole plant at a smaller size. This is the plant's self-repeating pattern.
- **Determinate vs indeterminate:** determinate plants stop in a truss and stay bushy. Indeterminate vines keep climbing and are staked.
- **Fruit:** green, then orange, then red, oldest (lowest) first. A five-pointed green calyx sits on top.

## Construction order

Stem path, then suckers (behind), then the stem stroke, then leaves at the nodes, then the curled tip, then trusses every third node.

## Log

- 2026-11-24: moved from PLANT_ART.md. The original sources were not recorded, so they are listed as a gap.

## Full-schema check (2 Dec 2026)

Checked against regional floras; the full record for each plant is in `garden-species-dossiers-01.md` and `plant-art/garden-infocards.json`.
- **tomato_cherry** (*Solanum lycopersicum var. cerasiforme*, Solanaceae, Solanales): Trusses are extra-axillary (on the internode), not between alternate nodes in leaf axils. Sources now recorded for the original tomato notes.
- **tomato_indeterminate** (*Solanum lycopersicum*, Solanaceae, Solanales): Trusses described as extra-axillary on the internode; sympodial three-leaf unit recorded.
- **tomato_determinate** (*Solanum lycopersicum (determinate, sp gene)*, Solanaceae, Solanales): Trusses are terminal on each shoot as well as lateral; the bush is the result of shoot termination, not of compact branching alone.
- Flora sources: http://www.efloras.org/florataxon.aspx?flora_id=1&taxon_id=220012653 ; http://www.efloras.org/florataxon.aspx?flora_id=100&taxon_id=242413629 ; http://www.efloras.org/florataxon.aspx?flora_id=2&taxon_id=200020545 ; http://www.efloras.org/florataxon.aspx?flora_id=5&taxon_id=200020545
