# Welche vorübergehenden Zellzustände übertragen den Restunterschied?

Das [Zurücksetzen der Freisetzung](visual_release.md) änderte
die Zahl abweichender Kernimpulsfolgen nach 100 ms von 219
auf 220. In diesem Versuch übertragen wir auf eingefrorenen
Kopien einzelne vorhandene Zellzustände zwischen den beiden
Verläufen mit identischen Gewichten. Wir prüfen, ob die
Empfängerkopie daraufhin exakt die Impulsfolge des Spenders
zeigt. Eine teilweise Änderung genügt dafür nicht.

## Ablauf

Wir verwenden [denselben Aufbau](VISUAL_PLACEMENT_PLAN.md) mit
24 Starts 31620 bis 31643 und beiden Profilen. Wir untersuchen
weiterhin die ursprünglich auffälligen Fälle. Es ist keine
unabhängige Stichprobe. Für jedes Netz verwenden wir die mit
und ohne Gewichtslernen aufgenommenen Verläufe. Im lernenden
Verlauf setzen wir alle Gewichte auf die ursprünglichen Werte
zurück. Die beiden Zustände tauschen für die Messung jeweils
die Rolle als Spender und Empfänger.

Vor jeder Übertragung berechnen wir für Kern und Motorik
den Zustand zum Ende der 100 ms Pause. Das Modell aktualisiert
stille Zellen gewöhnlich erst beim nächsten Ereignis. Ein
zusätzlicher Rechenschritt kann durch Rundung selbst eine
Antwort verändern. Deshalb kontrollieren wir die reine
Zeitangleichung gegen die bisherigen Archive und verwenden
für alle Übertragungen die zeitlich angeglichenen Referenzen.
Alle Kontakte, Gewichte, Quellen, Zielzellen und Verzögerungen
müssen bei den Eingriffen erhalten bleiben.

Wir untersuchen in getrennten Kopien die Übertragung der
folgenden Zustände aus den jeweils gleichen Zellen.

* Nur die Membranspannung im Kern.
* Nur den vorübergehenden verstärkenden Strom nach Impulsen.
* Nur den vorübergehenden abschwächenden Strom nach Impulsen.
* Nur die vorübergehende Erhöhung der Schwelle.
* Alle vorübergehenden Ströme einschließlich des Stroms nach
  Hemmung und die Schwellenanpassung im Kern zusammen.
* Diese Zustände und die Spannung im Kern gemeinsam.
* Nur die Spannung der Motorzellen.
* Alle genannten Kernzustände und die Spannung der Motorzellen.

Wir wiederholen die Vergleiche mit frischen Freisetzungszuständen
auf beiden Seiten. Die identischen 48 Bildprüfungen und das
schwarze Kontrollbild beginnen immer auf separaten Kopien.
Wir zählen exakte Wechsel zum Spender, unveränderte Reaktionen
des Empfängers, andere Reaktionen sowie neu entstandene
Unterschiede bei vorher gleichen Reaktionen.

## Kriterien vor dem Versuch

1. Im hippocampalen Profil erwarten wir bei frischen
   Freisetzungszuständen mit den vorübergehenden Strömen und
   der Schwellenanpassung mehr Wechsel der Kernimpulsfolge
   zum Spender als allein mit der Spannung. Für einen Vorteil
   verlangen wir in **jeder** Übertragungsrichtung mindestens
   zehn Prozentpunkte der zuvor verschiedenen Bilder sowie
   einen Vorsprung auf mindestens 12 der 24 Starts.
2. Mit frischen Freisetzungszuständen sollen nach Übertragung
   aller genannten Kernzustände und der Motorspannung in beiden
   Profilen und Richtungen die vollständigen Kernimpulsfolgen,
   Motorimpulsfolgen und Tasten mit dem Spender übereinstimmen.
   Jeder abweichende Fall widerlegt diese Erwartung.
3. Im kortikalen Profil erwarten wir bei Übertragung nur der
   kurzzeitigen Ströme und Schwellenanpassung in beiden
   Varianten unveränderte Antworten der Empfänger.

Die getrennten Beiträge einzelner Ströme und Schwellen sowie
der Vergleich mit den ursprünglichen Freisetzungszuständen
werden ohne vorgegebene Rangfolge berichtet. Die Übertragung
ist ein künstlicher Diagnoseeingriff. Sie misst keinen
automatischen Zugriff und keine richtige Antwort.
