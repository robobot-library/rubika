import base64
import re
import sys
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(sys.argv[1]).resolve()
res = root / "res"
assets = root / "assets"
PACKAGE_OLD = "app.rbmain.a"
PACKAGE_NEW = "com.codesync.messenger"

manifest_path = root / "AndroidManifest.xml"
manifest_content = manifest_path.read_text(encoding="utf-8")
if f'package="{PACKAGE_OLD}"' not in manifest_content:
    raise RuntimeError("Original Android package identifier was not found")
manifest_content = manifest_content.replace(PACKAGE_OLD, PACKAGE_NEW)
manifest_path.write_text(manifest_content, encoding="utf-8")

BG = "#0B1020"
BG_DARK = "#070B16"
SURFACE = "#111A2E"
SURFACE_2 = "#162238"
PANEL = "#1A263B"
PANEL_SELECTED = "#263A55"
ACCENT = "#00D9A6"
ACCENT_DARK = "#00A982"
ACCENT_SOFT = "#123F3B"
ACCENT_SELECTED = "#185B50"
TEXT = "#EAF2FF"
TEXT_SOFT = "#B8C6D9"
MUTED = "#94A3B8"
BORDER = "#263449"
BLUE = "#60A5FA"

URL_PATTERN = re.compile(r"(?i)(?:https?://|mailto:|www\.)[^\s<>\"']+")
BRAND_PATTERNS = (
    (re.compile("روبیکا"), "کدسینک"),
    (re.compile("روبینو"), "کدسینک"),
    (re.compile(r"\bRubika\b", re.IGNORECASE), "CodeSync"),
    (re.compile(r"\bRubino\b", re.IGNORECASE), "CodeSync"),
)


def replace_brand_segment(value):
    for pattern, replacement in BRAND_PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def replace_brand_text(value):
    pieces = URL_PATTERN.split(value)
    urls = URL_PATTERN.findall(value)
    output = []
    for index, piece in enumerate(pieces):
        output.append(piece)
        if index < len(urls):
            output.append(urls[index])
    return "".join(replace_brand_segment(piece) if not URL_PATTERN.fullmatch(piece) else piece for piece in output)


def replace_xml_text(value):
    value = re.sub(r">([^<]+)<", lambda match: ">" + replace_brand_text(match.group(1)) + "<", value)
    visible_attributes = re.compile(
        r"(?P<prefix>\b(?:android:label|android:text|android:title|android:hint|android:contentDescription|android:summary|android:subtitle|text|title|hint|label|contentDescription|summary)\s*=\s*)(?P<quote>[\"'])(?P<value>.*?)(?P=quote)"
    )
    return visible_attributes.sub(
        lambda match: match.group("prefix") + match.group("quote") + replace_brand_text(match.group("value")) + match.group("quote"),
        value,
    )


def replace_smali_display_literals(value):
    line_pattern = re.compile(r'(?P<prefix>\bconst-string(?:/jumbo)?\s+[^,]+,\s*")(?P<literal>(?:\\.|[^"\\])*)(?P<suffix>")')

    def replace_line(line):
        match = line_pattern.search(line)
        if not match:
            return line
        literal = match.group("literal")
        updated = replace_brand_text(literal)
        return line[:match.start("literal")] + updated + line[match.end("literal"):]

    return "".join(replace_line(line) for line in value.splitlines(keepends=True))


for path in res.rglob("*.xml"):
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    updated = replace_xml_text(original)
    if updated != original:
        path.write_text(updated, encoding="utf-8")

for path in root.glob("smali*"):
    if not path.is_dir():
        continue
    for smali_file in path.rglob("*.smali"):
        try:
            original = smali_file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        original = original.replace(PACKAGE_OLD, PACKAGE_NEW)
        updated = replace_smali_display_literals(original)
        if updated != original:
            smali_file.write_text(updated, encoding="utf-8")

text_extensions = {".txt", ".html", ".htm", ".json", ".properties", ".cfg", ".ini", ".md", ".csv"}
for base in (assets, root / "unknown", res / "raw"):
    if not base.exists():
        continue
    for path in base.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in text_extensions:
            continue
        try:
            original = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        updated = replace_brand_text(original)
        if updated != original:
            path.write_text(updated, encoding="utf-8")

app_names = {
    "AppName",
    "AppNameBeta",
    "AppNameBetaPerLanguage",
    "AppNameFarsi",
    "AppNameInString",
    "AppNamePerLanguage",
    "launcherAppName",
}
for path in res.glob("values*/strings.xml"):
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    replacement = "کدسینک" if path.parent.name == "values-fa" else "CodeSync"
    for name in app_names:
        pattern = re.compile(r'(<string\b[^>]*\bname="' + re.escape(name) + r'"[^>]*>).*?(</string>)', re.DOTALL)
        original = pattern.sub(lambda match: match.group(1) + replacement + match.group(2), original)
    path.write_text(original, encoding="utf-8")

COLOR_MAP = {
    "colorPrimary": ACCENT,
    "colorPrimaryDark": BG_DARK,
    "colorAccent": ACCENT,
    "colorPrimaryLightBackground": SURFACE,
    "backgroundColor": BG,
    "backgroundColorGrey": SURFACE,
    "divider": BORDER,
    "ic_launcher_background": BG,
    "accent_material_dark": ACCENT,
    "accent_material_light": ACCENT,
    "primary_material_dark": ACCENT,
    "primary_material_light": ACCENT,
    "primary_dark_material_dark": BG_DARK,
    "primary_dark_material_light": BG_DARK,
    "background_material_dark": SURFACE,
    "background_material_light": SURFACE,
    "background_floating_material_dark": SURFACE_2,
    "background_floating_material_light": SURFACE_2,
    "design_dark_default_color_background": BG,
    "design_dark_default_color_surface": SURFACE,
    "design_dark_default_color_primary": ACCENT,
    "design_dark_default_color_primary_dark": BG_DARK,
    "design_dark_default_color_primary_variant": ACCENT_DARK,
    "design_dark_default_color_secondary": ACCENT,
    "design_dark_default_color_secondary_variant": ACCENT_DARK,
    "design_dark_default_color_on_background": TEXT,
    "design_dark_default_color_on_surface": TEXT,
    "design_dark_default_color_on_primary": BG_DARK,
    "design_dark_default_color_on_secondary": BG_DARK,
    "design_default_color_background": BG,
    "design_default_color_surface": SURFACE,
    "design_default_color_primary": ACCENT,
    "design_default_color_primary_dark": BG_DARK,
    "design_default_color_primary_variant": ACCENT_DARK,
    "design_default_color_secondary": ACCENT,
    "design_default_color_secondary_variant": ACCENT_DARK,
    "design_default_color_on_background": TEXT,
    "design_default_color_on_surface": TEXT,
    "design_default_color_on_primary": BG_DARK,
    "design_default_color_on_secondary": BG_DARK,
    "primary_text_default_material_dark": TEXT,
    "primary_text_default_material_light": TEXT,
    "secondary_text_default_material_dark": MUTED,
    "secondary_text_default_material_light": MUTED,
    "material_deep_teal_200": ACCENT,
    "material_deep_teal_500": ACCENT_DARK,
}


def m3_color(name):
    match = re.fullmatch(r"m3_sys_color_(dark|light)_(.+)", name)
    if not match:
        return None
    values = {
        "background": BG,
        "surface": SURFACE,
        "surface_variant": SURFACE_2,
        "on_background": TEXT,
        "on_surface": TEXT,
        "on_surface_variant": MUTED,
        "primary": ACCENT,
        "primary_container": ACCENT_DARK,
        "on_primary": BG_DARK,
        "on_primary_container": TEXT,
        "inverse_primary": ACCENT_DARK,
        "secondary": ACCENT,
        "secondary_container": ACCENT_SOFT,
        "on_secondary": BG_DARK,
        "on_secondary_container": TEXT,
        "tertiary": BLUE,
        "tertiary_container": "#1E3A5F",
        "on_tertiary": BG_DARK,
        "on_tertiary_container": TEXT,
        "outline": BORDER,
        "inverse_surface": TEXT,
        "inverse_on_surface": BG,
        "error": "#FF6B7A",
        "error_container": "#5A2430",
        "on_error": BG_DARK,
        "on_error_container": TEXT,
    }
    return values.get(match.group(2))


color_tag = re.compile(r'(<color\b[^>]*\bname="([^"]+)"[^>]*>)(.*?)(</color>)', re.DOTALL)
for path in res.glob("values*/*.xml"):
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue

    def color_replace(match):
        name = match.group(2)
        color = COLOR_MAP.get(name) or m3_color(name)
        if color is None:
            return match.group(0)
        return match.group(1) + color + match.group(4)

    updated = color_tag.sub(color_replace, original)
    if updated != original:
        path.write_text(updated, encoding="utf-8")


def set_style_item(block, name, value):
    pattern = re.compile(r'(<item\b[^>]*\bname="' + re.escape(name) + r'"[^>]*>).*?(</item>)', re.DOTALL)
    if pattern.search(block):
        return pattern.sub(lambda match: match.group(1) + value + match.group(2), block, count=1)
    return block.replace("</style>", f'        <item name="{name}">{value}</item>\n    </style>', 1)


styles_file = res / "values" / "styles.xml"
if styles_file.exists():
    styles = styles_file.read_text(encoding="utf-8")
    style_pattern = re.compile(r'(<style\b(?P<attrs>[^>]*\bname="(?P<name>[^"]+)"[^>]*)>)(?P<body>.*?)(</style>)', re.DOTALL)
    target_styles = {"AppTheme", "Theme.TMessages", "Theme.TMessages.Dark", "Theme.TMessages.Start"}

    def update_style(match):
        name = match.group("name")
        if name not in target_styles:
            return match.group(0)
        opening = match.group(1)
        if name in {"AppTheme", "Theme.TMessages", "Theme.TMessages.Start"}:
            opening = re.sub(r'parent="[^"]+"', 'parent="@android:style/Theme.Holo"', opening)
        body = match.group("body")
        body = set_style_item(body, "android:colorBackground", BG)
        body = set_style_item(body, "android:windowBackground", BG)
        body = set_style_item(body, "colorAccent", ACCENT)
        body = set_style_item(body, "colorPrimary", ACCENT)
        body = set_style_item(body, "colorPrimaryDark", BG_DARK)
        return opening + body + match.group(5)

    styles = style_pattern.sub(update_style, styles)
    styles_file.write_text(styles, encoding="utf-8")

THEME_EXACT = {
    "windowBackgroundWhiteBlackText": TEXT,
    "windowBackgroundWhiteGrayText2": MUTED,
    "windowBackgroundWhiteGrayText3": MUTED,
    "windowBackgroundWhiteGrayIcon": MUTED,
    "windowBackgroundWhiteHintText": MUTED,
    "dialogBackground": SURFACE,
    "dialogBackgroundGray": SURFACE_2,
    "dialogTextBlack": TEXT,
    "dialogTextGray": MUTED,
    "dialogTextBlue": ACCENT,
    "dialogTextBlue2": ACCENT,
    "dialogTextBlue4": ACCENT,
    "dialogIcon": ACCENT,
    "dialogButton": ACCENT,
    "dialogLineProgressBackground": BORDER,
    "dialogShadowLine": BG_DARK,
    "windowBackgroundWhiteBlueText": ACCENT,
    "windowBackgroundWhiteBlueIcon": ACCENT,
    "windowBackgroundWhiteBlueHeader": ACCENT,
    "windowBackgroundWhiteBlueButton": ACCENT,
    "windowBackgroundWhiteLinkText": ACCENT,
    "windowBackgroundWhiteGrayText": MUTED,
    "windowBackgroundWhiteGrayIcon": MUTED,
    "windowBackgroundWhiteGreenText2": ACCENT,
    "windowBackgroundCheckText": ACCENT,
    "actionBarDefault": SURFACE,
    "actionBarDefaultTitle": TEXT,
    "actionBarDefaultIcon": ACCENT,
    "actionBarDefaultSubmenuBackground": SURFACE,
    "actionBarDefaultSubmenuItem": TEXT,
    "actionBarDefaultSubmenuItemIcon": ACCENT,
    "actionBarDefaultSubmenuSeparator": BORDER,
    "actionBarDefaultSubmenuSelector": PANEL_SELECTED,
    "actionBarDefaultSubtitle": MUTED,
    "actionBarDefaultSearch": TEXT,
    "actionBarDefaultSearchPlaceholder": MUTED,
    "actionBarDefaultSelector": PANEL_SELECTED,
    "actionBarActionModeDefault": SURFACE_2,
    "actionBarActionModeDefaultTop": BG_DARK,
    "actionBarActionModeDefaultIcon": ACCENT,
    "actionBarDefaultArchived": SURFACE_2,
    "actionBarDefaultArchivedTitle": TEXT,
    "actionBarDefaultArchivedIcon": ACCENT,
    "actionBarTabActiveText": ACCENT,
    "actionBarTabUnactiveText": MUTED,
    "actionBarTabLine": ACCENT,
    "actionBarTabSelector": PANEL_SELECTED,
    "actionBarWhiteSelector": PANEL_SELECTED,
    "windowBackgroundWhite": BG,
    "windowBackgroundGray": BG,
    "windowBackgroundChecked": PANEL_SELECTED,
    "chat_messagePanelBackground": SURFACE,
    "chat_wallpaper": BG,
    "chat_inBubble": PANEL,
    "chat_inBubbleSelected": PANEL_SELECTED,
    "chat_outBubble": ACCENT_SOFT,
    "chat_outBubbleSelected": ACCENT_SELECTED,
    "chat_inText": TEXT,
    "chat_outText": TEXT,
    "chat_messageTextOut": TEXT,
    "chat_inTimeText": MUTED,
    "chat_outTimeText": "#A7F3D0",
    "chat_inSentClock": MUTED,
    "chat_outSentClock": "#A7F3D0",
    "chat_outSentCheck": "#A7F3D0",
    "chat_outSentCheckRead": ACCENT,
    "chat_inReplyLine": ACCENT,
    "chat_outReplyLine": "#6EE7C8",
    "chat_inReplyNameText": ACCENT,
    "chat_outReplyNameText": "#A7F3D0",
    "chat_messagePanelSend": ACCENT,
    "chat_messagePanelCursor": ACCENT,
    "chat_topPanelLine": BORDER,
    "chat_topPanelTitle": TEXT,
    "chat_topPanelMessage": MUTED,
    "chat_linkSelectBackground": "#5534D399",
    "chat_selectedBackground": "#5534D399",
    "chat_serviceBackground": SURFACE_2,
    "chat_serviceBackgroundSelected": PANEL_SELECTED,
    "chat_serviceText": TEXT_SOFT,
    "chat_serviceLink": ACCENT,
    "chat_serviceIcon": ACCENT,
    "chat_inFileBackground": SURFACE_2,
    "chat_outFileBackground": ACCENT_SOFT,
    "chat_inContactBackground": SURFACE_2,
    "chat_outContactBackground": ACCENT_SOFT,
    "chat_messageLinkIn": ACCENT,
    "chat_messageLinkOut": "#A7F3D0",
    "chat_mediaTimeText": TEXT,
    "chat_attachGalleryText": ACCENT,
    "chat_attachPollText": ACCENT,
    "chat_attachContactText": ACCENT,
    "chat_attachLocationText": ACCENT,
    "chat_attachAudioText": ACCENT,
    "chat_attachFileText": ACCENT,
    "chat_status": ACCENT,
    "chat_adminText": ACCENT,
    "chat_adminSelectedText": TEXT,
    "chat_recordedVoiceBackground": SURFACE_2,
    "chat_recordedVoiceDot": ACCENT,
    "chat_goDownButtonCounterBackground": ACCENT,
    "chat_outBubbleGradient": ACCENT_SOFT,
    "chat_messagePanelVoiceBackground": SURFACE_2,
    "chat_replyPanelName": ACCENT,
    "chat_replyPanelIcons": ACCENT,
    "chats_menuBackground": SURFACE,
    "chats_menuTopBackgroundCats": SURFACE,
    "chats_menuTopShadow": BG_DARK,
    "chats_nameMessage": TEXT,
    "chats_nameMessage_threeLines": TEXT,
    "chats_nameMessageArchived": TEXT_SOFT,
    "chats_nameMessageArchived_threeLines": TEXT_SOFT,
    "chats_draft": ACCENT,
    "chats_onlineCircle": ACCENT,
    "chats_unreadCounter": ACCENT,
    "chats_tabUnreadActiveBackground": ACCENT,
    "chats_tabUnreadUnactiveBackground": SURFACE_2,
    "chats_actionBackground": SURFACE_2,
    "chats_actionPressedBackground": PANEL_SELECTED,
    "chats_archiveBackground": SURFACE_2,
    "chats_archivePinBackground": ACCENT_SOFT,
    "chats_sentReadCheck": ACCENT,
    "chats_sentCheck": ACCENT,
    "chats_sentClock": MUTED,
    "chats_sentError": "#FF6B7A",
    "divider": BORDER,
    "dialogTextBlue": ACCENT,
    "dialogTextBlue2": ACCENT,
    "dialogTextBlue4": ACCENT,
    "dialogTextLink": ACCENT,
    "dialogButton": ACCENT,
    "dialogTextGray": MUTED,
    "dialogLineProgress": ACCENT,
    "dialogLineProgressBackground": BORDER,
    "dialogCheckboxSquareBackground": ACCENT,
    "dialogRoundCheckBox": ACCENT,
    "dialogRadioBackgroundChecked": ACCENT,
    "dialogFloatingButton": ACCENT,
    "profile_title": TEXT,
    "profile_tabText": TEXT_SOFT,
    "profile_tabSelectedText": ACCENT,
    "profile_tabSelectedLine": ACCENT,
    "profile_tabSelector": PANEL_SELECTED,
    "profile_status": MUTED,
    "profile_actionBackground": SURFACE_2,
    "profile_actionPressedBackground": PANEL_SELECTED,
    "profile_actionIcon": ACCENT,
    "profile_creatorIcon": ACCENT,
    "profile_verifiedCheck": ACCENT,
    "profile_verifiedBackground": ACCENT_SOFT,
    "avatar_backgroundBlue": ACCENT_DARK,
    "avatar_backgroundInProfileBlue": ACCENT_DARK,
    "avatar_backgroundActionBarBlue": SURFACE,
    "avatar_actionBarIconBlue": ACCENT,
    "avatar_actionBarSelectorBlue": PANEL_SELECTED,
    "switchTrackBlueChecked": ACCENT,
    "switchTrackChecked": ACCENT,
    "switch2TrackChecked": ACCENT,
    "radioBackgroundChecked": ACCENT,
    "progressCircle": ACCENT,
    "player_progress": ACCENT,
    "player_buttonActive": ACCENT,
    "player_time": MUTED,
    "fastScrollActive": ACCENT,
    "groupcreate_cursor": ACCENT,
    "key_graySectionText": MUTED,
    "graySection": SURFACE_2,
    "statisticChartActiveLine": ACCENT,
    "statisticChartLine_green": ACCENT,
    "statisticChartLine_lightgreen": "#6EE7C8",
    "statisticChartLine_lightblue": BLUE,
    "color_green": ACCENT,
    "color_lightgreen": "#6EE7C8",
    "color_lightblue": BLUE,
    "featuredStickers_addButton": ACCENT,
    "featuredStickers_addedIcon": ACCENT,
    "inappPlayerTitle": TEXT,
    "inappPlayerPlayPause": ACCENT,
    "inappPlayerClose": TEXT,
}


def theme_color(key):
    if key in THEME_EXACT:
        return THEME_EXACT[key]
    if key.startswith("windowBackgroundWhiteBlueText"):
        return ACCENT
    if key.startswith("chat_in"):
        if "Time" in key or "Duration" in key or "Views" in key:
            return MUTED
        if "Text" in key or "Name" in key or "Title" in key:
            return TEXT
        if "Selected" in key:
            return PANEL_SELECTED
        if any(part in key for part in ("Icon", "Progress", "Seekbar", "Loader", "Cursor", "ReplyLine", "SentClock")):
            return ACCENT
        if "Background" in key:
            return SURFACE_2
    if key.startswith("chat_out"):
        if "Time" in key or "Duration" in key or "Views" in key:
            return "#A7F3D0"
        if "Text" in key or "Name" in key or "Title" in key:
            return TEXT
        if "Selected" in key:
            return ACCENT_SELECTED
        if any(part in key for part in ("Icon", "Progress", "Seekbar", "Loader", "Cursor", "ReplyLine", "SentClock", "SentCheck")):
            return "#6EE7C8"
        if "Background" in key:
            return ACCENT_SOFT
    if key.startswith("actionBar"):
        if "Title" in key:
            return TEXT
        if "Subtitle" in key or "Unactive" in key or "SearchPlaceholder" in key:
            return MUTED
        if "Selector" in key:
            return PANEL_SELECTED
        if "Line" in key or "Icon" in key or "Search" in key:
            return ACCENT
        return SURFACE
    if key.startswith("chats_menu"):
        if "Shadow" in key:
            return BG_DARK
        if "Icon" in key or "Phone" in key:
            return ACCENT
        if "Name" in key:
            return TEXT
        return SURFACE
    if key.startswith("avatar_nameInMessage"):
        return ACCENT
    if key.startswith("statisticChartLine_"):
        return BLUE if "blue" in key else ACCENT
    if key.startswith("color_"):
        return ACCENT if "green" in key else BLUE
    return None


def to_signed_argb(value):
    number = int(value.lstrip("#"), 16)
    if len(value.lstrip("#")) == 6:
        number |= 0xFF000000
    return number if number < 0x80000000 else number - 0x100000000


for path in assets.glob("*.attheme") if assets.exists() else []:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        continue
    output = []
    changed = False
    for line in lines:
        if "=" in line:
            key, value = line.split("=", 1)
            color = theme_color(key)
            if color is not None:
                output.append(f"{key}={to_signed_argb(color)}")
                changed = True
                continue
        output.append(line)
    if changed:
        present = {line.split("=", 1)[0] for line in output if "=" in line}
        for key, color in THEME_EXACT.items():
            if key not in present:
                output.append(f"{key}={to_signed_argb(color)}")
        path.write_text("\n".join(output) + "\n", encoding="utf-8")


def make_icon(size, foreground=False):
    if foreground:
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    else:
        image = Image.new("RGBA", (size, size), (11, 16, 32, 255))
        pixels = image.load()
        for y in range(size):
            t = y / max(1, size - 1)
            color = (11, int(16 + 17 * t), int(32 + 22 * t), 255)
            for x in range(size):
                pixels[x, y] = color
    draw = ImageDraw.Draw(image)
    scale = size / 512

    def xy(values):
        return tuple(int(round(value * scale)) for value in values)

    if not foreground:
        draw.rounded_rectangle(xy((34, 34, 478, 478)), radius=int(112 * scale), outline=(0, 217, 166, 255), width=max(2, int(13 * scale)))
    draw.line([xy((210, 154)), xy((126, 256)), xy((210, 358))], fill=(0, 168, 126, 255), width=max(3, int(31 * scale)), joint="curve")
    draw.line([xy((302, 154)), xy((386, 256)), xy((302, 358))], fill=(0, 168, 126, 255), width=max(3, int(31 * scale)), joint="curve")
    draw.line([xy((270, 178)), xy((242, 334))], fill=(234, 242, 255, 255), width=max(3, int(18 * scale)))
    draw.rounded_rectangle(xy((222, 388, 290, 406)), radius=max(2, int(8 * scale)), fill=(0, 168, 126, 255))
    return image


CUSTOM_LAUNCHER_B64 = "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"
custom_launcher = Image.open(BytesIO(base64.b64decode(CUSTOM_LAUNCHER_B64))).convert("RGBA")
launcher_asset = res / "drawable-nodpi" / "codesync_launcher.png"
launcher_asset.parent.mkdir(parents=True, exist_ok=True)
custom_launcher.save(launcher_asset, format="PNG", optimize=True)

for launcher in res.rglob("ic_launcher*.png"):
    if launcher.name == "ic_launcher_background.png":
        continue
    try:
        with Image.open(launcher) as original:
            size = original.size
        custom_launcher.resize(size, Image.Resampling.LANCZOS).save(launcher, format="PNG", optimize=True)
    except OSError:
        continue


qr_logo_svg = res / "raw" / "qr_logo.svg"
if qr_logo_svg.is_file():
    qr_logo_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="150" height="150" viewBox="0 0 150 150">\n'
        '    <rect x="5" y="5" width="140" height="140" rx="34" fill="#0B1020" />\n'
        '    <path d="M62 42L30 75L62 108M88 42L120 75L88 108" fill="none" stroke="#00D9A6" stroke-width="11" stroke-linecap="round" stroke-linejoin="round" />\n'
        '    <path d="M86 39L65 111" fill="none" stroke="#EAF2FF" stroke-width="8" stroke-linecap="round" />\n'
        '</svg>\n',
        encoding="utf-8",
    )

vector = res / "drawable-anydpi-v21" / "ic_launcher_foreground.xml"
if vector.exists():
    vector.write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<bitmap xmlns:android="http://schemas.android.com/apk/res/android" android:src="@drawable/codesync_launcher" android:gravity="fill" />\n',
        encoding="utf-8",
    )


def load_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, max(1, size))
    return ImageFont.load_default()


def draw_code_mark(draw, x, y, size, color=(0, 217, 166, 255), slash=(234, 242, 255, 255), background=None):
    width = max(2, int(size * 0.085))
    left = [
        (x + size * 0.42, y + size * 0.12),
        (x + size * 0.15, y + size * 0.50),
        (x + size * 0.42, y + size * 0.88),
    ]
    right = [
        (x + size * 0.58, y + size * 0.12),
        (x + size * 0.85, y + size * 0.50),
        (x + size * 0.58, y + size * 0.88),
    ]
    draw.line(left, fill=color, width=width, joint="curve")
    draw.line(right, fill=color, width=width, joint="curve")
    draw.line(
        (x + size * 0.59, y + size * 0.18, x + size * 0.41, y + size * 0.82),
        fill=slash,
        width=max(2, int(size * 0.065)),
    )
    draw.rounded_rectangle(
        (x + size * 0.39, y + size * 0.96, x + size * 0.61, y + size * 1.02),
        radius=max(1, int(size * 0.025)),
        fill=color,
    )


def make_horizontal_logo(size):
    width, height = size
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    mark_size = int(height * 0.72)
    start_x = int(height * 0.08)
    mark_y = int((height - mark_size) / 2)
    draw_code_mark(draw, start_x, mark_y, mark_size)
    text_x = start_x + mark_size + int(height * 0.13)
    available = max(1, width - text_x - int(height * 0.06))
    font_size = max(8, int(height * 0.46))
    code_font = load_font(font_size, True)
    sync_font = load_font(font_size, True)
    code_width = draw.textlength("Code", font=code_font)
    sync_width = draw.textlength("Sync", font=sync_font)
    while code_width + sync_width > available and font_size > 8:
        font_size -= 1
        code_font = load_font(font_size, True)
        sync_font = load_font(font_size, True)
        code_width = draw.textlength("Code", font=code_font)
        sync_width = draw.textlength("Sync", font=sync_font)
    total_width = code_width + sync_width
    text_y = int((height - font_size) / 2) - int(height * 0.02)
    if total_width > available:
        text_x = max(0, width - int(total_width))
    draw.text((text_x, text_y), "Code", font=code_font, fill=(234, 242, 255, 255), stroke_width=0)
    draw.text((text_x + code_width, text_y), "Sync", font=sync_font, fill=(0, 168, 126, 255), stroke_width=0)
    return image


def make_home_wordmark(size):
    width, height = size
    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    font_size = max(12, int(height * 0.96))
    font = load_font(font_size, True)

    def measure(value):
        try:
            return draw.textlength(value, font=font, direction="rtl", language="fa")
        except (TypeError, ValueError):
            return draw.textlength(value, font=font)

    def bounds(value):
        try:
            return draw.textbbox((0, 0), value, font=font, direction="rtl", language="fa")
        except (TypeError, ValueError):
            return draw.textbbox((0, 0), value, font=font)

    sync_width = measure("سینک")
    code_width = measure("کد")
    while sync_width + code_width > width - 4 and font_size > 7:
        font_size -= 1
        font = load_font(font_size, True)
        sync_width = measure("سینک")
        code_width = measure("کد")

    sync_bbox = bounds("سینک")
    code_bbox = bounds("کد")
    text_height = max(sync_bbox[3] - sync_bbox[1], code_bbox[3] - code_bbox[1])
    text_y = max(0, (height - text_height) // 2 - min(sync_bbox[1], code_bbox[1]))
    text_x = max(1, (width - sync_width - code_width) / 2)

    try:
        draw.text((text_x, text_y), "سینک", font=font, fill=(0, 168, 126, 255), direction="rtl", language="fa")
        draw.text((text_x + sync_width, text_y), "کد", font=font, fill=(0, 0, 0, 255), direction="rtl", language="fa")
    except (TypeError, ValueError):
        draw.text((text_x, text_y), "سینک", font=font, fill=(0, 168, 126, 255))
        draw.text((text_x + sync_width, text_y), "کد", font=font, fill=(0, 0, 0, 255))

    return image

def make_square_logo(size):
    image = Image.new("RGBA", (size, size), (11, 16, 32, 255))
    pixels = image.load()
    for y in range(size):
        blend = y / max(1, size - 1)
        color = (11, int(16 + 16 * blend), int(32 + 26 * blend), 255)
        for x in range(size):
            pixels[x, y] = color
    draw = ImageDraw.Draw(image)
    margin = int(size * 0.09)
    draw.rounded_rectangle(
        (margin, margin, size - margin, size - margin),
        radius=int(size * 0.22),
        outline=(0, 217, 166, 255),
        width=max(2, int(size * 0.025)),
    )
    mark_size = int(size * 0.56)
    draw_code_mark(draw, int((size - mark_size) / 2), int((size - mark_size) / 2), mark_size)
    return image


def make_notification_logo(size):
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    mark_size = int(size * 0.82)
    offset = int((size - mark_size) / 2)
    draw_code_mark(
        draw,
        offset,
        offset,
        mark_size,
        color=(255, 255, 255, 255),
        slash=(255, 255, 255, 255),
    )
    return image


def replace_pngs(pattern, renderer):
    for path in res.rglob(pattern):
        try:
            with Image.open(path) as original:
                size = original.size
            replacement = renderer(size)
            replacement.save(path, format="PNG", optimize=True)
        except (OSError, ValueError):
            continue


replace_pngs("ic_home_logo.png", make_home_wordmark)
replace_pngs("ic_login_logo.png", make_horizontal_logo)
replace_pngs("ic_rubino_logo.png", make_horizontal_logo)
replace_pngs("logo_middle.png", lambda size: make_square_logo(max(size)))
replace_pngs("passcode_logo.png", lambda size: make_square_logo(max(size)))
replace_pngs("book_logo.png", lambda size: make_square_logo(max(size)))
replace_pngs("ic_notif.png", lambda size: make_notification_logo(max(size)))
replace_pngs("notification.png", lambda size: make_notification_logo(max(size)))


obsolete_logo_vectors = (
    res / "drawable-anydpi-v21" / "ic_home_logo.xml",
    res / "drawable-xxxhdpi-v21" / "ic_login_logo.xml",
    res / "drawable-anydpi-v24" / "ic_notif.xml",
)
for path in obsolete_logo_vectors:
    if path.exists():
        path.unlink()


bottom_nav_drawable = res / "drawable" / "codesync_bottom_nav.xml"
bottom_nav_drawable.parent.mkdir(parents=True, exist_ok=True)
bottom_nav_drawable.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
    '    <corners android:radius="32dp" />\n'
    '    <gradient android:angle="270" android:startColor="#551A2B45" android:centerColor="#44111E32" android:endColor="#550B1427" />\n'
    '    <stroke android:width="1dp" android:color="#995DE8C6" />\n'
    '    <padding android:left="5dp" android:top="3dp" android:right="5dp" android:bottom="2dp" />\n'
    '</shape>\n',
    encoding="utf-8",
)

tab_ripple_drawable = res / "drawable-v21" / "codesync_tab_ripple.xml"
tab_ripple_drawable.parent.mkdir(parents=True, exist_ok=True)
tab_ripple_drawable.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<ripple xmlns:android="http://schemas.android.com/apk/res/android" android:color="#664DE8C6">\n'
    '    <item android:id="@android:id/mask">\n'
    '        <shape android:shape="rectangle">\n'
    '            <corners android:radius="20dp" />\n'
    '            <solid android:color="#FFFFFFFF" />\n'
    '        </shape>\n'
    '    </item>\n'
    '    <item android:drawable="@android:color/transparent" />\n'
    '</ripple>\n',
    encoding="utf-8",
)



tab_item_drawable = res / "drawable" / "codesync_tab_item.xml"
tab_item_drawable.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
    '    <corners android:radius="22dp" />\n'
    '    <solid android:color="#00000000" />\n'
    '</shape>\n',
    encoding="utf-8",
)


rubino_tab_vectors = res / "drawable-anydpi-v21"
rubino_tab_vectors.mkdir(parents=True, exist_ok=True)
codesync_tab_vector = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24">\n'
    '    <path android:fillColor="@android:color/transparent" android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M8.2,5L3.5,12L8.2,19" />\n'
    '    <path android:fillColor="@android:color/transparent" android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="M15.8,5L20.5,12L15.8,19" />\n'
    '    <path android:fillColor="@android:color/transparent" android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineCap="round" android:pathData="M14,4.5L10,19.5" />\n'
    '</vector>\n'
)
for name in ("ic_rubino_fill.xml", "ic_rubino_outline.xml"):
    (rubino_tab_vectors / name).write_text(codesync_tab_vector, encoding="utf-8")


main_tabs = res / "layout" / "main_tab_fragment.xml"
if not main_tabs.is_file():
    raise RuntimeError("Main tab layout was not found")
main_tabs.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android" xmlns:app="http://schemas.android.com/apk/res-auto"\n'
    '    android:id="@id/container"\n'
    '    android:layout_width="match_parent"\n'
    '    android:layout_height="match_parent"\n'
    '    android:clipChildren="false"\n'
    '    android:clipToPadding="false">\n'
    '    <FrameLayout\n'
    '        android:id="@id/fragmentContrainer"\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="match_parent"\n'
    '        android:layout_marginBottom="0dp"\n'
    '        android:animateLayoutChanges="true" />\n'
    '    <ir.appp.ui.view.TabLayoutWrapper\n'
    '        android:id="@id/tabLayout"\n'
    '        android:layout_gravity="bottom"\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="52dp"\n'
    '        android:layout_marginStart="24dp"\n'
    '        android:layout_marginEnd="24dp"\n'
    '        android:layout_marginBottom="12dp"\n'
    '        android:background="@drawable/codesync_bottom_nav"\n'
    '        android:elevation="24dp"\n'
    '        android:clipToOutline="true"\n'
    '        android:outlineProvider="background"\n'
    '        android:clipChildren="true"\n'
    '        android:hapticFeedbackEnabled="true"\n'
    '        android:clipToPadding="false"\n'
    '        android:paddingStart="4dp"\n'
    '        android:paddingEnd="4dp"\n'
    '        app:tabGravity="fill"\n'
    '        app:tabIndicatorColor="@android:color/transparent"\n'
    '        app:tabIndicatorHeight="0dp"\n'
    '        app:tabBackground="@drawable/codesync_tab_item"\n'
    '        app:tabMaxWidth="0dp"\n'
    '        app:tabMode="fixed"\n'
    '        app:tabPaddingEnd="0dp"\n'
    '        app:tabPaddingStart="0dp"\n'
    '        app:tabRippleColor="#333DE5C2"\n'
    '        app:tabTextAppearance="@style/TabTextAppearance" />\n'
    '</FrameLayout>\n',
    encoding="utf-8",
)

cell_tab = res / "layout" / "cell_tab.xml"
if not cell_tab.is_file():
    raise RuntimeError("Tab cell layout was not found")
cell_tab.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:layout_width="match_parent"\n'
    '    android:layout_height="52dp">\n'
    '    <LinearLayout\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="match_parent"\n'
    '        android:orientation="vertical"\n'
    '        android:gravity="center"\n'
    '        android:duplicateParentState="true"\n'
    '        android:foreground="@drawable/codesync_tab_ripple"\n'
    '        android:background="@android:color/transparent">\n'
    '        <ImageView\n'
    '            android:id="@id/imageView"\n'
    '            android:layout_width="24dp"\n'
    '            android:layout_height="22dp"\n'
    '            android:scaleType="fitCenter"\n'
    '            android:src="@drawable/ic_tab_chat" />\n'
    '        <TextView\n'
    '            android:id="@id/textView"\n'
    '            android:layout_width="wrap_content"\n'
    '            android:layout_height="wrap_content"\n'
    '            android:layout_marginTop="1dp"\n'
    '            android:fontFamily="sans-serif-medium"\n'
    '            android:gravity="center"\n'
    '            android:maxLines="1"\n'
    '            android:ellipsize="end"\n'
    '            android:textSize="9sp"\n'
    '            android:textColor="#F3F7FC"\n'
    '            android:text="رسانه" />\n'
    '    </LinearLayout>\n'
    '    <TextView\n'
    '        android:id="@id/textViewNumber"\n'
    '        android:layout_width="wrap_content"\n'
    '        android:layout_height="wrap_content"\n'
    '        android:layout_gravity="top|end"\n'
    '        android:layout_marginTop="2dp"\n'
    '        android:layout_marginEnd="5dp"\n'
    '        android:background="@drawable/shape_red_background"\n'
    '        android:gravity="center"\n'
    '        android:minWidth="19dp"\n'
    '        android:minHeight="19dp"\n'
    '        android:paddingStart="3dp"\n'
    '        android:paddingEnd="3dp"\n'
    '        android:text="12"\n'
    '        android:textColor="#FFFFFF"\n'
    '        android:textSize="10sp"\n'
    '        android:visibility="invisible" />\n'
    '</FrameLayout>\n',
    encoding="utf-8",
)


def animate_tab_views(smali_path):
    if not smali_path.is_file():
        return False
    content = smali_path.read_text(encoding="utf-8")
    start = content.find(".method public refreshView(")
    if start < 0:
        return False
    end = content.find(".end method", start)
    if end < 0:
        return False
    method = content[start:end]
    method = method.replace("    .locals 1\n", "    .locals 3\n", 1)
    anchor = "    const p2, 0x7f0a04ea\n"
    if anchor not in method:
        return False
    animation = (
        "    iget-object v0, p0, Lir/resaneh1/iptv/UI_TabView;->imageView:Landroid/widget/ImageView;\n"
        "    if-eqz v0, :codesync_animation_end\n"
        "    const v1, 0x3f5c28f6\n"
        "    invoke-virtual {v0, v1}, Landroid/view/View;->setScaleX(F)V\n"
        "    invoke-virtual {v0, v1}, Landroid/view/View;->setScaleY(F)V\n"
        "    const v1, 0x40400000\n"
        "    invoke-virtual {v0, v1}, Landroid/view/View;->setTranslationY(F)V\n"
        "    const v1, 0x3f266666\n"
        "    invoke-virtual {v0, v1}, Landroid/view/View;->setAlpha(F)V\n"
        "    invoke-virtual {v0}, Landroid/view/View;->animate()Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    const/high16 v1, 0x3f800000\n"
        "    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->scaleX(F)Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->scaleY(F)Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->alpha(F)Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    const/4 v1, 0x0\n"
        "    invoke-virtual {v0, v1}, Landroid/view/ViewPropertyAnimator;->translationY(F)Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    const-wide/16 v1, 0xb4\n"
        "    invoke-virtual {v0, v1, v2}, Landroid/view/ViewPropertyAnimator;->setDuration(J)Landroid/view/ViewPropertyAnimator;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {v0}, Landroid/view/ViewPropertyAnimator;->start()V\n"
        "    :codesync_animation_end\n"
    )
    if ":codesync_animation_end" not in method:
        method = method.replace(anchor, animation + anchor, 1)
        content = content[:start] + method + content[end:]
        smali_path.write_text(content, encoding="utf-8")
        return True
    return False


ui_tab_smali = None
for directory in root.glob("smali*"):
    candidate = directory / "ir" / "resaneh1" / "iptv" / "UI_TabView.smali"
    if candidate.is_file():
        ui_tab_smali = candidate
        break
if ui_tab_smali is not None:
    animate_tab_views(ui_tab_smali)


home_logo_pngs = list(res.rglob("ic_home_logo.png"))
login_logo_pngs = list(res.rglob("ic_login_logo.png"))
rubino_logo_pngs = list(res.rglob("ic_rubino_logo.png"))
notification_pngs = list(res.rglob("ic_notif.png"))
rubino_vectors = [rubino_tab_vectors / "ic_rubino_fill.xml", rubino_tab_vectors / "ic_rubino_outline.xml"]
if not home_logo_pngs or not login_logo_pngs or not rubino_logo_pngs or not notification_pngs:
    raise RuntimeError("One or more CodeSync logo assets are missing")
if not all(path.is_file() for path in rubino_vectors):
    raise RuntimeError("CodeSync navigation vector icons are missing")


layout_candidates = []
for layout_dir in res.glob("layout*"):
    if not layout_dir.is_dir():
        continue
    for layout_file in layout_dir.glob("*.xml"):
        try:
            layout_text = layout_file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if not re.search(r"chat|dialog|list|main|profile|user", layout_file.stem, re.IGNORECASE):
            continue
        for match in re.finditer(r'<(?P<tag>[A-Za-z0-9_.]+)[^>]*android:id="@(?:\+)?id/(?P<id>[^"]+)"[^>]*>', layout_text, re.DOTALL):
            view_id = match.group("id")
            tag = match.group("tag")
            if tag.lower().endswith("imageview") or re.search(r"image|avatar|photo|profile|user|account|sender|receiver|chat", view_id, re.IGNORECASE):
                layout_candidates.append(f"{layout_file.relative_to(res)}:{tag}:{view_id}")
for candidate in layout_candidates[:240]:
    print("CODESYNC_AVATAR_LAYOUT_CANDIDATE", candidate)

for layout_dir in res.glob("layout*"):
    if not layout_dir.is_dir():
        continue
    for layout_file in layout_dir.glob("*.xml"):
        try:
            layout_text = layout_file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for logo_name in ("ic_home_logo", "ic_login_logo"):
            if f"@drawable/{logo_name}" in layout_text:
                for line in layout_text.splitlines():
                    if f"@drawable/{logo_name}" in line:
                        print("CODESYNC_LOGO_LAYOUT_REFERENCE", logo_name, layout_file.relative_to(res), line.strip()[:260])

for smali_dir in root.glob("smali*"):
    if not smali_dir.is_dir():
        continue
    for smali_file in smali_dir.rglob("*.smali"):
        if re.search(r"Avatar|ChatList|DialogCell|ChatCell|ProfileImage|AvatarImageView", smali_file.name, re.IGNORECASE):
            print("CODESYNC_AVATAR_CLASS_CANDIDATE", smali_file.relative_to(root))




def patch_dialog_cell_orbit():
    matches = [
        folder / "org" / "rbmain" / "ui" / "Cells" / "DialogCell.smali"
        for folder in root.glob("smali*")
        if (folder / "org" / "rbmain" / "ui" / "Cells" / "DialogCell.smali").is_file()
    ]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one DialogCell class, found {len(matches)}")
    path = matches[0]
    source = path.read_text(encoding="utf-8")
    fields = (
        ".field private codesyncAvatarOrbitRect:Landroid/graphics/RectF;\n"
        ".field private codesyncAvatarOrbitGlowPaint:Landroid/graphics/Paint;\n"
        ".field private codesyncAvatarOrbitPaint:Landroid/graphics/Paint;\n"
    )
    if "codesyncAvatarOrbitRect" not in source:
        marker = ".field public avatarImage:Lorg/rbmain/messenger/ImageReceiver;"
        if source.count(marker) != 1:
            raise RuntimeError("DialogCell avatar field insertion point is ambiguous")
        source = source.replace(marker, marker + "\n" + fields.rstrip(), 1)
    draw_anchor = (
        "    invoke-static {v1, v2, v9, v3, v0}, "
        "Lorg/rbmain/ui/stories/StoriesUtilities;->drawAvatarWithStory("
        "JLandroid/graphics/Canvas;Lorg/rbmain/messenger/ImageReceiver;"
        "Lorg/rbmain/ui/stories/StoriesUtilities$AvatarStoryParams;)V"
    )
    if "drawCodeSyncAvatarOrbit(Landroid/graphics/Canvas;)V" not in source:
        if source.count(draw_anchor) != 1:
            raise RuntimeError("DialogCell avatar drawing insertion point is ambiguous")
        source = source.replace(
            draw_anchor,
            draw_anchor + "\n"
            "    invoke-direct {v8, v9}, "
            "Lorg/rbmain/ui/Cells/DialogCell;->drawCodeSyncAvatarOrbit("
            "Landroid/graphics/Canvas;)V",
            1,
        )
        orbit_method = r"""
.method private drawCodeSyncAvatarOrbit(Landroid/graphics/Canvas;)V
    .locals 15

    iget-object v0, p0, Lorg/rbmain/ui/Cells/DialogCell;->avatarImage:Lorg/rbmain/messenger/ImageReceiver;
    if-eqz v0, :codesync_orbit_return

    invoke-virtual {v0}, Lorg/rbmain/messenger/ImageReceiver;->getImageWidth()F
    move-result v1

    invoke-virtual {v0}, Lorg/rbmain/messenger/ImageReceiver;->getImageHeight()F
    move-result v2

    const/high16 v3, 0x3f800000
    cmpg-float v4, v1, v3
    if-ltz v4, :codesync_orbit_return

    cmpg-float v4, v2, v3
    if-ltz v4, :codesync_orbit_return

    cmpl-float v4, v1, v2
    if-lez v4, :codesync_orbit_use_height
    move v5, v1
    goto :codesync_orbit_size_ready

    :codesync_orbit_use_height
    move v5, v2

    :codesync_orbit_size_ready
    const/high16 v6, 0x3f000000
    mul-float/2addr v5, v6

    const/high16 v6, 0x40000000
    invoke-static {v6}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v6
    int-to-float v6, v6
    add-float/2addr v5, v6

    iget-object v0, p0, Lorg/rbmain/ui/Cells/DialogCell;->avatarImage:Lorg/rbmain/messenger/ImageReceiver;
    invoke-virtual {v0}, Lorg/rbmain/messenger/ImageReceiver;->getCenterX()F
    move-result v6

    invoke-virtual {v0}, Lorg/rbmain/messenger/ImageReceiver;->getCenterY()F
    move-result v7

    iget-object v8, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitRect:Landroid/graphics/RectF;
    if-nez v8, :codesync_orbit_rect_ready

    new-instance v8, Landroid/graphics/RectF;
    invoke-direct {v8}, Landroid/graphics/RectF;-><init>()V
    iput-object v8, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitRect:Landroid/graphics/RectF;

    :codesync_orbit_rect_ready
    sub-float v9, v6, v5
    sub-float v10, v7, v5
    add-float v11, v6, v5
    add-float v12, v7, v5
    invoke-virtual {v8, v9, v10, v11, v12}, Landroid/graphics/RectF;->set(FFFF)V

    iget-object v13, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitGlowPaint:Landroid/graphics/Paint;
    if-nez v13, :codesync_orbit_glow_ready

    new-instance v13, Landroid/graphics/Paint;
    const/4 v0, 0x3
    invoke-direct {v13, v0}, Landroid/graphics/Paint;-><init>(I)V

    sget-object v0, Landroid/graphics/Paint$Style;->STROKE:Landroid/graphics/Paint$Style;
    invoke-virtual {v13, v0}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const v0, 0x5500d9a6
    invoke-virtual {v13, v0}, Landroid/graphics/Paint;->setColor(I)V

    const v0, 0x40b00000
    invoke-static {v0}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v0
    int-to-float v0, v0
    invoke-virtual {v13, v0}, Landroid/graphics/Paint;->setStrokeWidth(F)V

    sget-object v0, Landroid/graphics/Paint$Cap;->ROUND:Landroid/graphics/Paint$Cap;
    invoke-virtual {v13, v0}, Landroid/graphics/Paint;->setStrokeCap(Landroid/graphics/Paint$Cap;)V

    iput-object v13, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitGlowPaint:Landroid/graphics/Paint;

    :codesync_orbit_glow_ready
    iget-object v14, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitPaint:Landroid/graphics/Paint;
    if-nez v14, :codesync_orbit_paint_ready

    new-instance v14, Landroid/graphics/Paint;
    const/4 v0, 0x3
    invoke-direct {v14, v0}, Landroid/graphics/Paint;-><init>(I)V

    sget-object v0, Landroid/graphics/Paint$Style;->STROKE:Landroid/graphics/Paint$Style;
    invoke-virtual {v14, v0}, Landroid/graphics/Paint;->setStyle(Landroid/graphics/Paint$Style;)V

    const v0, 0xff00d9a6
    invoke-virtual {v14, v0}, Landroid/graphics/Paint;->setColor(I)V

    const v0, 0x3fd9999a
    invoke-static {v0}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v0
    int-to-float v0, v0
    invoke-virtual {v14, v0}, Landroid/graphics/Paint;->setStrokeWidth(F)V

    sget-object v0, Landroid/graphics/Paint$Cap;->ROUND:Landroid/graphics/Paint$Cap;
    invoke-virtual {v14, v0}, Landroid/graphics/Paint;->setStrokeCap(Landroid/graphics/Paint$Cap;)V

    iput-object v14, p0, Lorg/rbmain/ui/Cells/DialogCell;->codesyncAvatarOrbitPaint:Landroid/graphics/Paint;

    :codesync_orbit_paint_ready
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J
    move-result-wide v0

    const-wide/16 v2, 0x960
    rem-long v0, v0, v2
    long-to-float v12, v0

    const v0, 0x3e19999a
    mul-float/2addr v12, v0

    move-object/from16 v0, p1
    move-object v1, v8
    move v2, v12
    const v3, 0x42960000
    const/4 v4, 0x0
    move-object v5, v13
    invoke-virtual/range {v0 .. v5}, Landroid/graphics/Canvas;->drawArc(Landroid/graphics/RectF;FFZLandroid/graphics/Paint;)V

    const v3, 0x42340000
    move-object v5, v14
    invoke-virtual/range {v0 .. v5}, Landroid/graphics/Canvas;->drawArc(Landroid/graphics/RectF;FFZLandroid/graphics/Paint;)V

    invoke-virtual {p0}, Landroid/view/View;->postInvalidateOnAnimation()V

    :codesync_orbit_return
    return-void
.end method
"""
        source = source.rstrip() + "\n\n" + orbit_method.strip() + "\n"
    path.write_text(source, encoding="utf-8")


def patch_login_logo_loading():
    login_path = None
    for folder in root.glob("smali*"):
        candidate = folder / "org" / "rbmain" / "ui" / "LoginActivityAppp.smali"
        if candidate.is_file():
            login_path = candidate
            break
    if login_path is None:
        raise RuntimeError("LoginActivityAppp class was not found")
    source = login_path.read_text(encoding="utf-8")
    direct_descriptor = "Landroid/widget/ImageView;->setImageResource(I)V"
    logo_anchor = "const v11, 0x7f080381"
    logo_index = source.find(logo_anchor)
    if logo_index < 0:
        raise RuntimeError("Login logo resource reference was not found")
    if direct_descriptor not in source[logo_index:logo_index + 1200]:
        glide_index = source.find("loadResourceFitCenter", logo_index)
        if glide_index < 0 or glide_index - logo_index > 1200:
            raise RuntimeError("Login logo Glide call was not found near its resource reference")
        call_start = source.rfind("invoke-static", logo_index, glide_index)
        call_end = source.find("\n", glide_index)
        if call_start < 0 or call_end < 0:
            raise RuntimeError("Login logo loader instruction could not be isolated")
        call_line = source[call_start:call_end]
        args_match = re.search(r"invoke-static\s+\{([^}]+)\}", call_line)
        if not args_match:
            raise RuntimeError("Login logo loader registers could not be read")
        args = [value.strip() for value in args_match.group(1).split(",")]
        if len(args) != 3:
            raise RuntimeError("Login logo loader did not have three arguments")
        direct_call = f"invoke-virtual {{{args[1]}, {args[2]}}}, {direct_descriptor}"
        source = source[:call_start] + direct_call + source[call_end:]
        login_path.write_text(source, encoding="utf-8")
    if "loadResourceFitCenter" in source[logo_index:logo_index + 1200]:
        raise RuntimeError("Login logo still uses delayed asynchronous loading")

patch_dialog_cell_orbit()
patch_login_logo_loading()


def print_codesync_header_method_context():
    targets = (
        ("ToolbarMaker.smali", "0x7f08036a"),
        ("ActionBar.smali", "0x7f08036a"),
    )
    for filename, needle in targets:
        for folder in root.glob("smali*"):
            for path in folder.rglob(filename):
                try:
                    lines = path.read_text(encoding="utf-8").splitlines()
                except (UnicodeDecodeError, OSError):
                    continue
                hits = [index for index, line in enumerate(lines) if needle in line]
                for hit in hits[:3]:
                    print("CODESYNC_HEADER_METHOD_BEGIN", path.relative_to(root), hit + 1)
                    method_start = max((index for index in range(hit + 1) if lines[index].startswith(".method ")), default=0)
                    method_end = next((index for index in range(hit + 1, len(lines)) if lines[index] == ".end method"), min(len(lines) - 1, hit + 140))
                    for line in lines[max(method_start, hit - 12):min(method_end + 1, hit + 85)]:
                        print("CODESYNC_HEADER_METHOD_CONTEXT", line)
                    print("CODESYNC_HEADER_METHOD_END")


print_codesync_header_method_context()

resource_ids = {}
r_drawable_files = []
for smali_dir in root.glob("smali*"):
    if not smali_dir.is_dir():
        continue
    for candidate in smali_dir.rglob("R$drawable.smali"):
        r_drawable_files.append(candidate)
for r_drawable in r_drawable_files:
    for line in r_drawable.read_text(encoding="utf-8").splitlines():
        for resource_name in ("ic_home_logo", "ic_login_logo"):
            match = re.search(r"\.field public static final " + resource_name + r":I = (0x[0-9a-fA-F]+)", line)
            if match:
                resource_ids[resource_name] = match.group(1)
                print("CODESYNC_LOGO_RESOURCE_ID", resource_name, match.group(1), r_drawable.relative_to(root))

for resource_name, resource_id in resource_ids.items():
    count = 0
    for smali_dir in root.glob("smali*"):
        if not smali_dir.is_dir():
            continue
        for smali_file in smali_dir.rglob("*.smali"):
            try:
                lines = smali_file.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            hits = [i for i, line in enumerate(lines) if resource_id in line]
            for hit in hits[:6]:
                print("CODESYNC_LOGO_RESOURCE_USE", resource_name, smali_file.relative_to(root), hit + 1)
                for context_line in lines[max(0, hit - 12):min(len(lines), hit + 14)]:
                    print("CODESYNC_LOGO_RESOURCE_CONTEXT", context_line)
                count += 1
                if count >= 12:
                    break
            if count >= 12:
                break

dialog_cell = None
for smali_dir in root.glob("smali*"):
    candidate = smali_dir / "org" / "rbmain" / "ui" / "Cells" / "DialogCell.smali"
    if candidate.is_file():
        dialog_cell = candidate
        break
if dialog_cell is not None:
    dialog_lines = dialog_cell.read_text(encoding="utf-8").splitlines()
    for line in dialog_lines:
        if line.startswith(".field") and re.search(r"avatar|image|draw|paint|rect", line, re.IGNORECASE):
            print("CODESYNC_DIALOGCELL_FIELD", line)
    on_draw_start = next((i for i, line in enumerate(dialog_lines) if line.startswith(".method protected onDraw(")), -1)
    if on_draw_start >= 0:
        on_draw_end = next((i for i in range(on_draw_start + 1, len(dialog_lines)) if dialog_lines[i] == ".end method"), len(dialog_lines))
        on_draw_lines = dialog_lines[on_draw_start:on_draw_end + 1]
        print("CODESYNC_DIALOGCELL_ONDRAW_BEGIN", on_draw_start + 1, len(on_draw_lines))
        for index, line in enumerate(on_draw_lines):
            if re.search(r"avatarImage|avatarStart|ImageReceiver;->draw|->draw\(Landroid/graphics/Canvas;", line):
                print("CODESYNC_DIALOGCELL_ONDRAW_HIT", on_draw_start + index + 1)
                for context_line in on_draw_lines[max(0, index - 16):min(len(on_draw_lines), index + 23)]:
                    print("CODESYNC_DIALOGCELL_ONDRAW_CONTEXT", context_line)
        print("CODESYNC_DIALOGCELL_ONDRAW_END")


legacy_visible = re.compile(r"روبیکا|روبینو|\bRubika\b|\bRubino\b", re.IGNORECASE)
for path in res.rglob("*.xml"):
    try:
        content = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    for match in re.finditer(r">([^<]+)<", content):
        visible = URL_PATTERN.sub("", match.group(1))
        if legacy_visible.search(visible):
            raise RuntimeError(f"Legacy brand text remains in visible XML content: {path}")

for smali_dir in root.glob("smali*"):
    if not smali_dir.is_dir():
        continue
    for path in smali_dir.rglob("*.smali"):
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for match in re.finditer(r'const-string(?:/jumbo)?\s+[^,]+,\s*"((?:\\.|[^"\\])*)"', content):
            literal = match.group(1)
            if re.search(r"[\s:;,.!?()\[\]{}-]", literal) and legacy_visible.search(URL_PATTERN.sub("", literal)):
                raise RuntimeError(f"Legacy brand text remains in visible Smali literal: {path}")

fa_strings = (res / "values-fa" / "strings.xml").read_text(encoding="utf-8")
en_strings = (res / "values" / "strings.xml").read_text(encoding="utf-8")
if '<string name="AppNamePerLanguage">کدسینک</string>' not in fa_strings:
    raise RuntimeError("Persian launcher label validation failed")
if '<string name="AppNamePerLanguage">CodeSync</string>' not in en_strings:
    raise RuntimeError("Default launcher label validation failed")
if not any(res.rglob("ic_launcher.png")):
    raise RuntimeError("CodeSync launcher icon is missing")

if PACKAGE_NEW not in manifest_path.read_text(encoding="utf-8"):
    raise RuntimeError("CodeSync Android package identifier validation failed")
if PACKAGE_OLD in manifest_path.read_text(encoding="utf-8"):
    raise RuntimeError("Original Android package identifier remains in the manifest")
if not (assets / "day.attheme").is_file() or not (assets / "night.attheme").is_file():
    raise RuntimeError("CodeSync day/night themes are missing")

print("CodeSync transformation and visible-brand validation completed")
print("App identity: CodeSync / کدسینک")
print("Developer palette: midnight navy, slate surfaces, neon mint, terminal blue")
