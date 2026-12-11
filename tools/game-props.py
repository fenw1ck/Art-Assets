#!/usr/bin/env python3
"""Export Euclid art (items.js, containers.js, kitchen.js, tools.js) as props for the Balance RPG game:
transparent 256 px PNGs, trimmed, saved as WebP in art/props/. Run from the repository folder:
  python3 tools/game-props.py [out-folder]"""
import base64, io, pathlib, sys
from playwright.sync_api import sync_playwright
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "art" / "props"
OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = b.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto((ROOT / "tools" / "game-props.html").as_uri())
    pg.wait_for_function("document.title==='ready'")
    for k in pg.evaluate("KEYS"):
        im = Image.open(io.BytesIO(base64.b64decode(pg.evaluate(f"render('{k}')").split(",")[1])))
        box = im.getbbox()
        if not box:
            print("empty", k); continue
        # keep the bottom-middle anchor: trim sides symmetrically around x=128, keep the bottom
        l = min(box[0], 256 - box[2]); im = im.crop((l, box[1], 256 - l, 256 - min(256 - box[3], 20)))
        im.save(OUT / f"{k}.webp", "WEBP", quality=88, method=6)
        print(k, im.size, (OUT / f"{k}.webp").stat().st_size, "bytes")
    print("errors", errs)
