#!/usr/bin/env python3
"""Inventory decoded Android drawable resources and build paginated previews."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError

if len(sys.argv) != 3:
    raise SystemExit("Usage: audit_codesync_icons.py <decoded-apk-dir> <output-dir>")

root = Path(sys.argv[1]).resolve()
res = root / "res"
out = Path(sys.argv[2]).resolve()
if not res.is_dir():
    raise SystemExit(f"Decoded APK resource directory not found: {res}")
out.mkdir(parents=True, exist_ok=True)

resource_files = []
for folder in sorted(res.glob("drawable*")):
    if folder.is_dir():
        resource_files.extend(p for p in folder.rglob("*") if p.is_file())
resource_files = sorted(set(resource_files))

text_files = []
for pattern in ("*.xml", "*.smali"):
    text_files.extend(root.rglob(pattern))

resource_names = sorted({p.stem for p in resource_files})
usage = Counter()
if resource_names:
    name_pattern = re.compile(
        r"(?<![A-Za-z0-9_])(?:" +
        "|".join(re.escape(name) for name in resource_names) +
        r")(?![A-Za-z0-9_])"
    )
    for path in text_files:
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        usage.update(set(name_pattern.findall(content)))

icon_hint = re.compile(
    r"(?:^|_)(?:ic|icon|menu|tab|action|settings|search|attach|camera|"
    r"contact|call|send|chat|user|profile|lock|key|code|dev)(?:_|$)",
    re.I,
)

items = []
for path in resource_files:
    name = path.stem
    suffix = path.suffix.lower()
    category = (
        "vector/xml" if suffix == ".xml"
        else "raster" if suffix in {".png", ".webp", ".jpg", ".jpeg"}
        else "other"
    )
    items.append({
        "name": name,
        "file": str(path.relative_to(root)),
        "type": category,
        "extension": suffix,
        "bytes": path.stat().st_size,
        "reference_files": usage.get(name, 0),
        "likely_icon": bool(icon_hint.search(name)),
    })

items.sort(key=lambda item: (not item["likely_icon"], item["name"], item["file"]))
(out / "codesync-icon-inventory.json").write_text(
    json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
)

by_type = Counter(item["type"] for item in items)
likely = [item for item in items if item["likely_icon"]]
lines = [
    "# CodeSync drawable inventory",
    "",
    f"Drawable resource files: {len(items)}",
    f"Likely icon-named resources: {len(likely)}",
    f"Raster resources: {by_type.get('raster', 0)}",
    f"Vector/XML resources: {by_type.get('vector/xml', 0)}",
    f"Other resources: {by_type.get('other', 0)}",
    "",
    "## Likely icon resources",
    "",
    "| Resource | Type | Size | Referencing files |",
    "|---|---:|---:|---:|",
]
for item in likely:
    lines.append(
        f"| \`{item['name']}\` (\`{item['file']}\`) | {item['type']} | "
        f"{item['bytes']} B | {item['reference_files']} |"
    )
if not likely:
    lines.append("| No name-based candidates found | — | — | — |")
lines.extend(["", "## Contact sheets", ""])
(out / "codesync-icon-inventory.md").write_text(
    "\n".join(lines) + "\n", encoding="utf-8"
)

# Split the contact sheet into bounded pages; never build a >65,500px JPEG.
raster = [
    p for p in resource_files
    if p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
]
cols = 6
per_page = 180
thumb_w, thumb_h, label_h = 112, 112, 38
page_count = (len(raster) + per_page - 1) // per_page
skipped = []

for page_index in range(page_count):
    page_files = raster[page_index * per_page:(page_index + 1) * per_page]
    rows = (len(page_files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb_w, rows * (thumb_h + label_h)), "#101827")
    draw = ImageDraw.Draw(sheet)

    for index, path in enumerate(page_files):
        x = (index % cols) * thumb_w
        y = (index // cols) * (thumb_h + label_h)
        try:
            with Image.open(path) as source:
                if source.width > 20000 or source.height > 20000:
                    raise ValueError(f"oversized image {source.width}x{source.height}")
                image = source.convert("RGBA")
                image.thumbnail((thumb_w - 16, thumb_h - 16), Image.Resampling.LANCZOS)
                tile = Image.new("RGBA", (thumb_w, thumb_h), (16, 24, 39, 255))
                tile.alpha_composite(
                    image,
                    ((thumb_w - image.width) // 2, (thumb_h - image.height) // 2),
                )
                sheet.paste(tile.convert("RGB"), (x, y))
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError) as exc:
            skipped.append({"file": str(path.relative_to(root)), "reason": str(exc)})
            draw.rectangle(
                (x + 8, y + 8, x + thumb_w - 8, y + thumb_h - 8),
                outline="#FF6B7A",
            )
            draw.text((x + 17, y + 48), "SKIPPED", fill="#FF8A96")

        label = path.stem
        if len(label) > 18:
            label = label[:17] + "…"
        draw.text((x + 4, y + thumb_h + 3), label, fill="#EAF2FF")

    filename = f"codesync-drawable-contact-sheet-{page_index + 1:03d}.jpg"
    sheet.save(out / filename, quality=86, optimize=True)
    lines.append(f"- \`{filename}\` ({len(page_files)} resources)")

lines.extend([
    "",
    f"Raster files in contact sheets: {len(raster) - len(skipped)}",
    f"Raster previews skipped: {len(skipped)}",
])
(out / "codesync-icon-inventory.md").write_text(
    "\n".join(lines) + "\n", encoding="utf-8"
)
(out / "codesync-contact-sheet-skipped.json").write_text(
    json.dumps(skipped, ensure_ascii=False, indent=2), encoding="utf-8"
)

print(f"ICON_AUDIT_FILES={len(items)}")
print(f"ICON_AUDIT_LIKELY={len(likely)}")
print(f"ICON_AUDIT_RASTER={len(raster)}")
print(f"ICON_AUDIT_CONTACT_SHEETS={page_count}")
print(f"ICON_AUDIT_SKIPPED_PREVIEWS={len(skipped)}")
