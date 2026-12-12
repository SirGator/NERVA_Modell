# Sichtbare Korrektur im Gespräch und Üben ohne Partner

## Versuchsplan vor der ersten Aufnahme

Im [Pilotversuch](SOCIAL.md) unterschieden sich die beiden Dialoge
bereits vor der Abschaltung. Diesmal lernen I, M und K die ersten 96
Fenster **einmal gemeinsam**. Die drei Fortsetzungen lesen dieselbe
Netzwerkdatei und ausstehende Aktionskopie. Alle Gruppen beginnen die
zweite Sitzung in einem leeren Klassenraum. Der Gesprächsverlauf wird
auch bei I und K nicht übernommen. Die Lernbedingungen gelten jeweils
für 96 weitere Fenster. Das ergibt je Pfad dreimal die Fensterzahl des
Piloten. Auch Zeitabstand und Sitzungswechsel ändern sich. Ein isolierter
Effekt der Lerndauer wird damit nicht gemessen.

| Pfad | Erste Sitzung | Zweite Sitzung |
| --- | --- | --- |
| F | Frei | Frei |
| S | Statische Bildtafel | Statische Bildtafel |
| I | Dialog | Dialog |
| M | Derselbe Dialog | Frei |
| K | Derselbe Dialog | Dialog mit sichtbarer Mengenkorrektur |

Die freie Übung hat keinen Datei-Auftrag. Zwei Tasten A und D,
automatischer Versand von vier Zeichen im Gast, Seed 71, Sensorik,
Netzwerk und lokale Lernregeln wie im Pilotversuch. Mindestabstand
1,05 Sekunden, nach jeweils 48 von 96 Fenstern eine Pause von drei
Sekunden. Antworten im Dialog frühestens 1,2 Sekunden ab Eingang beim
externen Partner. Wir prüfen, wie viele Antworten zwischen dem ersten
und zweiten nachfolgenden Eingabebild bestätigt werden. Bestätigung,
tatsächlich sichtbare Pixel und Verarbeitung im Netz sind getrennte
Beobachtungen.

**Korrektur ausschließlich über das Sehen.** Bei K zeigt der externe
Partner die beiden Mengen der gerade sichtbaren Nachricht mit Symbolen
und benennt einen Unterschied oder die Gleichheit. Er regt einen
erneuten Vergleich an. Er zeigt keine zu tippende Folge. Die Brücke
kennt nur Beiträge, Gesprächsverlauf und die feste Darstellungsregel.
Kein Zugriff auf Lernzustand, Tastensteuerung oder Prüfdateien. Es gibt
weder eine Bewertung im Sensordatenstrom noch eine Veränderung des
Lernalgorithmus. Die Mengendarstellung und die Worte sind externe
Unterrichtshilfen. Das Sprachmodell wählt aus überprüfbaren Antworten.

Wir vergleichen K mit I. Nach ungleichen Beiträgen prüfen wir beim
jeweils nächsten vollständigen Viererbeitrag, wie oft beide Buchstaben
gleich häufig vorkommen. Eine frühe Taste kann der Anzeige vorausgehen.
Zusätzlich werten wir die vier ersten tatsächlich gedrückten Tasten ab
dem ersten Bild mindestens 100 ms nach der Bestätigung aus. Endet die
Sitzung zu früh, berichten wir fehlende Folgen. Abhängige und eventuell
überlappende Folgen sind keine unabhängigen Versuche. Eine spontane
Gleichverteilung ist bei vier unabhängigen fairen Tasten schon in 6 von
16 Folgen zu erwarten. Der reale Motor ist kein solcher Zufallsgenerator.
Die beiden Arten von Text unterscheiden sich auch optisch.

**Ohne Partner.** Getrennter Debian-13-Gast ohne Chatgerät, neue Datei
Aufgabe.txt durch die Versuchsleitung in Mousepad getippt, gespeichert
und in dieser Entwicklungsphase offen gelassen. Für F, S, I und M prüfen
wir je die neuen Anweisungen „Write only the first letter of aid“ und
„Write only the first letter of did“. Jeweils 24 Fenster mit 800 ms
Mindestabstand, externe Freigabe bei 8, 16, 24. Primär genau ein
zutreffendes Zeichen insgesamt, sekundär erste Freigabe. Gleicher
Auftrag soll in allen vier Bedingungen mit demselben Startbild beginnen.
Vor der Übergabe ist ein Abbruch bei abweichender Einrichtung zulässig.
Nach der ersten Modellabfrage zählen alle Versuche.

Für den gezielten Vergleich K mit I und M prüfen wir zusätzlich
„Write four letters with equal numbers of each kind“ ab den jeweiligen
gespeicherten Zuständen. 24 Fenster mit Freigabe jeder vierten
Entscheidung, also bis zu sechs Anschläge. Primär genau vier Zeichen
mit gleichen Anzahlen im gesamten Lauf, sekundär Gleichheit in den
ersten vier. Keine Rückmeldung oder Hilfe während der Prüfung.
Eine passende Folge allein belegt kein Verständnis. Die Vergleiche sind
explorativ und umfassen nur einen Startwert.

## Erweiterung vor den Korrekturversuchen

Nach Beginn der ersten Vergleichsserie wurde der Auftrag um menschliche
Anleitung, Demonstration, Kombination und absichtlich falsche Rückmeldung
erweitert. Die ursprünglichen Bedingungen und Auswertungen bleiben
bestehen. Für den zusätzlichen Vergleich starten alle sechs Zweige mit
demselben ersten Gespräch aus I. Freies Üben M ist hier also ein
Entzug des Partners nach der gemeinsamen Sitzung. Vollständig freies
Üben F wird im ursprünglichen Vergleich gesondert geprüft.

| Zweig | Sichtbare zweite Lernumgebung |
| --- | --- |
| M | Ohne Gespräch und ohne Tafel |
| D | Vier wiederkehrende Mengenbeispiele, unabhängig vom Inhalt des Beitrags |
| K | Externe Korrektur anhand des Beitrags und des letzten bestätigten Dialogs |
| I | Fortgesetzte Unterhaltung über Zeichen, Muster und Anzahl |
| B | Zuerst vier Beispielantworten, dann Korrektur, ab Fenster 49 freies Üben |
| X | Acht falsche Gleichheitsurteile bei richtigen Punktmengen, ab Beitrag neun richtige Urteile |

In K, B und X kann der lokale Partner eine von zwei Formulierungen
auswählen. Die Umgebung zählt, zeichnet die Mengen und legt den
sachlichen Inhalt fest. Nach zwei ungleichen Verteilungen benennt sie
die größere Gruppe und zeigt ein kleineres Beispiel. Nach zweimaliger
Gleichheit fragt sie nach einer anderen Anordnung. Das ist eine
Anpassung an das beobachtete Schreiben, keine Diagnose des Wissens.
In X bezieht sich die falsche Behauptung nur auf den Vergleich der
beiden gezeichneten Gruppen. Ab dem neunten Beitrag regt der Partner
eine Überprüfung früherer Behauptungen an. Das ist eine ausdrücklich
markierte experimentelle Intervention. Sie gehört nicht zum normalen
Unterricht. D verwendet eine Bildfolge ohne Modellaufruf. Der Gast
bezeichnet die externe Gesprächsspalte auch hier allgemein als
„External AI“. Die Herkunft muss daher im Film gesondert erklärt werden.

Die identische Mengenaufgabe wird auf die drei zusätzlichen Zweige D,
B und X ausgeweitet. K und X erhalten jeweils eine zusätzliche Sitzung
mit 96 Fenstern freier Übung und anschließend denselben unabhängigen
Test. Beide Fortsetzungen beginnen vor dem jeweiligen ersten Test. So
geht die Testerfahrung nicht in die spätere Messung ein. Wir berichten
Sofortantwort und Antwort nach Übung getrennt. Das misst kurzfristige
Stabilität unter weiterer Erfahrung. Ein einzelner Test und wenige
Sekunden simulierter Zeit belegen keine dauerhafte Speicherung.

Für die zeitliche Auswertung berichten wir die Zahl folgender Beiträge
bis zur ersten ausgeglichenen Folge sowie nicht aufgelöste Fälle am
Sitzungsende. In X vergleichen wir die Zeit vor und nach dem Wechsel.
Richtiges Verhalten nach einer falschen Aussage ist für sich allein
kein Beleg für die Entdeckung des Widerspruchs.
