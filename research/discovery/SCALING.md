# Größenversuch in der Mengenwelt

## Versuchsplan vor dem Lauf

Der Versuch prüft, ob ein Sprung der Trefferquote durch die Verfügbarkeit
einer Regel oder durch die Auflösung der Kanäle erklärt werden kann.
Er misst die Übertragung einer Rechenoperation im kleinen Hybridsystem.
Er liefert keinen allgemeinen Intelligenztest.

* 16 feste Zufallsreihenfolgen mit den Seeds 617001 bis 617016.
  Jede Reihenfolge wird bei 16, 48, 96, 160 und 230 Programmen
  abgeschnitten. Innerhalb der Stichprobe bleibt die übliche Reihenfolge
  nach Programmlänge erhalten. Je Programm gibt es zwei Zellen und eine
  Synapse, zusätzlich zwei Referenzzellen. Der vollständige Katalog ist
  in allen 16 Blöcken identisch.
* Für jede Stichprobe drei Auflösungen des beobachteten Resultats.
  Vorhersage und Beobachtung werden unabhängig auf 0 bis 15 begrenzt.
  Es bleiben die oberen 1, 2 oder 4 Bits. Die beiden Eingaben der Aufgabe
  sind stets exakt. Beim Lernen liegen alle echten Anzahlen zwischen 0
  und 9. Die Suche erhält keine Information über den Erfolg im Transfer.
* Die erste, zweite und dritte Beobachtung liefern vorläufige Programme.
  Separat wird das endgültige Programm nach Abschluss der internen
  Kontrollen geprüft. Falls alle Vorschläge ausscheiden, gilt der
  Versuch ab dann als ungelöst.
* Für den Transfer werden 240 Paare von 0 bis 15 geprüft, bei denen
  mindestens eine Eingabe größer als 3 ist. Die Ausgabe sättigt bei
  15, 63 oder 255. Diese Begrenzung ist erst beim Auslesen aktiv.
* Primärmaß ist die Zahl der Stichproben mit 240 korrekten Antworten
  am Ende bei 8 Bit Ausgabe. Zusätzlich zählen wir exakte Einzelantworten
  und ermitteln unabhängig, ob überhaupt ein vollständig übertragbares
  Programm in der Stichprobe lag. Eine fehlende Antwort zählt als Fehler.
* Kontrollbedingung mit unveränderter Ausdrucksstärke. Alle 230
  Vorschläge werden einmal, zweimal und viermal im Netz repräsentiert.
  Der Vergleich verwendet 4 Bit Beobachtung und 8 Bit Ausgabe. Diese
  Kopien sind identisch und erhalten identische Signale.

Netzgröße und Zahl verschiedener Programme wachsen im Hauptversuch
gemeinsam. Der Kontrollversuch variiert nur redundante Zellen. Abrupte
Änderungen in diesen Daten sind keine Evidenz für eine universelle
Schwelle. Die Stichproben eines Seeds sind verschachtelt.

## Ergebnis

Bei 4 Bit Beobachtung und 8 Bit Ausgabe löste das System die 240
Aufgaben genau dann vollständig, wenn eine passende Regel im
jeweiligen Katalog vorkam. Die steigende Erfolgsquote lässt sich hier
mit der Abdeckung des Suchraums erklären. Die Messung identifiziert
keine zusätzliche Schwelle der Neuronenzahl.

| Programme | Zellen | Regel verfügbar | Vollständig bei 1 Bit | Bei 2 Bit | Bei 4 Bit |
|---:|---:|---:|---:|---:|---:|
| 16 | 34 | 1/16 | 1/16 | 1/16 | 1/16 |
| 48 | 98 | 4/16 | 4/16 | 4/16 | 4/16 |
| 96 | 194 | 10/16 | 8/16 | 10/16 | 10/16 |
| 160 | 322 | 15/16 | 11/16 | 15/16 | 15/16 |
| 230 | 462 | 16/16 | 16/16 | 16/16 | 16/16 |

Mit 160 Programmen und 4 Bit Beobachtung lösten nach einer, zwei
und drei Fragen 0, 13 und 15 der 16 Stichproben alle Aufgaben. Bei
2 Bit waren es 0, 7 und 13. Nach Abschluss der Kontrollfragen kamen
beide Auflösungen auf 15. Mit 1 Bit blieben vier Fälle trotz einer
vorhandenen Lösung falsch. Eine grobe Beobachtung kann konkurrierende
Regeln ununterscheidbar machen.

Mit dem vollständigen Katalog erzielten 462, 922 und 1.842 Zellen
je 240/240 nach elf Beobachtungen. Die zusätzlichen Zellen kopierten
dieselben Vorschläge. Der Test untersucht nur diese Art von Redundanz.
Mit 4 oder 6 Bit Ausgabebreite erreichten alle drei Varianten exakt die
[formal geprüften Obergrenzen](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckDiscoveryScaling.lean)
von 60 bzw. 148 darstellbaren Antworten.

[Einzelmessungen](results/grid.csv) · [vorab gespeicherter Plan](https://github.com/SirGator/NERVA_Modell/commit/a82f88b)

Zum Wiederholen aus `NERVA_Modell/research` nach dem Bau der Schaltung

```bash
python3 -m discovery.scaling > /tmp/nerva-grid.csv
cmp /tmp/nerva-grid.csv discovery/results/grid.csv
```
