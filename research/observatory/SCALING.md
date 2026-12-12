# Netzgröße, Erfahrungsdauer und motorische Sättigung

Stand 12. Dezember 2026 · [Versuchsplan](PLAN.md) · [Reproduktion](README.md)
· [Messungen im Gast](MILLION.md)

**Eine Intelligenzschwelle lässt sich aus dieser Serie nicht ableiten.**
Die Messungen sind Offline-Kontrollen. Die [Aufgaben im Gast](DESKTOP.md)
prüfen separat die Handlung des Netzes. Keine dieser Messungen verändert
das neuronale Lernen.

## Methode

[scale.py](scale.py) spielt 540 ganze Bilder und Rückmeldungen der
ausgeführten Aktionen von `transfer42` ein. Seeds 42–44 erhalten je
eine plastische und eine ab Start statische Bedingung. Die interne
Rückkopplung bleibt erhalten. Bei 0, 180, 360 und 540 Fenstern
(0, 9, 18 und 27 s Modellzeit) wird eine Kopie eingefroren.
Jedes Bild wird ab diesem Zustand vier Fenster lang ohne weitere
externe Aktionskopien gezeigt.

Verglichen werden die Bilder 90 und 115 aus Thunar, 270 und 295 aus
Mousepad und 60 und 85 aus dem ersten Abschnitt von `pointer43b`
(Ristretto). Indizes beginnen bei null. Für jedes Bild muss die Antwort
dem späteren bzw. früheren Partner derselben Anwendung näher sein als
den beiden fremden Bildern der anderen Hälfte. Bei gleicher Entfernung
gibt es keinen Punkt. Primär wird die Anzahl abweichender Entscheidungen
gemessen, einschließlich Ruhe. Zusätzlich summieren wir absolute
Differenzen der Zählwerte aller Motorkanäle. Je Zeitpunkt ergeben sich
sechs Vergleiche pro Seed, also 18 abhängige Vergleiche pro Bedingung.
Von 15 möglichen Paarunterschieden je Kopie blieb bei Trennung des
Bildeingangs jeweils keiner. Die leere Blockade änderte keine Antwort.

## 54 Läufe

Die Zahlenfolgen sind erfolgreiche Zuordnungen von je 18 in zeitlicher
Reihenfolge. Die letzte Spalte verwendet die Motorzählungen nach
540 Fenstern, jeweils plastisch / statisch. RGB-Auflösung pro Achse.
Ausgrad ist der gewählte Parameter, die Topologie kann sich ändern.

| Kern | RGB | Ausgrad | Profil | Aktionen plastisch | Aktionen statisch | Motor nach 540 |
|---:|---:|---:|---|---|---|---|
| 64 | 8 | 4 | kortikal | 5 / 8 / 2 / 2 | 5 / 6 / 7 / 8 | 14 / 9 |
| 64 | 16 | 4 | kortikal | 4 / 4 / 4 / 6 | 4 / 5 / 3 / 2 | 12 / 12 |
| 256 | 8 | 4 | kortikal | 10 / 11 / 9 / 7 | 10 / 7 / 7 / 8 | 11 / 13 |
| 256 | 16 | 4 | kortikal | 10 / 8 / 5 / 8 | 10 / 11 / 4 / 9 | 12 / 13 |
| 256 | 16 | 8 | kortikal | 8 / 4 / 9 / 8 | 8 / 8 / 6 / 6 | 13 / 12 |
| 256 | 16 | 16 | kortikal | 5 / 5 / 10 / 8 | 5 / 6 / 3 / 2 | 16 / 7 |
| 256 | 16 | 4 | hippocampal | 10 / 10 / 7 / 8 | 10 / 4 / 6 / 10 | 12 / 12 |
| 1.024 | 8 | 4 | kortikal | 4 / 8 / 5 / 9 | 4 / 12 / 8 / 12 | 12 / 14 |
| 1.024 | 16 | 4 | kortikal | 9 / 2 / 8 / 3 | 9 / 8 / 3 / 7 | 9 / 12 |

Bei Ausgrad 16 waren es zuletzt 3, 1, 4 gegenüber 0, 1, 1. Der
Unterschied trat nicht in allen drei Seeds auf. Das Ergebnis bei
1.024 Zellen fällt durchweg schlechter oder gleich aus wie in der
statischen Kontrolle am Endpunkt. Teile der Reize lagen in der
Exposition. Helligkeit, Belegung der Fenster und Positionen können die
Zuordnung erklären. Es gibt keinen belastbaren Nachweis für abstraktes
Erkennen einer Anwendung oder Übertragung auf neue Aufgaben.

Der erste Plan enthielt den unzulässigen Ausgrad 2. Die sechs Ansätze
wurden vor der ersten Beobachtung zurückgewiesen. Die korrigierte Reihe
enthält stattdessen 16. Die 42 bzw. 48 gültigen gemeinsamen Protokolle
der beiden früheren Ansätze waren mit der vollständigen Reihe bytegleich.

## Zwölf Kontrollen zur Architektur

Das automatische Profil `hippocampal` ändert auch die Lernregel.
Bei abgeschalteter Neuromodulation bleibt der dritte Faktor neutral.
Die Entwicklung und Homöostase laufen im plastischen Arm weiter.
Bei festgehaltener Paar-STDP in beiden Profilen ergeben sich im
hippocampalen Profil plastisch 10 / 5 / 8 / 3 und statisch
10 / 4 / 6 / 10. Der letzte Motorvergleich lautet 10 / 12.
Die sechs kortikalen Wiederholungen sind bytegleich mit den
Hauptläufen. Auch bei gleicher Lernregel variieren elektrische
Parameter. Die Beobachtung isoliert keine rein räumliche Ursache.

Die Drei-Faktor-Probe war zunächst durch wiederholte Integration
unveränderter Gewichte begrenzt. [Lean](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckDelayedObservation.lean)
beweist eine Vereinfachung unter neutraler Gewichtsveröffentlichung.
Jeder Zerfallsschritt und seine Rundung bleiben nötig. Ausstehende
Beiträge und aktives Audit sind getrennt zu behandeln. Die
[Zeitprobe](timing.py) mit vier historischen Fenstern und zwei Reizen
über jeweils ein Fenster benötigte für die Seeds 42–44 zuvor
28,82 / 28,37 / 29,25 s und danach 1,62 / 1,59 / 1,57 s.
Die ausgegebenen Bytes waren identisch. Diese lokale Messung bei
gleichzeitigen anderen Prozessen belegt keinen allgemeinen Zeitgewinn.

## Verteilte Projektion und 24 Gewichtstests

[gain.py](gain.py) ändert nur den anfänglichen Faktor der Kerngewichte
zur Motorik innerhalb des verteilten Profils. 256 Zellen verwenden
Seeds 42–44, 4.096 verwenden 45–47. Ein direkter Größenvergleich ist
hier durch den Seedwechsel eingeschränkt. Jeder Arm umfasst 1.620
Fenster. „Bei 5“ ist die Teilmenge der Gleichstände mit mindestens zwei
Kanälen am Maximum von fünf Spikes. Schwach bedeutet Maximum unter drei.
Die letzte Spalte nennt die strengen Zuordnungen der Aktionen und
Motorzählungen aus den eingefrorenen Kopien bei 540 Fenstern.

| Kern | Faktor | Bei 5 | Alle Gleichstände ab 3 | Schwach | Eindeutig | Zuordnungen / 18 |
|---:|---:|---:|---:|---:|---:|---|
| 256 | 1 | 1.619 | 1.619 | 0 | 1 | 0 / 11 |
| 256 | 1/2 | 1.574 | 1.578 | 0 | 42 | 1 / 12 |
| 256 | 8/36 | 716 | 1.114 | 0 | 506 | 5 / 9 |
| 256 | 1/8 | 3 | 1.310 | 159 | 151 | 0 / 13 |
| 4.096 | 1 | 1.033 | 1.251 | 0 | 369 | 7 / 13 |
| 4.096 | 1/2 | 179 | 1.142 | 0 | 478 | 7 / 14 |
| 4.096 | 8/36 | 0 | 1.231 | 9 | 380 | 5 / 15 |
| 4.096 | 1/8 | 0 | 889 | 507 | 224 | 5 / 15 |

**Korrektur und sechs zusätzliche Prüfungen.** Der Hauptvergleich
8/36 war vorab festgelegt. Die kleine Variante besitzt tatsächlich
29 erregende Quellen pro Ausgang, da 51 der 256 Zellen hemmend sind.
Bei 8/29 ergaben sich in drei weiteren Läufen 1.233 Gleichstände am
Maximum, 1.325 Gleichstände insgesamt, kein schwaches Fenster und
295 Ausgaben. Die Zuordnungen lagen bei 5 / 10. Bei 4.096 ergaben
die gemessenen 36 Quellen und die abgeleitete Skala drei bytegleiche
Wiederholungen. Mehr Ausgaben haben die Bildzuordnung nicht zuverlässig
verbessert. Die [formale Grenze](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMillion.lean)
von 314 Kernzellen für 36 Quellen pro Taste folgt aus der aktuellen
Poolkonstruktion. Sie ist eine Kapazitätsgrenze der Verdrahtung.

SHA-256 der lokalen Eingangshistorie
`ab25ac8169eaaa7681a25ce6af68cb0f2f7f19dda056977d955ac8d1378a8fe2`.
Die ausführbaren Messprogramme für Hauptreihe, Regelkontrolle und
Gewichtstest hatten die SHA-256-Werte
`96bb91723074528741b95e045c4ed2f893e9428c4fbe717cc295b7c3d21ca119`,
`a817ae9e4b8bb2b60fd0b62e4440c328a863395e15f2340ef94f48115cca480d`
und `f335a0ef2a848b87eaa869202813a70cbdd23b9180ca5ec303f331def4828ab5`.
