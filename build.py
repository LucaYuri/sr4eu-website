#!/usr/bin/env python3
"""Generator fuer skillresilience4eu.

Baut aus src/ und static/ die fertige Website nach dist/.
Braucht nur Python 3 - keine Abhaengigkeiten, kein npm.

    python3 build.py          einmal bauen
    python3 build.py --serve  bauen und auf http://localhost:8000 anzeigen

Die wiederkehrenden Bausteine (Arbeitspakete, Fallstudien, Partnerlogos)
kommen aus src/data/*.json und werden hier zu HTML gemacht. In den Seiten
in src/pages/ stehen dafuer nur die Platzhalter {{workpackages}},
{{cases}} und {{partner-logos}}.
"""
import html
import http.server
import json
import os
import re
import shutil
import socketserver
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
DIST = os.path.join(HERE, "dist")

SITE_NAME = "SkillResilience4EU"

# url -> (Quelldatei in src/pages, Body-Klasse)
PAGES = {
    "/": ("index.html", "page-home"),
    # Partner, Arbeitspakete und Fallstudien haben keine eigene Seite mehr -
    # sie stehen als Abschnitte auf der Startseite, die Navigation springt hin.
    "/activites/": ("activites.html", "page-activities"),
    "/project-design/": ("project-design.html", "page-diagram"),
    "/downloads/": ("downloads.html", "page-downloads"),
    "/impressum/": ("impressum.html", "page-legal"),
    # Der Brand Guide laeuft durch dasselbe Layout wie alles andere - er
    # zeigt das System, also benutzt er es auch.
    "/brand-guide/": ("brand-guide.html", "page-guide"),
}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def data(name):
    return json.loads(read(os.path.join(SRC, "data", name + ".json")))


def esc(text):
    return html.escape(text, quote=True)


def shorten(text, limit):
    """Text auf eine Laenge bringen, ohne mitten im Wort zu trennen."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" .,;:") + " \u2026"


def mark_current(template, url):
    """{{current:/pfad/}} wird zu " is-current" auf der aktiven Seite."""
    def repl(m):
        return " is-current" if m.group(1) == url else ""
    return re.sub(r"\{\{current:([^}]*)\}\}", repl, template)


def divider(extra=""):
    """Trennlinie aus den fuenf Anteilen - dieselbe wie zwischen den
    Abschnitten und ueber dem Kopf."""
    return ('<div class="rule-wide%s">%s</div>'
            % (extra, stripes(TOENE_VOLL, "live")))


# Wie viele Toene eine Flaeche traegt. Fuenf ist die Regel; liegt viel
# Text oder ein Logo darauf, sind es nur die drei schwaechsten - sonst
# kreuzen die hellen Baender die Schrift oder die Marke, und es wird
# unruhig.
TOENE_VOLL = 5
TOENE_RUHIG = 3


def stripes(tones, mode):
    """Streifenbox: sr4eu.js setzt die Akzente der Ratio shading texture.

    tones        Anzahl Toene, von unten gezaehlt: 5 ist die ganze Leiter
                 (18 / 25 / 37 / 45 / 65 %), 3 nur die schwaechsten drei -
                 fuer Flaechen, auf denen viel Text liegt
    mode "live"  = wuerfelt in Intervallen neu (wie der Balken im Titel)
    mode "hover" = wuerfelt einmal pro Hover neu
    """
    return ('<span class="stripes" data-stripes="%d" data-stripes-mode="%s" aria-hidden="true"></span>'
            % (tones, mode))


def schulen():
    """Kuerzel der Partnerhochschulen -> ihre Seite hier im Projekt."""
    return {p["abbr"]: p["url"] for p in data("partners")}


def schul_muster(karte):
    return re.compile(r"\b(%s)\b" % "|".join(
        sorted((re.escape(a) for a in karte), key=len, reverse=True)))


def verlinke_schulen(text):
    """Jedes Kuerzel in einem bereits escapten Text wird zum Link.

    Damit fuehrt ein Kuerzel ueberall auf dieselbe Seite - in der Leiste
    einer Fallstudie, auf der Karte, unter einem Deliverable."""
    karte = schulen()
    return schul_muster(karte).sub(
        lambda m: '<a href="%s" class="inst-link">%s</a>'
                  % (esc(karte[m.group(1)]), m.group(1)), text)


def lead_html(wp):
    """'Utrecht University (UU)' - der Name fuehrt auf die Website der
    Hochschule, das Kuerzel auf ihre Seite hier. So ist das Kuerzel auch
    hier ein sichtbarer Link, wie ueberall sonst."""
    karte = schulen()
    text = esc(wp["lead"])
    treffer = schul_muster(karte).search(text)
    extern = ('<a href="%s" target="_blank" rel="noopener">%%s</a>'
              % esc(wp["lead_url"]))
    if not treffer:
        return extern % text
    kuerzel = treffer.group(1)
    vor, nach = text[:treffer.start()], text[treffer.end():]
    klammer = vor.rstrip().endswith("(")
    vor, nach = vor.rstrip(" ("), nach.lstrip(")").strip()
    innen = '<a href="%s" class="inst-link">%s</a>' % (esc(karte[kuerzel]), kuerzel)
    teile = []
    if vor:
        teile.append(extern % vor)
    teile.append("(%s)" % innen if klammer else innen)
    if nach:
        teile.append(extern % nach)
    return " ".join(teile)


def doc_list(docs, extra=""):
    if not docs:
        return ""
    items = "".join(
        '<li><a href="%s" class="doc-link" target="_blank" rel="noopener">%s</a></li>'
        % (esc(href), esc(label)) for label, href in docs)
    return '<ul class="doc-list%s">%s</ul>' % (extra, items)


def workpackages_html():
    out = []
    for wp in data("workpackages"):
        key = "wp-%d" % wp["no"]
        lead = lead_html(wp)
        out.append(
            '<article class="wp" id="%s">'
            '%s'
            '<div class="wp-face">'
            '<button type="button" class="wp-hit" aria-controls="%s-detail">'
            '<span class="sr-only">WP %d, %s - show description</span></button>'
            '<p class="wp-no">WP %d</p>'
            '<h3 class="wp-title">%s</h3>'
            '<p class="wp-lead">WP lead: %s</p>'
            '</div>'
            '<div class="wp-detail" id="%s-detail" hidden><div class="wp-detail-inner">'
            '<p class="wp-text">%s</p>%s</div></div>'
            '</article>'
            % (key, stripes(TOENE_VOLL, "hover"), key, wp["no"], esc(wp["title"]), wp["no"],
               esc(wp["title"]), lead, key, esc(wp["text"]), doc_list(wp["docs"])))
    # Geoeffnet wird eine Karte nicht mehr im Raster, sondern in einem
    # Dialog darueber - sonst schoebe sich beim Oeffnen die halbe Seite
    # nach unten. sr4eu.js fuellt ihn aus der angeklickten Karte.
    dialog = (
        '<dialog class="wp-dialog" aria-labelledby="wp-dialog-title">'
        '<article class="wp-dialog-panel">'
        '%s'
        '<div class="wp-dialog-inner">'
        '<button type="button" class="wp-dialog-close">'
        '<span class="sr-only">Close</span></button>'
        '<p class="wp-no wp-dialog-no"></p>'
        '<h3 class="wp-title" id="wp-dialog-title"></h3>'
        '<p class="wp-lead wp-dialog-lead"></p>'
        '<div class="wp-dialog-body"></div>'
        '</div></article></dialog>' % stripes(TOENE_RUHIG, "hover"))
    return '<div class="wp-grid">%s</div>%s' % ("".join(out), dialog)


def cases_html():
    out = []
    for case in data("cases"):
        key = "case-%d" % case["no"]
        sector = '<span class="case-sector">%s' % esc(case["sector"])
        if case.get("sector_sub"):
            sector += '<span class="case-sector-sub">%s</span>' % esc(case["sector_sub"])
        sector += "</span>"
        regions = "".join('<span>%s</span>' % esc(r) for r in case["regions"])
        # Die Kuerzel sind die Links zu den Instituten. Sie liegen deshalb
        # nicht in der Schaltflaeche, sondern darueber - sonst waere es
        # ungueltiges HTML und der Link liesse sich nicht anklicken.
        insts = "".join('<a href="%s" class="inst-link">%s</a>' % (esc(url), esc(a))
                        for a, url in case["institutions"])
        out.append(
            '<article class="case" id="%s">'
            '<h3 class="case-head">'
            '<div class="case-bar">'
            '%s'
            '<button type="button" class="case-hit" aria-expanded="false" aria-controls="%s-detail">'
            '<span class="sr-only">Case Study %d, %s - show description</span></button>'
            '<span class="case-no">Case Study %d</span>'
            '%s'
            '<span class="case-regions">%s</span>'
            '<span class="case-insts">%s</span>'
            '<span class="case-sign" aria-hidden="true"></span>'
            '</div>'
            '</h3>'
            '<div class="case-detail" id="%s-detail" hidden><div class="case-detail-inner">'
            '<div class="case-detail-pad">'
            '<p class="case-text">%s</p>'
            '</div></div></div>'
            '</article>'
            % (key, stripes(TOENE_VOLL, "hover"), key, case["no"], esc(case["sector"]),
               case["no"], sector, regions, insts, key, esc(case["text"])))
    # Zwischen den Fallstudien steht keine Trennlinie - nur der Abstand
    # des Rasters. Die Linie kommt erst nach dem ganzen Abschnitt.
    return '<div class="case-list">%s</div>' % "".join(out)


def partner_logos_html():
    out = []
    for p in data("partners"):
        slug = p["url"].strip("/").split("/")[-1]
        out.append(
            '<a class="plogo" href="%s" data-inst="%s">'
            '%s'
            # Kein loading="lazy": die zehn Logos stehen weit oben auf der
            # Startseite, lazy liess die untere Reihe beim Scrollen leer.
            # Auch keine festen Masse - die Logos haben unterschiedliche
            # Seitenverhaeltnisse, das Mass kommt aus der Datei.
            '<span class="plogo-plate"><img src="/img/partners/%s" alt="%s" decoding="async"></span>'
            '</a>'
            % (esc(p["url"]), esc(slug), stripes(TOENE_RUHIG, "hover"), esc(p["logo"]), esc(p["name"])))
    return '<div class="plogo-grid">%s</div>' % "".join(out)


def logo_downloads_html():
    """Die Logos zum Herunterladen, je in zwei Fassungen: freigestellt
    (Alphakanal) und mit dem weissen Grund, wie sie geliefert wurden.
    Dazu das Logo der EU-Foerderung."""
    out = []
    for p in data("partners"):
        out.append(
            '<div class="guide-logo" data-inst="%s">'
            '<a class="guide-logo-plate" href="/img/partners/%s" download>'
            '<img src="/img/partners/%s" alt="%s" loading="lazy" decoding="async"></a>'
            '<span class="guide-logo-name">%s</span>'
            '<span class="guide-logo-links">'
            '<a class="doc-link" href="/img/partners/%s" download>transparent</a>'
            '<a class="doc-link doc-link--muted" href="/img/partners/white/%s" download>white</a>'
            '</span></div>'
            % (esc(p["url"].strip("/").split("/")[-1]), esc(p["logo"]),
               esc(p["logo"]), esc(p["name"]), esc(p["abbr"]),
               esc(p["logo"]), esc(p["logo"])))
    out.append(
        '<div class="guide-logo">'
        '<a class="guide-logo-plate guide-logo-plate--eu" href="/img/logo-funded-by-the-eu-white-400.webp" download>'
        '<img src="/img/logo-funded-by-the-eu-white-400.webp" alt="Funded by the European Union" '
        'loading="lazy" decoding="async"></a>'
        '<span class="guide-logo-name">EU</span>'
        '<span class="guide-logo-links">'
        '<a class="doc-link" href="/img/logo-funded-by-the-eu-white-400.webp" download>white on blue</a>'
        '</span></div>')
    return '<div class="guide-logos">%s</div>' % "".join(out)


def downloads_html(limit=None):
    """Deliverables, nach Arbeitspaket gruppiert.

    limit  nur die ersten n Gruppen - so zeigt die Startseite einen
           Ausschnitt, die Downloadseite alles.

    Die Gruppen stehen im Raster der Seite: jede belegt zwei der vier
    Spalten, es stehen also zwei nebeneinander (siehe .download-list).

    Keine Ueberschrift ueber der Gruppe: eine Zeile "WP 1 - Titel" ist
    nur die Nummer plus der Titel noch einmal und liest sich wie
    automatisch erzeugt. Die Dokumente sagen selbst, worum es geht.
    """
    out = []
    for wp in data("workpackages"):
        if not wp["docs"]:
            continue
        if limit is not None and len(out) >= limit:
            break
        out.append(
            '<div class="download-group">'
            '<p class="tag">WP lead: %s</p>'
            '%s</div>'
            % (lead_html(wp), doc_list(wp["docs"])))
    return "".join(out)


MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def nice_date(iso):
    y, m, d = iso.split("-")
    return "%d %s %s" % (int(d), MONTHS[int(m) - 1], y)


def posts_html(limit=None, compact=False, short=False, weiter=False):
    """Beitraege aus src/data/posts.json.

    Die Datei fuellt tools/fetch-posts.py; gerendert wird hier, im eigenen
    Stil. limit zeigt nur die neuesten n, compact die kleine Form fuer den
    Titelbereich: Datum, eine Zeile Text, sonst nichts. short kuerzt den
    Text auf die Haelfte, weiter fuehrt auf die Activities-Seite statt zu
    LinkedIn - das ist die Form auf der Startseite.
    """
    items = sorted(data("posts"), key=lambda x: x["date"], reverse=True)
    if limit is not None:
        items = items[:limit]

    if compact:
        out = []
        for post in items:
            out.append(
                '<a class="post-mini" href="%s" target="_blank" rel="noopener">'
                '<span class="post-mini-date">%s</span>'
                '<span class="post-mini-text">%s</span></a>'
                % (esc(post["url"]), esc(nice_date(post["date"])),
                   esc(shorten(post["text"], 95))))
        return '<div class="post-mini-list">%s</div>' % "".join(out)

    out = []
    for post in items:
        figure = ""
        if post.get("image"):
            figure = ('<span class="post-figure">'
                      '<img src="%s" alt="" loading="lazy" decoding="async"></span>'
                      % esc(post["image"]))
        by = ""
        if post.get("author"):
            by = '<p class="post-by">%s%s</p>' % (
                "Shared from " if post.get("repost") else "",
                esc(post["author"]))
        text = post["text"]
        if short:
            text = shorten(text, max(60, len(text) // 2))
        if weiter:
            # Auf der Startseite fuehrt die Kachel weiter zu den Activities,
            # nicht direkt zu LinkedIn.
            label, href, target = "Read more", "/activites/", ""
        else:
            label, href, target = ("Read on LinkedIn", post["url"],
                                   ' target="_blank" rel="noopener"')
        out.append(
            '<article class="post">'
            '%s'
            '<div class="post-face">'
            '%s'
            '<p class="post-date"><time datetime="%s">%s</time></p>'
            '%s'
            '<p class="post-text">%s</p>'
            '<span class="post-link">%s</span>'
            '<a class="post-hit" href="%s"%s>'
            '<span class="sr-only">%s</span></a>'
            '</div></article>'
            % (stripes(TOENE_RUHIG, "hover"), figure, esc(post["date"]),
               esc(nice_date(post["date"])), by, esc(text), label,
               esc(href), target, esc(post["title"])))
    return '<div class="post-grid">%s</div>' % "".join(out)


def map_html():
    return read(os.path.join(SRC, "partials", "map.html"))


def logo_html():
    """Die Wortmarke als Inline-SVG. Der Balken darin besteht aus fuenf
    Segmenten, die sr4eu.js wuerfelt."""
    return read(os.path.join(SRC, "partials", "logo.html"))


BLOCKS = {
    "{{workpackages}}": workpackages_html,
    "{{cases}}": cases_html,
    "{{partner-logos}}": partner_logos_html,
    "{{map}}": map_html,
    "{{logo-downloads}}": logo_downloads_html,
    "{{logo}}": logo_html,
    "{{downloads}}": downloads_html,
    "{{downloads-3}}": lambda: downloads_html(3),
    "{{posts}}": lambda: posts_html(short=True),
    "{{posts-4}}": lambda: posts_html(4, short=True, weiter=True),
    "{{posts-2}}": lambda: posts_html(2, compact=True),
}


def expand_blocks(body):
    for token, fn in BLOCKS.items():
        if token in body:
            body = body.replace(token, fn())
    return body


def render(url, title, description, body, bodyclass, parts):
    html_out = parts["layout"]
    html_out = html_out.replace("{{header}}", expand_blocks(mark_current(parts["header"], url)))
    html_out = html_out.replace("{{footer}}", mark_current(parts["footer"], url))
    html_out = html_out.replace("{{background}}", parts["background"])
    html_out = html_out.replace("{{content}}", expand_blocks(body))
    html_out = html_out.replace("{{title}}", esc(title))
    html_out = html_out.replace("{{description}}", esc(description))
    html_out = html_out.replace("{{bodyclass}}", bodyclass)
    return html_out


def out_path(url):
    if url == "/":
        return os.path.join(DIST, "index.html")
    return os.path.join(DIST, url.strip("/"), "index.html")


def build():
    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    parts = {name: read(os.path.join(SRC, "partials", name + ".html"))
             for name in ("header", "footer", "background")}
    parts["layout"] = read(os.path.join(SRC, "layout.html"))
    meta = data("pages")
    institutes = data("institutes")

    count = 0
    for url, (src_file, bodyclass) in PAGES.items():
        info = meta.get(os.path.splitext(src_file)[0], {})
        write(out_path(url),
              render(url, info.get("title", SITE_NAME), info.get("description", ""),
                     read(os.path.join(SRC, "pages", src_file)), bodyclass, parts))
        count += 1

    for slug, info in institutes.items():
        url = "/institutes/%s/" % slug
        # Hinter jedem Portrait liegt eine Streifenflaeche - die Bilder
        # sind freigestellt, die Streifen scheinen also um die Person
        # herum durch, wie bei den Partnerlogos.
        body = info["body"].replace(
            '<div class="person-photo">',
            '<div class="person-photo">' + stripes(TOENE_VOLL, "hover"))
        body = '<section class="section" data-section>%s</section>' % body
        write(out_path(url),
              render(url, info["title"], info["description"], body,
                     "page-institute", parts))
        count += 1

    # "video" fehlt bewusst: den Hintergrund macht jetzt der Shader in
    # static/js/ribbon-bg.js. Die alten Dateien bleiben in static/video/.
    for folder in ("css", "js", "img", "docs", "fonts"):
        src = os.path.join(HERE, "static", folder)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(DIST, folder),
                            ignore=shutil.ignore_patterns("README.md"))

    urls = ["https://www.skillresilience4eu.eu" + u for u in list(PAGES) +
            ["/institutes/%s/" % s for s in institutes]]
    write(os.path.join(DIST, "sitemap.xml"),
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + "".join("  <url><loc>%s</loc></url>\n" % u for u in urls)
          + "</urlset>\n")
    write(os.path.join(DIST, "robots.txt"),
          "User-agent: *\nAllow: /\nSitemap: https://www.skillresilience4eu.eu/sitemap.xml\n")
    print("%d Seiten gebaut -> dist/" % count)


class Handler(http.server.SimpleHTTPRequestHandler):
    """Liefert /pfad/ als /pfad/index.html aus - wie ein echter Webserver."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIST, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(port=8000):
    build()
    socketserver.TCPServer.allow_reuse_address = True
    for candidate in range(port, port + 20):
        try:
            httpd = socketserver.TCPServer(("", candidate), Handler)
        except OSError:
            continue
        print("http://localhost:%d  (Strg+C beendet)" % candidate)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print()
        return
    sys.exit("Kein freier Port zwischen %d und %d gefunden." % (port, port + 19))


def port_from_args():
    i = sys.argv.index("--serve")
    if len(sys.argv) > i + 1 and sys.argv[i + 1].isdigit():
        return int(sys.argv[i + 1])
    return 8000


if __name__ == "__main__":
    if "--serve" in sys.argv:
        serve(port_from_args())
    else:
        build()
