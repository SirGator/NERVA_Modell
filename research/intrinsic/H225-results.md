# H225 · Bildspuren nach einer Taste verändern die Vorhersage beim Aufgabenwechsel

[Plan](H225.md) · [Nachrechnung](sensory_trace.py) · [Tests](test_sensory_trace.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/3ee989ee709c4b6ad9698ab46133948b75303ed3/research/validation/CheckSensoryTrace.lean)

**Als wir in der Nachrechnung hinzugekommene Muster entfernten
und verschwundene ergänzten, verstummte die Ruhezelle trotz
sichtbarer alter Ausgabe in allen acht Fällen. Viermal passte
die erste Tastenvorhersage.** Einer dieser
Treffer entstand, weil die Auslese vier Muster des neuen Texts
verlor. Die Rechnung endet vor der Motorik.

## Wie die Spur entsteht

Wir verwendeten die 16 aufgezeichneten Aufgabenwechsel aus
[H223](H223-results.md). [H224](H224-results.md) hatte gezeigt,
dass beim Leeren des Terminals sowohl Muster verschwinden als
auch andere wieder sichtbar werden. Für jedes ortsunabhängige
8 × 8-Muster merkten wir uns deshalb, ob es bei Ankunft einer
eigenen Tastenkopie hinzugekommen oder verschwunden war. Ein
erneuter Wechsel desselben Musters löschte seine Markierung.

Zwei unmittelbar aufeinanderfolgende Übergänge ohne Kopie
bestätigten die Spur, wenn die vorhergesagte sensorische Ruhe
jeweils eintrat. Vor dem Aufgabenwechsel waren nach `ls`
3 847 und nach `pwd` 1 726 Markierungen bestätigt. Erst eine
unerwartete optische Änderung ohne Tastenkopie löste die
Auslese aus. Dabei durften nur Muster umschalten, deren eigene
Aktivität bei diesem Wechsel gleich blieb.

## Was die beiden Richtungen leisten

Die Tabelle zeigt das erste Bild des zweiten Auftrags bei
weiterhin sichtbarer Ausgabe. Als Vergleich diente das echte
Bild nach externem Zurücksetzen bei gleichem Aufgabentext.
Ein Treffer verlangt, dass von 29 Vorhersagezellen allein die
für den benötigten ersten Buchstaben feuert. Die Ruhezelle
wird getrennt gezählt.

| Auslese | Gleiche Mustermenge wie nach Reset | Ruhezelle aktiv | Treffer |
|---|---:|---:|---:|
| Unverändert | 0/8 | 8/8 | 0/8 |
| Hinzugekommene Muster entfernen | 0/8 | 8/8 | 4/8 |
| Verschwundene Muster ergänzen | 0/8 | 0/8 | 0/8 |
| Beide Richtungen | 6/8 | 0/8 | 4/8 |
| Beide ohne Tastenkopien | 0/8 | 8/8 | 0/8 |

Das Ergänzen der 83 verschwundenen Muster genügte jedes Mal,
um die Ruhevorhersage aufzuheben. Erst das Entfernen ermöglichte
wieder Tastenvorhersagen. Schon vor dem Wechsel hatten alle
Markierungen die zweite Bestätigung erreicht. Daher lieferten
null, eine und zwei verlangte Bestätigungen in allen 16 Fällen
dieselben Ergebnisse. Über die nötige Wartezeit entscheiden
diese Aufnahmen nicht. Die Auslese blieb in den 16 Vorgeschichten
und bei einer weiteren Wiederholung des letzten Bildes unverändert.

Bei den Aufträgen 23 und 25 entfernte die kombinierte Regel
auch aus dem bereits zurückgesetzten Bild je vier Muster. In
beiden Bedingungen stimmten die feuernden Vorhersagezellen und
das Ruhesignal in sieben von acht Fällen mit der ursprünglichen
Reset-Auslese überein. Bei 25 entstand durch den Fehler ein
zusätzlicher Treffer für p. [H226](H226-results.md) prüft
die Fundorte dieser Muster.

## Kann die Spur den Verursacher erkennen?

Der Störtest verwendet das Muster `0101010101ffffff` aus
Auftrag 23 und die Messfolge der Fenster 88 bis 94, ab null
gezählt. Es erschien mit der Enter-Kopie in Fenster 89. Nach
zwei ruhigen Übergängen war die Spur bestätigt. In einer
Gegenrechnung nahmen wir an, dass ein äußeres Ereignis das
Muster zeitgleich auch ohne Enter erzeugt hätte. Beide Ursachen
ergaben bei derselben beobachteten Handlung dieselbe Spur.
Ohne die Enter-Kopie entstand in beiden Fällen keine Markierung.

Lean zeigt, warum diese Beobachtungen die Ursache nicht eindeutig
festlegen. Außerdem beweist Lean, dass eine exakte Rekonstruktion
genau die Muster umschalten muss, die nur in einer der beiden
Ansichten vorkommen. Eine einzige Aktivitätsangabe pro Muster
kann zwei Fundorte verdecken. Die Störprobe ist ein rechnerischer
Vergleich. Es gab keinen weiteren Eingriff im Gast und keinen
Versuch, die zweite Aufgabe mit der geänderten Auslese auszuführen.

## Wiederholung

Ab `research/` mit den privaten H220- und H223-Archiven in einer
auf 8 GiB begrenzten Gruppe ohne Swap. Für die Ergebnisdatei
einen freien Pfad verwenden.

```sh
python -B -m unittest intrinsic.test_sensory_trace
python -B -m intrinsic.sensory_trace "$INTR" "$INTR/setup-H225/results.json"
```

SHA-256 der Auswertung
`253ff542785bc98299aed1e9845624b7dddfe7fcd7efba810216c8dc179e105a`.
