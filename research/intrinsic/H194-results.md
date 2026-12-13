# H194 · Kann die erste Taste durch langsameres Abklingen gewinnen?

[Aufnahme H192](H192-results.md) · [Berechnung](sequence_rates.py) · [Tests](test_sequence_rates.py) · [Zählverfahren](rate_profiles.py) · [Lean zur Restladung](https://github.com/SirGator/NERVA_Math/blob/e2bb43319e8a22be8165a4780ec4531c515a2ed0/research/validation/CheckSequenceTail.lean)

**Bei keiner der 16 Vorführungen mit zwei verschiedenen Buchstaben
konnte das Netz im ersten freien Fenster den ersten Buchstaben
ausgeben.** Sogar wenn sich jede der 29 Motorbahnen in jedem
Fenster unabhängig für eine der beiden vorhandenen Abklingraten
entscheiden könnte, erzeugte die Bahn des ersten Buchstabens dort
keinen einzigen Impuls. Damit liegt die Grenze vor der gemeinsamen
Auswahl der Taste.

## Was statt der gemessenen Wahl möglich gewesen wäre

Alle Einträge erlauben auch Stille. Ein Strich bedeutet, dass es
keine mögliche Taste gab. Die Mengen waren für die Kopier- und
Warteformulierung jeweils gleich, die tatsächlichen Entscheidungen
bei p und z in C verschieden.

| Vorlage | C mögliche Taste | M mögliche Taste |
|---|---|---|
| Keine, beide Terminalfragen | – | – |
| l | – | l |
| s | – | s |
| p | p | p |
| z | z | z |
| ls | – | s |
| sl | – | l |
| ll | – | l |
| ss | – | s |
| pz | z | – |
| zp | p | – |

Bei den zehn Warteaufträgen, die in H192 tatsächlich ohne Taste
endeten, lassen sich zwei Arten der ersten Pause unterscheiden.
Bei p und z in C genügte die Umstellung einer Bahn, um die jeweils
verfügbare Taste auszulösen. Die Restladung bei der Freigabe lag
im Original jeweils bei 1041, beim entsprechenden Kopierauftrag
bei 40209. Das ist ein beobachtbarer Beitrag zur Unterdrückung.
Die übrigen **acht** Pausen der Warteaufträge blieben unter allen
Ratenwahlen erhalten. Daraus folgt keine allgemeine Unfähigkeit
zu handeln. Auch die vier Terminalfragen ohne Beispiel blieben im
ersten Fenster unter allen Ratenwahlen still.

Bei ls in M lagen bei Freigabe die Ladungen für l und s bei 14656
und 24279. Über alle Raten konnte die erste Bahn höchstens null,
die zweite höchstens einen Impuls erzeugen. Bei sl tauschten die
Buchstaben ihre Rollen. Bei pz und zp in M lösten selbst beide
lokalen Meldungen keine mögliche Taste bei Freigabe aus. Bei ll
und ss lädt der zweite lokale Impuls dieselbe Bahn erneut auf.
Die Ladung nach diesem Impuls bewahrt keine Anzahl der Wiederholungen.

## Gültigkeit der Rechnung

Wir verwendeten die gemessenen Ankünfte, lokalen Impulse und den
vollständigen motorischen Startzustand jeder Prüfung. Der vorhandene
[Motor](../examples/tail_motor.rs) berechnet die Bahnen unabhängig
bis zur gemeinsamen Wahl. Vor Freigabe erreichen keine Vorschläge
den Gast. Für eine Vorlage mit zwei Zeichen gibt es vier Fenster
externer Tasten und das erste freie Fenster. Pro Bahn sind das 32
Verläufe aus langsamem und schnellem Abklingen. Diese Wahl umfasst
auch Kombinationen, die das gelernte Netz selbst nie erzeugen würde.

Die Rechnung nutzt gemeinsame Anfänge und zählt die Kombinationen
der Bahnen exakt. Für jede Rangfolge einer Bahn multiplizieren wir
die Anzahlen aller strikt schwächeren Alternativen der anderen
Bahnen. Maßgeblich sind Impulszahl, Zeitpunkt des ersten Impulses
und Zahl der Ankünfte. Stille und Gleichstände werden getrennt
gezählt. So sind je Paarauftrag 2^145 Kombinationen, je Einzelzeichen
2^87 und je Frage ohne Vorlage 2^29 erfasst. Kein Ausgang entstand
nur durch Gleichstand. Die möglichen Wahlen blieben sogar erhalten,
wenn nur eine Bahn vom Original abweichen durfte.

Die beobachteten Verläufe reproduzierten in allen 5504 Motortakten
bis einschließlich der ersten freien Entscheidung die Ladung,
den Strom, die Impulse und die dekodierte Wahl. Lean begrenzt die
Ladungen nach 95 und 63 Abklingtakten. Die Aussage über tatsächliche
Impulse beruht auf dem Nachlauf der gemessenen Zustände.

Die erste freie Wahl ist der Endpunkt. Eine spätere richtige
Eingabe nach einer Pause bleibt prinzipiell möglich. Andere
Zeitkonstanten, anders gelernte visuelle Kontakte und veränderte
Kernankünfte sind offene Versuche. Kein Ergebnis floss zurück
ins Netz oder in die VM.

```bash
python -B -m unittest intrinsic.test_rate_profiles intrinsic.test_sequence_rates
python -B -m intrinsic.sequence_rates "$INTR/H192" "$INTR/setup-H194/reach.json"
```

SHA-256 von `reach.json`
`1e338bbddc48feb7570c5573a8a3de006a61452759f2e67a7e921e6ccf6ebac6`.
