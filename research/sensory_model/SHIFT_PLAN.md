# Lassen sich alte Antworten ohne Änderung der Gewichte abrufen?

Auf drei Entwicklungsstarts mit großer Gewichtsgrenze pro Ziel
sind nach dem Weiterlernen alle 108 alten Fälle ausgefallen.
In der [offenen Suche](question_shift.py) brachten um 0,55
angehobene Vorhersageschwellen 33 Fälle zurück. 18 überstanden
die Gegenprobe mit entgegengesetzter erster Zuordnung. Sie
verteilten sich auf zwei der drei Starts. Wir prüfen diese
Einstellung getrennt von der früheren [Gewichtsbegrenzung](question_recall.md).

## Vorgehen

Die 24 neuen Starts 31530 bis 31553 beginnen mit w und g. Zwei
Vorgeschichten üben 96 Mal dieselben Bilder mit entgegengesetzter
Bedeutung. Anschließend erhalten sie 192 identische Übungen mit
u und f, einschließlich identischer Bewegungsbeispiele. Wir
vertauschen die zwei neuen Fragen in einem weiteren Durchgang
und prüfen jeweils beide Bedeutungen. Die großen Gewichtsgrenzen
an den Zielzellen entsprechen dem [bereits verwendeten Vergleich](question_confirmation.md).
Die Schaltung enthält 675 Zellen und 20.192 Kontakte.

Jede Abfrage beginnt im erlernten Zustand. Ohne weitere Übung
prüfen wir den unveränderten Abruf und vier kurzlebige Kopien.
Keine Gewichtssumme wird beim Abruf begrenzt. Alle Kontakte
müssen nach der Änderung der Schwellen dieselben Gewichte wie
im erlernten Zustand haben.

| Kopie | 32 Auswahlschwellen | 32 Vorhersageschwellen | Zweck |
|---|---:|---:|---|
| unverändert | +0 | +0 | gleiche Impulse wie im Original |
| Vorhersage | +0 | +0,55 | Hauptprüfung |
| Auswahl | +0,55 | +0 | gleiche Änderung in anderer Region |
| Vorhersage stärker | +0 | +0,65 | größere Änderung in derselben Region |

## Auswertung

Ein Fall umfasst eine der drei neuen Ansichten, eines von sechs
Zeichenpaaren und eine der beiden Zuordnungen von u und f.
Für jede Prüfung müssen beide Bedeutungen der Fragebilder,
beide Zeichenreihenfolgen und die leeren Positionen stimmen.
Das sind 36 verbundene Fälle pro Netzstart. Eine Rückkehr
verlangt, dass beide Vorgeschichten nach 96 Übungen ihre eigene
alte Regel beherrschen, nach 288 Übungen beide daran scheitern
und auf der Messkopie beide wieder richtig antworten. Den
Nenner bilden alle 864 Fälle. Ein Fall wird bei einem Teilerfolg
vor dem Eingriff von der Rückkehr ausgeschlossen.

1. Wir erwarten bei der Änderung der Vorhersageschwellen um
   0,55 Rückkehr in mindestens zehn Prozent aller Fälle und auf
   mindestens 16 der 24 Starts.
2. Wir prüfen gesondert, ob die Vorhersage bei 0,55 mindestens
   fünf Prozentpunkte mehr Rückkehr zeigt als die Auswahl bei
   0,55 und als die Vorhersage bei 0,65. Beide Unterschiede
   sollen auf mindestens zwölf Starts positiv sein.
3. Bei den drei ungeübten Zeichen h, r und y prüfen wir die
   exakte innere Auswahl. Dieselben Anforderungen an die beiden
   Vorgeschichten gelten für 432 Fälle mit je drei Zeichenpaaren
   pro Ansicht. Wir erwarten mindestens zehn Prozent Rückkehr
   und mindestens zwölf Starts mit einer Rückkehr.

Wir berichten zusätzlich die einfache Rückkehr, die vollständige
innere Auswahl bei den geübten Zeichen, die neu gelernte Regel
und die gleichzeitige Lösung beider Regeln in beiden
Vorgeschichten. Ein Fehlschlag unter diesen vier Bedingungen
lässt die Frage nach einer Zerstörung der früheren Verbindungen
offen. Die früheren Versuche mit einer Begrenzung auf der
Abrufkopie haben andere Starts und einen anderen Eingriff.
