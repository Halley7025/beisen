"""Rebuild the browser image index with Python and Pillow after updating the bank."""
import base64
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
questions = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
entries = {}
for q in questions:
    files = q["stem_imgs"]
    # A photo can contain the options panel even when it omits the stem.
    files = [*files, *q.get("opt_imgs", []), *q.get("opt_split", [])]
    for name in files:
        entries.setdefault(name, set()).add(q["id"])

records = []
for name, ids in entries.items():
    with Image.open(ROOT / "img" / name) as image:
        gray = ImageOps.grayscale(image.convert("RGB"))
        gray.thumbnail((384, 384), Image.Resampling.BOX)
        lo, hi = gray.getextrema()
        if hi - lo < 12:
            continue
        mask = gray.point(lambda p: 255 if p < hi - (hi - lo) * .25 else 0)
        bounds = mask.getbbox()
        if not bounds:
            continue
        ink = mask.crop(bounds)
        thumb = ink.resize((24, 24), Image.Resampling.BOX)
        records.append([name, sorted(ids), ink.width / ink.height,
                        base64.b64encode(thumb.tobytes()).decode("ascii")])
(ROOT / "image-index.json").write_text(
    json.dumps(records, separators=(",", ":")), encoding="utf-8")
print(f"{len(records)} image signatures")
