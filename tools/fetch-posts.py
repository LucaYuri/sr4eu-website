#!/usr/bin/env python3
"""Holt die LinkedIn-Beitraege aus dem Elfsight-Widget nach src/data/posts.json.

Elfsight hat die Verbindung zur LinkedIn-Seite schon hergestellt und haelt
die Beitraege bereit. Dieses Skript holt dieselben Daten, die das Widget
auch holt, und legt sie als JSON ab - gerendert werden sie danach von
build.py im eigenen Stil, ohne fremdes Script auf der Seite.

    python3 tools/fetch-posts.py          holen und schreiben
    python3 tools/fetch-posts.py --dry    nur anzeigen, nichts schreiben

Braucht nur Python 3. Laeuft das Skript nicht (kein Netz, Widget geaendert),
bleibt die vorhandene posts.json unberuehrt.
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.parse
import urllib.request

WIDGET = "0bb5e60a-150b-49bc-b1e6-818f5b7c83fe"
BOOT = "https://core.service.elfsight.com/p/boot/?w=" + WIDGET
DATA = "https://widget-data.service.elfsight.com/api/posts"
LIMIT = 100
KEEP = 12          # so viele Beitraege landen in der Datei
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "src", "data", "posts.json")
IMGDIR = os.path.join(HERE, "static", "img", "posts")


def get(url, token=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def boot():
    """Token und Quellen-ID aus der Widget-Konfiguration."""
    d = get(BOOT)["data"]["widgets"][WIDGET]["data"]
    source = d["settings"]["sources"][0]
    return d["public_widget_token"], source["sourcePID"]


def fetch(token, pid):
    q = urllib.parse.urlencode({
        "sources[]": json.dumps({"pid": pid, "filters": []}),
        "limit": LIMIT,
    })
    return get(DATA + "?" + q, token)["payload"]


def text_of(post):
    """Bei einem Repost steht der Text im inneren Beitrag."""
    if post.get("caption"):
        return post["caption"]
    inner = (post.get("extra") or {}).get("repost") or {}
    return inner.get("caption") or ""


def image_of(post):
    for source in (post, (post.get("extra") or {}).get("repost") or {}):
        for m in source.get("media") or []:
            for size in ("standard", "thumbnail"):
                url = (m.get(size) or {}).get("url")
                if url:
                    return url
    return ""


def grab(url):
    """Bild herunterladen. Die Adressen von LinkedIn laufen ab, darum liegt
    jedes Bild danach im Projekt - wie alle anderen Bilder auch."""
    if not url:
        return ""
    name = hashlib.sha1(url.split("?")[0].encode()).hexdigest()[:16] + ".jpg"
    path = os.path.join(IMGDIR, name)
    if not os.path.exists(path):
        os.makedirs(IMGDIR, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as r, \
                 open(path, "wb") as fh:
                shutil.copyfileobj(r, fh)
        except Exception as err:
            print("  Bild nicht geladen (%s)" % err)
            return ""
    return "/img/posts/" + name


def shorten(text, limit=420):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(" .,;:") + " …"


def convert(posts):
    out = []
    for p in posts:
        body = text_of(p)
        if not body.strip():
            continue
        author = (p.get("author") or {}).get("name") or ""
        inner = (p.get("extra") or {}).get("repost") or {}
        if p.get("type") == "repost":
            author = (inner.get("author") or {}).get("name") or author
        first = body.strip().split("\n", 1)[0]
        out.append({
            "date": p["publishedAt"][:10],
            "title": shorten(first, 90),
            "text": shorten(body),
            "author": author,
            "image": image_of(p),   # wird unten durch den lokalen Pfad ersetzt
            "repost": p.get("type") == "repost",
            "url": p.get("link") or "",
        })
    out.sort(key=lambda x: x["date"], reverse=True)
    return out[:KEEP]


def main():
    dry = "--dry" in sys.argv
    try:
        token, pid = boot()
        posts = convert(fetch(token, pid))
    except Exception as err:
        sys.exit("Abruf fehlgeschlagen (%s). src/data/posts.json bleibt, "
                 "wie sie ist." % err)

    if not posts:
        sys.exit("Keine Beitraege erhalten. src/data/posts.json bleibt, "
                 "wie sie ist.")

    for p in posts:
        print("%s  %s%s" % (p["date"], "↻ " if p["repost"] else "  ",
                            p["title"][:72]))
    if dry:
        print("\n%d Beitraege - nichts geschrieben (--dry)." % len(posts))
        return

    for p in posts:
        p["image"] = grab(p["image"])

    # Bilder, die kein Beitrag mehr braucht, wieder wegraeumen
    keep = {os.path.basename(p["image"]) for p in posts if p["image"]}
    if os.path.isdir(IMGDIR):
        for name in os.listdir(IMGDIR):
            if name.endswith(".jpg") and name not in keep:
                os.remove(os.path.join(IMGDIR, name))

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(posts, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("\n%d Beitraege -> src/data/posts.json" % len(posts))


if __name__ == "__main__":
    main()
