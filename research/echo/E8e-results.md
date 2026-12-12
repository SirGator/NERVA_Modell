# E8e · Zwei falsche Zuordnungen nach 14 Vorführungen korrigiert

Mit 450 µs Abstand zwischen Reiz und Vorführung im Modell gelang
die erste vollständige Korrektur **nach dem 14. Beispiel** in allen
vier Verläufen. Das ist der erste erfolgreiche Schritt im nachgerechneten
Verlauf. Im Gast war die letzte Probe nach zwölf Beispielen noch in
allen vier Verläufen falsch. Die folgenden Proben nach 24 und 36
Beispielen waren vollständig richtig. Der Abruf blieb im Nachlauf über
32 weitere freie Entscheidungen erhalten.

[Plan](E8e.md) · [Aufnahme](dose.py) · [Kontrolle](dose_audit.py) ·
[Erwerbsverlauf](dose_score.py) · [Kontrolle der Schreibmarke](E8f.md)

## Gleiche Vorführungen mit unterschiedlichem Abstand

Die Aufgabe verlangt a bei einem x und d bei zwei x. Die Zuordnung
war nach der freien Kalibrierung bereits vorhanden und wurde durch
zwölf vertauschte Beispiele umgekehrt. Der Versuch misst die
Wiederherstellung dieser Zuordnung. Beide Gäste erhielten die gleichen
korrekten Demonstrationen jeweils einmal beginnend mit x und einmal
mit xx. Handlungen wählte das Netz ausschließlich selbst. Es erhielt
auch während der Vorführung keinen Hinweis zur Bewertung seiner Antwort.

Je Tabellenfeld sind 16 Einzelentscheidungen möglich. Zwei Gäste,
zwei Anfänge und vier Antworten je Paar ergeben den Nenner. Die
Verläufe teilen sich zwei Ausgangszustände. Die Spalten zeigen die
Treffer im Gast und nach weiteren 32 freien Fenstern im Nachlauf.

| Modellabstand | Beispiele insgesamt | x und xx | o und oo | a und d |
|---:|---:|---:|---:|---:|
| 300 µs | 12 | 8 → 8 | 8 → 8 | 16 → 16 |
| 300 µs | 24 | 8 → 8 | 8 → 8 | 8 → 12 |
| 300 µs | 36 | 8 → 8 | 8 → 8 | 8 → 12 |
| 450 µs | 12 | 0 → 0 | 8 → 8 | 16 → 16 |
| 450 µs | 24 | 16 → 16 | 16 → 16 | 16 → 16 |
| 450 µs | 36 | 16 → 16 | 16 → 16 | 16 → 16 |

Bei 450 µs wählte das Netz in allen 36 Übungen die passende Taste.
Ohne Vorlage gelang nach 13 Beispielen zunächst nur die jeweils zuerst
geübte Zuordnung. Nach 14 waren es beide. Bis zum 36. Beispiel trat
kein Rückfall auf. Bei o und oo war der Ausgangswert bereits vor der
Fehlphase vollständig richtig. Die wiederhergestellte Leistung kann
unter anderem an der Position der Schreibmarke liegen. [E8f](E8f.md)
prüft diesen Einwand mit zusätzlichen Zeichen und Leerstellen.

Bei 300 µs blieb die Antwort auf xx durchgehend a. Nach dem 19. oder
20. Beispiel verlor die Schaltung zudem die passende Antwort auf den
eigenen sichtbaren Buchstaben d. Die freie Übung stellte diese Antwort
bei 7811 in beiden Zweigen wieder her. Bei 7813 blieb sie aus.

## Welche Daten die Aussage tragen

Die ersten zwölf Vorführungen und deren Blindproben stammen aus
[E8d](E8d-results.md). Die beiden ergänzenden Aufnahmen enthalten
zusammen 384 Entscheidungen, 768 nachgerechnete Motorpotenziale,
3.776 Tastaturereignisse und 3.296 Kamerabilder. Die acht
übernommenen und 16 neuen plastischen Speicherstände stimmen mit
der unabhängigen Wiederholung überein. Alle acht Reihen über 36
Beispiele wurden zusätzlich ab dem ursprünglichen fehlerhaften Stand
ohne Prozesswechsel und ohne Zwischenproben durchgerechnet. Die
neuronalen Protokolle und Endzustände waren identisch.

Für die Zwischenwerte wurde nach jeder Übung eine eingefrorene Kopie
auf den vollständigen archivierten Bildern geprüft. Für den Erhalt
folgten getrennt ab 12, 24 und 36 Beispielen jeweils 32 spontane
Entscheidungen mit denselben relativen Hintergrundimpulsen je Gast.
Eingesetzt wurde immer das aufgezeichnete Bild der neu gewählten Taste.
Diese Intervalle belegen kurzfristigen Erhalt im Modell. Offen bleiben
längere Zeiträume und andere Startzustände. Die Wahl von 450 µs nach
den ersten Ergebnissen in E8d war explorativ.

CheckEchoDose.lean in NERVA_Math prüft die Anzahlen je Reiz, die
Fortsetzung der beiden Reihenfolgen und ein Beispiel, in dem eine
passende Antwort mit Vorlage und eine falsche Antwort ohne Vorlage
zusammen auftreten. Die gemessene Zahl von 14 Beispielen stammt aus
der Nachrechnung der konkreten Aufnahmen.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research` mit dem Archiv aus [E8d](E8d-results.md).

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/dose-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.dose_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.dose_score "$LAB" "$OUT/retention"
python3 -m unittest echo.dose_test echo.dose_score_test echo.dose_audit_test
```

Beispiel für einen neuen Versuch im [vorbereiteten Gast](E8-run.md).

```bash
python3 -m echo.dose ../../VM/debian13/grounding-lab \
  "$LAB/spacing/7811-normal" "$OUT/7811-normal" --binary "$LAB/echo-space"
python3 -m echo.cinema_dose "$OUT/7811-normal"
```
