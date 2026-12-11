# Eine Million Verarbeitungsneuronen im Debian-Desktop

**Im Debian-Gast stieg die Zahl erreichter Ziele von 0 auf 6 von 8.
Der erste Tastendruck war achtmal D.** Das Netz bewegt sich wieder,
aber der erste Schritt unterscheidet in diesem Lauf keine Zielrichtungen.

[Durchgehender Film nach der Änderung, 8 min 23,5 s](verteilt.mp4) ·
[Vorher, 3 min 5,2 s](lokal.mp4) · [Prüfsummen](SHA256SUMS)

## Was zu sehen ist

Beide Aufnahmen zeigen die GTK-Aufgabe in einer vollständigen, offline
gestarteten Debian-13.8-VM mit Xfce. Das Netz sieht einen 64 × 64 Pixel
großen Ausschnitt mit Cursor und Ziel über 16 × 16 Sensoren. Die Zähler
unter dem Gastbild wurden nach der Aufnahme hinzugefügt. Sie zeigen
abgeschlossene 50-ms-Fenster der Simulation, den aktuellen Bestand an
Kernsynapsen und die Summen der Impulse seit Beginn der Erkundung.
Die Rechenpausen sind im Film enthalten.

In den ersten vier Episoden gibt der Versuchsleiter für Seed 42 die
Folgen AAA, DDD, AAA, DDD vor. **Ab 04:25** des neuen Films wählt das
Netz selbst A oder D. Bei jedem Ziel startet eine frische, eingefrorene
Kopie des trainierten Modells. Die Steuerung schaltet mit der Leertaste
weiter. Das Netz erhält Bilddaten und Rückmeldungen der ausgeführten
Tasten. Zielposition, Erfolg und Versuchszähler stehen ihm nicht zur
Verfügung. Jedes Ziel hat ein Budget von zwölf Entscheidungen.

| Ergebnis im Debian-Gast | [Lokal](lokal.csv) | [Verteilt](verteilt.csv) |
|---|---:|---:|
| Erreichte Ziele | 0/8 | 6/8 |
| Richtige erste Schritte | 0/8 | 4/8 |
| Beide ersten Schritte eines gegenläufigen Paares richtig | 0/4 | 0/4 |
| Testfenster | 96 | 41 |
| Im Test aktive Kernzellen | 320 | 576.040 |
| Kernimpulse im Test | 34.676 | 3.201.765 |
| Motorimpulse im Test | 0 | 260 |

Alle 5.035 Bilder der neuen Aufnahme bleiben bei 10 Bildern pro Sekunde
erhalten. Die sichtbaren Cursor- und Zielwechsel wurden mit den
protokollierten Aktionen und alle 57 Kamerabilder mit den erwarteten
Positionen abgeglichen. Der letzte Treffer ist ab 07:55,9 zu sehen.
Die Aufzeichnung lief bis zum manuellen Stoppsignal über die vorgesehene
Datei weiter. Die frühere Aufnahme enthält 1.852 Bilder.

## Warum der Motor verstummte

Der [alte Graph](lokal-netz.csv) erreichte anfangs 984.961 Kernzellen,
davon 333 direkt. Nach dem Training waren es 539 und kein durchgehender
Pfad zum Motor. Das Verzögern des Abbaus allein erhielt im separaten
[MiniWorld-Versuch](diagnose.json) die Wege, beide Motoren blieben stumm.
Der [neue Graph](verteilt-netz.csv) erreicht jede Kernzelle direkt und
beide Motoren in je zwei Synapsen. Die 256 Motorquellen teilen sich auf
A und D auf. Die Wegsuche berücksichtigt auch hemmende Kanten. Sie gibt
eine strukturelle Obergrenze an.

Die [Modellparameter](verteilt.txt) kombinieren verteilte Kontakte,
eine vom Radius abhängige Distanzdämpfung und eine Abbaufrist ab
beobachteter Aktivität. Der Vergleich isoliert die Einzelbeiträge
dieser Änderungen nicht. Der Kern umfasst 1.000.000 Zellen, dazu
kommen 256 Sensoren, zwei Motorzellen und zwei Aktionskopien.
[Lean prüft das Kontaktbudget und die Wegbedingungen](https://github.com/SirGator/NERVA_Math/blob/main/research/validation/CheckMillion.lean).

## Kontrollen

Mit der lokalen Projektion erreichte die Million in MiniWorld vor und
nach vier Episoden jeweils 0/16 Ziele. Der [Größenvergleich](vergleich.csv)
enthält fünf Netzgrößen mit je zwei Seeds und zwei Lernlängen.
Mit der verteilten Projektion erreichte [Seed 42](verteilt42.csv)
6/8 Ziele und [Seed 43](verteilt43.csv) 7/8. Die ersten Schritte waren
2/8 bzw. 7/8 Mal richtig. Bei gegensätzlichen Zielen waren 0/4 bzw.
3/4 Paare richtig. Die Bilder in MiniWorld und im Gast unterscheiden sich.

Der [separate Kontrolllauf mit einer Million Zellen](kontrolle-1m.csv)
bestätigte für beide Seeds alle 67 Tastenentscheidungen des Messadapters
im regulären Harness. Die eingefrorene Variante erreichte 11/16 Ziele,
die aktive 13/16. Beide erzielten 9/16 richtige erste Schritte und
3/8 vollständig richtige Richtungspaare. Die ersten Bildimpulse je
Aufgabe waren identisch. Für die Wiederholung im Harness in der
[Konfiguration](kern-1m-t4-s42.toml) den Seed auf 42 bzw. 43 und den Arm
auf `distributed` bzw. `distributed_frozen` setzen.

Der [Kontrollversuch mit 1.024 Zellen](vergleich-1024.csv) umfasst
144 Läufe mit Replay. Nach vier Episoden erreichten das verteilte Netz
und die entsprechende eingefrorene Kontrolle je 88/128 Ziele. Bei
16 Episoden waren es 78 bzw. 82. Häufigere Bewegung reicht für viele
Treffer aus. Die Messungen belegen weder gelerntes Navigieren noch
eine Intelligenzschwelle bei einer bestimmten Netzgröße.

## Wiederholen

Befehle aus dem Ordner `NERVA_Modell/research`. Die Ausgabeordner der
einzelnen Messungen müssen neu sein. Ein Lauf verwendet mehrere GiB RAM.

```bash
cargo build --offline --locked --release --example million_probe
NERVA_SEED=42 target/release/examples/million_probe mini /tmp/mini42 1000000 distributed
./run.sh run dokumentation/million-20261211/kern-1m-t4-s42.toml --output results/lokal42
```

Für den [Debian-Versuch](../gui-skalierungsversuch.md) die separate VM
mit `--navigation-task` und dem Standardbildschirm von 1280 × 800 starten.
Im Gast anmelden und die grafische Sitzung abwarten. `STATE` ist der
Ordner dieser VM mit beiden QMP-Sockets. FFmpeg, FFprobe, Pillow und
eine Python-Umgebung mit aktivierten Assertions werden benötigt.

```bash
OUT=/tmp/debian-1m
target/release/examples/million_probe "$STATE/qmp.sock" "$OUT" 1000000 distributed &
probe=$!
python3 gui-pilot/record-million.py "$STATE" "$OUT"
wait "$probe"
python3 gui-pilot/annotate-million.py "$OUT"
```

Für den alten Lauf `legacy` wählen. Die vollständigen Rohbilder und
ID-Listen liegen im jeweiligen lokalen Messordner. Die CSV-Dateien
enthalten die Zeitreihen und die gekürzten Topologietabellen ohne ID-Listen.
