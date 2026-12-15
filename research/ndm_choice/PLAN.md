# LR-0086 · Vorabplan zur Handlungsauswahl

Ausgangsstände b5db502 (Modell), 6080dca (Kern), 5e7a9db (Mathematik).
Das Beispiel ndm1 bezeichnet den Versuchsaufbau zur Auswahl im 256er Netz.
Die Massentreppe wird separat untersucht. Ein Schritt entspricht weiterhin 100 ms Modellzeit.

## Mechanismus und Abgrenzung

Eine Kopie aktiviert am betroffenen Motorpol die früher mit dieser Kopie
gemeinsam aktiven Rezeptorspuren. Vor der Rückkehr eines neuen Bildes
steht für jeden lokalen Kontakt eine Erwartung q bereit. Die
Rezeptoranregung x ist der ohnehin projizierte Strom geteilt durch 1,95.
Bei Kopie folgt q um 1/8 der Differenz, sonst bleibt q erhalten.
Getrennte Annahme für den Strom vor dieser Aktualisierung. Positive
und negative Differenzen summieren sich je Pol und sättigen als
s/(1+s). Fehlende Anteile hemmen, zusätzliche erregen schwächer.
Die motorische Adaptation fällt pro Takt auf 3/4 und steigt bei Kopie um eins.
Der Strom beeinflusst Membranpotentiale. Auswertung, Kantenstatus,
Bildhash, Bildschirmposition, Programme und Wahlmöglichkeiten bleiben außen.
Keine Verhaltensgarantie aus dem Vorzeichen eines Stroms.

Eine technische Kalibrierung ist auf 86000 × 8600 begrenzt. Die Wahl der
Stärken und der Abtastung wird vor der ersten Serie protokolliert.
Motorische Ausgänge, Wachstum, Stabilisierung und vollständige
Rezeptorprojektion bleiben im gemeinsamen Rust-Graphen aktiv.

## Zwei getrennte Serien

Je vier Graphen mal drei Reizbelegungen. Serie I 86101–104 × 8611–13,
Serie II 86201–86204 × 8621–23. Jede Sitzung dauert
600 Takte. Varianten mit identischer Initialisierung je Paar.

* joint mit allen Wirkungen
* adapt mit Ermüdung allein zusätzlich zum LR-0085-Gewebe
* frozen mit festen Gewichten, festem q und weiterhin schneller Adaptation
* random mit zufälliger, gleichverteilter Wahl der sieben Ausgaben und
  Rückkopplung der tatsächlich gewählten Ausgabe
* base als unveränderte LR-0085-Entscheidung
* blind mit lernendem Gewebe, Adaptation und sensorischer Neuheit,
  Erwartung q auf null festgehalten

Jeder Kanal kippt bei Ausführung eines von sieben zufällig zugewiesenen
4×4-Feldern. Erst 200 Schritte frei. Takte 201 bis 400 blockieren zwei
aus dem Familienseed bestimmte Kanäle. Ab 401 werden beide freigegeben
und zwei andere blockiert. Kurzzeitige Bildgleichheit hat keine
Sonderbedeutung im Gewebe. Die eingehende Wirkung gehört jeweils zur
vorherigen Aktion. Zu Beginn und nach je 200 Takten erfassen getrennte
inaktive Prüfforks die LR-0085-Zielantwort und einen Kopieschnitt.

Primär Anteil wirkungslos abgegebener blockierter Befehle je 400 Takte
(keine Nenneränderung durch Warten). Erfolg nur bei Reduktion um mindestens
3 Prozentpunkte gegenüber adapt, frozen und random in beiden Serien und
gepaartem 95%-Intervall jeweils unter null, bei mindestens 90 % ausgeführten
Aktionen, ohne Verlust von mehr als 5 Prozentpunkten beim Erhalt gegenüber
adapt. Zweifaches Resampling mit Zurücklegen in den gekreuzten
Graph- und Belegungsachsen, 10000 Ziehungen. Kleine Clusterzahlen.
Sekundär Anzahl verschiedener erreichter Bitmuster je 200-Takt-Abschnitt,
Wiederholungen, Wiederverwendung freigegebener Kanäle, Zeit bis zur
nächsten anderen wirksamen Handlung (bei Phasenende rechtszensiert),
Stille, Sättigung, Wachstum, Gewichtsmeldungen. Erhalt nur bei negativem
Starttest, Exposition vor dem ersten Treffer, Erfolg bei 200, 400 und
600, jeweils ohne entsprechenden Schnitterfolg. Leere Nenner offen lassen.

## Eingriff bei gleichem Zustand

In joint nach jedem zehnten Takt von 100 bis 590 mit anhängiger
Aktion. Auf verworfenen Kopien mit identischem Vorgänger je ein
Folgebild mit passender, ausbleibender oder zyklisch verschobener
Wirkung. Jede Variante zusätzlich mit abgetrennter Erwartung (q=0)
bei sonst identischen Werten. Berichte Wahlwechsel und Wiederholung
je Sitzung und Bedingung, auch ohne Erfolg im Primärtest. Ein extern
erzeugtes identisches Folgebild bleibt von einer eigenen Folge
ununterscheidbar. Ein geänderter Folgebefehl beweist keine Planung.

## Isolierter Desktop

Getrenntes Experiment, siehe ../baby0/. Technischer Start, danach
ein 24-Stunden-Versuch mit 864000 Schritten, 86010 × 8610, joint.
Hostzeit gesondert messen. Frozen und random mit denselben Seeds
in eigenen Gästen als reale geschlossene Kontrollen, mindestens über
die ersten 600 Takte. Nur gleich lange Abschnitte vergleichen.
Verschiedene tatsächlich betätigte Funktionen und physische Randversuche
getrennt von Bildwechseln ausweisen. Keine Validierungsbehauptung aus
einem einzigen Start. Keine freie Vernetzung oder externe Kommunikation.

## Festlegung nach Techniklauf 86000 × 8600, vor Serie I

Die letzte motorische Entladung im Fenster reagierte im gemeinsamen
Pilot bei nur 3 von 50 ausgelassenen Wirkungen anders als bei q=0.
Vorgezogen auf den ersten Impuls nach 2501 µs waren es 5 von 50.
Der Test mit einer langsam auslaufenden Komponente ergab 73 Takte
ohne Bildwirkung unter 400 gegenüber 110 ohne diese Komponente,
jeweils einschließlich Warten. Dieser einzelne Belegungsfall war
Auswahlhilfe und bleibt aus allen Effektschätzungen ausgeschlossen.

Ab jetzt erste Entladung nach 2501 µs, bei simultanen Konkurrenten
Pause. base bleibt wie in LR-0085. Zusätzliche Kontrollen early
(allein Frühabtastung) und short (joint ohne Nachwirkung).
Der lokale Strom bei 2501 µs beträgt
−0,12 a' − 0,85 S(fehlend) + 0,24 S(neu) − 1,6 z'.
Nur joint hat z' = 7/8 z + S(fehlend)/8. Ohne Kopie sind beide
sensorischen Summen null. Alle Arme verwenden den gleichen Motorantrieb.
Bei jedem Fork zusätzlich zur Nullsetzung die Rezeptorindizes der
Erwartung um 121 rotieren. Die bestehende z-Spur bleibt für alle
drei Eingriffe gleich. Ein Vergleich allein mit null kann bloße
Stromhöhe und Kontaktidentität verwechseln.

Zusätzlich zum Zeitnenner auch Blockaden je aktiver Ausgabe verlangen
(gleiche Richtung gegenüber allen drei primären Referenzen).
Aktivitätsgrenze je Sitzung im 400-Takt-Test, Erhalt gepoolt je Serie
als retained/acquired, leere Nenner lassen das Kriterium offen.
Die beiden Serien laufen ohne dazwischenliegende Änderungen.
