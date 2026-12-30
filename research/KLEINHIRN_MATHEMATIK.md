# Braucht NERVA ein Kleinhirn?

**Eine frühzeitige Verknüpfung von Handlung und Kontext ist bei bestimmten
Aufgaben beweisbar nötig. Die biologische Dreischichtung ist dafür nur
eine mögliche Bauweise.** Im regulären Sensory-Modell fehlt eine eigens
angelegte Schaltung, die Wahrnehmung und Bewegungskopie zusammenführt,
eine Folge vorwegnimmt und mit später eintreffender Rückmeldung lernt.
Ob das vorhandene rekurrente Netz diese Funktion schon selbst entwickelt,
ist offen.

Eine wichtige Vorarbeit existiert. Im separaten
[Lampenversuch](sensory_organization/effects.md) arbeiten bereits 128
Zwischenzellen mit Bild- und Bewegungseingängen sowie 32 Zellen für
zwei mögliche Folgen. Unsere neue Nachzählung lokalisiert einen
Engpass. **In 127 neuen Ansichten mit vollständig richtigen Bewegungen
sind die relevanten Zwischenreaktionen unterscheidbar. Nur in 17 dieser
Ansichten sagt das Netz alle Folgen richtig voraus.** Die nächste
Gegenprobe sollte zuerst klären, wie die Folge aus den Zwischenzellen
gelernt und ausgelesen wird.

[Neuer Test mit 480 Lampennetzen](sensory_model/cerebellum_test.md) ·
[Versuche am regulären Sehmodell](REGIONEN_TEST.md) ·
[Originalmessungen](sensory_organization/results/effects.json.gz) ·
[Neue Nachzählung](sensory_model/cerebellum.py) ·
[Geprüfte Beweise in Lean](sensory_model/Cerebellum.lean) ·
[Reguläres Modell](../Modell/README.md) · Stand 30. Dezember 2026

## 1. Welche Teile fehlen im regulären Netz?

| Baustein | Bestand in NERVA | Offene Frage |
|---|---|---|
| Eingänge aus Wahrnehmung und Handlung | Bei eingeschalteter Rückmeldung führen [Motorereignis und Kopie der ausgeführten Handlung](../Modell/src/model/topology.rs#L349-L370) zu denselben drei gezogenen Kernzellen je Kanal. | Unterscheiden sich vorgeschlagene, ausgeführte und sichtbar wirksame Bewegungen in der Kernaktivität? |
| Mischpopulation | Die [Kernzellen](../Modell/src/model/topology.rs#L48-L113) haben erregende oder hemmende Ausgänge. Die ersten [Kernkontakte](../Modell/src/model/topology.rs#L276-L299) entstehen räumlich. | Entsteht eine Menge von Zellen, die auf bestimmte Paare aus Handlung und Kontext selektiv reagiert? |
| Gewebearchitektur | [Gemischte Verbindungen, Schichten und Zellgruppen](../Modell/src/model/hemispheres.rs#L10-L29) ordnen den Kern. Die Schichtvariante schließt die letzte Schicht zur ersten. | Verbessern gezielte Eingangsverteilung, Hemmung und eine abweichende Ausgangsstruktur die Vorhersage? |
| Ausgänge | Reguläre Motorzellen erhalten ihre [direkten Zuflüsse](../Modell/src/model/topology.rs#L300-L348) aus erregenden Kernzellen. | Hilft eine vorgeschaltete Gruppe mit direkter Erregung und zeitlich abgestimmter Hemmung? |
| Rückmeldung zum Lernen | Die [chemischen Profile](../Modell/src/model/topology.rs#L135-L142) betreffen Verarbeitungszellen. [Paar- und Dreifaktorregel](../Modell/src/model.rs#L447-L514) sind verfügbar. | Enthält das lokale Signal Information darüber, **welche** erwartete Folge ausblieb und **wann** dies geschah? |

Damit stehen Teile des benötigten Mechanismus bereits zur Verfügung.
Die Wahl des hippocampalen Profils, dreier Schichten oder zusätzlicher
Hemisphären stellt diese Funktionen nicht automatisch her. Insbesondere
löst eine Vorhersageregion allein die [Beschränkung der Kontaktbildung auf den
Kern](../Modell/src/model.rs#L1408-L1444) oder eine verstummte
Motorzelle mit negativem Eigenstrom nicht.

### Warum drei gleich große Schichten mit 256 Kernzellen scheitern

Die [aktuelle Validierung](../Modell/src/model/hemispheres.rs#L46-L75)
fordert für `Layers(3)`, dass die Größe **jedes** Teils durch drei
teilbar ist. Für Größen $n_i=3q_i$ ergibt sich zwingend
$\sum_i n_i=3\sum_i q_i$. Da $256=3\cdot85+1$, kann **keine**
Zahl oder Wahl von Teilgrößen bei insgesamt 256 Zellen diese Bedingung
erfüllen. Das gilt durch dieselbe Prüfung auch für `Clusters(3)`.
Die Lean-Sätze `sumDivisible` und `noThreeLayers` prüfen den Schluss.

Das Hindernis entsteht aus der Implementierung. Eine Kontrollserie mit
288 Zellen erlaubt gleich große Teile für 1, 2, 3, 4, 6, 8 und 16
Hemisphären und drei gleich große Schichten je Teil. Selbst bei 16
Teilen bleiben sechs Zellen je Schicht. Die weiteren
[Kapazitätsgrenzen für Kontakte](../Modell/src/model/hemispheres.rs#L112-L139)
müssen ebenfalls gelten. Alle Vergleiche dieser Serie brauchen eine
eigene 288er-Referenz. Ein Vergleich allein mit dem bisherigen
256er-Netz würde die Zellzahl mit der Schichtung vermengen.

## 2. Warum das biologische Gewebe so unterschiedlich verschaltet ist

Die folgenden Zuordnungen sind funktionale Hypothesen. Ein
anatomischer Befund zeigt den Aufbau, eine Intervention prüft einen
Beitrag in einer bestimmten Aufgabe und eine Simulation zeigt, was
unter ihren Annahmen möglich ist. Keine dieser Methoden beweist allein,
dass die Evolution nur diese Bauform zulässt.

### Eingang, Expansion und Mustertrennung

* **Körnerschicht.** Viele kleine erregende Körnerzellen verarbeiten
  Kombinationen von Moosfasereingängen. Golgi-Zellen hemmen sie.
  In der **Molekularschicht** treffen Parallelfasern der Körnerzellen
  auf die weit verzweigten Dendriten der Purkinje-Zellen. Deren
  Zellkörper liegen in einer eigenen schmalen Schicht. Die
  Purkinje-Zellen hemmen unter anderem tiefe Kleinhirnkerne, die
  zugleich direkte erregende Zuflüsse erhalten. Das ermöglicht eine
  indirekte hemmende und eine direktere erregende Wirkung auf dieselben
  nachgelagerten Bereiche. Die tiefen Kerne liegen außerhalb der drei
  Zellschichten. [Anatomische Übersicht und Schaltbild, Abb. 1](https://www.frontiersin.org/journals/neural-circuits/articles/10.3389/fncir.2020.611841/full)
* **Wenige Kontakte je Zelle können viele verschiedene Kombinationen
  liefern.** [Litwin-Kumar et al. (2017)](https://glomerul.us/papers/2017-optimal-connectivity.pdf)
  zeigen analytisch und in Simulationen, wann niedrige Eingangsgrade
  die Dimension einer nichtlinearen Darstellung bei begrenztem Budget
  begünstigen. Das Optimum hängt etwa von der Eingangsstatistik und
  der Art der Plastizität ab. Viele Zellen mit denselben Eingängen und
  derselben Reaktion vergrößern die Darstellung kaum.
* **Räumliche Nähe allein reicht als Erklärung nicht immer.**
  [Han et al. (2026)](https://www.frontiersin.org/journals/computational-neuroscience/articles/10.3389/fncom.2026.1717379/full)
  fanden bei der Rekonstruktion aus einem ausgewählten Gebiet einer
  adulten Maus eine strukturierte Auswahl von Moosfasereingängen.
  Aus Sicht einzelner Endigungen war die Verteilung auf Zielzellen
  eher mit dem räumlichen Zufallsmodell vereinbar. Für NERVA folgt
  eine konkrete Kontrolle. Eingangs- und Ausgangsgrade sowie Distanzen
  konstant halten und dann prüfen, **welche Quellen gemeinsam** auf
  eine Zelle treffen.

### Hemmung und die Frage nach der richtigen Aktivitätsdichte

Bei wachen Mäusen vergrößerte eine Blockade der lokalen synaptischen
Hemmung die Überlappung aktiver Körnerzellgruppen und beeinträchtigte
ein gelerntes Verhalten. Auch der zeitliche Verlauf änderte sich. Die
Streuung der Antwortzeit verschwand dabei nicht.
[Interventionsstudie zur Mustertrennung (2024)](https://www.nature.com/articles/s41593-023-01565-4)

Eine pauschale Forderung nach möglichst wenigen aktiven Zellen wäre
zu stark. [Xie et al. (2023)](https://elifesciences.org/articles/82914)
zeigen in einer Lerntheorie, warum bei glatten kontinuierlichen
Abbildungen dichtere Codes nützen können und bei unregelmäßigen
Zuordnungen eine dünnere Aktivierung. [Yu et al. (2026)](https://doi.org/10.1371/journal.pcbi.1015023)
vergleichen in Simulationen zwei Schaltungen. In einer wird Hemmung
schon vom Eingang ausgelöst, in der anderen von der Aktivität der
Körnerzellen selbst. Die rückgekoppelte Hemmung half dort besonders
bei zeitlichen Verläufen. Bei statischer Mustererkennung konnten beide
Schaltungen gut abschneiden. Bei nacheinander gelernten Aufgaben hing
der Erhalt auch mit der Überlappung der aktivierten Zellen zusammen.

Für NERVA sind **drei verschiedene Messwerte** nötig. Wie viele
Eingänge hat jede Zelle? Welcher Anteil der Zellen feuert gleichzeitig?
Wie häufig feuert dieselbe Zelle in verschiedenen Zeitabschnitten und
Aufgaben? Eine stark vernetzte Zelle kann selten feuern. Viele
zeitlich kurze Reaktionen können in einem langen Messfenster wie eine
dichte gemeinsame Aktivierung aussehen.

### Vorhersage, Ausgabe und Lernzeitpunkt

* [Streng, Popa und Ebner (2018)](https://www.nature.com/articles/s41467-018-03541-0)
  verschoben bzw. verbargen die sichtbare Rückmeldung bei einer
  Bewegungsaufgabe. Sie fanden in Purkinje-Zellen vorauseilende,
  bewegungsbezogene sowie nachfolgende, rückmeldungsbezogene Signale.
  Im Desktopversuch sollte eine Verschiebung des sichtbaren
  Handlungseffekts diese beiden Beiträge zeitlich trennen können.
* [Suvrathan, Payne und Raymond (2016)](https://pubmed.ncbi.nlm.nih.gov/27839999/)
  fanden bei der Plastizität von Parallelfaser-Kontakten zu
  Purkinje-Zellen im Flocculus eine enge Abstimmung auf etwa 120 ms.
  Im Vermis waren mehrere Intervalle vertreten. Das spricht dafür,
  Lernfenster anhand der gemessenen Verzögerung einer Aufgabe zu
  wählen. Die 120 ms sind kein allgemeiner NERVA-Parameter.
* Beim [Lernen einer zeitlich abgestimmten Lidreaktion bei Mäusen
  (2024)](https://www.nature.com/articles/s41593-024-01594-7)
  waren Signale der Kletterfasern für den Erwerb entscheidend. In
  einer [anderen Aufgabe mit Belohnungen (Jin und Hull, 2025)](https://www.sciencedirect.com/science/article/pii/S0960982225010012)
  trugen Kletterfasersignale auch Eigenschaften eines
  Belohnungsvorhersagefehlers. Beide Befunde begründen die Prüfung
  eines separat eintreffenden Lernsignals. Sie identifizieren
  keinen universellen Fehlerkanal für alle Aufgaben.

## 3. Was für die Lampenaufgabe mathematisch notwendig ist

### Die Information muss rechtzeitig ankommen

In der [Versuchsschaltung](examples/sensory_organization/forecast/graph.rs#L122-L145)
läuft der einzige Weg von der ausgelösten Handlung zu den Lampenzellen
über die Bewegungskopie mit Dauer $d$, danach über 400 µs zur
Zwischenzelle und 350 µs zur Lampenzelle. Jede zusätzliche
Verarbeitungszeit ist nichtnegativ. Für eine durch diese Handlung
beeinflusste Lampenantwort bis zur Frist von 3.300 µs gilt deshalb

$$
t_{\mathrm{A}}+d+400+350\leq 3300
\quad\Longrightarrow\quad
t_{\mathrm{A}}+d\leq 2550 .
$$

Für einen Auslöser bei $t_{\mathrm{A}}=991$ µs bleiben höchstens 1.559 µs für $d$.
Bei $d=400$ erreichen Kopie und Kontext die Zwischenzelle zeitgleich
bei $991+400+400=1+1790=1791$ µs. Bei 582 der 626 richtigen
Bewegungen auf neuen Beispielen des gebündelten Arms liegt genau diese
Zeitgleichheit vor. Bei $d=10\,400$ ist eine Wirkung der **aktuellen**
Kopie vor der Frist selbst für einen sofortigen Auslöser ausgeschlossen.
Das folgt aus den Kantenlaufzeiten. Die Lean-Sätze `deadline` und
`lateCopyCannotArrive` prüfen die Rechnung.

Die Aussage gilt für die in diesem Versuch verfügbaren Wege. Eine
Schaltung mit einem direkten Weg vom Handlungsbild zur Vorhersage
könnte die **intendierte** Bewegung erraten. Ob sie auch die
tatsächliche Bewegung vorhersagt, erfordert absichtlich auseinanderfallende
Absicht und Ausführung. Schon im [regulären Modell](../Modell/src/model.rs#L52)
umfasst ein Fenster 50.000 µs. Die Zeitwerte des Lampenversuchs
lassen sich daher nicht direkt auf die Abfolge von Desktopbildern
übertragen.

### Die Wirkung muss von der Kombination abhängen

Es gibt zwei Handlungen $a$, zwei Kontexte $c$ und zwei Welten $w$,
jeweils mit Werten 0 und 1. Die
[simulierte Umwelt](examples/sensory_organization/forecast.rs#L201-L209)
wählt die Lampe $a\oplus c\oplus w$. Für eine korrekte Vorhersage
müssen mindestens vier Zellen der richtigen Lampengruppe und
mindestens zwei mehr als in der falschen Gruppe aktiv sein.
[Definition der Auslese](sensory_organization/forecast.py#L121-L133)

Für Welt 0 sei $D_{ac}$ die Zahl aktiver Zellen von Lampe 0 minus
der Zahl für Lampe 1. In Welt 1 kehren wir dieses Vorzeichen um.
Dann erzwingen die vier richtigen Vorhersagen in jeder Welt

$$
D_{00}\ge 2,\quad D_{01}\le -2,\quad
D_{10}\le -2,\quad D_{11}\ge 2 .
$$

**Beweis.** Addition der vier in Zielrichtung orientierten Abstände
ergibt zwingend den Wechselwirkungskontrast

$$
C = D_{00}-D_{01}-D_{10}+D_{11} \ge 8.
$$

Bei jeder additiven Darstellung $D_{ac}=u_a+v_c$ heben sich alle
vier Beiträge paarweise auf. Es folgt $C=0$, ein Widerspruch. Das
gilt auch mit einem zusätzlichen konstanten Schwellenversatz.
Jede additive Näherung muss bei mindestens einer der vier
Antworten um mindestens zwei Zellen abweichen. Andernfalls wäre
der Betrag ihrer Kontrastabweichung kleiner als acht.

**Gegenbeispiele.** Die vier Differenzen $(8,0,0,0)$ erreichen
den Kontrast acht und enthalten dennoch drei Gleichstände.
$(2,-2,-2,2)$ erfüllt alle Abstände, kann aber jeweils aus
nur zwei aktiven Zellen gegenüber null bestehen. Damit verfehlt
die Antwort die Mindestzahl vier. Der Kontrast ist eine
notwendige, keine hinreichende Bedingung.
`necessaryContrast`, `contrastNotSufficient`, `additiveFails` und
`additiveResidual` in [Lean](sensory_model/Cerebellum.lean) prüfen
die ganzzahligen Aussagen.

**Wo muss diese Wechselwirkung entstehen?** Jede rein additive
letzte Antwort ist ausgeschlossen. Die Rechnung lässt offen, ob
bereits Zwischenzellen bestimmte Paare bevorzugen oder eine
nichtlineare Auslese zuvor getrennte Informationen verbindet.
Vier Zellen, die je auf genau ein Handlung-Kontext-Paar ansprechen,
und eine entsprechende Zuordnung zu den Ausgängen genügen als
abstraktes Gegenbeispiel zur Notwendigkeit vieler Schichten.
Das beweist eine Darstellbarkeit. Den Erwerb dieser Zuordnung durch
lokales Lernen muss man gesondert zeigen.

### Warum zusätzliche Kontakte eine Unterscheidung sogar erschweren können

Ein bewusst vereinfachtes Rechenbeispiel isoliert die Geometrie.
Von 32 Quellen sind bei jedem von zwei Reizen zwölf aktiv, zehn davon
gemeinsam. Jede Zwischenzelle wählt unabhängig von den anderen
gleichverteilt $k$ verschiedene Quellen und feuert genau dann, wenn
**alle** ihre Quellen aktiv sind. Insgesamt stehen 512 ankommende
Kontakte zur Verfügung, also $M=512/k$ Zwischenzellen. Die
Ausgangskontakte und Kosten zusätzlicher Zellen sind hier ausgeblendet.

Es gibt $\binom{32}{k}$ mögliche Quellmengen. Für den ersten Reiz
sind $\binom{12}{k}$ vollständig aktiv, bei beiden gemeinsam
$\binom{10}{k}$. Die beiden Möglichkeiten, nur auf den ersten
oder nur auf den zweiten zu reagieren, schließen sich aus.
Folglich gilt für eine unterscheidende Zelle

$$
q_k = 2\,\frac{\binom{12}{k}-\binom{10}{k}}{\binom{32}{k}}.
$$

Die erwartete Zahl unterscheidender Zellen beträgt $M q_k$.
Wegen der unabhängigen Auswahl zwischen Zellen ist die
Wahrscheinlichkeit, dass beide Antworten im **gesamten** Feld
identisch sind, $(1-q_k)^M$.

| Quellen pro Zelle | Zellen | Erwartete Zahl unterscheidender Zellen | Wahrscheinlichkeit gleicher Feldantwort |
|---:|---:|---:|---:|
| 1 | 512 | 64,000 | 2,03 × 10⁻³⁰ |
| 2 | 256 | 21,677 | 1,46 × 10⁻¹⁰ |
| 4 | 128 | 2,029 | 12,94 % |
| 8 | 64 | 0,00548 | 99,45 % |

Für $k=1$ können einzelne Reize gut auseinandergehalten werden,
aber eine lineare Summe unveränderter getrennter Handlungs- und
Kontextkanäle scheitert an der oben bewiesenen Kreuzregel.
Bei $k=8$ bleiben unter der starken Koinzidenzforderung fast alle
Zellen stumm. Weder maximale Mischung noch maximale Trennung ist
allgemein optimal. Die Annahmen gelten für dieses Rechenbeispiel.
Die echten NERVA-Zellen integrieren gewichtete und zeitlich
versetzte Signale. Aus der Tabelle lässt sich keine optimale
Eingangszahl für sie ablesen.

## 4. Neue Nachzählung am archivierten NERVA-Lampenversuch

Wir haben das [vorhandene Archiv](sensory_organization/results/effects.json.gz)
unter einer neuen Frage ausgewertet, ohne ein Modell neu zu trainieren.
Die Analyse ist nachträglich und beschreibend. Sie untersucht den
separaten Sensory-Versuchsaufbau mit 948 Zellen. Es sind **keine
neuen Desktop-Sitzungen**.

Je Bedingung ergeben 32 Starts, zwei Belegungen der Handlungsauslöser
und drei neue Bilddarstellungen zusammen 192 Ansichten. Jede Ansicht
enthält vier Bildpaare. So entstehen 768 Fälle pro Bedingung. Ein
richtiger Fall verlangt dieselbe richtige Handlung und die
Vorhersage beider entgegengesetzter Wirkungen in den zwei
Welten. Eine vollständige Ansicht verlangt alle vier richtigen Fälle.
Für Aussagen über Streuung ist der Netzstart die Einheit. Die
übrigen Messungen sind innerhalb eines Starts abhängig.

Die Auswertung prüft die Familie mit dem
[bisherigen Versuchsprüfer](sensory_organization/forecast.py#L197-L258)
und zählt danach die Impulsfolgen neu. Die Prüfungen beginnen auf
[getrennten eingefrorenen Kopien](examples/sensory_organization/forecast.rs#L242-L256).
Auf den deterministischen Kopien muss bei identischem
Anfangszustand und identischen Eingangssignalen auch die Antwort
einer Lampenzelle vor der Frist gleich sein. Wir erfassen daher
für die 128 Zwischenzellen die Paare aus Zellnummer und Zeitpunkt
bis einschließlich $3300-350=2950$ µs. Spätere Impulse kommen zu
spät. Die beiden Welten haben vor dem Lampenausgang übereinstimmende
Zwischenimpulse.

**Trennbar** heißt in der Tabelle, dass innerhalb einer Ansicht
kein Paar mit verschiedenen Ziellampen dieselbe solche
Zwischenfolge besitzt. Der Begriff bezeichnet Unterscheidbarkeit
bei exaktem Vergleich, ohne Annahme eines linearen Auslesers.
Bereits ein einzelner Zeitunterschied genügt. Die Bedingung
garantiert weder Robustheit noch eine über alle Ansichten
hinweg passende Zuordnung.

| Bedingung mit neuen Bildern | Richtige Einzelfälle / 768 | Alle Bewegungen richtig / 192 | Davon trennbar | Davon beide Kontraste ≥ 8 | Vollständige Ansichten / 192 | Starts mit mindestens einer vollständigen Ansicht / 32 |
|---|---:|---:|---:|---:|---:|---:|
| Ein Hauptteil | 379 | 108 | 108 | 107 | 18 | 11 |
| Zwei Hauptteile, gebündelt | 399 | 127 | 127 | 125 | 17 | 10 |
| Vier Hauptteile | 393 | 122 | 122 | 118 | 16 | 9 |
| Zwei, fünf gleiche und eine gegenüberliegende Bewegungskopie | 132 | 127 | 127 | 81 | 0 | 0 |
| Zwei, dieselbe Mischung mit Stärkeausgleich | 386 | 127 | 127 | 122 | 15 | 9 |
| Zwei, Rückmeldung in der Hälfte der Übungen vertauscht | 78 | 127 | 127 | 25 | 0 | 0 |
| Zwei, Lernen der Folgen blockiert | 0 | 127 | 127 | 0 | 0 | 0 |
| Zwei, Kopie beim Test erst nach 10.400 µs | 0 | 127 | 0 | 0 | 0 | 0 |

Die beiden mittleren Diagnosespalten beziehen sich jeweils auf
Ansichten mit vier richtigen Bewegungen. Die ersten drei Zeilen
haben in der Zusatzregion dieselbe Bündelung. Die ein- und
vierteiligen Varianten bezeichnen die vorgeschalteten Hauptteile.
Die betrachteten Zusatzneuronen sind im
[Versuch alle erregend](examples/sensory_organization/forecast/graph.rs#L78-L109).
Der Vergleich prüft daher keine schon eingebaute Golgi- oder
Purkinje-Schaltung.

Die Rangfolge eines, zweier und vier Hauptteile wechselt mit dem
Erfolgskriterium. Die [bereits berechneten gepaarten Intervalle](sensory_organization/effects.md#wie-weit-trägt-der-befund)
für die Unterschiede der Einzelfälle schließen null ein.
Eine allgemeine Überlegenheit zweier Hemisphären ist damit offen.
Dagegen ist die Wirkung der Kopien gut eingrenzbar. Ohne Lernen
liegen unterscheidbare Zwischenfolgen vor und die Zuordnung gelingt
trotzdem nicht. Bei zu später Kopie geht bereits die
Unterscheidbarkeit verloren. Beim Stärkeausgleich kehren viele
Treffer zurück, obwohl die Eingänge weiterhin gemischt sind.

### Wo die 192 neuen Ansichten im gebündelten Hauptarm scheitern

Die Tabelle ordnet jede Ansicht genau einer Zeile zu. Zunächst zählt
die Bewegung, danach prüfen wir die acht Vorhersagen gemeinsam.

| Erste zutreffende Bedingung | Ansichten |
|---|---:|
| Mindestens eine der vier Bewegungen falsch oder ausgeblieben | 65 |
| Bewegungen korrekt, mindestens einmal mehr Zellen für die falsche Lampe | 14 |
| Keine falsche Mehrheit, mindestens ein Gleichstand bei null zu null | 60 |
| Keine falsche Mehrheit, Gleichstand nur bei aktiven Gruppen | 34 |
| Immer richtige strikte Mehrheit, aber eine Ausgabebedingung verfehlt | 2 |
| Alle acht Vorhersagen genügen den Bedingungen | 17 |
| **Summe** | **192** |

Die 60 Ansichten mit einer stummen Probe können zusätzlich
Gleichstände aktiver Gruppen enthalten. In den letzten 17 Fällen
waren auch alle Mindestzahlen von vier erfüllt. Auf den
Übungsansichten erreichten 149 von 192 das volle Ziel.

**Eine niedrigere Ausgabeschwelle allein kann hier höchstens zwei
weitere Ansichten retten.** Beweis für alle Regeln, die auf denselben
gemessenen Zählwerten eine eindeutige Mehrheit fordern. Sind $g$
richtige und $b$ falsche Zellen aktiv und gilt $g\le b$, so ist
$g\ge b+\delta$ für jeden ganzzahligen Mindestvorsprung
$\delta\ge1$ ausgeschlossen. Das prüft `wrongOrTie` in Lean.
Nur $17+2=19$ Ansichten erfüllen überhaupt alle strikten Mehrheiten.
Eine geänderte neuronale Schwelle könnte die Zählwerte selbst
verändern. Auch ein Ausleser, der Impulszeiten einbezieht, fällt
außerhalb dieser Schranke.

Damit haben wir zwei gut unterscheidbare experimentelle Ziele.
Eine einzige fehlende Antwort kann die Gesamtwertung zerstören.
Bei null zu null sollte geprüft werden, ob die relevanten Zellen
rechtzeitig genügend Erregung erhalten. Bei einem Gleichstand mit
Aktivität auf beiden Seiten ist die selektive Zuordnung der
Eingänge und die Wirkung von Hemmung wichtiger. Eine pauschale
Erhöhung von Aktivität könnte den zweiten Fall sogar verschlechtern.

## 5. Der nächste kontrollierte Versuch im regulären Modell

### Zuerst klären, welche Funktion schon vorhanden ist

1. **Handlung und sichtbare Wirkung kreuzen.** Zwei äußerlich
   unterscheidbare Situationen und zwei mögliche Bewegungen im
   isolierten Gast verwenden. Unter sonst gleichen Bedingungen die
   sichtbare Wirkung der zwei Handlungen vertauschen. NERVA bekommt
   weiterhin nur die üblichen visuellen Eingänge und die reguläre
   Rückmeldung der ausgeführten Kanäle. Zuordnung, Anwendungsname,
   Solltaste und Ergebnis bleiben außerhalb des Netzes.
2. **Den Zeitpunkt festhalten.** Vor dem ersten geänderten Gastbild
   die Impulse je Gruppe protokollieren. Im Vergleich auf Kopien
   Bewegungskopie und sichtbare Folge jeweils einzeln zeitlich
   verschieben. Die Kopie muss vor der relevanten Frist tatsächlich
   ankommen. Bei abgeschaltetem Eingang, verschobener Kopie,
   gesperrtem Gewichtslernen und passiver Bildwiedergabe getrennt
   prüfen. Eine starke Antwort auf eine Eingabe erlaubt noch keine
   Aussage darüber, ob die Ursache der späteren Änderung gelernt wurde.
3. **Den Einfluss einer Vorhersage testen.** In einer unerwartet
   vertauschten Szene die Zahl passender Korrekturen und die
   Latenz ab der ersten sichtbaren Abweichung messen. Auf
   eingefrorenen Kopien nur den untersuchten Rückweg unterbrechen
   und gleich viele andere Kontakte als Kontrolle unterbrechen.
   Die erste Bewegung und deren Zeitpunkt mitprüfen. Der
   [Lampenversuch mit Rückweg](sensory_organization/motor_return.md)
   zeigt, wie die Sperrzeit allein eine scheinbar sinnvolle
   Unterdrückung von Wiederholungen erzeugen kann.

### Dann die Gewebearchitektur variieren

Die folgenden Eingriffe sind Vorschläge für den Forschungsaufbau.
Sie sind noch keine vorhandenen Optionen des Desktop-Modells.

| Schritt | Hypothese und kontrollierter Vergleich | Wann wäre die Erklärung geschwächt? |
|---|---|---|
| A · Mischung | Mit denselben Zellen kontrollieren, welche Wahrnehmungs- und Bewegungseingänge gemeinsam konvergieren. Grad- und distanzgleiche zufällige Umlenkung sowie Abgleich der eintreffenden Stärke vorsehen. | Der Vorteil verschwindet nach Stärkeausgleich oder bei geänderter Oberfläche. |
| B · Expansion | Bei konstantem Gesamtbudget einen größeren Anteil der Verarbeitungszellen für unterschiedliche Kombinationen einsetzen. Eingangszahl pro Zelle und Feldgröße zusätzlich einzeln variieren. | Zusätzliche Zellen kopieren vorhandene Antworten oder die Zahl stiller Prüfungen steigt. |
| C · Hemmung | Vorhandene hemmende Zellen entweder überwiegend vom Eingang oder von der Mischpopulation ansteuern. Zellzahl, Polaritäten und Kontaktbudget beibehalten, Aktivitätsniveau auch mit einer unspezifischen Hemmung angleichen. | Eine globale Absenkung der Aktivität liefert dieselbe Trennung. Bei unveränderter Trefferquote werden richtige Vorhersagen regelmäßig zu spät ausgegeben. |
| D · Ausgang | Erregenden Direktweg mit zusätzlicher zeitversetzter Hemmung auf eine nachgeschaltete Gruppe von Kernzellen vergleichen. Die regulären Motorausgänge beibehalten. | Ohne den vermuteten Rückweg bleiben Vorwegnahme, Korrektur und Fehlerrate gleich. |
| E · Entwicklungsfähigkeit | Den erfolgreichen Aufbau mit einem anfänglich gemischten Netz und freier Entwicklung vergleichen. Nur an tatsächlich erreichbaren Kanten Grad, Distanz, Laufzeit und lokale Wachstumsgelegenheiten abgleichen. | Dasselbe Muster entsteht auch bei vertauschter Rückmeldung oder vollständig aus der räumlichen Verteilung freier Nachbarn. |

Bei jeder Stufe vollständig richtige **neue** Ansichten, die
Verteilung der Fehlerarten und den Erhalt nach einer zweiten
Aufgabe gemeinsam bewerten. Die Hemisphärenzahl erst mit der
aussichtsreichsten lokalen Variante kreuzen. Starts paaren,
Lernreihenfolgen vertauschen und Schwellen an einem Pilotdatensatz
festlegen. Ein positiver Befund sollte auf weiteren Starts und
anderen Anwendungen bestehen. Eine Verbesserung bei der
Lampenaufgabe allein genügt für eine Umstellung des regulären
Desktop-Modells nicht.

## 6. Nachprüfen

Die Befehle im Verzeichnis `NERVA_Modell/research` ausführen. Für
die Nachzählung sind Python mit Standardbibliothek und das
vorhandene Archiv ausreichend. Der Lean-Teil benötigt nur `Std`.

~~~sh
lean +leanprover/lean4:v4.36.0 sensory_model/Cerebellum.lean
python3 -B -S -m sensory_model.cerebellum --expansion
python3 -B -S -m sensory_model.cerebellum
python3 -B -S -m sensory_model.cerebellum --starts
~~~

Die Spalten `actions` und `pairs` zählen von 768 Einzelfällen die
richtigen Bewegungen bzw. Bewegungen mit beiden richtigen Folgen.
`aligned` zählt unter den richtigen Bewegungen zeitgleiche nominelle
Ankünfte von Kontext und Kopie an der Mischpopulation. Von 192
Ansichten haben `policy` alle vier Bewegungen richtig. In dieser
Teilmenge zählen `separated` die trennbaren Zwischenfolgen, `contrast`
die Ansichten mit zwei Kontrasten von jeweils mindestens acht und `no_loss`
Ansichten ohne falsche Mehrheit. `silent_tie` und `active_tie`
trennen darin die Fälle mit Gleichstand. `unique` verlangt überall
eine strikte Mehrheit, `margin` mindestens zwei Stimmen Abstand und
`complete` zusätzlich mindestens vier richtige Stimmen je Probe.
`successful_seeds` zählt Starts mit wenigstens einer vollständigen
Ansicht. Die Zeilen für 10.400 µs verwenden dieselben gelernten
Gewichte wie die für 400 µs und ändern nur die Kopielaufzeit bei
der Prüfung.

Lean prüft die angegebenen bedingten mathematischen Schlüsse.
Die Modellannahmen und die empirischen Häufigkeiten werden durch
die verlinkte Implementierung und Nachzählung überprüfbar.
Eine formale Verifikation des Rust-Simulators oder ein Beweis
biologischer Notwendigkeit ist damit nicht verbunden.
