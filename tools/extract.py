#!/usr/bin/env python3
"""Einmal-Werkzeug: holt Inhalt und Texte aus der Webflow-Spiegelung (../site)
und schreibt sie als saubere Fragmente nach src/pages bzw. src/data.

Webflow-Klassen werden auf sprechende Namen umbenannt, alle Webflow-Attribute
(data-wf-*, data-w-id, integrity …) fallen weg, Bild- und Dokumentpfade zeigen
auf die neuen Assets.

    python3 tools/extract.py
"""
import csv
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORT = os.path.dirname(HERE)
SITE = os.path.join(EXPORT, "site")

RENAME = {
    # Seitenrahmen (wird aus den Fragmenten entfernt, hier der Vollstaendigkeit halber)
    "header": "site-header", "div-block-63": None, "link-2": "brand",
    "open-menu-mobile": "menu-toggle", "menu_plus": "menu-toggle-label",
    "div-block-23": "nav", "menu": "nav", "div-block-27": "nav-inner",
    "menu-block": "nav-item", "menu-block-mobile-only": "nav-item nav-item--mobile",
    "link": "nav-link", "menu-mobile-buttons": "nav-link", "menu-reset": "nav-closer",
    "menu-closer": "menu-overlay", "image-copy": "nav-eu-logo",
    "footer": "site-footer", "image": "footer-eu-logo", "div-block-44": "footer-links",
    "hidemob": "footer-link", "background-video-2": "bg-video",
    # Startseite
    "div-block": "hero", "hero-col-left": "hero-left", "hero-col-right": "hero-right",
    "hero-h1": "hero-title",
    "section-2": "track track--intro", "div-block-18": "track-sticky",
    "horizontal-frame": "rail rail--intro",
    "div-block-20": "intro-panel", "div-block-21": "intro-head", "div-block-22": "intro-text",
    "div-block-45": "label-row", "lp-body-subtitle": "subtitle", "lp-body": "text",
    # Cases und Workpackages
    "track_cases": "track track--cases", "div-block-18-copy": "track-sticky track-sticky--low",
    "cases-frame": "rail rail--cases", "packages": "rail--packages",
    "track_packages": "track track--packages",
    "case_holder": "case", "case_title": "case-head", "case_section": "case-col",
    "case_description": "case-main", "case-title": "case-name",
    "case-description": "case-text", "tags_cases": "tag",
    "italic-text-11": "tag-em", "italic-text-12": "text-em",
    "package-holder": "case package", "package-title": "case-head case-head--wide",
    # Institute
    "div-block-57-copy": "institute", "div-block-20-copy-copy": "institute-intro",
    "div-block-21-copy": "institute-intro-head", "div-block-22-copy": "institute-intro-text",
    "div-block-59": "person", "div-block-58-copy": "person-photo", "div-block-58": "person-body",
    "div-block-60": "person-row", "text-block-9": "person-name", "portrait": "portrait",
    "lp-body-copy": "bio", "lp-body-copy-copy": "bio bio--muted", "link-bio": "bio-link",
    "bold-text": "institute-name", "bold-text-2": "institute-name",
    # Partner / Karte
    "track-map": "map-track", "div-block-34": "map-sticky", "div-block-53": "map-fade",
    "schools": "partner-list", "schoolname": "partner", "school-fullname": "partner-name",
    "link-block": "partner-link", "link-block-3": "map-link", "link-block-4": "map-link",
    "svg-9": "map-svg", "svg-6": None, "svg-10": None,
    "countries": "countries", "country": "country", "white_path": "white-path",
    "fade-tag": "fade-tag", "g-2": None, "g-3": None,
    # Downloads, Impressum, Project Design, Activities
    "section-5": "downloads", "heading-7": "downloads-title", "container-3": "download-group",
    "subtitle-download": "download-heading", "lp-body-subtitle-copy-copy": "download-item",
    "section-3": "legal", "text-block-10": "legal-title", "text-block-11": "legal-body",
    "section-4": "diagram", "project-deisign-image": "diagram-image",
    "div-block-61": "feed", "div-block-62": "feed-fade", "code-embed-2": "feed-embed",
    "container-2": "top-fade",
    # Links
    "link-12": "inst-link", "link-14": "inst-link", "link-15": "inst-link",
    "link-13": "doc-link", "link-17": "website-link",
    "link-5": "plain-link", "link-6": "plain-link", "link-7": "plain-link",
    "link-19": "plain-link", "link-20": "plain-link", "link-21": "plain-link",
    "link-22": "plain-link", "link-23": "plain-link", "link-24": "plain-link",
    "display-none": "is-hidden",
    # Kennung des eingebetteten Elfsight-Feeds – muss erhalten bleiben
    "elfsight-app-0bb5e60a-150b-49bc-b1e6-818f5b7c83fe":
        "elfsight-app-0bb5e60a-150b-49bc-b1e6-818f5b7c83fe",
}
# Kuerzel der Partner bleiben als Modifier erhalten
for abbr in ("bfi", "bfl", "boku", "fhnw", "hvl", "lse", "mop", "spl", "uoc", "uu", "uw"):
    RENAME[abbr] = abbr
for t in ("t1", "t2", "t3", "t5", "t6", "t8", "t9"):
    RENAME[t] = t
for i in range(1, 9):
    RENAME[f"text-span-{i}"] = "partner-abbr"
RENAME["text-span"] = "partner-abbr"

DROP_PREFIX = ("w-", "body", "div-block-", "section-", "link-", "container-", "text-block-",
               "italic-text-", "bold-text", "heading-", "lp-body", "case", "track", "menu",
               "schoolname", "schools", "svg-", "g-")

PAGES = {
    "index": [("div", "div-block"), ("section", "section-2")],
    "cases": [("section", "track_cases")],
    "workpackages": [("section", "track_packages")],
    "partners": [("section", "track-map"), ("div", "schools"), ("div", "div-block-53")],
    "project-design": [("section", "section-4")],
    "downloads": [("section", "section-5")],
    "impressum": [("section", "section-3")],
    "activites": [("div", "div-block-62"), ("div", "div-block-61")],
}
INSTITUTES = ["fhnw-institute", "fhnw", "hvl", "boku", "uu", "lse", "uw", "bfi", "spl", "mop"]

PAGE_LINKS = {
    "index.html": "/", "partners.html": "/partners/", "workpackages.html": "/workpackages/",
    "cases.html": "/cases/", "activites.html": "/activites/",
    "project-design.html": "/project-design/", "downloads.html": "/downloads/",
    "impressum.html": "/impressum/",
}


def load_asset_names():
    ids = {}
    with open(os.path.join(EXPORT, "webflow-data", "assets.tsv"), encoding="utf-8") as fh:
        for row in csv.reader(fh, delimiter="\t"):
            if len(row) >= 5:
                ids[row[0]] = row[1]
    return ids


ASSET_NAMES = load_asset_names()
DOC_MAP = json.load(open(os.path.join(HERE, "tools", "assets.json"), encoding="utf-8"))["docs"]
IMG_MAP = json.load(open(os.path.join(HERE, "tools", "assets.json"), encoding="utf-8"))["images"]


def extract(src, tag, cls):
    """Schneidet das erste <tag class="… cls …"> … </tag> samt Inhalt heraus."""
    m = re.search(r'<%s[^>]*\sclass="(?:[^"]*\s)?%s(?:\s[^"]*)?"' % (tag, re.escape(cls)), src)
    if not m:
        raise SystemExit(f"nicht gefunden: {tag}.{cls}")
    start = m.start()
    i, depth = start, 0
    open_re = re.compile(r"<%s[\s>]" % tag)
    close = "</%s>" % tag
    while i < len(src):
        if open_re.match(src, i):
            depth += 1
            i += 1
        elif src.startswith(close, i):
            depth -= 1
            i += len(close)
            if depth == 0:
                return src[start:i]
        else:
            i += 1
    raise SystemExit(f"unbalanciert: {tag}.{cls}")


def map_classes(value):
    out = []
    for c in value.split():
        if c in RENAME:
            new = RENAME[c]
            if new:
                out.extend(new.split())
        elif c.startswith(DROP_PREFIX):
            continue
        else:
            out.append(c)
    seen, res = set(), []
    for c in out:
        if c not in seen:
            seen.add(c)
            res.append(c)
    return " ".join(res)


def asset_href(url):
    """CDN-Pfad -> neuer Asset-Pfad."""
    name = url.rsplit("/", 1)[-1]
    m = re.match(r"^([0-9a-f]{24})_(.*)$", name)
    if not m:
        return None
    orig = ASSET_NAMES.get(m.group(1))
    if not orig:
        return None
    if orig in DOC_MAP:
        return "/docs/" + DOC_MAP[orig]
    base = os.path.splitext(orig)[0]
    if base in IMG_MAP:
        info = IMG_MAP[base]
        if not info["widths"]:
            return "/img/" + info["file"]
        return "/img/%s-%d.webp" % (base, info["widths"][-1])
    if orig.endswith(".mp4"):
        return "/video/hero.mp4"
    return None


def srcset_for(url):
    name = url.rsplit("/", 1)[-1]
    m = re.match(r"^([0-9a-f]{24})_(.*)$", name)
    if not m:
        return None, None
    orig = ASSET_NAMES.get(m.group(1), "")
    base = os.path.splitext(orig)[0]
    info = IMG_MAP.get(base)
    if not info or not info["widths"]:
        return None, None
    srcset = ", ".join("/img/%s-%d.webp %dw" % (base, w, w) for w in info["widths"])
    return "/img/%s-%d.webp" % (base, info["widths"][-1]), srcset


DROP_ATTR = re.compile(
    r'\s+(?:data-wf-[\w-]+|data-w-id|data-wf-ignore|data-poster-url|data-video-urls|'
    r'data-autoplay|data-loop|data-object-fit|data-animation-type|integrity|crossorigin|'
    r'aria-current|sizes|srcset|loading|style)="[^"]*"')


def drop_element(s, tag, cls):
    """Entfernt alle <tag class="… cls …"> … </tag> komplett."""
    while True:
        m = re.search(r'<%s[^>]*\sclass="(?:[^"]*\s)?%s(?:\s[^"]*)?"' % (tag, re.escape(cls)), s)
        if not m:
            return s
        i, depth = m.start(), 0
        open_re = re.compile(r"<%s[\s>]" % tag)
        close = "</%s>" % tag
        while i < len(s):
            if open_re.match(s, i):
                depth += 1
                i += 1
            elif s.startswith(close, i):
                depth -= 1
                i += len(close)
                if depth == 0:
                    break
            else:
                i += 1
        s = s[:m.start()] + s[i:]


def clean(fragment):
    s = fragment
    s = drop_element(s, "svg", "svg-6")
    s = drop_element(s, "svg", "svg-10")
    s = re.sub(r'<link rel="noopener noreferrer"[^>]*/?>', "", s)
    s = DROP_ATTR.sub("", s)
    s = re.sub(r'\sid="w-node-[^"]*"', "", s)

    def cls_repl(m):
        new = map_classes(m.group(1))
        return ' class="%s"' % new if new else ""
    s = re.sub(r'\sclass="([^"]*)"', cls_repl, s)

    def img_repl(m):
        src = m.group(1)
        best, srcset = srcset_for(src)
        if not best:
            new = asset_href(src)
            return 'src="%s"' % new if new else m.group(0)
        return 'src="%s" srcset="%s"' % (best, srcset)
    s = re.sub(r'src="([^"]*_ext/[^"]*)"', img_repl, s)

    def href_repl(m):
        url = m.group(1)
        if "_ext/" in url:
            new = asset_href(url)
            return 'href="%s"' % new if new else m.group(0)
        base = url.split("/")[-1]
        if base in PAGE_LINKS:
            prefix = "institutes/" if "institutes/" in url else ""
            return 'href="%s"' % PAGE_LINKS[base]
        if "institutes/" in url:
            return 'href="/institutes/%s/"' % base.replace(".html", "")
        return m.group(0)
    s = re.sub(r'href="([^"]*)"', href_repl, s)
    # Inhaltliche Korrektur: zwei mailto-Links auf der FHNW-Seite enthalten
    # im Original einen Pfeil vor der Adresse und funktionieren deshalb nicht.
    s = re.sub(r'href="mailto:\s*→\s*', 'href="mailto:', s)
    s = re.sub(r"\s+>", ">", s)
    return s


def hooks(s):
    """Haengt die Haken fuer das eigene JavaScript an."""
    s = s.replace('<section class="track track--intro">',
                  '<section class="track track--intro" data-rail data-scrub="0.5">')
    s = s.replace('<section class="track track--cases">',
                  '<section class="track track--cases" data-rail data-scrub="0.5">')
    s = s.replace('<section class="track track--packages">',
                  '<section class="track track--packages" data-rail data-scrub="1">')
    s = re.sub(r'<span class="(hero-word-(?:skill|resilience|eu))">',
               r'<span class="\1" data-typewriter>', s)
    return s


def pretty(s):
    """Grobe Einrueckung fuer Lesbarkeit; SVG bleibt unangetastet."""
    svgs = []

    def stash(m):
        svgs.append(m.group(0))
        return "\x00SVG%d\x00" % (len(svgs) - 1)
    s = re.sub(r"(?s)<svg.*?</svg>", stash, s)
    s = re.sub(r">(?=<)", ">\n", s)
    out, depth = [], 0
    container = r"(?:div|section|a|em|strong|h1|h2|p|span|video|ul|li)"
    for line in s.split("\n"):
        line = line.strip()
        if not line:
            continue
        opens = len(re.findall(r"<%s[\s>]" % container, line))
        closes = len(re.findall(r"</%s>" % container, line))
        if line.startswith("</"):
            depth = max(0, depth - 1)
            closes -= 1
        out.append("  " * depth + line)
        depth = max(0, depth + opens - closes)
    s = "\n".join(out)
    for i, svg in enumerate(svgs):
        s = s.replace("\x00SVG%d\x00" % i, svg)
    return s


def main():
    # ACHTUNG: Dieses Skript hat die Inhalte einmalig aus der Webflow-Spiegelung
    # geholt. Seither sind src/pages und src/data von Hand weiterentwickelt
    # worden (u. a. der Umbau von horizontalem auf vertikales Scrollen).
    # Ein erneuter Lauf wuerde diese Arbeit ueberschreiben.
    if "--ueberschreiben" not in sys.argv:
        print(__doc__)
        print("Abbruch: wuerde die Seiten in src/ ueberschreiben.\n"
              "Nur mit --ueberschreiben ausfuehren, wenn das wirklich gewollt ist.")
        return 1

    os.makedirs(os.path.join(HERE, "src", "pages"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "src", "data"), exist_ok=True)
    for page, parts in PAGES.items():
        src = open(os.path.join(SITE, page + ".html"), encoding="utf-8").read()
        chunks = [pretty(hooks(clean(extract(src, tag, cls)))) for tag, cls in parts]
        out = os.path.join(HERE, "src", "pages", page + ".html")
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("\n".join(chunks) + "\n")
        print("geschrieben:", out, len("\n".join(chunks)), "Zeichen")

    data = {}
    for slug in INSTITUTES:
        src = open(os.path.join(SITE, "institutes", slug + ".html"), encoding="utf-8").read()
        title = re.search(r"<title>(.*?)</title>", src, re.S).group(1)
        desc = re.search(r'<meta content="(.*?)" name="description"', src, re.S)
        frag = pretty(hooks(clean(extract(src, "div", "div-block-57-copy"))))
        data[slug] = {
            "title": html.unescape(title).strip(),
            "description": html.unescape(desc.group(1)).strip() if desc else "",
            "body": frag,
        }
    out = os.path.join(HERE, "src", "data", "institutes.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    print("geschrieben:", out)

    meta = {}
    for page in list(PAGES) :
        src = open(os.path.join(SITE, page + ".html"), encoding="utf-8").read()
        title = re.search(r"<title>(.*?)</title>", src, re.S).group(1)
        desc = re.search(r'<meta content="(.*?)" name="description"', src, re.S)
        meta[page] = {"title": html.unescape(title).strip(),
                      "description": html.unescape(desc.group(1)).strip() if desc else ""}
    with open(os.path.join(HERE, "src", "data", "pages.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1, ensure_ascii=False)
    print("geschrieben: src/data/pages.json")


if __name__ == "__main__":
    sys.exit(main())
