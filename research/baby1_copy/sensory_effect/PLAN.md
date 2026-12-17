# Sensorischer Wirkungszugang · Vorabplan

## Ausgangslage

Die [Effektproben](../TRANSFER.md) konnten bei vorhandenem
Aktuatorzugang keine verlässliche Unterscheidung der beiden Tasten
nachweisen. Eine anfängliche Prüfung der öffentlichen
[Aktionsprotokolle](../../baby1_action_copy/README.md) fand kein
vollständig identisches RGB-Vorbild mit beiden quittierten Tasten.
Eine Sichtprüfung der räumlichen Änderungszählungen zeigte bei
Tastendrücken auch Unterschiede außerhalb der unteren Textzeile.
Beide Beobachtungen motivieren die folgenden Kontrollen. Die
neuen Rezeptorantworten wurden bei der Festlegung nicht ausgewertet.

## Gleicher Sensor und getrennte Reizpfade

Alle Bedingungen nutzen dieselben 8×8 RGB-Mittelwerte, sechs
vorzeichengetrennte Adressen pro Ort und dieselbe Zeitkodierung
wie Baby-1. Je Betrag ab 0,013 entsteht ein Impuls, ab 0,045 ein
zweiter mit 1.200 µs Abstand. Die erste Latenz sinkt von höchstens
1.400 auf 250 µs und erreicht ab Betrag 0,2 ihr Minimum.
Alle Impulse haben Amplitude 1,125. Gemessen wird bis zu den
Sensorimpulsen. Es werden weder Aktionen noch Sollzustände eingespeist.

Wir kreuzen drei bestehende Signale aus
[Receptors](../../sensor_adaptation/receptors.rs) mit den vorab
gewählten Verstärkungen 1 und 8.

* Räumlicher Kontrast zum Mittel der unmittelbaren Nachbarn.
* Lokale Differenz zum letzten Wert desselben Kanals.
* Signierter Rest zum gleitenden lokalen Mittel mit Aktualisierungsanteil 1/16.

Die erste Aufnahme initialisiert die zeitlichen Spuren. Jeder Test
vergleicht das echte Folgebild mit einer weiteren Vorlage des Vorbildes
bei identischer Vorgeschichte. Nur die tatsächliche Bildfolge bestimmt
die nächste Vorgeschichte. Ein zusätzlicher Vergleich des vorigen und
des wiederholten Codes misst Änderungen durch die Spur allein.

## Retrospektive Diagnose

Alle 36 Gastverläufe mit je 48 Schritten werden geprüft. Die
Impulszahl und der Spikehash der statischen Basis müssen auf allen
tatsächlich vom Modell gesehenen Bildern exakt stimmen. Gleiche
Bildverläufe werden in den Zusatzsummen nur einmal gezählt.
Reale Warteaktionen und blockierte Bewegungen bleiben erhalten.
Tasten, Zeigerbewegung, benutzte Kachel, nicht genutzter Klick und
Warten werden nach der Messung getrennt ausgewertet. Das letzte
Folgebild ist eine Sensorprobe außerhalb des damaligen Modelllaufs.

Untersucht werden Kollisionen vor und nach der Pulskodierung,
neue aktive Adressen relativ zur Wiederholung, exakte Zeitcodes
und Zählcodes in 250-µs-Bins, Zahl und Zeitpunkt der Impulse.
Die historischen frühen und späten Aktionspaare der Transferstudie
werden separat geprüft. Verschiedene Vorgeschichten erlauben dort
keine isolierte Aussage zur Identität einer Wirkung.

## Separate Kontrolle der physischen Identität

Wenn die [neuen Tripel](../paired_debian/PLAN.md) vorliegen, bleiben
alle Regeln und Parameter gleich. Sechs Konfigurationen kombinieren
je ein identisches Vorbild mit den realen Folgen von A, B und Warten
in drei separaten Gästen. Beide Tasten müssen eine unterscheidbare
physische Folge haben. Warten muss das Vorbild exakt erhalten.

Die feste Haupthypothese verlangt beim signierten Rest mit Faktor 8
für mindestens vier der sechs Tripel jeweils zwei oder mehr gegenüber
Warten neu aktive Adressen pro Taste und verschiedene Mengen dieser
Adressen für A und B. Gefordert ist zusätzlich ein Vorteil gegenüber
dem unveränderten Kontrast und dem Kontrast mit demselben Faktor.
Als schwächere Diagnosen dienen die bloße Unterscheidbarkeit der
drei Ereignisfolgen und der 250-µs-Codes. Bei nur einem Vorbild vor
dem Tastendruck sind der langsame Rest und die direkte Differenz
mathematisch identisch. Dieses Experiment bevorzugt keinen der
beiden Zeitverläufe.

Eine rein externe Kontrollrechnung hält außerhalb der unteren Zeile
(720 ≤ y < 768, wie durch das Gastlayout motiviert) die Beiträge
zum Rezeptormittel auf dem alten Wert und umgekehrt. Beide Teilreize
sind synthetisch und dienen nur der Herkunftsdiagnose. Die Primärprüfung
nutzt stets die unveränderten vollständigen Aufnahmen. Das Band trennt
räumliche Beiträge und ist keine Erkennung einzelner Schriftzeichen.

Keine Gruppenzuordnung, Aufnahmebewertung oder Kontrollmaske steuert
die Rezeptoren der Primärprüfung. Unterscheidbarkeit belegt weder
gelernte Erwartung noch kausale Zurechnung durch das Gewebe.
