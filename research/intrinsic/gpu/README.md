# H103 auf der RTX 3060 · Vier rekurrente Eingänge pro Kernzelle

Dieser isolierte Versuch liest die Zustände nach Takt 48 (Seed 71) und berechnet viermal, was die vier rekurrenten Kontakte jeder Zelle beim nächsten Integrationsschritt liefern würden. Alle Wiederholungen verwenden denselben Impulspuffer und dieselben Gewichte. Die Datei bleibt unverändert. Kein Gast läuft im Messprogramm.

## Umfang und Prüfmethode

- [resident.cu](resident.cu) prüft Kennung `NV103A01`, Dateilänge, Kopfanfang, Impulshistorie, Gewichtsgrenzen und die H103-Prüfsumme. Sie erkennt Übertragungsfehler und ist kein Herkunftsnachweis. Aus jedem 44-Byte-Satz gehen nur vier Gewichte und das Bit `last == 48` in die Berechnung ein.
- Die GPU hält alle Gewichte, Impulse und Ausgabepuffer über vier Durchgänge. Für die inverse affine Quelle berechnet sie mit 32-Bit-Zahlen den Index `(j + ((k*j) % 11)*n) / 11`. Hier ist `j = (i-2) mod n`, und `k` aus 1 bis 10 erfüllt `(k*n+1) mod 11 = 0`. Der Zähler ist durch elf teilbar, kleiner als `11*n` und kongruent zu `i-2` modulo `n`.
- [cpu.rs](cpu.rs) bindet die echte Rust-Quellenfunktion aus [affine.rs](../../examples/hundred/affine.rs) ein. Vor der Zeitmessung vergleicht es alle vier GPU-Indizes für jede Zelle, auch für stille Quellen. Die skalare Referenz bildet den rekurrenten Teil von [integrate_region](../../examples/hundred.rs) mit anfangs null Erregung und Hemmung nach.
- Beide Wege summieren die vier `f32`-Gewichte in Kontaktreihenfolge als `f64`, getrennt nach erregenden und hemmenden Quellen. Jede Quelle mit Index durch fünf teilbar hemmt. Im Maskenbyte markieren Bits 4 bis 7 alle Ankünfte und Bits 0 bis 3 die für Plastizität zulässigen erregenden Vorimpulse. Jeder Durchgang prüft alle Bits beider Summen und der Maske jeder Zelle. Auch bei Gewicht null zählt die Ankunft. Die Zahl der Ankünfte muss genau viermal der Zahl aktiver Quellen entsprechen.
- Drei synthetische Kontrollen prüfen Stille und volle Aktivität bei 5.120 sowie ein gemischtes Muster bei 10.240 Zellen. Die Gewichte enthalten dabei beide Grenzen 0 und 2.

Ausgelassen bleiben Seh- und Aktionssignale, LIF-Dynamik, Aktualisierung der Gewichte, neue Impulse, regionale Zähler und Motorentscheidungen. Die vier Durchgänge sind Wiederholungen einer Teilrechnung. Sie simulieren keine zeitliche Entwicklung.

## Messung am 12. Dezember 2026

Alle 24 Durchgänge bestanden. Zeiten in Millisekunden. Der Upload fällt einmal je Größe an. Die anderen Zeiten sind getrennte Mediane aus vier Durchgängen nach dem Aufwärmen eines Blocks.

| Zellen | Impulse | Erregende Ankünfte | Hemmende Ankünfte | Upload | GPU-Kernel | Rückkopie | Rust, ein Thread | Ganze Prüfrunde |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 100.000 | 14.590 | 44.492 | 13.868 | 0,264 | 0,085 | 0,247 | 1,582 | 5,348 |
| 1.000.000 | 144.857 | 446.780 | 132.648 | 1,806 | 0,253 | 2,241 | 14,132 | 23,961 |
| 100.000.000 | 15.549.796 | 48.175.272 | 14.023.912 | 218,276 | 25,338 | 213,225 | 1.573,557 | 2.631,451 |

CUDA-Ereignisse messen die Summe der einzelnen Rechenblöcke pro Durchgang. Die anderen Zeiten stammen von der monotonen Host-Uhr. Die ganze Prüfrunde enthält zusätzlich Synchronisation, Vergleiche, Zählung und Pausen. Aufbau, Laden der Datei, einmalige Übertragung der Eingaben und Indexprüfung liegen davor. Eine einzelne GPU-Kernelmessung der 100-Millionen-Rechnung dauerte höchstens 0,384 ms. Die GPU war mit anderen Programmen geteilt.

Die vollständige Rückkopie der Ergebnisse zur Kontrolle kostete bei 100 Millionen Zellen deutlich mehr Zeit als die GPU-Rechnung. Der nächste prüfbare Schritt ist, diese Werte für die Integration auf der GPU weiterzuverwenden. Der skalare Referenzwert ist kein Maß für die parallelisierte CPU-Simulation. Die Tabelle erlaubt keine Aussage zur Gesamtgeschwindigkeit von NERVA oder zu Lernerfolgen.

## Lokale Wiederholung

Vorausgesetzt sind Linux mit cgroup v2 und systemd-Benutzersitzung, Rust über rustup, CUDA unter `/opt/cuda`, ein passender Prozess-Treiberpfad und eine RTX 3060. Der Aufruf erfolgt im Projektstamm. `states` enthält die drei unveränderten Dateien `0-1.nvm`, `2-1.nvm` und `12-1.nvm`. Der Ausgabeordner muss neu sein.

```bash
base=Messungen/Beobachtung/20261212/Intrinsic
states="$base/H103/H100/states"
out="$base/setup-H103/gpu/erneute-messung"
LD_LIBRARY_PATH="$PWD/$base/setup-H100/cuda/libs/usr/lib:/opt/cuda/lib64" \
  bash NERVA_Modell/research/intrinsic/gpu/run.sh "$states" "$out"
```

[run.sh](run.sh) baut und misst in einer separaten Gruppe mit 3 GiB Höchstbelegung, ohne Swap, mit Nice 17, niedriger E/A-Priorität und 180 Sekunden Zeitgrenze. Es verlangt mindestens 11 GiB verfügbaren RAM. Vor jedem Prozess prüft es auf höchstens 75 Prozent GPU-Auslastung, unter 75 °C und mindestens 4 GiB freie Reserve zuzüglich 512 MiB Sicherheitsabstand über der Puffergröße. CUDA prüft die freie Reserve zusätzlich vor den Allokationen und jeder Wiederholung. Die Blöcke umfassen höchstens 1.048.576 Zellen mit jeweils einer Millisekunde Pause zwischen den Prüfungen.

Bei 100 Millionen Zellen belegten die Gerätepuffer einschließlich Indexprüfung 3.416.777.216 Byte ohne Kontext. Der Prozess meldete maximal 1.880.124 KiB RSS. Die Gruppe einschließlich Dateicache erreichte ihre 3-GiB-Grenze ohne Speicherabbruch. `run.log` enthält Quellprüfsummen, Vorprüfungen, Speicherereignisse und bei vollständigem Erfolg `PASS`. `results.csv` enthält pro bestandener Prüfrunde eine Zeile. Der einmalige Uploadwert wird zur Zuordnung in jeder Zeile wiederholt. Beide Dateien und alle Binärdateien bleiben lokal.
