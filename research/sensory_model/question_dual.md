# Welches Sehfeld steuert die Vorhersage?

Nach 192 Übungen gelingen bei abwechselnden Eingängen alle
108 gemeinsamen Fälle. Bei 288 Übungen sind es noch 36.
Mit der lokalen Messung für beide Fragewege bleiben am Ende
**60 von 108** erhalten. Die Aufteilung auf zwei Messungen
erweist sich bei der längeren Übung in dieser Vorserie als
besonders empfindlich für die Reihenfolge von u und f.

[Versuch](question_dual.py) · [Archiv](results/question-dual.jsonl.xz) ·
[Fallmasken](results/question-dual-estimates.json.gz) · [Nachrechnung](audit_question_dual.py) ·
[Paarvergleich](dual_comparison.py)

![Verlauf gemeinsamer Erfolge mit lokalen und aufgeteilten Fragen](../sensory_organization/figures/question-dual.svg)

## Zwei Messungen derselben Bilder

Die [zweite Bildmessung](dual_transfer.md) ergänzt die lokale
Messung mit einer breiten und einer schmalen Karte. Jedes Bild
erregt 24 von 128 Elektroden in jedem Feld. Die Eingänge der
Motorzellen behalten in allen Varianten ihre Zuordnung zu den
beiden Messungen. Die Schwellen liegen zwischen 0,260 und 0,405.
Jedes Netz hat 1.187 Zellen und 24.800 Kontakte.

Die Auswahl und die Vorhersage besitzen je 4.096 lernende
Verbindungen. In den beiden Kontrollen stammen alle diese
Eingänge aus einem Feld. Eine Elektrode kann hier insgesamt
64 Kontakte mit einer gemeinsamen Gewichtsgrenze von 1,3
versorgen. Das für die Fragen gewählte Feld löst auch den
gemeinsamen Impuls für die Anwesenheit eines Bildes aus.

Bei der Aufteilung versorgen beide Messungen die beiden
Wege. Auf jede der 256 Elektroden entfallen 16 Kontakte zur
Auswahl und 16 zur Vorhersage mit einer gemeinsamen Grenze
von 0,65. Die erlaubte Gesamtsumme von 166,4 bleibt gleich.
Der gemeinsame Anwesenheitsimpuls stammt bei jeder Aufteilung
aus der Messung mit breiter und schmaler Karte.

## Ergebnisse auf drei Starts

Wir üben 96 Mal mit w und g und danach 192 Mal mit u und f
in umgekehrter Bedeutung. In einem weiteren Durchgang
vertauschen wir u und f. Jede Spalte zählt je 54 Fälle auf
den Starts 31300 bis 31302. Die erste Regel gelingt vor dem
Weiterlernen in allen Fällen und die neue am Ende ebenfalls.
Für die gemeinsame Lösung muss die erste Regel erhalten sein.
Für beide inneren Muster müssen **beide** Bildfelder stimmen.

| Eingänge zur Vorhersage | Nach 192, uf | Nach 192, fu | Nach 288, uf | Nach 288, fu |
|---|---:|---:|---:|---:|
| Lokal | 36 | 54 | 36 | **24** |
| Breit und schmal | 54 | 0 | 18 | 0 |
| Getrennt A | 54 | 36 | 36 | 0 |
| Getrennt B | 54 | 30 | **54** | 0 |
| Hälften A | 54 | 36 | 18 | 0 |
| Hälften B | 54 | 0 | 48 | 0 |
| Abwechselnd A | 54 | 54 | 36 | 0 |
| Abwechselnd B | 54 | 36 | 36 | 0 |
| Gemischt A | 42 | 30 | 42 | 0 |
| Gemischt B | 54 | 42 | 36 | 0 |

In jeder [Verdrahtung](../examples/sensory_organization/timed_visual/dual.rs)
erhalten zwei benachbarte Schwellenränge komplementäre Quellen.
Bei A beginnt der erste Rang getrennt mit allen Adressen aus
der breiten und schmalen Karte, bei den Hälften mit den ersten
64 daraus, beim Wechsel mit den geraden Adressen und bei der
Mischung mit einer zufällig gewählten Hälfte. B vertauscht
beide Felder. Für jede Zeile mit Aufteilung wurden beide
Quellenanordnungen der Auswahl geprüft. Sie liefern dieselben
Trefferzahlen und dieselben korrekten Fälle.

## Die beiden Wege getrennt verändern

Bei gleicher Zuordnung der Auswahl und einem Wechsel allein
in der Vorhersage ändern sich nach 192 Übungen 192 einzelne
Fallurteile, nach 288 Übungen 108. Halten wir die Vorhersage
fest und wechseln nur die Auswahl, ändert sich zu beiden
Zeitpunkten kein vollständiges motorisches Fallurteil.

Für diesen Vergleich zählen wir beide Regeln einzeln, die
zwei Zuordnungen von u und f, beide festen Varianten des
jeweils anderen Wegs, vier Schaltungen, drei Starts und 18
Fälle. Das ergibt je 1.728 verbundene Vergleiche pro Zeitpunkt.
Bei der Übertragung auf h, r und y ergeben sich nach 192
Übungen auch beim Wechsel der Auswahl 13 Unterschiede unter
864 Vergleichen. Die Auswahl hat damit messbare Folgen für
die Weiterleitung neuer Zeichen.

Die Schaltung mit rein lokalen Fragen verliert zwischen den
Prüfungen nach 192 und 288 Übungen 48 gemeinsame Fälle und
gewinnt 18 hinzu. Bei den geteilten Fragewegen gibt es keine
solchen Zugewinne. Das Ergebnis gilt für zwei konkrete
Fragepaare und drei Starts. Die beiden Kontrollvarianten
ändern zusammen mit dem Frageeingang auch den Ursprung des
Anwesenheitsimpulses. Die getrennte Aussage über die beiden
Wege beruht daher nur auf den 16 aufgeteilten Schaltungen.

## Nachrechnung

Die Nachrechnung prüft beide Elektrodengruppen der Bilder
aus dem Archiv und alle Lernvorgänge nach ihrem tatsächlichen
Ursprung. Sie bestätigt in 216 Netzläufen insgesamt 265.032
Folgen mit 82.813.825 Impulsen, 29.859.840 lokalen Änderungen
und 7.962.624 gespeicherten Gewichten.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/question-dual
python3 -B -m sensory_model.question_dual "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_question_dual "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_model.dual_comparison "$p-estimates.json.gz"
python3 -B -m sensory_organization.question_dual_figure
~~~
