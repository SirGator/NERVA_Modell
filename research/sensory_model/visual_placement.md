# Wie sich die Gewichte im regulären Sehmodell auswirken

Wenn wir nach dem Lernen die Gewichte am Seheingang verschieben,
ändert das kortikale Modell bei **415 von 1.152 Bildern** seine
Tastenauswahl. Im Inneren des Netzes sind es **263**. Beim
hippocampalen Profil sind es **526** und **177**. Der Vorsprung
der Eingänge ist schon bei ausgeschaltetem Lernen ähnlich groß.
Wer daraus allein auf den Speicherort des Gelernten schließt,
übersieht die Empfindlichkeit der ursprünglichen Schaltung.

Hier verwenden beide Profile die Paarregel. Der
[Vergleich der automatischen und der expliziten Lernregeln](visual_rules.md)
prüft zusätzlich die Neuromodulation und eine Pause bei weiter aktivem Lernen.

[Versuchsplan](VISUAL_PLACEMENT_PLAN.md) · [Modell](../../Modell/src/model/sensory/placement.rs) ·
[Ablauf](../examples/visual_placement.rs) · [Messdaten](results/visual-placement.jsonl.xz) ·
[Zahlen je Start](results/visual-placement-estimates.json.gz) · [Nachrechnung](audit_visual_placement.py)

![Veränderte Tasten nach Verschieben der Gewichte und veränderte Kernimpulse nach unterschiedlich langer Pause](../sensory_organization/figures/visual-placement.svg)

## Einen Start ausprobieren

Im Verzeichnis `research` baut dieser Aufruf den Versuch mit
dem [regulären Modell](../../Modell/README.md). Es läuft lokal
ohne Gast, Desktop oder Tastatureingaben. Die Anwendung und
ihre Voreinstellungen bleiben unverändert.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model placement --seed 31620
python3 -B -S -m sensory_model placement --seed 31620 --architecture hippocampal --view bold --letter i
```

Der zweite Lauf zeigt in `profiles.hippocampal.sample.learned.reference`
für das fette i 111 Kernimpulse und 69 Motorimpulse. Die ausgewählten
Kanäle sind 58, 70, 72, 77 und 26. `--view` und `--letter` bestimmen
das Einzelbeispiel. Die Zählung unter `counts` umfasst weiterhin
alle 48 Bilder. Zum Vergleich mit einer eigenen Programmdatei
gibt es `placement --vm-binary PFAD`.

## Woher kommt der Unterschied?

Beide Architekturprofile sehen je Start dieselben 48 Übungsbilder
aus den [Debian-Aufnahmen](../sensory_field/README.md), einmal mit
und einmal ohne Gewichtslernen. Danach prüfen wir acht Zeichen
in sechs Ansichten. Jedes Bild beginnt auf einer eigenen Kopie
des jeweiligen Zustands. Weder Zeichenname noch Zielbewegung
gehen in das Netz ein. Es gibt hier keine richtige Taste und
damit auch keine Trefferquote.

Wie in der [Sensory-Zeitregion](timing_weights.md) behalten wir
beim Verschieben an jeder Zielzelle alle Gewichte derselben
Quellpolarität bei. Nur die Zuordnung zu den einzelnen Quellen
ändert sich. Das Netz hat 3.072 Seheingänge zum Kern, 1.024
innere und 840 motorische Kontakte. Wir messen damit die Wirkung
des Eingriffs an einer ganzen Gruppe. Eine Aussage pro Kontakt
erlaubt dieser Vergleich nicht.

| Veränderung nach 100 ms Pause | Kortikal, andere Tasten | Hippocampal, andere Tasten |
|---|---:|---:|
| Ohne Lernen, Eingänge verschoben | 399 | 536 |
| Ohne Lernen, innen verschoben | 257 | 182 |
| Nach Lernen, Eingänge verschoben | 415 | 526 |
| Nach Lernen, innen verschoben | 263 | 177 |
| Nach Lernen, Eingänge je Ziel und Polarität gemittelt | 324 | 420 |
| Nach Lernen, innen je Ziel und Polarität gemittelt | 191 | 118 |
| Nur Eingangsgewichte auf Anfangswerte gesetzt | 31 | 21 |
| Nur innere Gewichte auf Anfangswerte gesetzt | 61 | 11 |
| Nur Motorgewichte auf Anfangswerte gesetzt | 4 | 2 |
| Alle Gewichte auf Anfangswerte gesetzt | 58 | 28 |

Vergleich ist jeweils das gleiche Netz ohne Eingriff. Mit Lernen
verändert das Verschieben am Eingang auf 22 von 24 kortikalen
Starts und allen 24 hippocampalen Starts häufiger die Tasten.
Ohne Lernen sind es 21 und 24. Beim gezielten Rücksetzen
**nur der gelernten Änderungen** kehrt sich die Rangfolge im
kortikalen Modell um. Im hippocampalen bleibt sie erhalten.
Die Eingriffe wirken gemeinsam anders als die Summe ihrer
Einzelwirkungen.

## Was bleibt bei gleichen Gewichten?

Jetzt vergleichen wir mit der **gleich lange gezeigten Bildfolge
ohne Lernen**. Nach dem Lernen setzen wir einmal alle Gewichte
auf ihre individuellen Anfangswerte zurück. Andere Zustände wie
Membranspannungen und die kurzfristige Verfügbarkeit an den
Kontakten bleiben erhalten. Die Pause umfasst die beiden letzten
schwarzen Übungsbilder und anschließend bis zu 98 weitere schwarze
Bilder. In diesen zusätzlichen Fenstern gab es keine Kern- oder
Motorimpulse.

| Zustand und Pause | Kortikal, Kern / Motor / Tasten | Hippocampal, Kern / Motor / Tasten |
|---|---:|---:|
| Gewichte zurückgesetzt, 100 ms | 16 / 24 / 0 | 219 / 143 / 11 |
| Gewichte zurückgesetzt, 1 s | 0 / 0 / 0 | 1 / 0 / 0 |
| Gewichte zurückgesetzt, 5 s | 0 / 0 / 0 | 0 / 0 / 0 |
| Gewichte behalten, 100 ms | 886 / 890 / 58 | 676 / 573 / 38 |
| Gewichte behalten, 1 s | 879 / 870 / 61 | 655 / 535 / 35 |
| Gewichte behalten, 5 s | 879 / 870 / 61 | 658 / 531 / 34 |

Jede Zahl zählt Bilder mit einer Abweichung unter 1.152 Prüfungen
je Profil. In Kern und Motorik zählen Zelle **und Zeitpunkt** jedes
Impulses. Bei den Tasten zählt die Menge einschließlich Umschalt-
und Steuertasten. Im hippocampalen Profil geht der Restunterschied
im Kern von 100 ms auf eine Sekunde auf 23 von 24 Starts zurück.
Mit erhaltenen Gewichten unterscheiden sich die Motorimpulse nach
fünf Sekunden auf allen 24 Starts in beiden Profilen. Selbst wenn
wir die Zeitpunkte weglassen, weicht die Impulszahl mindestens
einer Motorzelle noch bei 534 beziehungsweise 259 Bildern ab.

Von 288 Bildern mit ungeübtem Zeichen **und** neuer Ansicht
zeigen bei erhaltenen Gewichten nach fünf Sekunden 230 und 136
andere Motorimpulsfolgen. Die Tasten ändern sich bei 15 und
vier Bildern. Das zeigt, wie viel eine Auswertung allein nach
Tasten übersehen würde. Ob das Netz eine gelernte Regel überträgt,
prüfen wir mit [Aufgaben mit bekannter Lösung](question_paths.md).
Aus gleichen Antworten auf die hier geprüften Bilder lässt sich
keine vollständige Löschung einer Erfahrung ableiten.

Im [Folgeversuch zur kurzfristigen Freisetzung](visual_release.md)
setzen wir auf beiden Seiten gezielt den dynamischen Zustand
der inneren Kontakte zurück. Nach 100 ms bleiben bei
200 der 219 Bilder Unterschiede im Kern messbar.

## Kontrolle und Nachrechnung

Die 24 Starts 31620 bis 31643 sind die Vergleichseinheiten. Beide
Profile verwenden ausdrücklich `PairStdp`. Die [automatische Wahl](../../Modell/src/model.rs)
hängt von Architektur und Neuromodulation ab. Eine unterschiedliche
Lernregel wäre ein weiterer Unterschied zwischen den Profilen.
Neuromodulation, Entwicklung, Homöostase und Handlungsrückmeldung
sind in diesem Versuch ausgeschaltet. Alle sieben im Plan
festgelegten Vergleiche erreichen ihre Grenzen.

Die Nachrechnung rekonstruiert aus den ursprünglichen Bildern
die Sensoraktivität, alle Gewichtszuordnungen und aus den
Motorimpulsen die Tastenauswahl. Sie prüft 3.316.992 Gewichtswerte,
5.961.631 Kernimpulse und 5.208.691 Motorimpulse in 47.040
Fenstern einschließlich der stillen Kontrollen. Alle 48 neu
ausgeführten Profilläufe stimmen mit dem Archiv überein.

```sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-placement
python3 -B -m sensory_model.visual_placement "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_placement "$p.jsonl.xz" "$p-estimates.json.gz" --binary target/release/examples/visual_placement
python3 -B -m sensory_organization.visual_placement_figure
```

Ohne `--binary` genügt für die Nachrechnung das Archiv. Die
Abbildung erfordert zusätzlich Matplotlib.
