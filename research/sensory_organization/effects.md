# Wann nützt die Bündelung von Bewegungssignalen?

**Bei gleicher Stärke pro Kontakt erreicht NERVA mit sechs gebündelten
Eingängen in 399 von 768 neuen Fällen das gemeinsame Ziel. Mit fünf
gebündelten und einem entgegengesetzten Eingang gelingt es in 132
Fällen.** Wenn die fünf Eingänge zusammen wieder die ursprüngliche
Stärke erreichen, steigt der Wert auf 386. Das erklärt einen großen
Teil des Unterschieds über die wirksame Erregung.

[Vorabfestlegung][plan] · [Schaltung und Vorserie](forecast.md) ·
[Versuchsaufbau](forecast_confirmation.py) · [Antworten](results/effects.json.gz) ·
[Schätzungen](results/effects-estimates.json.gz) · [Nachzählung](audit_forecast.py)

![Aktivierung der Zusatzregion und richtige Folgen bei verschiedenen Anteilen der beiden Bewegungen](figures/effects.svg)

## Was ein Treffer verlangt

Ein Bild von `i` oder `m` löst die erste Bewegung aus. Ein Bild von
`c` oder `x` legt fest, welche der beiden simulierten Lampen
diese Bewegung umschaltet. In einer zweiten Welt sind beide
Wirkungen vertauscht. Ein voller Treffer erfordert die richtige
Handlung und die Vorwegnahme der richtigen Lampe in **beiden** Welten.
Ausbleibende Bewegungen zählen als Fehler. Die 32 Starts umfassen
je zwei Motorbelegungen und je zwölf Fälle auf neuen Bildmustern.

Das Gewicht zur motorischen Auslösung beträgt 1,1. Durch die
räumliche Abschwächung kommen 0,902 bis 0,993 je Spike an.
Bei Schwelle 1 braucht es daher mindestens zwei Motorspikes.
Die [Nachprüfung](audit_projections.py) rekonstruiert den Verlauf
aller vier Auslöser aus den Motorzeiten.

Die Zusatzregion besitzt 128 Zellen mit jeweils 16 visuellen
Eingängen und sechs Kopien von Bewegungssignalen. Beim Tausch erhält
jede Zelle einen Teil ihrer sechs Kopien von der anderen Bewegung.
Die Anzahl der Kontakte bleibt an jeder Quelle und jedem Ziel
konstant. Auch Bilder, übrige Verbindungen, Zeitkonstanten und
Kontaktgewichte bleiben für die Hauptvergleiche gleich. Im Versuch mit
Stärkeausgleich erhöht sich das Gewicht aller Bewegungseingänge von
0,115 auf 0,138. Fünf gleichzeitig aktive Kontakte erreichen damit
wieder die Gewichtssumme 0,69 vor räumlicher Abschwächung. Die
tatsächlich eintreffende Erregung hängt zusätzlich von den
Kontaktlängen ab. Der einzelne Eingang der Gegenbewegung wird
ebenfalls verstärkt.

## Vorab festgelegte Vergleiche

| Bedingung | Übungsansichten | Neue Ansichten | Neue Ansichten mit allen vier Kombinationen |
|---|---:|---:|---:|
| Sechs gebündelte Eingänge | 713/768 | 399/768 | 17/192 |
| Hälfte der Rückmeldungen vertauscht | 100/768 | 78/768 | 0/192 |
| Fünf zu eins | 430/768 | 132/768 | 0/192 |
| Fünf zu eins mit Stärkeausgleich | 709/768 | 386/768 | 15/192 |
| Vier zu zwei | 28/768 | 0/768 | 0/192 |
| Drei zu drei | 0/768 | 0/768 | 0/192 |

* Gegenüber den teilweise vertauschten Rückmeldungen beträgt der
  Vorteil konsistenter Folgen **41,80 Prozentpunkte** mit einem
  97,5-%-Intervall von 36,98 bis 46,48. Er ist auf allen 32 Starts positiv.
* Gegenüber fünf zu eins bei unveränderter Kontaktstärke beträgt
  der Vorteil der Bündelung **34,77 Punkte** mit einem
  97,5-%-Intervall von 29,30 bis 39,97. Auf 31 Starts fällt er
  positiv aus, einmal gibt es Gleichstand.

Beide Untergrenzen liegen über den vorgegebenen fünf Punkten.
Im zusätzlichen Vergleich mit Stärkeausgleich bleiben nur +1,69
Punkte mit einem beschreibenden 95-%-Intervall von −0,26 bis +3,78.
Die mittlere Zahl früh aktiver Zellen der Zusatzregion liegt bei 21,29
mit Bündelung und bei 21,86 mit Stärkeausgleich. Nur durch Umverdrahten
bei unveränderter Kontaktstärke sinkt sie auf 12,39.

Die frühe Lampenantwort entsteht durch gelernte Gewichte. Mit
eingefrorenem Lernen der Folgen, ohne Zustandsbild bei der Übung,
ohne Rückmeldung oder mit verspäteter Kopie beim Lernen liegt der
gemeinsame Erfolg jeweils bei 0/768. Wird die Kopie erst bei der
Prüfung um 10 ms verschoben, erreicht auch das regulär trainierte
Netz 0/768. Die ursprüngliche Bewegung ist in den genannten
Bedingungen in 626/768 Fällen richtig. Im Hauptarm kommen 630
eindeutige Bewegungen zustande. Vier gehen zum falschen Auslöser.
Nur in einem dieser vier Fälle werden trotzdem beide tatsächlichen
Wirkungen korrekt vorhergesagt.

## Wie weit trägt der Befund?

Bei einem Hauptteil liegt die gemeinsame Quote bei 379/768, bei
zweien bei 399/768 und bei vieren bei 393/768. Die Unterschiede
für zwei gegenüber einem bzw. vier Teilen betragen +2,60 Punkte
mit einem 95-%-Intervall von −0,13 bis +5,47 bzw. +0,78 Punkte mit
einem Intervall von −1,17 bis +2,73. Die Ergebnisse reichen für
keinen allgemeinen Vorzug zweier Hemisphären.

Bei der gebündelten Variante gelingen auf den Übungsansichten
149 von 192 vollständigen Kombinationen, auf den neuen Ansichten
nur 17. Vollständigkeit verlangt dieselben richtigen Antworten beim
Wechsel sowohl der Bewegung als auch des Zustands. Die einzelnen
Treffer belegen daher nur begrenzte Übertragung. Die [nächste Prüfung](RETURN_PLAN.md)
untersucht, ob die Vorhersage eine gelernte motorische Reaktion
auslösen kann und was bei unerwarteten Folgen geschieht.

## Nachvollziehen

1.536 Simulationen liefen in 515 s mit sechs Arbeitern bei 2.874
CPU-Sekunden. Die unabhängige Auszählung prüft 36.864 Wechsel über
beide Arten von Ansichten und beide Kopielaufzeiten, 33.792 Kennwerte,
9.216 identische Verläufe vor einer späteren Rückmeldung und beide
Hauptintervalle. Die Netzstarts sind neu, die Bildaufnahmen bleiben
dieselben wie in den anderen Sensory-Experimenten.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.forecast_confirmation "$p/effects.json.gz" \
  --estimates "$p/effects-estimates.json.gz"
python3 -B -m sensory_organization.audit_forecast "$p/effects.json.gz" \
  "$p/effects-estimates.json.gz" --confirmation
python3 -B -m sensory_organization.effects_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/0a6a158d5ee2f3c02a73f339a86436c08d37b56e/research/sensory_organization/FORECAST_PLAN.md
