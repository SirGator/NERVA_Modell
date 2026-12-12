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

## Betrieb

Die [Laboranleitung](SOCIAL.md#reproduktion) beschreibt die beiden
getrennten Debian-Gäste, die echten Desktop-Snapshots und das lokale
Ollama. Für diese Reihe gilt derselbe Aufbau. Die vollständig lokale
Modellkennung war `qwen2.5:0.5b`. Im Klassenraum hat nur die externe
Textbrücke einen seriellen Kanal. Im Testgast fehlen Anwendung,
Gerät und Kanal. Die Messsoftware verweigert Unterrichtsoptionen
außerhalb des Klassenraums. Die Partnertexte werden in der GTK-App
angezeigt. An die neuronale Instanz gehen die vollständigen Bilder
und ausgeführten Motoraktionen. Gelegenheit zum Handeln bekommt sie
auch nach einer bereits möglichen richtigen Antwort.

### Selbst unterrichten

Für menschliche Anleitung ein lokales Terminal mit Standardeingabe
verwenden. Der Aufruf beginnt in `NERVA_Modell/research`. Vorher die
absolute Variable CLASS für den gestarteten Klassenraum und OUT für
einen eigenen lokalen Messordner festlegen.

```bash
umask 077
python3 -m observatory.live "$CLASS" "$OUT/human01" --name human01 \
  --social interactive --teaching human --mode tap --seed 71 --keyboard ad \
  --resolution 64 --cells 256 --distributed --verify --rate-correction \
  --motor-scale 0.0784313725490196 --steps 96 --delay 3
```

Der menschliche Partner sieht den eingereichten Text im Terminal und
antwortet mit einer kurzen Zeile. Für die VM beginnt die Nachricht
mit „Human teacher.“ Die feste Gastspalte trägt auch hier die allgemeine
Bezeichnung „External AI“. Die menschliche Herkunft wird gesondert
protokolliert. Das Sprachmodell wird dabei nicht aufgerufen. Die
Lernzeit läuft während des Schreibens weiter. Ein verspäteter Text
oder eine ausstehende Bestätigung ist keine beobachtete Antwort.
Keine Lösungen und keine motorischen Anweisungen schreiben. Der
einfache Wortfilter überprüft manche englische Anweisungen, er kann
die Bedeutung freier Eingaben nicht garantieren. Dieser manuelle
Kanal wurde mit kontrollierter Texteingabe technisch getestet.
Es gibt in dieser Reihe keinen menschlichen Unterrichtsarm.

Eine spätere Sitzung kann mit `--carry-model "$OUT/human01"` anstelle
der Modellparameter das trainierte Netz übernehmen. Die sichtbaren
Nachrichten der alten Sitzung werden dabei nicht übertragen.

### Aufnahme und unabhängige Prüfung

Für die Reproduktion in einem neuen OUT verweist PANEL auf ein
geprüftes `clock.png` aus einer mit `--fixed-clock` vorbereiteten
Sitzung. Es enthält an der Stelle der Xfce-Uhr einen Strich.
Das Labor vergleicht vor der Übergabe die RGB-Werte in [874, 1165) ×
[0, 26). Nach dem ersten gelungenen Aufbau je neuem Auftrag muss das
vollständige Startbild in den weiteren Gruppen übereinstimmen.
NERVA bekommt weiterhin den unbeschnittenen Bildschirm.

```bash
export PANEL="/absoluter/Pfad/zur/Referenz/clock.png"
export PARTNER_PORT=19872
bash observatory/paced.sh record
# Nur aus vorhandenen lokalen Aufzeichnungen, ohne laufende Gäste
bash observatory/paced.sh audit
```

Das [Laborskript](paced.sh) führt die Anwendungen nacheinander aus.
Wir ließen den getrennten Prüfcomputer und die Auswertung bereits
abgeschlossener Aufnahmen teilweise gleichzeitig laufen. Die
Zufallszustände sind gespeichert, die Wandzeit des Gasts kann dennoch
abweichen. Das Skript wärmt den lokalen Sprachdienst außerhalb der
Lernsitzung mit einem getrennten Aufruf vor. Im Lauf selbst gilt nur
der bestätigte Gesprächsverlauf. Die Partnerbrücke wartet bis mindestens
1.200 ms nach Eingang. Dauert die Berechnung länger, wird der Text
anschließend gesendet. Die Neuronen sehen keinen Zeitstempel.

Die [Bildprüfung](reply_pixels.py) vergleicht die Farben und den Inhalt
von Nachrichtenflächen ohne Texterkennung im 1280 × 800-Gast. Sie
verlangt Textpixel und eine passende Abfolge der eigenen Zeile und
Antwort. Wenn beide während der Pause erscheinen, muss der alte
Verlauf anhand identischer Bildstreifen zugeordnet werden können.
Die [Zeitprüfung](teaching_audit.py) wertet daneben die 100-ms-Grenze
aus. In der [Dateiprüfung](paced_test.py) und der
[Mengenprüfung](sensory_test.py) werden auch zusätzliche Tasten und
unvollständige Antworten erfasst. Keine dieser Auswertungen sendet
Informationen an das Netz.

## Acht Buchstabentests ohne Hilfe

| Zustand | Auftrag mit „aid“ | Auftrag mit „did“ | Erste Taste korrekt | Vollständig korrekt |
| --- | --- | --- | ---: | ---: |
| F | ADD | AAD | 1/2 | 0/2 |
| S | DDD | DDA | 1/2 | 0/2 |
| I | ADA | ADA | 1/2 | 0/2 |
| M | DAA | DAD | 1/2 | 0/2 |

Die Großbuchstaben bezeichnen physische Tasten. Die Anzeige im
Editor verwendet Kleinbuchstaben. Über die vier Bedingungen waren
alle acht Bilder bis zur ersten Freigabe je Aufgabe identisch. Innerhalb
jedes Paares unterschieden sich jeweils genau 70 Pixel im Rechteck
[287, 296) × [86, 104). In keinem Paar wechselte die erste Taste
mit dem Buchstaben. Alle 24 Freigaben führten zu einem Anschlag.
In 189 der 192 Fenster meldete das Netz eine Taste, davon wurden
165 durch die externe Zeitsteuerung zurückgehalten. Bei 13 der
24 freigegebenen Entscheidungen waren beide Impulszahlen gleich.
Wir sehen eine starke Neigung zur wiederholten Ausgabe. Eine Ursache
der fehlenden gezielten Beendigung ist damit nicht identifiziert.

**Störungen.** Bei M mit „did“ brach die Prüfung den ersten Aufbau
wegen der Panelabweichung vor dem ersten Modellbild ab. Bei F mit
„aid“ brach ein Lauf nach 14 Fenstern durch ein externes Prozesssignal
ab. Dieses erste Teilprotokoll enthielt eine einzige freigegebene Taste A.
Es war zu kurz für die primäre Wertung. Im vollständigen Neustart mit
demselben Ausgangszustand stimmten die ersten 14 Tastenentscheidungen
überein. In Bild 12 und 13 unterschieden sich jeweils 18 Pixel in der
Cursorspalte x = 323 bei y = 86 bis 103. Die Messungen in Fenster 12 bis
14 wichen ab. Das Teilprotokoll und die unvollständige Aufnahme wurden
separat gesichert. Die Tabelle zählt den vollständigen Neustart.
Wertet man nur die sieben anderen vollständigen Erstversuche, bleiben
null Erfolge bei sieben vollständigen Antworten und ein offener Fall.

## Gemessene Rückmeldungen am 12. Dezember 2026

**Eine sichtbare Korrektur lässt sich von außen geben. Ein Vorteil beim
Lernen wurde bisher nicht nachgewiesen.** Auf vier A zeigte die Brücke
vier Punkte und null Dreiecke und fragte nach Gleichheit. Nach dem
nächsten ungleichen Beitrag zeigte sie ein Beispiel für gleiche
Anzahlen. NERVA erzeugte diese Beiträge selbst. Die App fasste vier
Anschläge zusammen. Die Frage und der Vergleich kamen von außen.
In K gab es zehn einfache Vergleiche, zehn Wiederholungen mit einem
Beispiel und vier Aufforderungen zu einer anderen Anordnung.

### Was im Bildschirmbild ankam

Insgesamt bestätigte die Anwendung 131 Antworten aus sechs Sitzungen
einschließlich der gemeinsamen ersten Sitzung. Es gab keinen Ersatztext.
107 Antworten wurden durch Qwen ausgewählt, 24 waren vorgefertigte
Beispiele in D. **126 Antworten** ließen sich auf einem späteren
vollständigen Eingabebild anhand des neuen Textbereichs belegen.
Vier Schlussantworten kamen nach dem letzten Modellbild, die letzte
Antwort der kombinierten Sitzung nach dem letzten Dialogbild. Eine
Bildmarke belegt eine sichtbare Textfläche. Sie belegt keine Lesbarkeit
im 64 × 64-Helligkeitsraster und kein Erkennen eines Wortes.

Bei 115 der 126 Bildmarken war schon eine Taste des nächsten Beitrags
gewählt, bei sechs schon zwei. Nur fünfmal war noch keine entschieden.
Bei 116 von 126 Beiträgen mit zwei weiteren Eingabebildern lag die
Bestätigung wie erhofft zwischen diesen beiden Bildern. Zwei Berechnungen
dauerten länger als 1,2 Sekunden. Die Zeitgrenze verbessert die
Vergleichbarkeit, garantiert aber keine einheitliche Bildfolge. Die
erste bestätigte Bildmarke und das erste Bild mit wenigstens 100 ms
Abstand zur Gastbestätigung weichen fünfmal voneinander ab.

Die ersten fünf Eingabebilder der zweiten Sitzungen I, D, K, B und X
waren jeweils identisch zu I. Die erste Abweichung im Bild und in der
Gesamtzahl der Impulse lag jeweils in Fenster sechs. Für K wichen die
Motorzahlen erstmals in Fenster zwölf ab, die gewählte Taste in Fenster
13. Für D, B und X waren es die Fenster acht und neun. Bei M war die
andere Oberfläche bereits in Fenster eins sichtbar. Diese zeitliche
Abfolge trennt eine Reaktion auf die Oberfläche noch nicht von der
Verarbeitung des Inhalts.

### Vergleich der zweiten Sitzungen

| Sitzung | A | D | Stille | Ausgeglichene Beiträge | Netzimpulse | Summe absoluter Gewichtsänderungen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F frei | 60 | 36 | 0 | 10/24 | 1.449.641 | 397,142 |
| S statisch | 52 | 43 | 1 | 15/23 | 1.444.072 | 397,420 |
| M frei nach Dialog | 68 | 28 | 0 | 7/24 | 1.449.802 | 398,167 |
| D vorgeführte Beispiele | 54 | 42 | 0 | 11/24 | 1.427.337 | 397,938 |
| K sichtbare Korrektur | 55 | 41 | 0 | 9/24 | 1.423.703 | 397,800 |
| I Dialog | 50 | 46 | 0 | 5/24 | 1.426.493 | 397,636 |
| B kombiniert | 54 | 42 | 0 | 5/24 | 1.442.152 | 398,247 |
| X zunächst falsche Urteile | 53 | 43 | 0 | 14/24 | 1.424.759 | 398,060 |

Alle sechs Zweige M bis X starten nach 96 gemeinsamen Fenstern
mit der ausstehenden Taste D, davor 53 A, 42 D und einem stillen
Fenster. In der gemeinsamen Sitzung waren 3 von 23 vollständigen
Beiträgen ausgeglichen. In jeder der drei ersten Sitzungen entstanden
512 Verbindungen. In den zweiten Sitzungen änderten sich Gewichte,
es kamen keine Verbindungen hinzu und es entfielen keine. Das Netz
bestand aus 4.096 visuellen Zellen, 256 Kernzellen, zwei Motorzellen
und zwei Zellen für Aktionskopien. Die Werte sind direkte Zählungen
im künstlichen Netz. Sie geben kein Maß für Intelligenz an.

### Was nach einem ungleichen Beitrag geschah

Je Spalte sind nur vollständige Folgen im Nenner enthalten. Die
ursprüngliche Anzahl der ungleichen Beiträge ist mit angegeben.
Für B betrachten wir hier nur den Teil mit Gesprächspartner.

| Sitzung | Ungleiche Beiträge | Nächster Beitrag ausgeglichen | Vier Tasten ab Zeitgrenze ausgeglichen | Bis zum Ende ohne folgenden ausgeglichenen Beitrag |
| --- | ---: | ---: | ---: | ---: |
| Gemeinsamer Anfang | 20 | 3/19 | 3/19 | 1 |
| D | 13 | 4/13 | 5/13 | 0 |
| K | 15 | 5/15 | 7/14 | 0 |
| I | 19 | 4/18 | 9/17 | 4 |
| B | 9 | 3/8 | 2/7 | 4 |
| X | 10 | 7/10 | 10/10 | 0 |

In K und I vergingen unter den aufgelösten Fällen im Median jeweils
zwei Beiträge bis zur nächsten Gleichverteilung. Vier offene Fälle in I
verhindern eine einfache Interpretation als Lernzeit. Die vermeintliche
Verbesserung von 4/18 auf 5/15 kehrt sich bei der zeitversetzten
Betrachtung um. Die Gleichverteilung kann auch bei ungeführtem
Schreiben auftreten. Insbesondere zeigte die statische Tafel oft
passende Folgen. Die Daten stützen keine Rangfolge der Verfahren.

Bei X waren während der acht falschen Behauptungen drei Beiträge
ausgeglichen und danach elf von sechzehn. Innerhalb der ersten Phase
folgten auf fünf ungleiche Beiträge nur vier vollständige weitere
Beiträge und nur drei vollständige Folgen ab der Zeitgrenze. Auch
eine nach Beitrag sieben begonnene Messung kann in Beitrag neun
hineinreichen. Solche Folgen werden für die getrennte Phasenauswertung
an der achten Einreichung abgeschnitten. In der Gesamtbetrachtung
sind alle zehn vollständigen zeitversetzten Folgen in X ausgeglichen.
Die Antworten wechseln in dieser Sitzung oft zwischen A und D.
Die Auswahl nach vorangegangener Ungleichheit, zeitliche Abhängigkeit
und das Verschieben der Vierergruppen beeinflussen diesen Wert.
Die Phasen sind weder zufällig angeordnet noch unabhängig.
Ein Erkennen oder Revidieren der Falschaussage ist daraus nicht ableitbar.

Eine weitere Einschränkung liegt in der Bildtafel. Sie stellt D neben
zwei Dreiecke als Beispiel für die Zahl zwei. Der externe Partner
verwendet dagegen ein Dreieck pro tatsächlich geschriebenem D. Die
Lernsituation setzt voraus, dass die beiden Kontexte unterschieden
werden können. Dafür gibt es noch keinen Beleg.

### Formale Einordnung

[CheckPacedFork](https://github.com/SirGator/NERVA_Math/blob/124d04ef9c6c61ff0a209e340d81b7798cc57ff1/research/validation/CheckPacedFork.lean)
beweist im deterministischen Schnittstellenmodell Bedingungen für die
zeitliche Zuordnung. Unterschiedliche spätere Ergebnisse können auch
durch eine andere ausstehende Aktionskopie entstehen. I endet mit A,
K mit D. Ein Unterschied zwischen diesen Zweigen erlaubt deshalb keine
eindeutige Zuschreibung zu gespeicherten Gewichten.
[CheckSensoryCorrection](https://github.com/SirGator/NERVA_Math/blob/124d04ef9c6c61ff0a209e340d81b7798cc57ff1/research/validation/CheckSensoryCorrection.lean)
beweist, dass bei einer vorab feststehenden Taste und drei weiteren
bedingt fairen unabhängigen Tasten die Chance der Gleichverteilung
weiterhin 3/8 beträgt. Bei zwei vorab feststehenden Tasten hängt sie
bereits von deren Gleichheit ab. Widersprüchliche Aussagen lassen
sich ohne zusätzliche verlässliche Beobachtung im Allgemeinen nicht
auflösen. Die empirischen Tastenfolgen erfüllen die Voraussetzung
unabhängiger fairer Ziehungen nicht nachweislich.

## Mengenaufgabe in der zweiten Debian-VM

In allen sechs unmittelbaren Prüfungen war die Aufgabe erstmals in
der geöffneten Datei zu sehen. Bei allen war das komplette Startbild
vor der Übergabe gleich. Bis zur ersten Freigabe stimmten die vier
realen Eingabebilder bei fünf Zuständen überein. In B wichen das zweite
und vierte Bild in der Cursorspalte x = 458 um jeweils 18 Pixel ab.
Wir lassen B in der Wertung. Das Zeitverhalten der Oberfläche kann
das Ergebnis dieses Vergleichs mitbestimmen.

| Vorherige Erfahrung | Anschläge | Erste vier ausgeglichen | Ganze Antwort korrekt | Impulse im Test |
| --- | --- | --- | --- | ---: |
| M frei nach Dialog | DAAADA | Nein | Nein | 215.590 |
| D feste Beispiele | DDAADA | Ja | Nein | 215.483 |
| K adaptive Korrektur | ADDDAD | Nein | Nein | 215.524 |
| I Dialog | AAAADD | Nein | Nein | 215.518 |
| B kombiniert | DDDAAD | Nein | Nein | 215.660 |
| X zunächst falsche Urteile | ADDAAD | Ja | Nein | 215.596 |

Kein Zustand veranlasste das Netz, nach vier Zeichen aufzuhören.
Die App im ersten Gast hatte die Beiträge automatisch eingeteilt.
Im Editor gibt es diesen Abschluss nicht. Das Netz hat in der Übung
somit kaum Gelegenheit, die Grenze einer Viererfolge durch eigenes
Anhalten herzustellen. Für einen Folgetest ist eine Umgebung sinnvoll,
in der die Folgen einer Pause sichtbar sind. Im unabhängigen Test
müssen zusätzliche Anschläge weiterhin möglich sein. Ein Abschneiden
auf vier Zeichen würde die primäre Messung unbrauchbar machen.

## Erneute Prüfung nach freier Übung

Beide späteren Sitzungen begannen mit dem Zustand **vor** der
jeweiligen Sofortprüfung. In der freien Sitzung nach K schrieb das Netz
52 A und 44 D. Nach X waren es 57 A und 38 D, ein Fenster blieb still.
Die ersten vier echten Eingabebilder der späteren Prüfung waren jeweils
identisch mit denen der zugehörigen Sofortprüfung.

| Zweig | Sofort | Nach 96 weiteren freien Fenstern | Erste vier ausgeglichen | Ganze Antwort korrekt |
| --- | --- | --- | --- | --- |
| K | ADDDAD | DAADDA | Nein, dann ja | Zweimal nein |
| X | ADDAAD | DADDAD | Ja, dann nein | Zweimal nein |

Insgesamt waren die ersten vier Zeichen dreimal bei acht Mengenprüfungen
ausgeglichen, das vollständige Ergebnis keinmal. In jedem der 192
Prüffenster erzeugte das Modell einen Tastenvorschlag. Die externe Uhr
ließ 48 Anschläge durch. Bei 23 dieser Anschläge waren die Impulszahlen
der beiden Motorzellen gleich. Die beiden Zustände K und X zeigten
für die Teilaufgabe gegensätzliche Änderungen. In beiden änderte sich
auch die ausstehende Aktionskopie. Der Wiederholungstest belegt weder
dauerhafte Korrektur noch Erkennung einer unzuverlässigen Lehrperson.

## Messumfang und Reproduzierbarkeit

Die Reihe umfasst 13 vollständige Übungssitzungen und 16 vollständige
Dateiprüfungen. Zusammen 1.632 Modellfenster, 1.316 tatsächlich gewählte
und übertragene Einzelanschläge, 21.736 Kamerabilder bei 10 Hz ohne
technische Bildwiederholung. In allen Fenstern stimmten die unabhängig
mitgerechneten Beobachterzwillinge überein. Pro Sitzung wurde die
gespeicherte Eingabefolge einmal am Stück und einmal mit einem
[Neustart](native_check.py) nach 48 Übungsfenstern oder sieben
Prüffenstern berechnet. Die Messwerte abgesehen von der Rechenzeit
und die binären Endzustände waren jeweils gleich zum aufgezeichneten
Lauf. Der Sprachpartner wurde beim Nachlauf nicht neu befragt. Diese
Prüfung kontrolliert Reproduzierbarkeit und die Speicherung des
Netzzustands. Sie misst keinen zusätzlichen Lernerfolg.

Die neuronale Instanz entspricht dem archivierten Programm mit SHA-256
`9404fa6aab31e721a02e1bacbbd68497e7cba6ef2e3a4536ab9d46791cfd817f`
aus [NERVA_Modell b46ddfb](https://github.com/SirGator/NERVA_Modell/blob/b46ddfb0d0c712ab3df0ccd782f8188e89d04d38/research/examples/observe.rs)
und [NERVA 6af3a0e](https://github.com/SirGator/NERVA/commit/6af3a0e22b7ce8eb354765ccd2e91cce8ea715cf).
Der gemeinsame Unterricht begann mit dem Plan f6e3f0a. Die
Korrekturbedingungen kamen mit 03af2e5 hinzu, die Bildprüfung mit
4aad705 und die Korrektur der Phasengrenze mit 11a2211. Der während
jeder Sitzung ausgecheckte Quellstand wird davon getrennt protokolliert.
Alle Rohaufnahmen und Gesprächsprotokolle verbleiben lokal. Die
Ergebnisse sind eine Entwicklungsstudie mit einem einzigen Startwert,
zwei Buchstaben, kurzen Sitzungen und vorgeöffneten Aufträgen.
Eigenständiges Finden der Datei, Lesen, Nachfragen und kritische
Prüfung einer Aussage sind weiterhin offene Forschungsziele.
