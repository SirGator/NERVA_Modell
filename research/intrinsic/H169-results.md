# H169 · Zweimal dieselben 16 Lektionen

[Plan](H169.md) · [Fortsetzung](repeat_lesson.py) · [Kontrolle](repeat_audit.py) · [Erste Wahl](repeat_probe.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/028fd012963e02001d0051651d390a304fe30b0c/research/validation/CheckRepeatLesson.lean) · [Wiederholung](H166-reproduction.md)

## Was ändert sich während des zweiten Durchgangs?

Jeder der sechs Lernstände aus [H166](H166-results.md) erhielt
erneut dieselben 96 Sensorbilder des Unterrichts aus H156.
Pro Lernstand liefen zwei Kopien mit denselben 3 072 Takten
weiter. Die eine durfte die Kontextzähler weiter aktualisieren.
Bei der anderen blieben die Kontakte fest. Beide erhielten die
vorhandenen Bildschirmbilder über die reguläre Sensorik. Es gab
keinen neuen Gastlauf. Alle Vorschläge blieben gesperrt.

Die laufende Uhr und die übrigen neuronalen Zustände wurden
fortgesetzt. Im Original war zum allerersten Bild noch eine eigene
Taste k aus dem Vorversuch rückgemeldet worden. Beim zweiten
Durchgang gab es keine ausstehende Taste. Das vorherige Bild
war die letzte Unterrichtsansicht. Der erste Bildwechsel änderte
dadurch die lokale Erregung an 15 Zellen. Bei der verzögerten
Zuordnung änderten sich zusätzlich 1 853 der 4 096 Bildwerte am
ersten Kontakt. Die restlichen 95 Beobachtungspaare waren jeweils
identisch mit dem ersten Durchgang.

Die Tabelle vergleicht bei gleicher Dauer die beiden Kopien
jedes Lernstands. „Kontakte“ zählt Koeffizienten ungleich null
von 118 784 möglichen Kontextkontakten am Ende der zweiten Runde.
Diese Anzahl war in beiden Kopien gleich. „Andere Rate“ zählt
die einzelnen Zellen und Zeitfenster mit unterschiedlichem
Vorzeichenentscheid. „Fenster“ zählt die betroffenen Bilder.
„Vorschläge“ zählt die gesperrten Tasten ohne Pausen pro Kopie.

| Bild beim Lernen | Vorführung | Kontakte | Andere Rate | Fenster | Vorschläge |
|---|---|---:|---:|---:|---:|
| Aktuell | Passend | 14 639 | 0 | 0 | 49 |
| Aktuell | Umgekehrt | 14 640 | 1 | 1 | 50 |
| Aktuell | Gemischt | 14 636 | 14 | 6 | 41 |
| Vorher | Passend | 30 225 | 16 | 8 | 43 |
| Vorher | Umgekehrt | 30 225 | 0 | 0 | 45 |
| Vorher | Gemischt | 30 225 | 0 | 0 | 24 |

Von 16 704 Ablesungen änderten sich 8 550 Ströme und 31 lokale
Raten. **In allen 18 432 verglichenen Takten blieben die
weitergegebenen Ladungen und Motorimpulse identisch.** Auch
die vorgeschlagenen Tasten und die Motorendzustände aller sechs
Paare stimmten überein. Alle Kernankünfte und die kompletten
Kernendzustände wurden paarweise geprüft. Diese Aussage betrifft
den zweiten Unterrichtsdurchgang.

## Warum mehr Beobachtungen allein nicht genügen

Bei exakter k-facher Wiederholung aller Paare aus Bildwert und
Erregung steigen die gespeicherten Koeffizienten mit k² und
der Strom für dasselbe Prüfbild mit k³. Bei k > 0 bleibt der
Vorzeichenentscheid unverändert. Lean beweist diese Aussage unter
exakter Ganzzahlarithmetik. Die vorhandene Implementierung ist
auf 256 Beobachtungen begrenzt. Wir nutzten 192.

Ein anderer Übergang am Anfang kann diese Regel durchbrechen.
Schreiben wir u, v und w für die Abweichungen der drei Summen
SX, SZ und SXZ von einer exakten Verdopplung, ergibt sich für
jeden Kontakt mit ursprünglich n Beobachtungen

```
C′ = 4C + 2n w − 2SX v − 2SZ u − u v
D′ − 8D = Σ (C′ − 4C) · 2(n q − SX) − Σ C′ · u
```

Dabei ist q der jeweilige Wert am Prüfkontakt. Beide Gleichungen
sind in Lean bewiesen. Beim aktuellen Bild war u stets null.
Trotzdem wichen 14 610 Koeffizienten nach passendem oder
gemischtem und 14 625 nach umgekehrtem Unterricht vom reinen
Vierfachen ab. Beim vorigen Bild waren es in jeder Gruppe 30 225.
Die Rechnung aus dem ersten Übergang traf alle Abweichungen
exakt. Diese Anzahlen sagen für sich allein nichts über die
spätere Wahl.

## Welche erste Wahl ändert sich?

Bei jeder der 96 Aufgaben wurden die ersten drei tatsächlich
erfassten Sensorbilder aus H166 mit beiden Fortsetzungen geprüft.
Das sind 576 neu berechnete Fenster. Die Nachrechnung endet mit
dem ersten freien Vorschlag. Das vorherige Bild liefert in den
Prüfungen bei allen Zuständen das Kontextsignal. Die Lernzähler
bleiben fest.

**Bei gleicher Dauer änderte das zusätzliche Lernen zwei von
96 ersten Wahlen.** In beiden Fällen war der Auftrag „Please
copy. Do not wait.“. Nach passendem Unterricht mit dem vorigen
Bild wechselte die erste freie Wahl von einer Pause zu w oder x.
Die Kontrolle mit gleicher Bildfolge und eingefrorenen Kontakten
lieferte bei allen 96 Prüfungen die ursprüngliche erste Wahl aus
H166. Dieser Vergleich mit dem ursprünglichen Stand enthält sowohl
zusätzliche Zeit als auch eine erneute Bildfolge.

| Vorlage | Strom nach 16 Lektionen und in der Kontrolle | Abweichung vom Achtfachen durch Koeffizienten | Durch Zentrierung | Strom nach 32 Lektionen |
|---|---:|---:|---:|---:|
| w | −271 073 344 | +3 700 372 840 | +274 938 992 | +1 806 725 080 |
| x | −421 404 192 | +3 210 878 424 | +286 253 328 | +125 898 216 |

Gerade bei x war die Zentrierung für den Vorzeichenwechsel nötig.
Bei der sichtbaren Vorlage wechselten über alle Prüfungen 26
der 2 784 lokalen Raten, davon zwei an der jeweiligen Vorlagenzelle.
Bei „Do not wait. Please copy.“ blieb die erste Antwort in allen
Gruppen eine Pause. Nach den ersten Wahlen erfüllte weiterhin keine
Gruppe alle vier Anforderungen. Eine spätere Kopie wäre möglich.
Ob die zwei vorgeschlagenen Tasten im Gast eintreffen und am Ende
noch zu sehen sind, prüft [H170](H170-results.md) im Gast.

Ein zweiter Durchgang ausschließlich mit diesen zwei vertrauten
Anweisungen ist kein Ersatz für Erfahrung mit verschiedenartigen
Sätzen. Der Versuch trennt die Aktualisierung der Kontakte von der
übrigen Dynamik innerhalb eines festgelegten Unterrichts. Er erlaubt
keinen allgemeinen Schluss auf die nötige Lernzeit.

Im Nachlauf blieb der größte gemessene Speicherbedarf des
Simulatorprozesses unter 524 Millionen Bytes. Die lokalen
Prüfsummen lauten wie folgt.

| Datei | SHA-256 |
|---|---|
| `setup-H169/course.json` | `3c81e7cb8f24f538f59f4c46cef3072f34458ac1cb7c9489765cc71ac3a46c31` |
| `setup-H169/probe/summary.json` | `f835a259461ee2b097b9b4fa225bef8d6cf54854486eafc93472abb39f1007f9` |
