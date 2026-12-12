# H105 · Verändern sich die rekurrenten Gewichte noch?

[Trainingsplan](H105.md) · [Passive Auswertung](terminal_weights.py) ·
[Lokale Regel](../examples/hundred/plastic.rs) ·
[Quellen des affinen Netzes](../examples/hundred/affine.rs)

**Die erregenden Gewichte blieben bis zum letzten Takt in Bewegung.**
Im zweiten Abschnitt änderten sich bei freier Eingabe noch 64,69 %
und mit Vorführung 65,18 % der erregenden Gewichte netto. An keinem
der sieben gespeicherten Stände lag ein Kontakt in der Randzone.
Die Messung betrifft die lokale Plastizität im Modell. Ob längeres
Training die Aufgabe besser lösbar macht, bleibt offen.

## Vor der Sichtung der Gewichte festgelegte Prüfung

Wir vergleichen den gemeinsamen Start nach 48 Takten mit dem Zwischenstand
und dem Endstand der drei Trainingsarme. Ein Abschnitt umfasst sechs
Episoden, 96 Fenster, 3 072 Modelltakte und damit 30,72 Sekunden
Modellzeit. Für die zeitliche Entwicklung vergleichen wir insbesondere die
ersten und letzten 16 Fenster jedes Abschnitts.

Jede Kernzelle hat vier rekurrente Eingänge. Die Quell-ID bestimmt das
Vorzeichen. Durch fünf teilbare IDs hemmen. In der gespeicherten
Reihenfolge der vier Eingänge werden die Quell-IDs für jedes Ziel
rekonstruiert. Die 3,2 Millionen erregenden und 800 000 hemmenden
Kontakte werden getrennt ausgewertet. Sensor-, Tasten- und
Kopieverbindungen bleiben außerhalb dieser Zählung.

* Für jeden Stand messen wir die Verteilung der Gewichtsbeträge, die
  Zahl der Gewichte exakt bei 0 und 2 und die Zahl innerhalb eines
  Abstands von höchstens 0,00012 zu einer Grenze. Die Randzone
  entspricht der größeren nominellen Schrittweite der Paarregel.
  Sie ist ein Diagnosewert. Die tatsächliche Änderung hängt auch
  vom Impulsabstand und von der weichen Begrenzung ab.
* Für jeden Abschnitt messen wir den Anteil der Kontakte mit
  verschiedenem Anfangs- und Endgewicht, die Richtung und die
  Summe der absoluten Nettodifferenzen. Ein Gewicht kann nach
  mehreren gegenläufigen Änderungen zum Ausgangswert zurückkehren.
* Die Protokolle zählen tatsächlich gespeicherte Zu- und Abnahmen
  sowie die Summe der Beträge aller Einzelschritte. Ein Kontakt
  kann im selben Takt erst schwächer und dann stärker werden.
  Wir beziehen die Häufigkeit auf alle 3,2 Millionen erregenden
  Kontakte. Die laufende Paarregel schließt hemmende Quellen aus.
  Im Kontrollarm `fixed` werden die Gewichte nach der Berechnung
  wiederhergestellt und keine Gewichtsänderungen verbucht.

## Gewichtsbeträge

Die Perzentile beschreiben die Verteilung über alle Kontakte der
jeweiligen Gruppe. Anfang und Halbzeit beziehen sich auf das Training.
Der Start enthält bereits die 48 Takte der freien Erkundung aus H103.

| Gruppe und Stand | Minimum | 1. Perzentil | Median | Mittel | 99. Perzentil | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| Erregend, Start | 0,079723 | 0,083255 | 0,239939 | 0,240025 | 0,396876 | 0,400722 |
| Erregend, free Halbzeit | 0,057993 | 0,084685 | 0,242294 | 0,242385 | 0,399922 | 0,427667 |
| Erregend, free Ende | 0,037071 | 0,085234 | 0,244615 | 0,244759 | 0,405668 | 0,455270 |
| Erregend, watch Halbzeit | 0,057962 | 0,084687 | 0,242294 | 0,242387 | 0,399925 | 0,428290 |
| Erregend, watch Ende | 0,036977 | 0,085235 | 0,244621 | 0,244763 | 0,405670 | 0,456191 |
| Hemmend, alle Stände | 0,080000 | 0,083125 | 0,239888 | 0,239984 | 0,396782 | 0,399995 |

Alle hemmenden Gewichte bleiben bitgleich mit dem Start, ebenso die
erregenden Gewichte beider `fixed`-Stände. Für jede Gruppe an jedem
Stand sind die vier Zählungen bei 0, bei 2, bis 0,00012 und ab
1,99988 jeweils null. Zwischenzeitliche Grenzbesuche einzelner
Kontakte lassen sich aus den Zwischen- und Endständen nicht ausschließen.

## Veränderung zwischen den Ständen

Die Richtung bezieht sich auf das Ende gegenüber dem Anfang **derselben
Hälfte**. Der Anteil bezieht sich auf alle erregenden Kontakte.
Die letzte Spalte summiert den Betrag der Nettodifferenz pro Kontakt.

| Arm | Hälfte | Höher | Niedriger | Anteil verändert | Summe der Beträge |
|---|---:|---:|---:|---:|---:|
| free | 1 | 2 162 719 | 377 496 | 79,38 % | 7 747,04 |
| free | 2 | 1 938 393 | 131 762 | 64,69 % | 7 780,36 |
| watch | 1 | 2 178 405 | 378 278 | 79,90 % | 7 754,73 |
| watch | 2 | 1 951 155 | 134 695 | 65,18 % | 7 784,57 |
| fixed | 1 | 0 | 0 | 0,00 % | 0,00 |
| fixed | 2 | 0 | 0 | 0,00 % | 0,00 |

Weniger Kontakte zeigen in der zweiten Hälfte eine Nettodifferenz,
vor allem weniger Abnahmen. Unter den jeweils veränderten Kontakten
steigt der mittlere Betrag der Differenz bei `free` von 0,003050 auf
0,003758 und bei `watch` von 0,003033 auf 0,003732. Das sind jeweils
rund 23 % mehr. In beiden Hälften ändern sich bei `free` 2 039 929 und
bei `watch` 2 056 723 Kontakte. Davon wechseln 133 602 bzw. 137 881
die Richtung ihrer Nettodifferenz.

## Wie häufig ändern sich Gewichte innerhalb eines Abschnitts?

Die folgende Tabelle zählt die einzelnen Änderungen. Die Spalten zum
Mittel geben Änderungen je erregendem Kontakt während der gesamten
Hälfte bzw. während der ersten oder letzten Episode dieser Hälfte an.
Jede Episode umfasst 16 Fenster. Die letzte Spalte summiert die Beträge
aller Einzelschritte der Hälfte, einschließlich gegenläufiger Schritte.

| Arm | Hälfte | Zunahmen | Abnahmen | Mittel Hälfte | Erste Episode | Letzte Episode | Summe der Beträge |
|---|---:|---:|---:|---:|---:|---:|---:|
| free | 1 | 514 653 739 | 483 441 313 | 311,905 | 51,655 | 52,205 | 36 650,75 |
| free | 2 | 513 765 676 | 482 422 600 | 311,309 | 52,273 | 52,551 | 36 640,51 |
| watch | 1 | 515 184 337 | 483 929 104 | 312,223 | 51,833 | 52,259 | 36 681,21 |
| watch | 2 | 514 155 647 | 482 796 701 | 311,548 | 52,196 | 52,665 | 36 665,45 |
| fixed | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| fixed | 2 | 0 | 0 | 0 | 0 | 0 | 0 |

In `free` und `watch` traten in allen 6 144 Modelltakten Änderungen auf.
Der letzte Takt umfasste 314 781 bzw. 307 687 einzelne Änderungen.
Die Zahl der Einzelschritte sank von der ersten zur zweiten Hälfte in
beiden Armen um weniger als 0,3 %. Die geringere Zahl netto veränderter
Kontakte geht also mit annähernd gleicher Häufigkeit von Einzelschritten
einher. Die Protokolle enthalten dafür nur Summen pro Takt. Wie viele
verschiedene Kontakte im letzten Takt betroffen waren, bleibt unbekannt.

## Einordnung und Reproduktion

Eine Sättigung an den Gewichtsgrenzen erklärt diese Messungen nicht.
Ausbleibende Nettodifferenzen können etwa durch fehlende passende
Impulspaare oder durch gegenläufige Schritte entstehen. Das Protokoll
trennt diese Ursachen pro Kontakt nicht. Die beiden Abschnitte folgen
aufeinander, und die Arme erleben unterschiedliche Bild- und
Handlungsfolgen. Ein Seed und zwei Messintervalle belegen weder
biologische Plausibilität noch langfristige Stabilität oder einen
kausalen Effekt der Lerndauer auf die Aufgabenleistung.

Der Auswerter liest das lokale H105-Archiv `H` offline. Er kontrolliert
die SHA-256-Werte der Zustände und des abgeschlossenen Journals,
die Abfolge der Elternzustände, die Taktgrenzen und die Zuordnung
der 576 Fenster. Er prüft für jeden Abschnitt, dass die Summe der
absoluten Nettodifferenzen höchstens der gemeldeten Gesamtbewegung
entspricht. Weder ein Modellprozess noch eine VM werden gestartet.
Aus `NERVA_Modell/research` mit privatem Zielverzeichnis `D` genügt
folgender Aufruf.

```bash
python3 -B -m intrinsic.terminal_weights "$H" > "$D/weights.json"
```

`--checkpoints-only` wertet ausschließlich im Manifest abgeschlossene
Abschnitte aus und öffnet das Journal nicht. Für diesen Bericht wurde
das vollständige Training ausgewertet. Das Trainingsmanifest
`train/meta.json` hat SHA-256
`b0f4bae836512d529af3742a9e9525b4c1580b7fb380893ee5157a4cc90f025f`.
