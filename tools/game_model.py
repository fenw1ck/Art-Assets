"""Game model rules on every plant infocard (owner, 10 Dec 2026).

  python3 tools/game_model.py           # adds/refreshes "game_model" on every garden infocard

Every interactable plant is a living-layer object with a fixed storage and drawing budget, small next to
the whole game, so whole woods of mixed trees stay cheap (Acorn). The tier comes from the plant's form
and mature height (its footprint); the art engine reads the same tiers (engine/scene.py GAME_RULES).

Fields:
  tier            tree, shrub, climber, groundcover, herb or colony
  max_kb          the largest 3D model file allowed (.glb, textures included)
  max_tris        the whole model's triangle budget
  texture_px      the largest leaf-card texture side
  cards           leaf-cluster cards: strands (hanging or climbing), clusters (tufts of leaves), or none
  crown_tufts     tufts along the main branches so the crown's top and inside are leafy (same colours)
  crown_darkening how much darker the inside of the crown is (0 none to 1 strong), for depth
  single_leaves   individual leaves kept beside the cards (0: the cards carry the foliage)
  sprite_2d       the 2D view's sprite: the art engine's 'euclid' export, at sprite scale
  lod             fewer, larger cards farther away (engine-made), then a flat sprite
"""
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CARDS = REPO / "plant-art" / "garden-infocards.json"

TIERS = {
    "tree":        {"max_kb": 500, "max_tris": 6000, "texture_px": 512, "cards": "strands or clusters", "crown_tufts": True, "crown_darkening": 0.25, "single_leaves": 0},
    "shrub":       {"max_kb": 250, "max_tris": 3000, "texture_px": 256, "cards": "clusters", "crown_tufts": True, "crown_darkening": 0.2, "single_leaves": 0},
    "climber":     {"max_kb": 200, "max_tris": 2000, "texture_px": 256, "cards": "strands", "crown_tufts": False, "crown_darkening": 0.15, "single_leaves": 0},
    "groundcover": {"max_kb": 150, "max_tris": 1500, "texture_px": 256, "cards": "clusters", "crown_tufts": False, "crown_darkening": 0.15, "single_leaves": 0},
    "herb":        {"max_kb": 100, "max_tris": 1000, "texture_px": 256, "cards": "clusters", "crown_tufts": False, "crown_darkening": 0.1, "single_leaves": 200},
    "colony":      {"max_kb": 100, "max_tris": 1000, "texture_px": 256, "cards": "none (a few shells over the ground)", "crown_tufts": False, "crown_darkening": 0.0, "single_leaves": 400},
}


def tier(card):
    h = card.get("footprint", {}).get("height_m", 0.5)
    text = " ".join(str(card.get(k, "")) for k in ("growth_habit", "coverage_group", "stem_or_root")).lower()
    if "moss" in text or "lichen" in text:
        return "colony"
    if any(w in text for w in ("climb", "vine", "tendril", "twining", "scandent")):
        return "climber"
    if "tree" in text and h >= 2.5:
        return "tree"
    if any(w in text for w in ("shrub", "woody", "bush", "cane")) or h >= 1.2:
        return "shrub"
    if any(w in text for w in ("trailing", "prostrate", "creeping", "mat", "ground cover", "stolon")):
        return "groundcover"
    return "herb"


def main():
    cards = json.loads(CARDS.read_text())
    counts = {}
    for c in cards:
        t = tier(c)
        counts[t] = counts.get(t, 0) + 1
        c["game_model"] = {"tier": t, **TIERS[t], "sprite_2d": "art engine 'euclid' export", "lod": "fewer, larger cards farther away, then a sprite",
                           "source": "tools/game_model.py, from growth habit and mature height (rules of 10 Dec 2026)"}
    CARDS.write_text(json.dumps(cards, indent=2, ensure_ascii=False) + "\n")
    print("game_model on", len(cards), "cards:", counts)


if __name__ == "__main__":
    main()
