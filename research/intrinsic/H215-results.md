# H215 · Zwei Stufen trennen Buchstaben und erkennen die Wirkung von Enter

[Plan](H215.md) · [Nachrechnung](effect_range.py) · [Tests](test_effect_range.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e651f6b4885b8f2617b6aa98a9b3a5aa81a08695/research/validation/CheckEffectRange.lean)

**In beiden Verläufen erkannte die zweistufige Auslese alle 28
vorgeführten Tastenwirkungen eindeutig.** Die bisherige Auslese
erkannte die 20 Buchstaben, blieb aber nach allen acht
Enter-Anschlägen stumm. Mit der neuen Auslese blieben zugleich
alle bisherigen Treffer bei den 26 Buchstabenproben erhalten.

Wir prüften die gespeicherten Zustände aus [H211](H211-results.md)
nach acht weiteren Übungen bei Takt 29 232. Im ungestörten Verlauf
leiteten 2 827 Kontakte, im Verlauf mit äußerer Rücktaste 2 555.
Wir hielten diese Kontakte für alle Bilder fest. Während der
ursprünglichen Vorführungen waren die Zuordnungen noch im Aufbau.
Die Nachrechnung sandte keine Taste an den Gast.

## Warum ein gemeinsamer Faktor scheitert

Eine Zelle erhält für jedes der `n` aktiven Änderungsmerkmale eine
Einheit Antrieb. Ein Merkmal, das nur im Bild oder nur unter den
leitenden Kontakten vorkommt, kostet `k` Einheiten. Bei `d` solchen
Unterschieden feuert die Zelle genau dann, wenn `n − k·d ≥ 8` gilt.
Wir prüften alle ganzen Faktoren von 1 bis 16. Als Treffer zählte
nur die alleinige Antwort der passenden Zelle.

Die folgenden Abstände stammen aus dem ungestörten Endzustand.
Der Fremdabstand ist der kleinste Abstand zu einer der übrigen
28 Zellen. Für jede der beiden Vorführungen ergaben die vier
Wiederholungen dieselben Werte.

| Beobachtete Wirkung | Merkmale | Zielabstand | Fremdabstand |
|---|---:|---:|---:|
| l | 78 | 0 | 20 |
| s | 97 | 0 | 24 |
| Enter nach `ls` | 247 | 49 | 185 |
| p | 106 | 0 | 25 |
| w | 105 | 0 | 35 |
| d | 111 | 0 | 41 |
| Enter nach `pwd` | 222 | 18 | 172 |

Nach `ls` muss der Faktor höchstens vier betragen, damit die
Enter-Zelle feuert. Beim p muss er mindestens vier betragen,
damit die nächste fremde Zelle stumm bleibt. Genau vier genügt
für alle sieben gezeigten Wirkungen.

Bei der [H136-Probe](H136-results.md) für n liegen jedoch nur
sieben Unterschiede zur Zelle für h vor. Bei 81 Merkmalen bleibt
h erst ab Faktor elf stumm. Bei Faktor vier antworten auf die
Bilder von h und n jeweils beide Zellen.

## Wie die zweite Stufe entscheidet

Alle Zellen prüfen zuerst mit Faktor 16. Sobald mindestens eine
feuert, bleibt die gesamte Antwort dieser Stufe bestehen. Das
gilt auch bei mehreren gleichzeitig feuernden Zellen. Nur bei
vollständiger Stille gilt die Antwort mit Faktor 4. Beide Stufen
sehen dieselbe Bildänderung. Keine Taste erhält eine Sonderregel.

| Verlauf | Auslese | H136-Buchstaben | Vorgeführte Buchstaben | Vorgeführtes Enter | Sonstige Fenster ohne Kopie mit Aktivität |
|---|---|---:|---:|---:|---:|
| Ungestört | 16 | 26/26 | 20/20 | 0/8 | 0/49 |
| Ungestört | 4 | 24/26 | 20/20 | 8/8 | 0/49 |
| Ungestört | Zweistufig | 26/26 | 20/20 | 8/8 | 0/49 |
| Mit Rücktaste | 16 | 23/26 | 20/20 | 0/8 | 0/55 |
| Mit Rücktaste | 4 | 21/26 | 20/20 | 8/8 | 0/55 |
| Mit Rücktaste | Zweistufig | 23/26 | 20/20 | 8/8 | 0/55 |

Die letzte Spalte zählt jede Antwort außerhalb der vorgeführten
Anschläge in Fenstern ohne eigene Tastenkopie. In beiden Verläufen
enthielten jeweils 16 dieser Fenster aktive Änderungsmerkmale.
Bei Faktor eins feuerten in allen 16 Fenstern Zellen. Bei der
zweistufigen Auslese blieben sie stumm. Auf die Buchstaben j,
k und q reagierte der gestörte Endzustand weiterhin nicht.

## Eigene Tasten als gesonderte optische Kontrolle

Für die übrigen Fenster verglichen wir die Bildänderung mit
der tatsächlich ausgeführten eigenen Taste. Wir ließen dafür
den sonst bei einer Eigenkopie wirksamen Abzug von 128 Einheiten
weg. Die Werte beschreiben die optische Zuordnung am Ende der
Übungen. Im ursprünglichen Lauf galt weiterhin die Eigenhemmung.

| Verlauf | Faktor 16 | Faktor 4 | Zweistufig |
|---|---:|---:|---:|
| Ungestört | 56/59 | 54/59 | 58/59 |
| Mit Rücktaste | 27/53 | 31/53 | 31/53 |

Im gestörten Verlauf enthielten 22 der 53 Rückmeldungen kein
aktives Änderungsmerkmal. Alle 22 blieben stumm. Die übrigen 31
ergaben bei der zweistufigen Auslese jeweils die passende Antwort.

## Was Lean absichert

Lean prüft für die angegebenen Abstände des ungestörten Zustands
alle sieben Vorführungsfälle und die 26 Buchstabenproben. Kein
einheitlicher ganzzahliger Faktor löst beides. Die zweistufige
Regel erhält jede nichtleere strenge Antwort. Eine bisher richtige
Antwort kann dadurch nur verloren gehen, wenn Stille verlangt war
und die zweite Stufe eine Zelle aktiviert.

Die Bildabstände sind externe Messwerte. Ob sich die Reaktion
bereits aus dem vorherigen Bild ankündigt, untersucht
[H216](H216-results.md). Das Ausführen eines vollständigen
Befehls erfordert zusätzlich die eigene Motorwahl.

## Wiederholung

Ab `research/` mit den privaten H211-Aufnahmen, der
Kontaktauswertung von H211 und den H136-Proben. Die Ergebnisdatei muss
einen neuen Pfad erhalten.

```sh
python -B -m unittest intrinsic.test_effect_range
python -B -m intrinsic.effect_range "$INTR/H211" "$INTR/setup-H215/results.json"
```

SHA-256 der Auswertung
`7baa8423d956e6a0606f215155a99a7899800d49ef83bb79aba4f6bbf744c471`.
