# H265 · Eine eindeutige Lage genügt noch nicht

[Plan](H265.md) · [Berechnung](https://github.com/SirGator/NERVA_Modell/blob/7750c4f404bef9b9d731fa0fa469b9af72842e47/research/intrinsic/unique_margins.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/ca123b1c21c27a779138997d4d7f0b04cf392e5c/research/validation/CheckUniqueMargins.lean)

**Bei örtlicher Schätzung aus eindeutigen Lagen entfiel die
Konkurrenz zwischen x und y. Gleichzeitig verloren vier Fragen
aus H262 sämtliche Vorschläge.** Auf Brinaxy blieb der
richtige Vorschlag erhalten. Bei Brinayx ging er für beide
Fragen und beide letzten Ordner verloren.

## Schätzung ohne Sollwerte

Wir prüften die Aufnahmen aus [H264](H264-results.md). Der
größere Kalibrierumfang enthält zusätzlich alle H257-Bilder.
Kein Bild aus H262 bestimmt die Grenzen. H261 wiederholt
H257 und ist daher keine unabhängige Stichprobe. Die
Schätzung verwendet die Bilder vor und nach den Tasten,
ohne Zugang zur Richtigkeit, zum Zeitpunkt oder zum
Aufgabentext als Zeichenfolge.

Eine Gruppe kann eine Vorlage bei einem bestimmten Versatz
erkennen, während eine andere Gruppe dieselbe Vorlage ganz
ausschließt. Ein einziger Ort bei vollständigen Treffern kann
deshalb lokal mehrdeutig sein. Lean zeigt die direkte Implikation
bei mindestens einem vollständigen Treffer und ein Gegenbeispiel
für die Umkehrung. Zwei Vorlagen an einem Ort sind zulässig.
Dieselbe Vorlage an zwei Orten reicht für Mehrdeutigkeit aus.

Die vier Bildzahlen folgen der Reihenfolge Frage, erster Name,
Eingabezeile und letzter Name. Randangaben nennen links und rechts.

| Aufnahmen | Prüfung | Lagen | Beitragende Bilder je Gruppe | Rand erster Name |
|---|---|---|---|---|
| H249 | Vollständig | Alle oder eindeutig | 64 / 64 / 64 / 64 | 12, 16 |
| H249 | Lokal | Alle oder eindeutig | 64 / 104 / 104 / 104 | 12, 16 |
| H249 und H257 | Vollständig | Alle | 112 / 112 / 112 / 112 | 3, 3 |
| H249 und H257 | Vollständig | Eindeutig | 112 / 98 / 112 / 112 | 4, 3 |
| H249 und H257 | Lokal | Alle | 160 / 260 / 212 / 260 | 3, 3 |
| H249 und H257 | Lokal | Eindeutig | 160 / 156 / 212 / 260 | 4, 16 |

Fragetext und letzter Name behalten stets die Grenzen 16, 16
und 16, 2. Die Eingabezeile wechselt bei Hinzunahme von H257
von 16, 16 zu 2, 16.

## Vorschläge auf den ersten Fragebildern

Je vier Zahlen stehen für allein richtig, mehrere Ausgänge,
allein falsch und fehlend. Die letzte Spalte zählt erhaltene
alleinige Ruhevorschläge nach einer tatsächlich richtigen
ersten Taste bei 6, 11 und 14 möglichen Folgebildern.

| Schätzung | H257 und H261 je | H262 | Ruhe H257 / H261 / H262 |
|---|---|---|---|
| Nur H249, alle vier Verfahren | 0 / 0 / 0 / 12 | 4 / 0 / 0 / 12 | 0 / 0 / 4 |
| Zusätzlich H257, alle Lagen, beide Verfahren | 10 / 2 / 0 / 0 | 12 / 4 / 0 / 0 | 6 / 11 / 14 |
| Zusätzlich H257, vollständig und eindeutig | 10 / 1 / 1 / 0 | 12 / 2 / 2 / 0 | 6 / 10 / 12 |
| Zusätzlich H257, lokal und eindeutig | 8 / 0 / 0 / 4 | 12 / 0 / 0 / 4 | 3 / 7 / 10 |

Alle acht Varianten erhielten die früheren Ergebnisse auf
H249, H252 und H255 einschließlich der vier fehlenden
Vorschläge bei 66 Pixeln. Kein Vorschlag trat auf den 648
früheren Bildern auf. Ausbleibende Vorschläge können
anderen Wegen die Motorentscheidung überlassen. Die Rechnung
hat keine solche Entscheidung simuliert. [H266](H266.md)
prüft, was vom Seitenunterschied nach Abzug der auf beiden
Seiten gemeinsamen Breite bleibt.

Ab research mit privaten Aufnahmen und freiem H265.

```sh
python -B -m unittest intrinsic.test_unique_margins
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.unique_margins "$INTR"
```

H265/results.json hat SHA-256
`c15f9639dbae95a5aa4bf89de7f981bcd9d9b8d1e763eaeb8ff876ddfa4868b1`.
