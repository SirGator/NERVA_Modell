# H160 · Die gelernte Ablesung im zweiten Fenster entscheidet

[Plan](H160.md) · [Berechnung](context_cross.py) · [Tests](test_context_cross.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/65c6fb4f4f5dc30df5b637a9e260dede3285c197/research/validation/CheckContextCross.lean)

**In allen 56 gerichteten Vergleichen mit verschiedenen
Ausgangsantworten genügte der Austausch der 29 lokalen
Ströme während der sichtbaren Vorlage zum Wechsel der ersten
freien Wahl.** Ein Tausch nur im Fenster davor oder nur im
Fenster danach bewirkte keinen solchen Wechsel. Dies ist eine
Nachrechnung am Archiv von [H159](H159-results.md). Das
ursprüngliche Netz, die Gewichte, die Bilder und die
Tastaturereignisse der VM blieben unverändert.

## Was wurde getrennt?

Die drei Unterrichtsfolgen hinterließen verschiedene Motorzustände.
Beim Vergleich des passenden mit dem umgekehrten oder gemischten
Unterricht unterschieden sich jeweils die gespeicherten Zustände
aller 29 Motorzellen, darunter elf Membranpotentiale. Zwischen
umgekehrtem und gemischtem Unterricht unterschieden sich vier
Zellen, dort nur Zeitmarken und Impulszähler.

Für dieselbe Prüfung stimmten die Sensorbilder samt dem letzten
Unterrichtsbild zwischen den drei Zweigen überein. Bis zur
ersten freien Wahl waren auch die Ankünfte aus dem Kern an den
Motoren und die feuernden lokalen Zellen gleich. Die 29
Kontextströme konnten dennoch abweichen. Wir berechneten sie
aus den lokalen Zählern und den vorigen Sensorbildern erneut.
Alle 180 Vektoren stimmten mit der Aufzeichnung überein.

In jeder Zeile behielten wir den jeweiligen Motoranfang und
alle ankommenden Impulse bei. Die Spalte lieferte die
Kontextströme für dieselben drei Bilder. Jeder Eintrag zählt
richtige und umgekehrte Paare anhand der ersten freien Wahl.
Pro Feld gibt es zehn Paare. Nur die Diagonale hat ein
entsprechendes Original im Gast. Dort stimmten auch alle
Motorimpulse, Ströme und Ladungen im Nachlauf.

| Motoranfang | Passende Ströme | Umgekehrte Ströme | Gemischte Ströme |
|---|---:|---:|---:|
| Passend | 6 / 0 | 0 / 4 | 0 / 0 |
| Umgekehrt | 6 / 0 | 0 / 4 | 0 / 0 |
| Gemischt | 6 / 0 | 0 / 4 | 0 / 0 |

Auch die konkreten 20 Tastenentscheidungen waren je Spalte
identisch über alle Zeilen. In 14 der 20 Situationen gab es
zwischen den Spalten Unterschiede. Bei den übrigen sechs
entstand dieselbe erste freie Wahl aus allen neun Kombinationen.
Alle 60 Rechnungen mit Strom null ergaben eine Kopie. Alle
60 Rechnungen mit durchgehend schneller Abnahme ergaben eine
Pause. Beide konstanten Kontrollen verfehlten jedes Paar.

## Welches Fenster war ausschlaggebend?

In jeder Richtung unterschieden sich der passende und der
umgekehrte Zweig 14 Mal, der passende und der gemischte 6 Mal,
der umgekehrte und der gemischte 8 Mal. Damit sind es 28
ungeordnete oder 56 gerichtete Vergleiche mit verschiedener
Wahl. Diese Vergleiche beruhen auf denselben 20 Situationen.
Sie sind keine unabhängigen Wiederholungen.

| Ersetzte lokale Ströme | Wahl der anderen Gruppe bei ursprünglich verschiedener Wahl | Unverändert bei ursprünglich gleicher Wahl |
|---|---:|---:|
| Alle drei Fenster | 56/56 | 64/64 |
| Nur erstes Fenster, Aufgabe sichtbar | 0/56 | 64/64 |
| Nur zweites Fenster, Buchstabe sichtbar | 56/56 | 64/64 |
| Nur drittes Fenster, Buchstabe gelöscht | 0/56 | 64/64 |

Bei H159 verwenden die Kontextkontakte während der sichtbaren
Vorlage das vorherige Bild mit der leeren Terminalzeile.
Das grenzt die Wirkung auf ein Zeitfenster und einen Signalweg
ein. Die verwendeten Ströme betreffen jeweils alle 29 Zellen.
Welche einzelne Zelle hinreichend wäre, ist damit offen.
Die Rechnung endet vor der ersten abweichenden Rückmeldung.
Spätere Wahlen und Bildfolgen lassen sich daraus nicht ableiten.

## Mathematische Reichweite

Unter festen Ankünften, Startzuständen und Rückmeldungen
beweist Lean durch Induktion über die Fenster, dass gleiche
Einteilungen in negative und nichtnegative Ströme denselben
Motorendzustand liefern, wenn nur die daraus folgenden
Abklingraten eingehen. Bei einer geänderten Wahl muss mindestens
eine Rate wechseln. Ein Gegenbeispiel liefert bei verschiedenen
Restladungen dieselbe aktive Wahl. Für eine Matrix mit
konstanten Spalten und zwei verschiedenen Spaltenantworten
schließt `kreuzung` eine Erklärung allein durch den Zeilenzustand
aus. Die Voraussetzungen zu den aufgezeichneten Werten sind
Messbefunde. Die Prüfung umfasst keine unbekannten Anweisungen.

## Nachlauf

Mit der [geprüften privaten H159-Aufnahme](H159-results.md)
und den genannten Vorläufern aus NERVA_Modell/research ausführen.
Die Ausgabe liegt außerhalb des Archivs. Es ist kein Gast nötig.

```bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1
CHECK=$(mktemp -d "$ROOT/check-H160.XXXXXXXX")
python -B -m unittest discover -s intrinsic -t .
python -B -m intrinsic.context_cross "$ROOT/H159" "$CHECK/summary.json"
cd ../../NERVA_Math
lake env lean -j2 -DwarningAsError=true research/validation/CheckContextCross.lean
```

SHA-256 der lokalen Auswertung
`1cd2a262a777aa6cdc42436fd3c5644db1d827b8a92c76b3b8fe54f2f5870550`.
Die zugehörige Videoquelle ist die unveränderte H159-Aufnahme.
