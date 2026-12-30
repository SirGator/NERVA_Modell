# Vorabfestlegung zur zeitlichen Bündelung von Bildimpulsen

Kann eine Gruppe gewöhnlicher NERVA-Zellen zeitlich verstreute
Eingänge so weitergeben, dass die gelernte Auswahl erhalten bleibt?
Die bisherigen [festen Laufzeiten](../sensory_organization/visual_limits.md)
sind empfindlich gegenüber dem Zeitpunkt beider Zeichen. Wir
verändern die zeitliche Ankunft ihrer Elektroden und halten das
einleitende Fragebild konstant.

## Aufbau und Vorwissen

Die [neue Schaltung][clock] verwendet 128 Eingangszellen und 128
Zellen mit einer Membranzeitkonstante von 800 µs. Letztere erhalten
von der jeweils zugehörigen Elektrode nach 100 µs eine Erregung
von 0,4. Daneben lösen die ersten zwölf gleichzeitigen Eingänge
drei Paare von Zellen aus. Deren Sperrzeit von 32.000 µs verhindert
erneutes Auslösen bei den beiden nächsten Bildern.

Alle drei Paare bedienen dieselben 128 Zellen. Ihre Impulse treffen
550, 2.950 und 4.150 µs nach dem ersten Bild ein. Auf einen
erregenden Impuls der Stärke 0,87 folgt 1 µs später ein gleich
starker hemmender. Eine Speicherzelle mit genügend Restspannung
erreicht die Schwelle 1 und gibt nach weiteren 50 µs einen Impuls
an die bisherige visuelle Eingangszelle weiter. Eine ruhende
Zelle erreicht durch den gemeinsamen Impuls allein keine Schwelle.

Damit sind die vorgesehenen Zeitabstände von 2.400 und 3.600 µs
weiterhin konstruktiv vorgegeben. Die 1.792 zusätzlichen Kontakte
sind fest. Die Zuordnung von Fragebildern, Zeichen und Bewegungen
lernt das bisherige Netz über dieselben 12.288 plastischen Kontakte.
Die Vorstufe verlängert die Laufzeit um 600 µs. Die motorische
Demonstration und ihr Vorimpuls werden beim Lernen um dieselbe
Dauer verschoben. Im Test fehlen beide. Der Zeitplan enthält
keinen externen Impuls für Beginn oder Ende eines Zeichens.

Die [Vorserie](results/pulse-trial-estimates.json.gz) umfasst
die Starts 30920 bis 30923. Bei Verschiebungen um ±400 µs und
bei über neun Zeitpunkte verteilten Elektroden bleiben mit der
neuen Region sämtliche 72 vollständigen Fälle richtig. Bei einer
gemeinsamen Verschiebung um ±500 µs scheitern alle. Eine kürzere
Membranzeitkonstante von 420 µs erreicht bei verstreuten Eingängen
einen von 72 Fällen. Ohne die Region gelingt dort keiner.

## Neue Messung

Die Starts 30930 bis 30953 üben auf den bekannten einzelnen
Zeichen i, m, c und x mit beiden Fragebedeutungen je 96 Folgen in
der bisherigen Reihenfolge. Die [drei Bedingungen](pacing_confirmation.py)
sind die direkte Weitergabe, die zusätzliche Region mit 800 µs
und dieselbe Region mit 420 µs. Ohne Störung müssen die
Übungsverläufe, alle Endgewichte sowie sämtliche Impulse der
ursprünglichen 675 Zellen nach Berücksichtigung der festen
Laufzeit übereinstimmen.

Für jedes Netz sind drei Messungen auf Kopien desselben
Lernstands vorgesehen. Die erste verwendet die ursprünglichen
Eingangszeiten. In den beiden anderen verwenden wir alle
ganzzahligen Verschiebungen im Bereich −400 bis +400 µs als
mögliche Werte. Die Verteilung ist jeweils gleichförmig.

- Bei **Bildverschiebung** wird ein eigener Wert für jedes
  vorhandene Zeichen ausgelost.
- Bei **Streuung** erhält jede der 24 aktiven Elektroden
  jedes vorhandenen Zeichens einen eigenen Wert.

Die Auslosung hängt von der Startnummer, der Prüfnummer und
der Messart ab. Die beiden Fragebedeutungen und alle Schaltungen
erhalten dieselben Änderungen. Auch die zeitlich verstreuten
Eingänge dürfen keine Elektrode verlieren oder hinzufügen.

## Vier Hauptvergleiche

Bei jeder der zwei Störungen vergleichen wir die Region mit
800 µs jeweils mit dem direkten Weg und der kürzeren Zeitkonstante.
Hauptgröße ist der Anteil der 18 vollständigen Fälle pro Start.
Jeder Fall verlangt alle 24 geforderten Bewegungen und
Ruheentscheidungen in einer der drei ungeübten Ansichten.
Für einen deutlichen Vorteil verlangen wir in jedem Vergleich
beide Kriterien.

1. Das zweiseitige 98,75-%-Intervall aus 99.999 Ziehungen ganzer
   Starts hat eine Untergrenze über 50 Prozentpunkten.
2. Die obere einseitige Binomialsumme für die Zahl der Starts
   mit mehr als neun zusätzlichen vollständigen Fällen liegt
   bei einer Nullwahrscheinlichkeit von 0,5 unter 0,05 / 4.

Ergänzend prüfen wir die tatsächlichen Eingänge an der
bisherigen Schaltung, die volle Übereinstimmung der inneren
Spuren mit der ungestörten Bedingung, die genaue Auswahl und
die Weiterleitung von h, r und y. Dieselben 156 Folgen je
Bedeutung werden bei allen Zeitverteilungen wiederverwendet.
Die [Nachrechnung](audit_pacing.py) prüft neben der Auswahl
den [Verlauf der Speicherzellen](clock_replay.py). Die Bilder
stammen aus den bisherigen Aufnahmen. Störungen des Fragebildes
und unbekannte Zeitabstände sind gesonderte Fragestellungen.

[clock]: https://github.com/SirGator/NERVA_Modell/blob/21ecbdde830e2ff36d2132f763f92e4244e33e4e/research/examples/sensory_organization/timed_visual/clock.rs
