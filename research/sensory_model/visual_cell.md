# Welche Zellzustände übertragen die Impulsfolge?

Im hippocampalen Profil übernehmen bei **177 von 220** bisher
verschiedenen Bildantworten die Kernzellen der Kontrolle die
exakte Impulsfolge des zuvor lernenden Netzes. Dafür kopieren
wir nur die kurzzeitigen Ströme und die Schwellenanpassung
zwischen den entsprechenden Zellen. Alle Gewichte sind auf
beiden Seiten gleich. Übertragen wir allein die Spannung im
Kern, gelingt der Wechsel bei **37** Bildern.
In der Gegenrichtung sind es **172** und **31**.

Im kortikalen Profil reicht die Spannung für alle 16 Unterschiede
im Kern. Der Unterschied zwischen den Profilen zeigt, warum wir
für die Frage nach dem Erhalt einer Erfahrung neben den Gewichten
auch den zeitlichen Verlauf beobachten müssen.

[Plan](VISUAL_CELL_PLAN.md) · [Methode im Modell](../../Modell/src/model/sensory/cell_transfer.rs) ·
[Versuch](../examples/visual_placement/cells.rs) · [Messdaten](results/visual-cell.jsonl.xz) ·
[Werte je Start](results/visual-cell-estimates.json.gz) · [Nachrechnung](audit_visual_cell.py)

![Exakte Übereinstimmung mit der Impulsfolge des Spenders für acht Eingriffe in beiden Richtungen](../sensory_organization/figures/visual-cell.svg)

## Was wir vergleichen

Wir verwenden [dieselben 24 Starts](visual_placement.md) und
dieselben 48 Prüfbilder pro Start. Eine Kopie hat mit veränderlichen
Gewichten geübt, die andere sah alle Bilder mit festen Gewichten.
Nach 100 ms Pause setzen wir sämtliche Gewichte des zuvor lernenden
Netzes auf die individuellen Anfangswerte zurück. Für den
Hauptvergleich setzen wir auch die [kurzzeitige Freisetzung](visual_release.md)
an den Kontakten auf beiden Seiten zurück. Die zweite Messung
belässt diese Zustände so, wie sie nach der Übung waren.

Beide Verläufe enden zum selben Zeitpunkt. NERVA kann bei
inaktiven Zellen die Berechnung bis zum nächsten Ereignis
aufschieben. Wir berechnen den Zustand am Ende der Pause für
alle 256 Kernzellen und 105 Motorzellen. Dieser zusätzliche
Schritt allein ändert bei **keinem** Bild die gemessenen
Kernimpulse, Motorimpulse oder Tasten. Die Prüfungen beginnen
einzeln auf Kopien. Die ursprünglichen Verläufe bleiben erhalten.

Beim Vergleich zählen Zelle und Zeitpunkt jedes Impulses.
Für einen Wechsel muss die gesamte zuvor unterschiedliche
Impulsfolge exakt mit der des Spenders übereinstimmen.
Wenn beide Seiten schon dasselbe tun, gibt es keinen Wechsel.
Bei jedem Eingriff bleiben die Gewichte, die Verdrahtung,
die Laufzeiten und die bisherigen Lernspuren des Empfängers
unverändert.

## Was die einzelnen Eingriffe bewirken

Die linke Zahl gibt jeweils die Übertragung **vom zuvor lernenden
Netz zur Kontrolle** an. Die rechte ist die Gegenrichtung.
Alle Werte beziehen sich auf das hippocampale Profil mit
zurückgesetzter Freisetzung.

| Übertragene Größen | Kern von 220 | Motorik von 143 | Tasten von 11 |
|---|---:|---:|---:|
| Nur Kernspannung | 37 / 31 | 27 / 29 | 5 / 4 |
| Verstärkender Strom | 0 / 0 | 0 / 0 | 0 / 0 |
| Abschwächender Strom | 52 / 61 | 36 / 44 | 4 / 2 |
| Schwellenanpassung | 98 / 109 | 53 / 66 | 6 / 5 |
| Kurzzeitige Ströme und Schwellenanpassung | 177 / 172 | 104 / 105 | 7 / 6 |
| Dazu Kernspannung | 220 / 220 | 141 / 141 | 11 / 11 |
| Nur Motorspannung | 0 / 0 | 1 / 1 | 0 / 0 |
| Sämtliche genannten Größen | 220 / 220 | 143 / 143 | 11 / 11 |

Auf 22 von 24 Starts ergeben die Ströme mit der Schwellenanpassung
in jeder Richtung mehr exakte Übertragungen im Kern als die
Spannung allein. Auf einem Start ist es umgekehrt. Bei einem
weiteren gibt es von Anfang an keine Unterschiede im Kern.
Die 177 Wechsel in der ersten Richtung lassen 31 Antworten
unverändert. Bei zwölf Bildern entsteht eine dritte Impulsfolge.
Dass ein Eingriff die Vorgeschichte zuverlässig nachbildet,
ist deshalb eine strengere Forderung als eine messbare Veränderung.

Mit sämtlichen genannten Größen stimmen alle 1.152 geprüften
Bildreaktionen pro Profil und Richtung mit dem Spender überein,
einschließlich der anfangs schon gleichen Antworten. Im kortikalen
Profil verändert der gemeinsame Eingriff an den kurzzeitigen
Strömen und der Schwellenanpassung keine Reaktion. Bei den
24 ursprünglich verschiedenen Motorimpulsfolgen dieses Profils
reichen in beiden Richtungen für elf Fälle die Kernspannungen,
für 13 Fälle die Motorspannungen allein. Die vorab festgelegten
Kriterien sind erfüllt.

## Der eine verbleibende Unterschied

Mit den **ursprünglichen** Freisetzungszuständen wechseln bei
vollständiger Übertragung im hippocampalen Kern 218 von 219
Impulsfolgen zur Kontrolle und 219 von 219 in Gegenrichtung.
Bei Start 31624 und dem g in der Ansicht `joint` feuert
Zelle 800 auf der Empfängerkopie bei 2.517.417 µs. Im
Spender feuert sie bei 2.515.545 µs. Der Unterschied von
1.872 µs bleibt in der Tastenauswahl unsichtbar.
Die vier gewählten Kanäle sind in beiden Fällen 58, 74,
75 und 77.

Die Übertragung ordnet die kurzzeitige Nachwirkung dieser
beiden Verläufe bestimmten Zuständen zu. Ob eine Regel dauerhaft
gespeichert ist und ob sie ohne Eingriff wieder zugänglich
wird, bleibt offen. Es sind dieselben Bilder
und Starts, an denen die Nachwirkung ursprünglich aufgefallen
ist. Die beiden Richtungen sind gepaarte Beobachtungen.

## Ein einzelnes Bild ausprobieren

Im Verzeichnis `research` baut und prüft der erste Aufruf den
Versuch. Der zweite zeigt zusätzlich die Übertragung für das g
in der Grundansicht. Die Schalter für Zeichen und Ansicht
wählen nur das Einzelbeispiel.

```sh
python3 -B -S -m sensory_model.build --offline --test --visual-placement
python3 -B -S -m sensory_model placement --seed 31620 --architecture hippocampal --transfer-cells --view base --letter g
```

Unter `profiles.hippocampal.cell_sample.fresh_frozen` bedeutet
`frozen` den Empfänger ohne Gewichtslernen. Bei `voltage.core`
bleibt in diesem Beispiel dessen Antwort erhalten (`recipient`).
Bei `intrinsic.core` wechselt sie zum Spender (`donor`).
`fresh_reset` zeigt die Gegenrichtung. `other` kennzeichnet eine
dritte Antwort. `shared` kennzeichnet eine schon vorher geteilte
Antwort, `new` das Abweichen von dieser gemeinsamen Antwort.
Unter `cell_transfer` stehen die Zählungen für alle Bilder.
`--transfer-cells` schließt `--reset-release` ein.

## Vollständige Prüfung

Die Nachrechnung kontrolliert 623.808 Zellzustände an den
entsprechenden Positionen, 84.672 Bildfenster, 10.614.798
Kernimpulse und 9.293.516 Motorimpulse. Alle schwarzen
Prüfbilder blieben still. Die Nachrechnung bezieht auch die
beiden früheren Archive ein. Alle 48 Wiederholungen stimmen
mit den gespeicherten Beobachtungen überein. Mit `--binary`
führt die Nachrechnung alle Läufe erneut aus.

```sh
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/visual-cell
python3 -B -m sensory_model.visual_cell "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_visual_cell "$p.jsonl.xz" "$p-estimates.json.gz" --binary target/release/examples/visual_placement
python3 -B -m sensory_organization.visual_cell_figure
```
