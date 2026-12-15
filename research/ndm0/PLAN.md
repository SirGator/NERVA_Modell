# NDM-0 · Vorabplan für ein gemeinsam lernendes Gewebe

Ein einziges System durchläuft eine Sitzung mit fortlaufender neuronaler
Dynamik. Gesucht ist ein gemeinsames Auftreten von zeitlicher Stabilität,
visueller Wiedererkennung, Zuordnung eigener Handlungen, Erhaltung alter
und Aufbau weiterer Zuordnungen sowie vielfältigerem Explorieren. Bewertungen
erfolgen ausschließlich nach dem nativen Lauf. Weder Prüfantworten noch
Metriken fließen in die Fortsetzung ein. Diese Schwellen sind Arbeitskriterien
für die kleine synthetische Umgebung. Sie beanspruchen keine Allgemeingültigkeit.

## Stichprobe, Laufzeiten und Kontrollen

* Technischer Vorlauf 85000 × 8500 über 60 simulierte Sekunden. Verwendet
  für Schnittstelle, Zeitmessung und technische Durchführbarkeit. Er bleibt
  aus den beiden gepaarten Serien ausgeschlossen. Änderungen dokumentieren.
* Serie eins kreuzt Netzseeds 85101–85104 mit Umgebungen 8511–8513.
  Serie zwei verwendet 85201–85204 mit 8521–8523. Jede Kombination startet
  sechs Sitzungen von je 60 s aus gleicher Seed- und Umgebungsfamilie.
  Kein Entfernen fehlgeschlagener, stiller oder ungünstiger Fälle.
* `joint` führt alle vorgesehenen Mechanismen aus. In `frozen` werden
  synaptisches Lernen, strukturelle Entwicklung, Stabilisierung und
  Budgeteingriffe abgeschaltet. `shuffle` verändert die Kopplung an die
  sensorische Folge. `uncapped` entfernt die Kontaktobergrenze und
  `static` schaltet die strukturelle und stabilisierende Komponente ab.
  `quiet` prüft die Bedeutung des spontanen Antriebs. Der Host konkretisiert
  die Eingriffe. Veränderungen des weiteren Reizverlaufs sind Teil des
  Gesamteffekts, gleiche Exposition wird nicht vorausgesetzt.
* Separater Lauf 85301 × 8531 in `joint` über 600 s. Bei vertretbarem
  Zeit- und Speicherbedarf anschließend 3.600 s, danach 86.400 s. Jede
  Stufe startet frisch mit derselben Initialisierung, die kürzere
  Vorgeschichte muss in den Daten der längeren Stufe wiederkehren.
  Die Prüfforks variieren im Zeitabstand und dürfen die Fortsetzung nicht
  beeinflussen. Ressourcenrahmen für alle Messungen und technischen
  Wiederholungen ab Verfügbarkeit des Hosts rund 15 Minuten, höchstens
  16 parallele CPU-Prozesse, 2 GiB Adressraum pro Rust-Prozess. Erst
  die 60-s-Serien und 600-s-Stufe absichern. Höhere Stufen nur bei
  ausreichender Restzeit gemessen am vorherigen Durchlauf. Überschrittene
  Budgets und ausgelassene Stufen getrennt ausweisen. Die technische
  Verlängerung ist keine neue unabhängige Stichprobe.
* Möglichst alle 60-s-Hauptläufe wiederholen, bei knapper Zeit zuerst den
  ersten Start aller Arme je Serie. Vollständige Ergebnis-Hashes und
  Rohverläufe vergleichen. Fehler blockieren die Auswertung betroffener
  Serien. Keine erfolgsabhängige Änderung der Anzahl oder Kriterien.

## Festgelegte Auswertung

Der Host stellt je Sekunde zehn 100-ms-Takte bereit. Proben auf
Zustandskopien erfolgen vor der Interaktion sowie nach jedem Viertel.
Primär ist die gemeinsame Erfüllung in **derselben** Sitzung.

1. Aktivität gilt operational als stabil, wenn in jedem Viertel höchstens
   20 % der Takte völlig still und höchstens 10 % bei mindestens 90 %
   Zellrekrutierung gesättigt sind. Zusätzlich keine Sekunde durchgehend
   still oder gesättigt. Bericht über tatsächlich aktive Zellen,
   Spikes je Zelle und Sekunde, Kontaktzahl, Änderungen, strukturelle
   Eingriffe, Stabilisierung und Begrenzung. Diese Kriterien sichern
   weder einzelne Signalwege noch eine stabile Repräsentation.
2. Für jede teilweise verdeckte Ansicht die 1-ms-Antwortmenge gegen
   sämtliche sieben vollständigen Antworten des gleichen Prüfzeitpunkts
   vergleichen. Strikter maximaler Jaccard-Wert bei positiver Schnittmenge
   und korrekter Zuordnung ist ein Treffer. Stille, auch beidseitig,
   oder Gleichstand sind Fehler. Es zählen mindestens 4/7 korrekte Fälle
   an jedem der letzten drei Zeitpunkte. Zusätzlich dieselbe Identität
   an allen drei Punkten, Kollisionen, stille Antworten, Endtest gegen
   die unveränderten Vollmuster der ersten Halbzeit und Vorher-Nachher
   separat messen. Die gleichzeitige Auslese ist Wiedererkennbarkeit.
   Sie kann schon vor dem Lernen bestehen.
3. Bei der 1,5-ms-Probe eines Motors müssen mindestens vier der
   16 sensorischen Zielzellen aktiv sein und jede andere Zielgruppe
   strikt unterliegen. Motorische Zuordnung nur nach tatsächlich
   ausgeführter entsprechender Aktion werten. Bis zur Halbzeit müssen
   mindestens zwei zuvor fehlende Zuordnungen neu gelingen. Mindestens
   zwei davon müssen nach drei Vierteln und am Ende noch gelingen.
   Eine weitere muss bis einschließlich Halbzeit bei allen Prüfungen
   fehlen und nach einer Ausführung in der zweiten Hälfte am Ende
   vorliegen. Zusätzlich strengere Schnittmenge über alle Zeitpunkte
   ab erstem Auftreten, Vorher-Nachher ohne Expositionsfilter und
   gleiche Zuordnung bei Kappung der Kopie berichten. Reaktivierung oder
   wiederholte Exposition bleiben möglich.
4. Vielfalt vergleicht tatsächliche Aktionen in der Reihenfolge ihres
   Auftretens. Wartezeiten werden gesondert gezählt. Pro Paarung das
   gleiche Präfixmaß verwenden, also jeweils die ersten M ausgeführten
   Aktionen mit M = min(Anzahl joint, Anzahl frozen). Berichtet werden
   die Anzahl verschiedener Aktionen und gerichteter Übergänge einschließlich
   Wiederholung. Primär ist die Wahrscheinlichkeit verschiedener
   Übergangstypen bei zweimaliger Ziehung mit Zurücklegen aus den
   K = M−1 benachbarten Übergängen, also 1−Σ(cᵢ/K)². Unter unabhängiger,
   gleichverteilter Wahl aus sieben Aktionen ist ihr Erwartungswert exakt
   (48/49)·(K−1)/K. Zwei verschiedene Paarpositionen stimmen mit
   Wahrscheinlichkeit 1/49 überein, auch bei Überlappung, denn dann
   müssen alle drei Aktionen gleich sein. Mit weniger als drei Aktionen
   ist kein Vorteil möglich und der Fall bleibt erfolglos. Beide
   Vergleichswerte müssen strikt übertroffen werden. Die Zufallsreferenz
   hat dieselbe Zahl von Aktionen und keine körperlichen Restriktionen.
   Sie ist ein externer analytischer Vergleich. Ein hoher Wert allein
   belegt kein absichtsvolles Erkunden.

Ein vorläufig positives gemeinsames Ergebnis erfordert in **beiden**
Serien wenigstens 6/12 Sitzungen mit allen vier Merkmalen, einen
Vorsprung von mindestens 25 Prozentpunkten beim motorischen Kriterium
gegenüber frozen und shuffle sowie positive untere Grenzen der gepaarten
95-%-Intervalle für diese beiden Differenzen und für die Vielfalt
gegenüber beiden Referenzen. Zusätzlich muss das Kappen der Kopie bei
den am Ende korrekt zugeordneten Aktionen ins Gewicht fallen, mit mindestens
25 Prozentpunkten Abfall bezogen auf alle sieben Aktionen in jeder Serie.
Die gemeinsame Auswertung belegt keine kausale Abhängigkeit zwischen
Sicht, Motorik und Gedächtnis. Ein visueller Lerngewinn wird nur separat
über die Änderung gegenüber der eingefrorenen Kontrolle diskutiert.

Für jede Serie 4.000 gekreuzte Bootstrap-Ziehungen der vollständigen
Netzzeilen und Umgebungsspalten mit Zurücklegen, paarweise identisch
für alle Arme, mit `neural_scaling.fit_models.interval`. Die statistischen
Einheiten sind die beiden Seedachsen. Einzelne Sekunden, Zellen,
Aktionsentscheidungen und Prüfzeitpunkte bilden keine weiteren Replikate.
Die geringe Gruppenzahl begrenzt die Aussagekraft aller Intervalle.

## Konkretisierung vor der ersten Messung

Jeder ausgewählte Motorbefehl wirkt einen Takt später. Für Probe und
Lernerwerb zählt die Exposition nach dem abgeschlossenen sensorischen
Rücklauf. Eine am allerletzten Takt vor der Zwischenprobe ausgelöste
Aktion geht ab dem folgenden Takt in die Exposition ein. Für die
motorische Vielfalt zählen alle ausgegebenen Befehle. In shuffle ist
die physikalische Folge zu jedem Befehl eine neue gleichverteilte
Zufallswahl unter sieben Möglichkeiten. Bewertet wird die ursprüngliche
Zuordnung. Je Probe dokumentieren wir daher die Zahl der motorischen
Versuche, der tatsächlich erlebten visuellen Kacheländerungen je Identität
und der exakten Übereinstimmungen getrennt. Visuelle Proben verwenden
helle Kacheln auf dunklem Grund, vollständig mit 16 und verdeckt mit
12 der 16 Stellen. Die Bedingungen prüfen Erkennbarkeit der Kachel,
nicht die vollständige Abbildung der jeweiligen Szene.
