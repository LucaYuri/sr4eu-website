#!/usr/bin/env python3
"""Weissen Grund aus den Partnerlogos nehmen.

Die zehn Logos kamen als PNG mit deckendem weissem Grund aus Webflow.
Damit auf der Startseite nur die Flaeche abgeblendet wird und das Logo
selbst in voller Farbe steht, braucht es einen Alphakanal: dieses
Werkzeug stellt die Dateien frei.

    python3 tools/logos-alpha.py          freistellen (Originale werden gesichert)
    python3 tools/logos-alpha.py --pruefen  nur berichten, nichts schreiben

Weggenommen wird das Weiss, das vom Rand her zusammenhaengt, und dazu
jede eingeschlossene weisse Insel bis PUNZE Pixel - die Punzen, also das
Weiss im "o", im "R", im "b". Groessere weisse Inseln sind gewollte
Flaechen und bleiben stehen: die Buchstaben im roten Feld der LSE, die
Scheibe im Simplon-Zeichen. Der Rand der Buchstaben ist weich: dort wird
die Deckkraft aus der Helligkeit gerechnet und die Farbe zurueckgerechnet,
sonst bliebe ein heller Saum.

Braucht nur Python 3 (zlib), wie der Rest des Projekts.
"""
import os
import struct
import sys
import zlib
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
LOGOS = os.path.join(HERE, "..", "static", "img", "partners")
BACKUP = os.path.join(HERE, "logos-original")

# Ab VOLL aufwaerts ist ein Pixel ganz weg - die Quelldateien haben einen
# leicht verrauschten Grund (250-255), der sonst als heller Flaum stehen
# bliebe. Zwischen HELL und VOLL laeuft die Deckkraft weich aus, das ist
# die angegraute Kante der Buchstaben.
HELL = 228
VOLL = 248

# Eingeschlossene weisse Inseln bis zu dieser Flaeche (in Pixeln) gelten
# als Punze und fallen mit weg. Die groessten Punzen im Bestand sind die
# Bauche von "o" und "p" im Simplon-Schriftzug (etwa 270 px), die
# kleinste gewollte weisse Flaeche sind die Buchstaben im roten Feld der
# LSE (etwa 430 px) - dazwischen liegt die Schwelle.
PUNZE = 400


def lesen(path):
    """PNG (8 Bit, RGB oder RGBA, nicht interlaced) zu (w, h, kanaele, bytes)."""
    raw = open(path, "rb").read()
    pos, idat, ihdr = 8, b"", None
    while pos < len(raw):
        ln, typ = struct.unpack(">I4s", raw[pos:pos + 8])
        data = raw[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if typ == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", data)
        elif typ == b"IDAT":
            idat += data
    w, h, bd, ct, _, _, il = ihdr
    if bd != 8 or ct not in (2, 6) or il != 0:
        sys.exit("%s: nur 8-Bit-RGB(A) ohne Interlace" % os.path.basename(path))
    bpp = 3 if ct == 2 else 4
    px = zlib.decompress(idat)
    stride = w * bpp
    out, prev, i = bytearray(), bytearray(stride), 0
    for _ in range(h):
        f = px[i]; i += 1
        line = bytearray(px[i:i + stride]); i += stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        out += line
        prev = line
    return w, h, bpp, bytes(out)


def schreiben(path, w, h, rgba):
    """RGBA-PNG, jede Zeile ungefiltert - die Dateien sind klein."""
    roh = bytearray()
    for y in range(h):
        roh.append(0)
        roh += rgba[y * w * 4:(y + 1) * w * 4]

    def chunk(typ, data):
        return (struct.pack(">I", len(data)) + typ + data
                + struct.pack(">I", zlib.crc32(typ + data) & 0xffffffff))

    open(path, "wb").write(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(roh), 9))
        + chunk(b"IEND", b""))


def freistellen(w, h, bpp, d):
    """Grund und Punzen wegnehmen, den Saum weich halten."""
    def lum(i):
        return (d[i] * 299 + d[i + 1] * 587 + d[i + 2] * 114) // 1000

    hell = bytearray(1 if lum(p * bpp) >= HELL else 0 for p in range(w * h))

    def nachbarn(p):
        x, y = p % w, p // w
        if x > 0: yield p - 1
        if x < w - 1: yield p + 1
        if y > 0: yield p - w
        if y < h - 1: yield p + w

    def fuellen(start, ziel):
        """Zusammenhaengendes Helles ab start einsammeln."""
        q = deque([start]); ziel[start] = 1; cells = [start]
        while q:
            for n in nachbarn(q.popleft()):
                if hell[n] and not ziel[n]:
                    ziel[n] = 1; q.append(n); cells.append(n)
        return cells

    grund = bytearray(w * h)          # 1 = faellt weg
    for x in range(w):
        for p in (x, (h - 1) * w + x):
            if hell[p] and not grund[p]: fuellen(p, grund)
    for y in range(h):
        for p in (y * w, y * w + w - 1):
            if hell[p] and not grund[p]: fuellen(p, grund)

    # Was jetzt noch hell ist, liegt eingeschlossen im Logo. Kleine Inseln
    # sind Punzen und fallen mit weg, grosse sind gewollte Flaechen.
    gesehen = bytearray(grund)
    for p in range(w * h):
        if hell[p] and not gesehen[p]:
            insel = fuellen(p, gesehen)
            if len(insel) <= PUNZE:
                for q_ in insel:
                    grund[q_] = 1

    rgba = bytearray(w * h * 4)
    weg = 0
    for p in range(w * h):
        i, o = p * bpp, p * 4
        r, g, b = d[i], d[i + 1], d[i + 2]
        if not grund[p]:
            rgba[o:o + 4] = bytes((r, g, b, d[i + 3] if bpp == 4 else 255))
            continue
        # Deckkraft aus der Helligkeit: heller Grund faellt ganz weg, der
        # angrauten Kante bleibt ein Rest.
        a = int(round(255 * (VOLL - lum(i)) / (VOLL - HELL)))
        a = max(0, min(255, a))
        if a == 0:
            weg += 1
            rgba[o:o + 4] = b"\0\0\0\0"
        else:
            # Der Pixel ist eine Mischung aus Logofarbe und Weiss - die
            # Logofarbe zurueckrechnen, sonst saeumt es hell.
            f = a / 255.0
            rgba[o:o + 4] = bytes(tuple(
                max(0, min(255, int(round((c - 255 * (1 - f)) / f))))
                for c in (r, g, b)) + (a,))
    return bytes(rgba), weg


def main():
    pruefen = "--pruefen" in sys.argv
    if not pruefen:
        os.makedirs(BACKUP, exist_ok=True)
    for name in sorted(os.listdir(LOGOS)):
        if not name.endswith(".png"):
            continue
        pfad = os.path.join(LOGOS, name)
        w, h, bpp, d = lesen(pfad)
        if bpp == 4:
            print("%-56s hat schon Alpha - uebersprungen" % name)
            continue
        rgba, weg = freistellen(w, h, bpp, d)
        anteil = round(100 * weg / (w * h))
        if pruefen:
            print("%-56s %dx%d, %d%% Grund" % (name, w, h, anteil))
            continue
        sicher = os.path.join(BACKUP, name)
        if not os.path.exists(sicher):
            open(sicher, "wb").write(open(pfad, "rb").read())
        schreiben(pfad, w, h, rgba)
        print("%-56s freigestellt, %d%% Grund weg" % (name, anteil))


if __name__ == "__main__":
    main()
