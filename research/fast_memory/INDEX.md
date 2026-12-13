# M3b · Erhalten seltener Kontexte bei kleinerem Speicher

## Festlegung nach dem Versuch mit der Mindesthäufigkeit

Beim Löschen aller Kontexte mit weniger als 27 Beobachtungen stieg der
Fehler von 2,299 auf 2,484 Bit pro Byte. Können wir stattdessen einen
kompakten Textindex verwenden, der alle Häufigkeiten exakt erhält?
Die Messwerte der Vergleichsmodelle sind bereits bekannt. Hier geht es
um die Gleichheit der Ergebnisse zweier Darstellungen.

Der [FM-Index von Ferragina und Manzini](https://arpi.unipi.it/handle/11568/92400)
motiviert die Speicherung der Burrows-Wheeler-Transformation mit
Stützstellen für die Vorkommenszahlen. Wir kehren das Training um.
Vorgänger eines umgekehrten Kontextes sind dann die gesuchten
Folgezeichen im Original. Es gibt genau ein gesondertes Endezeichen.
Ein Vorkommen ganz am Ende des Originals hat keinen Nachfolger und
zählt bei der Schätzung nicht mit.

Gespeichert werden die transformierten Bytes, die Lage des Endezeichens
und die gelernten Mischparameter. Bei jedem Laden entstehen Stützstellen
im Abstand von 512 Zeichen mit je 256 Zählern. Der Baum des gesamten
Trainings ist zur Vorhersage nicht mehr verfügbar. Kurzzeitig aktiv sind
nur die Stufen der aktuellen Anfrage. Das Budget für den geladenen Zustand
einschließlich der dafür reservierten Zähler beträgt 3 469 824 Bytes.
Die NERVA-Simulation, der Testtext, der Aufbau mit dem ursprünglichen
Trainingsbaum sowie der Arbeitsspeicher der Laufzeit liegen außerhalb
dieser Grenze. Die Modellgröße ist daher kein Maß des Prozessspeichers.

Die Prüfung muss die sechs Verlust- und Trefferwerte, die Messungen
aller 256 Ausgänge an 224 Stellen und alle 16 Fortsetzungen aus dem
unverkürzten Versuch unverändert reproduzieren. Training und Abruf
laufen in getrennten Prozessen. Zusätzlich prüfen kleine Tests die
Zähler direkt an allen Positionen, einschließlich Nullbytes, mehrfacher
Vorkommen, fehlender Kontexte und Stützstellengrenzen.

**Datenschutz.** Der Index enthält den gesamten Trainingstext in
umkehrbarer Form. Er verbleibt wie der Ausgangstext im privaten
Messordner. Die kompakte Darstellung ist keine Anonymisierung.

## Nachweis und Verwendung

Die Datei umfasst 1 029 215 Bytes. Davon entfallen 1 003 855 Bytes
auf die transformierte Folge einschließlich des besonderen Endes,
25 344 auf die Mischparameter und 16 auf den Dateikopf. Der geladene
Index benötigt mit seinen Stützstellen 3 012 999 Bytes. Zusammen mit
84 784 Bytes für Parameter und aktive Zähler sind es **3 097 783 Bytes**.
Der Test reproduziert sämtliche vorher festgelegten Messwerte exakt.
Der Lean-Satz `Research.FastMemory.continuation_bijection` zeigt die
Umkehrbarkeit der einzelnen Fundstellen für beliebige endliche
Zeichenfolgen. Die Implementierung der Rangabfragen wird durch die
Rust-Tests und die Gegenrechnung geprüft.

Nach dem [Bau](README.md) und der [Textaufteilung](LANGUAGE.md)
lässt sich ein Modell einmal erzeugen und beliebig oft lokal lesen.
Die erste Zeile erzeugt eine neue Datei und überschreibt keine
vorhandene. Die zweite Zeile benötigt nur diese Datei und den
gewünschten Textanfang. Der Startwert steuert die Stichprobe.

```bash
"$MODEL" language-pack "$RUN/train.txt" "$RUN/text.fm"
"$MODEL" complete-index "$RUN/text.fm" 'I ' 741
"$MODEL" language-index "$RUN/text.fm" "$RUN/test.txt" > "$RUN/index.json"
python3 -B - "$RUN" <<'PY'
import json, sys
from pathlib import Path
run = Path(sys.argv[1])
a, b = [json.loads((run/f).read_text()) for f in ("report.json", "index.json")]
for key in ("metrics", "checks", "samples", "gates", "test_error"):
    if a[key] != b[key]:
        raise ValueError(key)
print(b["bytes_allocated"])
PY
```

Der Text kann durch eine andere lokale Trainingsdatei ersetzt werden.
Die Ausgabe erfolgt byteweise. Die lesbare Textansicht ersetzt
ungültige UTF-8-Folgen. Die Bytefolge bleibt zusätzlich im Feld
`bytes` erhalten. Für große Dateien sind die speicherintensive
Trainingsphase und das Sortieren der Suffixe noch nicht optimiert.
