# Wie entwickeln sich die anfänglichen Hemisphären im laufenden Modell?

Die [Prüfung mit zwei Reihenfolgen](visual_hemispheres.md)
verwendet feste Verbindungen. Im regulären Sehmodell können
Kontakte wachsen und verschwinden. Hier fragen wir, wie
häufig die neuen Verbindungen innerhalb der ursprünglichen
Hemisphären bleiben.

Im offenen Vorlauf auf Start 42 mit vier Teilen und jeweils
vier Zellgruppen entstanden im VGA-Gast 190 Kontakte. Von den
180 am Ende vorhandenen neuen Kontakten blieben 36 innerhalb
eines Teils. Von den 247 erhaltenen ursprünglichen Kontakten
blieben 185 innerhalb eines Teils. Dieser Vorlauf gehört
nicht zur folgenden Stichprobe.

## Versuchsaufbau

Wir verwenden die neuen Starts 32000 bis 32023 im regulären
`nerva-vm smoke` mit dem kortikalen Standardprofil, automatischer
Paarregel, Homöostase, Rückführung ausgeführter Aktionen, 64 × 64
Helligkeitssensoren, 256 Kernzellen und voller Tastatur. Jeder
Lauf startet eine frische lokale VM mit der VGA-Testdiskette
und beobachtet 40 aufeinanderfolgende Fenster zu je 50 ms.

Pro Start vergleichen wir die räumliche Standardschaltung, die
gemischte Schaltung mit 1, 2, 3, 4, 6, 8 und 16 Teilen und zwei
weitere Varianten mit vier Teilen und je vier Schichten oder
Zellgruppen. Zwischen mehreren Teilen gibt es anfangs eine
Brücke zur nächsten Hemisphäre pro Zelle. Für die räumliche
Schaltung und die vier Teile mit Zellgruppen gibt es jeweils
einen weiteren Lauf mit `--fixed-topology`. Dieser hält die
Kontakte fest und lässt das Gewichtslernen an. Damit ergeben
sich 24 Starts mit je zwölf Sitzungen.

Das Modell erhält keine Information über die anfänglichen
Gruppengrenzen als zusätzliche Wachstumsregel. Die Zellen
behalten ihre räumliche Lage. Lokale Kandidatensuche und
Abbau folgen der üblichen Entwicklung des Modells. Alle
Tasten wirken nur auf den eigenen Gast. Bildwechsel sind
möglich und werden berichtet. Kein Lauf wird aufgrund der
gewählten Tasten oder eines Bildwechsels aussortiert.

## Vorab festgelegte Auswertung

Die drei Schaltungen mit vier Hemisphären und freier
Entwicklung sind die Hauptvergleiche. Wir messen je Lauf
den Anteil der Kontakte innerhalb derselben Hemisphäre
in zwei Gruppen am Ende der Sitzung.

* Ursprüngliche Kontakte, deren Kennung vom ersten bis zum
  letzten Fenster erhalten ist.
* Während der Sitzung entstandene Kontakte, die am Ende noch
  bestehen. Ein neu gebildeter Kontakt zwischen zwei ehemals
  verbundenen Zellen zählt als neu.

Bei mindestens 18 von 24 Starts muss der Anteil innerhalb
einer Hemisphäre bei den neuen Kontakten um mindestens
20 Prozentpunkte kleiner sein als bei den erhaltenen
ursprünglichen Kontakten. Wir entscheiden das für jede der
drei Schaltungen einzeln. Eine leere Gruppe zählt als
fehlender Nachweis, ein unvollständiges Protokoll als
Fehler.

Wir berichten auch, wie weit Quelle und Ziel räumlich
auseinanderliegen, wie viele neue Kontakte später entfallen,
wie sich der Anteil innerer Kontakte bei anderer Teilzahl
verändert und wann die Tastenauswahl gegenüber der festen
Topologie erstmals abweicht. Dabei trennen wir Abweichungen,
vor denen bereits eine andere Bildeingabe beobachtet wurde.
Diese Auswertungen sind beschreibend. Ein Vergleich mit
zufällig zugeteilten Gruppen gleicher Größe dient als
Orientierung. Er kontrolliert die lokale Kandidatensuche
und Aktivität der Zellen nicht.

Für jeden Lauf müssen die von `--core-graph` ausgegebenen
Kontakte und sämtliche Einträge in `structure.csv` zusammenpassen.
Wir bauen den Endzustand aus dem ersten Zustand und allen
Änderungen in ihrer zeitlichen Reihenfolge wieder auf. Gewichte
dürfen sich ändern. Kennung, Quelle, Ziel und Verzögerung
erhaltener Kontakte müssen stabil bleiben. Der Vergleich
mit fester Topologie muss bei gleicher Initialisierung
denselben Ausgangszustand haben und alle Kontakte bewahren.
