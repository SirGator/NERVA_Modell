# Vorabfestlegung · Entstehung der Merkmalsverbindungen

Nach Auswertung der festen Schaltungen, vor Umsetzung der neuen
Reihe. Als Baustein dient die vorhandene lokale Rekrutierung
`ContinualPoolCover`. Bei der bisherigen Schaltung sind die Gruppen
und ihre Paarverbindungen vorgegeben. Hier sind anfangs alle
Gewichte zwischen den ersten drei Stufen null.

Vier Kanäle mit je vier Möglichkeiten bilden die Eingabe. Zwei
Komponenten x und y haben jeweils 16 Werte und bestehen aus je
zwei Kanälen. Alle 16 Sinneszellen sind mit allen 32 Zellen der
ersten Gruppe verbunden. Diese sind mit 128 Zellen der zweiten
Gruppe verbunden. In beiden Gruppen sind mindestens zwei
unterschiedliche gleichzeitige Eingänge zur erstmaligen Belegung
einer Zelle erforderlich. Die lokale Auswahl und das Verstärken
der ankommenden Verbindungen gehören zur vorhandenen Bibliothek.

1. Ohne Ziel werden alle 16 möglichen Paare der ersten beiden und
   alle 16 der letzten beiden Kanäle jeweils einmal gezeigt.
   Alternativ werden erster und dritter sowie zweiter und vierter
   Kanal gepaart. Die dritte Bedingung trennt die zwei Impulse
   zeitlich. Die Gesamtzahl der sensorischen Impulse bleibt gleich.
2. Danach kommen alle vier Kanäle zugleich. Für x von 0 bis 7
   folgen 64 Beispiele A, für x von 8 bis 15 weitere 64 Beispiele B.
   Nur Kombinationen mit gleicher Parität von x und y kommen im
   Unterricht vor. Die andere Hälfte bleibt bis zur Prüfung
   ungesehen. Es gibt je eine Präsentation pro Zuordnung.
3. In der ersten Aufgabe hängt das Ziel ausschließlich von x ab.
   Es ist ein zufällig orientiertes Schachbrett auf jedem der vier
   Teilquadrate seiner beiden Ziffern. In der zweiten Aufgabe wird
   jede Kombination unabhängig zufällig beschriftet. Drei parallele
   binäre Ausgaben erhalten jeweils dieselben geordneten
   Lehrerimpulse. Sie hören auf die erste Gruppe, die zweite
   Gruppe oder beide. Nur die Ausgänge hören die Lehrimpulse.
4. Über 16 neue Lose ab 12201 messen wir nach A und nach B
   die Aktivität beider Gruppen, erlernte Quellen, richtige
   Ausgaben für alte und neue Kombinationen sowie Übertragung
   auf die zurückgehaltenen Kombinationen. Kontrolle der gelernten
   inneren Kontakte auf Unabhängigkeit von den Zielwerten.
   Hauptvergleich ist die Übertragung nach B auf der ersten
   Ausgabestufe für die von x abhängige Aufgabe bei passender
   und gekreuzter Vorgeschichte. Paarweise 2 000 Ziehungen ganzer
   Lose mit Start 12231 und Perzentilen 2,5 und 97,5.

Entstehen aus der Vorgeschichte verschiedene innere
Repräsentationen, ist damit nur Lernen innerhalb der vorgegebenen
Gruppenstruktur belegt. Ihre Anzahl, die Konkurrenzregel und die
Lehrerimpulse für die Ausgänge entstehen hier nicht selbstständig.

## Präzisierung vor der Serie

Der erste Rust-Test mit zwei Paaren und einer vierteiligen Erfahrung
ist im unmittelbaren Modus gescheitert. Daher zusätzlich zum Plan
eine vierte Bedingung mit denselben Paaren und Fenster null.
Verglichen wird sie mit dem vorgesehenen Erhalt der Gruppen bei
einem Fenster von einer Mikrosekunde. Die Laufzeiten der anschließenden
Kontakte gleichen die Verzögerung bis zur Ausgabe aus. Diese
Bibliotheksoption verändert die Auswahl der beim Feuern verstärkten
Kontakte und die Zeit zwischen Ankunft und Impuls. Wir messen beides
gemeinsam. Das ist keine isolierte Manipulation nur der Zeit.

## Korrektur der Auslese nach dem ersten Durchlauf

Bei einem stummen Prüfimpuls aktualisiert die ereignisgetriebene
Simulation die gespeicherte Membranspannung erst beim nächsten
Ereignis. Im ersten Durchlauf meldete die zweite Ausgabestufe bei
Übertragung 93,75 Prozent trotz fehlender Aktivität des zugehörigen
Eingangs. Die korrigierte Fassung entwickelt jede Ausgabekopie
ausdrücklich bis zum Ablesezeitpunkt. Für jede stumme Eingabe
müssen nach 50 ms beide Spannungen exakt null sein. Beide
Ausgabearten behalten die vorab festgelegte Entscheidung null
bei Gleichstand. Die korrigierte Reihe wird mit umgekehrter
Prüfreihenfolge sowie den früheren inneren Gewichten abgeglichen.
