# H133 · Ändert sich die interne Wahl, wenn das S verschwindet?

**Der Austausch von S gegen W änderte keine der 16 internen
Tastenwahlen.** In Übung 37 wählten alle vier Verläufe S, auch
wenn W zu sehen war. Bei leerer zweiter Zelle blieben drei
dieser vier S-Wahlen erhalten.

[H132](H132-results.md) hatte beim Festhalten des vorigen Bildes
in allen vier Verläufen andere Wahlen gefunden. Dabei blieb auch
der Cursor stehen. Im [hier geplanten Vergleich](H133.md) bewegt
sich der Cursor jedes Mal von der zweiten in die dritte Zelle.
Der Eingriff beschränkt sich auf die zweite Zelle des abgedunkelten
Sensorbildes. Die ersten beiden Zeichen sind im Original `ls`,
in den Vergleichen `lw` oder ein `l` mit nachfolgender leerer Zelle.

## Interne Wahl während der Vorführung

Jede Tabellenzelle zeigt die Wahl bei **S / W / leer**. Ein Strich
steht für Stille. Die Motorausgabe war in allen untersuchten Fenstern
gesperrt. Kein Vorschlag erreichte den Gast. Die Vorführung im
Original setzte nach der Entscheidung mit einem externen Enter fort.
Die beiden abgewandelten Bilder hat nur der Offline-Nachlauf gesehen.

| Übung | Poisson | Poisson ¼ | Restphase | Restphase ¼ |
|---|---|---|---|---|
| 33 | N / N / N | N / N / N | J / J / J | B / B / B |
| 36 | Q / Q / Q | Q / Q / V | Q / Q / Q | S / S / S |
| **37** | S / S / S | S / S / – | S / S / S | S / S / S |
| 40 | C / C / C | C / C / C | R / R / R | C / C / C |

Alle Wahländerungen bei leerer Zelle entfielen auf Poisson mit
geviertelter Verstärkung. In Übung 36 wechselte Q zu V. In Übung 37
blieb die Wahl wegen eines Gleichstands an der Spitze aus. Die
Motorzellen feuerten dort insgesamt 37-mal. Die S-Zelle erhielt wie
im Original 509 Ankünfte und feuerte dreimal. Bei positivem Maximum
enthält sich der [Decoder](../examples/hundred/terminal.rs#L66)
nur bei einem Gleichstand in allen drei Kriterien. Diese sind die
Impulszahl, der erste Impulstakt und die Anzahl der Ankünfte.

## Was sieht das Netz?

Alle 16 Vorkommen haben dieselbe Folge aus drei Sensorbildern.
Das Bild vor L ist stets bytegleich, ebenso das nach L und das nach S.
Der Wechsel von S zu W ändert 79 Pixel, das Entfernen des S
ändert 50. Bei voller Verstärkung erreichen die zwei Kanäle für
hellere und die zwei für dunklere Flächen in allen drei Bildern
die Obergrenze von 120 Hz. Die Helligkeitskanäle unterscheiden
sich nur wenig. Die Summe der absoluten Ratenänderungen gegenüber S
beträgt bei W 0,0212 Hz und bei der leeren Zelle 0,0790 Hz.

Bei einem Viertel der Verstärkung unterscheidet zusätzlich ein
Kanal für dunklere Flächen die drei Bilder. Für Rasterfeld 1427
(nullbasiert) erhält er bei S 95,60 Hz, bei W 88,03 Hz und bei der
leeren Zelle 114,38 Hz. Dort war vorher der helle Cursor. Je weniger
die neue Schriftzelle leuchtet, desto stärker wird die Abdunklung.

## Wie weit reicht die Wirkung?

Die Tabelle zählt für jeden Eingriff die Fenster mit mindestens
einer Abweichung vom Original. Für die Kernaktivität vergleichen wir
die Impulszahl je Region und Takt. Bei Ankünften und Impulsen der
Motorzellen zählt jede Taste je Takt getrennt.

| Zweite Zelle | Verstärkung | Fenster | Rezeptoren | Kern | Motorankünfte | Motorimpulse | Wahl |
|---|---|---:|---:|---:|---:|---:|---:|
| W | voll | 8 | 1 | 1 | 1 | 0 | 0 |
| W | Viertel | 8 | 8 | 8 | 8 | 7 | 0 |
| Leer | voll | 8 | 1 | 1 | 1 | 0 | 0 |
| Leer | Viertel | 8 | 8 | 8 | 8 | 5 | 2 |

Bei voller Verstärkung betrafen beide Abweichungen die
Helligkeitsimpulse im Verlauf mit Restphase in Übung 37. Bei
geviertelter Verstärkung zeigten sich alle Unterschiede der
Rezeptorimpulse auf der Ebene für dunkler werdende Flächen.

In Übung 37 erreichte der Unterschied zwischen S und W bei Poisson ¼
im siebten Takt sowohl die Rezeptoren als auch den Kern und die
Motorzellen. Bei Restphase ¼ unterschieden sich die Rezeptorimpulse
und die Motorankünfte ab Takt fünf, die Motorimpulse ab Takt sieben.
Bei beiden Verläufen sank die Summe der Motorimpulse um zwei, bei
Poisson ¼ von 37 auf 35 und bei Restphase ¼ von 41 auf 39. In beiden
Fällen blieb S vorn.

## Reichweite des Befunds

Die vier Verläufe aus [H131](H131.md) teilen sich den Ausgangszustand
mit einer Million Kernzellen. Übung 37 wurde wegen des gemeinsamen
Treffers in H132 ausgewählt. Die übrigen drei Übungen wiederholen
dieselbe Ansicht. Jeder Eingriff endet nach 32 Takten von je 10 ms.
Die Ergebnisse reichen weder für eine
Aussage über spätere Reaktionen noch für einen Nachweis, dass NERVA
den Buchstaben erkannt oder zu tippen gelernt hat.

## Prüfung und Reproduktion

Der [Prüfer](phase_letter.py) kontrolliert die protokollierten
Laboranschläge, den Übergang zum Folgebild, die Abdunklung und die
Position des Cursors. Die Zelle umfasst x = 391 bis 400 und
y = 264 bis 282 einschließlich. Die W-Pixel stammen aus der
Vorführung von `pwd` nach dem zweiten Anschlag. Wir verwenden dafür
die Übungen 34, 35, 38 bzw. 39 desselben Verlaufs.
Die Leerfläche stammt aus dem Bild vor L der jeweiligen Übung.

Alle 512 Originalfenster stimmen bis auf die Laufzeitmessungen mit
den Protokollen überein. Alle acht Endzustände stimmen bytegenau
mit ihren jeweiligen Originalen überein.
Die zwei Gegenproben und der Originalpfad beginnen jeweils mit
derselben vollständigen Zwischensicherung. Während des betrachteten
Fensters gab es keine Handlungskopie. Die Sensorimpulse werden pro
Kanal und Takt nach der Sperrzeit der Eingangszellen verglichen.
Über interne Zustände, die in den Gegenproben nicht protokolliert
wurden, treffen wir keine Aussage.

Aus `NERVA_Modell/research` mit dem abgeschlossenen H131-Archiv in
DATA und einem privaten Zielordner SETUP außerhalb des Archivs.
Die CPU-Liste gegebenenfalls an die verfügbaren Kerne anpassen.

```bash
umask 077
python3 -B -m unittest intrinsic.test_phase_letter
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p LimitAS=4G -p Nice=15 \
  -p CPUQuota=285% --setenv=OPENBLAS_NUM_THREADS=1 \
  taskset -c 0-2 python3 -B -m intrinsic.phase_letter "$DATA" "$SETUP/letter.json"
```
