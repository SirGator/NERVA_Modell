# Debian · Physisch gepaarte Tastaturwirkungen

Alle **6 von 6** Tripeln erfüllten das Kriterium. 18 frisch gestartete
isolierte Debian-Gäste lieferten in jedem Tripel vor der Aktion
bytegleiche 1280×800-RGB-Bilder. Warten ließ jedes Bild exakt gleich.
Beide Tasten erzeugten reproduzierbar verschiedene sichtbare Folgen.
[Vorabplan](PLAN.md) · [Prüfsummen und Ereignisse](observations.json)

| Zeigerposition | A gegen Warten | B gegen Warten | A gegen B |
| --- | ---: | ---: | ---: |
| Zentral | 768 | 833 | 646 |
| Versetzt | 872 | 987 | 727 |

Die Tabelle zählt pro Aufnahme die Pixel mit mindestens einem
abweichenden RGB-Kanal. Die Zählungen waren je Zeigerposition für
Farbe, Form und Muster gleich. Die drei Kontexte veränderten das
Ausgangsbild. Die repräsentierbare Information im Gewebe muss mit
den vollständigen Bildfolgen und den nativen Antwortmustern geprüft
werden. Die angezeigten Differenzen sind Messgrößen des Experiments.

Die HID-Eingaben wurden im Versuch vorgegeben. Die Aufnahme bietet
damit gepaarte physische Gegenproben zu den zuvor frei entstandenen
Baby-1-Folgen, in denen beide Tasten vom gleichen vollständigen
Bild aus fehlten. Die Gäste wurden mit identischer Installation je
Versuchsfall frisch aufgebaut. Der Bildabgleich prüft den sichtbaren
Ausgangszustand. Die Rohaufnahmen bleiben lokal.
[Freie Baby-1-Folgen und Abrufproben](../TRANSFER.md)

Aus `NERVA_Modell/research` ausführen.

```bash
python3 -B -m baby1_copy.paired_debian.capture ../../Messungen/neu-gepaarte-wirkungen
python3 -B -m baby1_copy.paired_debian.capture ../../Messungen/neu-gepaarte-wirkungen --publish /tmp/gepaarte-wirkungen.json
```
