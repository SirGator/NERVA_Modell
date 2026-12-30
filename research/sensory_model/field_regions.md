# Sechs Cursororte in einer gemeinsamen Bewegungsvorhersage

Mit kleinen Gruppen und einem Ring von Nachbarn bleiben **alle
252 bewegten Bilder** erhalten. Beim gemeinsamen Beginn gelingt
kein einziges. Drehen wir die Lernreihenfolge um, ändern sich
beim gemeinsamen Beginn alle 3.004 gelernten Gewichte. Mit der
örtlichen Freigabe bleiben dieselben 3.004 Gewichte unverändert.

[Plan vor der Messung][plan] · [Versuch](field_regions.py) ·
[Archiv](results/field-regions.jsonl.xz) · [Einzelwerte](results/field-regions-estimates.json.gz) ·
[Unabhängige Prüfung](audit_field_regions.py)

![Vollständige Rekonstruktionen an jedem Ort und Unterschiede der Gewichte](../sensory_organization/figures/field-regions.svg)

## Was das Netz sieht

Ein h mit bewegtem Cursor erscheint nacheinander an den sechs
Orten von base, zoom, move, zoom2, joint und bold. Danach ruhen
die Gewichte. Zu jeder Aufnahme kommen neun Zeichen mit vier
diagonalen Verschiebungen um einen Pixel pro Achse. Die Ansicht
font liegt am Ort von base. Die Gegenprobe durchläuft die
sechs Übungen rückwärts. Die 252 ruhenden Kontrollen gelingen
bei jeder Schaltung in beiden Reihenfolgen.

Ein Erfolg verlangt die exakten Bildpunkte mit Vorzeichen
nach dem Abzug der Bewegung sowie die richtige lokale
Elektrodenbelegung. Der Bezug ist die entsprechend verschobene
Aufnahme ohne Bewegung. Die Elektroden allein können Fehler
verdecken. Bei großen Gruppen ohne Ring stimmen sie in 98
Bildern, doch nur 90 erfüllen beide Bedingungen.

| Beginn der Vorhersage | Vollständig von 252 | Fehlende Pixel | Zusätzliche Pixel | Gelernte Gewichte | Davon bei Umkehr verändert |
|---|---:|---:|---:|---:|---:|
| Gemeinsam | 0 | 0 | 635.184 | 3.004 | 3.004 |
| Lokaler Eingang getrennt | 0 | 13.712 | 115.468 | 0 | 0 |
| 4 × 4 ohne Ring | 0 | 13.712 | 115.468 | 2.806 | 0 |
| **4 × 4 mit Ring** | **252** | **0** | **0** | **3.004** | **0** |
| 8 × 8 ohne Ring | 90 | 7.814 | 68.394 | 2.989 | 0 |
| 8 × 8 mit Ring | 90 | 0 | 11.799 | 3.004 | 270 |

Die Zahlen gelten jeweils für eine Reihenfolge. Die
Einzelergebnisse stimmen zwischen beiden überein. Alle drei
vorab gesetzten Grenzen für die kleine Gruppe mit Ring
sind erreicht, einschließlich 36 von 36 in jeder Ansicht.
Unveränderte Gewichte bei umgekehrter Reihenfolge allein
garantieren keinen korrekten Abruf.

## Wo die Lernvorgänge auseinandergehen

Die [regionale Verschaltung](../examples/sensory_organization/foreground/regions.rs)
verwendet je Gruppe zwei zusätzliche NERVA-Zellen. Mindestens
acht aktive Rezeptoren im Bereich von bis zu 12 × 12 Pixeln
reichen für das lokale Signal. Der gemeinsame Beginn braucht
beide Vorzeichen. Beide Signale erreichen die zweite Zelle nach
31 µs mit je 0,65 bei Schwelle 1. Bei der gemeinsamen Kontrolle
hat der gemeinsame Eingang allein das Gewicht 1,3. In der
unterbrochenen Kontrolle bleibt er allein bei 0,65. Die
lernenden Kontakte empfangen die Weiterleitung nach 101 µs.

Die ersten drei vergleichbaren Schaltungen mit 4 × 4 und Ring
haben für jede Verschiebung dieselbe Zahl von Zellen und
Kontakten. Die Anzahl variiert mit der Menge benötigter
Bildpunkte. Ohne Ring und bei anderer Gruppengröße ändert
sich auch die Zahl der lokalen Kontakte.

| Übung in Vorwärtsrichtung | base | zoom | move | zoom2 | joint | bold |
|---|---:|---:|---:|---:|---:|---:|
| Geänderte Gewichte bei örtlicher Freigabe | 380 | 552 | 380 | 784 | 528 | 380 |
| Geänderte Gewichte bei gemeinsamem Beginn | 380 | 932 | 1.312 | 2.096 | 2.624 | 3.004 |

Die örtlichen Änderungen summieren sich auf genau die Zahl
der am Ende gelernten Kontakte. Beim gemeinsamen Beginn
wirken spätere Übungen auch auf die alten Kontakte ein. Die
zusätzlichen Bildpunkte zeigen, wie stark die Vorhersage
bei der Abfrage über die aktuelle Bewegung hinausreicht.

Die sechs Orte sind vorgeübt. Die Verschiebungen verwenden
dieselben Vorlagen mehrfach. Die Messung belegt weder neue
unbekannte Orte noch die korrekte Wahl einer Handlung. Im
[gespeicherten Modell](question_model.md#die-vorhersage-auf-aktive-bereiche-begrenzen)
lässt sich die Wirkung auf die beiden Regeln mit
`memory --regional --motion 111` prüfen.

## Nachrechnung

Die zweite Auswertung rekonstruiert aus den ursprünglichen
RGB-Änderungen 6.432 Bilder mit 25.008.920 Impulsen,
179.616 Gewichtsänderungen und 369.024 Endgewichten. Sie
prüft die Reihenfolgen und jeden Einzelfall separat.

~~~sh
cd research
export OPENBLAS_NUM_THREADS=1
p=sensory_model/results/field-regions
python3 -B -m sensory_model.field_regions "$p.jsonl.xz" --estimates "$p-estimates.json.gz"
python3 -B -m sensory_model.audit_field_regions "$p.jsonl.xz" "$p-estimates.json.gz"
python3 -B -m sensory_organization.field_regions_figure
~~~

[plan]: https://github.com/SirGator/NERVA_Modell/blob/2281112d741d1911bebf91239287fa8aa8f6053c/research/sensory_model/REGIONS_PLAN.md
