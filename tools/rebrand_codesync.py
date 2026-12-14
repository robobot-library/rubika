import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1])
res = root / "res"
assets = root / "assets"

def replace_visible_xml(match):
    tag = match.group(0)
    protected = []
    def keep_name(attr):
        protected.append(attr.group(0))
        return f"__CODESYNC_NAME_{len(protected)-1}__"
    tag = re.sub(r'\\bname\\s*=\\s*([\"\\'])(.*?)\\1', keep_name, tag, flags=re.IGNORECASE)
    tag = re.sub(r"Rubika|Rubino", "CodeSync", tag, flags=re.IGNORECASE)
    for index, value in enumerate(protected):
        tag = tag.replace(f"__CODESYNC_NAME_{index}__", value)
    return tag

for path in res.rglob("*.xml"):
    try:
        data = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    parts = re.split(r"(<[^>]+>)", data)
    data = "".join(replace_visible_xml(re.match(r"<[^>]+>", part)) if part.startswith("<") and re.match(r"<[^>]+>", part) else re.sub(r"Rubika|Rubino", "CodeSync", part, flags=re.IGNORECASE) for part in parts)
    path.write_text(data, encoding="utf-8")

palette = {
    "windowBackgroundWhite": "#0B1020",
    "windowBackgroundGray": "#0B1020",
    "windowBackgroundChecked": "#111A2E",
    "actionBarDefault": "#111A2E",
    "actionBarDefaultTitle": "#EAF2FF",
    "actionBarDefaultIcon": "#00D9A6",
    "actionBarDefaultSubtitle": "#94A3B8",
    "chat_messagePanelBackground": "#111A2E",
    "chat_inBubble": "#1A263B",
    "chat_outBubble": "#123F3B",
    "chat_inBubbleSelected": "#263A55",
    "chat_outBubbleSelected": "#185B50",
    "chat_inText": "#EAF2FF",
    "chat_outText": "#EAF2FF",
    "chat_inTimeText": "#94A3B8",
    "chat_outTimeText": "#A7F3D0",
    "chat_wallpaper": "#0B1020",
    "dialogBackground": "#111A2E",
    "dialogTextBlack": "#EAF2FF",
    "dialogTextBlue": "#00D9A6",
    "windowBackgroundWhiteBlueText": "#00D9A6",
    "windowBackgroundWhiteBlueIcon": "#00D9A6",
    "divider": "#263449",
    "chat_messagePanelShadow": "#000000",
    "chat_linkSelectBackground": "#264C4A"
}

def signed_argb(value):
    value = value.lstrip("#")
    number = int(value, 16)
    if len(value) == 6:
        number |= 0xFF000000
    return number if number < 0x80000000 else number - 0x100000000

if assets.exists():
    for path in assets.glob("*.attheme"):
        if path.name not in {"night.attheme", "day.attheme"}:
            continue
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        output = []
        found = set()
        for line in lines:
            if "=" in line:
                key, value = line.split("=", 1)
                if key in palette:
                    output.append(f"{key}={signed_argb(palette[key])}")
                    found.add(key)
                    continue
            output.append(line)
        path.write_text("\n".join(output) + "\n", encoding="utf-8")

icon_root = res
for directory in icon_root.glob("mipmap-*"):
    if not directory.is_dir():
        continue
    for name in ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png"):
        target = directory / name
        if target.exists():
            with Image.open(target) as original:
                size = original.size
            image = Image.new("RGBA", (512, 512), (11, 16, 32, 255))
            draw = ImageDraw.Draw(image)
            for y in range(512):
                t = y / 511
                color = (11, int(16 + 28 * t), int(32 + 28 * t), 255)
                draw.line((0, y, 512, y), fill=color)
            draw.rounded_rectangle((38, 38, 474, 474), radius=112, outline=(0, 217, 166, 255), width=18)
            draw.line((188, 170, 118, 256, 188, 342), fill=(0, 217, 166, 255), width=28, joint="curve")
            draw.line((324, 170, 394, 256, 324, 342), fill=(0, 217, 166, 255), width=28, joint="curve")
            draw.rounded_rectangle((225, 238, 287, 274), radius=12, fill=(234, 242, 255, 255))
            image.resize(size, Image.Resampling.LANCZOS).save(target)

print("CodeSync resource transformation completed")
