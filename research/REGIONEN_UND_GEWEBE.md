# Welche Regionen und Gewebe braucht NERVA Sensory?

**Eine bestimmte Zahl von Hemisphären ist bisher nicht begründet.**
Die Messungen zeigen dafür, an welchen Stellen die vorhandene
Verschaltung eine Spezialisierung erschweren kann. Viele lange
Anfangskontakte lassen sich nach ihrem Abbau mit der örtlichen
Wachstumsregel nicht mehr am selben Ort herstellen. Beim Kleinhirn
ist die wichtigste überprüfbare Idee die zeitgerechte Vorhersage
einer Handlung in ihrem jeweiligen Kontext. Eine dreischichtige
Anordnung allein erfüllt diese Anforderung noch nicht.

**Neue Experimente** · [Kleinhirn, Basalganglien, Thalamus und präfrontale Funktion](REGIONEN_TEST.md) ·
[Zeitliche Organisation auf vier Netzteilen](REGIONEN_TEST.md#4-reichen-64-gezielt-veränderte-zellen)

Forschungsstand 30. Dezember 2026 · [Graphen und Beweise](sensory_model/region_paths.md) ·
[Kleinhirn und Lampenversuch](KLEINHIRN_MATHEMATIK.md) ·
[Tastenauswahl nach zwei Bildfolgen](sensory_model/visual_paths.md) ·
[Debian-Ausgabe](observatory/MOTOR_INPUT.md) ·
[Motorik und Gedächtnis](SENSORY_TIEFENRECHERCHE.md) ·
[Langzeitstudie](SENSORY_LANGZEITFORSCHUNG_GOAL.md)

| Was wir wissen wollen | Derzeit stärkster Befund | Grenze der Aussage |
|---|---|---|
| Schützen mehrere Hemisphären alte Fähigkeiten? | In einem [Auswahlversuch mit 48 neuen Starts](sensory_organization/confirmation.md) lag der Unterschied zwischen 16 Teilen und einem bei +2,0 Prozentpunkten. Das 97,5-%-Intervall reichte von −2,6 bis +6,6. | Ein Vorteil und ein praktisch unwichtiger Unterschied bleiben beide möglich. |
| Ändert die Gewebeform den Signalweg? | Im [regulären VGA-Modell](sensory_model/region_paths.md) waren über höchstens vier Kernkontakte anfangs 48,5 % der Zellpaare bei vier gemischten Teilen erreichbar, 42,2 % bei Schichten und 46,0 % bei Gruppen. | Erreichbarkeit sagt weder Impulsübertragung noch Aufgabenerfolg voraus. |
| Bleibt der Aufbau beim Lernen erhalten? | Bei vier gemischten Teilen sank die Reichweite über beliebig viele Kernkontakte in zwei Modellsekunden von 100 auf 18,9 %. Bei vier Teilen mit Zellgruppen blieb sie unter fester Topologie bei 100 %, mit Umbau bei 18,8 %. | Kurze VGA-Sitzungen mit lokaler Projektion. Die verteilte Debian-Variante verwendet eine zusätzliche Bedingung für den Kontaktabbau. |
| Was könnte eine Kleinhirnregion leisten? | Im separaten [Lampenversuch](KLEINHIRN_MATHEMATIK.md) waren in 127 neuen Ansichten mit durchgehend richtigen Bewegungen die relevanten Zwischenreaktionen unterscheidbar. Nur 17 Ansichten erfüllten alle Vorhersagen. | Die vorhandenen Signale müssen rechtzeitig und zuverlässig genutzt werden. Die nötige Anzahl anatomischer Schichten ist daraus nicht ableitbar. |

## 1. Was im regulären Modell vorhanden ist

Drei voneinander unabhängige Fragen helfen beim Lesen des Codes.
Wo liegen die Zellen? Welche Zellen werden zu einem Teil
zusammengefasst? Welche Signale und Lernregeln wirken zwischen ihnen?

* **Räumliches Gewebe.** Der [Modellaufbau](../Modell/src/model/topology.rs#L44-L150)
  erzeugt für 256 Kernzellen 205 erregende und 51 hemmende Quellen an
  leicht versetzten Gitterpositionen. Die Standardverteilung legt
  sensorische und motorische Kontakte gesondert an.
* **Hemisphären.** Der [Konstruktor](../Modell/src/model/hemispheres.rs)
  mischt die Zellnummern und teilt die Liste in Gruppen. Die Zellen
  bleiben am selben Ort. Bei einem Brückenplatz je vier Kernkontakten
  gehen drei lokal und einer in den nächsten Teil. Ungleiche Größen
  sind möglich. Eine linke oder rechte Gesichtsfeldhälfte ist keiner
  Hemisphäre fest zugeordnet.
* **Innere Verschaltung.** `Mixed` wählt verschiedene versetzte Ränge
  im eigenen Teil. `Layers` schickt alle lokalen Kontakte in die
  nächste Schicht und schließt die letzte zur ersten. `Clusters`
  verwendet dafür einen lokalen Platz und behält die übrigen in
  der eigenen Gruppe. Bei vier Teilen, vier Gruppen und einer
  Brücke sind das je Zelle **zwei Kontakte innerhalb der Gruppe,
  einer zur nächsten Gruppe und einer zum nächsten Teil**.
  Die Gewebewahl gilt für sämtliche Teile dieser Konstruktion.
  Eigene lokale Baupläne je Teil fehlen an dieser Stelle.
* **Regionale Zellprofile.** [`Cortical` und `Hippocampal`](../Modell/src/model/area.rs)
  sind zwei wählbare Gesamtprofile. Unter `Hippocampal` mischen
  [überlappende Felder](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/cell_profiles.rs#L55-L111)
  vier Einflüsse entlang der x-Achse. Cortex, Gyrus dentatus (DG),
  CA3 und CA1 verändern unter anderem Schwellen, Zeitkonstanten,
  Adaptation, Freisetzung und Verbindungsneigung. Die
  [Parameter](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/cell_profiles.rs#L116-L205)
  sind synthetisch. Das Feld garantiert weder eine feste Folge
  DG → CA3 → CA1 noch eine Gedächtnisleistung.

Die geometrischen Felder und die gemischten Teilzuordnungen
**überlagern sich**. Jede Hemisphäre kann Zellen mit unterschiedlichen
regionalen Einflüssen enthalten. Neuronale Impulse laufen über
Kontakte. Die Teilnummer allein bewirkt keine Weiterleitung. Die
[gespeicherte Einteilung](../Modell/src/model/hemispheres.rs#L156-L166)
beschreibt die anfängliche Konstruktion. Später zählt der tatsächlich
vorhandene Graph.

## 2. Zwei neue Nachrechnungen zur räumlichen Struktur

### Wie stark verändert eine Hemisphäre die regionalen Profile?

Wir haben die [672 archivierten Schaltungen](sensory_model/visual_hemispheres.md)
nachgerechnet. Ausgangspunkt sind 24 Netzstarts, 14 Schaltungen und
zwei Profile. Die [Rekonstruktion](sensory_model/region_field.py)
prüft zunächst für 6.144 Zellen aus einem zweiten Archiv die Position
und das Vorzeichen exakt. Sie prüft außerdem sämtliche 3.744
Kurzzeitkontakte eines [früheren Freisetzungsversuchs](sensory_model/visual_release.md)
anhand ihrer Kennungen. Anschließend rekonstruiert sie die
erwarteten Kurzzeitklassen aus den Endpunkten der 672 Graphen.
Das sind berechnete Klassen. Eine tatsächliche Freisetzung setzt
Aktivität voraus.

Im hippocampalen Profil erhalten erregende Kernkontakte mit
`DG(Quelle) × CA3(Ziel) ≥ 0,15` ein besonderes Kurzzeitprofil.
Das Modell wendet diese Regel [nach der Änderung der Ziele](../Modell/src/model/topology.rs#L463-L482)
an. Die Mediane über die jeweils gleichen 24 Starts zeigen,
was sich bei unveränderten Zellorten mitverschiebt.

| Hippocampales Profil | Mittlere Kontaktlänge im Kern | Kontakte über 0,250001 von 1.024 | Kurzzeitprofil | Davon zwischen Teilen |
|---|---:|---:|---:|---:|
| Räumlich | 0,172 | 0 | 155,5 | – |
| 1 gemischter Teil | 0,514 | 938,5 | 154 | – |
| 4 Teile, keine Brücken | 0,512 | 938 | 150 | 0 |
| 4 Teile, eine Brücke | 0,509 | 936,5 | 150,5 | 37 |
| 4 Teile, zwei Brücken | 0,510 | 937,5 | 151,5 | 76 |
| 4 Teile mit Schichten | 0,510 | 934,5 | 154 | 37 |
| 4 Teile mit Zellgruppen | 0,511 | 935 | 149,5 | 37 |
| 16 Teile, eine Brücke | 0,514 | 937 | 151,5 | 39 |

Schon der Schritt von der räumlichen Referenz zu **einem**
gemischten Teil verdreifacht ungefähr die mittlere Länge.
Bei vier Teilen verdoppelt eine zweite Brücke etwa die Zahl der
teilübergreifenden Kurzzeitkontakte, während deren Gesamtzahl
ähnlich bleibt. Für eine Frage nach der Anzahl der Teile ist die
gemischte Einzelgruppe die passende erste Kontrolle. Für die
Frage nach dem Nutzen im regulären Modell bleibt zusätzlich die
räumliche Referenz entscheidend.

Eine weitere Größe erfasst die ungleiche Zusammensetzung. Für
jeden der vier Feldeinflüsse vergleichen wir den Mittelwert je
Teil mit dem Mittelwert über alle 256 Zellen und nehmen die
größte absolute Differenz im Netz. Ihr Median beträgt bei zwei
Teilen 0,026, bei vier 0,065 und bei 16 schon 0,183. Mit kleineren
Gruppen und mehr verglichenen Mittelwerten sind größere zufällige
Abweichungen plausibel. Das Maß beschreibt eine Startbedingung.
Eine erworbene Spezialisierung erfordert einen Vergleich gegen
diese Ausgangsverteilung.

### Welche Verbindungen kann das Gewebe wiederherstellen?

Die [Wachstumssuche](../Modell/src/model.rs#L548-L561)
verwendet im geprüften Modell einen Radius von 0,25. Für die
[Nachzählung im VGA-Archiv](sensory_model/region_geometry.py)
rechnen wir zugunsten der Erreichbarkeit 0,000001 Toleranz hinzu.
Die nachfolgende Tabelle verwendet andere Netzstarts als die
vorherige. Sie bezieht sich auf das **kortikale** Profil mit
Entwicklung. Jeder Teil besitzt anfangs eine Brücke je Zelle.

| Teile | Anfangsbrücken außerhalb des Radius von 256 | Davon bis 2 s entfernt | Quellen ohne jeden nahen Kandidaten im nächsten Teil | Erwartung bei zufälliger Einteilung | Brücke verloren und kein naher Ersatz möglich |
|---|---:|---:|---:|---:|---:|
| 2 | 233 | 173,5 | 0 | 0,02 | 0 |
| 3 | 234,5 | 175 | 0 | 0,42 | 0 |
| 4 | 234,5 | 173,5 | 2 | 1,78 | 1 |
| 6 | 233,5 | 171,5 | 8 | 8,14 | 6 |
| 8 | 233 | 171 | 18 | 18,15 | 13 |
| 16 | 234 | 174,5 | 66,5 | 64,86 | 47,5 |

**Zwei verschiedene Arten von Verlust.** Verschwindet eine zu
lange Brücke, kann sie zwischen denselben zwei Zellen unter dieser
Regel nicht wieder entstehen. Es kann trotzdem eine andere nahe
Zielzelle im selben Zielteil geben. Bei 16 Teilen fehlen in vielen
Fällen sogar solche Ersatzpartner. Gezählt sind geometrisch mögliche
Ziele einer ausgehenden Verbindung. Der Algorithmus sucht für
empfangende Zellen nach Quellen innerhalb dieses Radius. Ein Umweg über andere Zellen,
indirekte Rückkopplung oder ein anderer Funktionsweg bleiben denkbar.

**Beweis für die direkte Verbindung.** Für feste Zellorte muss eine
Kante, die nach einem Entwicklungsschritt existiert, entweder
zuvor bestanden haben oder in der zulässigen Umgebung liegen.
Liegt sie außerhalb und fehlt sie zum Zeitpunkt $t$, kann sie
also zum Zeitpunkt $t+1$ nicht bestehen. Induktion über die Zahl
weiterer Schritte liefert den [Lean-Satz `no_regrowth`](sensory_model/RegionPaths.lean).
Das gilt nur für die betrachtete lokale Suche und ortsfeste Zellen.

**Kontrollrechnung für einen anderen Partner.** Bei 256 Zellen
stehen einer Quelle 255 andere Zellen gegenüber. Sind $d$ davon
nah und hat der nächste Teil $m$ Plätze, dann liegen bei zufälliger
Einteilung alle seine Zellen außerhalb genau mit Wahrscheinlichkeit

$$
P(\text{kein Partner}) =
\frac{\binom{255-d}{m}}{\binom{255}{m}}.
$$

Der Zähler wählt alle $m$ Partner aus den entfernten Zellen,
der Nenner aus allen anderen Zellen. Bei ungleichen Teilgrößen
mitteln wir über die möglichen Herkunftsteile je Quelle
mit Gewichten entsprechend ihrer Größe oder betrachten die
beobachtete Herkunft als Bedingung. Die Tabelle verwendet die zweite
Rechnung je Quelle und summiert die bedingten Werte pro Netz.
Für gleich große Teile stimmen die beiden Rechnungen überein.
Die Werte sind eine geometrische Referenz. Ein naher Partner
erfüllt womöglich weitere Bedingungen der Wachstumsregel nicht.

![Bei vier Teilen fehlt im Median für 0,7 Prozent der Quellen ohne Brücke ein nahes Ziel. Bei 16 Teilen sind es 25,7 Prozent.](sensory_organization/figures/region-geometry.svg)

**Wie viel erklärt die Entfernung?** Betrachten wir jetzt nur die
Quellzellen, die nach zwei Sekunden keine direkte Brücke in den
nächsten Teil hatten. Bei vier Teilen waren das im Median 176
Zellen je Start. Über alle 24 Starts zusammen hätten **4.109 von
4.147** solchen Quellen noch ein nahes Ziel gehabt. Bei 16 Teilen
waren es **3.311 von 4.438**. In der Grafik erhält jeder Start
dasselbe Gewicht. Dazu teilen wir innerhalb jedes Starts die Zahl
der Quellen ohne Ziel in Reichweite durch die Zahl der Quellen
ohne Brücke und bilden erst dann den Median.

In beiden Fällen bleibt die Mehrheit der fehlenden Brücken durch
die bloße Abwesenheit naher Ziele unerklärt. Das lässt die Auswahl
unter den Kandidaten, die Zahl freier Plätze am Ziel und den
[einseitigen Abbau erregender Kontakte](sensory_model/region_paths.md)
als wichtige weitere Prüfgrößen übrig. Eine größere Reichweite kann
auch bei vorhandenem Ersatz die Wahrscheinlichkeit verändern, dass
genau dieser Kandidat zum Zug kommt.

### Wie stark wirkt die Aufteilung auf die Wahl einer Taste?

In einer [separaten Versuchsreihe mit fester Verschaltung](sensory_model/visual_paths.md)
erhielten dieselben Netzstarts zwei Bildfolgen in beiden Reihenfolgen.
Die räumliche Schaltung wurde mit vier Teilen zu je vier Zellgruppen
verglichen. Innerhalb eines Profils blieben die visuellen und
motorischen Kontakte gleich. Bei den rekurrenten Kontakten änderten
sich unter anderem die Zielzellen und die Entfernungen. Daher ist das
ein Vergleich zweier ganzer Baupläne.

| Vergleich in den zwölf neuen Starts | Kortikal | Hippocampal |
|---|---:|---:|
| Unterschiedliche Kanalwahl zwischen den Bauplänen ohne Gewichtslernen | 168 / 288 | 156 / 288 |
| Lernen verändert die Wahl innerhalb des räumlichen Bauplans | 16 / 288 | 3 / 288 |
| Lernen verändert die Wahl innerhalb der vierteiligen Schaltung | 2 / 288 | 4 / 288 |
| Veränderte rekurrente Gewichte, räumlich → vierteilig, je 24.576 Vergleiche | 2.550 → 825 | 1.720 → 462 |

In beiden Profilen fand sich der Rückgang geänderter rekurrenter
Gewichte in **jedem der zwölf neuen Starts** und bereits in allen
24 früheren Starts. Wenn sich weniger Kerngewichte ändern,
kann das sowohl unerwünschte Interferenz als auch erwünschtes
Lernen einschränken. Von je 144 Prüfungen der ersten
Bildfolge waren in den neuen Starts nur zwei bzw. vier Fälle in
beiden Bauplänen eindeutig einer frühen Kernantwort zuzuordnen. In
diesen sechs Fällen hatte keiner der beiden Baupläne allein einen
Erhaltungsvorteil. Die Aussage „vier Hemisphären schützen das
Gedächtnis“ wäre damit verfrüht.

## 3. Warum unterschiedliche Gewebe ähnliche Leistungen ermöglichen

Eine nützliche Frage für NERVA lautet, **welche Operation die
Verschaltung mit einem gegebenen Zell-, Kontakt- und Zeitbudget
ermöglicht**. Aus einer anatomischen Beschreibung allein lässt sich
die optimale Schaltung für eine künstliche Aufgabe nicht ableiten.

| Befund aus der Primärliteratur | Funktionale Hypothese für NERVA | Entscheidende Kontrolle |
|---|---|---|
| In der Sehrinde von Makaken hängen die Schichten, aus denen Projektionen stammen, mit der hierarchischen Beziehung zwischen Arealen zusammen. [Markov et al.](https://pubmed.ncbi.nlm.nih.gov/23983048/) | Frühe Merkmale können vorwärts gelangen, spätere Erwartungen auf frühere Verarbeitung zurückwirken. | Dasselbe Kontaktbudget einmal nur zyklisch und einmal mit getrennten Vorwärts-, Rückwärts- und Seitenwegen. Die Verzögerungen separat abgleichen. |
| In sensorischen Abschnitten des Vogelvorderhirns wurden wiederkehrende säulenartige Schaltkreise über Grenzen von Zellgruppen hinweg gefunden. [Stacho et al.](https://pubmed.ncbi.nlm.nih.gov/32973004/) Ein [Zellatlas von 2025](https://pubmed.ncbi.nlm.nih.gov/39946461/) zeigt zugleich Übereinstimmungen und Unterschiede der Zelltypen. | Eine wiederholte lokale Berechnung mit Seitenverbindungen könnte auch in Gruppen funktionieren. | Gleiches Verbindungsmotiv einmal geschichtet, einmal in Gruppen anordnen. Bei identischem Graphen und ohne räumliche Wirkungen darf die Bezeichnung nichts ändern. |
| Im untersuchten Ausschnitt des Oktopus-Vertikallappens führen zwei verbundene Vorwärtswege über unterschiedliche Interneurone. Für einen wird eine ausgleichende Hemmung vorgeschlagen. [Konnektomstudie, eLife](https://elifesciences.org/articles/84257.pdf) | Ein spezifischer Reizweg und ein breiterer Hemmweg könnten ähnliche Muster besser unterscheiden. | Gleiche Gesamtstärke und gleiche Zahl hemmender Kontakte bei spezifischer, breiter und permutierter Hemmung. Auch ähnliche neue Bilder prüfen. |
| Im larvalen Fliegenpilzkörper kommen gemischte und stereotype Eingänge sowie Rückverbindungen vor. [Eichler et al.](https://www.nature.com/articles/nature23455) | Einige gemeinsame Merkmale erhalten, andere zu seltenen Kombinationen mischen. | Den Anteil gemeinsamer Quellen ändern und die Verwechslungen **und** fehlenden Antworten zählen. |
| Im Kleinhirn erlauben viele Körnerzellen mit wenigen Eingängen eine Expansion. Deren Nutzen hängt von Korrelationen und Kosten ab. [Litwin-Kumar et al.](https://glomerul.us/papers/2017-optimal-connectivity.pdf) | Dieselbe Handlung in zwei Kontexten oder im falschen Zeitfenster unterscheidbar darstellen. | Bei gleicher Synapsenzahl und Impulsrate verschiedene Eingangsgrade testen. Gegen gemeinsame Verstärkung und ungeordnete Verzögerungen prüfen. |

Der natürliche Vergleich motiviert **eine Trennung von räumlicher
Lage, Kontaktmotiv und Zelldynamik**. Derzeit koppelt ein Wechsel von
der räumlichen zur vierteiligen Konstruktion mehrere davon. Das gilt
auch für Versuche mit zusätzlichen Zellen. Mehr erregender Gesamtstrom
oder eine längere Verzögerung kann den vermeintlichen Nutzen einer
spezialisierten Region erklären.

### Was man aus zwei biologischen Hemisphären ableiten darf

Bei Küken war eine stärkere funktionale Lateralisierung mit besserer
gleichzeitiger Futtersuche und Feindbeobachtung verbunden.
[Rogers, Zucca und Vallortigara (2004)](https://pmc.ncbi.nlm.nih.gov/articles/PMC1810119/)
In einer visuellen Suchaufgabe konnten Menschen nach Durchtrennung
des Balkens zwei Gesichtsfelder teilweise unabhängig absuchen.
[Luck et al. (1989)](https://pubmed.ncbi.nlm.nih.gov/2586625/)
Eine weitere [Einzelfallstudie](https://pubmed.ncbi.nlm.nih.gov/11104540/)
beobachtete dennoch Konkurrenz zwischen unvereinbaren Antworten über
beide Gesichtsfelder hinweg.

Daraus folgen für NERVA **zwei getrennte Aufgaben**. Zuerst muss es
in zwei Bildbereichen gleichzeitig unterschiedliche Reize verfolgen.
Dann muss es beide Informationen für **eine** gemeinsame Handlung
verbinden. Eine Aufteilung kann die erste Aufgabe erleichtern und
die zweite behindern. In einem reinen Nacheinander von A und B
wird dieser Zielkonflikt leicht übersehen. Ebenso wenig begründen
diese Studien eine biologische Vorzugszahl von 2, 4 oder 16 für NERVA.

### Kann eine Spezialisierung von selbst entstehen?

Ja, in anderen Rechenmodellen ist das unter bestimmten Bedingungen
gelungen. [Ellefsen et al. (2015)](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1004128)
untersuchten evolutionär entstandene modulare Netze beim Lernen
weiterer Fähigkeiten. [Yang et al. (2019)](https://www.nature.com/articles/s41593-018-0310-2)
fanden in rekurrenten Netzen nach Training an 20 Aufgaben funktionelle
Gruppen und gemischte Selektivität. Eine [Studie zur zeitabhängigen
Spezialisierung](https://www.nature.com/articles/s41467-024-55188-9)
unterscheidet Eingang, Kommunikation und Auslese. [Wu et al. (2026)](https://www.nature.com/articles/s42256-026-01306-9)
beobachteten verstärkte Modularität bei mehreren Aufgaben, besonders
bei knapper Kapazität. Die Optimierungsverfahren dieser Studien
unterscheiden sich von NERVAs lokaler Plastizität.

**Prüfbarer Vorschlag.** Mit einem ungeteilten räumlichen Kern
beginnen. Zuerst nur eine Aufgabe anbieten. In einem gepaarten
Arm dieselbe Zahl von Beobachtungen auf unterschiedliche Aufgaben
verteilen. In einem dritten Arm die Beziehung zwischen Bild und
Wirkung zeitlich verschieben. Aus einem früheren Abschnitt Gruppen
nach ähnlicher Aktivität ermitteln und die Gruppenzuordnung vor
dem nächsten Abschnitt einfrieren. Das **Netz** darf weiterlernen.
An späteren, unbekannten Bildern testen, ob die Gruppen verschiedene
Beiträge leisten. Gegen Gruppen gleicher Größe, Zelltypen, Grade,
räumlicher Entfernung und Grundaktivität vergleichen. Die Studie
von [Expert et al. (2011)](https://pubmed.ncbi.nlm.nih.gov/21518910/)
erklärt, warum räumliche Netzwerke eine passende räumliche
Vergleichsverteilung brauchen.

## 4. Welche Region für welches Problem infrage kommt

Das reguläre Modell hat keine eigenständigen, im Konstruktor
auswählbaren Regionen für Kleinhirn, Basalganglien, Thalamus,
präfrontalen Cortex oder Hypothalamus. Verwandte Vorgänge können
im vorhandenen Netz auftreten. Für eine Ergänzung sollte zuerst
ein spezifischer Ausfall belegt sein.

### Kleinhirn · Vorhersage und Zeit

Bei Mäusen konnte eine Schleife über Kleinhirnkerne, Thalamus
und Frontalkortex vorbereitende Aktivität aufrechterhalten.
[Gao et al. (2018)](https://www.nature.com/articles/s41586-018-0633-x)
Für bestimmte Synapsen unterscheiden sich die wirksamen Zeitfenster
je nach Teilregion. [Suvrathan et al. (2016)](https://pubmed.ncbi.nlm.nih.gov/27839999/)
Für NERVA ist daher eine Kombination aus Handlungskopie, Kontext,
unterschiedlichen Laufzeiten und späterer Rückmeldung ein guter
erster Test.

Eine starke Reaktion auf ein unerwartetes Bild reicht dabei
als Beleg für einen Vorhersagefehler nicht aus. [Muzzu und Saleem
(2021)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8655498/) zeigten
eine Erklärung über Reizmerkmale und Bewegungszustand. Eine
[erneute Auswertung mit gekoppelten und entkoppelten Bewegungen
(2023)](https://pubmed.ncbi.nlm.nih.gov/36821437/) fand zusätzliche
erfahrungsabhängige Effekte der Kopplung. Deshalb gehören dieselbe
Bildfolge ohne eigene Kontrolle, zeitlich versetzte Aktionskopien
und Folgen ohne vorausgehende Handlung in die Versuchsreihe.

Für die [Lampenaufgabe](KLEINHIRN_MATHEMATIK.md) ist die nötige
Wechselwirkung sogar beweisbar. Die Entscheidung muss bei gleicher
Handlung mit dem Kontext das Vorzeichen wechseln, bei der anderen
Handlung genau umgekehrt. Ein nur additiver Ausdruck aus Handlung
und Kontext hat dagegen immer denselben Kontextunterschied.
Eine geeignete Nichtlinearität ist erforderlich. Das kann auch
ein vorhandenes Netzwerk leisten. Erst wenn die Vorhersage trotz
geeigneter Eingangssignale scheitert, lohnt sich eine zusätzliche
Mischpopulation mit eigener Hemmung und zeitlich gestaffelten Wegen.

### Basalganglien · Auswahl und Unterdrückung

In Mäusen wurden beim Beginn einer Handlung sowohl direkte als
auch indirekte striatale Wege aktiv. [Cui et al. (2013)](https://pubmed.ncbi.nlm.nih.gov/23354054/)
Ein fest verdrahteter Start-Stopp-Schalter wäre daher eine sehr
enge Modellannahme. Interessanter sind konkurrierende, teilweise
gemeinsame erregende und hemmende Schleifen. Prüfen, ob ein Ziel
bei Ablenkung stabil gewählt wird und die Handlung bei leerem Ziel
gezielt ausbleibt.

Im [separaten Hemmversuch](sensory_organization/inhibition.md)
erreichte gelernte Hemmung 710 von 1.536 vollständigen Folgen,
eine feste Rückkopplung 708. Als Erstes die bereits vorhandenen
Impulse auf unterdrückte Kandidaten und Gleichstände prüfen.
Bei ausbleibenden Motorimpulsen gibt es für eine nachgeschaltete
Auswahl wenig auszuwählen.

### Thalamus und präfrontaler Cortex · Kontext und gemeinsame Regel

[Schmitt et al. (2017)](https://www.nature.com/articles/nature22073)
fanden in einer Aufmerksamkeitsaufgabe der Maus einen Beitrag des
mediodorsalen Thalamus zur Verstärkung funktioneller Verbindungen
im präfrontalen Cortex. [Wallis et al. (2001)](https://pubmed.ncbi.nlm.nih.gov/11418860/)
beobachteten präfrontale Neuronen bei Affen mit Aktivität in
Abhängigkeit von der jeweils geltenden abstrakten Regel.

Für NERVA denselben Bildinhalt je nach vorausgehendem Hinweis
anders beantworten lassen. Hinweis, Bild und Ausgabe durch
unterschiedliche Pausen trennen. Eine kleine rückgekoppelte
Population gegen zusätzliche direkte Kontakte mit gleicher
Gesamtstärke testen. Bricht die Leistung nur bei erhöhter Ablenkung
oder nur nach längerem Abstand ein? Das trennt mögliche selektive
Weiterleitung von der Aufrechterhaltung des Kontexts.

### Hippocampale Teilfelder · Trennung und Vervollständigung

Eine [Studie zu DG und CA3](https://pubmed.ncbi.nlm.nih.gov/24462102/)
beobachtete unter widersprüchlichen räumlichen Signalen unterschiedliche
Antworten im Gyrus dentatus und eine kohärentere Reaktion in CA3.
NERVA hat bereits passende veränderbare Parameter. Ein Test
sollte zwei sehr ähnliche Situationen mit **verschiedener**
Folge trennen und zwei unvollständige Varianten **derselben**
Situation wieder zusammenführen. Wer alles trennt, verfehlt die
zweite Aufgabe. Wer alles zusammenführt, verfehlt die erste.

Als Kontrollen anfangs dieselbe Verschaltung verwenden und
lokale Schwellen, rekurrente Reichweite oder Kurzzeitfreisetzung
jeweils einzeln variieren. Der heutige Vergleich der Gesamtprofile
ändert mehrere Faktoren. Bei einer [vorliegenden Probe](sensory_model/visual_release.md)
verschwanden nach dem Zurücksetzen der Freisetzung 19 von 219
unterschiedlichen Kernantworten, gleichzeitig kamen 20 hinzu.
Eine konstante Gesamtzahl kann also unterschiedliche Einzelfälle
verdecken.

### Hypothalamusähnliche Regulation · Interne Zustände

[Chen et al. (2015)](https://pubmed.ncbi.nlm.nih.gov/25703096/)
zeigten bei Mäusen, dass schon die Wahrnehmung von Nahrung rasch
auf die untersuchten Zellpopulationen wirkt. Für NERVA wäre
die engere Frage, ob Zustandsänderungen **vor** einer Störung eine
spätere Überlastung verringern können. Zuerst die vorhandene lokale
Regulation mit Zeitverzögerungen, Eingangsverteilung und Dauer
am Regelanschlag prüfen. Ohne beobachtbaren inneren Bedarf und
eine Handlung, die diesen Zustand tatsächlich verändert, lässt sich
aus stabiler Aktivität keine Eigenmotivation ableiten.

## 5. Wann wäre eine funktionale Arbeitsteilung belegt?

Die stärkste quantitative Vorarbeit zur regionalen Zeitstruktur
kommt aus einer [getrennten Schaltung mit zwei Zusatzregionen](sensory_organization/timing.md).
Mit regional getrennten Verzögerungen erreichte sie 46,6 % richtige
Zuordnungswechsel, mit denselben schnellen und langsamen Empfängern
gemischt 31,0 %. Eine einheitliche mittlere Verzögerung erreichte
46,7 %. Entscheidend ist hier, dass die günstige Referenz praktisch
denselben Wert erreicht. Ein allgemeines Erfordernis zweier
unterschiedlich schneller Regionen folgt daraus nicht.

### Ein nachprüfbares Kriterium für zwei Regionen

Auf eingefrorenen Kopien mit denselben Reizen kann man den
Leistungsabfall bei Schwächung einer Region messen. Sei
$D_{r,t}=P_t(\text{Scheineingriff})-P_t(\text{Region }r\text{ geschwächt})$.
Für die beiden Aufgaben Vorhersage $V$ und Auswahl $A$ ist

$$
I=(D_{1,V}-D_{2,V})-(D_{1,A}-D_{2,A}).
$$

Bei einem rein additiven Modell $D_{r,t}=a_r+b_t$ ist
$I=(a_1-a_2)-(a_1-a_2)=0$. Ein belastbarer Unterschied zu null
widerlegt diese additive Erklärung auf der gewählten Skala.
Für die stärkere Behauptung einer doppelten Dissoziation müssen
die beiden inneren Differenzen zusätzlich entgegengesetzte Vorzeichen
haben und jeweils belastbar von null verschieden sein. Beispiel in
Prozentpunkten mit 12 und 8 bei Vorhersage sowie 11 und 10 bei Auswahl.
Hier ist $I=3$, aber Region 1 hat bei **beiden** Aufgaben den
größeren Effekt.

Auch eine doppelte Dissoziation kann durch unterschiedliche
Arbeitspunkte, ungleiche Läsionen oder Schwellen begünstigt werden.
Deshalb Ausgangsleistung, Eingriffsstärke, Zahl und Polarität der
Zellen, ursprüngliche Impulsrate und verbleibende Zuflüsse abgleichen.
Zusätzlich zeitlich begrenzte Eingriffe während Hinweis, Handlung
und Konsequenz sowie eine Wiederherstellung auf separaten Kopien
vorsehen. Eine nachträglich trainierte Auslese ist ein Hinweis auf
verfügbare Information. Die Fähigkeit des bestehenden Netzes,
sie selbst zu verwenden, verlangt eine Verhaltensprobe.

### Warum der Vergleich in jedem einzelnen Netz nötig ist

Nehmen wir ein besonders einfaches Gegenmodell. Jeder Eingriff
beeinträchtigt dieselbe allgemeine Ressource um einen Wert $s$.
Der Verlust bei jeder Aufgabe wächst monoton mit $s$ oder bleibt
gleich. Für zwei Eingriffe mit $s_1 \le s_2$ folgt für **beide**
Aufgaben $D_{1,t}\le D_{2,t}$. Bei umgekehrter Ordnung kehren sich
beide Ungleichungen um. Eine strenge Rangumkehr innerhalb desselben
Netzes schließt also dieses Gegenmodell aus. Dabei dürfen die beiden
Aufgaben beliebig unterschiedliche, auch nichtlineare Empfindlichkeiten
haben. Die Annahme der gemeinsamen Richtung ist wesentlich.
[Ashby und Bamber (2022)](https://www.sciencedirect.com/science/article/pii/S0022249622000128)
diskutieren die Grenzen von Rückschlüssen aus Leistungskurven
auf die Zahl zugrunde liegender Systeme.

Schon das Mitteln über zwei Starts kann die Rangumkehr erzeugen.
Das folgende **konstruierte Beispiel** benutzt für beide Starts
dieselben Verlustfunktionen. Bei Belastung 1, 2 und 3 sind die
Vorhersageverluste 1, 9 und 10 Punkte, die Auswahlverluste 1, 2 und 10.

| Start | Belastung durch Eingriffe 1 und 2 | Vorhersageverlust 1 und 2 | Auswahlverlust 1 und 2 | Größerer Verlust |
|---|---|---|---|---|
| A | 2 und 1 | 9 und 1 | 2 und 1 | Beide Male Region 1 |
| B | 2 und 3 | 9 und 10 | 2 und 10 | Beide Male Region 2 |
| Mittel | 2 und 2 | **9** und 5,5 | 2 und **5,5** | Je Aufgabe eine andere Region |

Die [Lean-Prüfung](sensory_model/RegionEffects.lean) umfasst die
Ordnungsregel für nichtnegative ganzzahlige Kosten und das
Gegenbeispiel. Bei gleich vielen Prüfungen pro Bedingung können
Fehlerzahlen direkt als solche Kosten dienen. Die Mittelwerte im
Beispiel haben sogar die gleiche mittlere Belastung. In keinem
einzelnen Netz wechselt die Rangfolge zwischen den Aufgaben.

Für NERVA daher pro Start die **beiden vorzeichenbehafteten
Differenzen zusammen** zeigen. Getrennt zählen, wie oft eine Umkehr in
der vorhergesagten Richtung, in der Gegenrichtung, ein Gleichstand
oder dieselbe Rangfolge auftritt. Eingriffe auf unabhängigen
Aufgabenfolgen wiederholen, damit eine einzelne zufällige Fehlantwort
keine Spezialisierung vortäuscht. Ein wiederholbarer Effekt im
Mittel und eine wiederholbare Aufgabenteilung im einzelnen Netz
beantworten verschiedene Fragen.

### Der nächste Versuch in der Reihenfolge des Informationsgewinns

1. **Bestehende Wege prüfen.** Je Start gleiche Bilder und
   ausgeführte Aktionskopien wiedergeben. Kontaktbildung und
   Abbau getrennt variieren, die Zahl der Quellen je Polarität
   und die Erreichbarkeit mitmessen. Referenz, ein gemischter
   Teil und vier gemischte Teile zuerst. Für längere Läufe
   bekommt die verteilte Projektion ihre eigene Kontrollserie.
2. **Hemisphären isolieren.** 1, 2, 3, 4, 6, 8, 16 Teile
   bei konstantem Budget prüfen. Neben der Anzahl der Brücken
   Herkunft, Ziel, Länge und zeitliche Verteilung variieren.
   An einem reinen Etikettenwechsel muss die gesamte Antwort
   gleich bleiben. Ein räumlich passendes Vergleichsnetz muss
   die beobachteten Distanzen und Grade berücksichtigen.
   Bei ungültiger Teilbarkeit Architektur und Referenz gemeinsam
   auf ein zulässiges Budget bringen.
3. **Vorhersage vor der sichtbaren Folge testen.** In zwei
   Kontexten dieselbe Handlung mit gegensätzlicher Wirkung
   verbinden. Zufällig die Wirkung unterlassen, verspäten oder
   vertauschen. Testbilder, Zeitpunkt und Kontextbelegung
   zurückhalten. Treffer pro Einzelfall und streng alle vier
   korrekten Handlungen mit ihren Folgen je Ansicht berichten.
4. **Eine zusätzliche Region rechtfertigen.** Zuerst die vorhandene
   Mischpopulation und Auslese untersuchen. Dann dieselbe Zahl von
   Zellen einmal gleichmäßig, einmal als Expansionsgruppe mit
   Rückweg und einmal mit permutierten Verbindungen anordnen.
   Die Verlustfunktion der Auswertung bleibt außerhalb des
   Netzes. Kein Kanal liefert die richtige Handlung oder den Namen
   des Kontexts.
5. **Übertragen und behalten.** Eine kombinierte Aufgabe mit
   unbekannten Bildpositionen und geänderter Wirkung prüfen.
   A → B → A einschließlich Ruhephasen einmal als ununterbrochene
   Lerngeschichte, zusätzlich mit identischer passiver Bildfolge.
   Ergebnisse je unabhängiger Initialisierung paaren. Lernkurven
   einschließlich erfolgloser Starts zeigen. Ein Vorteil, der beim
   zweiten Lernen oder auf neuen Darstellungen verschwindet, ist
   keine ausreichende Rechtfertigung für einen neuen Standard.

Am Ende steht eine Entscheidung über eine nachweisbare Funktion.
Wenn das Netz mit derselben Zellzahl und ungeordneter Zusatzkapazität
gleich gut abschneidet, bleibt der spezifische Vorteil der
Gewebearchitektur offen. Wenn allein die getrennte Zeitstruktur den
Vorteil reproduziert, sollte der nächste Versuch sie direkt
variieren.

## 6. Nachweise und Grenzen

Die Recherche ist eine gezielte Auswahl von Originalarbeiten,
Mathematik und Modellstudien. Suchschwerpunkte waren Lateralisierung
und Doppelaufgaben, räumliche Netzwerkmodelle, interregionale
Schleifen, Mustertrennung, Handlungskonkurrenz, Kleinhirn und
Aufgabenspezialisierung in rekurrenten Netzen. Wir haben auch
Gegenbefunde zu einfachen Übertragungen aufgenommen. Es handelt
sich um eine narrative Synthese ohne Anspruch auf Vollständigkeit
oder eine gepoolte Effektgröße. Die Tierstudien motivieren
Experimente. Für den Nachweis am regulären Modell zählen die
eigenen, getrennt ausgewiesenen Messungen.

Die geometrischen Analysen sind nachträglich. Die
[24 Starts zur Feldzuordnung](sensory_model/results/region-field.json.gz)
und die [24 Starts zur räumlichen Ersetzbarkeit](sensory_model/results/region-neighbors.json.gz)
sind innerhalb der jeweiligen Versuchsreihe über die Varianten
gepaart. Das Verfahren bestimmt die Entfernung aus den
Konstruktionskoordinaten, die Kontaktklasse aus der festgelegten
Framework-Version und die Reichweite aus den tatsächlich
gespeicherten Endpunkten. Die Geometrie unterscheidet mögliche
von unmöglichen Kontaktwegen. Die [Auswertung für die Grafik](sensory_organization/region_geometry_figure.py)
gibt auch die gepoolten Zählwerte aus. Sie lässt sich mit NumPy und
Matplotlib über `python3 -B -m sensory_organization.region_geometry_figure`
aus dem Verzeichnis `research` wiederholen. Das [Kleinhirnkapitel](KLEINHIRN_MATHEMATIK.md)
erklärt gesondert die Zeit- und Wechselwirkungsbeweise.

Aus `research` ausführen. Für die Feldrekonstruktion wird NumPy
über die unabhängigen Prüfmodule benötigt. Die anderen Python-Aufrufe
verwenden die Standardbibliothek. Die Beweise brauchen Lean 4.36
mit `Std`. Die Befehle starten keinen Gast.

```sh
python3 -B -m sensory_model.region_field
python3 -B -S -m sensory_model.region_geometry
python3 -B -S -m sensory_model.region_paths
python3 -B -S -m sensory_model.region_turnover
python3 -B -S -m unittest sensory_model.test_region_paths
python3 -B -m unittest sensory_model.test_region_field
lean +leanprover/lean4:v4.36.0 sensory_model/RegionPaths.lean
lean +leanprover/lean4:v4.36.0 sensory_model/RegionEffects.lean
lean +leanprover/lean4:v4.36.0 sensory_model/Cerebellum.lean
```
