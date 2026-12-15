# SkillResilience4EU – Website ohne Webflow

Der vollständige Nachbau von www.skillresilience4eu.eu mit eigenem Code:
HTML, CSS und JavaScript, dazu ein kleiner Generator in Python. Kein Webflow,
kein jQuery, kein GSAP, kein npm. Alle Bilder, das Hintergrundvideo, die
Schrift und alle PDFs liegen im Projekt.

## Loslegen

```bash
cd neubau
python3 build.py --serve
```

Dann die Adresse öffnen, die im Terminal steht (http://localhost:8000, oder
der nächste freie Port, falls 8000 belegt ist). `build.py` ohne `--serve` baut nur.
Gebraucht wird nur Python 3, das auf dem Mac schon installiert ist.

Die fertige Website liegt danach in `dist/`. Dieser Ordner ist alles, was auf
den Server muss – er funktioniert auf jedem Hosting für statische Seiten
(Vercel, Netlify, GitHub Pages, Cyon, ein normaler Webspace …).

## Brand Guide

Der Styleguide liegt unter `/brand-guide/` und ist im Fuss jeder Seite
verlinkt. Er ist die Quelle fuer alles, was unten steht:

- **Farbe** - nur `#00278F` und `#00217D`, dazu Weiss mit Deckkraft.
  Die *Ratio shading texture* sind fuenf Baender, Weiss auf Blau mit
  18 / 25 / 37 / 45 / 65 % Deckkraft. Ihre Breiten sind
  37 / 28 / 19 / 12 / 4 % der Flaeche - heller heisst schmaler. Die
  fuenf Baender decken eine
  Flaeche vollstaendig ab, ihre Reihenfolge ist zufaellig - mit zwei
  Regeln: der hellste und schmalste Anteil steht immer aussen, ganz links
  oder ganz rechts, nie dazwischen; und liegt viel Text oder ein Logo auf
  der Flaeche, traegt sie nur die drei schwaechsten Anteile
  (18 / 25 / 37 %) - wie hinter den Partnerlogos und bei den Beitraegen.
  Wie viele Toene eine Flaeche traegt, sagt `data-stripes` im Markup
  (`TOENE_VOLL` / `TOENE_RUHIG` in `build.py`).
  Beim Hover
  aendern sich nur die Anteile, nie die Toene - so springt keine Farbe.
- **Typografie** - drei Grade, mehr gibt es nicht: **Hero Titel**
  (Space Grotesk Bold, clamp 2.1-4.6rem) nur fuer den Satz im
  Titelbereich; **Subtitle** (Bold, clamp 1.8-2.6rem) fuer jede
  Ueberschrift darunter und den Subtext dazu - das Mass kommt von den
  Titeln der Arbeitspaketkarten; **Bodytext** (IBM Plex Sans Medium,
  clamp 1.15-1.38rem) fuer Lauftext, Labels, Kuerzel und Links. Die
  Grade stehen als `--fs-hero`, `--fs-sub` und `--fs-body` in `:root`.
  Letter Spacing -2 % im Titel, -1 % im Lauftext. Divider: 104 px breit,
  4 px stark, 52 % Weiss.
- **Raster** - vier gleich breite Spalten, auf allen Seiten dieselben.
  Das Mass kommt von den Arbeitspaketkarten; Spaltenzahl und Luecke
  stehen als `--grid-cols` und `--grid-gap` in `:root`. Was schmaler
  ist als die volle Breite, belegt ganze Spalten: Arbeitspakete und
  Beitraege vier pro Zeile, Partnerlogos und Karte zwei plus zwei,
  Titel und Nebenspalte drei plus eins, Portrait und Biografie eins
  plus drei, Deliverables zwei pro Zeile. Unter 1100 px werden daraus
  zwei Spalten, unter 620 px eine - alle Raster brechen gemeinsam um.
- **Streifenboxen** - `static/js/sr4eu.js` baut sie nach dieser Grammatik.
- **Shader** - `static/js/ribbon-bg.js` laeuft mit den Werten aus dem Guide.

## Ordner

| Ordner / Datei | Inhalt |
|---|---|
| `build.py` | Generator: baut `dist/` aus `src/` und `static/` |
| `src/layout.html` | Grundgerüst jeder Seite (head, Reihenfolge der Bausteine) |
| `src/partials/` | Kopf mit Navigation, Fuss, Hintergrundvideo, Farbverläufe |
| `src/pages/` | Inhalt je Seite, als sauberes HTML-Fragment |
| `src/data/institutes.json` | die zehn Institutsseiten (Titel, SEO-Text, Inhalt) |
| `src/data/pages.json` | Titel und SEO-Beschreibung der übrigen Seiten |
| `src/data/workpackages.json` | die acht Arbeitspakete (Titel, Lead, Text, Deliverables) |
| `src/data/cases.json` | die fünf Fallstudien (Sektor, Regionen, Institute, Text) |
| `src/data/partners.json` | die zehn Partner für das Logoraster |
| `src/partials/map.html` | die Europakarte als SVG (Titelbild und Partnerseite) |
| `static/js/ribbon-bg.js` | der WebGL-Hintergrund (Lichtband) |
| `static/css/sr4eu.css` | das ganze Design, nach Bereichen gegliedert |
| `static/js/sr4eu.js` | Menü, generative Streifen, Balken, Aufklapper, Karte |
| `static/img`, `video`, `docs`, `fonts` | Bilder (WebP), Video, PDFs, Schriften |
| `src/pages/brand-guide.html` | der Brand Guide – eine Seite wie jede andere, mit Kopf, Fuss und demselben System |
| `static/img/partners/white/` | dieselben Logos mit weissem Grund, wie geliefert (Download im Guide) |
| `tools/assets.py` | hat die Assets aus `../original-assets` aufbereitet |
| `tools/logos-alpha.py` | hat die Partnerlogos freigestellt (weisser Grund und Punzen zu Alpha); Originale in `tools/logos-original/` |
| `tools/extract.py` | hat die Inhalte einmalig aus der Webflow-Spiegelung geholt (läuft nur noch mit `--ueberschreiben`, würde sonst die Seiten überschreiben) |
| `dist/` | die gebaute Website (wird bei jedem Build neu erzeugt) |

`tools/` ist Werkzeug von der Migration und wird im Alltag nicht gebraucht –
nur `src/`, `static/` und `build.py`.

## Inhalte ändern

* **Text einer Seite:** die passende Datei in `src/pages/` bearbeiten.
* **Institutsseite oder Person:** `src/data/institutes.json` – pro Institut
  Titel, SEO-Beschreibung und der Inhalt als HTML.
* **Navigation, Fuss:** `src/partials/header.html` bzw. `footer.html`.
  Die aktive Seite wird über `{{current:/pfad/}}` automatisch markiert.
* **Arbeitspaket oder Fallstudie:** `src/data/workpackages.json` bzw.
  `src/data/cases.json` – die Karten und Leisten werden daraus erzeugt und
  erscheinen auf der Startseite, der jeweiligen Unterseite und (bei
  Deliverables) automatisch auch unter Downloads.
* **Partnerlogo:** Datei nach `static/img/partners/`, Eintrag in
  `src/data/partners.json`.
* **Neue Seite:** Fragment in `src/pages/` anlegen, in `build.py` unter
  `PAGES` eintragen (URL, Datei, Body-Klasse), Titel in `src/data/pages.json`.
  Wiederkehrende Bausteine holt man sich mit den Platzhaltern
  `{{workpackages}}`, `{{cases}}`, `{{partner-logos}}`, `{{downloads}}`
  und `{{map}}`.
* **Neues Bild:** nach `static/img/` legen und im HTML verlinken. Für mehrere
  Breiten (`srcset`) hilft `cwebp -q 80 -resize <breite> 0 quelle.png -o
  static/img/name-<breite>.webp`.

Nach jeder Änderung `python3 build.py` laufen lassen.

## Aufbau der Seiten

Alles scrollt vertikal. Es gibt kein horizontales Scrollen und keine
scrollgesteuerten Animationen mehr.

* **Startseite:** erster Bildschirm der Titel mit dem Balken, danach die drei
  Textblöcke (General, Goal, Relevance) untereinander – Stichwort links,
  Text rechts.
* **Cases und Workpackages:** ein Block pro Fall bzw. Arbeitspaket,
  untereinander. Innerhalb eines Blocks bleibt die Spaltenaufteilung mit dem
  weissen Strich links.
* **Abstände** kommen aus drei Werten in `:root`: `--block-gap` zwischen den
  Blöcken, `--stack-top` und `--stack-bottom` oben und unten. Einmal ändern
  wirkt auf allen Seiten.
* **Farbverläufe** oben und unten (`.top-fade`, `.bottom-fade`) sorgen dafür,
  dass Text sauber hinter dem festen Kopf und Fuss verschwindet.

Ein weiterer Block ist einfach ein weiteres `<div class="case">` bzw.
`<div class="intro-panel">` im Abschnitt `<section class="stack">`.

## Was sich bewegt

Alles steckt in `static/js/sr4eu.js` und ist kommentiert:

* **Hintergrund:** ein WebGL-Lichtband (`ribbon-bg.js`) statt des alten
  Videos. Sein Weg wird bei jedem Laden neu gewürfelt – `ribbonPath()` in
  `sr4eu.js` baut ihn als Richtungslauf (Bogen, S-Schwung, Haken oder
  Welle), dazu ein neuer Zufallswert für die Strähnen. Es reagiert leicht
  auf die Maus und liegt hinter allem. Ohne WebGL bleibt die Grundfarbe
  stehen.
* **Logo:** drei Zeilen, rechtsbündig zueinander; auf der letzten Zeile
  füllt der Balken den Platz links von „4 EU". Er ist genau so dick wie der
  Strich der Ziffer 4 (`--bar-h`) und liegt auf der Höhe ihres Querbalkens
  (`--bar-drop`). Die Animation ist die der alten Seite: Intro über 1,5 s,
  danach alle 2,5 Sekunden neue Anteile und Deckkraft.
* **Logo wandert in die Ecke:** beim Scrollen auf der Startseite schrumpft
  das grosse Logo und legt sich genau auf den Platz der Marke im Kopf. Das
  Grössenverhältnis kommt aus den Schriftgrössen der beiden Logos, deshalb
  sitzt es pixelgenau.
* **Generative Streifen:** jede Karte – Arbeitspaket, Fallstudie,
  Partnerlogo – liegt auf einer Fläche aus Streifen, deren Breiten und
  Deckkraft gewürfelt werden. Gewürfelt wird nur beim Hover; die Karte
  selbst wird dabei weder heller noch verschoben.
* **Arbeitspakete:** ein Klick auf eine Karte öffnet sie in einem Dialog
  über dem Raster. Vorher wuchs die Karte im Raster selbst – dabei rutschte
  alles darunter nach unten. Das Overlay lässt das Raster stehen; vom
  Browser kommen über `<dialog>.showModal()` Fokusfang, Esc und das
  Zurückgeben des Fokus. Wo der Browser View Transitions kann, wächst die
  angeklickte Karte in den Dialog hinein. Ohne `<dialog>` klappt die Karte
  auf wie zuvor.
* **Fallstudien:** ein Klick klappt die Beschreibung unter der Leiste auf.
* **Institutsseiten:** die freigestellten Portraits liegen auf einer
  Streifenfläche, wie die Partnerlogos.
* **Marker am rechten Rand** zeigen, in welchem Abschnitt man ist; die
  Leiste daneben läuft durchgehend am Rand entlang.
* **Europakarte:** die Länder flackern leicht; die acht Partnerländer sind
  verlinkt und führen auf die jeweilige Institutsseite. Die Kürzel dort
  sind als einzige nicht unterstrichen – sonst gilt: ein anklickbares
  Kürzel ist unterstrichen (`.inst-link`).
* **Mobiles Menü:** fährt von rechts herein, schliesst per Overlay, Klick auf
  einen Link oder Esc.

`prefers-reduced-motion` schaltet Lichtband, Würfeln, Flackern und das
Wandern des Logos ab – die Seiten bleiben vollständig bedienbar.

## Was gegenüber Webflow anders ist

* **Gleiche URLs** wie bisher, inklusive der Schreibweise `/activites/` und
  `/institutes/fhnw/` für die Universität Kreta (UOC). Beides stammt aus der
  alten Seite; wer es ändert, verliert bestehende Links.
* **Bilder** sind WebP in mehreren Breiten statt PNG: 127 MB wurden zu 9 MB.
* **Kein Hintergrundvideo mehr.** Den Platz nimmt der Shader ein. Die alten
  Dateien liegen noch in `static/video/`, werden aber nicht mehr nach `dist/`
  kopiert.
* **Schrift** Space Grotesk liegt lokal im Projekt, sie wird nicht mehr von
  Google geladen.
* **Kein Tracking:** der Intellimize-Code von Webflow ist weg.
* **Der Social-Feed** auf der Activities-Seite kommt weiterhin von Elfsight
  (`elfsightcdn.com`), das ist ein externer Dienst mit eigenem Konto.
* **Zwei kaputte E-Mail-Links** auf der FHNW-Seite (`mailto:→ adresse`) sind
  korrigiert.
* Formulare gibt es auf der Seite keine, es fällt also nichts weg.

## Abgleich mit dem Original

Der Nachbau war zuerst pixelgenau gegen die gespiegelte Live-Seite
(`../site`) geprüft. Danach wurde bewusst abgewichen: erst fiel das
horizontale Scrollen weg, dann kam mit dem Figma-Entwurf
`sr4eu_2027_figma draft.pdf` die jetzige Gestaltung – Lichtband im
Hintergrund, generative Flächen, Karten für die Arbeitspakete, Leisten für
die Fallstudien, Marker am rechten Rand.

Inhaltlich offen aus dem alten Bestand:

* **WP 2 und WP 5** tragen beide den Titel „European labour market resilience
  management"; im Originalinhalt steht es so.
* **WP 8** hiess dort „Outreach, engagement and impact", beschrieben ist aber
  Projektleitung – hier als „Project management and coordination" geführt.
* Das **Impressum** ist weiterhin leer und braucht einen Text vom Konsortium.
