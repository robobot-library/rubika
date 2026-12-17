#!/usr/bin/env python3
"""Apply a coordinated CodeSync icon family without touching UI behaviour."""
from __future__ import annotations
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from statistics import median
from PIL import Image, ImageDraw

ICONS = {
    "ic_chat_fill": ("chat", "fill"),
    "ic_chat_outline": ("chat", "outline"),
    "ic_contact_fill": ("contact", "fill"),
    "ic_contact_outline": ("contact", "outline"),
    "ic_call_fill": ("call", "fill"),
    "ic_call_outline": ("call", "outline"),
    "ic_setting_fill": ("settings", "fill"),
    "ic_setting_outline": ("settings", "outline"),
    "ic_setting_white": ("settings", "outline"),
    "ic_search_small": ("search", "outline"),
    "ic_tab_chat": ("chat", "outline"),
    "call": ("call", "outline"),
    "send": ("send", "outline"),
    "send_plane_24": ("send", "outline"),
    "msg_contact": ("contact", "outline"),
    "msg_search": ("search", "outline"),
    "msg_send": ("send", "outline"),
    "menu_chats": ("chat", "outline"),
    "menu_contacts": ("contact", "outline"),
    "menu_calls": ("call", "outline"),
    "menu_groups": ("groups", "outline"),
    "menu_settings": ("settings", "outline"),
    "menu_search": ("search", "outline"),
    "menu_notifications": ("bell", "outline"),
    "menu_saved": ("bookmark", "outline"),
    "menu_privacy": ("shield", "outline"),
    "menu_help": ("help", "outline"),
    "attach_audio": ("audio", "outline"),
    "attach_contact": ("contact", "outline"),
    "attach_file": ("file", "outline"),
    "attach_gallery": ("gallery", "outline"),
    "attach_location": ("location", "outline"),
    "attach_polls": ("polls", "outline"),
    "attach_video": ("video", "outline"),
}
BASE, SUPERSAMPLE = 120, 5

def _scaled(points):
    return [(int(round(x * SUPERSAMPLE)), int(round(y * SUPERSAMPLE))) for x, y in points]

def _width(value):
    return max(2, int(round(value * SUPERSAMPLE)))

def line(draw, points, color, width=8):
    pts = _scaled(points)
    w = _width(width)
    draw.line(pts, fill=color, width=w, joint="curve")
    radius = w // 2
    for x, y in (pts[0], pts[-1]):
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)

def rounded_rect(draw, box, radius, color, width=8, fill=None):
    x1, y1, x2, y2 = [int(round(v * SUPERSAMPLE)) for v in box]
    draw.rounded_rectangle((x1, y1, x2, y2), radius=int(round(radius * SUPERSAMPLE)),
                           outline=color if fill is None else None, width=_width(width), fill=fill)

def ellipse(draw, box, color, width=8, fill=None):
    x1, y1, x2, y2 = [int(round(v * SUPERSAMPLE)) for v in box]
    draw.ellipse((x1, y1, x2, y2), outline=color if fill is None else None,
                 width=_width(width), fill=fill)

def arc(draw, box, start, end, color, width=8):
    x1, y1, x2, y2 = [int(round(v * SUPERSAMPLE)) for v in box]
    w = _width(width)
    draw.arc((x1, y1, x2, y2), start=start, end=end, fill=color, width=w)
    radius = w // 2
    cx, cy = (x1+x2)//2, (y1+y2)//2
    rx, ry = (x2-x1)//2, (y2-y1)//2
    for deg in (start, end):
        rad = math.radians(deg)
        px, py = int(cx + rx*math.cos(rad)), int(cy + ry*math.sin(rad))
        draw.ellipse((px-radius, py-radius, px+radius, py+radius), fill=color)

def dot(draw, center, radius, color):
    x, y = [int(round(v * SUPERSAMPLE)) for v in center]
    r = int(round(radius * SUPERSAMPLE))
    draw.ellipse((x-r, y-r, x+r, y+r), fill=color)

def polygon(draw, points, color):
    draw.polygon(_scaled(points), fill=color)

def draw_icon(symbol, state, primary, accent, width=BASE, height=BASE):
    canvas = Image.new("RGBA", (BASE*SUPERSAMPLE, BASE*SUPERSAMPLE), (0,0,0,0))
    d = ImageDraw.Draw(canvas)
    fill_mode = state == "fill"
    main = accent if fill_mode else primary
    detail = primary if fill_mode else accent
    thin = 7.5
    if symbol == "chat":
        if fill_mode:
            rounded_rect(d,(24,27,96,81),13,accent,fill=accent)
            polygon(d,[(39,78),(34,96),(58,80)],accent)
            for x in (45,60,75): dot(d,(x,54),3.1,primary)
        else:
            rounded_rect(d,(24,27,96,81),13,primary,width=thin)
            line(d,[(43,80),(35,96),(58,80)],primary,thin)
            for x in (45,60,75): dot(d,(x,54),2.8,detail if x==60 else primary)
            dot(d,(91,30),4,detail)
    elif symbol == "contact":
        ellipse(d,(46,20,74,48),main,width=thin,fill=accent if fill_mode else None)
        if fill_mode:
            rounded_rect(d,(30,59,90,95),18,accent,fill=accent)
            rounded_rect(d,(43,68,77,89),9,primary,fill=primary)
        else:
            arc(d,(28,48,92,102),195,345,primary,thin)
            dot(d,(78,70),3,detail)
    elif symbol == "groups":
        ellipse(d,(27,26,54,53),primary,width=thin)
        ellipse(d,(68,28,91,51),detail,width=thin)
        arc(d,(17,51,65,98),195,345,primary,thin)
        arc(d,(57,52,103,95),195,345,detail,thin)
    elif symbol == "call":
        line(d,[(38,27),(31,40),(36,58),(51,77),(70,87),(84,78)],main,12 if fill_mode else 9)
        line(d,[(35,31),(47,26),(58,35),(54,45),(46,49)],detail,7)
        line(d,[(61,68),(70,63),(82,72),(77,83)],detail,7)
    elif symbol == "settings":
        ellipse(d,(39,39,81,81),main,width=thin,fill=accent if fill_mode else None)
        for deg in range(0,360,45):
            rad=math.radians(deg)
            x1,y1=60+22*math.cos(rad),60+22*math.sin(rad)
            x2,y2=60+34*math.cos(rad),60+34*math.sin(rad)
            line(d,[(x1,y1),(x2,y2)],detail if deg in (45,225) else main,8.5)
        rounded_rect(d,(50,50,70,70),5,detail,width=6)
        line(d,[(55,60),(59,55),(59,65)],detail,5)
        line(d,[(65,60),(61,55),(61,65)],detail,5)
    elif symbol == "search":
        ellipse(d,(25,23,73,71),primary,width=thin)
        line(d,[(67,67),(96,96)],primary,10)
        dot(d,(49,47),3,detail)
    elif symbol == "send":
        line(d,[(18,59),(103,20),(77,102),(60,68),(18,59)],primary,thin)
        line(d,[(60,68),(103,20)],detail,8)
        line(d,[(60,68),(51,86)],(96,165,250,255),6)
    elif symbol == "file":
        line(d,[(36,22),(68,22),(86,40),(86,98),(36,98),(36,22)],primary,thin)
        line(d,[(68,22),(68,41),(86,41)],detail,thin)
        line(d,[(48,59),(74,59)],primary,6)
        line(d,[(48,73),(74,73)],primary,6)
        line(d,[(48,87),(65,87)],detail,6)
    elif symbol == "gallery":
        rounded_rect(d,(22,27,98,91),10,primary,width=thin)
        ellipse(d,(70,39,84,53),detail,width=6)
        line(d,[(30,82),(50,59),(66,74),(78,62),(91,82)],primary,thin)
    elif symbol == "audio":
        arc(d,(27,19,93,91),190,350,primary,9)
        rounded_rect(d,(24,56,42,84),7,primary,fill=primary)
        rounded_rect(d,(78,56,96,84),7,primary,fill=primary)
        line(d,[(42,86),(55,93),(67,93)],detail,6)
    elif symbol == "location":
        arc(d,(31,18,89,80),180,360,detail,6)
        line(d,[(32,49),(60,101),(88,49)],primary,thin)
        ellipse(d,(40,22,80,62),primary,width=thin)
        ellipse(d,(52,34,68,50),detail,width=6)
    elif symbol == "polls":
        rounded_rect(d,(24,20,96,100),10,primary,width=thin)
        line(d,[(38,83),(82,83)],primary,6)
        line(d,[(43,77),(43,61)],detail,9)
        line(d,[(60,77),(60,43)],primary,9)
        line(d,[(77,77),(77,31)],(96,165,250,255),9)
    elif symbol == "video":
        rounded_rect(d,(30,20,90,100),7,primary,width=thin)
        line(d,[(43,21),(43,99)],detail,5)
        line(d,[(77,21),(77,99)],detail,5)
        for y in (32,48,64,80,92):
            rounded_rect(d,(32,y-3,40,y+3),2,primary,fill=primary)
            rounded_rect(d,(80,y-3,88,y+3),2,primary,fill=primary)
    elif symbol == "bell":
        arc(d,(34,19,86,82),190,350,primary,thin)
        line(d,[(34,47),(34,78),(86,78),(86,47)],primary,thin)
        line(d,[(27,79),(93,79)],primary,thin)
        arc(d,(50,77,70,96),0,180,detail,6)
        dot(d,(80,27),4,detail)
    elif symbol == "bookmark":
        line(d,[(37,21),(83,21),(83,99),(60,80),(37,99),(37,21)],primary,thin)
        line(d,[(48,43),(58,54),(74,36)],detail,7)
    elif symbol == "shield":
        line(d,[(60,17),(93,31),(88,65),(60,101),(32,65),(27,31),(60,17)],primary,thin)
        rounded_rect(d,(46,53,74,78),5,detail,width=6)
        arc(d,(50,38,70,63),185,355,detail,6)
    elif symbol == "help":
        ellipse(d,(25,25,95,95),primary,width=thin)
        arc(d,(43,39,77,75),190,510,primary,thin)
        dot(d,(60,81),3.2,detail)
    else:
        raise ValueError(f"Unknown icon symbol: {symbol}")
    side=max(1,min(width,height))
    square=canvas.resize((side,side),Image.Resampling.LANCZOS)
    image=Image.new("RGBA",(max(1,width),max(1,height)),(0,0,0,0))
    image.alpha_composite(square,((width-side)//2,(height-side)//2))
    return image

def sample_palette(path: Path):
    try:
        with Image.open(path) as source:
            pixels=[p for p in source.convert("RGBA").getdata() if p[3]>170]
    except (OSError,ValueError):
        pixels=[]
    if not pixels:
        return (234,242,255,255),(0,217,166,255)
    sample=pixels[::max(1,len(pixels)//500)]
    luma=median(0.2126*r+0.7152*g+0.0722*b for r,g,b,_ in sample)
    if luma<130:
        return (35,52,73,255),(0,159,122,255)
    return (234,242,255,255),(0,217,166,255)

def drawable_files(res: Path):
    found=defaultdict(list)
    for folder in sorted(res.glob("drawable*")):
        if folder.is_dir():
            for path in folder.rglob("*"):
                if path.is_file(): found[path.stem].append(path)
    return found

def parse_resource_ids(root: Path):
    ids={}
    for path in root.glob("smali*/**/R$drawable.smali"):
        for line_text in path.read_text(encoding="utf-8",errors="ignore").splitlines():
            match=re.search(r"\.field\s+public\s+static\s+final\s+([A-Za-z0-9_]+):I\s*=\s*(0x[0-9a-fA-F]+)",line_text)
            if match: ids[match.group(1)]=match.group(2).lower()
    return ids

def find_references(root: Path, names):
    ids=parse_resource_ids(root)
    id_to_name={value:key for key,value in ids.items() if key in names}
    xml_pattern=re.compile(r"@(?:[A-Za-z0-9_.]+:)?drawable/("+"|".join(re.escape(n) for n in names)+r")\b")
    id_pattern=re.compile(r"(?<![A-Za-z0-9_])("+"|".join(re.escape(v) for v in sorted(id_to_name,key=len,reverse=True))+r")(?![A-Za-z0-9_])") if id_to_name else None
    symbolic_pattern=re.compile(r"R\$drawable;->("+"|".join(re.escape(n) for n in names)+r"):I")
    refs={name:{"xml":0,"smali":0,"resource_id":ids.get(name)} for name in names}
    for pattern in ("*.xml","*.smali"):
        for path in root.rglob(pattern):
            if path.name=="R$drawable.smali": continue
            try: body=path.read_text(encoding="utf-8",errors="ignore")
            except OSError: continue
            if path.suffix==".xml":
                for name in xml_pattern.findall(body): refs[name]["xml"]+=1
            else:
                for name in symbolic_pattern.findall(body): refs[name]["smali"]+=1
                if id_pattern:
                    for value in id_pattern.findall(body): refs[id_to_name[value]]["smali"]+=1
    return refs

def apply(root: Path):
    res=root/"res"
    if not res.is_dir(): raise SystemExit(f"Decoded resource folder missing: {res}")
    files=drawable_files(res)
    references=find_references(root,ICONS)
    original_ids=parse_resource_ids(root)
    public_files=list((res/"values").glob("public.xml"))
    public_before={p:p.read_bytes() for p in public_files}
    report=[]
    for name,(symbol,state) in ICONS.items():
        paths=files.get(name,[])
        pngs=[p for p in paths if p.suffix.lower()==".png"]
        xmls=[p for p in paths if p.suffix.lower()==".xml"]
        if not pngs or not (references[name]["xml"] or references[name]["smali"]): continue
        densities={p.parent.name for p in pngs}
        if len(densities)<2: continue
        mdpi=next((p for p in pngs if p.parent.name=="drawable-mdpi"),pngs[0])
        primary,accent=sample_palette(mdpi)
        updated=[]
        for path in pngs:
            try:
                with Image.open(path) as original: width,height=original.size
                draw_icon_image=draw_icon(symbol,state,primary,accent,width,height)
                draw_icon_image.save(path,format="PNG",optimize=True)
                updated.append(str(path.relative_to(root)))
            except (OSError,ValueError) as exc:
                raise RuntimeError(f"Could not update {path}: {exc}") from exc
        removed_vectors=[]
        for path in xmls:
            try: parsed=ET.parse(path).getroot()
            except (ET.ParseError,OSError): continue
            if parsed.tag.split("}")[-1]=="vector" and len(parsed):
                path.unlink()
                removed_vectors.append(str(path.relative_to(root)))
        report.append({
            "name":name,"symbol":symbol,"state":state,
            "resource_id":original_ids.get(name),
            "xml_references":references[name]["xml"],
            "smali_references":references[name]["smali"],
            "density_files_updated":updated,
            "vector_files_removed":removed_vectors,
            "primary_color":"#%02X%02X%02X"%primary[:3],
            "accent_color":"#%02X%02X%02X"%accent[:3],
        })
    if not report: raise RuntimeError("No referenced icon resources matched the safe replacement rules")
    if parse_resource_ids(root)!=original_ids: raise RuntimeError("R$drawable resource IDs changed during icon replacement")
    for path,before in public_before.items():
        if path.read_bytes()!=before: raise RuntimeError(f"Resource public IDs file was unexpectedly modified: {path}")
    output=root.parent/"codesync-icon-application.json"
    output.write_text(json.dumps({"updated_resource_count":len(report),"resources":report},ensure_ascii=False,indent=2),encoding="utf-8")
    columns,cell_w,cell_h,label_h=4,176,142,42
    rows=(len(report)+columns-1)//columns
    preview=Image.new("RGB",(columns*cell_w,rows*(cell_h+label_h)),"#101827")
    preview_draw=ImageDraw.Draw(preview)
    for index,item in enumerate(report):
        candidates=[root/value for value in item["density_files_updated"]]
        representative=next((p for p in candidates if p.parent.name=="drawable-mdpi"),candidates[0])
        with Image.open(representative) as source:
            icon=source.convert("RGBA")
            icon.thumbnail((96,96),Image.Resampling.LANCZOS)
        primary=tuple(int(item["primary_color"][i:i+2],16) for i in (1,3,5))
        dark_ink=sum(primary)/3<130
        card_color=(245,248,250,255) if dark_ink else (18,28,46,255)
        card=Image.new("RGBA",(cell_w-12,cell_h),card_color)
        card.alpha_composite(icon,((card.width-icon.width)//2,(card.height-icon.height)//2))
        x=(index%columns)*cell_w+6
        y=(index//columns)*(cell_h+label_h)+4
        preview.paste(card.convert("RGB"),(x,y))
        preview_draw.text((x+2,y+cell_h+3),item["name"][:25],fill="#EAF2FF")
    preview_path=root.parent/"codesync-icons-preview.jpg"
    preview.save(preview_path,quality=92,optimize=True)
    print(f"CODESYNC_ICONS_UPDATED={len(report)}")
    print(f"CODESYNC_ICON_PREVIEW={preview_path}")
    print(f"CODESYNC_ICON_RESOURCE_IDS_PRESERVED={len(report)}")
    print(f"CODESYNC_ICON_REPORT={output}")
    return report

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("Usage: apply_codesync_icons.py <decoded-apk-dir>")
    apply(Path(sys.argv[1]).resolve())
