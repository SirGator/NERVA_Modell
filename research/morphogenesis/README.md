# Entwicklung eines zusammenhängenden Gewebes

**Der Ort der verfügbaren Ressourcen beeinflusste zuverlässig, wo neue
Synapsen erhalten blieben.** Bei 16 von 16 gleichen Ausgangsnetzen
verschob sich die Verteilung mit der stärkeren Quelle. Für einen Vorteil
gegenüber gleichmäßigem Zugang beim Erlernen visueller Wirkungen gibt es
bisher wenig Anhaltspunkte.

**Für den Wissenserhalt war der Messzeitpunkt entscheidend.** Bei der
frühesten möglichen Ankunft blieben in einer zweiten Serie alle 25 zunächst
richtig zugeordneten Wirkungen des ersten Blocks erhalten. 12 von 32
zunächst verfehlten Wirkungen des zweiten Blocks kamen hinzu. Schaltete
ich das Lernen erst im zweiten Block ab, kam keine hinzu. Am Ende des
längeren Messfensters war bei aktivem Lernen nur ein Teil der alten
Zuordnungen noch unterscheidbar. Das ist ein Befund zu vier Tasten und
einer kurzen Zeitspanne. Dauerhaftes Gedächtnis bleibt offen.

![Verteilung der neuen Kontakte und zeitabhängiger Abruf](results/field.svg)

[Plan nach den Piloten](PLAN.md) · [Folgeprüfungen](FOLLOWUP.md) ·
[Rust-Versuch](../examples/morphogenesis.rs) ·
[Auswertung](study.py) · [Einzelwerte](results/)

## Was sich räumlich entwickelt

Ein einziger nativer `NervousSystem`-Graph beginnt mit 8 × 8 × 8 Zellen,
16 eingehenden Synapsen je Zelle und einer gemeinsamen Ereigniswarteschlange.
Die erste Schicht hat z-Index 0. Die tatsächlichen Koordinaten jeder
Achse reichen von −3,5 bis +3,5. Alle Zellen teilen sich die gleichen
anfänglichen elektrischen Parameter. Die Polarität ist mit einer
Wahrscheinlichkeit von 20 % hemmend. Die anfängliche Auswahl bevorzugt
nahe Quellen, lässt auch entfernte zu und enthält keine vorgeschriebenen
Funktionswege.

Eine Zelle kann in einem Fenster mit 64 Zeitabschnitten von je 1 ms
einen eingehenden erregenden Kontakt ersetzen. Dafür muss ein möglicher
Vorgänger zeitlich führen und die lokale Prüfung von Kovarianz, Entfernung,
Redundanz und bestehender Unterstützung bestehen. Zuvor beobachtet die
Zelle mindestens ein eigenes Aktivitätsfenster. Vier Bestätigungen
schützen einen Kontakt. Der Suchradius ist 5,5, die Grenze liegt bei
acht Ersetzungen je Zelle. Neue Kontakte erhalten abhängig von der
zeitlichen Überdeckung einen anfänglichen Gewichtszuschlag. Die lokale
Paarplastizität wirkt zusätzlich zwischen den Strukturänderungen.

Der neue `DevelopmentField` in NERVA bestimmt die Konkurrenz um
Ersetzungen. Ein Ziel zieht eine Quelle gemäß deren überlappendem
radialem Profil. Jede erfolgreiche Ersetzung kostet eine Vorratseinheit.
Abgelehnte Anträge verändern den alten Kontakt nicht. Keine Quelle hat
eine Liste von Zellen oder zugewiesenen Aufgaben. Die erste Serie
verwendet zwei Vorräte mit Kapazitäten 10 und 2 und Nachfüllraten von
5 und 1 je Fenster. Die Quellen liegen bei x = ±3 oder beide im
Ursprung. Radius 10 gibt im ganzen Anfangswürfel Zugang zu beiden.
Die Position beeinflusst die Wahrscheinlichkeit, eine der beiden
Quellen zu ziehen. Der Folgeversuch verwendet auch wirklich lokal
begrenzte Reichweiten.

Für jeden Startwert prüft das Versuchsprogramm den gleichen Fingerabdruck
aus Positionen, Polaritäten, Kontaktkennungen, Endpunkten, Gewichten und
Schaltzuständen. Die Gegenproben mit Eingriffen prüfen den Fingerabdruck
erneut unmittelbar vor dem Eingriff. Der Fingerabdruck erfasst weder
Restpotentiale noch sämtliche Lernspuren. Die Auslassungs- und
Gedächtniskontrollen vergleichen zusätzlich die vorangegangenen Impulse.

## Was aus der Debian-VM stammt

[Zwei Aufzeichnungen](capture.py) mit je 42 Paaren von vollständigen
Bildschirmbildern stammen aus einem netzlosen Arbeitszweig des Debian-13-
Xfce-Labors, H277, Zustand `terminalH120x8`. Der dauerhafte Gast lief
unverändert weiter. Die Aufzeichnung umfasst pro Darstellung sechs extern
ausgelöste, unbestätigte Tastendrücke sowie einmal Warten. Die
Ereignisprotokolle der Tastatur, Bildprüfsummen und Videoprüfsummen wurden
beim Einlesen kontrolliert. In allen zwölf Wartefällen waren beide Bilder
identisch. Die sechs sichtbaren Wirkungen je Darstellung waren verschieden.

* Die erste Aufnahme vergleicht den Bildschirm direkt vor und nach dem
  Tastendruck. Der Cursor bewegt sich mit.
* Die zweite Aufnahme vergleicht ein Leerzeichen und ein Zeichen gleicher
  Breite. Das hält den Cursor ortsfest und erleichtert die Wahrnehmung.
  Die zweite Aufnahme verändert damit auch die Ausgangsszene.
* Die Grundansicht, das verschobene Fenster, vergrößerte Schrift und
  eine andere Schriftart gehören zur Exposition. Zurückgehalten sind
  eine gemeinsame Änderung von Position, Schriftart und Größe (`joint`)
  sowie ein anderer Versatz mit zweifacher Vergrößerung (`zoom2`).
  Die Zeichen h und r kommen nur in den späteren visuellen Proben vor.

Der [bisherige Sensor](../examples/generalization/retina.rs) verarbeitet
alle Pixel und zählt lokale Kontrastmuster mit vier Radien. Er teilt
Merkmalskanäle über den Bildschirm. Reine Positionsinvarianz ist dadurch
schon teilweise vorgegeben. Für das Gewebe werden die 2.048 Kanäle bei
vier Impulsen pro Kanal gekappt, über eine feste Streuabbildung auf 128
Elektroden verdichtet und die 24 stärksten aktiviert. Die vier Kopien der
Tastensignale treiben je 16 ineinander verschachtelte Zellen auf Ebene 0.
Die Bildelektroden liegen auf Ebene 1 und 2. Die übrigen 320 Zellen
erhalten keine direkten Tasten- oder Bildimpulse. Die Elektroden sind
äußere Anschlüsse. Die Verarbeitung dazwischen unterliegt denselben
Regeln wie im restlichen Gewebe.

Die physischen Tasten werden durch den Versuch vorgegeben. Das Lernen
läuft in Rust bei der Wiedergabe dieser Aufnahmen. Das Netz wählt
keine Taste, erhält keine Zeichenidentität als Bildetikett, keinen
Erfolgswert und keine Zielantwort. Die Kopie eines Tastensignals ist
eine experimentell eingespeiste Näherung eines motorischen Signals.
Die Haupt-VM, der frühere Beobachter und seine Gewichte bleiben erhalten.

## Ablauf und Messgrößen

1. Sechs Fenster mit externem, zufällig verteiltem Antrieb an je 48 Zellen
   leiten die Entwicklung ein. Das ist eine kontrollierte Anregung.
   Selbst erzeugte spontane Aktivität wurde hier nicht nachgewiesen.
2. Zwei reine Bildfenster führen die beiden ersten Reize ein. Block A
   paart i und m in 24 Fenstern mit ihren Wirkungen. In jedem Fenster
   wird derselbe Reiz dreimal im Abstand von 20 ms dargeboten. Das
   motorische Signal beginnt bei 1.100 µs, das Bild folgt 1.400 µs später.
   Diese Zeiten sind Simulationsparameter.
3. Vier motorische Proben ohne Bild prüfen alle Zuordnungen. Während
   der Proben pausiert das Lernen. Membranpotentiale und laufende
   Aktivität bleiben erhalten. Block B verwendet c und x in weiteren
   24 Fenstern. Die Hauptbedingung lernt weiter. Anschließend wiederholen
   sich die vier Proben. Der [Gedächtnisversuch](retention.py) dreht
   zusätzlich die Reihenfolge um und friert wahlweise erst Block zwei ein.
4. Eine Wirkung zählt als Treffer, wenn die allein durch die Tastenkopie
   geprüfte Antwort auf den 128 Bildzellen mit den 24 Elektroden der
   tatsächlichen Wirkung mehr Zellen teilt als mit jedem der drei
   anderen Muster. Bei Gleichstand gibt es keinen Treffer. Das
   Ergebnis geht ausschließlich in die Auswertung ein. Im Hauptversuch
   werden verschiedene aktive Zellen unter 16 ms gezählt. Im Folgeversuch
   kommt die Grenze bis einschließlich 2,1 ms hinzu. Beides liegt vor
   der zweiten Wiederholung.
5. Die rein visuelle Prüfung vergleicht für jedes der sechs Zeichen
   seine Antwort in der veränderten Darstellung mit allen sechs
   Antworten der Grundansicht. Eindeutiger größter Kosinus gewinnt.
   Für binäre Antworten mit gleichem Abfragevektor genügt die quadrierte
   Schnittgröße geteilt durch die Größe der Vergleichsmenge. Schweigen
   erhält null. Eine selektive Zelle muss in allen drei Ansichten
   ausschließlich auf dasselbe eine Zeichen antworten.

## Ergebnisse der Hauptserie

Die [schnellen](results/fast.csv) und [langsamen Piloten](results/slow.csv)
verwenden Startwerte 1–3. Die geringeren STDP-Schritte von 0,003125 und
0,0035 reduzieren über die drei Vorratsanordnungen die Zahl der Läufe mit
späten Impulsen von 8/9 auf 3/9. Für den linken Arm allein sinkt die
Häufigkeit von 3/3 auf 1/3, die Summe steigt dabei von 937 auf 1.207
späte Impulse. Ein einziger Ausbruch kann die Summe dominieren.
Ein stabiler Betrieb folgt aus dem langsameren Lernen allein nicht.

Die Startwerte 101–116 bilden die [Hauptserie](results/main.csv).
Die [zweite Aufnahme](results/controlled.csv) verwendet dieselben
Startwerte. Die 64 Einzelurteile je Spalte sind vier Proben auf je 16
Graphen. Sie sind keine 64 unabhängigen Umwelten.

| Bedingung | Grundansicht | Gemeinsame Änderung | Zweifacher Zoom | Grundansicht mit ortsfestem Cursor |
|---|---:|---:|---:|---:|
| Von Anfang an eingefroren | 0 | 0 | 0 | 0 |
| Nur Gewichtslernen | 1 | 2 | 1 | 3 |
| Ersetzungen ohne gemeinsamen Vorrat | 1 | 1 | 2 | 0 |
| Gleichmäßiger Zugang | 27 | 19 | 12 | 45 |
| Stärkere Quelle links | 28 | 17 | 7 | 44 |
| Stärkere Quelle rechts | 26 | 15 | 15 | 42 |
| Links, paarweise vertauschte Kopien | 2 | 8 | 10 | 1 |

**Räumliche Wirkung.** Links endeten bei stärkerer linker Quelle im Mittel
57,30 % der nach B noch vorhandenen neuen Kontakte, bei stärkerer rechter
Quelle 46,71 %. Die gepaarte Differenz betrug 6,62 bis 13,64 Prozentpunkte.
Mit ortsfestem Cursor lagen die Anteile bei 55,98 und 44,40 %. Die
Verschiebung trat auch dort in 16 von 16 Paaren auf. Die Abbildung
zeigt den Einfluss der fest vorgegebenen Eingangsflächen besonders deutlich.
Eine räumliche Häufung belegt für sich keine funktionale Region.

**Zuordnung und Stabilität.** Mit vertauschten Kopien ergaben sich bei
Wertung gemäß der tatsächlich vorgeführten vertauschten Zuordnung 26
statt 2 Treffer, mit ortsfestem Cursor 44 statt 1. Ein gemeinsamer
Bildreiz allein erklärt die Richtung der Zuordnung schlecht. Ohne
gemeinsamen Vorrat blieben im Mittel 2.989 neue Kontakte erhalten,
bei stärkerer linker Quelle 308. Im ersten Fall gab es in 14 von 16
Läufen Impulse ab 56 ms in mindestens einem Lernfenster und in 6 von 16
auch im späteren Wartefenster. Links waren es 3 und 0. Die Differenz
zum unbudgetierten Arm vermischt Menge und Verteilung der Ersetzungen.
Für die räumliche Frage ist der gleichmäßig versorgte Arm entscheidend.

**Eingriffe.** Die vollständige Unterbrechung neuer erregender Kontakte
nach B senkte die 28 Treffer auf 1. Dieselbe Zahl alter Kontakte an
denselben Empfängern zu unterbrechen ergab 33. Pro Lauf wurden im Mittel
300,5 Kontaktpaare gefunden. Die vollständigen Eingriffe entzogen
unterschiedliche Gewichtssummen von im Mittel 195,0 bzw. 134,7.
Bei paarweise gleichem Abzug von insgesamt rund 134,3 blieben 16 Treffer
nach Abschwächung neuer und 33 nach Abschwächung alter Eingänge.
Die Kandidaten sind nach Ziel und näherungsweise nach Gewicht gepaart.
Laufzeit, tatsächliche Voraktivität und Rolle im Rückkopplungsweg
sind nicht vollständig kontrolliert. Das Alter allein ist keine
nachgewiesene Ursache des Unterschieds.

## Bildübertragung und bisheriger Beobachter

Die [Vergleichsmessung](observer.py) verwendet dieselben gekappten
Kontrastkanäle und die bisherige Konkurrenzregel aus dem
[Generalisierungsversuch](../generalization/README.md).
Die vier bekannten Zeichen werden bei diesem Beobachter einmal in der
Grundansicht angelegt und optional mit Zoom und Schriftart gepaart.
Er hat ein anderes Trainingsprotokoll und eine andere Darstellungsgröße.

| Visuelle Auslese | Gemeinsame Änderung | Zweifacher Zoom | Gemeinsame Änderung, Cursor ortsfest | Zweifacher Zoom, Cursor ortsfest |
|---|---:|---:|---:|---:|
| 2.048 gekappte Kanäle | 5/6 | 4/6 | 6/6 | 5/6 |
| Bisheriger Beobachter mit zeitlicher Paarung | 5/6 | 3/6 | 6/6 | 4/6 |
| 24 aktive Elektroden aus 128 | 2/6 | 1/6 | 6/6 | 5/6 |
| Übrige 320 Zellen im linken Arm | 19/96 | 11/96 | 14/96 | 20/96 |

[Einzelurteile des Beobachters](results/observer.csv). Die erste
Verdichtung verliert schon vor dem neuronalen Lernen Trennbarkeit.
Eine zweite Grenze zeigt sich mit ortsfestem Cursor trotz gut trennbarer
Eingänge. Im linken Arm erreichten bei den zwei ungesehenen Zeichen nur
10/32 bzw. 3/32 interne Antworten die richtige Zuordnung bei bewegtem
Cursor. Keine der 320 Zellen dieses Arms erfüllte in dieser Serie die
strenge Selektivitätsprobe. Bei ortsfestem Cursor waren es insgesamt
drei Zellen über 16 Netze. Es fehlt ein Nachweis stabiler Regionen
mit einer spezifischen kausalen Funktion.

## Folgeversuch mit neuen Startwerten

Die kürzere Auslese entstand aus der Beobachtung, dass die Abschwächung
älterer Kontakte den Gesamtrang verbessern konnte. Im Nachhinein
ergaben sich bei den ersten Startwerten 38 frühe und 28 spätere
Treffer, bei ortsfestem Cursor 59 und 44. Erst danach wurden die
[Zeitgrenzen festgelegt](FOLLOWUP.md) und die Startwerte 201–216 geprüft.
Die Aufnahmen sind weiterhin dieselben. Eigenständige Stichproben
betreffen hier die Ausgangsnetze.

| Stärkere Quelle links, nach beiden Blöcken | Bis 2,1 ms | Unter 16 ms |
|---|---:|---:|
| Grundansicht, Cursor bewegt | 38/64 | 24/64 |
| Gemeinsam veränderte Darstellung | 11/64 | 11/64 |
| Zweifacher Zoom | 22/64 | 17/64 |
| Grundansicht, Cursor ortsfest | 56/64 | 43/64 |
| Gemeinsam veränderte Darstellung, Cursor ortsfest | 43/64 | 27/64 |
| Zweifacher Zoom, Cursor ortsfest | 40/64 | 24/64 |

[Messungen mit bewegtem Cursor](results/next.csv) ·
[Messungen mit ortsfestem Cursor](results/next-controlled.csv)

Eine neue Erregung kann bis 2,1 ms höchstens einen Kontakt durchlaufen
haben. Die Antwort kann auch frühere Aktivität enthalten. Daher wiederholt
die [Auslassung](omission.py) die vollständige Vorgeschichte vor jeder der
vier Proben separat. Nur die jeweils letzte Kopie wird durch Warten ersetzt.
Zählt man allein die zusätzlich aktiven Zellen, bleiben in der Grundansicht
[38 und 24](results/wait.csv) bzw. bei ortsfestem Cursor
[55 und 44](results/wait-controlled.csv) Treffer übrig.
Die frühere Auslese ist eine externe Messung. Eine selbst entwickelte
neuronale Entscheidung über den geeigneten Zeitpunkt steht aus.

### Aktiver zweiter Block gegen eingefrorene Fortsetzung

Der erste Block beginnt je nach Reihenfolge mit i und m (A) oder c und x (B).
Beide Fortsetzungen sehen dieselbe zweite Darbietung. Im eingefrorenen Arm
bleiben die strukturelle und die Gewichtsplastizität ab dem zweiten Block
ausgeschaltet. Alle vorausgehenden Lernfenster und Zwischenproben müssen
übereinstimmen. Erhalt zählt die bereits vor dem zweiten Block richtigen
und danach immer noch richtigen ersten Wirkungen. Zugewinn zählt bei den
zweiten Wirkungen ausschließlich Wechsel von vorher falsch zu danach richtig.

| Aufnahme und Reihenfolge | Erhalt früh | Zugewinn früh | Erhalt lang | Zugewinn lang |
|---|---:|---:|---:|---:|
| Cursor bewegt, A → B | 25/25 | 12/32 | 13/19 | 9/32 |
| Cursor bewegt, B → A | 25/25 | 12/31 | 8/16 | 7/29 |
| Cursor ortsfest, A → B | 32/32 | 23/31 | 24/31 | 19/31 |
| Cursor ortsfest, B → A | 32/32 | 25/30 | 23/29 | 12/30 |

Bei eingefrorener Fortsetzung blieben in allen Zeilen alle anfangs
richtigen ersten Effekte erhalten. Keine zuvor verfehlte zweite Wirkung
kam hinzu. Bei bewegtem Cursor und A → B vereinten 9/16 Netze im frühen
Fenster mindestens einen Erhalt und einen Neuerwerb. Nur 2/16 behielten
beide ersten und lernten beide zweiten Effekte. Bei ortsfestem Cursor
waren es 13/16 und 10/16.

[Erhalt mit bewegtem Cursor](results/memory.csv) ·
[Erhalt mit ortsfestem Cursor](results/memory-controlled.csv)

Die beiden Zeitfenster beginnen mit unterschiedlich vielen richtigen
Zuordnungen. Ein verlorener Rang im längeren Fenster beweist keine
physische Löschung des frühen Musters. Zwischen Prüfung und Folgeprüfung
liegen 24 Lernfenster. Eine Aussage über lange Nutzungszeiten, vollständige
Befehle, Handlungsplanung oder selbstständige Fehlerkorrektur wäre verfrüht.

### Wachsen während des Betriebs

Sechs räumlich begrenzte Quellen an den Achsen bei ±3 haben Radius
6,4 und je zwei Vorratseinheiten. Eine Einheit wächst pro Fenster nach.
Sechs zentrierte, gleich zugängliche Quellen liefern die Kontrolle.
In der Grundansicht erzielten diese Bedingungen früh 33 und 32 Treffer,
bei ortsfestem Cursor 53 und 54. Die Lage der Quellen allein verlieh
keinen konsistenten Vorteil.

In einem weiteren Arm wird nach der ersten Prüfung das lokale Gewebe
ohne Neustart um eine Ebene bei z = 4,5 erweitert. Die Zellzahl wächst
von 512 auf 576, die Kontaktzahl von 8.192 auf 9.216. Der Versuch gibt
die Geburt vor. Neue Zellen ziehen Eingänge nach denselben Regeln und
erhalten keine zusätzlichen Elektroden. Bei der Geburt besitzen sie keine
Rückkontakte. Alle 96 Graphen je Aufnahme waren zu Beginn, vor der
möglichen Erweiterung und am Ende schwach zusammenhängend.

| Ergebnis der Erweiterung | Cursor bewegt | Cursor ortsfest |
|---|---:|---:|
| Netze mit Impulsen neuer Zellen in B | 7/16 | 7/16 |
| Netze mit neuem Rückkontakt zu alten Zellen | 4/16 | 3/16 |
| Zahl dieser Rückkontakte über alle 16 Netze | 13 | 9 |
| Frühe Treffer vor Entfernung der Rückkontakte | 31/64 | 53/64 |
| Frühe Treffer nach Entfernung der Rückkontakte | 31/64 | 54/64 |

Bei bewegtem Cursor blieb jedes frühe Trefferurteil gleich. Mit
ortsfestem Cursor wechselten drei Urteile. Die Differenz von einem
Treffer verdeckt gegenläufige Änderungen. Eine Rückwirkung auf die
Entwicklung über die Nutzung derselben Vorräte kann die spätere
Unterbrechung nicht erfassen. Der Vergleich mit unveränderter Zellzahl
mischt außerdem den Effekt der Erweiterung mit geänderten Kennungen und
späteren Zufallsziehungen.

## Nächste falsifizierbare Fragen

1. **Verdeckt spätere Aktivität das früh erworbene Muster?** Eine lokale
   verzögerte Hemmung nach der ersten Aktivierung gegen gleich starke
   zeitlich versetzte Hemmung prüfen. Ein Vorteil müsste im langen Fenster
   bestehen und die früh gemessene Zuordnung erhalten. Die Zeitgrenze
   darf dem Modell dabei keine richtige Antwort verraten.
2. **Begrenzt die geringe Aktivierung der neuen Schicht deren Anschluss?**
   Kurze, ungerichtete Reize nach der Geburt mit gleicher Dosis in einer
   alten Schicht vergleichen. Mehr Rückkontakte genügen als Erfolgskriterium
   nicht. Ihre selektive Unterbrechung müsste auch die Reizantwort verändern.
3. **Wie viel Unterscheidbarkeit verliert der feste Eingang?** Bei gleicher
   Zahl aktiver Elektroden die feste Verdichtung gegen lokal lernende
   Rezeptorverbindungen prüfen. Neu aufgenommene Ansichten und Zeichen
   vor jeder Anpassung abtrennen. Den bisherigen Beobachter beibehalten.

## Reproduktion

Die [auf vier begrenzten Eingangsaktivitäten](results/keyboard.json)
und die [Cursor-Kontrolle](results/cursor.json) enthalten die tatsächlich
für den Versuch benötigten Kanäle. Der Versuchscode verwendet die
Zeichennamen zur Darbietung und Auswertung. Im nativen Gewebe kommen
nur die Aktivitätszahlen und gegebenenfalls die Nummer der Kopie an.
Vollbilder, Gastvideos und Netzzustände bleiben im lokalen Messarchiv
`DebianEntwicklung/Gewebe-01`. Der Ausgangsstand war NERVA `24b8b89`,
NERVA_Modell `4b167dd`, NERVA_Math `1eb4627`, jeweils mit den
Ergänzungen für LR-0072. Die mathematische Untersuchung liegt in
NERVA_Math unter `research/investigations/LR-0072.md`.

Aus `NERVA_Modell/research` mit Python 3, Pillow und benachbartem
NERVA-Checkout ausführen. Die Wiedergabe erzeugt
einen neuen Ausgabeordner. Die elf Tabellen müssen bytegenau passen.

```bash
cargo build --offline --locked --release --example morphogenesis --example generalization
cargo test --offline --locked --example morphogenesis --example generalization
python3 -m morphogenesis.replay results/gewebe-pruefung
python3 -m morphogenesis.report morphogenesis/results/{main,controlled,next,next-controlled,memory,memory-controlled,wait,wait-controlled}.csv
python3 -m morphogenesis.figure results/gewebe-pruefung > results/gewebe-pruefung/field.svg
cmp morphogenesis/results/field.svg results/gewebe-pruefung/field.svg
```

Mit der vollständigen Python-Umgebung des Debian-Labors prüft optional
`--archive /pfad/zu/Gewebe-01` zusätzlich beide
Aufnahmeprotokolle und kodiert sämtliche gesicherten Bildpaare erneut.
Der Vergleich erfolgt gegen die archivierten Kanäle.
[Aufnahme](capture.py) und [Gastaufbau](../generalization/debian.py)
verwenden eine eigene netzlose `generalisation-*`-Kopie des ruhenden
H277-Gastes. Die zweite Aufnahme erhält zusätzlich `--matched`.
Die Wiedergabe aus den Kanaldateien benötigt keinen laufenden Gast.
