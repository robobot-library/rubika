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



# Export a focused set of actual application icons plus the resource-ID/use map.
# This lets the next design pass distinguish real UI assets from similarly
# named library/legacy drawables before changing any resource.
targeted_names = {
    "ic_setting", "ic_setting_outline", "ic_setting_fill", "ic_search_small",
    "ic_contact_outline", "ic_contact_fill", "ic_tab_chat",
    "menu_chats", "menu_contacts", "menu_calls", "menu_groups",
    "menu_settings", "menu_search", "menu_notifications", "menu_saved",
    "menu_help", "menu_bookmarks_14", "menu_privacy", "menu_invite",
    "attach_audio", "attach_contact", "attach_file", "attach_gallery",
    "attach_location", "attach_polls", "attach_send", "attach_video",
    "msg_send", "msg_search", "msg_contact", "msg_voicechat",
    "msg_input_attach2", "msg_addcontact", "msg_videocall",
    "msg_viewchats", "msg_usersearch", "msg_endcall", "msg_callback",
    "call", "chat_calls_incoming", "chat_calls_outgoing", "chat_calls_video",
    "add_contact_new", "other_chats", "chats_archive_show", "chats_clear",
    "chats_delete", "chats_leave", "chats_pin", "chats_replies",
    "chats_saved", "chats_unarchive", "chats_undo", "chats_unpin",
}
selected_root = out / "selected-drawables"
selected_root.mkdir(parents=True, exist_ok=True)
selected_items = [item for item in items if item["name"] in targeted_names]
for item in selected_items:
    source = root / item["file"]
    destination = selected_root / item["file"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(source.read_bytes())

# Parse generated R$drawable constants so binary references can be tied to
# stable resource IDs without changing any application click/listener code.
resource_ids = {}
r_drawable_files = []
for smali_dir in root.glob("smali*"):
    if smali_dir.is_dir():
        r_drawable_files.extend(smali_dir.rglob("R$drawable.smali"))
field_re = re.compile(
    r"\.field\s+public\s+static\s+final\s+([A-Za-z0-9_]+):I\s*=\s*(0x[0-9a-fA-F]+)"
)
for path in r_drawable_files:
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        match = field_re.search(line)
        if match and match.group(1) in targeted_names:
            resource_ids[match.group(1)] = match.group(2).lower()

references = {
    name: {"resource_id": resource_ids.get(name), "xml": [], "smali": []}
    for name in sorted(targeted_names)
}
# Compile one combined expression per file type; scanning each candidate name
# separately on every Smali line made the audit unnecessarily quadratic.
xml_names = sorted(targeted_names, key=len, reverse=True)
xml_ref_pattern = re.compile(
    r"@(?:[A-Za-z0-9_.]+:)?drawable/(" +
    "|".join(re.escape(name) for name in xml_names) +
    r")\b"
)
id_to_name = {value: name for name, value in resource_ids.items()}
id_ref_pattern = re.compile(
    r"(?<![A-Za-z0-9_])(" +
    "|".join(re.escape(resource_id) for resource_id in sorted(id_to_name, key=len, reverse=True)) +
    r")(?![A-Za-z0-9_])"
) if id_to_name else None
for path in text_files:
    is_smali = path.suffix == ".smali"
    if is_smali and path.name == "R$drawable.smali":
        continue
    try:
        file_lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        continue
    pattern = id_ref_pattern if is_smali else xml_ref_pattern
    if pattern is None:
        continue
    for line_number, line in enumerate(file_lines, 1):
        for match in pattern.finditer(line):
            name = id_to_name[match.group(1)] if is_smali else match.group(1)
            key = "smali" if is_smali else "xml"
            if len(references[name][key]) >= 12:
                continue
            references[name][key].append({
                "file": str(path.relative_to(root)),
                "line": line_number,
                "text": line.strip()[:240],
            })

(out / "codesync-targeted-icon-references.json").write_text(
    json.dumps(references, ensure_ascii=False, indent=2), encoding="utf-8"
)
for path in r_drawable_files:
    destination = out / "resource-id-map" / str(path.relative_to(root))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(path.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
for public_xml in (res / "values").glob("public.xml"):
    destination = out / "resource-id-map" / str(public_xml.relative_to(root))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(public_xml.read_bytes())

# High-contrast preview on two backgrounds to expose both dark and light assets.
selected_raster = [
    root / item["file"] for item in selected_items
    if item["type"] == "raster" and (root / item["file"]).suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
]
if selected_raster:
    cell_w, cell_h, label_h, columns = 180, 160, 42, 4
    rows = (len(selected_raster) + columns - 1) // columns
    preview = Image.new("RGB", (columns * cell_w, rows * (cell_h + label_h)), "#111827")
    preview_draw = ImageDraw.Draw(preview)
    for index, path in enumerate(selected_raster):
        x = (index % columns) * cell_w
        y = (index // columns) * (cell_h + label_h)
        try:
            with Image.open(path) as source:
                image = source.convert("RGBA")
                image.thumbnail((cell_w - 20, cell_h - 20), Image.Resampling.LANCZOS)
            half = Image.new("RGBA", (cell_w, cell_h), (255, 255, 255, 255))
            dark_half = Image.new("RGBA", (cell_w // 2, cell_h), (17, 24, 39, 255))
            half.alpha_composite(dark_half, (0, 0))
            half.alpha_composite(image, ((cell_w - image.width) // 2, (cell_h - image.height) // 2))
            preview.paste(half.convert("RGB"), (x, y))
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
            preview_draw.text((x + 8, y + 60), "unreadable", fill="#FF6B7A")
        preview_draw.text((x + 4, y + cell_h + 4), path.stem, fill="#EAF2FF")
        preview_draw.text((x + 4, y + cell_h + 20), str(path.relative_to(root))[-45:], fill="#94A3B8")
    preview.save(out / "codesync-targeted-icons-contrast.jpg", quality=90, optimize=True)

print(f"ICON_AUDIT_TARGETED_RESOURCES={len(selected_items)}")
print(f"ICON_AUDIT_TARGETED_NAMES={len({item['name'] for item in selected_items})}")
print(f"ICON_AUDIT_TARGETED_ID_MAPPED={sum(1 for value in resource_ids.values())}")

print(f"ICON_AUDIT_FILES={len(items)}")
print(f"ICON_AUDIT_LIKELY={len(likely)}")
print(f"ICON_AUDIT_RASTER={len(raster)}")
print(f"ICON_AUDIT_CONTACT_SHEETS={page_count}")
print(f"ICON_AUDIT_SKIPPED_PREVIEWS={len(skipped)}")
