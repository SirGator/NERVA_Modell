# LR-0090-I · Neue Darstellungen des Debian-Leseraums

Zwei isolierte Gäste haben alle [vorab festgelegten](PLAN.md)
Tastenfolgen des [ursprünglichen Leseraums](../affordance_lab/README.md)
mit veränderter Darstellung physisch wiederholt. Beide Messreihen
bestanden die technische und die sensorische Prüfung. Jeder
Ausgangszustand blieb innerhalb der jeweiligen Darstellung am
Rezeptor unterscheidbar. Bei allen 42 Paarvergleichen mit dem
Original änderte sich die Menge aktiver Adressen.

| [Messung](results/summary.csv) | Farben und Schrift | Verschobener Inhalt |
| --- | ---: | ---: |
| Gültige gepaarte Tastendrücke | 748/748 | 748/748 |
| Unterschiedliche Bildschirmbilder | 21 | 21 |
| Verschiedene tonische Impulsfolgen | 21 | 21 |
| Verschiedene aktive Adressmengen | 21 | 21 |
| Sichtbare Einzeleffekte mit kalibrierter Differenz | 49/49 | 49/49 |
| Unveränderte Einzelbilder mit falschem Impuls | 0/35 | 0/35 |
| Median der Jaccard-Ähnlichkeit zum ursprünglichen Adresssatz | 0,955 | 0,688 |

Die Jaccard-Ähnlichkeit ist der Quotient aus Schnitt- und
Vereinigungsgröße der aktiven Rezeptoradressen. Der Median bezieht
sich auf die 21 jeweils entsprechenden Ansichten. Die Werte reichten
bei `palette` von 0,675 bis 0,988 und bei `shift` von 0,566 bis
0,772. Auch die ursprüngliche Differenzschwelle erfasste bei beiden
Darstellungen alle 49 sichtbaren Einzelwirkungen. Bei diesem Material
ergibt sich daraus kein Vorteil der zuvor abgesenkten Schwelle.

## Was die Messung isoliert

Bei `palette` änderten sich die Farben des Leseraums und die
Schriftfamilie gemeinsam. Die Schriftgrößen blieben gleich. Eine
getrennte Bewertung von Farb- und Schrifteinfluss ist damit offen.
Bei `shift` zeichnete GTK den gesamten Inhalt um 32 Pixel weiter
rechts und 20 Pixel tiefer. Der Fokusrahmen bleibt ortsfest.
Die Anwendungslogik, alle sechs lokalen Textdateien, die vier
physischen Tasten und beide unveränderten Sensorprogramme sind in
beiden Varianten dieselben wie im Ausgangsversuch.

Die [Prüfung der Verschiebung](results/shift.csv) fand über 21
vollständige RGB-Bilder **32 374 von 64 512 000 Kanalbytes**, die
von einer idealen Verschiebung des Bildinneren abwichen. Sämtliche
Abweichungen lagen zwischen x = 638 und 685 sowie y = 400 und 442
bei Ursprung links oben. Die nachträgliche räumliche Eingrenzung
passt zum stehen gebliebenen Systemzeiger und seiner rechnerisch
mitverschobenen Position. Damit wurde der Anwendungsinhalt relativ
zum Zeiger verschoben. Eine exakt starre Verschiebung aller inneren
Bildbytes ist widerlegt. Die Analyse lässt die abweichenden Bytes
und den gesamten Zeiger in der Sensoreingabe.

Die beiden Hintergrundbedingungen sind neue Aufnahmen derselben
Anwendung und derselben Inhalte. Jede der beiden Messreihen stammt
aus einem einzigen frisch gestarteten Gast. Die je 748 Eingriffe
enthalten 64 Schritte der Referenzfolge, 84 einzeln geprüfte
Übergänge und 600 vorbereitende oder rückführende Tasten.
Hier wurde kein neuronaler Kandidat ausgewertet. Ob ein auf den
ursprünglichen Bildern entstandener Zustand bei neuen Bildern
weiterhin nützliche Entscheidungen ermöglicht, ist eine gesonderte
Transferfrage.

## Messdaten und Adapter

Die [Zustandstabelle](results/states.csv) verknüpft die bisherige
Beobachter-ID `state` und die ursprüngliche SHA-256-Prüfsumme
`original` mit der neuen Prüfsumme `screen`. Die
[Übergangstabelle](results/transitions.csv) enthält pro Variante
alle 84 gekreuzten Fälle mit der Taste und beiden ursprünglichen
und neuen SHA-256-Bildpaaren. Die Reihenfolge und jede Quittung
werden gegenüber der jeweils gleichen physischen Referenzzeile
geprüft. Das [Archiv](results/observations.json.gz) speichert die
ursprünglichen Impulslisten beider Messungen, Hardwarequittungen
und Prüfwerte. Die vollständigen RGB-Daten bleiben lokal.

Für die Rekonstruktion einer Messfolge liefert der Adapter die
gleiche Datenform wie der [Referenzversuch](../affordance_policy/study.py).

```python
from action_effect.affordance_transfer.capture import load_fixture

start, tonic, transitions = load_fixture("shift")
pulses_before = tonic[start]
after, pulses_after = transitions[start, "ret"]
```

Der Ablauf verwendet Bildprüfsummen ausschließlich für die externe
Zuordnung zur gespeicherten Umgebung. Eine spätere neuronale Prüfung
kann die Impulspaare aus Zeit in µs und Rezeptoradresse sowie den
bestätigten Motoranschluss erhalten. Zustandsnummern, Prüfsummen,
Tastenrouten und Bewertungen gehören zur externen Analyse.

## Reproduktion

Vier Kontrolltests, die erneute Auswertung und der vollständige
Replay der Journale und Sensorimpulse aus privaten RGB-Aufnahmen
bestanden. Die öffentliche Prüfung benötigt ab
`NERVA_Modell/research` nur die gespeicherten Messdaten.

```bash
exp=action_effect/affordance_transfer
bash "$exp/verify.sh"
```

Mit beiden privaten Laborverzeichnissen wiederholt der folgende
Test zusätzlich die vollständige Pixelprüfung der Verschiebung und
den nativen Sensorpfad. Hierfür sind die beiden zuvor verwendeten
[Rust-Programme](../affordance_lab/README.md) erforderlich.

```bash
root=../../Messungen/LR-0090-I-affordance-transfer
original=../../Messungen/LR-0090-I-affordance-lab
bash "$exp/verify.sh" "$root" "$original"
```

Für eine neue physische Wiederholung im eingerichteten Debian-Labor
werden zwei frische Gäste, ein separates privates Zielverzeichnis
und eine Arbeitskopie ohne den bisherigen Ergebnisordner dieser
Teilstudie benötigt. Die Messung verlangt die ursprünglichen
Prüfsummen für Programme und ISO.

```bash
mod=action_effect.affordance_transfer
root=../../Messungen/LR-0090-I-transfer-repeat
python3 -B -m "$mod.capture" --private "$root"
python3 -B -m "$mod.analysis" write --private "$root" --reference "$original"
bash "$exp/verify.sh" "$root" "$original"
```
