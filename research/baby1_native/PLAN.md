# Baby-1 · Kleiner nativer Debian-Folgeversuch

Zwischen dem physischen Bildschirm und den Motorpopulationen
liegt ein gemeinsamer Graph. Ein 8×8-Rezeptorraster wandelt
lokale RGB-Kontraste in amplitudenfeste Pulse mit variabler
Latenz um. Es verwendet keine texterkennenden oder
aufgabenbezogenen Merkmale. Das aktuelle Bild ist der einzige
Eingang des Modells. Die vorherige Handlung kann das nächste
Bild physisch verändern.

Der sensorische Teil verwendet das Relay aus LR-0090-B mit
der einheitlichen Empfängerschwelle 0,73. Feste Kontaktpaare
erreichen 256 zusätzliche Assoziationszellen. Deren
rekurrente Verschaltung folgt der dichten Startform aus den
Kontextversuchen. Verbindungen aus dem Empfängerbereich,
innerhalb des Assoziationsgewebes und zu den Motorzellen
lernen lokal per Pair-STDP. Sie erhalten keine Zielaktionen
und keine Bewertungsdaten. Das gewählte Motorkommando wird
auch nicht als Stimulus eingespeist. Kontext kann im
Graphzustand und in den plastischen Kontakten bestehen.

Sieben Motorgruppen haben je vier erregende Zellen und eine
hemmende Zelle. Die letztere hemmt die konkurrierenden
Gruppen. Jedes Kommando ist einem festen physischen
Ausgang zugeordnet. Die erste Gruppe mit zwei verschiedenen
aktiven Zellen löst ihre Aktion aus. Bei Gleichstand oder
ausbleibender Aktivität wartet der Gast. Die Zuordnung gilt
unabhängig von der Startdarstellung.

## Protokoll und Messung

Ein technischer Vorlauf auf zufällig erzeugten, farbigen
8×8-Rastern prüft, ob physische Reize den Assoziations- und
Motorbereich erreichen. Darin gibt es keine Zielaktionen.
Die endgültige Konfiguration wird vor dem Gastlauf
festgehalten.

Zwei neue Netzstarts werden mit Farb- und Formzustand sowie
den Armen plastisch, eingefroren und zufällig gekreuzt.
Jede Kombination beginnt in einem frischen, netzlosen
Debian-Gast. Alle zwölf Sitzungen haben 96 Schritte und
einen Modellneustart nach Schritt 48. Das Modell
verarbeitet 24 ms simulierte Zeit je Bild. Der Gast
läuft während des Modellneustarts weiter. Die Reizfolge
danach ist die tatsächlich durch die Aktionen entstandene
Folge. Keine Ausgaben werden während der Sitzung aus
einer Aufzeichnung eingesetzt.

Der Zufallsarm benutzt den gleichen eingefrorenen Graphen.
Anstelle des Motorreadouts wird aus acht möglichen
Aktionen einschließlich Warten eine gleichverteilte
Kontrollaktion aus einem separaten, deterministischen
Zufallszustand gewählt. Beide anderen Arme wenden dieselbe
Motorregel an.

Primär zählt die Zahl physisch wirksamer Tasten und
Kachelaktionen mit sichtbarer Folge je Sitzung. Damit
der plastische Arm einen vorläufigen Vorteil zeigt, muss
er in mindestens drei der vier gepaarten Sitzungen
gegenüber jeder der beiden Kontrollen strikt mehr solcher
Wirkungen erreichen. Zusätzlich erfassen wir sichtbare
Änderungen, Leerlauf, die Zahl verschiedener Aktionstypen,
Verschaltungs- und Lernereignisse je Schritt sowie die
Unterschiede der tatsächlichen Regionalspikes. Ein
technischer Erfolg verlangt eine lückenlose Aktions-Bild-
Kette, bytegleiche Startbilder je Kontext, Quittungen für
Tastendrücke und Klicks und exakte native Wiederholung.
Exploration und erlernter Kontextwechsel benötigen
zusätzliche Prüfungen.

Wie in [LR-0090-F](../context_desktop_loop/PLAN.md) wird
das erste tatsächlich sichtbare Aktionsresultat ab
Schritt 12 einmal mit dem vorigen Bild verglichen. Dazu
erhalten zwei verworfene Kopien desselben Zustands entweder
das echte Folgebild oder das vorige Bild. Ihre Ausgaben
wirken auf keinen Gast. So lässt sich der Beitrag der
visuellen Rückmeldung zu zugeordneten Spikes und Aktionen
separat messen.
