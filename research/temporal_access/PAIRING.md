# LR-0075 · E09c · Getrennte Nachdiagnose zur Koinzidenz

Nach dem negativen E09b-Zugangstest ist eine Frage offen. Kann der
bestehende lokale Lernmechanismus in einer ausdrücklich dafür konstruierten
Laufzeitgeometrie zwei umgekehrte Reihenfolgen nach und nach rekrutieren?
Die Geometrie, die Anregbarkeit und ein gemeinsamer Hintergrundpuls sind
vorgegeben. Das ist eine Funktionskontrolle. Sie kann weder das negative
E09b-Ergebnis ersetzen noch eine Entstehung der Geometrie belegen.

Vor dem Serienlauf wurde lediglich der erste Lernimpuls bei Gewicht 0,47
technisch geprüft. Die folgende Auswertung wird vor den Serien festgelegt.

## Festgelegte Reize und Eingriffe

* Vier erregende Zellen am Ursprung, kein Rückweg, vier Kontakte.
  X und Y erhalten je einmal 1,6 bei 1000 und 3000 µs oder in umgekehrter
  Reihenfolge. X und Y leiten nach U mit 3000 und 1000 µs, nach V mit
  1000 und 3000 µs. Die beiden Ankunftszeiten fallen bei U bzw. V um
  4000 µs zusammen. Die jeweils andere Zelle empfängt bei 2000 und 6000 µs.
* Schwelle 1, Membranzeit 4000 µs, Refraktärzeit 6000 µs, keine adaptive
  Schwelle. E09b-Paarregel. Lernfenster 32 ms, 16 Wiederholungen der
  ersten Folge, zwei Ruhefenster, 16 der anderen Folge, acht Ruhefenster.
  Beide Ausgänge erhalten nur in den Lernfenstern die gleiche zusätzliche
  Anregung 0,2 bei 4200 µs. Keine Eingabe sagt, welcher Ausgang feuern soll.
* Gewichte unabhängig gleichverteilt im Bereich 0,455–0,485 mit Python
  Random, Seeds 1001–1032 und Wiederholung 1101–1132. Je Gewichtssatz
  beide Lernreihenfolgen, jeweils neue Initialisierung. Gegenproben mit
  eingefrorenen Gewichten, ohne Zusatzpuls, mit gleich großem Puls bei
  12200 µs, vier gleichen Laufzeiten von 2000 µs und mit Wiederholung
  der ersten Folge im zweiten Lernblock. Eingriff nach dem Lernen durch
  Neubau mit Endgewichten und gleichen Laufzeiten gegen Neubau mit gleichen
  Endgewichten und ursprünglichen Laufzeiten. Beide Neubauten starten aus Ruhe.
* Diagnosezweige lesen nur die Menge der im vollständigen 32-ms-Fenster
  aktiven Ausgänge, ohne Hintergrundpuls, zeitliche Dekodierung oder
  Gewichtsänderung. Primär Abstand 2000 µs. Zusatzproben bei 0, 500,
  1000, 1500, 1900, 2100, 2500, 3000 und 4000 µs, ferner einzeln X, Y
  und Stille. 0 bedeutet gleichzeitige Anregung, deshalb ohne Richtungsziel.

## Kriterien

A bezeichnet die zuerst erlebte Folge, B die andere. Erfolg pro Sitzung
erfordert anfängliche Stille für beide Folgen, nach A und nach der kurzen
Ruhe genau den koinzidenten Ausgang bei A sowie Stille bei B. Nach B und
nach der langen Ruhe sind jeweils für beide Folgen die zugehörigen
Ausgänge einzeln erforderlich. Die einzeln und leer geprüften Reize
dürfen nach der langen Ruhe keine Ausgangsantwort erzeugen.

In jeder Serie mindestens 75 % solche vollständigen Erfolge, gegenüber
jeder Gegenprobe mindestens 25 Prozentpunkte Vorteil mit positiver unterer
Grenze. Gepaarte 95%-Bootstrapintervalle über 32 Gewichtssätze je Serie
mit beiden Reihenfolgen gemeinsam, 4000 Ziehungen, Seed 7503. Die beiden
Neubauten werden nur nach der letzten Ruhe verglichen. Prüfung auf
Erhalt der Richtungen mit ursprünglichen Laufzeiten sowie Ausfall der
Trennung bei gleichen Laufzeiten. Die Abstandskurve ist explorativ.
