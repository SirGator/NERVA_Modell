# Warum bleibt NERVA Sensory stumm, obwohl der Kern arbeitet?

**Literaturrecherche, Codeprüfung und Gegenversuche am regulären Modell**

Stand 30. Dezember 2026 · [Forschungsziel](SENSORY_LANGZEITFORSCHUNG_GOAL.md) ·
[Debian-Protokoll](SENSORY_DESKTOP_RESEARCH.md) ·
[Zeitfenster, Auswahl und Arbeitsgedächtnis](REGIONEN_TEST.md) ·
[Vorab festgelegte Vergleiche](sensory_model/SENSORY_DIAGNOSE_PLAN.md)

**Der wichtigste Befund ist eine Lücke zwischen Bedarf und möglicher
Anpassung.** Wenn eine Motorzelle zu wenig Eingang erhält, kann ihr
Bedarf an neuen Verbindungen steigen. Die automatische Entwicklung
bildet derzeit nur Kontakte zwischen Kernzellen. Gleichzeitig kann
bei geringer Feuerrate der Ausgleich eines negativen Eigenstroms
ausbleiben. Ein Teil der beobachteten Stille lässt sich in Kopien des
Modells ohne Änderung eines Gewichts aufheben. Das gilt für bestimmte
Zustände und Bilder. Es ist noch offen, ob eine vorher gelernte
Handlung zurückkehrt.

**Die zweite Schwierigkeit tritt sogar bei dauernder Ausgabe auf.**
Ein Lernbeitrag kann angefordert werden, im Zahlenformat verloren
gehen, nur die Zeit eines Impulses verschieben oder die gewählte Taste
ändern. Erst eine Aufgabe mit überprüfbarer Konsequenz zeigt, ob die
veränderte Wahl nützt. Für eine 30-Tage-Studie brauchen wir an jedem
Messpunkt mehrere dieser Nachweise.

| Beobachtung | Belastbarste Einordnung | Welcher Vergleich entscheidet weiter? |
|---|---|---|
| Kern aktiv, Motorik still | Bild, Stärke der Zuflüsse und Eigenstrom kommen alle infrage. | Dieselben Bilder am selben Zustand mit einzeln veränderten Motorströmen bzw. Gewichten. |
| Motorimpulse ohne ausgegebenen Kanal | Ausleseschwelle, Sperre oder Konkurrenz sind möglich. | Vollständigen Motorvektor mit Vorschlag und tatsächlich versandten Ereignissen vergleichen. |
| Neue Gewichte, gleiche Wahl | Der veränderte Kontaktweg erreicht die Entscheidungsgrenze eventuell nicht. | Je Projektion Beiträge, gespeicherte Gewichte und Impulszeiten prüfen. Endgewichte auf Kopien in beide Richtungen tauschen. |
| Andere Taste nach dem Lernen | Die Wahl hängt von der Vorgeschichte ab. | Eine abweichende Wirkung verlangen, Handlung und Wirkung entkoppeln, unbekannte Darstellung prüfen. |
| Frühere Leistung fällt weg | Abruf, innere Darstellung, Bedienung und weitere Lernfähigkeit können getrennt ausfallen. | Gegensätzliche Lerngeschichten, eingefrorener Abruf und gepaarte Wiederlernkurven. |
| Neue Kontakte überqueren Grenzen | Räumliche Suche kann den Befund erzeugen. | Tatsächlich freie Nachbarn und entfernungsgleiche Alternativen verwenden. |
| Lange Laufzeit und große Protokolle | Ein Teil ist Mess- und Gastzeit. | Vier Uhren, vollständiger Wiederanlauf und Speicherprobe vor jeder Laufzeitstufe. |

## 1. Was im Debian-Gast wirklich ausfiel

In der fortgesetzten Basislinie blieben [fünf Blöcke mit insgesamt
12.000 Fenstern](SENSORY_DESKTOP_RESEARCH.md#L3640-L3665) ohne
Motorausgabe. Die [vierte](SENSORY_DESKTOP_RESEARCH.md#L4150-L4159)
und [fünfte Blockgrenze](SENSORY_DESKTOP_RESEARCH.md#L4638-L4648)
liegen bei 1.718,4 und 1.838,4 Modellsekunden. Die fünf Blöcke umfassen
zusammen zehn Minuten neuronaler Zeit. Die parallele Kontrolle
reproduzierte den Verlauf. Zwei identische Instanzen können denselben
Fehler reproduzieren. Sie sind eine Kontrolle des Ablaufs und zählen
als **eine** Lerngeschichte.

Drei ältere Vergleiche grenzen den Ort des Problems ein.

* **Die Szene zählt.** Nach 278,4 Modellsekunden führten 55 von 64
  hellen Firefox-Bildern zu einer Ausgabe, nach 518,4 Sekunden noch
  18. Bei der dunkleren Dialogfolge blieben es an beiden Grenzen
  null. [Gekreuzte Zustände und Kamerafolgen](SENSORY_DESKTOP_RESEARCH.md#L1126-L1151)
* **Der Zustand zählt.** An der späten Grenze waren alle 105
  Eigenströme negativ. Eine einmalige Verschiebung bis null brachte
  beim gehaltenen Dialog 24 von 24 aktiven Fenstern, bei Schwarz
  keines. Mit der vorhandenen laufenden Motorregel ergaben sich bei
  Eingangsgrenze 35 im Dialog 62 von 72 und bei 50 null, bei Schwarz
  jeweils null. Die Gewichtssumme blieb bei 29,5494. Die drei
  erfolgreichen Grenzproben gehören zur selben Trajektorie.
  [Eingriffe und Kontrollen](SENSORY_DESKTOP_RESEARCH.md#L1152-L1203)
* **Die Auslese ist eine weitere Stufe.** In einem späteren
  eingefrorenen Vergleich mit 120 wechselnden Bildern und aktiver
  Motorregel gab es 119 Fenster mit Motorimpulsen und 118 mit
  ausgegebenen Tasten. Ohne diese Regel waren beide Zahlen 36.
  [Getrennte Zählung](SENSORY_DESKTOP_RESEARCH.md#L3518-L3558)
  Im [echten Rückkopplungsversuch](SENSORY_DESKTOP_RESEARCH.md#L1237-L1268)
  schloss eine frühe Eingabe den Dialog. Ab da sahen die Versuchsarme
  unterschiedliche Bilder.

Eine Änderung im Inneren kann für den Ausgang unsichtbar bleiben.
[Kaufman et al. (2014)](https://www.cnbc.cmu.edu/braingroup/papers/kaufman_etal_2014.pdf)
untersuchen, wie sich bei der Bewegungsvorbereitung Populationsaktivität
ändern kann, ohne eine entsprechende Muskelreaktion auszulösen.
Die Übertragung auf NERVA beschränkt sich auf die Messidee. Um einen
vergleichbaren mathematischen Unterraum zu behaupten, müsste man erst
die Abbildung auf den Motorvektor und ihre Gültigkeit über wechselnde
Zustände bestimmen. Eine Schwelle oder ein Gleichstand beim Dekodieren
reicht bereits für gleiche Tasten.

## 2. Der lokale Mechanismus hinter der Stille

### Weshalb 35 einmal helfen und ein anderes Mal wirkungslos bleiben kann

Die [Modellparameter](../Modell/src/model.rs#L147-L174) setzen eine
Wartung alle 100 ms, eine Zielfeuerrate von 8 Hz und eine
Eingangsgrenze von 50. Die Eingangsschätzung `x` stammt aus
[absoluten Eingangsbeiträgen](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/core/neuron.rs#L572-L582)
mit [zeitlicher Normierung](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/core/dynamics.rs#L496-L501).
Sie ist eine lokale gewichtete Größe pro Sekunde. Eine Beobachtung
`x = 42` bedeutet weder 42 motorische Impulse noch 42 wirksame
erregende Impulse. Vorzeichen, Verzögerungen und zeitliche Bündelung
entscheiden mit.

Bei einer Feuerrate `f < 8` und vor Begrenzung der Werte gilt für
einen Wartungsschritt nach der
[implementierten Regel](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/homeostasis.rs#L145-L195)
folgende Rechnung.

| Bereich der Eingangsschätzung | Eigenstrom bei Grenze 50 | Eigenstrom bei Grenze 35 |
|---|---|---|
| `x < 35` | bleibt gleich | bleibt gleich |
| `35 ≤ x < 50` | bleibt gleich | steigt um `0,5 × (8 − f) × Δt` |
| `x ≥ 50` | steigt um denselben Betrag | steigt um denselben Betrag |

Beispiel mit `x = 42`, `f = 0` und `Δt = 0,1 s`. Bei 35 steigt
der Strom um 0,4 bis zur Stromobergrenze, bei 50 um null. Der
Strukturtrieb ändert sich in beiden Fällen um
`0,002 × (Grenze − x) × Δt`, also um −0,0014 bzw. +0,0016.
Bei hoher Feuerrate greift ein zusätzlicher gedämpfter Term.
Deshalb beschreibt die Tabelle nur den angegebenen Fall. Ein Wert am
Beginn einer Probe sagt auch nicht, welche Zellen später die Grenze
überschreiten.

Bei der alten Dialogprobe lag `x` für alle Motorzellen zwischen
39,88 und 47,53. An [drei später verglichenen Blockgrenzen](SENSORY_DESKTOP_RESEARCH.md#L1544-L1556)
blieben die Eigenströme je Zelle bitgleich, der Median lag bei −5,072.
Schließlich erreichten alle 105 Motorzellen den maximalen Strukturtrieb.
Die [Suche nach neuen Kontakten](../Modell/src/model.rs#L1408-L1444)
läuft nur für Verarbeitungszellen über den räumlichen Kernindex.
Der Bedarf eines Motorneurons kann folglich in dieser Version keinen
neuen direkten Kern-Motor-Kontakt erzeugen. Indirekte Änderungen seiner
Eingänge durch den Umbau des Kerns bleiben möglich.

### Was die Forschung dazu beiträgt

[Zenke, Hennequin und Gerstner (2013)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003330)
zeigen in rekurrenten Impulsnetzen, wie die zur Stabilisierung nötige
Geschwindigkeit der Aktivitätsschätzung von der Lern- und Netzdynamik
abhängt. [Zenke, Agnes und Gerstner (2015)](https://pubmed.ncbi.nlm.nih.gov/25897632/)
untersuchen das Zusammenwirken mehrerer schneller und langsamer
Plastizitätsprozesse bei Aufbau und Abruf von Zellverbänden.
[Simulationen zur Erholung nach Eingangsverlust](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1008996)
zeigen, wie der zugelassene Umbau den Verlauf der Erholung mitbestimmt.
Diese Modelle liefern keine allgemeingültige Zahl für NERVAs
Eingangsgrenze.

**Konsequenz für den nächsten Messpunkt.** Bei jeder Wartung je
Motorzelle die Eingangs- und Feuerschätzung, den Term für die
Stromänderung vor und nach Begrenzung, den Abstand zur Schwelle,
die Zahl verfügbarer Quellen und die Zeit am maximalen Strukturtrieb
protokollieren. Die Hauptlinie bleibt unverändert. An einer Kopie
gezielt nur einen dieser Faktoren variieren. Als Widerlegung einer
reinen Stromerklärung genügt ein Bereich mit ausreichender
Eingangsaktivität, in dem eine vollständige Stromfreigabe die
Ausgabe weiterhin nicht reaktiviert.

Die Gegenprobe mit den [ursprünglichen Zuflussgewichten](SENSORY_DESKTOP_RESEARCH.md#L793-L832)
machte aus einem einzelnen Motorimpuls 3.329 in acht Fenstern.
Bei einer [anderen Aufgabe mit zwei Ausgängen](observatory/DELAY.md)
kehrten nach Gewichtsrestauration alle 32 Reaktionen zurück, aber
nur zwei von vier Fällen waren richtig. Ein Eingriff kann die
Ausgabe übersteuern. Deshalb stets auch die Verteilung der
Impulszahlen, die Vielfalt der Tasten, Leerversuche, Fehlhandlungen
und die Wirkung im Gast erfassen.

## 3. Neue Gegenprobe mit zwölf Starts · Wo die Grenze 35 nicht hilft

Die [Versuche B und D](observatory/MOTOR_INPUT.md) verwenden das
reguläre Desktop-Modell mit gespeicherten Bildern, ohne laufende VM.
Bei vier Kombinationen von Auflösung und Projektion lernte jedes Netz
60 Modellsekunden. Es erhielt eine Kopie der vorgeschlagenen Kanäle,
aber keine durch die Handlung veränderte Szene. Die erneute Rechnung
der zwölf Hauptläufe ohne Zwischenhalt reproduzierte die fortgesetzte
Rechnung einschließlich der Endzustände.

* **64 × 64 verteilt.** Unter beiden Eingangsgrenzen gab es beim
  archivierten VGA-Bild in jedem Start gleich viele aktive Fenster.
  Sieben der zwölf Starts erreichten schon 72 von 72. Bei den übrigen
  fünf wäre eine Steigerung möglich gewesen. Keine Motorzelle lag am
  Ausgangspunkt im oben beschriebenen Erholungsbereich. In den
  864 Prüffenstern änderte sich nur ein Motorzählvektor und keine
  Kanalauswahl. Im Median beteiligten sich 49 von 105 Zellen mit
  einem Impuls und 22 Kanäle an einer Ausgabe.
* **64 × 64 lokal.** In 250 der 864 Prüffenster änderte sich die
  Auswahl. Die Zahl aktiver Fenster änderte sich nur für einen Start
  um −1. Die beiden Projektionen unterscheiden sich zugleich bei
  sensorischer Zuweisung, Zahl der motorischen Quellen und
  entfernungsabhängiger Dämpfung.
* **16 × 16 verteilt.** Die unveränderte Kopie hatte im Median drei
  aktive Fenster, nach einmaliger Aufhebung negativer Motorströme
  neun. Die Grenzen 35 und 50 erreichten beide drei. Eine direkte
  Freigabe und eine eingangsabhängige Regel wirken verschieden.
* **Bildort.** Bei 64 × 64 verteilt änderte die Verschiebung in beiden
  Richtungen die Wahl in 863 von 864 Fenstern. Schon zeitversetzte
  Vergleiche innerhalb derselben Bilder unterschieden sich in 846
  von 864 Paaren. Aussagekräftiger war die nachträglich untersuchte
  Häufigkeit der einzelnen Kanäle. Der Abstand ihrer Anteile
  erreichte im Median 5,62 zwischen den beiden Bildlagen und 1,24
  innerhalb. Alle zwölf Starts zeigten diese Richtung. Der Abstand
  summiert über mehrere gleichzeitig mögliche Kanäle.

Das VGA-Bild hat nur 2.176 nichtschwarze Pixel. Der ältere Debian-Fall
mit langem Vorlauf, stark geschwächten Motorzuflüssen und anderen
Szenen gehört zu einer anderen Situation. Wir haben nachgewiesen,
dass sich der Nutzen des Eingriffs nicht generell übertragen lässt.
Für eine Entscheidung im Gast fehlen mehrere unabhängige
Wiederholungen derselben Dialogaufgabe mit verschiedenen Vorgeschichten.

## 4. Wo ein Lernbeitrag verloren gehen kann

### Vor der Speicherung

Bei der Dreifaktorregel markiert eine lokale Lernspur vorangegangene
Aktivität. Ein späteres Signal bestimmt mit, welcher Beitrag angewandt
wird. [Gerstner et al. (2018)](https://www.frontiersin.org/journals/neural-circuits/articles/10.3389/fncir.2018.00053/full)
erklären den Mechanismus und seine Zeitabhängigkeit. In NERVA muss
man dazu mindestens drei Uhren unterscheiden.

| Vorgang | Konfiguration im untersuchten Fall | Bedeutung |
|---|---:|---|
| Paarbildung | [20 ms](../Modell/src/model/config.rs#L105-L119) | Zeitlicher Bezug zwischen prä- und postsynaptischen Impulsen |
| Dreifaktorspur | [500 ms](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L72-L88) | Wie lange ein markierter Beitrag auf ein Signal reagieren kann |
| Nutzen für die Entwicklung | [20 ms und 500 ms](../Modell/src/model.rs#L506-L518) | Eigene Spur und eigenes Gedächtnis der Bewertung für den Strukturumbau |

Bei rein exponentiellem Abklingen mit 500 ms Zeitkonstante stehen nach
100 ms noch rund 82 %, nach 500 ms 37 % und nach 2 s rund 1,8 % der
ursprünglichen Spur zur Verfügung. Neue Ereignisse verändern diese
Rechnung. Die Zeit bezieht sich auf das Modell. Die [Implementierung](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/learning/pair_stdp.rs#L681-L711)
integriert über Zeitintervalle. Ein kleiner momentaner Rest
bedeutet keine rückwirkende Löschung früherer Beiträge.

Die [Rezeptorprofile](../Modell/src/model/topology.rs#L135-L142)
sind entscheidend. In der geprüften Schaltung erhalten nur
Verarbeitungszellen die besonderen Rezeptoren. Bei
Dreifaktorlernen ist der lokale Modulationsfaktor der Motorzellen
daher null. Ohne anderen Gewichtsschreiber und mit anfänglich
leerem Rundungsrest bleibt jedes ihrer Zuflussgewichte gleich.
Bei der direkt wirkenden Paarregel ist ein lokaler Paarbeitrag
auch bei null Modulation möglich. Das [kortikale Standardprofil
ohne Feld](../Modell/src/model.rs#L447-L466) wählt die Paarregel.
Die Dreifaktorbeobachtung erklärt damit nicht die Stille der
gesamten kortikalen Basislinie.

### Bei der Speicherung

Beim [VGA-Gast mit Start 42](sensory_model/visual_spacing.md)
lagen sämtliche 55.330.410 geprüften Einzelbeiträge unter der
jeweiligen Schwelle für eine direkte Rundung zum nächsten
darstellbaren Gewicht. Der Abstand zum größten noch wirkungslosen
Beitrag ist abhängig von Gewicht und Richtung. Die [mathematische
Analyse kleiner Additionen](https://eprints.maths.manchester.ac.uk/2778/)
und [Untersuchungen begrenzter Gewichtsauflösung bei STDP](https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2012.00090/full)
beleuchten dieses Problem mit anderen Rechenverfahren.
Der Nachweis für NERVA stammt aus den gemessenen Beiträgen selbst.

Die [Gegenprobe mit Restbeträgen](sensory_model/visual_carry.md)
lieferte nach zwei Blöcken 105.040 geänderte Endgewichte gegenüber
50.532 bei direkter Speicherung. Bei 2.304 Testbildern unterschieden
sich elf Kernimpulsfolgen und acht Motorimpulsfolgen zwischen den
Speicherverfahren. Die Tasten blieben gleich. Eine ausschließlich
numerische Reparatur reicht in diesem Versuch also nicht für eine
andere Handlung.

### Zwischen Impuls und Entscheidung

In einer [gesonderten Integrationsprobe](SENSORY_DESKTOP_RESEARCH.md#L4158-L4189)
blieben alle 2.338 geprüften Spannungsunterschiede kleiner als
der jeweilige Schwellenabstand. Elementar gilt bei einer Schwelle
$T$ und einem Entscheidungswert $v$ abseits der Schwelle, dass
$|\Delta v|<|T-v|$ einen Wechsel der Seite von $T$ ausschließt.
Bei rekurrenter Rückkopplung müsste man diese Bedingung für jedes
spätere Ereignis erneut prüfen.

Bei der Auswahl folgen weitere Grenzen. Der [ISO-105-Prüfer](sensory_model/audit_visual_placement.py#L90-L102)
zählt gewöhnliche Tasten getrennt von Modifikatoren und verlangt
bei gleicher Impulszahl einen eindeutig frühesten Impuls. Eine
ausgegebene Modifikatortaste kann daher mit einem ungelösten
Gleichstand der gewöhnlichen Tasten zusammenfallen. Der
[Desktop-Decoder](observatory/DESKTOP_MOTOR.md) hat eigene
Richtungs- und Tastengruppen. Einen Befund zum einen Decoder
muss man am anderen gesondert prüfen.

### Welcher Weg die geänderte Auswahl erklärt

Die [Vergleiche A, C und E](sensory_model/visual_paths.md) verwenden
eine feste Verschaltung bei 16 × 16 RGB-Bildpunkten. 288
Wiederholungen reproduzierten die jeweiligen Referenzantworten.
Bei beiden Dreifaktorvarianten blieb die Wahl gegenüber derselben
Bildfolge mit festen Gewichten in allen 2.304 Prüfungen gleich.
Bei der Paarregel änderte sie sich in 54 Prüfungen. Nur in 18
davon wechselte eine gewöhnliche Taste zu einer anderen gewöhnlichen
Taste. Aus der Anzahl geänderter Gewichte lässt sich daher nur
schwer ableiten, was ein Beobachter am Desktop bemerken würde.

In 23 Starts außerhalb des Pilotversuchs gab es 48 Unterschiede.
Beim gegenseitigen Tausch der Motorgewichte folgte die Antwort
in neun Fällen in beiden Richtungen den ausgetauschten Gewichten.
In 39 behielt der Empfänger seine Wahl. Woher kam sie?

Für die genauere Prüfung bilden wir alle 16 Kombinationen aus
Bildgewichten, Kerngewichten, Motorgewichten und restlichem Zustand
der trainierten bzw. der unveränderten Kopie. Ein Teil erklärt
den Unterschied allein, wenn die Wahl in **jeder** Kombination
ausschließlich seiner Herkunft folgt. Bei zwölf neuen Starts
unterschied sich die Wahl in **25 von 1.152 Prüfungen**. Davon
folgten 13 allein dem Kern, sieben allein dem Bildweg und fünf
mehreren Faktoren. Bei elf weiteren Prüfungen blieben die beiden
ursprünglichen Wahlen gleich, einzelne gemischte Zustände wichen
aber ab. Ein gleiches Ergebnis kann also Änderungen auf mehreren
Wegen verdecken.

Die zwei ursprünglichen Wahlen hatten hier keine vorgegebene
Bewertung. Erfolg oder Misserfolg bei einer echten Handlung bleibt
eine getrennte Frage. Die [Aufteilung in vier Teile mit Zellgruppen](REGIONEN_UND_GEWEBE.md)
veränderte die Antwort in dieser Bildserie schon bei festen Gewichten
wesentlich häufiger als die kurze Lernphase.

## 5. Wann eine Ausgabe Handlungserwerb zeigt

Eine Aktionskopie informiert das Netz darüber, was es getan hat.
Dass die Handlung nützlich war, muss aus späterer Erfahrung
erschließbar sein. [Frémaux, Sprekeler und Gerstner (2010)](https://pubmed.ncbi.nlm.nih.gov/20926659/)
zeigen, wie bei belohnungsmodulierter STDP ungerichtete Änderungen
und die Wahl eines erwarteten Referenzwerts das Lernen beeinflussen.
Ein [spikendes Actor-Critic-Modell](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1003024)
illustriert eine explizite Zuordnung in kontinuierlicher Zeit.
Eine vergleichbare interne Bewertung im freien Debian-Gast ist
noch nachzuweisen. Das Forschungssystem soll keine externen
Lösungsinformationen an die Zellen geben.

Die [ältere F7-Beobachtung](SENSORY_DESKTOP_RESEARCH.md#L4315-L4338)
ist ein gutes Beispiel. In elf von 13 Fenstern mit F7 im sichtbaren
Kontext folgte ein Dialogmarker. Die zeitliche Beziehung ist
interessant. Die Taste könnte aber ohne gelerntes Ziel häufig sein.
Aus der [Forschung zu Handlung und Ergebnis](https://www.sciencedirect.com/science/article/pii/S0896627319307986)
folgt ein stärkerer Test. Verändere gezielt, ob die Handlung ihre
Wirkung verursacht. Prüfe, ob das Netz die Handlung künftig anders
einsetzt.

| Versuch | Was bleibt gleich? | Was wird geprüft? |
|---|---|---|
| A und B mit entgegengesetzter Wirkung | Bilder, Tastatur, Häufigkeit der Wirkungen | Passt sich die Wahl an die tatsächlich erfahrene Wirkung an? |
| Passiv abgespielte Bildfolge | Sichtbare Bildfolge eines aktiven Arms | Genügt Sehen ohne eigene Kontrolle? |
| Zeitlich vertauschte Aktionskopien | Menge der Bilder und der ausgeführten Kanäle | Ist die richtige zeitliche Zuordnung erforderlich? |
| Gelegentliche Auslassung oder Wirkung ohne Handlung | Kontext und bisherige Lerngeschichte | Ändert sich eine Folgenerwartung, bevor ein neues Bild eintrifft? |
| Geänderte Oberfläche und Rückkehr | Funktionsregel und zulässige Wege | Bleibt die Beziehung bei veränderter Darstellung abrufbar? |

Die Bildfolge eines aktiv handelnden Gasts und die einer zweiten
aktiv handelnden Variante können nach dem ersten Unterschied
auseinanderlaufen. Deshalb eine aktive Studie mit eigener Umwelt
und eine separate Gegenprobe mit denselben aufgezeichneten Bildern
führen. Erfolg, Fehlhandlung, Auslassung, reine Modifikatoren,
Gleichstand und Latenz gemeinsam berichten. Die externe Bewertung
liest die Wirkung erst nach der Entscheidung.

## 6. Was bleibt, wenn eine Antwort verschwindet?

Eine brauchbare Beobachtungseinheit ist die **einzelne Beziehung**
in einer Lerngeschichte, etwa die Wirkung derselben Taste in zwei
Kontexten. Zu Beginn wird festgelegt, welche Bilder zum Üben dienen
und welche Orte, Darstellungen und Kombinationen bis zum Test
unbekannt bleiben. Ein zusätzlicher Test verlangt, eine ausgelassene
Folge vor ihrer Anzeige aus Kontext und Handlung abzuleiten.

Zwei Ergebnisse im kleineren Sensory-Versuch helfen bei der Deutung.

* Bei zwei gegensätzlichen Vorgeschichten brachte die einmalige
  Anhebung der Vorhersageschwelle um 0,55 in **225 von 864 Fällen**
  beide früheren Regeln zurück. Die Gewichte blieben gleich. An der
  Auswahlpopulation ergab derselbe Eingriff null vollständige
  Rückkehrfälle. Das ist [Evidenz für beeinträchtigten Abruf](sensory_model/question_shift_confirmation.md).
  Die übrigen Fälle bleiben offen.
* Beim [Wiederlernen nach 192 Gegenübungen](sensory_model/reacquisition.md)
  betrug der Vorsprung der ursprünglichen Positionserfahrung im
  Zeitmittel 7,03 Prozentpunkte gegenüber einer Gruppe mit derselben
  Gegenübung allein. Gegenüber einem frischen Netz lag dieselbe
  Lerngeschichte **6,74 Punkte zurück**. Beide Kontrollen sind
  erforderlich. Ein Rest der alten Erfahrung kann nützlich sein,
  während andere Folgen derselben Geschichte stören.

### Wie sich die vier Arbeitshypothesen auseinanderhalten lassen

| Muster | Stärkste vertretbare Aussage | Gegenprobe |
|---|---|---|
| Geübte Fälle gelingen, Transfer misslingt | Mit Auswendiglernen vereinbar | Sichtbarkeit und Erreichbarkeit der neuen Antworten separat bestätigen. |
| Geübte und unbekannte Kombinationen gelingen, ausgelassene Folge wird rekonstruiert | Evidenz für eine übertragbare Beziehung | Gleich häufige Antworten und wechselnde oberflächliche Merkmale verwenden. |
| Leistung bricht nach B ein und kehrt ohne Nachlernen selektiv zurück | Ein Teil der alten Information war noch zugänglich zu machen. | Denselben Eingriff auf Gegenhistorie, fremde Region und untrainierte Kopie anwenden. |
| Abruf, Rekonstruktion und Wiederlernvorsprung fehlen | Kandidat für den Arbeitsbegriff „entverstanden“ | Neue gleich schwere Aufgabe, alternative Auslese und längere Wiederlernkurve prüfen. |

Ein endlicher Satz misslungener Eingriffe beweist keine vollständige
Löschung. Eine nachträglich trainierte Auslese kann dagegen noch
Information erschließen, die dem bestehenden Motorweg fehlt. Diese Unterscheidung
untersuchen [Davari et al. (2022)](https://openaccess.thecvf.com/content/CVPR2022/papers/Davari_Probing_Representation_Forgetting_in_Supervised_and_Unsupervised_Continual_Learning_CVPR_2022_paper.pdf).
Bei der nachträglichen Auslese sind getrennte Trainings- und Testfälle
und eine Kontrolle mit vertauschten Zuordnungen nötig. Die Auslese
bleibt außerhalb des handelnden Netzes.

**Wiederlernen messen.** Für jeden unabhängigen Start bestimmt man ab
dem ersten erneuten Kontakt mit A den Leistungsmittelwert über ein
festes Übungsbudget und die Zeit bis zu einem vorher festgelegten,
mehrfach bestätigten Zielwert. Wer ihn nicht erreicht, geht mit der
vollen Beobachtungszeit als rechtszensierter Fall ein. Schon bei der
ersten Aneignung Lernzeit und Schwierigkeit je Aufgabe mitprotokollieren.
[Hacohen und Tuytelaars (2025)](https://proceedings.mlr.press/v267/hacohen25a.html)
fanden in ihren Aufgaben einen Zusammenhang zwischen schneller
Aneignung und geringerem Vergessen. Auch eine schnellere erneute
Handlungswahl kann einen Vorsprung erzeugen, wie
[Morehead et al. (2015)](https://ivrylab.berkeley.edu/files/organized_pubs_pdfs/2015_morehead_ivrysavings_upon.pdf)
für menschliche Bewegungsanpassung zeigen.

**Neue Lernfähigkeit separat testen.** An jedem Messpunkt wird eine
bislang unbekannte Aufgabe C auf einer Kopie geprüft. Ein Rückgang
auch dort stützt die Vermutung einer allgemein geringeren Lernfähigkeit.
[Dohare et al. (2024)](https://www.nature.com/articles/s41586-024-07711-7)
beschreiben dieses Problem beim fortlaufenden Training tiefer Netze.
Am durchgehend lernenden Hauptnetz bleiben alle Zellzustände und
Lernspuren erhalten.

**Ruhe kontrollieren.** Eine schwarze Anzeige kann einen wirksamen
Eingang bilden. Vier Kopien erhalten gleich lange Phasen mit
schwarzem Bild, angeglichener unstrukturierter Reizung, früherer
Bildfolge oder angehaltener Eingabe bei weiterlaufender Dynamik,
soweit der Beobachter das zulässt. Motorische Rückmeldungen getrennt
protokollieren. [Golden et al. (2022)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1010628)
untersuchen in einem anderen Impulsnetz die Reaktivierung früherer
Muster. Für einen ähnlichen Befund bei NERVA müssten frühere Muster
während der Ruhe erneut messbar sein und ihr gezieltes Stören den
späteren Erhalt beeinträchtigen.

## 7. Wo Hemisphären und Regionen eingreifen

Eine zusätzliche Region kann nur dann zur Handlung beitragen, wenn
ihr Signal den Empfänger rechtzeitig erreicht. Die
[Nachzählung von 288 vorhandenen VGA-Sitzungen](sensory_model/region_paths.md)
zeigt, wie schnell die Voraussetzungen wechseln. In den 240 Netzen
mit Umbau blieben alle 48.960 anfänglichen hemmenden Kernkontakte
erhalten. Von den 196.800 erregenden überlebten 17.943. Trotzdem
war die Motorik am Ende in jedem dieser Netze aktiv. Ein Rückgang
der Reichweite im Kern erklärt für sich allein keine lange
Stille in der Debian-Umgebung.

Die [räumliche Analyse](REGIONEN_UND_GEWEBE.md) trennt zwei Ursachen.
Bei vier gemischten Teilen hatten im Median nur zwei der 256
Quellzellen keinen nahen Ersatzpartner im nächsten Teil, bei
16 Teilen waren es 66,5. Selbst bei vier Teilen blieben viele
Quellen am Ende ohne direkte Verbindung zum nächsten Teil. Hier
ist die Auswahl unter den verfügbaren Partnern besonders wichtig.
Zunächst Kontaktangebot, Neubildung und Überleben getrennt zählen.
Erst danach gezielt prüfen, ob eine anders organisierte Region
zusätzliche Information zur richtigen Zeit liefert.

Im [Lampenversuch zur Kleinhirnhypothese](KLEINHIRN_MATHEMATIK.md) ist eine
Wechselwirkung zwischen Handlung und Kontext mathematisch
erforderlich, wenn die richtige Vorhersage je nach Kombination
wechselt. Die Prüfung umfasst die Zeit bis zur tatsächlichen
Wirkung. Eine korrekte Antwort erst nach dem Aufleuchten könnte
auch bloßes Wiedererkennen sein.

## 8. Welche Zeit läuft und wie viel Speicher braucht sie?

| Uhr | Was zu speichern ist | Was sie erklärt |
|---|---|---|
| Neuronale Zeit | Anzahl abgeschlossener Integrationsschritte und Schrittweite | Tatsächlich durchlaufene Dynamik und Lernerfahrung |
| Hostlaufzeit | Monotone Zeitdifferenzen je Prozess und Segment, zusätzlich UTC für Start und Ende | Durchsatz, Pausen, Unterbrechungen und Gesamtdauer |
| Gastzeit | Monotone Zeitmarken im Gast mit Startkennung, getrennt von Kalenderzeit | Wie viel Gastzeit zwischen Bildern und Eingaben vergangen ist |
| Ereigniszeit | Zeiten von Bildaufnahme, Entscheidung, Versand, Loslassen und erstmals sichtbarer Wirkung auf derselben Uhr | Verzögerung der sensorisch-motorischen Schleife |

Fehlt die Gastuhr, bleibt sie [ausdrücklich unbekannt](observatory/longitudinal.py#L154).
Die Kalenderzeit aus [QEMU Guest Agent](https://www.qemu.org/docs/master/interop/qemu-ga-ref.html)
kann durch eine Uhrkorrektur springen. Bei
[Linux-Uhren](https://www.man7.org/linux/man-pages/man2/clock_gettime.2.html)
ist zusätzlich zwischen Betriebszeit mit und ohne Suspend zu
unterscheiden. Jede Messung im Gast gehört ausschließlich zum
Protokoll der Versuchsleitung.

Der [Standardabstand](observatory/continuous.py#L102) von 0,4 s für
ein 50-ms-Fenster ergibt nominell acht Hoststunden je Modellstunde
und **240 Hosttage je 30 Modelltage**. Rechenkosten über dem Abstand,
Blockgrenzen und Sicherungen kommen hinzu. Verkürzen des Abstands
ändert auch die [Haltezeit der Tasten](observatory/live.py#L80-L104)
und das Verhältnis zwischen Modellzeit und Fortschritt des Desktops.
Schnelle Wiedergabe gespeicherter Bilder eignet sich zur Analyse
der neuronalen Dynamik. Aussagen über aktive Bedienung verlangen
eine erneute Prüfung im Gast bei der gewählten Geschwindigkeit.

### Fortsetzen ohne Verlust von Lernspuren

Die [52 bytegleichen Modellpaare](observatory/PARTITIONS.md)
belegen die Fortsetzung über drei Prozessneustarts bei einer
festen Eingabefolge. Für den geschlossenen Kreislauf müssen
zusätzlich die sichtbare und die noch ausstehende Wirkung einer
Eingabe, Gastzustand, Rückmeldungen und Protokollposition
zusammenpassen. Zwei direkt aufeinanderfolgende Tasten vor und
nach einer Sicherung machen verlorene oder doppelte Eingaben
erkennbar. Dazu den ununterbrochenen Verlauf mit Wiederaufnahme
an dieser Stelle und mit einem gezielt unterbrochenen Schreibvorgang
vergleichen. Erst ein vollständig bestätigter Satz von Dateien
darf Grundlage einer Fortsetzung werden.

[QEMU-Snapshots](https://www.qemu.org/docs/master/system/images.html#vm-snapshots)
erfassen RAM, Geräte und beschreibbare Datenträger mit je nach
Gerät unterschiedlichen Grenzen. Ein Snapshot schließt den
externen neuronalen Prozess nicht ein.
[Deterministische Wiederholung](https://www.qemu.org/docs/master/system/replay.html)
benötigt zusätzliche Ereignisdaten und eine kontrollierte Zeitbasis.
[TCG-Instruktionszählung](https://www.qemu.org/docs/master/devel/tcg-icount.html)
wäre ein anderes Ausführungsverfahren als der
[bisherige KVM-Start](observatory/guest.sh#L141). Einen solchen
Wechsel müsste man als eigenen Versuchsarm behandeln.

### Datenmenge vorab prüfen

30 Modelltage umfassen **51.840.000 Fenster**. Bei 64 × 64 mit
verteilter Projektion ergab die [Speicherprobe](observatory/MOTOR_INPUT.md)
für die Fensterdetails hochgerechnet 867,1 GB je Netz in einzelnen
Gzip-Dateien. Die Kompression von je 20 Fenstern mit Zstandard
ergab im Median 544,8 GB, immer noch 2.592.000 Pakete. Die Grundlage
war je Start nur eine Minute am VGA-Bild. Hauptjournal, Bilder,
Dateisystem und Sicherungen fehlen in dieser Schätzung.

Vor einer Umstellung unabhängig dekomprimierbare
[Zstandard-Frames](https://www.rfc-editor.org/rfc/rfc8878.html)
mit fortlaufendem Index und Prüfsumme erproben. Nach einem
abgebrochenen letzten Frame müssen alle früher bestätigten
Abschnitte bytegleich lesbar sein. Durchsatz, CPU-Zeit,
Wiederanlauf und Speicher getrennt messen. Der laufende
[Beobachter](observatory/live.py#L517-L537) schreibt weiterhin
einzeln.

## 9. Welche Entscheidung jetzt ansteht

1. **Gleicher Zustand, gleicher Reiz.** Am letzten aktiven und ersten
   stillen Debian-Zustand Bild, Motorstrom und Zufluss getrennt
   prüfen. Ausbleibende Impulse, Gleichstand, Zurückhaltung durch
   die Ausgabe und ausbleibende Gastwirkung separat zählen.
2. **Handlung mit umkehrbarer Folge.** Bei ausreichender Aktivität
   die zeitgerechte Vorhersage und die wirksame Handlung in zwei
   Kontexten prüfen. Passive Bildfolge und zeitlich vertauschte
   Aktionskopie mitführen. Erst dann eine neue Region mit gleichem
   Zell- und Kontaktbudget vergleichen.
3. **Entwicklung statt Endpunkt.** Bei jedem Übergang zwischen
   Exploration, Erfahrung, Ruhe, Veränderung und Rückkehr alte
   und neue Aufgaben auf Kopien abfragen. Die spätere Leistung
   jeder früheren Aufgabe in einer Matrix festhalten, wie bei
   [López-Paz und Ranzato (2017)](https://arxiv.org/abs/1706.08840).
   Über die unabhängigen Starts gepaarte Unterschiede und
   Unsicherheit berichten. [Agarwal et al. (2021)](https://proceedings.neurips.cc/paper_files/paper/2021/file/f514cec81cb148559cf475e7426eed5e-Paper.pdf)
   zeigen, weshalb einzelne Punktwerte im Vergleich lernender
   Agenten irreführend sein können. Tausende Fenster derselben
   Geschichte sind wiederholte Beobachtungen eines einzigen Starts.

Diese Recherche verbindet gezielt ausgewählte Arbeiten zu Plastizität,
Handlungslernen und Gedächtnis mit Quellcode, Gastprotokollen und den
vorab festgelegten [Gegenversuchen](sensory_model/SENSORY_DIAGNOSE_PLAN.md).
Die Ergebnisse aus gespeicherten Bildern, die kleineren Regelaufgaben
und die aktiven Gastversuche haben unterschiedliche Eingaben und
Ausgaberegeln. Ihre Trefferzahlen werden getrennt ausgewiesen. Die
[Langzeitstufen](SENSORY_LANGZEITFORSCHUNG_GOAL.md) sind ein
Versuchsplan. Die Hochrechnung ist kein durchgeführter 30-Tage-Lauf.
