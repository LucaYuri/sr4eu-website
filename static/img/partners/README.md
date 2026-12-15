# Partnerlogos

Die zehn Logos der Partnerinstitutionen, herausgeschnitten aus der
Logo-Kachel in `Partners.pdf` (Figma-Export, Dezember 2026). Weisser
Hintergrund, exakt auf den Inhalt beschnitten (kein weisser Rand).

Die Quelle ist ein JPEG mit 2514 x 508 Pixel fuer das ganze 5x2-Raster,
daraus ergeben sich 112 bis 326 Pixel Breite pro Logo. Fuer eine
Darstellung bis etwa 200 Pixel reicht das; fuer groessere Verwendung die
Originaldateien bei den Instituten anfragen.

**Freigestellt.** Die Dateien hier tragen inzwischen einen Alphakanal:
`python3 tools/logos-alpha.py` hat den weissen Grund weggenommen - den
vom Rand her zusammenhaengenden und dazu jede eingeschlossene weisse
Insel bis 400 Pixel, also die Punzen: das Weiss im "o", im "R", im "b".
Groessere weisse Inseln sind gewollte Flaechen und stehen weiter: die
Buchstaben im roten Feld der LSE (rund 430 Pixel) und die Scheibe im
Simplon-Zeichen (rund 1900). So wird auf der Startseite alles Weisse
gleich abgeblendet und nur die Farbe des Logos steht voll.

Die Originale mit weissem Grund liegen in `tools/logos-original/`. Wer
die Schwellen aendert (`HELL`, `VOLL`, `PUNZE` im Werkzeug), kopiert sie
zurueck und laesst `tools/logos-alpha.py` erneut laufen - auf Dateien,
die schon Alpha haben, ruehrt es nicht.

| Datei | Institution | Land |
|---|---|---|
| `logo-western-norway-university-of-applied-sciences.png` | Western Norway University of Applied Sciences | Norwegen |
| `logo-utrecht-university.png` | Utrecht University | Niederlande |
| `logo-london-school-of-economics.png` | The London School of Economics and Political Science | Vereinigtes Koenigreich |
| `logo-university-of-warsaw.png` | University of Warsaw | Polen |
| `logo-boku-university.png` | BOKU University | Oesterreich |
| `logo-university-of-crete.png` | University of Crete | Griechenland |
| `logo-bfi-wien.png` | bfi – Berufsfoerderungsinstitut Wien | Oesterreich |
| `logo-fhnw-northwestern-switzerland.png` | FHNW – University of Applied Sciences and Arts Northwestern Switzerland | Schweiz |
| `logo-simplon.png` | Simplon | Frankreich |
| `logo-municipality-of-platanias.png` | Municipality of Platanias | Griechenland |
