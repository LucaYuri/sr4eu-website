/* =========================================================================
   SkillResilience4EU - Verhalten
   1. Hintergrund (WebGL-Lichtband)
   2. Mobiles Menue
   3. Streifenboxen, Ratio shading texture (Karten, Leisten, Logos)
   4. Balken im Logo
   5. Arbeitspakete auf- und zuklappen
   6. Fallstudien auf- und zuklappen
   7. Partnerlogo und Karte zeigen aufeinander; flackernde Laender
   Kein Framework, keine Abhaengigkeiten.
   ========================================================================= */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var timers = [];
  var tickers = [];   /* [Funktion, Abstand] - laeuft nach einem Tabwechsel weiter */

  function tick(fn, every) {
    tickers.push([fn, every]);
    if (!reduceMotion) timers.push(setInterval(fn, every));
  }

  function each(list, fn) { Array.prototype.forEach.call(list, fn); }

  /* --- 1. Hintergrund ----------------------------------------------------- */
  /* Der Weg des Bandes wird bei jedem Laden neu gewuerfelt - dieselbe
     Grammatik wie im Brand Guide unter "Neu wuerfeln". Der Pfad entsteht
     als Richtungslauf: der Kurs dreht unterwegs weiter, je nach Form
     gleichmaessig (Bogen), hin und zurueck (S-Schwung), spaet und stark
     (Haken) oder als Welle mit Drall. Startrichtung, Drehsinn und
     Groesse sind zufaellig, das Band laeuft aber immer ueber den Rand
     hinaus - es bleibt ein Band, nie eine Schlaufe im Bild. */
  function ribbonPath() {
    var n = 22,
        form = Math.floor(Math.random() * 4),
        a = 0.6 + Math.random() * 1.3,
        ph = Math.random() * 6.2831853,
        turn = (0.7 + Math.random() * 2.5) * (Math.random() < 0.5 ? -1 : 1),
        start = Math.random() * 6.2831853,
        pts = [], x = 0, y = 0, i, t, w, h;
    for (i = 0; i < n; i++) {
      t = i / (n - 1);
      if (form === 0) w = t;                                    /* Bogen */
      else if (form === 1) w = Math.sin(t * 3.14159 * a + ph);  /* S-Schwung */
      else if (form === 2) w = t * t;                           /* Haken */
      else w = Math.sin(t * 6.2831853 * a + ph) * 0.5 + t * 0.5;/* Welle */
      pts.push([x, y]);
      h = start + turn * w;
      x += Math.cos(h);
      y += Math.sin(h);
    }
    /* mittig in den Ausschnitt legen und so gross ziehen, dass das Band
       sicher ueber den Rand hinauslaeuft */
    var xs = pts.map(function (p) { return p[0]; }),
        ys = pts.map(function (p) { return p[1]; }),
        cx = (Math.min.apply(null, xs) + Math.max.apply(null, xs)) / 2,
        cy = (Math.min.apply(null, ys) + Math.max.apply(null, ys)) / 2,
        span = Math.max(Math.max.apply(null, xs) - Math.min.apply(null, xs),
                        Math.max.apply(null, ys) - Math.min.apply(null, ys)) || 1,
        k = (820 + Math.random() * 420) / span;
    return pts.map(function (p) {
      return [Math.round(480 + (p[0] - cx) * k), Math.round(270 + (p[1] - cy) * k)];
    });
  }

  /* Der Brand Guide wuerfelt denselben Weg - darum liegt die Funktion
     offen. Sonst braucht sie niemand. */
  window.SR4EU = window.SR4EU || {};
  window.SR4EU.ribbonPath = ribbonPath;

  function background() {
    var canvas = document.getElementById("ribbon-bg");
    if (!canvas || !window.RibbonBG) return;
    /* Werte wie im Brand Guide eingestellt (Abschnitt "Generativer Shader") */
    window.RibbonBG.init(canvas, {
      background: "#00278f",
      speed: reduceMotion ? 0 : 0.23,
      width: 0.97,
      intensity: 0.39,
      tones: 0.67,
      highlights: 1.26,
      wisps: 1.08,
      waves: 1.19,
      twitch: 0.89,
      fibers: 0.79,
      texture: 0.28,
      drift: reduceMotion ? 0 : 0.29,
      mouse: reduceMotion ? 0 : 0.3,
      radius: 0.32,
      zoom: 1,
      panX: 0.002,
      panY: 0,
      /* Weg und Strähnen sind bei jedem Laden andere. */
      path: ribbonPath(),
      seed: 1 + Math.floor(Math.random() * 999)
    });
  }

  /* --- 2. Mobiles Menue --------------------------------------------------- */
  function menu() {
    var toggle = document.querySelector("[data-menu-toggle]");
    var overlay = document.querySelector("[data-menu-close]");
    var nav = document.getElementById("nav");
    if (!toggle || !nav) return;

    function setOpen(open) {
      document.body.classList.toggle("menu-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      if (overlay) overlay.hidden = !open;
    }

    toggle.addEventListener("click", function () {
      setOpen(!document.body.classList.contains("menu-open"));
    });
    if (overlay) overlay.addEventListener("click", function () { setOpen(false); });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) setOpen(false);
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setOpen(false);
    });
    setOpen(false);
  }

  /* --- 3. Streifenboxen (Ratio shading texture) ----------------------------
     Brand Guide: fuenf Toene, Weiss auf Blau mit 18 / 25 / 37 / 45 / 65 %
     Deckkraft. Ihre Breiten sind 37 / 28 / 19 / 12 / 4 % der Flaeche -
     heller heisst schmaler. Die fuenf Baender decken die Flaeche
     vollstaendig ab, ihre
     Reihenfolge ist je Flaeche zufaellig - mit einer Regel: der hellste
     und schmalste Anteil steht immer aussen, ganz links oder ganz rechts,
     nie dazwischen.

     Die Toene stehen pro Flaeche fest - beim Hover aendern sich nur die
     Anteile, sanft groesser und kleiner. So springt keine Farbe, es ist
     derselbe Wechsel wie beim Balken im Logo.                               */
  var RATIO = [
    /* [Deckkraft, Breite in Prozent der Flaeche] */
    [0.18, 37],
    [0.25, 28],
    [0.37, 19],
    [0.45, 12],
    [0.65, 4]
  ];
  var BREATH = 0.18;        /* wie stark ein Anteil atmet */

  function shuffled(list) {
    var a = list.slice(), i, j, t;
    for (i = a.length - 1; i > 0; i--) {
      j = Math.floor(Math.random() * (i + 1));
      t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  /* Reihenfolge einmal je Flaeche wuerfeln. Zwei Regeln:

     1. Der hellste der verwendeten Toene steht immer aussen - ganz links
        oder ganz rechts, nie dazwischen.
     2. data-stripes sagt, wie viele Toene die Flaeche traegt. Liegt viel
        Text oder ein Logo darauf, sind es nur die drei schwaechsten
        (18 / 25 / 37 %), sonst alle fuenf. So bleiben Schrift und Marke
        auf jedem Streifen ruhig.

     Danach steht die Reihenfolge fest, damit beim Hover keine Farbe
     springt. */
  function layout(field) {
    var count = parseInt(field.getAttribute("data-stripes"), 10);
    if (!(count >= 2)) count = RATIO.length;
    var tones = RATIO.slice(0, Math.min(count, RATIO.length));
    var order = shuffled(tones.slice(0, tones.length - 1));
    var brightest = tones[tones.length - 1];
    if (Math.random() < 0.5) order.unshift(brightest);
    else order.push(brightest);
    field.textContent = "";
    order.forEach(function (part) {
      var band = document.createElement("i");
      band.style.opacity = part[0];
      field.appendChild(band);
    });
    return order;
  }

  function roll(field) {
    var order = field._order;
    if (!order || !field.children.length) order = field._order = layout(field);

    /* jeder Anteil atmet um seinen Sollwert, die Summe bleibt die Flaeche */
    var shares = order.map(function (part) {
      return part[1] * (1 - BREATH + Math.random() * BREATH * 2);
    });
    var sum = 0, i;
    for (i = 0; i < shares.length; i++) sum += shares[i];

    var kids = field.children, x = 0;
    for (i = 0; i < shares.length; i++) {
      var w = shares[i] / sum * 100;
      kids[i].style.left = x.toFixed(2) + "%";
      kids[i].style.width = w.toFixed(2) + "%";
      x += w;
    }
  }

  function stripes() {
    var fields = document.querySelectorAll(".stripes");
    each(fields, function (field) {
      roll(field);
      var mode = field.getAttribute("data-stripes-mode");
      var card = field.parentElement;
      if (mode === "hover" && card) {
        card.addEventListener("pointerenter", function () { roll(field); });
        card.addEventListener("focusin", function () { roll(field); });
      }
      /* "live" wechselt von selbst, langsam - die Toene bleiben, nur die
         Anteile wandern. */
      if (mode === "live") {
        tick(function () { roll(field); }, 2500);
      }
    });
  }

  /* --- 4. Balken im Logo --------------------------------------------------- */
  function logoBar() {
    var segments = document.querySelectorAll(".logo-bar-segment");
    if (!segments.length) return;

    function shuffle() {
      var values = [], total = 0, i;
      for (i = 0; i < segments.length; i++) {
        var v = Math.random();
        values.push(v);
        total += v;
      }
      if (!total) return;
      for (i = 0; i < segments.length; i++) {
        segments[i].style.flexGrow = (values[i] / total) * segments.length;
        /* Brand Guide, Balken im Logo: Weiss von 37 bis 100 % */
        segments[i].style.opacity = (0.37 + Math.random() * 0.63).toFixed(2);
      }
    }

    shuffle();
    tick(shuffle, 1250);
  }

  /* --- gemeinsame Hilfe: Layoutwechsel weich machen -------------------------
     Wo der Browser View Transitions kann, morpht er die Karte von der
     Spaltenbreite auf die volle Breite. Sonst klappt nur der Text auf.       */
  function morph(fn) {
    if (reduceMotion || !document.startViewTransition) { fn(); return; }
    /* Jede Karte bekommt fuer die Dauer des Wechsels einen eigenen Namen.
       Nur benannte Elemente werden einzeln gemorpht - ohne das gleitet die
       geoeffnete Karte, die uebrigen springen an ihren neuen Platz. */
    var cards = document.querySelectorAll(".wp");
    each(cards, function (card, i) {
      card.style.viewTransitionName = "wp-card-" + (i + 1);
    });
    document.documentElement.classList.add("is-morphing");
    var run = document.startViewTransition(fn);
    run.finished.then(cleanup, cleanup);
    function cleanup() {
      document.documentElement.classList.remove("is-morphing");
      /* Namen wieder abraeumen: sie duerfen immer nur waehrend eines
         Wechsels vergeben sein, sonst bricht der naechste. */
      each(cards, function (card) { card.style.viewTransitionName = ""; });
    }
  }

  /* --- 5. Arbeitspakete ----------------------------------------------------
     Ein Klick auf eine Karte oeffnet sie in einem Dialog ueber dem Raster.
     Vorher wuchs die Karte im Raster selbst - dabei rutschte alles
     darunter nach unten, was beim Lesen stoert. Das Overlay laesst das
     Raster stehen; der Browser bringt mit <dialog>.showModal() den
     Fokusfang, Esc zum Schliessen und das Zurueckgeben des Fokus mit.

     Wo der Browser View Transitions kann, waechst die angeklickte Karte
     in den Dialog hinein: der Name "wp-open" liegt vorher auf der Karte
     und waehrend des Wechsels auf dem Dialog - immer nur auf einem von
     beiden, sonst bricht der Wechsel.

     Kann der Browser kein <dialog>, klappt die Karte auf wie bisher.     */
  function packages() {
    var cards = document.querySelectorAll(".wp");
    if (!cards.length) return;
    var dialog = document.querySelector(".wp-dialog");
    if (dialog && typeof dialog.showModal === "function") {
      packagesDialog(cards, dialog);
    } else {
      packagesInline(cards);
    }
  }

  function packagesDialog(cards, dialog) {
    var panel = dialog.querySelector(".wp-dialog-panel");
    var field = dialog.querySelector(".stripes");
    var elNo = dialog.querySelector(".wp-dialog-no");
    var elTitle = dialog.querySelector("#wp-dialog-title");
    var elLead = dialog.querySelector(".wp-dialog-lead");
    var elBody = dialog.querySelector(".wp-dialog-body");
    var offen = null;

    function uebernehmen(ziel, quelle) {
      ziel.innerHTML = "";
      if (!quelle) return;
      each(quelle.childNodes, function (knoten) {
        ziel.appendChild(knoten.cloneNode(true));
      });
    }

    function wechsel(fn) {
      if (reduceMotion || !document.startViewTransition) { fn(); return null; }
      return document.startViewTransition(fn);
    }

    function oeffnen(card) {
      offen = card;
      uebernehmen(elNo, card.querySelector(".wp-no"));
      uebernehmen(elTitle, card.querySelector(".wp-title"));
      uebernehmen(elLead, card.querySelector(".wp-lead"));
      uebernehmen(elBody, card.querySelector(".wp-detail-inner"));
      if (field) roll(field);
      card.style.viewTransitionName = "wp-open";
      var run = wechsel(function () {
        card.style.viewTransitionName = "";
        panel.style.viewTransitionName = "wp-open";
        dialog.showModal();
      });
      if (!run) { panel.style.viewTransitionName = ""; dialog.showModal(); }
    }

    function schliessen() {
      var card = offen;
      offen = null;
      var run = wechsel(function () {
        panel.style.viewTransitionName = "";
        if (card) card.style.viewTransitionName = "wp-open";
        dialog.close();
      });
      function aufraeumen() { if (card) card.style.viewTransitionName = ""; }
      if (run) run.finished.then(aufraeumen, aufraeumen); else {
        panel.style.viewTransitionName = "";
        dialog.close();
      }
    }

    each(cards, function (card) {
      var hit = card.querySelector(".wp-hit");
      if (!hit) return;
      hit.setAttribute("aria-haspopup", "dialog");
      hit.removeAttribute("aria-controls");
      hit.addEventListener("click", function () { oeffnen(card); });
    });

    /* Klick auf die Flaeche neben dem Feld schliesst - das Feld selbst
       faengt seine eigenen Klicks ab. */
    dialog.addEventListener("click", function (e) {
      if (e.target === dialog) schliessen();
    });
    /* Esc geht durch denselben Weg, damit es auch zurueckmorpht. */
    dialog.addEventListener("cancel", function (e) {
      e.preventDefault();
      schliessen();
    });
    var close = dialog.querySelector(".wp-dialog-close");
    if (close) close.addEventListener("click", schliessen);
  }

  /* Rueckfall fuer Browser ohne <dialog>: die Karte klappt im Raster auf. */
  function packagesInline(cards) {
    each(cards, function (card) {
      var hit = card.querySelector(".wp-hit");
      var detail = card.querySelector(".wp-detail");
      var field = card.querySelector(".stripes");
      var label = card.querySelector(".sr-only");
      var title = (card.querySelector(".wp-title") || {}).textContent || "";
      var no = (card.querySelector(".wp-no") || {}).textContent || "";
      if (!hit || !detail) return;
      hit.setAttribute("aria-expanded", "false");

      hit.addEventListener("click", function () {
        var open = !card.classList.contains("is-open");
        if (field) roll(field);
        if (open) detail.hidden = false;
        morph(function () {
          card.classList.toggle("is-open", open);
          hit.setAttribute("aria-expanded", open ? "true" : "false");
          if (label) label.textContent = no + ", " + title +
            (open ? " - hide description" : " - show description");
        });
        if (!open) {
          window.setTimeout(function () {
            if (!card.classList.contains("is-open")) detail.hidden = true;
          }, reduceMotion ? 0 : 520);
        }
      });
    });
  }

  /* --- 6. Fallstudien ------------------------------------------------------- */
  function cases() {
    var bars = document.querySelectorAll(".case-hit");
    if (!bars.length) return;

    each(bars, function (trigger) {
      var card = trigger.closest(".case");
      var detail = document.getElementById(trigger.getAttribute("aria-controls"));
      if (!card || !detail) return;
      trigger.addEventListener("click", function () {
        var open = trigger.getAttribute("aria-expanded") !== "true";
        if (open) detail.hidden = false;
        requestAnimationFrame(function () {
          card.classList.toggle("is-open", open);
          trigger.setAttribute("aria-expanded", open ? "true" : "false");
        });
        if (!open) {
          window.setTimeout(function () {
            if (!card.classList.contains("is-open")) detail.hidden = true;
          }, reduceMotion ? 0 : 520);
        }
      });
    });
  }

  /* --- 7a. Partnerlogo und Karte zeigen aufeinander --------------------------
     Zeigt man auf ein Logo, bleibt auf der Karte nur diese Hochschule
     stehen, die uebrigen blenden ab - und in die andere Richtung genauso.
     Verbunden sind beide ueber den Slug der Institutsseite.

     Gehorcht wird dem Zeiger am Container, nicht an jeder Kachel: zwischen
     den Kacheln liegt eine Luecke, und bei einem Wechsel wuerde sonst kurz
     alles abblenden und wieder aufblenden - das flackert.                   */
  function partnerMap() {
    var grid = document.querySelector(".home-partners .plogo-grid");
    var map = document.querySelector(".home-map");
    if (!grid || !map) return;

    var links = map.querySelectorAll('a[href^="/institutes/"]');
    var logos = grid.querySelectorAll(".plogo[data-inst]");
    if (!links.length || !logos.length) return;

    var current = null;

    function slugOf(href) {
      return href.replace(/^\/institutes\//, "").replace(/\/$/, "");
    }

    /* Marker und Kuerzel sind in der Datei getrennte Links. Ueber beide
       zusammen kommt ein gemeinsamer, unsichtbarer Trefferbereich - sonst
       setzt es beim Wechsel dazwischen jedes Mal kurz zurueck. */
    function hitboxes() {
      var svg = map.querySelector("svg");
      if (!svg || !svg.createSVGRect) return;
      var boxes = {};

      each(links, function (a) {
        /* Zu jedem Institut gehoert auch ein Link um die ganze
           Landesflaeche - der zaehlt hier nicht mit, sonst waere der
           Trefferbereich so gross wie das Land. */
        if (a.querySelector(".country")) return;
        var slug = slugOf(a.getAttribute("href"));
        var b;
        try { b = a.getBBox(); } catch (e) { return; }
        if (!b || !b.width) return;
        var box = boxes[slug];
        if (!box) {
          boxes[slug] = { x1: b.x, y1: b.y, x2: b.x + b.width, y2: b.y + b.height };
        } else {
          box.x1 = Math.min(box.x1, b.x);
          box.y1 = Math.min(box.y1, b.y);
          box.x2 = Math.max(box.x2, b.x + b.width);
          box.y2 = Math.max(box.y2, b.y + b.height);
        }
      });

      var NS = "http://www.w3.org/2000/svg";
      var pad = 2;   /* knapp, damit eng benachbarte Marker sich nicht ueberlagern */
      Object.keys(boxes).forEach(function (slug) {
        var box = boxes[slug];
        var a = document.createElementNS(NS, "a");
        a.setAttributeNS("http://www.w3.org/1999/xlink", "href", "/institutes/" + slug + "/");
        a.setAttribute("href", "/institutes/" + slug + "/");
        a.setAttribute("class", "map-hit");
        /* Erkannt wird ueber data-inst: bei SVG-Ankern greift ein
           Selektor auf das href-Attribut nicht zuverlaessig. */
        a.setAttribute("data-inst", slug);
        var r = document.createElementNS(NS, "rect");
        r.setAttribute("x", box.x1 - pad);
        r.setAttribute("y", box.y1 - pad);
        r.setAttribute("width", box.x2 - box.x1 + pad * 2);
        r.setAttribute("height", box.y2 - box.y1 + pad * 2);
        r.setAttribute("fill", "transparent");
        a.appendChild(r);
        svg.appendChild(a);
      });
    }

    function pick(slug) {
      if (slug === current) return;
      current = slug;
      var on = !!slug;
      map.classList.toggle("is-picking", on);
      grid.classList.toggle("is-picking", on);
      each(links, function (a) {
        a.classList.toggle("is-pick", on && slugOf(a.getAttribute("href")) === slug);
      });
      each(logos, function (el) {
        el.classList.toggle("is-pick", on && el.getAttribute("data-inst") === slug);
      });
    }

    function watch(box, find, sticky) {
      function over(e) {
        var hit = find(e.target);
        if (hit) pick(hit);
      }
      box.addEventListener("pointerover", over);
      box.addEventListener("focusin", over);
      /* pointerout steigt auf - pointerleave nicht, und die Karte selbst
         nimmt keine Maus an. Zurueckgesetzt wird erst, wenn der Zeiger den
         ganzen Container verlaesst; im Raster liegt zwischen den Kacheln
         sonst eine Luecke, und es wuerde bei jedem Wechsel flackern.       */
      box.addEventListener("pointerout", function (e) {
        var to = e.relatedTarget;
        if (!to || !box.contains(to)) { pick(null); return; }
        if (!sticky && !find(to)) pick(null);
      });
      box.addEventListener("focusout", function (e) {
        var to = e.relatedTarget;
        if (!to || !box.contains(to)) pick(null);
      });
    }

    watch(grid, function (t) {
      var el = t.closest ? t.closest(".plogo[data-inst]") : null;
      return el && el.getAttribute("data-inst");
    }, true);
    hitboxes();
    watch(map, function (t) {
      if (!t.closest) return null;
      var hit = t.closest("[data-inst]");
      if (hit) return hit.getAttribute("data-inst");
      var el = t.closest('a[href^="/institutes/"]');
      return el && slugOf(el.getAttribute("href"));
    }, true);
  }

  /* --- 7b. Karte -------------------------------------------------------------- */
  function mapFlicker() {
    var countries = document.querySelectorAll(".country");
    if (!countries.length || reduceMotion) return;
    each(countries, function (el) {
      (function update() {
        el.style.opacity = (Math.random() * 0.45 + 0.35).toFixed(2);
        setTimeout(update, 1000 + Math.random() * 3000);
      })();
    });
  }

  function init() {
    background();
    menu();
    stripes();
    logoBar();
    packages();
    cases();
    partnerMap();
    mapFlicker();
  }

  /* Im Hintergrund laufen keine Takte - beim Zurueckkommen starten alle
     wieder, nicht nur der Balken im Logo. */
  document.addEventListener("visibilitychange", function () {
    if (document.hidden) {
      timers.forEach(clearInterval);
      timers.length = 0;
    } else if (!timers.length && !reduceMotion) {
      tickers.forEach(function (t) {
        t[0]();
        timers.push(setInterval(t[0], t[1]));
      });
    }
  });

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
