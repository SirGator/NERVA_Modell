# Gemeinsame Messung am laufenden visuellen Modell

Das Objektlabor, die Python-Synthese und der erfolgreiche A/D-Transfer
sind hybride Kontrollen. Die Millionenzellprobe zeigte eine einseitige
Tastenausgabe. Am freien Desktop dominierte die Rücktaste. Wir prüfen
deshalb zuerst, ob sich das Verhalten des bestehenden rekurrenten Netzes
zwischen verschiedenen sichtbaren Umgebungen unterscheidet und welche
Signale überhaupt an der Motorik ankommen.

## Vor dem ersten Lauf

* Ein Hostprozess, ein unverändertes Netz über alle Phasen. Der Gast
  bootet Debian Live ohne Netz und ohne gemeinsame Verzeichnisse.
  Ein eigener Snapshot erlaubt wiederholte Starts. Die Kamera liest
  ausschließlich die gesamte RGB-Fläche. Ausgeführte Modellaktionen
  lösen die vorhandenen Aktionskopien aus.
* Die Versuchsperson ist das Modell. Die Versuchsleitung öffnet per QMP
  Thunar und einen Texteditor. Diese externen Aktionen stehen gesondert
  im Protokoll und werden nie dem Modell zugerechnet. Keine Objekt-,
  Ziel- oder Phasenmarkierung gelangt in den Lernstrom.
* Direkte Messungen betreffen Spikezeiten, Aktivität der Eingabe,
  der räumlichen Teilgebiete, der Motorik und Aktionskopien,
  gerichtete Ankünfte, lokale Gewichtsänderungen, Homöostase und
  Kantenbildung oder -abbau. Ein räumlicher Teilbereich ist zunächst
  eine Messgruppe. Auch eine hohe Korrelation belegt keine Funktion.
* Prüfe die passive Beobachtung mit identischen Eingaben und vollständigem
  Zustandsvergleich gegen den ursprünglichen Modellschritt. Prüfe ebenso
  das Fortsetzen aus dem gespeicherten Eingabeverlauf. Das ist eine
  Aussage über den Zeitverlauf der Simulation. Der reale Gast hat eine
  eigene Uhr und kann auf variierende Laufzeit reagieren.
* Gegenproben mit identischen Bildern, abgeschalteter Plastizität,
  getrennter Rückkopplung, anderen Seeds und einem unabhängigen
  Zufallsvergleich. Vergleiche Aktionsvielfalt, Auslassungen, Änderungen
  der Motorentscheidung gegenüber der Ausgangsdynamik und Reaktionen
  auf identische Wiederholungen. Höhere Aktivität oder häufigeres Tippen
  gelten für sich genommen nicht als Nachweis eines Fähigkeitserwerbs.
* Originale Messungen, verlustfreie Eingaben, Zustandsprotokolle und
  Filme bleiben im privaten Messverzeichnis. Die Oberfläche liest nur.
  Zeitliche Glättung ist im Grundversuch ausgeschaltet.

## Gegenproben vor der regionalen Intervention

* Neuer geschlossener Lauf mit Zeiger statt kurzer Tastenimpulse.
  Reihenfolge Ristretto, Mousepad, Thunar. 120 Fenster pro Anwendung,
  Seed 43, gleiche RGB-Messung, 256 interne Zellen, Zustandsvergleich.
  Richtungskanäle bewegen den Zeiger, Enter und Escape klicken,
  Rücktaste scrollt. Für das absolute QEMU-Gerät Start in der Mitte
  und Schritte von 1/32 der Bildschirmachse. Keine Objektkoordinaten.
  Prüfe am Gastbild, welche Programme tatsächlich starten. Ein Fehlschlag
  wird als solcher dokumentiert.
* Visueller Kontrast im unveränderten Modell. Ausgangslauf mit Seed 42,
  gleiche Bild- und Aktionseingaben auch für Seeds 43 und 44. Nach
  0, 180, 360 und 540 Schritten identische Kopien einfrieren. Dieselben
  drei realen Bildreize aus der Mitte der ersten beiden Phasen des
  Ausgangslaufs und der ersten Phase des Zeigerlaufs verwenden.
  Pro Reiz vier Fenster ohne neue externe Aktionskopien bei erhaltener
  interner Rückkopplung. Kein Zurückschreiben in den laufenden Versuch.
* Vergleiche die Sequenzen der Motorzählungen und entschlüsselten
  Aktionen. Reagiert das Netz auf einen Bildwechsel? Unterscheidet es
  die Bilder schon vor der Erfahrung? Wieviel bleibt am Ausgang sichtbar?
  Scheinblockade und vollständige Trennung des visuellen Eingangs als
  Kontrollen. Je Oktant alle ausgehenden Kernkanten sperren, außerdem
  möglichst viele mit gleichem Ziel und gleicher Ausgangspolarität wie
  Vergleichskanten aus anderen Oktanten paaren und die Hälften einzeln
  sperren. Gewichte und Laufzeiten bleiben mögliche Störgrößen.
* Zähle für jedes ungeordnete Bildpaar getrennt verlorene und neu
  entstehende Unterschiede. Eine bloße Änderung der Grundaktivität reicht
  nicht. Die drei Bilder und vier Zeitpunkte sind wiederholte Messungen
  und keine unabhängigen Stichproben. Die Vorhersage ist ein Verlust
  wenigstens eines Kontrasts, der mit einer gepaarten Vergleichssperre
  erhalten bleibt. Zur Spezialisierung wären unabhängige Replikationen
  und eine funktionale Aufgabe erforderlich.

## Größenvergleich nach der ersten Blockade

Der reine Verschiedenheitstest ist bereits bei Schritt 0 gesättigt.
Eine strengere Folgefrage betrifft die Stabilität gegenüber einem zweiten
Bild derselben Anwendung. Für jedes der drei mittleren Bilder verwenden
wir zusätzlich die Messung 25 Fenster später. Die Reize sind nur in
der Auswertung gepaart. Aus demselben eingefrorenen Zustand wird jedes
Bild vier Fenster lang einzeln präsentiert. Alle Belichtungen vor dem
Einfrieren bleiben in beiden Armen identisch.

* Für jedes der sechs Bilder muss die Antwort näher bei seinem Partner
  liegen als bei beiden fremden Bildern der anderen Hälfte. Gleichstand
  zählt als Fehlschlag. Primärmaß ist die Hamming-Distanz der vier
  dekodierten Aktionen, zusätzlich die L1-Distanz der Motorzählungen.
  Wir berichten auch Unterschiede ohne visuellen Eingang. Keine
  Trainingsrückmeldung, keine Einteilung innerhalb des Modells.
* 64, 256, 1.024 Kernzellen, 8×8 oder 16×16 RGB, Ausgradparameter 4,
  Seeds 42–44, jeweils ab Initialisierung plastisch oder statisch.
  Dazu bei 256 Zellen und 16×16 RGB der Ausgrad 2 bzw. 8 und ein
  Vergleich der räumlichen Architektur bei Ausgrad 4. Gleiche
  Bildhistorie aus dem Tastaturlauf, Auswertung bei 0, 180, 360, 540
  Fenstern. Größen und Kontrollkombinationen einzeln ausweisen.
* Bei einem belastbaren Effekt soll die Aktionstrennung nach Erfahrung
  gegenüber der statischen Kontrolle über mehrere Seeds konsistent
  steigen. Die drei Bilderpaare liegen teils in der Exposition. Sie
  trennen auch Helligkeit und Fensterbelegung. Der Test kann weder
  abstraktes Programmverständnis noch einen Intelligenzsprung belegen.

**Protokolländerung vor dem zweiten Start.** Das Modell erlaubt
Ausgradparameter von 4 bis 16. Die sechs Ansätze mit 2 wurden vor dem
ersten Modellschritt abgewiesen. Die erste Serie bleibt separat erhalten.
Der vollständige zweite Satz verwendet 4, 8 und 16. Die Ausgangsfrage,
die Bilder, alle übrigen Konfigurationen und die Messregeln bleiben
unverändert. Für die gültigen Wiederholungen prüfen wir die Messprotokolle
auf Übereinstimmung. Der Eingabeparser des Live-Laufs prüft die Grenze
jetzt vor dem Erstellen des Aufnahmeordners.

**Zusatzkontrolle nach der Laufzeitdiagnose.** Das Profil
`hippocampal` aktiviert in der automatischen Einstellung neben der
räumlichen Struktur auch die Drei-Faktor-Regel. Die chemische
Modulation ist in beiden Profilen aus. Für einen getrennten
Vergleich setzen wir bei 256 Zellen, 16×16 RGB und Ausgrad 4
in beiden Profilen ausdrücklich Paar-STDP. Alle drei Seeds,
beide Plastizitätszustände, Bildfolgen und Messpunkte bleiben gleich.
Die ursprüngliche Serie wird separat geführt. Das Profil verändert
auch elektrische Parameter, daher isoliert selbst der Zusatzvergleich
keinen reinen Abstandseffekt.

## Messprobe mit einer Million Kernzellen

Bisher erlaubte die verteilte Projektion nur A/D. Bei sieben
Navigationskanälen testen wir die in Lean geprüfte gleich große
Aufteilung ohne gemeinsame Quellen. Die visuelle Projektion deckt
alle Kernzellen ab. Der Abstandsfaktor und die Bedingung für den
Kantenabbau gehören wie bisher zum verteilten Profil.

* Thunar im isolierten Gast, Seed 42, 16×16 RGB, Ausgrad 4,
  laufende Plastizität und motorische Rückkopplung, zwölf
  aufeinanderfolgende Messfenster. Nur der Programmstart ist extern.
  Der Vergleich bei 256 Kernzellen verwendet dieselben Einstellungen.
  Ein zusätzlicher Durchlauf ohne Beobachter verwendet die gespeicherten
  Eingaben und ausgeführten Aktionen. Verglichen werden Zählungen und
  Tasten. Er ersetzt keinen vollständigen internen Zustandsvergleich.
* Prüfe die aktivierten Kernzellen pro Fenster, den tatsächlichen
  Empfang der Motoren und den Anteil eindeutiger Maxima. Ein Kontakt
  allein belegt keinen empfangenen Impuls. Unterscheide bei Inaktivität
  zwischen mangelndem Antrieb und Gleichständen. Die kurze Probe ist
  ein Funktionstest der Signalübertragung und der Kosten der Beobachtung.
  Zwölf Fenster liefern keinen Test auf erlernte Navigation.
* Alle Populationssummen bleiben erhalten. Bei großen Netzen werden die
  Einzelzellen getrennt aus Bildkanälen und Kern abgetastet. Alle Motoren
  und Kopiezellen bleiben in der Stichprobe. Einzelspikes werden für
  diese Auswahl bis zur Ereignisgrenze gespeichert. Das ist bei den
  Messwerten kenntlich zu machen.

## Engpass nach der verteilten Projektion

Im kleinen Vorversuch feuerten alle sieben Kanäle in sieben der zwölf
Fenster je fünfmal. Bei 50 ms und einer Refraktärzeit von 10 ms ist
das die Obergrenze. Zwei solche Kanäle erzwingen Ruhe. Auch die ersten
beiden Fenster bei einer Million zeigen Gleichstände. Das prüft
`CheckMillion.lean` für die zeitliche Obergrenze und den Decoder getrennt.

Die Zahl der motorischen Quellen stieg pro Kanal von 8 auf 36.
Hypothese ist ein zu großer gemeinsamer Antrieb. Wir ändern deshalb
vor der Integration ausschließlich die Skala der zufälligen
Kern-Motor-Gewichte. Bei unveränderten Aufnahmen werden 1, 1/2,
8/36 sowie 1/8 verglichen. 8/36 ist vorab der Hauptvergleich,
weil die erwartete Summe bei gleicher Ausgangsverteilung konstant
bleibt. Weder der Decoder noch die Gewichte anderer Verbindungen
erhalten eine neue Entscheidungsregel.

* Zuerst 256 Kernzellen, RGB 16×16, Seed 42–44. Zur unabhängigen
  Kontrolle 45–47 und 4096 Kernzellen. Dieselben 540 Bildfenster,
  Tastenrückmeldungen und sechs Bildproben wie im Größenvergleich.
  Gezählt werden Ruhe unter drei, Gleichstand ab drei, mindestens
  zwei Kanäle an der Obergrenze, eindeutige Entscheidungen und
  Anzahl benutzter Tasten. Ziel ist weniger Blockade ohne weitgehende
  Unterschreitung der Schwelle. Wir prüfen die strenge Trennung
  auch nach 540 Schritten. Mehr Tastendrücke allein sind kein Erfolg
  beim Erwerb einer Fähigkeit.
* Alle Erfahrungen bleiben innerhalb eines Laufs plastisch. Der
  Prüfzweig ist eingefroren. Für den Gastvergleich verwenden wir
  die vorab festgelegte Skala 8/36 auch bei einem negativen Ergebnis.

## Halten und Loslassen in einer längeren Interaktion

Nach der kurzen Skalenprobe bei 256 Zellen prüfen wir mit Seed 45 im
Gast, ob die Skala 8/36 auch über drei Anwendungen hinweg den
motorischen Gleichstand reduziert. Seed 45 kam in der Offline-Reihe
bei 4.096 Zellen vor. Das ist keine unabhängige Bestätigung für beliebige
Netze. Thunar, Mousepad und Ristretto werden von außen gestartet,
je 180 Fenster im Modus `held`. Ausgewertet werden eindeutige
Entscheidungen, Gleichstände und die tatsächlich gehaltenen Tasten
je Phase. Ein Zwilling prüft die vollständige Zustandsgleichheit.
Der Kontrolllauf mit ursprünglichem Gewicht erhält dieselben Bilder
und ausgeführten Tasten, ohne den Gast zu steuern. Hinzu kommen
ein statisches Modell und eines ohne motorische Rückkopplung.
Die Abweichungen zwischen den Entscheidungen sind keine Erfolgsquote.

## Korrektur nach Kontrolle der Eingangsanzahl

Die pauschale Annahme von 36 Quellen pro Taste war für das kleine
verteilte Netz falsch. Die 256 Kernzellen umfassen 51 hemmende Zellen.
Das gemessene Netz hat 203 Kanten zur Motorik und daher 29 Quellen
pro Taste. Bei einer Million sind es 252 Kanten und 36 Quellen.
Der vorab gewählte Faktor 8/36, der Gastversuch und alle Originaldaten
bleiben unverändert. Die Aussage über eine konstante erwartete
Gewichtssumme gilt bei 256 Zellen für 8/29.

Wir ergänzen die sechs Offline-Durchläufe bei derselben Exposition mit
dem Faktor acht geteilt durch die Zahl der Quellen pro Ausgang, die
wir aus den Strukturmessungen eines identischen Ausgangsmodells bestimmen.
Beschriftung und Auswertung bleiben gleich. Die 4.096er Wiederholungen
sollten bytegleich sein. Der Zusatz bei 256 Zellen ist explorativ.
