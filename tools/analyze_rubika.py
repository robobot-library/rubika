#!/usr/bin/env python3
import argparse, collections, hashlib, json, re, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

URL_RE = re.compile(r"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+", re.I)
DOMAIN_RE = re.compile(r"(?<![@\w-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,}(?![\w-])")
RETROFIT_RE = re.compile(r'@\s*(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s*\(\s*["\']([^"\']*)', re.I)
BASE_URL_RE = re.compile(r'(?:baseUrl|BASE_URL|API_URL|apiBaseUrl)\s*(?:\(\s*)?["\'](https?://[^"\']+)', re.I)
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
TEXT_SUFFIXES = {".java", ".kt", ".xml", ".json", ".txt", ".properties", ".smali", ".html", ".js", ".cfg", ".conf"}

def safe_url(raw):
    raw = raw.rstrip(".,;:)]}'" + chr(92) + '"')
    try:
        p = urlsplit(raw)
        host = p.hostname or ""
        return f"{p.scheme.lower()}://{host.lower()}{p.path or '/'}" if host else None
    except Exception:
        return None

def iter_text_files(root):
    if not root.exists():
        return
    for p in root.rglob("*"):
        if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
            try:
                if p.stat().st_size <= 4_000_000:
                    yield p, p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

def parse_manifest(path):
    result = {"package": None, "version_name": None, "version_code": None, "min_sdk": None,
              "target_sdk": None, "permissions": [], "components": [], "application_attributes": {}}
    if not path.exists():
        return result
    try:
        root = ET.parse(path).getroot()
    except Exception as exc:
        result["parse_error"] = str(exc)
        return result
    result.update(package=root.attrib.get("package"),
                  version_name=root.attrib.get(ANDROID_NS + "versionName"),
                  version_code=root.attrib.get(ANDROID_NS + "versionCode"))
    uses = root.find("uses-sdk")
    if uses is not None:
        result["min_sdk"] = uses.attrib.get(ANDROID_NS + "minSdkVersion")
        result["target_sdk"] = uses.attrib.get(ANDROID_NS + "targetSdkVersion")
    result["permissions"] = sorted({e.attrib.get(ANDROID_NS + "name", "")
        for e in root.findall("uses-permission") + root.findall("uses-permission-sdk-23")
        if e.attrib.get(ANDROID_NS + "name")})
    app = root.find("application")
    if app is not None:
        for key in ("name", "usesCleartextTraffic", "networkSecurityConfig", "debuggable",
                    "allowBackup", "supportsRtl", "extractNativeLibs"):
            value = app.attrib.get(ANDROID_NS + key)
            if value is not None:
                result["application_attributes"][key] = value
        for tag in ("activity", "activity-alias", "service", "receiver", "provider"):
            for item in app.findall(tag):
                name = item.attrib.get(ANDROID_NS + "name")
                if name:
                    result["components"].append({"type": tag, "name": name,
                        "exported": item.attrib.get(ANDROID_NS + "exported"),
                        "permission": item.attrib.get(ANDROID_NS + "permission")})
    return result

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk", required=True); ap.add_argument("--jadx", required=True)
    ap.add_argument("--decoded", required=True); ap.add_argument("--out", required=True)
    args = ap.parse_args()
    apk, jadx, decoded, out = map(Path, (args.apk, args.jadx, args.decoded, args.out))
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(apk) as zf:
        names = zf.namelist()
    dex_files = sorted(n for n in names if re.fullmatch(r"classes\d*\.dex", Path(n).name))
    native_libs = sorted(n for n in names if n.startswith("lib/") and n.endswith(".so"))
    cert_entries = sorted(n for n in names if n.startswith("META-INF/") and n.endswith((".RSA", ".DSA", ".EC")))
    manifest = parse_manifest(decoded / "AndroidManifest.xml")
    domains, urls, api_calls, base_urls, libraries = (collections.defaultdict(set) for _ in range(5))
    package_counts = collections.Counter()
    scanned_files = 0
    patterns = {
        "OkHttp": r"okhttp3?|okio", "Retrofit": r"retrofit2",
        "Volley": r"com\.android\.volley", "gRPC": r"io\.grpc|grpc",
        "WebSocket": r"WebSocket|websocket", "Socket.IO": r"socket\.io|socketio",
        "MQTT": r"mqtt", "Firebase": r"com\.google\.firebase|firebase",
        "Cronet": r"org\.chromium\.net|Cronet", "Ktor": r"io\.ktor",
        "Protocol Buffers": r"com\.google\.protobuf|protobuf"
    }
    for root_name, root in (("jadx", jadx), ("apktool", decoded)):
        for path, body in iter_text_files(root):
            scanned_files += 1
            rel = str(path.relative_to(root)).replace("\\", "/")
            for m in URL_RE.finditer(body):
                value = safe_url(m.group(0))
                if value:
                    urls[value].add(f"{root_name}/{rel}")
                    domains[urlsplit(value).hostname.lower()].add(f"{root_name}/{rel}")
            for m in DOMAIN_RE.finditer(body):
                host = m.group(0).lower().rstrip(".")
                if not host.endswith((".png", ".jpg", ".jpeg", ".webp", ".xml", ".json", ".java", ".kt")):
                    domains[host].add(f"{root_name}/{rel}")
            for m in RETROFIT_RE.finditer(body):
                method, endpoint = m.group(1).upper(), m.group(2).strip()
                if endpoint and not re.search(r"token|secret|password|key|session", endpoint, re.I):
                    api_calls[f"{method} {endpoint}"].add(f"{root_name}/{rel}")
            for m in BASE_URL_RE.finditer(body):
                value = safe_url(m.group(1))
                if value: base_urls[value].add(f"{root_name}/{rel}")
            for name, pattern in patterns.items():
                if re.search(pattern, body, re.I): libraries[name].add(f"{root_name}/{rel}")
            if root_name == "jadx" and path.suffix.lower() in {".java", ".kt"}:
                pkg = re.search(r"^\s*package\s+([\w.]+)", body, re.M)
                if pkg: package_counts[pkg.group(1)] += 1
    report = {
        "apk": apk.name, "size_bytes": apk.stat().st_size,
        "sha256": hashlib.sha256(apk.read_bytes()).hexdigest(),
        "archive": {"entries": len(names), "dex_files": dex_files,
                    "native_libraries": native_libs, "signing_metadata_files": cert_entries},
        "manifest": manifest,
        "domains": [{"host": k, "references": sorted(v)[:20]} for k, v in sorted(domains.items())],
        "urls_without_query": [{"url": k, "references": sorted(v)[:20]} for k, v in sorted(urls.items())],
        "base_urls": [{"url": k, "references": sorted(v)} for k, v in sorted(base_urls.items())],
        "annotated_api_calls": [{"call": k, "references": sorted(v)} for k, v in sorted(api_calls.items())],
        "network_libraries": [{"library": k, "references": sorted(v)[:10]} for k, v in sorted(libraries.items())],
        "top_java_packages": [{"package": k, "source_files": v} for k, v in package_counts.most_common(100)],
        "scanned_text_files": scanned_files,
        "limitations": [
            "Static analysis identifies strings and code references, not proof of actual runtime traffic.",
            "Dynamic URLs, encrypted configuration, native code and server-selected endpoints may need runtime observation.",
            "HTTP methods and paths are listed only when recognized from static annotations or literals.",
            "Query strings and credential-like values are excluded from the report."
        ]
    }
    (out / "rubika_static_analysis.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Rubika 4.0.5 — Static APK Analysis", "",
        f"- APK: {apk.name}", f"- Size: {apk.stat().st_size:,} bytes",
        f"- SHA-256: {report['sha256']}", f"- Decompiled text files scanned: {scanned_files}",
        f"- DEX files: {', '.join(dex_files) if dex_files else 'none detected'}",
        f"- Native libraries: {len(native_libs)}", "",
        "> Static evidence only: a host string in the binary does not prove it is contacted in every session.",
        "", "## Manifest / app configuration", "",
        f"- Package: {manifest.get('package')}",
        f"- Version: {manifest.get('version_name')} (code {manifest.get('version_code')})",
        f"- minSdk: {manifest.get('min_sdk')}; targetSdk: {manifest.get('target_sdk')}",
        f"- Application attributes: {json.dumps(manifest.get('application_attributes', {}), ensure_ascii=False)}",
        "", "### Permissions", ""]
    lines += [f"- {p}" for p in manifest.get("permissions", [])] or ["- No permissions parsed"]
    lines += ["", "### Components", ""]
    lines += [f"- {c['type']}: {c['name']} — exported: {c['exported']}" for c in manifest.get("components", [])] or ["- No components parsed"]
    for title, key, field in [
        ("Server domains and hostnames", "domains", "host"),
        ("URL references (query strings removed)", "urls_without_query", "url"),
        ("Base URL candidates", "base_urls", "url"),
        ("API method/path annotations", "annotated_api_calls", "call"),
        ("Network / serialization libraries", "network_libraries", "library")]:
        lines += ["", f"## {title}", ""]
        lines += [f"- {x[field]}" for x in report[key]] or ["- None detected"]
    lines += ["", "## Main Java/Kotlin packages", ""]
    lines += [f"- {p['package']} — {p['source_files']} source files" for p in report["top_java_packages"][:50]] or ["- None found"]
    lines += ["", "## Limitations", ""] + [f"- {x}" for x in report["limitations"]]
    lines += ["", "Next step for confirmation: inspect traffic from an authorized test device/session and compare observed hosts, methods, headers and timing with these static findings. Never include account tokens, session cookies or private keys in the report.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Reports written: {out}")

if __name__ == "__main__":
    main()
