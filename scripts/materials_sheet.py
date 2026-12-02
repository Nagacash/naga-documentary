#!/usr/bin/env python3
"""Materials sheet for a multi-style documentary.

Reads a shot list (JSON) and an assets folder, then sorts every needed visual
into one of three statuses:
  HAVE      - a file with the expected name already sits in the assets folder
  SUPPLY    - the user must find and upload it (real people, real archive photos)
  GENERATE  - Claude draws it with the style engine (maps, notes, stamps, 2D scenes)

Expected file name for each need: <shot_id>_<slug>.<ext>  (rename downloads to match)

Usage:
  python3 materials_sheet.py shots.json ASSETS_DIR [-o materials.md]

shots.json:
  {"shots": [
     {"id": "S03", "start": 12.4, "end": 17.0, "style": "evidence_board",
      "beat": "REVEAL_PHOTO", "text": "Gavrilo Princip stepped forward.",
      "needs": [{"slug": "princip_portrait", "desc": "Gavrilo Princip, 1914 photo",
                 "kind": "photo_person"}]}
  ]}
kind: photo_person | archive_photo | satellite | document | map | generated
Real-person and archive kinds are always SUPPLY. Everything else is GENERATE
unless a file already exists in the assets folder.
"""
import argparse, json, os, sys

SUPPLY_KINDS = {"photo_person", "archive_photo", "satellite"}
EXTS = (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".mp4", ".mp3", ".wav")


def find_existing(assets, shot_id, slug):
    prefix = f"{shot_id}_{slug}".lower()
    for name in os.listdir(assets):
        base, ext = os.path.splitext(name)
        if base.lower() == prefix and ext.lower() in EXTS:
            return name
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("shots")
    ap.add_argument("assets")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()

    with open(a.shots, encoding="utf-8") as f:
        shots = json.load(f)["shots"]
    if not os.path.isdir(a.assets):
        sys.exit(f"assets folder not found: {a.assets}")

    rows, counts = [], {"HAVE": 0, "SUPPLY": 0, "GENERATE": 0}
    for s in shots:
        for n in s.get("needs", []):
            slug = n["slug"]
            kind = n.get("kind", "generated")
            found = find_existing(a.assets, s["id"], slug)
            if found:
                status, target = "HAVE", found
            elif kind in SUPPLY_KINDS:
                status, target = "SUPPLY", f"{s['id']}_{slug}.jpg"
            else:
                status, target = "GENERATE", f"{s['id']}_{slug}.png"
            counts[status] += 1
            rows.append((status, s["id"], f"{s.get('start', 0):.1f}-{s.get('end', 0):.1f}s",
                         s.get("style", "?"), n.get("desc", slug), target))

    order = {"SUPPLY": 0, "GENERATE": 1, "HAVE": 2}
    rows.sort(key=lambda r: (order[r[0]], r[1]))
    icon = {"HAVE": "HAVE (green)", "SUPPLY": "SUPPLY (red)", "GENERATE": "GENERATE (settings)"}

    lines = [
        "# Materials sheet",
        "",
        f"Totals: {counts['SUPPLY']} to supply, {counts['GENERATE']} to generate, {counts['HAVE']} already in folder.",
        "",
        "| Status | Shot | Time | Style | What it is | Exact file name |",
        "|---|---|---|---|---|---|",
    ]
    for status, sid, t, style, desc, target in rows:
        lines.append(f"| {icon[status]} | {sid} | {t} | {style} | {desc} | `{target}` |")
    text = "\n".join(lines) + "\n"

    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {a.out}")
    print(text)


if __name__ == "__main__":
    main()
