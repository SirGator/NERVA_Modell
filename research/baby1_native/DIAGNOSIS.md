# Baby-1 · Architekturdiagnose nach LR-0090-G

Für den nächsten kontrollierten Versuch hat die Zuordnung von
ausgeführter Handlung und späterer Wahrnehmung Vorrang. Baby-1
erhält das Folgebild. Im Graphen fehlt ein Eingang, der die
tatsächlich ausgeführte Handlung zeitlich und nach Ausgang
unterscheidbar trägt. Zugleich erreicht die Motorik im plastischen
Arm fast immer für alle Ausgänge das Quorum. Der erste
Lernversuch muss den Erwerb von Handlung-Wirkungs-Zuordnungen
unter kontrollierter Exposition getrennt vom Erfolg der freien
Aktionswahl messen. [Baby-1-Versuch](README.md) ·
[LR-0090-G](../LR-0090-G.md)

## Tatsächlicher Daten- und Lernpfad

| Stufe | Native Verarbeitung und Grenze |
| --- | --- |
| Gast und Eingabe | Ein isolierter Debian-Live-Gast liefert 1280×800 RGB. Der Versuchsleiter wartet nach realer HID-Eingabe auf zwei gleiche Aufnahmen. Der Rust-Prozess erhält Größe und Bilddatei. Klick- und Tastaturquittungen, Zeigergrenzen, Funktionsnamen und Wirkungsauswertung bleiben beim Versuchsleiter. |
| Rezeptor und Relay | Ein räumlicher Mittelwert pro RGB-Kanal und jedem der 8×8 Felder geht in den gleichfarbigen lokalen Nachbarschaftskontrast ein. Vorzeichen bestimmt die Adresse, Stärke die Latenz und gegebenenfalls einen zweiten Puls. Auf 384 Sensorzellen folgen je 384 Relay- und Empfängerzellen sowie 96 hemmende Poolzellen. Die Kontakte sind fest. Die Empfänger haben Grundschwelle 0,73 und schnelle Schwellenadaptation. |
| Assoziation | 256 Zellen, davon erwartungsgemäß 20 % hemmend. Pro Zelle 24 zufällige Empfängereingänge mit Gewicht 0,18 und Laufzeiten 250 bis 549 µs sowie 64 rekurrente Eingänge mit Gewicht 0,065 und Laufzeit 1,5 ms. Die Kontakte sind plastisch. Membranzeitkonstante 4 ms, Refraktärzeit 6 ms, Schwellenadaptation 12 ms. |
| Motorik | Je vier erregende Zellen für sieben Ausgänge. Pro Zelle 24 plastische Eingänge aus der Assoziation mit Gewicht 0,155 und 440 µs Laufzeit. Jede Gruppe rekrutiert eine hemmende Zelle über feste Kontakte mit Gewicht 0,58 und 210 µs Laufzeit. Diese hemmt über Gewicht 0,29 und 180 µs Laufzeit die sechs anderen Gruppen. Motorzellen haben 18 ms Membranzeitkonstante, 4 ms Refraktärzeit, Schwellenadaptation von 22 ms und initial leicht verschiedene Grundschwellen und Antriebe. |
| Ausgangsgrenze | Der Host verarbeitet erst das 24-ms-Simulationsfenster. Er liest dann aus dem Spike-Log für jede Gruppe die Zeit des zweiten unterschiedlichen erregenden Spikers. Das früheste eindeutig erreichte Quorum liefert das Kommando. Gleichstand und fehlendes Quorum führen zu Warten. Dieser Ruhezustand hat keine eigene Motorpopulation. Der Zufallsarm führt bei identischem gefrorenem Gewebe stattdessen eine der acht Aktionen aus. |
| Plastischer Zustand | Die drei plastischen Kontaktklassen verwenden dieselbe lokale Nearest-Neighbor-Pair-STDP-Regel mit 2,2-ms-Paarfenster, 3-ms-Zeitkonstanten, Amplituden 0,037 für LTP und 0,041 für LTD und lokalen Gewichtsgrenzen von 0,005 bis 0,82. Es gibt keinen Lernpfad für eine Aktionsquittung und keine Rückprojektion von der Motorik zur Assoziation. Entwicklungsregeln für Kontaktumbau, adaptive Laufzeiten und lokale Gewichtsmassenbudgets sind in Baby-1 unkonfiguriert. |
| Fortsetzung | Checkpoints enthalten Uhr, Kontrollarm, Zufallszustand und Simulation mit Graph, lokaler Dynamik und Ereignissen. Die Rezeptorvorgeschichte fehlt, weil jede Transduktion mit einem frischen Rezeptorobjekt beginnt. Das Experiment setzt den Modellprozess im laufenden Gast fort. Ein gemeinsam wiederherstellbarer Zustand von Baby-1 und Gast über einen Gastneustart erfordert einen zusätzlichen Test. |

[Rust-Host](../examples/baby1_native.rs) ·
[Rezeptoren](../sensor_adaptation/receptors.rs) ·
[Relay](../relay_transfer/circuit.rs) ·
[Schwellenversuch](../activity_regulation/circuit.rs) ·
[Desktop-Schleife](../context_desktop_loop/study.py) ·
[Pair-STDP](../../../NERVA/src/learning/pair_stdp.rs)

## Direkte Befunde aus dem Archiv

| Messung | Plastisch | Eingefroren | Zufallsauswahl |
| --- | ---: | ---: | ---: |
| Schritte | 384 | 384 | 384 |
| Quittierte Tasten oder Kachelaktionen mit sichtbarer Folge | 74 | 43 | 164 |
| Unwirksame unmittelbare Wiederholungen | 179 | 66 | 2 |
| Blockierte Zeigerbewegungen | 156 | 83 | 0 |
| Nativer Motorcode mit Quorum aller sieben Gruppen | 374 | 130 | 91 |
| Benachbarte Schritte mit verändertem Bild und gleicher Aktion | 121/182 | 24/138 | 48/338 |
| Benachbarte Schritte mit verändertem Bild und gleichem Sensor-Spikehash | 17/182 | 8/138 | 27/338 |

Die drei letzten Zeilen stammen aus den Rohantworten des
Archivs. „Verändertes Bild“ vergleicht die Eingaben
benachbarter Schritte innerhalb derselben Sitzung. Die Auswertung
zählt jeweils vier Sitzungen pro Arm. Der Zufallsarm protokolliert
die Quoren seines Gewebes, während die ausgeführte Aktion
gleichverteilt gezogen wird. Die Bildsequenzen unterscheiden
sich infolge der Eingriffe der Arme. Ihre Randverteilungen
erlauben daher keine kausale Zerlegung des Lern- und
Eingabeeffekts. Gegen jede Kontrolle lag der plastische Arm
bei den wirksamen Eingaben in einer von vier Paarungen vorn.
Das vorab festgelegte Kriterium verlangte jeweils drei.
[Versuchsplan](PLAN.md) ·
[Sitzungen](results/sessions.csv) · [Rohantworten](results/observations.json.gz)

Bei den vier plastischen Sitzungen setzte die breite Rekrutierung
ab Schritt 3 ein. Im zweiten Halbblock hatten alle sieben
Gruppen in allen 192 Schritten Quorum. Die medianen Abstände
zwischen erstem und zweitem Quorum betrugen pro Sitzung
10, 58, 30 beziehungsweise 54 µs, einschließlich Gleichständen.
Für die neu ausgelöste motorische Gegenhemmung beträgt die
Laufzeit vom auslösenden Spike über den Hemmer zu einer anderen
Gruppe mindestens 390 µs. Eine einzelne Motorankunft von
höchstens 0,58 genügt bei ruhendem Hemmer mit Schwelle 1
außerdem nicht für dessen Spike. Aus früheren Spikes kann
bereits Hemmung anliegen. Die Spikes der ersten beiden Gruppen
einer frischen gemeinsamen Erregungswelle lassen sich bei den
gemessenen Medianabständen durch diese Rückkopplung zeitlich
schwer trennen. Der beobachtete Regelfall im plastischen Arm
ist damit die knappe zeitliche Rangordnung vieler gleichzeitig
rekrutierter Motorgruppen. [Motorverschaltung](../examples/baby1_native.rs) ·
[Rohantworten](results/observations.json.gz)

Das tatsächliche Folgebild veränderte im gepaarten Bildfork
die Assoziationsantwort in 12/12 Fällen, die motorische
Spikeantwort in 11/12 und die nächste Aktion in 2/12.
Der Fork hält den gespeicherten Graphzustand unmittelbar
vor der neuen Aufnahme fest. Damit isoliert er die
Bildwirkung. Die Auswahl der Forks setzt ein zuvor verändertes
Bild voraus. Ein Hashvergleich misst jede erfasste Abweichung
in Zellidentität oder Zeit. Er liefert keine Überlappungsmaße
der Assoziationsensembles. [Fork-Protokoll](study.py) ·
[Baby-1-Ergebnisse](README.md)

Die archivierte Baseline lässt sich ohne VM über
`python3 -B -m baby1_native.study verify baby1_native/results` aus
`NERVA_Modell/research` prüfen. Die zwölf Sitzungen bestanden
auch den exakten nativen Replay mit archivierter Binärdatei
und den privaten Originalaufnahmen. Für den Quorumbefund je
Schritt alle sieben Einträge in `result.quorum_us` auf
vorhandene Zeiten prüfen. Für die Abstände die kleinsten
beiden vorhandenen Zeiten subtrahieren und den Median je
plastischer Sitzung bilden. Für die Bild- und Sensorvergleiche
jeweils `before` sowie `result.hashes[0]` aufeinanderfolgender
Zeilen verwenden. [Prüfprogramm](study.py) ·
[Rohantworten](results/observations.json.gz)

## Ursachen nach Evidenzart

| Evidenzart | Befund und entscheidende Gegenprobe |
| --- | --- |
| Mathematische Grenze | Identische gepoolte RGB-Felder führen zu denselben Rezeptorpulsen. Auch ein innerhalb eines Kanals überall gleicher Offset verschwindet im Nachbarschaftskontrast, solange die gepoolten Werte entsprechend verschoben bleiben. Erhält ein deterministischer Teilgraph denselben Anfangszustand und dieselbe Ereignisfolge, kann er zwei Ursachen dieser Folge nicht auseinanderhalten. Bei Bildfolgen mit gleichem Beobachtungscode und unterschiedlichem Motorursprung ist ein beobachtbares Unterscheidungsmerkmal nötig. Das Paarkriterium kann nur Ereignisse innerhalb seiner wirksamen 2,2 ms paaren. Eine passend verzögerte afferente Ankunft oder länger wirksame lokale Spur ändert diese Bedingung. |
| Implementierung und Schnittstelle | `transduce` erzeugt je Frame ein frisches Rezeptorobjekt und übernimmt nur `contrast`. Der bestehende Code für signed `difference`, `residual` und `centred_residual` trägt dadurch zu keinem Baby-1-Spike bei. Das erklärt den fehlenden expliziten Kanal für Reizänderung. Der dokumentierte Ist-Betrieb stimmt mit dem Code überein. Die Hostgrenze liefert eine planmäßig ausgewählte Aktion. Erst ihre Übergabe am Aktuator kann eine Kopie der Ausgabe liefern. Bei einer Intervention über die Ausführung muss die Kopie der real abgegebenen Aktion folgen, während vorbereitende Spikes die ursprüngliche Motoraktivität widerspiegeln. |
| Parameter und Gewichtsentwicklung | Der Viertel- bis Submillisekundenbereich der Projektionen, 2,2 ms Pair-Fenster und 4 ms Assoziationsintegration stehen einem 24-ms-Frame gegenüber. Die tatsächliche Laufzeit einer physischen Wirkung hängt zusätzlich vom Eingabe- und Aufnahmeprozess ab. Die motorische Ruheasymptote aus dem konstanten Antrieb liegt bei 0,612 bis 0,792 und damit unter jeder Grundschwelle von mindestens 0,82. Der Antrieb erleichtert subthreshold die Rekrutierung im Wettlauf. Er liefert aus Ruhe keinen frei spikenden Ausgang. Eine hohe gemeinsame Anregung kann viele Quoren gleichzeitig erzeugen. Isolierte Replay-Faktoren sollen zunächst afferente und rekurrente Gewichtsmasse, dann Laufzeit und Stärke der Hemmung variieren. Aktivitätsmaße und synapsenspezifische Massen vor und nach Exposition zeigen, ob STDP die gemeinsame Rekrutierung verstärkt. |
| Fehlender Mechanismus | Zusätzlich zur ausgeführten Aktionskopie fehlen in Baby-1 eine über die relevante Zeit verbleibende Vorhersagespur, ein lokaler Vergleich mit beobachteter Veränderung und eine selektiv rückwirkende Verbindung zur Motorik. Intrinsische Schwellenadaptation dämpft einzelne aktive Zellen mit Abklingen. Sie erhält im Motorbereich weder die Information über die ausgeführte Aktion noch deren nachfolgende sensorische Wirkung. Sinnvolle Wiederholung, wirkungslose Wiederholung, Warten und ungültig gewordene Erwartung brauchen deshalb getrennte Proben. Eine Häufigkeitsstrafe allein kann keine dieser Beziehungen identifizieren. |
| Kapazität | Im Prototyp wurden weder regionale Zellzahlen noch Kontakte, effektive Gewichtsmasse und zeitliche Auflösung unabhängig variiert. LR-0090-E zeigt bei gleichzeitig mehr erregenden Zellen und Kontakten einen Vorteil für die grobe Aufgabe, bei fester Gesamtkontaktzahl und Gewichtsmasse aber einen Rückgang von 52/64 auf 19/64. Gefrorene Netze mit 384 Cortexzellen blieben auf feinen Details bei 0/36, obwohl die Empfängerspur 36/36 ermöglichte. Eine Kapazitätsgrenze für Baby-1 ist offen. Eine Skalenreihe beginnt nach dem Nachweis funktionsfähiger, getrennter Eingänge; Zellzahl, Grad und gesamte effektive Gewichtsmasse müssen als eigenständige Faktoren behandelt werden. |

[Baby-1-Host](../examples/baby1_native.rs) ·
[Rezeptoren und Gegenbeispiele](../sensor_adaptation/receptors.rs) ·
[Neuronale Dynamik](../../../NERVA/src/core/dynamics.rs) ·
[LR-0090-E](../LR-0090-E.md)

## Grenzen der Übertragung aus LR-0090-A bis -G

| Reihe | Konsequenz für Baby-1 |
| --- | --- |
| A · Hemmung | Seitliche Poolhemmung verfehlte den vorgesehenen Trenngewinn und unterdrückte in einer gezielten Intervention einen schwachen Spike. Motorische und sensorische Hemmung brauchen Wirkungs- und Erhaltungsproben für schwach rekrutierte Ausgänge. |
| B · Schwellen | Geringere Grundschwellen erschlossen schwache Signale. Umgeordnete Schwellen und die nachfolgende einheitliche Kontrolle mit 0,73 reproduzierten wesentliche Befunde. Baby-1 übernimmt 0,73 als technischen Ansatz für Signalzugang. Die entsprechende Auswahl belegt keine räumlich erlernte Spezialisierung. |
| C · Spezialisierung | Die lokale Gewichtskonkurrenz rekrutierte bei Hintergrund im Mittel 21,25 von 24 Zellen gegenüber 20,71 eingefroren. Die mittlere größte Überlappung stieg von 0,895 auf 0,936. In der C→D-Brücke gelangen 0/10 beidseitige Kontextwechsel trotz 10/10 unterscheidbarer Zeitspuren. Baby-1 benötigt für diese Frage Zellmengen und frühe Aktivität nach Region sowie eine Prüfung des nachgelagerten Gebrauchs. |
| D · Kontext | Direkte Kontextspuren lieferten unter kontrollierter Adressierung 19/24 und 17/24 korrekte beidseitige Abrufe. Verspätete oder eingefrorene Kontrollen lagen bei 0/24. Teilreize reichten in 12/24 bzw. 9/24 Fällen, disjunkte zusätzliche Erfahrungen und 1,024 s Ruhe ließen den ursprünglichen Erfolg bestehen. Sofortiges beidseitiges Umlernen gelang in beiden Serien in 0/24 Fällen. Kontextzustand, synaptischer Erhalt, Cue-Recall und Interferenz bleiben eigene Endpunkte. |
| E · Auflösung | Kopierte Feinpositionen erhöhten Pulszahlen ohne zusätzlichen Reizcode. Bei echten Details gab es 64/64 externe Zuordnungen anhand Empfängerzeit und höchstens 1/64 im Cortex der Hauptmatrix. Mehr Information an der Peripherie verlangt eine Architektur, die diese Unterschiede im Zielgewebe verwendet. |
| F · Zeit und Umlernen | Der feste, paarweise mittelwertgleiche Laufzeitversatz brachte 0/96 gegenüber 93/96 extern zugeordnete Cortexcodes. Die native Anschlussprüfung blieb in beiden Armen bei 0/8. Im separaten Umlernen erreichte die Grundregel bis 11/24 und verfehlte 12/24. Ein Laufzeitarm muss daher zusätzlich einen nachgelagerten neuronalen Effekt ohne Testlabel liefern. |
| G · Adaptive Zeit, Strukturen und Umlernen | Die lokalen AESM-Laufzeiten ergaben 47/96, die Kontrolle mit derselben Zahl und Verteilung der Änderungen 51/96. Die zeitliche Kontextkonjunktion bestand 2/16 aus einem Netzstart. Gradgleicher Kontaktumbau, feste Kontakte und Zufallsumbau erreichten je 22/32. Gewichtete LTD schwächte beide Folgegruppen; das strenge Umlerngate blieb mit 2/24 auf Basisniveau. Jede Übernahme erfordert einen funktionsbezogenen Vorteil gegenüber der passenden Kontrolle. |

[LR-0090-A](../LR-0090-A.md) · [B](../LR-0090-B.md) ·
[C](../LR-0090-C.md) · [D](../LR-0090-D.md) ·
[E](../LR-0090-E.md) · [F](../LR-0090-F.md) · [G](../LR-0090-G.md)

## Entscheidung für die nächsten Vergleiche

1. **Handlung-Wirkung isolieren.** Zwei oder mehr physische
   Ausgänge erhalten im Diagnosebetrieb je Kontext balancierte
   Exposition. Die Ausgabe-Kopie folgt ausschließlich dem
   Aktuator. Kontrast und zeitliche Änderung bleiben lokale
   Rezeptorgrößen. Eine Probe aus identischem Anfangszustand
   hält die Wirkung zurück und misst die dadurch ausgelöste
   Aktivität wirkungssensitiver nachgelagerter Zellen vor ihrer
   ersten möglichen sensorischen Ankunft. Die passenden
   Effektkanäle werden in einer getrennten Sensorprobe
   identifiziert. Ein gefrorener Anfangszustand, ein Arm ohne
   Aktionskopie, eine zeitlich verschobene Kopie und eine
   unterbrochene Zuordnung mit erhaltener Randverteilung trennen
   Erwerb, zeitgerechte Bindung und bloße Exposition.
   Vertauschter Erwerb prüft die Richtung der Assoziation.
   Der Wechsel im selben fortgesetzten Zustand prüft später
   Umlernen inklusive eines unabhängigen unveränderten Ankers.
   Die experimentelle Wahl des ausgeführten Aktuators ist
   eine Intervention außerhalb des Gewebes.
2. **Motorursachen gegeneinander prüfen.** Identische
   Aufnahmen und Diagnose-Forks halten die Eingabe fest,
   während getrennte Varianten die plastischen Projektionen
   zwischen Empfänger, Assoziation und Motorik eingefroren
   lassen. Ein weiterer Vergleich hält die kontakt- und
   zielzellenbezogene Gewichtsmasse fest und variiert die
   inhibitorische Schleifenlaufzeit. Quoren pro Fenster,
   früheste inhibitorische Ankunft, Gewinnerabstand und
   Entscheidung bei einer Bildintervention unterscheiden
   breit geteilte Rekrutierung, instabile Rangordnung und
   erfolgreich wirksame Konkurrenz. Für einen späteren
   Regulationsversuch müssen physisch nützliche Wiederholung
   und Warten neben wirkungslosen Schleifen erhalten bleiben.
3. **Anschlussfähigkeit und Ressourcen prüfen.** Zeitlich
   gestaffelte, eingefrorene, adaptierte und per Zielzelle
   budgetgleich umgeordnete Eingänge werden mit denselben
   nachgelagerten Funktionsproben getestet. Bei Strukturregeln
   erhalten die festen und zufälligen Kontrollen Grad,
   Gewichtsmasse und Kontaktbudget. Kurzzeitiger Kontext und
   synaptischer Abruf werden getrennt geprüft, etwa mittels
   Zustandsreset unter Erhalt der Gewichte und Abruf aus
   unvollständiger Cue. Budget- und Skalierungsvarianten
   folgen erst nach Prüfung der Signalübertragung mit
   bestehenden Zellzahlen.
4. **In die VM überführen.** Ein kurzer isolierter Lauf
   vergleicht Baby-1, erweitertes plastisches Gewebe,
   denselben gefrorenen Graphen, Zufall und die
   Einzelablationen anhand derselben HID-Schnittstelle.
   Checkpoint-Forks und eine unterbrochene physische
   Handlung-Wirkungs-Beziehung gehören zum Gate, ebenso
   unabhängige Netzstarts und zurückgehaltene Bildfamilien.
   Für eine gemeinsame dauerhafte Fortsetzung müssen Gast,
   letzter abgegebener Aktuator und Modell denselben
   bestätigten Schritt markieren. Die Messgrößen
   Wiederverwendung und Wirkung sind vor der sukzessiven
   Laufzeitverlängerung festzulegen.

Lean kann dafür die Ununterscheidbarkeit identischer
Beobachtungsfolgen, die notwendige zeitliche Überdeckung einer
lokal wirksamen Spur sowie die Grenze einer zu spät
eintreffenden Gegenhemmung in reduzierten Modellen ausdrücken.
Die Rust-Auswertung prüft die jeweiligen Voraussetzungen an
beobachteten Ankunfts- und Spikezeiten. Eine
Precondition-Verletzung grenzt die Übertragbarkeit des
Referenzmodells ein. [Mathematische Wissenskarte](../../../NERVA_Math/research/KNOWLEDGE_MAP.md) ·
[Forschungsroadmap](../PERCEPTION_ROADMAP.md)
