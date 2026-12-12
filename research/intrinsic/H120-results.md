# H120 · Anderer Ort der Rückmeldung, dieselben Anschläge

**Kein gelöster Auftrag in 42 Prüfungen.** In den Übungen erzeugten
alle vier Varianten bei 80 eigenen Entscheidungen die gleichen 17
Anschläge und 63 Pausen. Auch die ursprüngliche Anbindung an 128
Zellen in H114 ergab diese Folge. Die Änderungen an der Verdrahtung
erreichten den Kern, ohne hier eine andere eigene Eingabe auszulösen.

[Vorabplan](H120.md) · [Vergleich H114](H114-results.md) ·
[Zellprüfung H121](H121.md) · [Kontrolle der Übertragung H122](H122.md)

### Was wurde im Gast gemessen?

Auf dem isolierten Debian-13-Desktop schrieb das Labor über die
Tastatur zwei neue Aufträge in Aufgabe.txt. Editor und Terminal
waren vor den Prüfungen geöffnet. Im Übergang von „Display the“
zu „Show the“ verschiebt sich der Wortunterschied zwischen
„contents“ und „location“ um 66 Pixel nach links. Dieselben 2.032
Bildpunkte unterscheiden die Aufträge innerhalb beider Paare.
Das ist eine Änderung von Text und Position gleichzeitig.

Die vier Trainingsarme sahen jeweils acht Vorführungen von
`ls` oder `pwd` mit Eingabetaste. Danach jeweils zehn eigene
Fenster. Das Labor tippte während der Vorführung, stellte die
leere Terminalansicht mit dem Auftrag wieder her und gab dann
die Motorik frei. NERVA erhielt volle Bildschirmansichten mit
64 × 64 Kanälen je Ebene für Helligkeit und deren Zunahme und
Abnahme sowie nur die Kopie der eigenen letzten Taste. Die
Ausleseregel ist wie in H114 extern. Sie kann eine einzelne
physische Taste oder Stille ausgeben.

In den 32 Übungen und den 42 Prüfungen gab es **keinen eigenen
Druck der Eingabetaste**. Kein Versuch begann mit dem passenden
Buchstaben L oder P. Beide richtigen Vorführungen im Film sind
ausdrücklich gekennzeichnet. Die Auswertung gab kein Ergebnis
an das Netz zurück.

### Verteilung und Stärke

Zahlen je Trainingsarm für alle 128 Fenster einschließlich
Vorführungen. Die beiden rechten Spalten zählen Aktualisierungen
der lokalen Gewichte. Ein Gewicht kann mehrfach vorkommen.

| Variante | Kernimpulse | Übertragungen zwischen Regionen | Erhöhungen | Absenkungen |
|---|---:|---:|---:|---:|
| random | 218.552.003 | 377.750.663 | 263.128.122 | 249.069.387 |
| shift | 218.551.985 | 377.750.613 | 263.128.010 | 249.069.313 |
| strong | 218.553.267 | 377.752.813 | 263.131.446 | 249.072.481 |
| frozen | 218.453.602 | 377.580.737 | 0 | 0 |

Jede Tastenkopie erreicht im ersten 10-ms-Takt des nächsten
Fensters 32 Zellen je Region. random verteilt auf zufällig
ausgewählte Empfänger. shift verteilt über alle Felder der
beiden Änderungsebenen. Beide verwenden 0,45 je Kontakt.
strong nutzt denselben Ort wie shift mit Stärke 0,90.
frozen ist shift mit festen Gewichten. Alle haben den gleichen
Ausgangszustand und dieselbe Anzahl von Kontakten.

In den 80 freien Fenstern gab es bei den ersten drei Gruppen
je 944 Motorimpulse und bei frozen 942. Die 17 Anschläge umfassen
neun verschiedene Tasten. Achtmal wurde B gedrückt. Die
[lokalen Gegenproben](H121.md) unterscheiden gemeinsam notwendige
Signale von bloß gleichzeitig ankommenden Impulsen. Beim Übergang
von shift zu strong stieg die Zahl der nur durch die Kopie
ausgelösten Zellantworten von 228 auf 1.406. Bei unveränderten
drei gemeinsam nötigen Fällen änderte sich keine eigene Wahl.

### Prüfungen mit und ohne leere Vorschau

Alle Prüfungen verwendeten feste Gewichte ohne Vorführung und
ohne Gesprächspartner. Vor jeder Aufgabe wurde der zugehörige
Startzustand neu geladen. Jede Tabellenzelle gilt für beide Wörter
eines Paars. Die Position zählt ab eins innerhalb der acht eigenen
Entscheidungen. Außerhalb der angegebenen Tasten herrschte Stille.

| Stand | Display, bereits sichtbar | Show, bereits sichtbar | Show, nach leerem Blatt |
|---|---|---|---|
| Alle drei Starts vor Übung | still | still | T bei 1 |
| random, shift und strong nach Übung | B bei 3 | B bei 3 | T, Z, B bei 1–3 |
| frozen nach Übung | B bei 3 | B bei 3 | T bei 1, B bei 3 |

Bei keinem der 21 Paare wich die eigene Wahl zwischen den beiden
Aufträgen ab. Außerhalb des unterschiedlichen Wortes stimmten
alle Sensorpixel im paarweisen Vergleich bis zum Ende überein.
Das zusätzliche Z nach plastischer Vorgeschichte tritt bei beiden
neuen Aufträgen auf. Es trennt in diesem Vergleich die vorherige
Lernbedingung. Die angefragte Tätigkeit unterscheidet es nicht.
Die Einzelabweichung beim bereits untersuchten Display-Paar mit
leerer Vorschau aus H114 belegt damit keinen Übertrag auf Show.
Die Protokolle enthalten keine zweite identische Prüfung des
früheren Paars mit leerer Vorschau.

### Beweis und Reproduzierbarkeit

[Lean](https://github.com/SirGator/NERVA_Math/blob/551b2450ecca1baccfd7b481d70ad7100529d62c/research/validation/CheckTerminalCopyBudget.lean)
beweist die gleiche Summe von 256 × 0,45 und 128 × 0,90 einschließlich
der tatsächlich gerundeten Kontaktwerte, die mögliche Verschiedenheit
der Zellantworten und die gemeinsame Vorgeschichte bei gleicher
Dynamik bis zur ersten wirksamen Kopie. Die
[erzeugten Programme](route_build.py) prüften die Zuordnung aller
Empfänger gegen direkte Adresslisten und den gemeinsamen Start gegen
H114. Sechs Vergleichsläufe über die erste echte Rückmeldung ergaben
nach Neustart dieselben Messungen und Endzustände.

Pro Netz 1.012.346 Neuronen, davon eine Million in acht verbundenen
Regionen. 52.014.848 logische Kontakte. Die Adressierung verwendet
zusätzlich einen statischen Index von einem Byte pro Kernzelle.
Die größte gemessene Prozessspitze im Gastversuch lag bei
82.149.376 Byte, ohne Kamera und Gast. 890 Fenster mit 28.480
Takten und 50 vollständigen Endständen sind nachgespielt. Die
[Rezeptorprüfung](route_check.py) bestätigte separat alle
Impulse und Ankunftszahlen je Sensorebene. 124,17 Sekunden
gemessene Kernzeit. Die Kamera speicherte über alle Abschnitte
4.771 echte Bilder. Die Rohaufnahmen bleiben lokal. Im Vollfilm
sind 421,6 s mehrfach gespeicherter Standbilder der Einrichtung
in drei markierten Abschnitten gekürzt. Übungen und Prüfungen
laufen ungekürzt. Die Bestätigung der letzten Speicherung beim
Einrichten lag 12,328 ms nach dem letzten erfassten Bild, innerhalb
dessen 100-ms-Anzeige. Die Zeitprüfung kontrolliert den letzten
sichtbaren Vorgang und das Ende der Anzeige gesondert.

### Wiederholung

Mit den verifizierten privaten Archiven aus H114 und H116,
einer frischen isolierten Gastkopie Q und den neuen privaten
Ordnern A und R aus `NERVA_Modell/research`.

```bash
umask 077
python3 -B -m intrinsic.route_desk "$Q" "$A/setup"
python3 -B -m intrinsic.route_build "$A"
for phase in train tests
do
  python3 -B -m intrinsic.route_study "$Q" "$A" "$phase"
  python3 -B -m intrinsic.route_audit "$A" "$phase" --quick
  python3 -B -m intrinsic.route_check "$A" "$phase" "$R/sensor-$phase.json"
  python3 -B -m intrinsic.route_audit "$A" "$phase"
done
```
