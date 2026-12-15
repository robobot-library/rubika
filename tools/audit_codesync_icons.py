#!/usr/bin/env python3
import json
import re
import sys
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1]).resolve()
res = root / "res"
out = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)

resource_files = []
for folder in res.glob("drawable*"):
    if folder.is_dir():
        for path in folder.iterdir():
            if path.is_file():
                resource_files.append(path)

text_files = []
for pattern in ("*.xml", "*.smali"):
    text_files.extend(root.rglob(pattern))

resource_names = sorted({p.stem for p in resource_files})
usage = Counter()
name_pattern = re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(re.escape(name) for name in resource_names) + r")(?![A-Za-z0-9_])") if resource_names else None
for path in text_files:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    if name_pattern is not None:
        usage.update(set(name_pattern.findall(text)))

items = []
for path in sorted(resource_files):
    name = path.stem
    suffix = path.suffix.lower()
    category = "vector/xml" if suffix == ".xml" else "raster" if suffix in {".png", ".webp", ".jpg", ".jpeg"} else "other"
    items.append({
        "name": name,
        "file": str(path.relative_to(root)),
        "type": category,
        "extension": suffix,
        "bytes": path.stat().st_size,
        "reference_files": usage.get(name, 0),
        "likely_icon": bool(re.search(r"(?:^|_)(?:ic|icon|menu|tab|action|settings|search|attach|camera|contact|call|send|chat|user|profile|lock|key|code|dev)(?:_|$)", name, re.I)),
    })

(out / "codesync-icon-inventory.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
lines = [
    "# CodeSync drawable inventory",
    "",
    f"Drawable resource files: {len(items)}",
    f"Likely icon-named resources: {sum(1 for x in items if x['likely_icon'])}",
    "",
    "| Resource | Type | Size | Referencing files |",
    "|---|---:|---:|---:|",
]
for item in items:
    if item["likely_icon"]:
        lines.append(f"| `{item['name']}` (`{item['file']}`) | {item['type']} | {item['bytes']} B | {item['reference_files']} |")
(out / "codesync-icon-inventory.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

# Contact sheet of raster resources, useful for visual identification before editing.
raster = [p for p in sorted(resource_files) if p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}]
thumb_w, thumb_h, label_h, cols = 112, 112, 38, 6
rows = (len(raster) + cols - 1) // cols
if raster:
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "#101827")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(raster):
        x = (i % cols) * thumb_w
        y = (i // cols) * (thumb_h + label_h)
        try:
            image = Image.open(path).convert("RGBA")
            image.thumbnail((thumb_w - 16, thumb_h - 16))
            tile = Image.new("RGBA", (thumb_w, thumb_h), (16, 24, 39, 255))
            tile.alpha_composite(image, ((thumb_w - image.width) // 2, (thumb_h - image.height) // 2))
            sheet.paste(tile.convert("RGB"), (x, y))
        except Exception:
            draw.rectangle((x + 8, y + 8, x + thumb_w - 8, y + thumb_h - 8), outline="#FF6B7A")
        label = path.stem
        if len(label) > 18:
            label = label[:17] + "…"
        draw.text((x + 4, y + thumb_h + 3), label, fill="#EAF2FF")
    sheet.save(out / "codesync-drawable-contact-sheet.jpg", quality=88)
print(f"ICON_AUDIT_FILES={len(items)}")
print(f"ICON_AUDIT_LIKELY={sum(1 for x in items if x['likely_icon'])}")
