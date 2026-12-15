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
    if match.group(1) == "light":
        light_values = {
            "background": "#F4F7F9",
            "surface": "#FFFFFF",
            "surface_variant": "#EEF2F5",
            "on_background": "#17212B",
            "on_surface": "#17212B",
            "on_surface_variant": "#64748B",
            "primary": "#009F7A",
            "primary_container": "#DDF5E8",
            "on_primary": "#FFFFFF",
            "on_primary_container": "#17392D",
            "inverse_primary": "#00D9A6",
            "secondary": "#168A68",
            "secondary_container": "#E3F4EC",
            "on_secondary": "#FFFFFF",
            "on_secondary_container": "#17392D",
            "tertiary": "#3B82C4",
            "tertiary_container": "#E1EFFB",
            "on_tertiary": "#FFFFFF",
            "on_tertiary_container": "#17324B",
            "outline": "#D7E0E7",
            "inverse_surface": "#263449",
            "inverse_on_surface": "#F8FAFC",
            "error": "#D94B5B",
            "error_container": "#FCE8EB",
            "on_error": "#FFFFFF",
            "on_error_container": "#641F2A",
        }
        return light_values.get(match.group(2))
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
        if name.endswith("_light") or name in {"design_default_color_background", "design_default_color_surface", "design_default_color_on_background", "design_default_color_on_surface", "design_default_color_on_primary", "design_default_color_on_secondary", "primary_text_default_material_light", "secondary_text_default_material_light", "background_material_light", "background_floating_material_light"}:
            light_color_map = {
                "primary_text_default_material_light": "#17212B",
                "secondary_text_default_material_light": "#64748B",
                "background_material_light": "#FFFFFF",
                "background_floating_material_light": "#FFFFFF",
                "primary_dark_material_light": "#008F70",
                "design_default_color_background": "#F4F7F9",
                "design_default_color_surface": "#FFFFFF",
                "design_default_color_on_background": "#17212B",
                "design_default_color_on_surface": "#17212B",
                "design_default_color_on_primary": "#FFFFFF",
                "design_default_color_on_secondary": "#FFFFFF",
            }
            color = light_color_map.get(name, color)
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


def light_theme_color(key):
    explicit = {
        "windowBackgroundWhite": "#FFFFFF",
        "windowBackgroundGray": "#F3F6F8",
        "windowBackgroundChecked": "#E8F4F0",
        "windowBackgroundWhiteBlackText": "#17212B",
        "windowBackgroundWhiteGrayText": "#64748B",
        "windowBackgroundWhiteGrayText2": "#718096",
        "windowBackgroundWhiteGrayText3": "#8492A6",
        "windowBackgroundWhiteGrayIcon": "#8492A6",
        "windowBackgroundWhiteHintText": "#94A3B8",
        "windowBackgroundWhiteBlueText": "#009F7A",
        "windowBackgroundWhiteBlueIcon": "#009F7A",
        "windowBackgroundWhiteBlueHeader": "#009F7A",
        "windowBackgroundWhiteBlueButton": "#009F7A",
        "windowBackgroundWhiteLinkText": "#008F70",
        "windowBackgroundWhiteGreenText2": "#008F70",
        "dialogBackground": "#FFFFFF",
        "dialogBackgroundGray": "#F4F7F9",
        "dialogTextBlack": "#17212B",
        "dialogTextGray": "#64748B",
        "dialogTextBlue": "#009F7A",
        "dialogTextBlue2": "#009F7A",
        "dialogTextBlue4": "#009F7A",
        "dialogIcon": "#009F7A",
        "dialogButton": "#009F7A",
        "dialogLineProgressBackground": "#E3E9EE",
        "dialogShadowLine": "#E7EDF1",
        "actionBarDefault": "#FFFFFF",
        "actionBarDefaultTitle": "#17212B",
        "actionBarDefaultIcon": "#009F7A",
        "actionBarDefaultSubtitle": "#718096",
        "actionBarDefaultSearch": "#17212B",
        "actionBarDefaultSearchPlaceholder": "#94A3B8",
        "actionBarDefaultSubmenuBackground": "#FFFFFF",
        "actionBarDefaultSubmenuItem": "#17212B",
        "actionBarDefaultSubmenuItemIcon": "#009F7A",
        "actionBarDefaultSubmenuSeparator": "#E8EDF1",
        "actionBarDefaultSelector": "#EAF5F1",
        "actionBarDefaultSubmenuSelector": "#EAF5F1",
        "actionBarActionModeDefault": "#F2F6F8",
        "actionBarActionModeDefaultTop": "#E7EDF1",
        "actionBarActionModeDefaultIcon": "#009F7A",
        "actionBarDefaultArchived": "#F2F6F8",
        "actionBarDefaultArchivedTitle": "#334155",
        "actionBarDefaultArchivedIcon": "#009F7A",
        "actionBarTabActiveText": "#009F7A",
        "actionBarTabUnactiveText": "#8492A6",
        "actionBarTabLine": "#009F7A",
        "actionBarTabSelector": "#EAF5F1",
        "actionBarWhiteSelector": "#EAF5F1",
        "chat_messagePanelBackground": "#FFFFFF",
        "chat_wallpaper": "#F4F7F9",
        "chat_inBubble": "#FFFFFF",
        "chat_inBubbleSelected": "#E8F2F8",
        "chat_outBubble": "#DDF5E8",
        "chat_outBubbleSelected": "#CDEBDD",
        "chat_inText": "#17212B",
        "chat_outText": "#17392D",
        "chat_messageTextOut": "#17392D",
        "chat_inTimeText": "#8492A6",
        "chat_outTimeText": "#5B8C76",
        "chat_inSentClock": "#8492A6",
        "chat_outSentClock": "#5B8C76",
        "chat_outSentCheck": "#168A68",
        "chat_outSentCheckRead": "#009F7A",
        "chat_inReplyLine": "#009F7A",
        "chat_outReplyLine": "#168A68",
        "chat_inReplyNameText": "#008F70",
        "chat_outReplyNameText": "#168A68",
        "chat_messagePanelSend": "#009F7A",
        "chat_messagePanelCursor": "#009F7A",
        "chat_topPanelLine": "#E3E9EE",
        "chat_topPanelTitle": "#17212B",
        "chat_topPanelMessage": "#64748B",
        "chat_selectedBackground": "#DCEFE8",
        "chat_serviceBackground": "#E9EEF2",
        "chat_serviceBackgroundSelected": "#DDE6EC",
        "chat_serviceText": "#526273",
        "chat_serviceLink": "#008F70",
        "chat_serviceIcon": "#009F7A",
        "chat_inFileBackground": "#EEF2F5",
        "chat_outFileBackground": "#CDEBDD",
        "chat_inContactBackground": "#EEF2F5",
        "chat_outContactBackground": "#CDEBDD",
        "chat_messageLinkIn": "#008F70",
        "chat_messageLinkOut": "#168A68",
        "chat_mediaTimeText": "#FFFFFF",
        "chats_menuBackground": "#FFFFFF",
        "chats_menuTopBackgroundCats": "#FFFFFF",
        "chats_menuTopShadow": "#E6EBEF",
        "chats_nameMessage": "#17212B",
        "chats_nameMessage_threeLines": "#17212B",
        "chats_nameMessageArchived": "#64748B",
        "chats_nameMessageArchived_threeLines": "#64748B",
        "chats_draft": "#008F70",
        "chats_onlineCircle": "#009F7A",
        "chats_unreadCounter": "#009F7A",
        "chats_tabUnreadActiveBackground": "#009F7A",
        "chats_tabUnreadUnactiveBackground": "#E8EDF1",
        "chats_actionBackground": "#F0F4F6",
        "chats_actionPressedBackground": "#E1EAEF",
        "chats_archiveBackground": "#F0F4F6",
        "chats_archivePinBackground": "#DDF5E8",
        "chats_sentReadCheck": "#009F7A",
        "chats_sentCheck": "#168A68",
        "chats_sentClock": "#8492A6",
        "profile_title": "#17212B",
        "profile_tabText": "#526273",
        "profile_tabSelectedText": "#009F7A",
        "profile_tabSelectedLine": "#009F7A",
        "profile_tabSelector": "#EAF5F1",
        "profile_status": "#718096",
        "profile_actionBackground": "#F0F4F6",
        "profile_actionPressedBackground": "#E1EAEF",
        "profile_actionIcon": "#009F7A",
        "profile_creatorIcon": "#009F7A",
        "profile_verifiedCheck": "#009F7A",
        "profile_verifiedBackground": "#DDF5E8",
        "graySection": "#EEF2F5",
        "divider": "#E4EAF0",
        "dialogLineProgress": "#009F7A",
        "dialogLineProgressBackground": "#E3E9EE",
        "dialogFloatingButton": "#009F7A",
        "inappPlayerTitle": "#17212B",
        "inappPlayerPlayPause": "#009F7A",
        "inappPlayerClose": "#17212B",
    }
    if key in explicit:
        return explicit[key]
    if key.startswith("windowBackgroundWhite"):
        if any(part in key for part in ("BlueText", "BlueIcon", "LinkText", "GreenText")):
            return "#009F7A"
        if "Text" in key or "Title" in key:
            return "#17212B"
        if "Icon" in key:
            return "#718096"
        return "#FFFFFF"
    if key.startswith("chat_in"):
        if any(part in key for part in ("Time", "Duration", "Views")):
            return "#8492A6"
        if any(part in key for part in ("Text", "Name", "Title")):
            return "#17212B"
        if "Selected" in key:
            return "#E8F2F8"
        if any(part in key for part in ("Icon", "Progress", "Seekbar", "Loader", "Cursor", "ReplyLine")):
            return "#009F7A"
        if "Background" in key:
            return "#EEF2F5"
    if key.startswith("chat_out"):
        if any(part in key for part in ("Time", "Duration", "Views")):
            return "#5B8C76"
        if any(part in key for part in ("Text", "Name", "Title")):
            return "#17392D"
        if "Selected" in key:
            return "#CDEBDD"
        if any(part in key for part in ("Icon", "Progress", "Seekbar", "Loader", "Cursor", "ReplyLine", "SentCheck")):
            return "#168A68"
        if "Background" in key:
            return "#DDF5E8"
    if key.startswith("chat_"):
        if any(part in key for part in ("Time", "Duration", "Views")):
            return "#8492A6"
        if any(part in key for part in ("Text", "Name", "Title")):
            return "#17212B"
        if "Selected" in key:
            return "#E8F2F8"
        if "Background" in key or "Bubble" in key:
            return "#EEF2F5" if "in" in key else "#DDF5E8"
        if any(part in key for part in ("Icon", "Link", "Line", "Progress", "Seekbar", "Loader", "Cursor", "Check", "Reply", "Status", "Admin", "Attach", "Dot")):
            return "#009F7A"
    if key.startswith("actionBar"):
        if "Title" in key or "Search" in key:
            return "#17212B"
        if any(part in key for part in ("Subtitle", "Unactive", "Placeholder")):
            return "#8492A6"
        if "Selector" in key:
            return "#EAF5F1"
        if any(part in key for part in ("Line", "Icon")):
            return "#009F7A"
        return "#FFFFFF"
    if key.startswith("chats_menu"):
        if "Shadow" in key:
            return "#E6EBEF"
        if "Icon" in key or "Phone" in key:
            return "#009F7A"
        if "Name" in key:
            return "#17212B"
        return "#FFFFFF"
    if key.startswith("profile_"):
        if any(part in key for part in ("title", "Text")):
            return "#17212B"
        if "status" in key:
            return "#718096"
        if "Background" in key or "Selector" in key:
            return "#F0F4F6"
        return "#009F7A"
    if key.startswith("avatar_nameInMessage"):
        return "#008F70"
    if key.startswith("avatar_"):
        if "Selector" in key:
            return "#EAF5F1"
        if "Icon" in key:
            return "#009F7A"
        return "#DDF5E8"
    if key.startswith("chats_"):
        if "UnreadActiveBackground" in key or "unreadCounter" in key or "onlineCircle" in key:
            return "#009F7A"
        if "UnreadUnactiveBackground" in key or "Background" in key or "Pressed" in key or "archive" in key.lower():
            return "#EEF2F5"
        if "Name" in key or "Message" in key:
            return "#17212B"
        if "draft" in key:
            return "#008F70"
        if "Check" in key:
            return "#168A68"
        if "Clock" in key:
            return "#8492A6"
        return "#64748B"
    if key.startswith("dialog"):
        if "Background" in key or "Selector" in key:
            return "#FFFFFF" if "Background" in key else "#EAF5F1"
        if "Gray" in key or "Hint" in key:
            return "#718096"
        if any(part in key for part in ("Blue", "Link", "Icon", "Button", "Progress", "Check", "Radio", "Floating")):
            return "#009F7A"
        return "#17212B"
    if key.startswith(("switch", "radio", "progressCircle", "fastScroll", "groupcreate_cursor")):
        return "#009F7A"
    if key.startswith("player_"):
        return "#8492A6" if "time" in key.lower() else "#009F7A"
    if key.startswith("featuredStickers_"):
        return "#009F7A"
    if key == "key_graySectionText":
        return "#718096"
    if key.startswith("inappPlayer"):
        return "#17212B" if "Title" in key or "Close" in key else "#009F7A"
    if key.startswith("statisticChartLine_"):
        return "#60A5FA" if "blue" in key else "#009F7A"
    if key.startswith("color_"):
        return "#009F7A" if "green" in key else "#60A5FA"
    return None


def theme_color(key, light=False):
    if light:
        return light_theme_color(key)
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
            color = theme_color(key, light=path.name.lower() == "day.attheme")
            if color is not None:
                output.append(f"{key}={to_signed_argb(color)}")
                changed = True
                continue
        output.append(line)
    if changed:
        present = {line.split("=", 1)[0] for line in output if "=" in line}
        exact_theme = THEME_EXACT
        if path.name.lower() == "day.attheme":
            exact_theme = {key: (light_theme_color(key) or color) for key, color in THEME_EXACT.items()}
        for key, color in exact_theme.items():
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


CUSTOM_LAUNCHER_B64 = "iVBORw0KGgoAAAANSUhEUgAAAIAAAACABAMAAAAxEHz4AAAAMFBMVEUuqvEmXN5XKNAFJIZKC8YNBlMDCjgBBhcHAS0DARUBAQ8BAQcBAAMAAAcAAQAAAADUbMiVAAAMa0lEQVR42uWZb4ylV13HP+c8U0Kxu3POTNcKwZkzz7aYqqR3Z9gmgtptFzQxJCW0SiSRWCovlNY/TYzRrAkgmmAVfYHxRamJlARS7B8iQsBY1pQlLezdeSa11FDnuWdWTBuXO+d3C9TY7XOOL56/984UX/hKvW/uv+f3O9/f/+85RyX+Zy/N/wIFBVBUUNVfF2xWh/hgnFWvqG2LpL6vgvF/C2jr+yEYAyQBIwA2KJNk/nlDNnpFBWMIc4+nmZG0oECZORBDBWOSLGhoX92vFmXsUMNAQVElCenCwThFnAdlgKCdMtYOrOgVVEUKMibv14JRsTXeGpPECHEPQxI7c3aoYWkoPy3Y/5IfLL6mB0YkAWuvu2EfsGIWEYxTmBbLn9lu1h68cpSh7L5mp521K2ZrQUG1HaY7R+4VLNoNMPSfS1CG6OHG0Yq1q6N5EwqZ7hy5V5TpnJCzCCT6gM1LHjQKU80jqLYn4/C1opXXDlSyrSd8F8joLSV777MnVhoIS40HpUqXCmXQtbgyw0DmEOsM1Xlpnf/hf7hTtJkzIYUiPIJBO9CuFnc+B8q8U1ImgXxi0LvFCSPFqC/nQqr0dRQ4yJ01kOe5zgHyPqy5ssA6OW48kaa8lwAqUhEKDBo0FnLqGrKUNQa1n5eWPCZBi4FqPwTTN5QiTdMlFNqhnUXnIUgXO6H0SXJYBq2AhIPtSZCiNyFgzmJw4BR6vS0dVTId7wbhBQe5DuAMODTsyiQMW1qxKwoNWhm93nYAtb/+tYfG48cgeoBcagiCY600tRM0UCXSFINDO0Mnj1m/twCmD7lZBIiD0tehsaFGMMUrdG2AgD6ugeXq3lpX9afOlE16OYNOjXc6EwphuTC1bXod8hPmBCxzb4vl0qMz4wE/aG/r+yl0PkhFSQ3ArAvHLVQs82D/+BNnZ0c9UXc+y12rrf5BRQVoTC4cN1AVyzxYDLL5yT11tPSxawKikXpS6K7nOZwikRmoCjUvr5YfVMratlHMVoBUtiZUQJ2vRks2Agp1dCivrFFHfq9GHIWoHQlQSK0gS4DRaMU6IwxjZebkDaCO3C/UCXFxy+BwcTAbBQ84ozkOVJgnh/hrw9Xlh/GlD7C1Vv/QKaioAIfCfcfAtLBPPjKQbw1X//LoWgqw6eo1Yz13l4ZzOo2Awj47lO9G6VY8u5bgajProhlW+/GucUa/AIx59n4OGABbaPc3cPWpRqmGSbNuZ++6gjFXzcmr4Ux2Dy2NZIElaGj6s9LiqLjq97HWWjMPIBfAsTY+5YFB3+984DQJQ7H2fmzdmXelB9C2eP3SrR+8oAxG3KzRo+esrdR92CatTpsOaV5/0KBf+vMNM8eLNBRkKFiBqriyoC2hi6dNg2BuxDyxMwxNg6Bq7VJ/Bqb5HC+eNqRWvhNZv792iwydmCVQDorLMlAe/WlIDd5u0OiXpGmLXTjpA3OkfrIdBX6LWT1eLUCd/e6zjT7XOmaOEqr+SUD/kenlm2f1eE5KQ4HRaAM68w1U39jw7l/9VglqnjCkfm5Ww1qAjUmLPZYA+szdRfaJ92wNGALAWmuxUtkQjGCQIQvVd939FC+//r0t7YpuoTygGqbyAXZ215miQr38J79Va4gXW3wt90xpiECjh8qTvuvMDoA6f+bWC8Sy9LFN6811FE6jhj5w836S1Y+/facpsr+/b9Y3KL3MvESLwA/SLQWxP/76na6iH/t0B0ydcCDg6rwZmLBRiwukIKzmL/fuNOrRc40GdRrQ5rANR2oXDwKrp+Z7ivn8V2qKeHsCyQsttWCfyqpG38Rj9RY/HxtVfeoBIPtDC5gflLZXHUjlopGPixsbc+S5v7VXf3oKoM7M9bulVqyTyG5ZzAgjivjM+QvnFaB/dscIGEmQqkM2Xeqdg2oYdKv4mV2kFPUjP92EUNVZswSj7WFg3wT4vh4bpMoCdt+qky+3LSN1TbXNEj8CMldX82EbWvULcL5nBbKisjoT1QDBO+sB6l91UN4yBmVkoLzxQeqS0WSR6CEOxk33f+hNSotzIWsCIFsXW+uXZwvySaQeN2YxD0ZQNXaoZur7YeNWAolw7OdvvynM+6bPxKxZZ6XpZcC2DBAkCdd9/k03/ubNk1m71CAKBwyLHqK0W4YkIJz88JfhC+e/+nCqjXCBYTVWczXuIU2rFAY7tpMffljnOZd+7h3yytv/2PCeEpCqGIs0AEI69rGHVx3Asz9563AvXLX8oImC940DAnx8ZTulWp5Xfe6vVl0N8NKpWwcYsr6pptiMu9LXDq3OuC9LCELgiq98dLUb5c+/b+DcasEHFWUJINbC5TO/PMlJgSu+9dHjrucJj48gkkC1CIracYbdATGz8O+/dNM4CPq7v37cDTvpPSKHOvFAAfPkByv4zvV3r8637G8uA3ttyPRBPtd//dRXq6d+4i2qdlJH7qtRm9+y2NIyN08w08f+9fo3KyDU3qxDnIpuueFok4U9Ta3hd/94hm5TSpo+Iy2C5QGCSDSLJzwWqsJoJ83ONcXWT3sN7c/mOhJkCx3SBpDNhiXl7J51w7wdmpASib16SzkXCmWTb1HuFq4LUJRBQ6mZnVcrOLcQS7WJHTeHEFXh5lZncbCkhDqqT80lybUO2fr2njXK9vJZMx39/HSOyvGae+LSDb0GfcuaBzYubc+Wzw8mvMQmdRXzHAmdeX3Stwc0uhlResNPh0+tdqunAVuP2sDsGzczuy118tGDOZDkv8Fe273ajmRi/e7jX8f0vT+okzaPpT+Mvbxa+tppG0pNzjyJL4189W93BtD5mj+kQiB7pA6DOlCNooDLf7nm96+7M8tdk3Vmcby96yzeIN34030/iUT47CfjpHzDTS2lsYsA3v5Gy9rQK10xRRAK0t89HmX3pK1fi+vzU+9XCUXCt6HoyXyqed/RL35oV/xb5VDy+dr7dgAfB7ZpKASIeKJhG/mBH71nEotfGWjoAF9x9h8NYJrdhtNNV051cgt7REGeffOp7SjvjQcBPH2WhEQ8USF1TfRRiIlo2BXk6+9+R/Cz29rq7zVF2w5BP7dfaLLAC3uwK+jp75h99d3b6kyK/cMfSkjqXeDbfmDASQ1hZtjFmOIv0oX0vTuIZVkOQva4ALHOggjM7Rci+EDcs1olePqTqYjX3LHgg31JiGKCBzQbg37gEp5IIPoNgOobD1R+/5rNNn9vB+A/16UJIs0ZRqtAFBKh9EHWTSJA9cwDU/bfVmu49psf+SeAl0ckDBJR+I3aEbovCQ/Rr8h2HeXqmTvGhLfd7NA3fnE8fvJpA3wASUzQjtiStSXIyDAkondsuCRiCMrwxpE8uhnecOytS7893mL8xLm3COdcXUbeRpzuq9FobRCi16aESUPoxr9407jc3b+4Oc4Yc9W5c4ZLKeKFqJi8AIZRS/tvwJECzgmKWCAJitH41zaC6Hed2qrGoJY/d85UcY9k8ETRKzWLyj4A1/gXefGfUa8xM3NleN1LvJbL6Uqe57n3mOM/c/Kp51OdgDsfeek5G2e8KLb8jx973fVXXv1DrQmIrucFUB6NQiVBgPGx26uiqtrp/ImjCo14FWXmnOp8kJHplZFq2JFWZhJIIQVgOm5HiBAwQEwRs520UvWOut7GmxuUSuApCRF11IdACCG0YzlISKEey168qpDNFYwZdXNBYfKJmAjehTJXy94FbECt1B16VtWEb8/EENklZc5JbwIjk+mVjQSe6AmlZzmUhECahhBCmFYQgsRg4iT6CLKZpQ2VdVQ3w6SN/Umw0btY5kFF7WwI+fC6JO4ZiBPxeELmjDZmcDg/Dt/eme4/pOqz8RzaW4IkgPO22f4HSkqSnNzYXLEbWz3ZdimlDTmxLSZ6R5lDgAjaWWBma24kRE8kyTG3qYzNhhsOpTa37bWpEKMsoYRaB1Ow0NLjEqJPsnpqlZkyw+sBM9pO60e5Tm2L8c4OTn0P7JoCJ51yydmFozClVr3j2vyxVFZSH2KKOXjTFFi9RZk8rViTzd+xjFOY7pjo29MJZdoLBhaOUIB8dsLarcVbnpDCdn2bkwPM3NyBZhJgYihBr8vx/pKmU1AVIaQLzT4nvRDz+QNRCFBigaA3evm5m64Qhndq8x9CDSN6yK0yduuQu7aqCElIs2XVHwYvq47Q9fd4yppRdthtX1UkIc2SrcvrsBu/JMqA3XqF+8ZqeJzMqACyCvSJ9o9QG7X1ylemRbP5yQ47nRof9p/6f3Fx/X9ewX8BQdGyCXvgICcAAAAASUVORK5CYII="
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
    '    <corners android:radius="999dp" />\n'
    '    <gradient android:angle="270" android:startColor="#551A2B45" android:centerColor="#44111E32" android:endColor="#550B1427" />\n'
    '    <stroke android:width="1dp" android:color="#995DE8C6" />\n'
    '    <padding android:left="5dp" android:top="3dp" android:right="5dp" android:bottom="2dp" />\n'
    '</shape>\n',
    encoding="utf-8",
)

bottom_nav_clip = res / "drawable" / "codesync_bottom_nav_clip.xml"
bottom_nav_clip.write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n'
    '    <corners android:radius="999dp" />\n'
    '    <solid android:color="#00000000" />\n'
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
    '            <corners android:radius="999dp" />\n'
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
    '    <corners android:radius="999dp" />\n'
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


main_tab_layouts = list(res.glob("layout*/main_tab_fragment.xml"))
if not any(path.parent.name == "layout" for path in main_tab_layouts):
    raise RuntimeError("Main tab layout was not found")
main_tabs_xml = (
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
    '        android:clipChildren="false"\n'
    '        android:clipToPadding="false" />\n'
    '    <View\n'
    '        android:id="@id/divider"\n'
    '        android:layout_gravity="bottom"\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="1dp"\n'
    '        android:visibility="gone" />\n'
    '    <View\n'
    '        android:id="@+id/codesyncNavCapsule"\n'
    '        android:layout_gravity="bottom"\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="52dp"\n'
    '        android:layout_marginStart="16dp"\n'
    '        android:layout_marginEnd="16dp"\n'
    '        android:layout_marginBottom="12dp"\n'
    '        android:background="@drawable/codesync_bottom_nav"\n'
    '        android:elevation="0dp"\n'
    '        android:translationZ="0dp"\n'
    '        android:clickable="false"\n'
    '        android:focusable="false"\n'
    '        android:importantForAccessibility="no"\n'
    '        android:clipToOutline="true"\n'
    '        android:outlineProvider="background" />\n'
    '    <ir.appp.ui.view.TabLayoutWrapper\n'
    '        android:id="@id/tabLayout"\n'
    '        android:layout_gravity="bottom"\n'
    '        android:layout_width="match_parent"\n'
    '        android:layout_height="52dp"\n'
    '        android:layout_marginStart="16dp"\n'
    '        android:layout_marginEnd="16dp"\n'
    '        android:layout_marginBottom="12dp"\n'
    '        android:background="@drawable/codesync_bottom_nav_clip"\n'
    '        android:elevation="0dp"\n'
    '        android:translationZ="0dp"\n'
    '        android:clipToOutline="true"\n'
    '        android:outlineProvider="background"\n'
    '        android:clipChildren="true"\n'
    '        android:hapticFeedbackEnabled="true"\n'
    '        android:clipToPadding="true"\n'
    '        android:paddingStart="2dp"\n'
    '        android:paddingEnd="2dp"\n'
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
    '</FrameLayout>\n'
)
for main_tabs in main_tab_layouts:
    main_tabs.write_text(main_tabs_xml, encoding="utf-8")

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
    '            android:textSize="10sp"\n'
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




def patch_main_tab_background():
    matches = [
        folder / "ir" / "resaneh1" / "iptv" / "activity" / "MainTabFragment.smali"
        for folder in root.glob("smali*")
        if (folder / "ir" / "resaneh1" / "iptv" / "activity" / "MainTabFragment.smali").is_file()
    ]
    if len(matches) != 1:
        raise RuntimeError("MainTabFragment Smali class is missing or ambiguous")
    path = matches[0]
    source = path.read_text(encoding="utf-8")
    method_start = source.find(".method private setupViewPager()V")
    if method_start < 0:
        raise RuntimeError("MainTabFragment setupViewPager method was not found")
    method_end = source.find(".end method", method_start)
    if method_end < 0:
        raise RuntimeError("MainTabFragment setupViewPager method end was not found")
    method = source[method_start:method_end]
    background_call = "    invoke-virtual {v1, v2}, Landroid/view/View;->setBackgroundColor(I)V"
    if background_call in method:
        method = method.replace(background_call, "    nop    # Preserve the rounded drawable background from XML", 1)
        source = source[:method_start] + method + source[method_end:]
        path.write_text(source, encoding="utf-8")
    elif "Landroid/view/View;->setBackgroundColor(I)V" in method:
        raise RuntimeError("Unexpected TabLayout background override was found")
    if "Landroid/view/View;->setBackgroundColor(I)V" in method:
        raise RuntimeError("TabLayout still overrides the rounded background")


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


def patch_profile_code_rain():
    matches = [
        folder / "org" / "rbmain" / "ui" / "ProfileActivity$TopView.smali"
        for folder in root.glob("smali*")
        if (folder / "org" / "rbmain" / "ui" / "ProfileActivity$TopView.smali").is_file()
    ]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one profile top background view, found {len(matches)}")
    path = matches[0]
    source = path.read_text(encoding="utf-8")
    field = ".field private codesyncRainPaint:Landroid/graphics/Paint;"
    if field not in source:
        first_method = source.find(".method ")
        if first_method < 0:
            raise RuntimeError("Profile top background class has no methods")
        source = source[:first_method] + field + "\n\n" + source[first_method:]
    method_match = re.search(r"(?m)^\.method protected onDraw\(Landroid/graphics/Canvas;\)V\n", source)
    if not method_match:
        raise RuntimeError("Profile top background onDraw method was not found")
    method_end = source.find(".end method", method_match.end())
    if method_end < 0:
        raise RuntimeError("Profile top background onDraw method end was not found")
    method = source[method_match.start():method_end]
    call = "    invoke-direct/range {p0 .. p1}, Lorg/rbmain/ui/ProfileActivity$TopView;->drawCodeSyncRain(Landroid/graphics/Canvas;)V"
    if "drawCodeSyncRain(Landroid/graphics/Canvas;)V" not in method:
        return_positions = [match.start() for match in re.finditer(r"(?m)^\s*return-void\s*$", method)]
        if not return_positions:
            raise RuntimeError("Profile top background onDraw exit was not found")
        insert_at = return_positions[-1]
        method = method[:insert_at] + call + "\n" + method[insert_at:]
        source = source[:method_match.start()] + method + source[method_end:]
    if "private drawCodeSyncRain(Landroid/graphics/Canvas;)V" not in source:
        rain_method = r"""
.method private drawCodeSyncRain(Landroid/graphics/Canvas;)V
    .locals 15

    iget-object v0, p0, Lorg/rbmain/ui/ProfileActivity$TopView;->codesyncRainPaint:Landroid/graphics/Paint;
    if-nez v0, :codesync_rain_paint_ready

    new-instance v0, Landroid/graphics/Paint;
    const/4 v1, 0x3
    invoke-direct {v0, v1}, Landroid/graphics/Paint;-><init>(I)V

    const v1, 0x9900d9a6
    invoke-virtual {v0, v1}, Landroid/graphics/Paint;->setColor(I)V

    const/high16 v1, 0x41100000
    invoke-static {v1}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v1
    int-to-float v1, v1
    invoke-virtual {v0, v1}, Landroid/graphics/Paint;->setTextSize(F)V

    sget-object v2, Landroid/graphics/Typeface;->MONOSPACE:Landroid/graphics/Typeface;
    invoke-virtual {v0, v2}, Landroid/graphics/Paint;->setTypeface(Landroid/graphics/Typeface;)Landroid/graphics/Typeface;

    const/high16 v1, 0x40800000
    invoke-static {v1}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v1
    int-to-float v1, v1
    const/4 v2, 0x0
    const/4 v3, 0x0
    const v4, 0x5500d9a6
    invoke-virtual {v0, v1, v2, v3, v4}, Landroid/graphics/Paint;->setShadowLayer(FFFI)V

    iput-object v0, p0, Lorg/rbmain/ui/ProfileActivity$TopView;->codesyncRainPaint:Landroid/graphics/Paint;

    :codesync_rain_paint_ready
    invoke-virtual {p0}, Landroid/view/View;->getWidth()I
    move-result v2
    invoke-virtual {p0}, Landroid/view/View;->getHeight()I
    move-result v3
    if-lez v2, :codesync_rain_return
    if-lez v3, :codesync_rain_return

    const/high16 v4, 0x41c00000
    invoke-static {v4}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v4

    const/high16 v5, 0x41b00000
    invoke-static {v5}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v5
    if-lez v4, :codesync_rain_return
    if-lez v5, :codesync_rain_return

    div-int v6, v2, v4
    add-int/lit8 v6, v6, 0x1
    add-int v1, v3, v5
    div-int v3, v3, v5
    add-int/lit8 v3, v3, 0x2

    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J
    move-result-wide v8
    const-wide/16 v10, 0xb4
    div-long/2addr v8, v10
    long-to-int v7, v8
    move-object/from16 v8, p1

    invoke-virtual {v8}, Landroid/graphics/Canvas;->save()I
    const/4 v9, 0x0
    const/high16 v10, 0x41f00000
    invoke-static {v10}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v10
    int-to-float v10, v10
    move v11, v2
    int-to-float v11, v11
    const/high16 v12, 0x42e80000
    invoke-static {v12}, Lorg/rbmain/messenger/AndroidUtilities;->dp(F)I
    move-result v12
    int-to-float v12, v12
    invoke-virtual/range {v8 .. v12}, Landroid/graphics/Canvas;->clipRect(FFFF)Z

    const-string v2, "01{}[]<>/;:=+-*#"

    const/4 v12, 0x0
    :codesync_rain_column
    if-ge v12, v6, :codesync_rain_finish

    mul-int v10, v12, v4
    int-to-float v10, v10

    const/4 v13, 0x0
    :codesync_rain_row
    if-ge v13, v3, :codesync_rain_next_column

    mul-int v14, v13, v5
    add-int/2addr v14, v7
    mul-int/lit8 v11, v12, 0xd
    add-int/2addr v14, v11
    rem-int v14, v14, v1
    sub-int/2addr v14, v5
    int-to-float v14, v14

    add-int v11, v12, v13
    add-int/2addr v11, v7
    and-int/lit8 v11, v11, 0xf
    invoke-virtual {v2, v11}, Ljava/lang/String;->charAt(I)C
    move-result v11
    invoke-static {v11}, Ljava/lang/String;->valueOf(C)Ljava/lang/String;
    move-result-object v11

    invoke-virtual {v8, v11, v10, v14, v0}, Landroid/graphics/Canvas;->drawText(Ljava/lang/String;FFLandroid/graphics/Paint;)V

    add-int/lit8 v13, v13, 0x1
    goto :codesync_rain_row

    :codesync_rain_next_column
    add-int/lit8 v12, v12, 0x1
    goto :codesync_rain_column

    :codesync_rain_finish
    invoke-virtual {v8}, Landroid/graphics/Canvas;->restore()V
    const-wide/16 v8, 0x78
    invoke-virtual {p0, v8, v9}, Landroid/view/View;->postInvalidateDelayed(J)V

    :codesync_rain_return
    return-void
.end method
"""
        source = source.rstrip() + "\n\n" + rain_method.strip() + "\n"
    if call not in source:
        raise RuntimeError("Profile-wide code rain hook was not inserted")
    path.write_text(source, encoding="utf-8")



def patch_fab_clear_bottom_navigation():
    dialogs_matches = [
        folder / "org" / "rbmain" / "ui" / "DialogsActivity.smali"
        for folder in root.glob("smali*")
        if (folder / "org" / "rbmain" / "ui" / "DialogsActivity.smali").is_file()
    ]
    contacts_matches = [
        folder / "org" / "rbmain" / "ui" / "ContactsActivity.smali"
        for folder in root.glob("smali*")
        if (folder / "org" / "rbmain" / "ui" / "ContactsActivity.smali").is_file()
    ]
    if len(dialogs_matches) != 1 or len(contacts_matches) != 1:
        raise RuntimeError("Dialogs or contacts FAB class is missing or ambiguous")

    # Preserve the original FAB animation and click listener. Only raise its
    # bottom-anchored container above the 52dp navigation pill (12dp margin),
    # leaving a 12dp visual gap and keeping the FAB's scroll animation intact.
    dialogs_source = dialogs_matches[0].read_text(encoding="utf-8")
    fab_method_start = dialogs_source.find(".method private synthetic lambda$createView$12(Landroid/view/View;)V")
    if fab_method_start < 0:
        raise RuntimeError("Original chat-list FAB click handler was not found")
    fab_method_end = dialogs_source.find(".end method", fab_method_start)
    if fab_method_end < 0:
        raise RuntimeError("Original chat-list FAB click handler end was not found")
    fab_method = dialogs_source[fab_method_start:fab_method_end]
    if "ContactsActivity" not in fab_method or "presentFragment" not in fab_method:
        raise RuntimeError("Original chat-list FAB navigation route is incomplete")

    create_start = dialogs_source.find(".method public createView(Landroid/content/Context;)Landroid/view/View;")
    if create_start < 0:
        raise RuntimeError("DialogsActivity createView method was not found")
    create_end = dialogs_source.find(".end method", create_start)
    if create_end < 0:
        raise RuntimeError("DialogsActivity createView method end was not found")
    create_method = dialogs_source[create_start:create_end]

    old_fab_bottom_margin = (
        "    const/high16 v36, 0x41600000    # 14.0f\\n"
        "\\n"
        "    invoke-static/range {v30 .. v36}, Lorg/rbmain/ui/Components/LayoutHelper;->createFrame(IIIFFFF)Landroid/widget/FrameLayout$LayoutParams;"
    )
    new_fab_bottom_margin = (
        "    const/high16 v36, 0x42980000    # 76.0f\\n"
        "\\n"
        "    invoke-static/range {v30 .. v36}, Lorg/rbmain/ui/Components/LayoutHelper;->createFrame(IIIFFFF)Landroid/widget/FrameLayout$LayoutParams;"
    )
    if create_method.count(old_fab_bottom_margin) != 1:
        raise RuntimeError("Expected the original 14dp chat-list FAB bottom margin exactly once")
    create_method = create_method.replace(old_fab_bottom_margin, new_fab_bottom_margin, 1)
    dialogs_source = dialogs_source[:create_start] + create_method + dialogs_source[create_end:]
    dialogs_matches[0].write_text(dialogs_source, encoding="utf-8")

    contacts_source = contacts_matches[0].read_text(encoding="utf-8")
    if ".method private hideFloatingButton(Z)V" not in contacts_source:
        raise RuntimeError("Original contacts FAB animation method was not found")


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
patch_profile_code_rain()
patch_fab_clear_bottom_navigation()
patch_main_tab_background()
patch_login_logo_loading()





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

profile_rain = next((folder / "org" / "rbmain" / "ui" / "ProfileActivity$TopView.smali" for folder in root.glob("smali*") if (folder / "org" / "rbmain" / "ui" / "ProfileActivity$TopView.smali").is_file()), None)
if profile_rain is None:
    raise RuntimeError("Profile header background view was not found")
profile_rain_source = profile_rain.read_text(encoding="utf-8")
if "drawCodeSyncRain(Landroid/graphics/Canvas;)V" not in profile_rain_source or "codesyncRainPaint" not in profile_rain_source or "clipRect(FFFF)Z" not in profile_rain_source or "Canvas;->restore()V" not in profile_rain_source:
    raise RuntimeError("Avatar-header-only code rain validation failed")


main_tab_layout = (res / "layout" / "main_tab_fragment.xml")
main_tab_layout_source = main_tab_layout.read_text(encoding="utf-8")
for required_layout_token in (
    'android:layout_height="match_parent"',
    'android:layout_height="52dp"',
    'android:id="@id/divider"',
    'android:id="@+id/codesyncNavCapsule"',
    '@drawable/codesync_bottom_nav_clip',
):
    if required_layout_token == 'android:layout_height="match_parent"':
        fragment_block = main_tab_layout_source.split('android:id="@id/fragmentContrainer"', 1)[1].split("/>", 1)[0]
        if 'android:layout_marginBottom=' in fragment_block:
            raise RuntimeError("Chat list still reserves a blank strip below the floating navigation")
    if required_layout_token not in main_tab_layout_source:
        raise RuntimeError(f"Main tab layout contract missing: {required_layout_token}")

main_tab_smali = next((folder / "ir" / "resaneh1" / "iptv" / "activity" / "MainTabFragment.smali" for folder in root.glob("smali*") if (folder / "ir" / "resaneh1" / "iptv" / "activity" / "MainTabFragment.smali").is_file()), None)
if main_tab_smali is None:
    raise RuntimeError("MainTabFragment validation target missing")
main_tab_source = main_tab_smali.read_text(encoding="utf-8")
setup_start = main_tab_source.find(".method private setupViewPager()V")
setup_end = main_tab_source.find(".end method", setup_start)
if setup_start < 0 or setup_end < 0 or "Landroid/view/View;->setBackgroundColor(I)V" in main_tab_source[setup_start:setup_end]:
    raise RuntimeError("Main tabs would overwrite their rounded pill background")

# All five original top-level destinations must remain wired in the stock MainTabFragment.
required_tab_routes = (
    "getServiceFragmentNew()Lir/resaneh1/iptv/fragment/HomePageActivityNew;",
    "getVodFragment()Lir/resaneh1/iptv/fragment/HomeVodFragment;",
    "getDialogActivity()Lorg/rbmain/ui/DialogsActivity;",
    "replaceRubinoFragment()V",
    "getExploreFragment(Lir/resaneh1/iptv/model/ExploreDataInLink;)Lir/resaneh1/iptv/fragment/rubino/RubinoPostGridActivity;",
)
for route in required_tab_routes:
    if route not in main_tab_source:
        raise RuntimeError(f"Original tab navigation route missing: {route}")
if "TabLayout;->addOnTabSelectedListener(Lcom/google/android/material/tabs/TabLayout$OnTabSelectedListener;)V" not in main_tab_source:
    raise RuntimeError("MainTabFragment tab selection listener is missing")

dialogs_smali = next((folder / "org" / "rbmain" / "ui" / "DialogsActivity.smali" for folder in root.glob("smali*") if (folder / "org" / "rbmain" / "ui" / "DialogsActivity.smali").is_file()), None)
if dialogs_smali is None:
    raise RuntimeError("DialogsActivity validation target missing")
dialogs_source = dialogs_smali.read_text(encoding="utf-8")
if "lambda$createView$12(Landroid/view/View;)V" not in dialogs_source:
    raise RuntimeError("Original chat-list FAB click handler was lost")
fab_click_start = dialogs_source.find(".method private synthetic lambda$createView$12(Landroid/view/View;)V")
if fab_click_start < 0 or "presentFragment" not in dialogs_source[fab_click_start:dialogs_source.find(".end method", fab_click_start)]:
    raise RuntimeError("Chat-list FAB click navigation route validation failed")

if PACKAGE_NEW not in manifest_path.read_text(encoding="utf-8"):
    raise RuntimeError("CodeSync Android package identifier validation failed")
if PACKAGE_OLD in manifest_path.read_text(encoding="utf-8"):
    raise RuntimeError("Original Android package identifier remains in the manifest")
if not (assets / "day.attheme").is_file() or not (assets / "night.attheme").is_file():
    raise RuntimeError("CodeSync day/night themes are missing")

def read_attheme_colors(path):
    parsed = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        try:
            parsed[key] = int(value.strip())
        except ValueError:
            continue
    return parsed

day_colors = read_attheme_colors(assets / "day.attheme")
night_colors = read_attheme_colors(assets / "night.attheme")
for key, expected in {
    "windowBackgroundWhite": "#FFFFFF",
    "windowBackgroundWhiteBlackText": "#17212B",
    "actionBarDefault": "#FFFFFF",
    "chat_wallpaper": "#F4F7F9",
    "chat_outBubble": "#DDF5E8",
}.items():
    if day_colors.get(key) != to_signed_argb(expected):
        raise RuntimeError(f"Light theme validation failed for {key}")
for key, expected in {
    "windowBackgroundWhite": BG,
    "windowBackgroundWhiteBlackText": TEXT,
    "actionBarDefault": SURFACE,
    "chat_wallpaper": BG,
}.items():
    if night_colors.get(key) != to_signed_argb(expected):
        raise RuntimeError(f"Dark theme regression detected for {key}")





print("CodeSync transformation and visible-brand validation completed")
print("App identity: CodeSync / کدسینک")
print("Developer palette: midnight navy, slate surfaces, neon mint, terminal blue")
# Regression fixes: bounded profile-header rain, rounded tabs, and original FAB click flow.
