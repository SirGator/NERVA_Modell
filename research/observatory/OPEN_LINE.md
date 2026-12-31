# Was geschieht, wenn NERVA den Debian-Desktop frei benutzt?

[Fortsetzung mit Wachstumsverlauf, Läsionen und Informationsmessung](LINE_RESEARCH.md)

Erste Beobachtungsreihe `free01` vom 30. Dezember 2026.
[Messwerte](open-results.json.gz) · [Prüfer](open_evidence.py) ·
[Vorhersagen](OPEN_GROWTH_PLAN.md) ·
[Beweise und Grenzen in NERVA_Math](https://github.com/SirGator/NERVA_Math/blob/13f2144/research/validation/SensoryGrowth.md)

**Der erste beobachtete Kontaktabbau fiel in eine kurze dunkle
Bildfolge beim Wechsel zur Debian-Anmeldung.** Bei gleicher neuronaler
Vorgeschichte genügten sechs dieser Bilder für den Abbau. Bei fünf
blieben die betroffenen Kontakte erhalten. **Das Bild unmittelbar
davor änderte diesen Befund.** Mit einem helleren Bild davor trat selbst
bei sieben dunklen Bildern kein Abbau auf.
[Die Gegenproben](#gegenproben-zur-dauer-der-dunkelheit) grenzen ein,
wo die erste Erklärung versagt. In frisch gestarteten Netzen
hatte Dunkelheit vor dem ersten visuellen Reiz einen anderen Effekt.
Anschließend bildeten viele Zellen einen zusätzlichen Eingang.

Die Befunde betreffen Veränderungen von Aktivität und Verschaltung.
Eine neue zielgerichtete Fähigkeit, Gedächtnisverlust oder Verständnis
lassen sich daraus bisher nicht ableiten.

**Ausgewerteter Stand** vom Ende des fünften Abschnitts

* 2.853 Fenster ergeben 142,65 Sekunden Modellzeit. Für 2.852
  Entscheidungen ist die Zuordnung zur Kamera vollständig. Für die
  letzte vor der Unterbrechung fehlen einzelne Zeitangaben.
* 2.746 Fenster mit Aktionen, 100 mit extern gesperrter Motorik und
  sieben mit ausbleibender Ausgabe ohne geplante Sperre.
* 2.783 → 3.807 → 3.803 Kontakte. Die erste Wachstumswelle und der
  erste Abbau verlangen unterschiedliche Erklärungen.
* [Fünfte Eingänge nach Dunkelzeit](#bilanz-und-vorhersage-für-unbekannte-bilder) ·
  [Kontrollversuche zu den Mechanismen](#was-bewirken-die-mechanismen-im-selben-zustand) ·
  [Weiterbetrieb und Grenzen](#sicherung-unterbrechung-und-weiterbetrieb)

## Modell und Umgebung

Das reguläre [Modell](../../Modell/src/model.rs) läuft im Beobachter
auf dem Host. QEMU/KVM führt das vollständige Debian 13.8 Live mit Xfce,
vier virtuellen CPUs und 4 GiB RAM aus. Es gibt keine Netzwerkkarte und
keine Hostfreigabe. Die Kopplung erfolgt über lokale Monitorsockets.
Ins Netz gelangen das Gastbild, die tatsächlich gesendeten Motorkanäle
und Rückmeldung über Zeigergrenzen. Programmwechsel kommen von der
Versuchsleitung und sind separat markiert. Es gab weder Auftrag noch
Zielsignal, erzwungene richtige Aktion oder Belohnung.

Der Start 33024 verwendet die reguläre kortikale Konfiguration mit
16 × 16 Poisson-Eingängen, 256 Kernzellen, 105 Motor- und 105
Rückmeldezellen. Der Kern hat vier gleich große Hemisphären mit je
vier Zellgruppen und anfangs eine Brücke unter vier Ausgängen pro
Zelle. Paar-STDP, Homöostase, Aufbau und Abbau bleiben aktiv. Die
motorische Richtungs- und Tastenregulation sowie visuelle Exposition
sind eingeschaltet. Die Änderungsversuche laufen ausschließlich auf
Kopien. Dieser Aufbau enthält keine zusätzlichen, eigens für den
Versuch konstruierten Hirnregionen. Eine eigenständige Entwicklung
der Neuromodulation wurde auf dieser Linie nicht gemessen.

## Zeit und beobachtetes Verhalten

| Modellzeit in s | Umgebung und Beobachtung | Fenster |
|---|---|---:|
| 0–10 | Freier Desktop. Im Bild erschienen Dialoge und ein Ordner. | 200 |
| 10–40 | Thunar, Mousepad, Thunar, freie Fortsetzung. Texteingabe sichtbar. | 600 |
| 40–55 | Erste Folge mit 50 Fenstern externer Motorsperre. | 300 |
| 55–127,65 | Kurz dunkler Bildschirm, dann Anmeldeoberfläche. Eingaben angehalten und Modellstand rekonstruiert. | 1.453 |
| 127,65–142,65 | Rückkehr auf den gesicherten Desktop mit demselben Netz. Zweite Motorsperre, danach erneut Texteingaben in Mousepad. | 300 |

Die Anwendungsnamen bezeichnen die angesetzten Wechsel. Ein
Startversuch garantiert weder den Fokus noch den Fortbestand eines
Fensters. Das Modell hat die Anwendungen nicht selbst ausgewählt.
Die ersten drei Abschnitte enthalten zusammen 55 s Modellzeit, 183,81 s
Kameraabdeckung mit 1.841 Bildern und 770,72 s Zeit auf dem Host
einschließlich Sicherungen. Zwischen den Aufzeichnungen gibt es
weitere Pausen. Während eines Speicherhalts vergeht keine neuronale Zeit.

Ein Entscheidungsfenster umfasst 50 ms Modellzeit. `timeline.jsonl`
verknüpft Bildprüfsumme, Anfang und Ende des neuralen Fensters, Zeiten
der Abfrage und Entscheidung, Geräteereignisse, umgebende Videobilder
und Strukturänderungen. `windows/` enthält die zugehörigen Ereignisse
und Zustände. In den ersten 1.100 Fenstern fehlt kein Spike.
Die Steuerung sandte in 1.050 Fenstern Aktionen. Zu den 5.236
Geräteprotokolleinträgen gehören auch Freigaben. 122 weitere Einträge
gehören zur Versuchsleitung.

### Vor und nach einer Aktion

In 1.030 vollständigen, überlappenden Dreierfolgen mit gesendeter
mittlerer Aktion blieben die mittleren Kernraten fast gleich.

| Messung | Davor | Entscheidung | Danach |
|---|---:|---:|---:|
| Kern in Hz pro Zelle | 79,47 | 79,46 | 79,42 |
| Motorik in Hz pro Zelle | 38,95 | 38,95 | 38,93 |
| Erste Kernentladung ab Fensterbeginn in µs | 74,78 | 72,82 | 72,45 |
| Erste Motorentladung in µs | 273,63 | 270,48 | 271,23 |

Die erste Entladung eines später gesendeten Kanals lag im Mittel bei
1,42 ms. Die Geräteübergabe folgte erst nach der Entscheidung.
In 1.020 Fällen änderte sich das nächste Bild. Uhr, Zeiger und Programme
können dazu beitragen. Alle 1.030 mittleren Kombinationen unterschieden
sich von der vorherigen. Trotzdem traten Kombinationen später erneut auf.
Unter den 200 ersten Aktionen gab es 131 verschiedene, die häufigste
viermal. Es fehlt eine unabhängige Kontrolle ohne Handlung bei demselben
Gastzustand, um Bildschirmänderungen einzelnen Aktionen zuzuschreiben.

Während der ersten verordneten Pause gab es 50 Vorschläge und keine
Übermittlung. Das Netz feuerte im Mittel 2.179,76-mal pro Fenster,
zuvor 2.186,56-mal. Die absolute Gewichtsbewegung betrug 95,13 gegenüber
95,75 zuvor. Das sind Beobachtungen bei blockierter Ausgabe. Ein
Schlafzustand oder Konsolidierung ist damit nicht belegt.

### Regionen, Gewebe und Hemisphären

Bis 55 s lagen die Raten der vier Kernteile bei 82,23 / 81,12 / 77,85 /
78,76 Hz. Die räumliche Messung nach acht Oktanten ist eine andere
Einteilung. Sie erfasste 3.520.249 Ankünfte innerhalb eines Oktanten
und 5.921.233 zwischen Oktanten. Weitere 2.461.268 kamen aus der
Sensorik, 459.401 liefen zur Motorik. Die Rückwege umfassten 677.250
motorische und 9.429 Aktionskopie-Ankünfte. Die vollständigen
Oktantenmatrizen stehen im Messarchiv. Die Zuordnung von Hemisphären
und Gewebe ergibt sich aus der Startverdrahtung.

Von 1.024 neuen Kontakten blieben 68 in derselben Zellgruppe und
274 in derselben Hemisphäre. 750 überquerten eine Hemisphärengrenze.
Bei freier, gleichverteilter Wahl unter allen anderen Zellen lägen
192 von 255 möglichen Partnern außerhalb. Die hohe Zahl allein belegt
keine bevorzugte Fernverbindung. Es wurden 11.844.158 Verstärkungen
und 10.468.336 Abschwächungen protokolliert. Diese Ereignisse können
dieselbe Synapse vielfach betreffen.

Für jede Kernzelle wurde die mittlere Rate beider Thunar-Phasen
abzüglich der Mousepad-Rate bestimmt. Die Korrelation dieser 256
Differenzen zwischen den drei Folgen betrug −0,501, +0,371 und
−0,286 für die Paare 1/2, 1/3 und 2/3. Ein stabiler anwendungsbezogener
Unterschied ist hier nicht erkennbar. Dauer, Helligkeit, Fensterfokus,
Reihenfolge und Netzalter waren nicht unabhängig kontrolliert.

## Was bewirken die Mechanismen im selben Zustand?

[Zehn Kopien und Kontrollbedingungen](open_forks.py) erhielten ab 10 s
die gleichen 600 Bilder und die gleichen tatsächlich ausgeführten
Rückmeldungen. Die unveränderte Kopie reproduzierte den gespeicherten
Endzustand exakt. Jeder zehnte Schritt lieferte zusätzlich eine neue
Verzweigung unmittelbar aus der unveränderten Linie. Die Zellen
erhielten dieselben visuellen Eingangsereignisse. Gezählt wird eine
abweichende ausgegebene Kanalkombination gegenüber der jeweils
passenden Kontrolle.

| Eingriff und Kontrolle | Sofort in 60 Einzelproben | Fortgesetzt in 600 Schritten |
|---|---:|---:|
| Paarlernen aus gegenüber unverändert | 2 | 588 |
| Paarlernen allein gegenüber eingefroren | 2 | 579 |
| Brückengewichte getauscht gegenüber eingefroren | 40 | 577 |
| Aktionskopie blockiert gegenüber eingefroren | 43 | 579 |
| Kontakte zwischen Hemisphären blockiert gegenüber eingefroren | 57 | 596 |
| Kontakte innerhalb von Hemisphären blockiert gegenüber eingefroren | 59 | 592 |

Ohne Paarlernen änderte sich schon in 11 Einzelproben der Vektor der
Motorentladungen. Die Auswahl änderte sich nur zweimal. Die späteren
588 Abweichungen sind zeitlich voneinander abhängig. Sie messen das
Auseinanderlaufen bei festgehaltenen Eingaben. Sie erlauben keine
Aussage darüber, wie sich die veränderten Modelle ihren **eigenen**
Desktop gestaltet hätten.

Zu Beginn waren 729 Kontakte je Gruppe nach Zielzelle und Vorzeichen
des Senders gepaart, darunter je 83 hemmende. Gesamtstärken und
mittlere Verzögerungen waren verschieden. Beim Blockieren entfielen
auch noch unterwegs befindliche Ereignisse. Beim Gewichtstausch
behielten diese ihre Stärke. Von 497 getauschten Brückenpaaren hatten
434 verschiedene Gewichte. Der Einfluss beider Verbindungsgruppen
auf die Ausgabe ist klar. Ein Vorteil einer Gruppe oder eine
notwendige Funktion einer bestimmten Region ist nicht nachgewiesen.

## Zwei verschiedene Folgen dunkler Bilder

### 1. Bereits aktives Netz

In der freien Phase nach dem dritten Checkpoint folgten bei
55,80–56,15 s sieben nahezu schwarze Bilder. Die visuelle Schicht
und Motorik feuerten kein einziges Mal, der Kern einmal. Es gab drei
verschiedene Bildprüfsummen. Mit dem folgenden Bild kehrten die
Ausgaben zurück. Die Anmeldung war sichtbar. Welche der vorherigen
Eingaben oder Gastprozesse den Wechsel ausgelöst hat, ist offen.

Bei 56,10 s verschwanden erstmals vier Kontakte (IDs 1044–1047,
Ausgänge von Kernzelle 261). Die Zahl sank von 3.807 auf 3.803 und
blieb bis 142,65 s dort. Diese Kontakte gehörten zur anfänglichen
Verdrahtung. Die folgenden Kontrollen isolieren den Einfluss der Bilder.

* Aus dem Checkpoint bei 55 s die ersten 40 Beobachtungen
  [erneut einspielen](open_pause.py). Die intakte Wiedergabe stimmt
  mit den neuronalen Messungen und Motorentscheidungen überein.
* Von den sieben dunklen Bildern die ersten 0 bis 6 beibehalten.
  Den verbleibenden Rest jeweils durch ein helleres Bild von Index
  13, 14 oder 23 ersetzen. Vorherige Handlungsrückmeldungen bleiben
  in allen 21 Varianten gleich. Keine Variante berührt die VM.
* Bei 0–5 verbliebenen Bildern kam es in 0 von 18 Varianten zum Abbau.
  Bei 6 in 3 von 3 Varianten und im Original mit 7 verschwanden genau
  dieselben vier Kontakte an demselben Termin. Die Zahl der Fenster
  ohne Ausgabe entsprach immer der Zahl verbliebener dunkler Bilder.

Der Eingriff grenzt für **diese** Sequenz den Umschlag auf das sechste
Bild ein. Er variiert gleichzeitig Bildinhalt, Belichtung und neuronale
Eingaben. In der [Konfiguration](../../Modell/src/model/config.rs)
steht eine Mindestzeit von 300 ms unter der Nutzenschwelle. Für einen
Kontakt ohne neue Evidenz und mit exponentiell abnehmendem Nutzen
$U(t)=U_0 e^{-(t-t_0)/\tau}$ liegt der erste mögliche Abbau frühestens
bei

$$t_0 + \max(0,\tau \log(U_0/0{,}01)) + 300\,\mathrm{ms}$$

für $U_0>0$, wenn bei $t_0$ die Unterschreitungszeit neu beginnt
oder der Wert noch über der Schwelle liegt. Maßgeblich ist der erste
zulässige Entwicklungstermin gemäß dem
[Pruning-Controller](https://github.com/SirGator/NERVA/blob/4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51/src/development/pruning.rs).
Ein vorbestehender Zeitgeber, ein neuer Nutzennachweis oder andere
Aktivität verschieben die Grenze. Die Übereinstimmung von sechs
Fenstern mit 300 ms ist daher eine **Hypothese zum Mechanismus**.
Zu prüfen sind die vier Nutzenverläufe, eine Kontrollkopie mit
identischer Umschaltung und eine Kopie mit ausgesetztem Abbau.
Eine pauschale Änderung der Wartezeit wäre verfrüht.

### 2. Neu initialisierte Netze

Im ursprünglichen Startlauf bildete jede Kernzelle bei 100, 200,
300 und 400 ms je einen Eingang. Die
[erste Vorhersage](OPEN_GROWTH_PLAN.md) war zu streng. Unter 48
wachstumsfähigen Bildläufen lagen vier nach 400 ms noch genau einen
Kontakt zurück. Bis 2 s hatten alle 48 je 1.024 Zugänge und keinen
Abbau. Für die Dunkelkontrolle ohne Rückmeldung und bei fester
Topologie blieb die Zahl neuer Kontakte null.

| Je acht frische Starts 33025–33032 | 1.024 Zugänge bei 400 ms | Mittlere Zahl neuer Brücken | Abweichende Ausgaben von 40 im Mittel |
|---|---:|---:|---:|
| Vier Zellgruppen, Paarlernen | 7 | 785,13 | 0 |
| Ohne Aktionskopie und Grenzrückmeldung | 6 | 780,13 | 38,75 |
| Neuromodulation und Dreifaktorregel | 7 | 780,38 | 38,38 |
| Gemischtes Gewebe | 8 | 778,25 | 38,50 |
| Vier Schichten pro Hemisphäre | 8 | 780,63 | 39,25 |
| Keine anfänglichen Brücken | 8 | 785,50 | 38,38 |
| Feste Topologie | 0 | 0 | 36,25 |
| Schwarz ohne Rückmeldung | 0 | 0 | 40 |

Alle Netze starteten bei 2.783 Kontakten. Verglichen wurde je Start
mit der ersten Zeile auf denselben 40 Thunar-Bildern, ausgenommen
die synthetische Dunkelkontrolle. Neuromodulation und Lernregel
änderten sich gemeinsam. Ein isolierter Effekt der Dreifaktorregel
ist daraus nicht bestimmbar. Auch ein Netz ohne anfängliche Brücken
kann bei erlaubtem Wachstum später viele Brücken bilden.

### Bilanz und Vorhersage für unbekannte Bilder

Im idealisierten reellen Modell gilt für den Restbedarf $D_n$,
die Zugänge $B_n$ und die kumulierte wirksame Korrektur $C_n$ je
Zelle die in [Lean geprüfte Bilanz](https://github.com/SirGator/NERVA_Math/blob/13f2144/research/validation/CheckSensoryGrowth.lean)

$$D_n + B_n/2 = 5/2 + C_n.$$

Ein fünfter Zugang erfordert positive Nettokorrektur und einen
geeigneten Partner. Unmittelbar danach gilt $D_n=C_n>0$. Für den
Start wurden 25.600 Ziel-Termin-Paare anhand gespeicherter Werte
überprüft. Der Beweis über reelle Zahlen erfasst weder alle
Rundungseffekte in Rust noch eine tatsächliche Partnerwahl.

Der [angekündigte Folgeversuch](https://github.com/SirGator/NERVA_Modell/blob/7dd7c3a/research/observatory/OPEN_GROWTH_PLAN.md)
nutzte acht weitere Startwerte 33033–33040 und dieselben 40 neuen
Mousepad-Bilder je Netz, ohne Aktionsrückmeldung.

| Vorangestellte Dunkelzeit | Zellen mit fünftem Zugang / 2.048 | Spannweite je Netz |
|---|---:|---:|
| 0 s | 0 | 0 |
| 1 s | 1 | 0–1 |
| 2 s | 677 | 77–95 |

Vor dem ersten Bild gab es keine Zugänge. Alle acht Paare zeigten
nach zwei Sekunden mehr fünfte Zugänge als bei sofortigem Bildbeginn.
Nur bei 33039 lag die mittlere Bedingung strikt dazwischen. Der
kleinste Restbedarf nach dem fünften Zugang war rund 0,000009954.
Die unabhängigen Einheiten sind acht Starts. Die 2.048 Zellen sind
innerhalb von Netzen gekoppelt. Alter und Zufallsziehungen vor dem
ersten Bild bleiben mögliche Mitursachen.

## Was die biologische Forschung zu prüfen nahelegt

Die erste Frage betrifft die Stabilität einzelner Zellen trotz
wechselnder Gesamtaktivität. Bei Ratten beobachteten
[Hengen et al.](https://pubmed.ncbi.nlm.nih.gov/24139038/) nach
einseitiger visueller Deprivation zunächst einen Rückgang und dann
eine Erholung der Feuerraten im visuellen Kortex.
[Spätere Einzelzellmessungen](https://pubmed.ncbi.nlm.nih.gov/26997481/)
unterschieden dabei Wach- und Schlafphasen. Für NERVA lässt sich
deshalb die Rückkehr zur **eigenen** vorherigen Rate jeder Zelle mit
der mittleren Rate der Population vergleichen. Unterschiedliche
Zeitskalen und die bloße Motorsperre erlauben keine direkte Übertragung.

An den Fotorezeptoren von Fruchtfliegen beschrieben
[Sugie et al.](https://pubmed.ncbi.nlm.nih.gov/25892303/) einen
reversiblen Umbau ausgewählter Komponenten aktiver Zonen bei längerem
Lichteinfluss. Die Richtung der Reizänderung und das biologische Maß
unterscheiden sich von diesem Lauf. Als getrennte Messgrößen bieten
sich bei NERVA die Rückkehr der Feuerraten, derselben Kontaktpaare
und derselben Ausgabemuster an. Keine dieser Messungen ersetzt die
jeweils anderen. Es wurde keine biologische Zellfunktion ergänzt.

## Sicherung, Unterbrechung und Weiterbetrieb

Das Bild ab Fenster 23 des vierten Abschnitts zeigte die Debian-Anmeldung.
Dieser Teil ist keine normale Anwendungserkundung. Die automatische
Eingabe wurde während einer Geräteaktion angehalten. Das unveränderte
Teiljournal enthält 1.452 vollständige Fenster. Eine
[Rekonstruktion](reconstruct.py) aus dem letzten Modellstand, dem
[letzten verlustfreien Kamerabild und allen 7.215 Geräteereignissen](open_interruption.py)
ergab einschließlich der angebrochenen Entscheidung 1.453 Fenster.
Eine weitere Wiedergabe mit Zwischenhalt bei Fenster 21 erreichte
denselben nativen Modellhash. Für die letzte Entscheidung fehlen die
genauen Abfrage- und Entscheidungszeiten sowie das Videobild nach der
Tastenfreigabe. Sie sind als unbekannt ausgewiesen. Während des Halts
wurden 810 Videobilder wiederholt.

Bei 127,65 s wurde das Netz mit Lernspuren und ausstehender
Aktionskopie auf den sauberen Gastzustand `desktop` übertragen.
Der vorherige Desktopzustand wurde dabei verworfen. Ein exakter
Bildmarker aus dem aufgezeichneten Anmeldebild löst bei erneutem
Treffer einen protokollierten Gastwechsel aus. Der Marker liefert
kein Signal an das Netz. Andere Gestaltung oder Verdeckung kann die
Erkennung verhindern. Die fünf Modellendstände bis 142,65 s stimmen
mit den getrennten Wiedergaben überein. Für vier gibt es gepaarte
Gast-Snapshots, für die Unterbrechung nur den rekonstruierten
Modellstand.

Im lokalen Labor liegt die fortgesetzte Serie unter
`.nerva-runs/free01/guarded` relativ zum gemeinsamen Projektordner.
Der Benutzerdienst `nerva-free01-guarded.service` wiederholt sechs
Phasen mit je 2.000 Fenstern. Freie Interaktion, Thunar, Motorsperre,
Mousepad, Thunar und erneute freie Interaktion ergeben zehn Minuten
Modellzeit je vollständigem Folgeabschnitt. Der Dienst überprüft
Anschluss, Zeit und Rückmeldungen, schreibt Kamera- und Aktionsbezüge
sowie die neuronale Auswertung und setzt am gepaarten Stand fort.
`status.json` nennt den letzten gesicherten Stand. In der laufenden
`journal.jsonl` steht der neueste Schritt.

Das Zielalter von 432.000 Fenstern entspricht sechs Modellstunden.
Eine Speicherprüfung je Abschnitt berücksichtigt Gastplatte und
aktuelle Serie mit 64 GiB Planbudget, 12 GiB Reserve für den
nächsten Abschnitt und mindestens 128 GiB freiem Speicher vor dem
Start. Das ist keine harte Platzbegrenzung. Der Dienst ist auf
36 reale Stunden begrenzt und von der lokalen Sitzung abhängig.
Ein erzwungener Abbruch kann den letzten Abschnitt unvollständig
lassen. Ein geordneter Stopp erfolgt am nächsten gesicherten Übergang
durch Anlegen von `.nerva-runs/free01/guarded/STOP`. Der Dienst
erreicht die geplante Laufzeit nur, wenn die Ressourcen ausreichen.

## Nachvollziehen

Aus `NERVA_Modell/research` prüft der erste Befehl die veröffentlichte
Zusammenfassung. Die weiteren Befehle erfordern die lokalen Gastdaten,
den aufgenommenen Beobachter und für die Eingriffe den separaten
[Diagnosebeobachter](../examples/observe/open_forks.rs).

```bash
python3 -B -m observatory.open_evidence
OUT="$PWD/../../.nerva-runs/free01"
export NERVA_OBSERVER_BINARY="$OUT/bin/observe"
python3 -B -m observatory.open_growth "$OUT/round1" "$OUT/replica-growth.json"
python3 -B -m observatory.open_growth "$OUT/round1" "$OUT/replica-onset.json" --onset
python3 -B -m observatory.open_pause "$OUT/long/segment-0002" "$OUT/replica-pause.json"
python3 -B -m observatory.open_pause "$OUT/long/segment-0002" "$OUT/replica-prelude.json" --prelude
python3 -B -m observatory.open_followup "$OUT/long" "$OUT/replica-early"
python3 -B -m observatory.open_followup "$OUT/guarded" "$OUT/replica-later"
python3 -B -m observatory.open_forks "$OUT/round1" --binary target/open-forks/release/examples/observe
python3 -B -m observatory.open_evidence --root "$OUT" --archive "$OUT/replica.json.gz"
```

Modellstand `131c0b3` mit [festem Framework](../sensory_model/build.py)
`4f2a8de084ebab9c90eb8ce10b8d6f9ae9946d51`. Die Aufzeichnung verwendet
den archivierten Beobachter mit SHA-256
`11d36d61d8c9269c692dd25b6f84588ff4a1461f993ca8066fb6ad1bdcbd2571`.
Das Archiv enthält Kennzahlen, Zellraten und Prüfsummen. Rohbilder,
Eingabetexte, Gerätedateien, Checkpoints und Gastplatten verbleiben
lokal. Ohne diese Daten ist nur die Konsistenz der veröffentlichten
Messwerte prüfbar.

## Vorhersage für weitere Checkpoints

Prüfe getrennte Kopien mit den ersten 40 Bildern der Thunar- und
Mousepad-Phase des jeweiligen Abschnitts. Übernimm im ersten Fenster
die ausstehende Rückmeldung des gesicherten Zustands und lasse danach
die Rückmeldung in allen Kopien aus. Zeige ab Index 16 für null,
fünf oder sechs Fenster Schwarz, danach wieder die jeweils zugehörigen
Originalbilder. Der Eingriff prüft den Bilderreiz bei gleicher
Vorgeschichte und dauert zwei Sekunden pro Kopie.

Die strenge Vorhersage wäre, dass in beiden Bildfolgen nur sechs
schwarze Fenster zusätzlichen Abbau auslösen. Vergleiche die
tatsächlich entfernten Kontakt-IDs mit der jeweiligen Nullkontrolle.
Eine einzige Ausnahme widerlegt die allgemeine Sechs-Fenster-Regel.
Zähle zusätzlich fehlende Ausgaben und die Zeit bis zur ersten
Ausgabe nach Wiederkehr des Bildes. Mehrere Abschnitte einer
Entwicklungslinie sind zeitlich abhängig.

## Gegenproben zur Dauer der Dunkelheit

**Die [vorab formulierte Vorhersage](https://github.com/SirGator/NERVA_Modell/blob/618169d/research/observatory/OPEN_LINE.md#vorhersage-für-weitere-checkpoints)
scheiterte in allen vier Vergleichen.** Der [Kopienversuch](open_followup.py)
an den Modellständen 55 s und 142,65 s entfernte weder bei Thunar-
noch bei Mousepad-Bildern Kontakte. Bereits im ersten schwarzen
Fenster gab es keine visuellen Spikes. Die Motorik feuerte darin
trotzdem noch 4 bis 11 Mal. Bei fünf schwarzen Fenstern blieben
vier ohne Ausgabe, bei sechs waren es fünf. Im ersten Fenster nach
der Rückkehr kam immer eine Ausgabe. Die unterschiedlichen Startbilder,
Rückmeldungen und Modellstände erlauben mehrere Erklärungen.

Deshalb folgte ein engerer Vergleich am **ursprünglichen** Zustand
bei 55 s. Das Bild bei Index 15 enthielt bereits deutlich weniger
Licht. Die Zahl der visuellen Spikes war von 432 auf 46 gefallen.
Jeweils nur dieses eine Bild wurde durch Bild 13, 14 oder 23 ersetzt.
Ab Index 16 wurden wieder dieselben fünf, sechs oder sieben dunklen
Bilder gezeigt. Bei verkürzter Folge füllte Bild 14 die verbleibenden
Plätze. Die Gerätekopien blieben gleich. Für jede Dauer wurde auch
der ursprüngliche Verlauf mit dem schwachen Bild 15 erneut bestätigt.

| Anzahl dunkler Bilder | Abbau mit ursprünglichem Bild 15 | Abbau bei drei helleren Ersatzbildern |
|---|---:|---:|
| 5 | 0 | 0 von 3 |
| 6 | 4 Kontakte | 0 von 3 |
| 7 | 4 Kontakte | 0 von 3 |

Mit dem ausgetauschten Bild feuerte die Motorik im ersten dunklen
Fenster 8, 8 bzw. 11 Mal gegenüber 0 im Original. **Die unmittelbar
vorausgehende visuelle Eingabe beeinflusste somit den späteren
Kontaktabbau in diesem Zustand.** Die Helligkeit allein ist als
Ursache offen, da sich auch der Bildinhalt änderte. Ebenso wenig
ist gezeigt, dass die Motorentladungen den Abbau verhindern.

Als Nächstes sind bei gleichem Bildinhalt Lichtstärke sowie der
Abstand zum nächsten 100-ms-Entwicklungstermin einzeln zu ändern.
Relevant ist die Zeit seit der letzten hinreichenden Evidenz für
jede Synapse. Motorische Stille ist dafür zunächst nur ein möglicher
Indikator.

Der lokale Dienst `nerva-free01-probes.service` führt nach jedem neu
gesicherten Folgeabschnitt die sechs standardisierten Kopienversuche
aus. Er liest ausschließlich vollständig ausgewertete Stände.
Die Messreihen unter `.nerva-runs/free01/probes` enthalten je Fenster
die erfassten Entladungen, neu gebildete und entfernte Kontakte sowie
die Rückkehr der Ausgabe. Er endet mit dem Beobachtungsdienst oder
nach spätestens 36 Stunden. Die längeren Folgen prüfen, ob der
ursprüngliche Abbau in späteren Zuständen wieder auftritt.
