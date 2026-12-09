"""Footprint: how much ground an asset takes in a tile world (1 tile = 1 m), for placing,
collision and draw order (an isometric sprite is sorted by the tiles its foot covers).

  python3 tools/footprint.py            # adds/refreshes "footprint" on every garden infocard

Derived from the mature height and spread recorded in plants.js (LIST, inches). For the 3D
engine's subjects, engine/run.py measures the footprint from the grown model instead.

Fields:
  spread_m, height_m   mature size
  tiles                [w, d] whole tiles the base covers (at least 1 x 1)
  per_tile             how many fit in one tile when smaller than a tile (planting density)
  blocks_movement      the player cannot walk through it (woody or taller than knee height)
  hides_player         tall enough to hide a person behind it (> 1.2 m): fade or cut it away
                       when the player walks behind
  anchor               where the sprite stands: the centre of its base
"""
import json
import math
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WOODY = {"tree", "shrub", "potted_tree", "cane"}


def footprint(height_m, spread_m, silhouette=""):
    tiles = max(1, math.ceil(spread_m - 0.05))
    per = max(1, int(1.0 // max(spread_m, 0.1)) ** 2) if spread_m < 1 else 1
    return {"spread_m": round(spread_m, 2), "height_m": round(height_m, 2), "tiles": [tiles, tiles], "per_tile": per,
            "blocks_movement": silhouette in WOODY or height_m > 0.6, "hides_player": height_m > 1.2,
            "anchor": "base centre"}


def main():
    js = (REPO / "plants.js").read_text()
    lst = json.loads(re.search(r"const LIST=(\[.*?\]);", js, re.S).group(1))
    dims = {p["id"]: p for p in lst}
    path = REPO / "plant-art" / "garden-infocards.json"
    cards = json.loads(path.read_text())
    n = 0
    for c in cards:
        p = dims.get(c["id"])
        if not p:
            continue
        fp = footprint(p["mature_height_in"] * 0.0254, p["mature_spread_in"] * 0.0254, p.get("silhouette", ""))
        fp["source"] = "derived from plants.js mature_height_in / mature_spread_in"
        c["footprint"] = fp
        n += 1
    path.write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
    print(f"footprint on {n} of {len(cards)} garden infocards")


if __name__ == "__main__":
    main()
