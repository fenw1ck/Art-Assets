"""Game sprites from rendered passes (10 Dec 2026): the Balance RPG's 2D view needs each stage on a
transparent background, cropped and small. Re-styles the library target's saved render passes (no new
render): python3.11 engine/game_sprites.py carrot broccoli ...
Writes art/plants/<id>/game/<stage>.webp (at most 256 px tall) and index.json with each stage's
anchor (where the plant stands, in sprite pixels) and px_per_cm."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import style  # noqa: E402

MAX_H = 256


def run(sid):
    out = HERE / "out" / sid / "library"
    man = json.loads((out / "manifest.json").read_text())
    ax, ay = man["anchor"]
    ppc = man["px_per_cm"]
    folder = HERE.parent / "art" / "plants" / sid / "game"
    folder.mkdir(parents=True, exist_ok=True)
    index = {"subject": sid, "source": "engine/game_sprites.py from the library target's passes", "stages": {}}
    stages = json.loads((HERE / "subjects" / "plants" / f"{sid}.json").read_text())["exports"]["library"]["stages"]
    for st in stages:
        exr = out / "passes" / f"{st}.exr"
        if not exr.exists():
            continue
        img = style.render_style(style.read_passes(exr), "plate", "transparent", px_per_cm=ppc)
        im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
        box = im.getbbox()
        if not box:
            continue
        # keep the ground point inside the crop
        x0, y0, x1, y1 = min(box[0], int(ax) - 2), box[1], max(box[2], int(ax) + 2), max(box[3], int(ay) + 2)
        im = im.crop((x0, y0, x1, y1))
        k = min(1.0, MAX_H / im.height)
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        im.save(folder / f"{st}.webp", quality=88, method=6)
        index["stages"][st] = {"size": list(im.size), "anchor": [round((ax - x0) * k, 1), round((ay - y0) * k, 1)],
                               "px_per_cm": round(ppc * k, 4), "bytes": (folder / f"{st}.webp").stat().st_size}
    (folder / "index.json").write_text(json.dumps(index, indent=1))
    print(sid, {s: v["bytes"] for s, v in index["stages"].items()})


if __name__ == "__main__":
    for s in sys.argv[1:]:
        run(s)
