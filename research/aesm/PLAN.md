# LR-0077 · AESM · Festlegung für die erste Messung

## Frage und Geltung

Erhöhen lokal veränderliche Kontakte und Laufzeiten den Neuerwerb
zeitlich getrennter neuronaler Antworten bei begrenztem Nachschub?
Wir testen diese Frage im zufällig verschalteten rekurrenten Gewebe.
Kein Eingang verfügt über einen vorgesehenen Ausgang oder eine
vorgegebene optimale Laufzeit. Lernen und Entwicklung erhalten nur
lokale Ereignisse. Weder Erfolg noch Zugehörigkeit zu einer Prüfmenge
oder Erkennungsmerkmale werden zurückgegeben. Zellzahl und Orte sind
in dieser ersten Studie innerhalb einer Sitzung fest.
Die ältere Vier-Zellen-Geometrie von LR-0075 wird nicht eingesetzt.

## Paarung und Einheiten

* Zwei vollständig getrennte synthetische Serien mit Netzstarts 1701–1706
  und 1801–1806, innerhalb der Serie gekreuzt mit Quellen 151–153 bzw.
  161–163. Je Quelle gleich viele X- und Y-Rezeptoren an verschiedenen
  zufälligen Zellen, je N/8. Beide Lernreihenfolgen sind durch die
  Parität des Netzstarts gleich häufig. Paare haben denselben Graphen,
  dieselben Eingangsstellen und denselben Ablauf. Technischer Vorlauf
  ausschließlich mit Starts 1601/1602 und Quellen 141/142.
* N=128 oder 256 bei festem Würfel [0,2]³. 20 % Hemmwahrscheinlichkeit,
  Eingangsgrad 8, keine Schleifen oder doppelten gerichteten Kanten.
  Lokal acht zufällig gezogene Kontakte aus den 16 nächsten Zellen.
  Gemischt werden die letzten beiden durch zwei zufällige Fernkontakte
  ab Länge 1,5 ersetzt. Die ersten sechs Kontakte bleiben gleich.
  Laufzeiten unabhängig von der Länge in sechs Stufen von 1 bis 3,5 ms,
  gleicher Zufallsstrom pro Ziel und Kontaktnummer. Gewicht 0,48,
  räumlicher Abfallparameter 5. Die Längen beeinflussen Amplitude und
  Ressourcenbedarf. Mehr Zellen ändern hier zugleich die Dichte.
* Schwelle 1, Membranzeit 4 ms, Sperrzeit 6 ms. Paarregel wie LR-0075.
  Verstellbare Laufzeiten in [1000,3500] µs, Schritt 100 µs, zwei
  Bestätigungen. Strukturelle Anpassung im Radius 0,9, Eingangsgrad
  höchstens 10, neuer Kontakt 1500 µs und Gewicht 0,4. Zwei
  Bestätigungen, Abbauschwelle 12 Fenster. Beide lokalen Zeitfenster
  3500 µs. Ressourceneinheiten sind Modellzahlen. Anfangs- und
  Maximalvorrat 64 pro Zelle. Knapp 20, moderat 29 pro Fenster, freie
  Bedingung ohne Deckel. Die Mechanismen begrenzen Änderungen. Eine
  elektrisch gemessene Antwort darf trotz Ressourcenmangel vorkommen.

## Ablauf

Ein Fenster dauert 32 ms. Ein Impuls von 1,6 an X liegt bei 1 ms,
der zweite an Y bei 3 ms oder umgekehrt. Nur in Lernfenstern kommt
ein unselektiver Hintergrund von 0,20 bei 4,2 ms an **alle** Zellen.
Eine Sitzung besteht aus 16 Fenstern der ersten Richtung A, zwei leeren,
16 der zweiten Richtung B, acht leeren und acht weiteren Fenstern mit
gleichzeitigen X- und Y-Impulsen bei 1 ms und gleichem Hintergrund.
Die letzten acht Fenster sind eine Störung der zeitlichen Struktur.
Alle 50 Fenster entwickeln denselben Zustand fort.

Getrennte Diagnosezweige prüfen unmittelbar vor A, nach A, vor B,
nach B, nach der langen Ruhe und nach der Störung beide Richtungen
ohne Hintergrund. Zusätzliche Zweige entfernen jedes vierte Eingangssignal
beider Gruppen. Es werden nur die aktiven Zellen außerhalb der
Eingangsmenge im gesamten Fenster ausgewertet. Zeit bis zum ersten
solchen Spike, Stille und Sättigung (≥90 %) werden zusätzlich protokolliert.
In Diagnosezweigen sind Lernen und Entwicklung ausgeschaltet. Weder
ihre Kosten noch ihre späteren Zustände gehen in den Lernverlauf ein.

## Varianten

Pro N und Kontaktgeometrie das vollständige Kreuz von fester oder
veränderlicher Struktur mit fester oder veränderlicher Laufzeit und
mit freiem, moderatem oder knappem Nachschub bei aktiver STDP.
Zusätzlich im moderaten Budget alle Änderungen aus, nur Struktur
und Laufzeiten ohne STDP, alle Änderungen ohne Hintergrund sowie
alle Änderungen bei zweimaligem Training von A. Die letzte Variante
enthält im zweiten Block keinen B-Reiz. A und B werden dennoch wie
in den anderen Varianten geprüft.

## Messung und Kriterien

Für jede Zelle bedeutet Selektivität für A eine Entladung bei A und
keine bei B, analog für B, ohne Zeitdekodierung. Ein neuer A-Fall ist
anfangs bei beiden Folgen stumm und nach A sowie vor B A-selektiv.
Ein neuer B-Fall ist anfangs, nach A und vor B bei beiden Folgen stumm
und nach B B-selektiv. Gehaltene A-Fälle bleiben nach B, nach der Ruhe
und nach der Störung A-selektiv. Für B gelten ebenfalls die beiden
letzten Nachweise. Ein robuster Fall muss zusätzlich nach der Störung
auch bei 25 % Eingangsausfall in derselben Richtung selektiv bleiben.
Die Zellidentität bleibt in allen Schnitten fest.

* Primär N=256, gemischte Geometrie, moderates Budget. Anteil der
  Sitzungen mit mindestens einer robusten A- und einer robusten B-Zelle.
  Vergleich aller Änderungen mit ausschließlich STDP. Ein Vorteil
  erfordert in beiden Serien mindestens zehn Prozentpunkte Zuwachs,
  positive untere 95%-Grenze und dieselbe Richtung gegenüber dem
  eingefrorenen Arm und der Wiederholung von A. Für einen Vorteil pro
  Ressource muss zudem die Zahl der robusten A- und B-Zellen, gewertet
  als Minimum je Sitzung, je Million angeforderter Einheiten steigen.
* Gekreuzter Bootstrap wie bei LR-0074 mit 4000 gemeinsamen Ziehungen
  über Netz- und Reizachse, Seed 7406. Gehaltene Identitäten relativ
  zu neu erworbenen, ohne Nenner undefiniert. Anforderung und gedeckter
  Verbrauch getrennt. Zusätzlich Anteil stummer und gesättigter Proben,
  erste Antwortzeit und Änderungen dieser Maße gegenüber dem Anfang.
* Explorativ alle weiteren Kontraste. Zahl, Länge und Laufzeit aktiver
  Kontakte und Überleben der ursprünglichen Fernkontakte bei gleicher
  Kennung und gleichen Endpunkten. Ein aktiver Kontakt beweist keine
  funktionale Übertragung. Keine Deutung des Kontakts als optimale Route.
* Ergänzung für N=256 gemischt. Archiv der vier Debian-Familien 71–74
  aus LR-0074 mit neuen Netzstarts 1901–1906. Die ersten zwei Grundbilder
  je Familie bilden X und Y, zusätzlich nach der Störung die beiden
  zugehörigen Zoomaufnahmen. Startprojektion auf 64 Stellen wie in
  LR-0074 mit der dort kalibrierten Dosis 0,3305686925982451, unverändert
  während des Laufs. Alle Varianten außer den drei Sonderkontrollen
  ohne STDP bei aktiver Entwicklung, ohne Hintergrund und zweimal A.
  Die Reize sind archiviert. Diese Zusatzprüfung ist keine neue
  unabhängige Debian-Aufnahme oder semantische Erkennungsaufgabe.

### Ergänzender Schutzvergleich vor den Messungen

Für die primäre synthetische Geometrie werden zusätzlich alle Änderungen
mit Schutz gegen Abbau sowie mit Schutz gegen Abbau und Änderung von
Gewicht und Laufzeit verglichen. Zeitfenster 3500 µs, zwei Bestätigungen,
Haltedauer 16 Fenster. Vergleich jeweils mit ungeschützter Entwicklung
bei gleichem Nachschub 29. Diese Analyse ist explorativ.

### Technische Korrektur vor der ersten Aktivitätsmessung

Die reine Prüfung der Ortskoordinaten ergab für mehrere zentrale
Zielzellen weniger als zwei mögliche Partner im Abstand ≥1,5. Bei
N=128 und Start 1706 betrifft es drei Zellen, bei N=256 und diesem
Start eine. Deshalb gilt in **allen** Armen und Auswertungen für
Fernkontakte der Mindestabstand **1,4**. Es werden weder Zielzellen
noch Seeds ausgeschlossen. Die Zahl der fernen Kontaktplätze, der
Grad und die Zufallsströme bleiben gleich. Diese Korrektur verwendet
nur die Geometrie vor der Simulation.
