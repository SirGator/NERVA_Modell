# LR-0078 · Wann feuern neu entstandene Zellen?
> **Archivstand vor LR-0079.** Die ursprünglichen Messdaten bleiben hier
> erhalten. Für die damalige Simulation mit Bewegung die
> [archivierten Revisionen](../stationary/README.md) verwenden.
> Auf dem aktuellen Arbeitsstand prüfen die folgenden Skripte die
> stationären Fälle und gegebenenfalls die neuen Geburtstabellen.

**Drei schwache lokale Kontakte ermöglichten in beiden Serien die erste
Entladung. Eine zuverlässige Änderung der binären Antworten älterer
Zellen durch die neuen Ausgänge blieb aus.** In einzelnen Sitzungen
verschoben sich die ersten Spikezeiten. Ob dies für eine Aufgabe nützt,
bleibt offen.

[Versuchsplan](PLAN.md) · [Rust-Versuch](../examples/child_integration.rs) ·
[Auswertung](analyze.py) · [Alle Arme](results/summary.csv) ·
[Intervalle](results/effects.csv) · [Explorative Kontrollen](FOLLOWUP.md)

## Versuchsaufbau

Ausgangspunkt war der [Befund aus LR-0077](../aesm_paths/README.md).
Ein einzelner schwacher Kontakt konnte bei den gemessenen Ereignisabständen
keinen ersten Spike auslösen. Neue Kontakte durch die untersuchte
Koaktivitätsregel setzen bereits Entladungen voraus. Wir untersuchten,
ob mehrere schwache Quellen diese Anfangshürde überwinden.

Je Serie kreuzten wir sechs neue Netzstarts mit drei neuen
Reizfamilien. Jede der 18 Kombinationen startete in neun Varianten mit
identischen 128 Gründern, 1024 Kontakten und 32 Reizorten. Auf 50
Lernfenster à 32 ms folgten zwei getrennte Proben XY und YX von je
32 ms auf Kopien. Die neuen Zellen erhielten zu keinem Zeitpunkt
einen externen Puls. Die Lernregeln hatten keinen Zugriff auf Auswertungen,
Vergleichsgruppen oder spätere Eingriffe. Die Familien sind synthetisch.
Es gab hier keine neue Aufnahme in der Debian-VM.

Der optionale `DevelopmentPlan.birth_contacts` ergänzt die lokale
Geburtsregel. Das Kind erhält einen Kontakt seines Elternteils und bei
`count=3` zwei weitere erregende Gründer im Radius um das Kind. Maßgeblich
ist die Geometrie nach den geplanten Versetzungen. Die zusätzlichen
Quellen dürfen bei `active_only=true` nur aus den im laufenden Fenster
aktiven Gründern stammen. Eine zeitliche Koinzidenz ist dabei nicht
vorgeschrieben. Das Vorzeichen des Elternteils bleibt erhalten.

Eine Geburt benötigt sämtliche Kontakte und den vollen Preis vorab vom
Elternkonto, hier 25 oder 43 Einheiten. Die Slots im Versuchsaufbau
sind auf ein Kind pro Gründer auf Lebenszeit begrenzt. Ohne Spike über
32 Lernfenster darf der Mechanismus ein Kind mit seinen verbliebenen
Geburtskontakten abbauen. Später erworbene Kontakte, Schutz, offene
Ereignisse oder konkurrierende Änderungen verhindern den Abbau. Ohne
die neue Option gelten weiterhin die Bedingungen von LR-0077, wo auch
Zustellungen die Frist zurücksetzen.

## Entladung und Einbindung

Jedes Zahlenpaar nennt Serie 1 und Serie 2. Die Tabelle zählt Kinder
jeweils über 18 Sitzungen, auch bei späterem Abbau. Die letzte Spalte
zählt am Ende vorhandene Zellen mit mindestens einem Ausgang.

| Variante | Geburten | Im Lernlauf mindestens ein Spike | Mit Ausgang |
|---|---:|---:|---:|
| Ein Kontakt 0,4 | 1390 / 1410 | 0 / 0 | 0 / 0 |
| Ein Kontakt 1,4 | 1416 / 1425 | 1125 / 1161 | 829 / 908 |
| Ein Kontakt 1,2 | 1416 / 1422 | 1125 / 1159 | 829 / 901 |
| **Drei Kontakte 0,4, aktive Quellen** | **1035 / 965** | **250 / 315** | **117 / 154** |
| Drei, ohne Aktivitätsfilter | 1039 / 968 | 171 / 252 | 76 / 122 |
| Drei, Radius 0,45 statt 0,9 | 781 / 774 | 206 / 270 | 98 / 131 |
| Drei, spätere Kontaktbildung und Pruning aus | 1419 / 1576 | 204 / 366 | 0 / 0 |
| Ein Kontakt 0,4, knappes Budget | 142 / 134 | 0 / 0 | 0 / 0 |
| Drei, aktive Quellen, knappes Budget | 17 / 20 | 1 / 3 | 1 / 1 |

Bei den drei aktiven Quellen gegenüber dem schwachen Einzelkontakt
ergaben sich je Sitzung **13,89 [9,28 bis 20,17]** und
**17,50 [11,78 bis 25,00]** zusätzliche feuernde Kinder. Damit wurde
das erste vorab festgelegte Kriterium in beiden Serien erfüllt.
Die Intervalle stammen aus 4000 gepaarten Bootstrapziehungen über die
gekreuzten Netzstarts und Reizfamilien je Serie. Die geringe Zahl
unterschiedlicher Quellen begrenzt die Aussagekraft.

Beim Einzelkontakt 1,2 ist die nominelle Summe der Beträge dieselbe
wie bei drei Kontakten 0,4. Der einzelne starke Impuls kann schon
allein die Schwelle 1 übersteigen. Unterschiedliche Vorzeichen,
Distanzen, Ereigniszeitpunkte und Kosten verhindern eine Gleichsetzung
der tatsächlichen Anregung. Die Armvergleiche prüfen ganze Regeln und
die jeweils daraus entstandenen Populationen. Sie vergleichen keine
identischen Kinder bei identischer Aktivität.

Bei 246 von 250 bzw. 310 von 315 feuernden Kindern im Hauptarm
lieferten drei verschiedene Quellen in den letzten 4 ms bis einschließlich
des ersten Spikes positive Beiträge. In der ergänzenden Prüfung erfüllten
22 bzw. 20 Kinder die engere Bedingung dreier Beiträge von jeweils
mindestens 0,36 innerhalb von 400 µs. Alle feuerten. Die
[mathematische Hinlänglichkeit](../../../NERVA_Math/research/lean/Research/Selectivity/WeakInputs.lean)
bezieht sich auf ein reduziertes Modell mit 4 ms Zeitkonstante.
Weitere Muster konnten im Versuch ebenfalls zur Entladung führen.

Das übliche Budget betrug 96 Einheiten je Zelle mit Nachschub 48
je Fenster. Bei 64 und 29 wie in LR-0077 brach die Zahl der Geburten
ein. Die drei schwachen Kontakte kosten 18 Einheiten mehr als einer.
Auch andere lokale Operationen konkurrieren um die Mittel. Der
Budgetwechsel betrifft das ganze Gewebe und erlaubt keine eindeutige
Zuordnung zum Geburtspreis. Der Hauptarm gab insgesamt 4.376.759 bzw.
4.749.425 Einheiten aus, der schwache Einzelkontakt 4.011.038 bzw.
4.387.405. Die Bilanz wurde für jedes der 16.200 Lernfenster geprüft.

## Was verändern die neu entstandenen Ausgänge?

Auf getrennten Kopien sperrten wir künftige Sendungen aller 302 bzw.
310 Ausgänge neuer Zellen. Die Messung erfasst alle 96 ursprünglichen
Nicht-Eingabezellen in 36 Proben pro Serie. Eine binäre Änderung
bedeutet, dass die Zelle nur in einer der beiden Bedingungen feuerte.
Eine Zeitänderung setzt Entladungen in beiden Bedingungen voraus.

| Messung im Hauptarm | Serie 1 | Serie 2 |
|---|---:|---:|
| Aktive Antworten ohne Eingriff | 2140 / 3456 | 2497 / 3456 |
| Proben mit ≥90 % dieser 96 Zellen aktiv | 8 / 36 | 12 / 36 |
| Binär geänderte Antworten bei Ausgangssperre | 12 / 3456 | 2 / 3456 |
| Sitzungen mit binärer Änderung | 1 / 18 | 2 / 18 |
| Andere erste Spikezeit bei Ausgangssperre | 59 / 2129 | 75 / 2496 |
| Sitzungen mit Zeitänderung | 12 / 18 | 12 / 18 |
| Binär geänderte Antworten bei Kontrollsperre | 6 / 3456 | 2 / 3456 |
| Andere erste Spikezeit bei Kontrollsperre | 112 / 2136 | 106 / 2497 |

Bei 0,4 allein entstanden keine Ausgänge. Die gepaarte Differenz der
binären Änderungen je Sitzung gegenüber diesem Arm lag bei **0,67
[0 bis 2,67]** und **0,11 [0 bis 0,44]**. Beide Intervalle enthalten
null. Das zweite vorab festgelegte Kriterium wurde verfehlt.

Jeder Ausgang des Hauptarms erhielt einen eigenen Kontrollkontakt eines
Gründers zum selben Ziel mit gleicher Polarität. Die folgenden Mittel
geben jeweils Kind und Kontrolle wieder.

| Eigenschaft der gepaarten Kontakte | Serie 1 | Serie 2 |
|---|---:|---:|
| Aktive Fenster der Quelle von zuletzt acht | 7,97 / 8,00 | 7,78 / 7,97 |
| Abstand in Modellkoordinaten | 0,556 / 0,543 | 0,489 / 0,487 |
| Gewicht | 0,389 / 0,457 | 0,391 / 0,454 |
| Laufzeit in µs | 1285 / 1565 | 1303 / 1531 |

Die Kontrollen unterscheiden sich weiterhin bei Gewicht, Verzögerung
und möglicher Rekurrenz. Die Zeitverteilung zeigt eine messbare
Wirkung der Gruppenunterbrechung. Eine besondere funktionale Rolle
der neuen Zellen lässt sich daraus nicht ableiten.

Bei Sperre der überlebenden **Eingänge aus der Geburt** blieben 349
von 473 bzw. 437 von 599 zuvor aktiven Kind-Reiz-Paaren aktiv. Andere
Kontakte, Vorzustand und bereits gesendete Impulse können beitragen.

## Zusätzliche Kontrollen nach Sichtung der Ergebnisse

In allen Proben mit binärer Änderung unter Ausgangssperre waren noch
Impulse der gesperrten Ausgänge unterwegs. Die Eingriffe ließen diese
vereinbarungsgemäß passieren. Auch in Proben ohne solche Zustellungen
änderten sich 36 bzw. 39 erste Spikezeiten. Die ergänzenden
[Leerversuche](FOLLOWUP.md) zeigen fortgesetzte Aktivität.

| Zusätzliche Probe im Hauptarm | Serie 1 | Serie 2 |
|---|---:|---:|
| Geänderte Antworten ohne neuen Reiz | 5 / 1728 | 1 / 1728 |
| Aktiv ohne Eingriff nach 64 ms Reizpause und im folgenden Leerfenster | 142 / 1728 | 617 / 1728 |
| Geändert in diesem Leerfenster | 5 / 1728 | 1 / 1728 |
| Geändert bei XY und YX nach 64 ms Reizpause | 9 / 3456 | 1 / 3456 |

Auch 64 ms ohne Eingabe reichen hier nicht für einen verlässlich ruhigen
Ausgangszustand. Die Messung belegt keinen selektiven Reiztransfer.
Als Folgetest bieten sich vorab getrennte Ruhe- und Reizproben mit
derselben Ausgangssperre an. Die Zielgröße wäre die Änderung des
XY/YX-Unterschieds der Erstlatenzen relativ zu einer nach Aktivität,
Laufzeit und Gewicht enger gepaarten Kontrollsperre. Den Anteil nicht
paarbarer Kontakte und alle stillen Proben gesondert ausweisen.

## Reproduktion

Ab `NERVA_Modell/research` mit benachbartem `NERVA`, Linux, lokalem
Cargo-Cache, Python und NumPy. Der optionale Ausgabeordner muss neu sein.

```bash
PYTHON=python3 WORKERS=4 bash child_integration/verify.sh /tmp/nerva-child-neu
```

Der [Ablauf](study.py) nutzt die lokale CPU. Die Vollprüfung wiederholt
324 Sitzungen, die fünf Wachstumstests, neun weitere Regressionstests,
den Graphentest und einen Postcard-Wiederanlauf mit laufenden Impulsen.
Alle Sitzungshashes und deterministischen Tabellen stimmten beim
erneuten Durchlauf überein. Nach Hinzunahme der Leerversuche blieben
auch alle 324 primären Ausgabehashes gleich. Die 324 Prozesse inklusive
Zusatzproben benötigten zusammen rund 47 CPU-Sekunden. Die größte
gemessene Einzelprozessspitze lag bei 95.300 KiB. Laufzeiten,
Speicherbedarf und Buildmetadaten sind vom Gleichheitsvergleich
ausgenommen.

Die spätere Erweiterung des Entwicklungsplans um `entry_weight`
ergänzte zunächst das Ausgabefeld `Full`. Ein Vergleich aller 324
nativen Ergebnisse bestätigte, dass sich nur dieses Feld geändert hatte.
Dieser Versuch setzt den Wert explizit auf `Full` und protokolliert die
ursprünglichen drei Planfelder. Damit bleiben auch die früheren
Ergebnisprüfsummen erhalten. Das [Manifest der Wiederholung](results/replay_manifest.json.gz)
verzeichnet den Quellstand nach dieser Anpassung.

Die [Ergebnisdateien](results/) verwenden UTF-8 und gzip. Serien und
Arme folgen [PLAN.md](PLAN.md). Alle Sitzungsnamen haben das Format
`Serie-Netzseed-Quellseed-Arm`. Die Basiscommits stehen zusammen mit
den zusätzlichen Quellhashes, der Binärsumme, Aufträgen und technischen
Grenzen im Manifest. Die Rohdateien liegen lokal unter
`Messungen/Beobachtung/20261212/DebianEntwicklung/Selectivity-Child`
in `study`, `followup` und `replay/raw`.

* `runs` enthält Sitzungswerte, `summary` die Summen je Serie und Arm,
  `effects` die gepaarten Intervalle je Sitzung. `*_xor` zählt binäre
  Änderungen, `*_timing` geänderte Erstzeiten bei beidseitiger Aktivität
  und `*_child` aktive Antworten der Kinder. `in_flight` summiert
  noch zugestellte Impulse über alle Eingriffsgruppen einschließlich
  der getrennt geprüften Teilmengen. `outputs_flying` zählt diese
  ausschließlich unter der gesamten Ausgangssperre.
* `windows` enthält die fortgesetzte Abrechnung, `resources` den
  technischen Verbrauch in µs und KiB. `shortage` umfasst auch
  vollständig abgelehnte Entwicklungsanfragen.
* `children` enthält auch stumme und abgebaute Kinder. `initial` ist
  die Liste der Geburtskontakte mit ID, Quelle, Abstand, Aktivität,
  Gewicht und Laufzeit in µs. `positive` kennzeichnet positive
  Zustellung vor oder bei erstem Spike, bei Stille im gesamten Lauf.
  `recent_sources` zählt dabei nur das 4-ms-Fenster bis zum ersten
  Spike. `first_span_us` und `first_min_amplitude` beziehen sich auf
  drei verschiedene positive Quellen in diesem Fenster. Fehlende
  Werte bleiben leer. `sufficient` prüft die engere Dreierbedingung.
* `pairs` dokumentiert beide Quellen pro Ziel. `probes` enthält die
  getrennten Eingriffe mit Kontakt-IDs und allen Entladungen als
  Paare aus Zell-ID und Zeit in µs ab Probenbeginn. `followup`
  enthält die zusätzlichen intakten und unterbrochenen Antworten.
