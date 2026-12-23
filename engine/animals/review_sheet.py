"""Review sheets for mock-ups (owner, 23 Dec 2026): each species beside its reference photo, two species per
sheet, with labels large enough to read when the sheet is blown up. Reference photos are kept out of the repo
(engine/out/_refs, ignored by git); each sheet names where its photo came from.

    python3 engine/animals/review_sheet.py krill copepod --out engine/out/_review/01.png

Model views are found in engine/out/<id>/: a creature.py mock_sheet.png (side, top, front), an ungulate's or
a dog's views/ folder, or a bird's stand_close_side.png / stand_sheet.png.
"""
import argparse, json, os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
SUBJ = os.path.join(HERE, "..", "subjects", "animals")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ROW_H = 520


def trim(im, pad=16):
    """Crop away the flat background (the colour of the top-left corner)."""
    im = im.convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
    from PIL import ImageChops
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 14 else 0)
    b = diff.getbbox()
    if not b:
        return im
    return im.crop((max(0, b[0] - pad), max(0, b[1] - pad), min(im.width, b[2] + pad), min(im.height, b[3] + pad)))


def model_views(sid):
    d = os.path.join(OUT, sid)
    ms = os.path.join(d, "mock_sheet.png")
    if os.path.exists(ms):
        im = Image.open(ms)
        w = im.width // 3
        return [("side", im.crop((0, 40, w, im.height))), ("top", im.crop((w, 40, 2 * w, im.height))),
                ("front", im.crop((2 * w, 40, 3 * w, im.height)))]
    v = os.path.join(d, "views")
    if os.path.isdir(v):
        return [(n, Image.open(os.path.join(v, n + ".png"))) for n in ("side", "three_quarter", "front")
                if os.path.exists(os.path.join(v, n + ".png"))]
    for n in ("stand_close_side.png", "stand_sheet.png", "sheet.png"):
        if os.path.exists(os.path.join(d, n)):
            return [("model", Image.open(os.path.join(d, n)))]
    raise SystemExit("no views for " + sid)


def fit(im, h, maxw):
    s = min(h / im.height, maxw / im.width)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def row(sid, width):
    S = json.load(open(os.path.join(SUBJ, sid + ".json")))
    refs = json.load(open(os.path.join(OUT, "_refs", "sources.json")))
    big, small = ImageFont.truetype(BOLD, 34), ImageFont.truetype(FONT, 22)
    canvas = Image.new("RGB", (width, ROW_H + 120), "white")
    dr = ImageDraw.Draw(canvas)
    life = S.get("life_size")
    if life is None:
        b = S.get("body", {})
        wh = b.get("withers_height")
        if isinstance(wh, dict):
            size = "withers %.2f m" % wh["base"]
        elif isinstance(b.get("length"), (int, float)):
            size = "%.2f m long" % b["length"]
        else:
            size = "size not set"
    else:
        size = ("%.1f mm long" % (life * 1000)) if life < 0.1 else ("%.2f m long" % life)
    dr.text((20, 14), "%s  (%s)" % (S["name"], size), fill=(15, 15, 15), font=big)
    x = 20
    ref = os.path.join(OUT, "_refs", sid + ".jpg")
    if os.path.exists(ref):
        im = fit(Image.open(ref), ROW_H - 34, width * 0.36)
        dr.text((x, 66), "REFERENCE PHOTO", fill=(40, 40, 160), font=small)
        canvas.paste(im, (x, 100))
        dr.text((x, 100 + im.height + 8), "Reference: " + refs.get(sid, "Wikimedia Commons"), fill=(70, 70, 70), font=small)
        x += im.width + 24
    views = [(n, trim(im)) for n, im in model_views(sid)]
    # one scale for all views of a species, so side, top and front compare
    room = width - x - 20 - 16 * (len(views) - 1)
    s = min(min((ROW_H - 34) / im.height for _, im in views), room / sum(im.width for _, im in views))
    for name, im in views:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        dr.text((int(x), 66), "MODEL: " + name, fill=(200, 40, 40), font=small)
        canvas.paste(im, (int(x), 100 + (ROW_H - 34 - im.height) // 2))
        x += max(im.width, 170) + 16
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [row(s, 1800) for s in a.ids]
    sheet = Image.new("RGB", (1800, sum(r.height for r in rows) + 10 * len(rows)), (230, 230, 230))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height + 10
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sheet.save(a.out)
    print(a.out)


if __name__ == "__main__":
    main()
