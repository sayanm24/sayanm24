"""Sync the LEANFLOW project card with the latest release in sayanm24/Leanflow.

Reads the Leanflow README (version badge + headline "NN% less" figure, falls back to
.claude-plugin/plugin.json for the version), then rewrites:
  - assets/project-leanflow.svg : version pill (id="lf-ver*") and savings chip (id="lf-save")
  - README.md                  : cache-buster ?v=<version> on the card image
Exits quietly when nothing changed.
"""
import json, re, sys, urllib.request
from pathlib import Path

REPO = "sayanm24/Leanflow"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
CARD = Path("assets/project-leanflow.svg")
README = Path("README.md")


def get(path):
    try:
        with urllib.request.urlopen(RAW + path, timeout=20) as r:
            return r.read().decode("utf-8")
    except Exception as e:
        print(f"warn: could not fetch {path}: {e}")
        return ""


readme = get("README.md")
version = None
m = re.search(r"badge/version-([0-9][0-9A-Za-z.\-]*?)-[a-z]", readme)
if m:
    version = m.group(1).replace("--", "-")
if not version:
    try:
        version = json.loads(get(".claude-plugin/plugin.json"))["version"]
    except Exception:
        pass
if not version:
    sys.exit("error: no version found in Leanflow README or plugin.json")

saving = None
m = re.search(r"\*\*(\d{1,2})% less\*\*", readme)
if m:
    saving = m.group(1)

print(f"Leanflow version={version} saving={saving}%")

svg = CARD.read_text(encoding="utf-8")
label = f"v{version}"
w = 6 * len(label) + 18          # Space Mono 10px ≈ 6px per char + padding
x = 318 - w                      # right edge sits 8px left of the LIVE pill
svg = re.sub(r'(<rect id="lf-ver-bg" x=")[0-9.]+(" y="14" width=")[0-9.]+',
             rf"\g<1>{x}\g<2>{w}", svg)
svg = re.sub(r'(<text id="lf-ver" x=")[0-9.]+(")', rf"\g<1>{x + w / 2:.1f}\g<2>", svg)
svg = re.sub(r'(<text id="lf-ver"[^>]*>)[^<]*(</text>)', rf"\g<1>{label}\g<2>", svg)
if saving:
    svg = re.sub(r'(<text [^>]*id="lf-save"[^>]*>)[^<]*(</text>)', rf"\g<1>-{saving}% tokens\g<2>", svg)
CARD.write_text(svg, encoding="utf-8")

md = README.read_text(encoding="utf-8")
md = re.sub(r"(project-leanflow\.svg\?v=)[^\"' )]+", rf"\g<1>{version}", md)
README.write_text(md, encoding="utf-8")
