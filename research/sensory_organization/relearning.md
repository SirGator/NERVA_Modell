# Wiederlernen nach zwei visuellen Aufgaben

In der Vorserie gibt es **einen Vorsprung gegenüber gleich langer
anderer Vorübung und einen Rückstand gegenüber einem frischen Netz**.
Beide Befunde betreffen dieselben zuvor verlorenen Bilder. Sie
vertragen sich mit Resten einer früheren Zuordnung und gleichzeitig
mit einer Behinderung durch die übrige Lernerfahrung.

## Auswahl der 59 Fälle

A und B sind unterschiedliche Zeichenpaare. Jedes wird 36-mal in
drei Darstellungen geübt. Die Namen der Paare wechseln über die
Starts. Auf den drei weiteren Darstellungen zählen wir pro Bild den
[Wechsel](development.md) zwischen zwei gegensätzlichen motorischen
Zuordnungen. Nach A gelangen 92 von 192 Wechseln, nach B fehlen
davon 59. Die 59 Fälle bleiben in den folgenden Zeilen gleich.

Kurzzeitiges Sperren der 1.440 lokalen Kontakte in den beiden
Zusatzregionen stellt 18 der 59 auf einer Testkopie wieder her.
Alle weiteren Übungen starten mit den ursprünglichen Kontakten.
Jede Messung erfolgt auf einer eigenen Kopie mit abgeschaltetem
Lernen. Der Ausgang des Abrufversuchs fließt in keine Lernregel ein.

## Wie schnell gelingt der Wechsel wieder?

Alle vier Netze desselben Starts üben dieselbe Folge von 36
A-Beispielen. Alle sechs Beispiele prüfen wir den Wechsel erneut.
Zwei aufeinanderfolgende Treffer bestätigen eine Serie. Als
Wartezeit zählt der erste dieser beiden Messpunkte. Wegen der
Bestätigung ist der letzte mögliche Beginn nach 30 Beispielen.
Bei ausbleibender Serie zählt der Fall im begrenzten Mittel bis
zu dieser Grenze mit.

| Vorgeschichte | Bestätigte Serie | Begrenzte Wartezeit | Richtig nach 36 | Weiterhin richtig nach 12 weiteren B |
|---|---:|---:|---:|---:|
| A und B | 31/59 | 21,46 | 18/59 | 8/59 |
| Anderes Paar C und B | 1/59 | 29,80 | 1/59 | 1/59 |
| Nur B | 9/59 | 29,49 | 14/59 | 5/59 |
| Frisches Netz | 54/59 | 17,80 | 59/59 | 55/59 |

Auch ein bestätigter Erfolg kann beim Weiterlernen verschwinden.
Der Verlauf nach A und B lautet 0, 16, 20, 22, 23, 21 und 18
richtige Wechsel. Das frische Netz hat am Ende des Auffrischens
erst 36 Beispiele gesehen. Für den letzten Messpunkt erhält es
B zum ersten Mal.

## Wo droht ein Fehlschluss?

Die 59 Fälle wurden über den gelungenen Ersterwerb ausgewählt.
Gerade diese Beispiele kann dasselbe frische Netz leicht erneut
lernen. Über **alle 192** Fälle sinkt der Unterschied in der
begrenzten Wartezeit auf 21,97 gegenüber 21,69 Beispielen.
Hinzu kommt, dass ein einzelner Treffer vor B noch keinen stabilen
Erwerb belegt. Der [Bestätigungsplan](SAVINGS_PLAN.md) verlangt
je zwei Messungen vor und nach dem Verlust.

Als zusätzliche Probe verwendet die Auffrischung nur eine der drei
früher untrainierten Darstellungen. Auf den übrigen beiden erreichen
22 von 42 verlorenen Fällen nach A und B eine Serie, beim frischen Netz
28 von 42. Eine weitere Probe übt das bisher unbekannte Paar D.
Nach A und B sowie nach C und B bestehen jeweils 17 von 192 Fällen
diese Prüfung. Die vier Paare unterscheiden sich in der Überlappung
ihrer Eingänge. Über die Starts wandert jedes Paar durch die Rollen.

## Nachrechnen

[Trainingsfolgen](relearning.py) · [Fallzuordnung](savings.py) ·
[Rohdaten](results/relearn.json.gz) · [Lernkurven je Fall](results/relearn-estimates.json.gz)

Die [Vorserie](relearning_pilot.py) umfasst acht Starts von
29800 bis 29807, zwei Paarreihenfolgen, vier Vorgeschichten,
drei Übungszweige und vier Belegungen. 768 Simulationen benötigten
mit fünf Prozessen rund 186 s Wandzeit und 910 s CPU. Die erste
Prüfung der Anfangsantworten verglich bei einem Rollenwechsel Bilder
an der gleichen Listenposition. Der korrigierte Prüfer vergleicht
die tatsächlichen Adressen der Bilder und alle 192 Familien erneut.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.relearning_pilot "$p/relearn.json.gz" --estimates "$p/relearn-estimates.json.gz"
~~~
