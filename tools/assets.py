#!/usr/bin/env python3
"""Baut static/img, static/video und static/docs aus original-assets/ auf.

Bilder werden zu WebP in zwei Breiten konvertiert (cwebp), das Hero-Video
zu MP4/WebM plus Poster (ffmpeg), Dokumente bekommen URL-sichere Namen.

    python3 tools/assets.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.dirname(HERE)
ORIG = os.path.join(EXPORT, "original-assets")
STATIC = os.path.join(HERE, "static")

# Breiten je Bildtyp: (Dateiname-Muster, [Breiten], Qualitaet)
PORTRAIT_WIDTHS = [400, 800, 1200]
WIDE_WIDTHS = [1200, 2000]
LOGO_WIDTHS = [200, 400]


def slug(name):
    base, ext = os.path.splitext(name)
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^A-Za-z0-9]+", "-", base).strip("-").lower()
    return base + ext.lower()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("  FEHLER:", " ".join(cmd[:3]), r.stderr.strip()[:200])
        return False
    return True


def webp(src, dest_base, widths, quality=80):
    """Erzeugt dest_base-<w>.webp fuer jede Breite; gibt die erzeugten Breiten zurueck."""
    made = []
    width = int(subprocess.run(["sips", "-g", "pixelWidth", src], capture_output=True,
                               text=True).stdout.split()[-1])
    for w in widths:
        if w > width * 1.2:
            continue
        out = f"{dest_base}-{w}.webp"
        if os.path.exists(out):
            made.append(w)
            continue
        if run(["cwebp", "-quiet", "-q", str(quality), "-resize", str(w), "0", src, "-o", out]):
            made.append(w)
    return made


def main():
    img_dir = os.path.join(STATIC, "img")
    os.makedirs(img_dir, exist_ok=True)
    manifest = {"images": {}, "docs": {}}

    print("Bilder …")
    for f in sorted(os.listdir(os.path.join(ORIG, "bilder"))):
        src = os.path.join(ORIG, "bilder", f)
        name, ext = os.path.splitext(f)
        if ext.lower() not in (".png", ".jpg", ".jpeg"):
            continue
        if name in ("favicon", "icon-webclip"):
            shutil.copy2(src, os.path.join(img_dir, f))
            manifest["images"][name] = {"file": f, "widths": []}
            continue
        if name.startswith("portrait-"):
            widths = PORTRAIT_WIDTHS
        elif name.startswith("logo-"):
            widths = LOGO_WIDTHS
        else:
            widths = WIDE_WIDTHS
        made = webp(src, os.path.join(img_dir, name), widths)
        if made:
            print(f"  {name}: {', '.join(str(w) for w in made)}")
            manifest["images"][name] = {"file": name + ".webp", "widths": made}

    print("Video …")
    vid_dir = os.path.join(STATIC, "video")
    os.makedirs(vid_dir, exist_ok=True)
    src = os.path.join(ORIG, "videos", "hero-background-video.mp4")
    mp4 = os.path.join(vid_dir, "hero.mp4")
    webm = os.path.join(vid_dir, "hero.webm")
    poster = os.path.join(vid_dir, "hero-poster.jpg")
    if not os.path.exists(mp4):
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-an",
             "-c:v", "libx264", "-crf", "26", "-preset", "slow",
             "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4])
    if not os.path.exists(webm):
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-an",
             "-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-row-mt", "1", webm])
    if not os.path.exists(poster):
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vframes", "1",
             "-q:v", "4", poster])
    for p in (mp4, webm, poster):
        if os.path.exists(p):
            print(f"  {os.path.basename(p)}: {os.path.getsize(p)//1024} KB")

    print("Dokumente …")
    doc_dir = os.path.join(STATIC, "docs")
    os.makedirs(doc_dir, exist_ok=True)
    for f in sorted(os.listdir(os.path.join(ORIG, "dokumente"))):
        target = slug(f)
        shutil.copy2(os.path.join(ORIG, "dokumente", f), os.path.join(doc_dir, target))
        manifest["docs"][f] = target
    print(f"  {len(manifest['docs'])} Dateien")

    with open(os.path.join(HERE, "tools", "assets.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)
    print("Fertig.")


if __name__ == "__main__":
    sys.exit(main())
