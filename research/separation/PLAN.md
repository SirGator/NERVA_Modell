# LR-0079 · Festlegung vor den PS-Messungen

**Entsteht bessere Trennung bei erhaltenem Neuerwerb?** Eine lokale
Verstärkung vorhandener seitlicher Hemmung könnte gemeinsame Antworten
beschränken. Sie könnte ebenso selektive Antworten beseitigen. Die
Versuchsreihe trennt beide Fälle. Kein Zielwert aus der Auswertung
erreicht die neuronalen Regeln.

## Ablauf

Zwei disjunkte Serien kreuzen jeweils acht Graphstarts (79001–79008
und 79011–79018) mit vier Eingangsbelegungen (7911–7914 und 7921–7924).
Alle Kombinationen bleiben in der Auswertung. Technische Tests mit
79000, 7900 bleiben separat. Die Bestätigungsserie wird erst nach
Festlegung der Auswertung geöffnet. Keine Wahl des Vergleichs anhand
von Treffern. LR-0077/78 werden nur zur technischen Einordnung verwendet.

* Standard sind 256 feste Orte im Würfel [0,2)³, acht Eingänge je
  Zelle einschließlich zweier Fernkontakte wie LR-0078. Von 64 mit
  random.Random(family).sample(range(N),64) zugeordneten Anschlüssen
  erhalten 32 X und 32 Y. Kein Anschluss zählt zur beobachteten Population.
  Stimulus 1,6 bei 1 und 3 ms, im Training zusätzlich 0,2 an alle
  bei 4,2 ms. A ist XY bei geradem Seed und YX bei ungeradem. B umgekehrt.
* LR-0078 ohne Einfrieren des fortgesetzten Zustands. 16 Fenster A,
  zwei Leerfenster, 16 B, acht Leerfenster, acht simultane Reize X+Y.
  Fensterdauer 32 ms. Konten 64, Nachschub 29. Native Paarregel
  +0,005 und −0,0056, je 2 ms, Paarfenster 3,5 ms, Obergrenze 1.
  Keine Geburt und keine Positionsänderung. Der feste Vergleich hat
  STDP ohne Kontaktumbau. Alle Geräteimpulse und Eingriffe sind vorab
  zeitlich festgelegt. Die Regeln kennen nur lokale Signale.
* Antwortpaare auf getrennten Kopien vor A, nach A, vor B, nach B,
  nach Ruhe, nach Störung sowie mit jedem vierten Anschluss ausgelassen.
  Jede Probe umfasst das volle Fenster und erhält keinen gemeinsamen
  Zusatzpuls. Keine Paarregel oder Strukturentwicklung in der Probe.
  Laufende Impulse und ggf. lokale Homöostase oder Kurzzeitdynamik
  bleiben auf der Kopie erhalten.
* PS-04 zusätzlich eine dritte Erfahrung C im Standard-, Hemmungs-,
  Wiederholungs- und eingefrorenen Arm der Hauptprüfung. C teilt
  die Anschlüsse gerade/ungerade, D ist die umgekehrte Reihenfolge.
  Vor dem dritten Block C und D prüfen, dann 16 C bzw. im Wiederholungsarm
  16 A, anschließend vier Leerfenster. C und D erneut und A und B
  nochmals prüfen. C-Neuselektion verlangt vorherige Stille bei C/D,
  danach nur C. A und B müssen mit ihren robusten Kennungen bestehen.
  Kein Schluss auf vorherige Stille bei allen möglichen Reizen.

## Versuchsarme

* PS-01 und PS-03 kreuzen N = 128, 256, 512 und 0, 16, 24 gemeinsame
  Anschlüsse von X und Y, jeweils feste Kontakte mit normaler oder
  verstärkter lokaler Hemmung. Y übernimmt die ersten k Anschlüsse von
  X anstelle der ersten k eigenen. Beide Impulse haben unverändert
  32 Empfänger. Auch ungenutzte Anschlüsse bleiben ausgeschlossen.
  Gleiche Ortsgeneratoren, Dichte und Eingangsanteil ändern sich mit N.
  Zusätzliche Grenze mit 32 gemeinsamen Anschlüssen bei N = 256.
* PS-02 verstärkt ausschließlich bestehende hemmende Kontakte von
  0,48 auf 0,84. Primär lokal zwischen Nichtanschlüssen in Entfernung
  bis 0,9. Kontrollen mit gleich vielen zufälligen hemmenden Kontakten
  des Graphen, von Anschlüssen nach innen, von innen zu Anschlüssen
  und mit unveränderten Gewichten. Die drei geometrischen Bedingungen
  sind Näherungen an laterale, Vorwärts- und Rückkopplungshemmung.
  Die Zufallsauswahl erhält Anzahl und Gesamtgewicht, keine Garantie
  gleicher Aktivität. Zusätzlich Kurzzeitplastizität der lokal
  verstärkten Hemmung (Nutzung 0,8, Zuwachs 0,1, Erholung 20 ms,
  Erleichterung 40 ms). Dauerhafte inhibitorische STDP gehört nicht
  zum verfügbaren Primitiv. Alle Vergleichsgruppen teilen innerhalb
  der Größe Orte, Polaritäten, Kontakte, Verzögerungen und Eingänge.
* PS-04/05 bei N = 256 und ohne Überlappung zusätzlich beide Hauptarme
  eingefroren und mit A/A, mit zeitlich durchmischtem A/B-Block
  (16 je Richtung, identische Anzahl, Ruhe nach 16 erhalten), mit
  lokalem Schutz von Gewichten und ohne Energiedeckel. Bei unbegrenzter
  Energie gesondert die bestehende Konkurrenz um lokale exzitatorische
  Gewichtssummen gegen dieselbe unbegrenzte Kontrolle prüfen. Das
  feste Konkurrenzbudget verträgt keine veränderlichen Kontaktpools.
* PS-06 bildet die Standardbedingung auf historischen stationären
  Graphen ab. Vergleiche die identischen Richtungsproben in den
  archivierten Masken für LR-0077 (confirm und repeat, N=256, mixed,
  fixed-mid) und LR-0078 (one und two, fixed). Zusätzlich die Tauschregel
  aus LR-0078 mit voller Stärke und mit der lokalen Aufteilung.
* Zeitskalen und Kosten explorativ bei N=256 ohne Überlappung.
  Halbe und doppelte STDP-Schritte. Lokale homöostatische Uhren
  32 und 128 ms bei unveränderter Rate. Eintrittsgewicht 0,1 mit
  Kontaktbestätigung nach zwei oder sechs Fenstern und Strukturfreigabe
  alle ein oder vier B-Fenster, jeweils bei gleichem A-Vorlauf.
  Das variiert den Beginn der vollen STDP-Beteiligung, keine kontinuierliche
  synaptische Reifung. Die rasche Variante zusätzlich mit Reichweite
  0,9 oder 2,4, festem oder lernendem Delay und Nachschub 20 oder 29.
  Gesamtverbrauch einschließlich Fehlschlägen je robuster Sitzung,
  ohne robuste Sitzung undefiniert. Keine Kostenoptimierung im Netz.

## Endpunkte und Auswertung

Für die zwei Mengen A und B reagierender Nichtanschlüsse gilt extern
S = |A △ B| / |A ∪ B|. Leere Vereinigung hat keinen definierten
Jaccard-Quotienten. Sobald eine Seite leer ist, geht der wirksame
Trennwert mit null in den Mittelwert ein. Gemeinsame, exklusive
und beidseitig stille Fälle sowie absolute Rekrutierung und Sättigung
(ab 90 %) gesondert berichten.

Eine neue A-Kennung war anfänglich beidseits still, dann nur auf A
aktiv, sowohl nach A als auch vor B. Eine neue B-Kennung war an allen
drei bisherigen Prüfzeitpunkten beidseits still und nach B nur bei B
aktiv. Robuster gemeinsamer Erfolg verlangt je mindestens eine solche
Kennung pro Richtung, die nach B, nach Ruhe, nach Störung und bei
Auslassung durchgehend für dieselbe Richtung selektiv bleibt. Alle
Sitzungen ohne Neuerwerb sind Misserfolge. Der Anteil robuster A-Kennungen
an allen neuen A-Kennungen ist ein zusätzliches Erhaltungsmaß.

Primär lokale Hemmung gegen fest bei N=256 und 0 gemeinsamen Anschlüssen.
In **beiden** Serien müssen gelten

1. Trennwert nach Störung um mindestens 0,03 höher und untere 95-%-Grenze
   positiv. Auch der Gewinn ab der Probe vor A muss positiv abgesichert sein.
2. Untergrenze der Differenz des Anteils erhaltener A-Kennungen über
   −0,05 und mindestens gleich viele robuste gemeinsame Sitzungen.
3. Robuster gemeinsamer Erfolg mit positiver unterer Differenzgrenze
   gegenüber derselben Hemmung mit A/A, eingefroren und Zufallskontrolle.
   Keine einseitig leere Antwort in einer als erfolgreich gezählten Sitzung.

Gepaarter Bootstrap mit 4000 gemeinsamen Ziehungen auf beiden gekreuzten
Achsen, Seed 7909, 2,5- und 97,5-Perzentil. Quotienten aus jeweils neu
summierten Zählern und Nennern. Leere Nenner ausweisen, ohne definierten
Kontrast kein Bestehen. Alle übrigen Vergleiche sind explorativ.
Der Versuch prüft einen Aktivitätscode in 32 ms. Eine Zunahme von S
allein oder eine bessere örtliche Projektion ist kein Lernerfolg.
