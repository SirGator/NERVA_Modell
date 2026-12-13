# H253 · Ortswechsel erkennen und die bereits gegebene Antwort erhalten

[Plan](H253.md) · [Berechnung und Tests](https://github.com/SirGator/NERVA_Modell/tree/bc97f02c192a116536c781bc0192452386860bee/research/intrinsic) · [Lean](https://github.com/SirGator/NERVA_Math/blob/27efdcf1a56650bf30776d741d358182b700017d/research/validation/CheckLocalDisplacement.lean)

**Eine getrennte Verschiebung von drei Bildgruppen erlaubte bei
allen vier eingerückten Fragen genau den passenden optischen
Vorschlag.** Auf 84 späteren Bildern mit korrekter Antwort blieb
jeweils nur der Ruhekontakt aktiv. Eine feinere Aufteilung der
Bildstellen lieferte auf sämtlichen 84 Bildern zwei widersprüchliche
Vorschläge. Dann passten zugleich „Buchstabe“ und „Ruhe“.

Dies ist eine nachträgliche Rechnung auf den Sensorbildern aus
[H249](H249-results.md) und [H252](H252-results.md). Im Gast
selbst blieben alle vier eingerückten Aufgaben ungelöst. Die
Rechnung verändert weder Lernstand noch Motorik.

## Der Konflikt an der Eingabezeile

Die variable Maske von [H248](H248-results.md) enthält 3 676
Stellen. Unterteilen wir sie bei mindestens 32 leeren Zeilen
oder Spalten, entstehen genau die vier in [H250](H250-results.md)
getrennt untersuchten Bereiche. Die räumliche Teilung benötigt
weder einen Textleser noch die Aufgabennummer.

| Bereich nach der Teilung | Stellen | Verschiebung in zwei eingerückten Fragen | Verschiebung für eine konkurrierende erneute Taste |
|---|---:|---:|---:|
| Fragetext | 3 240 | +22 | 0 |
| Letzte Stelle des ersten Ordners | 38 | 0 | 0 |
| Eingabezeile | 371 | 0 | +10 |
| Erste Stelle des letzten Ordners | 27 | 0 | 0 |

Die dritte Spalte gibt die exakten Treffer der richtigen
Vorlagen auf H252-Bildern 77 und 94 an. Die vierte zeigt den
Konkurrenten zur Ruhe auf H249-Bildern 146 und 163, gezählt
ab null. Auf diesen zwei Bildern steht bereits y bzw. x am
Prompt. Eine Terminalzelle weiter rechts kann der Vergleich
die Eingabezeile wieder der noch unbeantworteten Frage zuordnen.
Am tatsächlichen Ort passt die Ansicht nach der Antwort.
Über alle 84 Folgebilder erreicht der zusätzliche Treffer
bei dieser Teilung erstmals die Reichweite von zehn Pixeln.

Bei mindestens 128 leeren Zeilen oder Spalten bleiben die
38 Stellen des ersten Ordners und die 371 der Eingabezeile
in einer gemeinsamen Gruppe mit 409 Stellen. Beide müssen dann
denselben Versatz haben. Der konkurrierende Treffer fällt weg.
Die 3 240 Stellen der Frage dürfen sich weiter gemeinsam bewegen.
Die 27 Stellen des letzten Ordners bilden die dritte Gruppe.
Für genau diese Maske ergeben alle ganzzahligen Mindestbreiten
von 103 bis 174 dieselbe Teilung. Die entsprechenden Werte
für vier Gruppen sind 27 bis 102. Beide Intervalle wurden nach
der Messung der Zweierpotenzen aus der Geometrie bestimmt.

## Vergleich der vollständigen Aufzeichnung

Die Tabelle zeigt alle geprüften Teilungen bei einer Reichweite
von 22 Pixeln. Die Breite bezeichnet die Mindestzahl
aufeinanderfolgender leerer Zeilen oder Spalten. Vor der Frage
fand sich in keinem der 144 Fenster ein passendes Vorbild.
Die zwölf Fragen ohne Einrückung ergaben immer den passenden
Buchstaben als einzigen Vorschlag.

| Breite | Gruppen | Nur richtiger Buchstabe bei Einrückung | Nur Ruhe nach korrekter Antwort | Irgendein Treffer auf den 28 Bildern nach einer Fehlwahl |
|---|---:|---:|---:|---:|
| Ein gemeinsamer Versatz | 1 | 0/4 | 84/84 | 0/28 |
| 1 | 32 | 4/4 | 0/84 | 6/28 |
| 2 | 26 | 4/4 | 0/84 | 6/28 |
| 4 | 24 | 4/4 | 0/84 | 6/28 |
| 8 | 6 | 4/4 | 0/84 | 6/28 |
| 16 | 5 | 4/4 | 0/84 | 6/28 |
| 32 | 4 | 4/4 | 0/84 | 6/28 |
| 64 | 4 | 4/4 | 0/84 | 6/28 |
| 128 | 3 | 4/4 | 84/84 | 0/28 |
| 256 | 1 | 0/4 | 84/84 | 0/28 |

Bei jeder Teilung reproduzierte Reichweite null die im Gast
gemessenen Treffer und Ausgänge des Zusatzwegs in allen 272
Fenstern. Bei drei Gruppen war 22 die kleinste erforderliche
Reichweite für die vier eingerückten Fragen. Keine weitere
Vorlage trat bis 128 hinzu. Bei nur einem gemeinsamen Versatz
kam keine dieser vier Zuordnungen zustande. Bei der feinsten
Teilung und Reichweite 32 konkurrierten sogar bei vier der
16 ersten Fragebilder verschiedene Buchstaben.

Die 28 Bilder nach Fehlwahlen stammen aus der wirklichen
Fehlergeschichte im Gast. Sie enthalten keine Beobachtung,
wie sich das System nach einem anderen Vorschlag weiterbewegt
hätte. Auch die 84 Ruhefenster sind aufeinanderfolgende
Ansichten aus zwölf Aufgaben. Die 272 Eingaben enthalten
insgesamt 55 unterschiedliche Sensorbilder.

## Formale und empirische Grenzen

Der Lean-Beweis zeigt, dass jeder gemeinsame Treffer auch mit
getrennten Verschiebungen möglich ist. Bei vorhandener richtiger
Vorlage ist sie genau dann eindeutig, wenn es je Konkurrenten
mindestens eine Gruppe gibt, die ihn bei jedem zulässigen
Versatz ablehnt. Bei größerer Reichweite bleiben bisherige
Konkurrenten erhalten. Im konstruierten Zeilenbeispiel 01 und 10
passt ab Radius zwei auch die vertauschte Belegung.

Die Einteilung mit drei Gruppen wurde auf bekannten Aufnahmen
gefunden. Dass eine bestimmte Stelle des Ordnernamens hier die
Eingabezeile räumlich bindet, kann vom Fensterlayout abhängen.
Ein sinnvoller nächster Test bewegt die Zeile und die Liste
unabhängig und enthält auch schon beantwortete Fragen. Bei den
vier eingerückten Fragen fehlen gerade die Bilder nach einer
richtigen Antwort. Ein Erfolg der Motorik oder eine allgemeine
Regel für Wortrollen bleibt offen.

## Reproduktion

Mit den privaten Archiven H248, H249 und H252 ab research und
freiem Ziel H253 ausführbar.

```sh
python -B -m unittest intrinsic.test_local_displacement
OPENBLAS_NUM_THREADS=1 python -B -m intrinsic.local_displacement "$INTR"
```

Alle sechs Tests bestanden, darunter der Vergleich mit einer
skalaren Rechnung auf kleinen Zufallsbildern. Eine zusätzliche
Rechnung ohne gepackte Bits bestätigte für die gemeinsame
Verschiebung und die Breiten 32 und 128 alle Mindestweiten auf
den 55 verschiedenen Bildern. Die lokale Datei H253/results.json
hat SHA-256 `f2a2f8e7fe25d66741921434ee7602b28c7d37eba1e4eda8c532e0a8251d68ed`.
