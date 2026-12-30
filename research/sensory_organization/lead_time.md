# Wenn die Frage vor beiden Zeichen kommt

Der Abstand von der Frage zum ersten Bild kann vom Abstand
zwischen den beiden Bildern abweichen. Bei dieser Änderung
gelingen in einer Einstellung **12 von 72 vollständigen Wechseln
auf geübten Paaren**. Bei zurückgehaltenen Paaren erreicht keine
der 49 Einstellungen einen vollständigen Wechsel.

[Ausgangsversuch](position.md) · [Varianten](lead_time.py) ·
[Motorantworten](results/lead.json.gz)

## Zeit und Verschaltung

Nach einem Fragebild erscheinen zwei weitere Bilder. Wir variieren
beide zeitlichen Abstände. Zu den gewöhnlichen 350 µs sensorischer
Leitung kommen bei der Hälfte der Eingänge je nach Zellgruppe die
Zeit bis zum ersten oder die Zeit bis zum zweiten Zeichen hinzu.
So können Impulse der Frage zeitgleich mit Impulsen der beiden
Zeichen eintreffen. Bei ungleichen Abständen verändert sich auch,
wie sich Impulse der beiden Zeichen überlagern. In diesem Versuch
ändern sich Zeitplan, Leitungsverzögerungen und Zeitpunkt der
äußeren Zielanregung gemeinsam.

Die folgende Auswahl verwendet zwei Hauptregionen und zwei
Zusatzregionen bei 0,38 Eingangsstärke auf den sechs neuen
Starts 29710 bis 29715. Alle Werte beziehen sich auf die
drei Übungsansichten. Für die strengste Spalte müssen beide
Antworten in beiden Reihenfolgen mit **beiden** Belegungen
der Frage stimmen.

| Frage bis Bild 1 | Bild 1 bis Bild 2 | Geübt, einzeln | Geübt, alle acht | Neues Paar, einzeln | Neues Paar, alle acht |
|---:|---:|---:|---:|---:|---:|
| 1,2 ms | 1,2 ms | 51,91 % | 0/72 | 27,43 % | 0/36 |
| 2,4 ms | 1,2 ms | 76,39 % | 8/72 | 39,58 % | 0/36 |
| 3,0 ms | 1,2 ms | 74,83 % | 12/72 | 40,97 % | 0/36 |
| 1,2 ms | 2,4 ms | 66,67 % | 3/72 | 43,06 % | 0/36 |

In der letzten Zeile sind trotz 43,06 % Einzelantworten auf neuen
Paaren erst **eine von 72** Vierergruppen mit einer festen
Fragenbelegung vollständig richtig. Auf den zuvor ungesehenen
Darstellungen dieser Paare sind nur 25,69 % der Einzelantworten
richtig. Die Auswahl der Zeitabstände erfolgte in derselben
offenen Serie. Die Werte taugen daher als Ausgangspunkt für
eine Folgeuntersuchung.

## Was ändert eine fehlende Frage?

Bei 0,34 Eingangsstärke und zweimal 1,2 ms Abstand lösen die
Zusatzregionen bei geübten Paaren und Ansichten 65,10 % der
Einzelfragen richtig. Auf Kopien derselben Netze ergeben sich
folgende Werte.

| Veränderung nur beim Abruf | Richtige Einzelantworten | Alle vier pro Belegung |
|---|---:|---:|
| Ohne Änderung | 65,10 % | 28/144 |
| Frage fehlt | 2,43 % | 0/144 |
| Nur Frage | 0,00 % | 0/144 |
| Frage und nur erstes Zeichen | 3,82 % | 0/144 |
| Frage und nur zweites Zeichen | 5,03 % | 0/144 |
| Abstand zur Frage um 200 µs verlängert | 43,75 % | 5/144 |
| Abstand zur Frage um 200 µs verkürzt | 47,57 % | 8/144 |

Das Entfernen eines Bildes reduziert auch die Zahl der Impulse.
Die Antwort reagiert zudem empfindlich auf zeitliche Verschiebungen
bei gleicher Impulszahl. Diese Befunde allein lassen offen, ob
das Netz eine übertragbare Bedeutung der Frage gelernt hat.
Im [nächsten Versuch](selection.py) kommen daher unvollständige
Folgen bereits beim Üben vor.

## Nachrechnen

Die 588 Simulationen benötigten mit fünf Prozessen rund 269 s
Wandzeit und 1.267 s CPU. Der zweite Zählweg bestätigt 780
Kennzahlen über 14.040 Gruppen einschließlich der wiederholten
Abfragen derselben Netze.

~~~sh
p=sensory_organization/results
python3 -B -m sensory_organization.lead_time "$p/lead.json.gz" > /tmp/lead.jsonl
python3 -B -m sensory_organization.audit_position "$p/lead.json.gz" /tmp/lead.jsonl
~~~

Eine erneute Simulation verwendet denselben [nativen Stand][native]
wie die Vorserie und einen neuen Archivpfad mit
`--binary target/release/examples/sensory_organization --folder /tmp/nerva-lead --jobs 5`.

[native]: https://github.com/SirGator/NERVA_Modell/tree/0358f104bf86b087af62afdffef0d4919e959e03/research/examples/sensory_organization
