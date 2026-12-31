# Was bleibt, wenn Verbindungen verschwinden und zurückkehren?

**Debian-Linie `free01` · 31. Dezember 2026**

[Ursachen des Aktivitätsrückgangs](ATTENUATION.md) ·
[Vierter gesicherter Stand](#vierter-gesicherter-stand-bei-194265-s) ·
[Erste Beobachtung](OPEN_LINE.md) · [Vorab festgelegter Vergleich](LINE_INFORMATION_PLAN.md) ·
[Messwerte](line-results.json.gz) · [Prüfung der Tabellen](line_evidence.py) ·
[Formale Aussagen in NERVA_Math](https://github.com/SirGator/NERVA_Math/blob/ad470a8/research/validation/SensoryInformation.md)

**Nach gut acht Minuten Modellzeit wächst das Netz wieder.** Später
tauchen dieselben gerichteten Zellpaare mehrfach unter neuen
Synapsen-IDs auf. Damit wird eine zuvor verdeckte Dynamik sichtbar.
In 500 Sekunden können 2.219 Kontakte entstehen und 2.207 verschwinden,
während der Bestand nur um zwölf wächst.

**Mehr Aktivität allein erklärt die Reizverarbeitung schlecht.** Auf
Kopien des späten Netzes lösten ältere Eingangsgewichte über sechsmal
so viele Kernimpulse aus. Die vor dem Eingriff festgelegte Ausleseregel
erkannte die hellere Bildhälfte in 24 statt 25 von 48 Fällen. Der
Eingriff änderte alle 48 Handlungsvorschläge. Für diese drei Messungen
ergeben sich also sehr verschiedene Antworten auf dieselbe Änderung.

## Eine Entwicklungslinie und ihre Messgrenzen

Das [reguläre Modell](../../Modell/src/model.rs) läuft auf dem Host.
Die Umwelt ist ein isoliertes vollständiges Debian 13.8 Live mit Xfce
in QEMU/KVM. Die Konfiguration aus [der ersten Beobachtung](OPEN_LINE.md)
bleibt erhalten. Die 256 Kernzellen sind auf vier Hemisphären mit je
vier Zellgruppen verteilt. Das Netz lernt mit Paar-STDP, Homöostase
und Strukturänderungen. Alle diagnostischen Eingriffe erfolgen auf
Kopien. Kein Ergebnis eines Tests wird an den Gast zurückgegeben.

Nach dem früheren Wechsel zur Anmeldemaske wurde bei 127,65 s
Modellzeit die Desktopumgebung gewechselt und derselbe neuronale
Zustand fortgesetzt. Die folgenden Nummern beziehen sich auf die
Abschnitte unter `guarded/`. Die ersten drei umfassen zusammen 24.300
Fenster à 50 ms, also 1.215 s zusätzliche Modellzeit. Es gab in diesen
Abschnitten keine weitere protokollierte Rückkehr zum gesicherten Desktop.

| Abschnitt | Ende in Modellsekunden | Kamera in s | Host inkl. Sicherung in s | Neu | Abgebaut | Alle Kontakte am Ende | Davon im Kern |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 142,65 | 50,90 | 242,36 | 0 | 0 | 3.803 | 2.044 |
| 2 | 742,65 | 1.635,80 | 1.844,66 | 43 | 601 | 3.245 | 1.486 |
| 3 | 1.342,65 | 1.548,90 | 2.015,68 | 984 | 1.729 | 2.500 | 741 |
| 4, nur erste 10.000 Fenster | 1.842,65 | – | – | 2.219 | 2.207 | 2.512 | 753 |

Die vierte Zeile ist eine gesonderte Strukturmessung. Ihr Ausschnitt
bleibt auch nach Abschluss des Abschnitts auf die ersten 10.000
Fenster begrenzt. Die Phasen sind darin anders gewichtet. Die ersten
drei Zeilen und die Altersvergleiche verwenden vollständig gesicherte
Zustände. Bei Speicherpausen vergeht keine neuronale Zeit.

## Wann und wo setzt Wachstum wieder ein?

[Die Rekonstruktion](growth_return.py) findet den ersten neuen Kontakt
nach der Welle bei 0,1 bis 0,4 s im Fenster bis **509,70 s**.
Die hemmende Zelle 396 verbindet sich mit der erregenden Zelle 397
in derselben Hemisphäre. Abstand 0,12981 bei einem Radius von 0,25.
Der Kontakt 3807 ist am Ende von Abschnitt 3 noch vorhanden.

| Modellzeit in s | Wachstumssignal D von Zelle 397 |
|---:|---:|
| 509,60 | 0,499412 |
| 509,65 | 0,503560 |
| 509,70 | 0,003560 |
| 510,15 | 0 |

An den vorausgegangenen 3.670 geprüften Wachstumsterminen in
Abschnitt 2 lagen alle 256 Werte bei höchstens 0,5. Jetzt überschreitet
D die Schwelle, danach werden 0,5 abgebucht. Aus der Regel
`ΔD = 0,002 · (50 − r) · 0,1` folgt für die lokale Aktualisierung bei
509,630309 s ein geschätztes r von 29,26. Das ist eine Rückrechnung.
In den 100 ms bis zum Ende des Wachstumsfensters wurden bei der Quelle
zehn und beim Ziel null Impulse gezählt. Der interne Schätzer und die
kurze Zählung haben verschiedene Zeitbezüge.

Die Schwelle allein reicht als Erklärung nicht aus. Bei 397 gab es
in den Abschnitten 2 und 3 auch 13 offene Termine ohne Neubildung.
Die vollständigen Listen abgelehnter Kandidaten fehlen. Eine nächste
Prüfung kann auf einer Kopie die Kandidaten, ihren Abstand und
bereits belegte Zellpaare genau bei diesen Terminen vergleichen.

### Wiederkehr und Hemisphären

[Die Rekonstruktion der Paare](pair_turnover.py) beginnt mit der aus
dem Startwert rekonstruierten Verschaltung. Sie prüft jede Neubildung,
jeden Abbau, die Zahl der noch vorhandenen Kontakte und die Stichproben
der Struktur. Zu keinem Zeitpunkt gab es in dieser Folge zwei
gleichzeitige Kernkontakte mit demselben geordneten Zellpaar.

| Abschnitt | Neue IDs | Verschiedene Paare | Früher schon abgebaut | Median seit letztem Abbau | Neue IDs zwischen Hemisphären | Brücken am Ende |
|---|---:|---:|---:|---:|---:|---:|
| 2 | 43 | 43 | 5 | 7,9 s | 31 | 758 |
| 3 | 984 | 598 | 562 | 50,0 s | 712 | 414 |
| 4, Ausschnitt | 2.219 | 978 | 1.651 | 46,7 s | 1.693 | 453 |

Beispielsweise erscheint 341 → 397 als 2924, 3839 und 4074. Im
Ausschnitt von Abschnitt 4 entstehen 417 Paare mehrfach, eines sogar
23-mal. Nur 29 der 2.219 Neubildungen folgen einem früheren Abbau
desselben Paares binnen einer Sekunde, 124 binnen fünf Sekunden.
**Die 74,4 % Rückkehrer zählen Ereignisse.** Die Gewichte, die Wirkung
auf eine Handlung und die wiedergewonnene Fähigkeit müssten jeweils
gesondert geprüft werden. Von 975 mindestens fünf Sekunden lang
nachverfolgbaren neuen IDs aus Abschnitt 3 verschwinden 243 binnen
dieser Zeit. Von insgesamt 984 sind am Abschnittsende noch 221 vorhanden.

Die gerichteten 4×4-Tabellen verwenden die ursprüngliche Zuordnung
der Zellen zu den Hemisphären. Die acht räumlichen Gruppen in den
Strukturprotokollen (`local` und `cross`) sind dafür ungeeignet.
Bei gleichförmiger Wahl einer beliebigen anderen Kernzelle lägen
192 von 255 möglichen Zielen außerhalb der eigenen Hemisphäre, also
75,3 %. Die beobachteten Anteile von 72,4 % und 76,3 % in Abschnitt 3
und im Ausschnitt von 4 liefern für sich keinen Beleg für eine
bevorzugte funktionale Kopplung. Eine strengere Referenz müsste
Abstände, freie Zielplätze und bereits bestehende Verbindungen
berücksichtigen.

## Wozu dienten die vier bei 56,10 s entfernten Synapsen?

[Der Läsionsversuch](contact_lesion.py) beginnt am gesicherten Stand
von 55 s. Die [neuronale Wiederholung](../examples/observe/contact_lesion.rs)
verwendet 44 aufeinanderfolgende Bilder mit den jeweils aufgezeichneten
Rückmeldungen. Die Referenz muss die archivierte Aktivität reproduzieren.
Zelle 261 verlor ihre Kernkontakte 1044–1047 zu 364, 375, 456 und 384.
Der getrennte Motorkontakt 2720 zu 608 für die Richtung links blieb
erhalten.

**Akute Wirkung.** Vor jedem Fenster beginnen neue Kopien im selben
Zustand mit eingefrorener Plastizität. Nach dem natürlichen Abbau dient
der Zweig mit den erhaltenen Verbindungen als Ausgangszustand. Die
Tabelle zählt geänderte Handlungsvorschläge bei Ausschalten aller vier
Kontakte. Die zwei Vergleichszellen stammen aus derselben Zellgruppe
und besitzen vergleichbare Verbindungen.

| Quelle | Erste 22 Fenster bis zum Abbau | Folgende 22 Fenster |
|---|---:|---:|
| 261 | 1 | 2 |
| 270 | 1 | 5 |
| 322 | 2 | 2 |

Bei 261 erzielte die Ausschaltung der drei lokalen Kontakte allein
dieselben Anzahlen wie die aller vier. Die Brücke allein änderte in
keinem der 44 Fenster die ausgewählte Aktion. Für den Vektor der
Motorimpulse war der Wechselwirkungsterm
`y(alle blockiert) + y(intakt) − y(lokal blockiert) − y(Brücke blockiert)`
stets null. Im Kern wich er einmal von null ab. Der Befund gilt für
diese Kontakte, diese Bildfolge und die unmittelbare Wirkung.

**Fortgeführte Wirkung.** Bleiben die vier Kontakte über die folgenden
22 Fenster erhalten, kommen dort 64 Impulse über sie an. Gegenüber
dem Zweig mit Abbau ändern sich **21 Motorvektoren und 17 Vorschläge**.
Keine zuvor aktive Ausgabe verschwindet. Im Kanal links liegen in
beiden Verläufen sechs Impulse vor, die Richtung wird nach Abbau
dreimal und bei Erhalt einmal ausgewählt.

Eine Kontrolle setzt die Abbauregel auf ihren ursprünglichen Wert.
Dabei verändert das kurze Einfrieren in drei Fenstern die Anzahl
homöostatischer Aktualisierungen. Impulsfolgen und Ausgaben der
Kontrolle entsprechen dem Original. Ein zweiter Vergleich mit
pausiertem Strukturumbau und weiterlaufendem Gewichtslernen ergibt
ebenfalls 17 abweichende Vorschläge. Weitere Strukturänderungen
gab es in der Referenz in diesen Fenstern nicht. Das stützt eine
kausale Wirkung der vier Kontakte bei festgehaltener Eingabefolge.
Ob diese Änderungen dem Modell in einer reagierenden Umwelt helfen,
bleibt offen.

## Werden die Handlungen stabiler?

Die [Verlaufsanalyse](line_history.py) vergleicht je fünf aktive Phasen
zu 2.000 Fenstern. In einer weiteren Phase je Abschnitt wird die
Ausgabe an den Gast unterdrückt. Die neuronale Verarbeitung läuft
dabei weiter. Die Tabelle zählt in den aktiven Phasen die vom
Desktopfilter ausgewählten Kombinationen aus Tasten, Tasten der Maus
und Bewegungsrichtungen.

| Größe | Abschnitt 2 | Abschnitt 3 |
|---|---:|---:|
| Sensorimpulse je 50 ms | 760,12 | 830,83 |
| Kernimpulse je 50 ms | 607,74 | 239,37 |
| Motorimpulse je 50 ms | 126,55 | 33,92 |
| Fenster mit Ausgabe | 10.000 | 10.000 |
| Verschiedene Kombinationen | 783 | 400 |
| Entropie aller Kombinationen in Bit | 8,244 | 5,964 |
| Mittlere Entropie in 2,5 s in Bit | 5,305 | 4,302 |
| Gleiche direkte Nachfolger von 9.995 | 41 | 483 |
| Blockierte Zeigerbewegungen je Versuch | 665 / 8.685 | 2.057 / 3.745 |

In kurzen Intervallen schrumpft das Repertoire ebenfalls. Um Häufigkeit
und Reihenfolge zu trennen, teilen wir die Phasen in 200 Blöcke zu
50 Fenstern. Beim zufälligen Anordnen der gleichen Häufigkeiten
`nᵢ` in einem Block der Länge N erwartet man `Σᵢ nᵢ(nᵢ−1)/N`
gleiche direkte Nachfolger. Das folgt durch Summieren über die N−1
Nachbarpaare. Über die 9.800 Nachbarschaften innerhalb der Blöcke
zählen wir 40 und 471 Wiederholungen. Die Referenz ergibt 80,04 und
550,92. Die zunehmende Konzentration erklärt somit die Zunahme von
Wiederholungen bereits gut. Längere Sequenzen bleiben gesondert zu prüfen.

Der Anteil blockierter Bewegungen steigt von 7,7 auf 54,9 %.
Ein Rand des Bildschirms, andere Fensterinhalte und eine veränderte
Bewegungsauswahl kommen als Erklärungen infrage. Der geplante Wechsel
zu einer Anwendung garantiert keinen Fokus. Eine Spezialisierung auf
Anwendungen lässt sich aus diesen Phasennamen allein nicht bestimmen.

## Wie viel Bildinformation lässt sich auslesen?

[Auswahl](line_inputs.py), [Kopienversuch](../examples/line_information.rs)
und [Auswertung](line_information.py) folgen dem
[Versuchsplan](LINE_INFORMATION_PLAN.md). Die Auswahl erfolgte nach
Sichtung der Kontraste und vor Messung der Antworten. Je 24 echte
Bilder aus Abschnitt 2 zur Kalibrierung und aus Abschnitt 3 zur Prüfung
werden mit einer Variante mit getauschten Bildhälften gepaart. Die
mittlere Helligkeit und das Histogramm bleiben gleich. Die hellere
Hälfte muss sich um mindestens 12 von 255 Stufen abheben. Die
Prüfbilder waren der Ausleseregel unbekannt. Späte Netzzustände
können die Originalbilder früher gesehen haben.

Eine Kopie je Alter verarbeitet zunächst die ausstehende Rückmeldung
und insgesamt 96 ältere Desktopbilder. Nach jeweils zwei Bildern
beginnen beide Reize eines Paares aus demselben eingefrorenen Zustand.
Es folgen 50 ms Licht und vier Fenster ohne neues Bildsignal oder
Aktionskopie. Die Ausleseregel entscheidet anhand des näheren der
beiden durchschnittlichen Kalibriermuster und bei Gleichstand für
rechts. Die hellere Seite wird dem Netz nie als Ziel vorgegeben.

| Richtige Zuordnungen von 48, Zufallsniveau 24 | 142,65 s | 742,65 s | 1.342,65 s |
|---|---:|---:|---:|
| Sensormuster | 36 | 33 | 31 |
| Nur Summe der Sensorimpulse | 25 | 24 | 24 |
| **Kernmuster, Hauptmessung** | **29** | **25** | **25** |
| Nur Summe der Kernimpulse | 25 | 24 | 27 |
| Kernmuster nach Abzug des Zellmittels im Fenster | 33 | 24 | 26 |
| Motormuster | 27 | 26 | 22 |
| Hemisphären 1 / 2 / 3 / 4 einzeln | 30 / 25 / 33 / 28 | 24 / 22 / 25 / 25 | 25 / 22 / 23 / 25 |

Das räumliche Sensormuster enthält über die reine Anzahl hinaus
auslesbare Hinweise. Im Kern zeigt sich ein früher, unsicherer Vorteil.
Darf die Ausleseregel nachträglich beide Varianten gleichzeitig
vergleichen, ordnet sie 20, 14 und 17 von 24 Paaren korrekt. Diese
leichtere Aufgabe war explorativ. Das Vertauschen der Bildhälften
ändert bei 14, 16 und 8 von 24 Paaren den motorischen Vorschlag. Das
belegt eine Reaktion auf die Bildänderung. Welche Bildmerkmale dabei
eine Rolle spielen, bleibt offen.

**Nachwirkung.** Im ersten dunklen Fenster gibt es noch 24, 25 und
20 richtige Zuordnungen des Kernmusters. Einzelne visuelle Impulse
erreichen die Zellen an der Fenstergrenze. Nach Ausschluss der
betroffenen Paare aus Kalibrierung und Prüfung bleiben 20/46, 23/44
und 16/42. Ab 100 ms nach Reizbeginn schweigen Kern und Motorik in
diesem Versuch. Die dann erzielten 24 Treffer entstehen aus der
Gleichstandsregel. Daraus folgt keine Aussage über gespeicherte
Information in Gewichten oder unterschwelligen Zellzuständen.

### Mathematische Aussage und empirischer Befund

Sei X die hellere Seite. Y ist das einzelne aus dem Kernmuster
gelesene Bit. Für m Paare bezeichnen a und b die Häufigkeiten der
Ausgaben 10 und 01 in der Reihenfolge linkshell, rechtshell.
Setze p und q gleich den jeweiligen Anteilen der Ausgabe 1 und h
gleich der binären Entropie in Bit. Für die beobachtete Tabelle gilt

$$
0 \le \frac{(a-b)^2}{2m^2\ln 2}
\le I(X;Y) = h\left(\frac{p+q}{2}\right)-\frac{h(p)+h(q)}{2}\le 1.
$$

[Lean](https://github.com/SirGator/NERVA_Math/blob/ad470a8/research/validation/CheckSensoryInformation.lean)
beweist die Schranken einschließlich der Randwerte und die
Unabhängigkeit genau bei a = b. Im frühen Versuch sind die
Häufigkeiten für 10, 01, 11 und 00 gleich 5, 0, 6 und 13. Daher
ist die Untergrenze 0,03131 Bit. Ein Eingriff, der die bedingten
Raten auf denselben Bildern exakt angleicht, muss mindestens fünf
Einzelantworten ändern. Dieser überprüfbare Satz betrifft die
Tabelle. Er liefert keine Gütegarantie für weitere Bilder.

| Kern, erste 50 ms | 142,65 s | 742,65 s | 1.342,65 s |
|---|---:|---:|---:|
| Entropie H(Y) in Bit | 0,93773 | 0,14609 | 0,84266 |
| Gegenseitige Information I(X,Y) in Bit | 0,03460 | 0,02115 | 0,00159 |
| Erwartete Information nach Etikettentausch in Bit | 0,00688 | 0,02115 | 0,00478 |
| Zweiseitiger Anteil mindestens so großer Abweichungen | 0,0625 | 1 | 1 |

Das späte Bit wechselt häufig und sagt dabei kaum etwas über die
hellere Seite aus. Die Referenz vertauscht die Etiketten unabhängig
innerhalb der Paare und wertet alle möglichen Anzahlen von Tauschfällen
exakt aus. Ähnliche Bilder, gemeinsame Vorgeschichte, kleine Stichprobe
und mehrere Auswertungen begrenzen die Aussagekraft. Die Tabelle
misst nur das gewählte Merkmal und die gewählte Ausleseregel.

Für je zwei Hemisphären A und B liegt
`I(X;A) + I(X;B) − I(X;(A,B))` über die drei Altersstufen zwischen
−0,04116 und +0,00868 Bit. Das Vorzeichen kann bei gemeinsamer
Auslesbarkeit, Überschneidung oder Schätzfehlern wechseln. Damit
ist keine funktionale Austauschbarkeit nachgewiesen. Auch
gegensätzliche Zuordnungen in zwei Zuständen können sich beim
Zusammenfassen vollständig aufheben. Das begründet die Trennung
nach Entwicklungsstand.

## Was verändern STDP und ältere Gewichte?

Läuft nur die Hintergrundfolge von 96 Bildern ohne Gewichtslernen,
bleiben Strukturentwicklung und Homöostase aktiv. Mit je eigener
Kalibrierung erhält der Kern dann 31, 25 und 26 Treffer gegenüber
29, 25 und 25 mit STDP. Bei unveränderter Kalibrierung des lernenden
Zweigs sind es ohne Gewichtslernen 27, 27 und 28. Ein durchgängiger
Vorteil der aktuell laufenden STDP ist für dieses Merkmal nicht
zu erkennen. Alle Kopien haben die ursprüngliche Lernbiografie.

Die letzten Strukturaufnahmen vor den drei Messpunkten liegen bei
Fenster 2.840, 14.840 und 26.840. Die Gewichtssumme der 1.024
visuellen Kontakte sinkt von 692,54 über 358,85 auf 204,72.
Um die Wirkung der Gewichte einzugrenzen, erhält das späte Netz
auf Kopien Werte vom Stand bei 142,65 s. Erforderlich sind gleiche
ID, Endpunkte und Verzögerung. Topologie, Zellzustände, Lernspuren
und bereits versandte Impulse bleiben beim Empfänger.

| Übertragene Gewichte | Kernimpulse | Motorimpulse | Treffer neu kalibriert | Treffer feste Regel | Andere Vorschläge |
|---|---:|---:|---:|---:|---:|
| Keine | 6.545 | 445 | 25 | 25 | 0 |
| Visuell | 41.784 | 10.132 | 26 | 24 | 48 |
| Kern | 6.596 | 460 | 29 | 26 | 6 |
| Visuell und Kern | 41.635 | 10.238 | 29 | 24 | 48 |
| Visuell, pro Ziel zyklisch verschoben | 41.864 | 10.184 | 30 | 24 | 48 |
| Kern, nur innerhalb von Hemisphären | 6.589 | 448 | 27 | 26 | 4 |
| Kern, nur zwischen Hemisphären | 6.552 | 456 | 27 | 29 | 2 |

Alle Summen beziehen sich auf die ersten 50 ms der 48 Prüfungen.
Die feste Regel stammt vom späten Empfänger ohne Eingriff. Die
letzten drei Zeilen sind [Anschlusskontrollen](LINE_INFORMATION_PLAN.md)
nach Sichtung der ersten Ergebnisse. Die Rotation ordnet alle 1.024
Eingangsgewichte je Ziel neu zu und erhält die Summen je Ziel. Die
Zunahme der Aktivität bleibt dabei fast gleich. Ob die ursprüngliche
Zuordnung für andere Bildmerkmale wichtig ist, bleibt offen.

Je nach Zeitpunkt passen 455 bis 503 Kernkontakte zum Spender,
65 bis 113 Werte ändern sich tatsächlich. Die inneren und äußeren
Kontaktmengen sind unterschiedlich groß. Mit alten Kerngewichten
und neuer Kalibrierung verbessern sich fünf Bildpaare, eines
verschlechtert sich und 18 bleiben gleich. Die zweiseitige
Tauschreferenz ergibt 0,21875. Ein belastbarer Vorteil der alten
Kerngewichte oder eine besondere Rolle der Brücken ist damit offen.

## Vierter gesicherter Stand bei 1.942,65 s

Der [vollständige vierte Abschnitt](line-04.json.gz) umfasst 12.000
Fenster. Die [Anschlussprüfung](line_series.py) bestätigt die
Prüfsumme der zuvor veröffentlichten ersten 10.000 Fenster. Beide
Auswertungen überlappen sich. Die folgenden Werte ersetzen für
den Vergleich mit Abschnitt 3 den kürzeren Ausschnitt.

| Messung über den ganzen Abschnitt | Abschnitt 3 | Abschnitt 4 |
|---|---:|---:|
| Kamera in s | 1.548,90 | 1.547,30 |
| Host einschließlich Sicherung in s | 2.015,68 | 2.025,80 |
| Neue / abgebaute Kontakte | 984 / 1.729 | 2.887 / 2.845 |
| Bestand im Kern / davon Brücken | 741 / 414 | 783 / 478 |
| Früher abgebaute Paare unter den neuen IDs | 57,1 % | 76,6 % |
| Median bis zur erneuten Verbindung | 50,00 s | 40,75 s |
| Sensorimpulse je 50 ms mit freier Motorik | 830,83 | 795,74 |
| Kernimpulse je 50 ms mit freier Motorik | 239,37 | 105,31 |
| Motorimpulse je 50 ms mit freier Motorik | 33,92 | 7,30 |
| Entropie der Ausgaben in Bit | 5,964 | 5,252 |
| Direkte Wiederholungen in 2,5-s-Blöcken / Erwartungswert | 471 / 550,92 | 1.198 / 1.331,36 |

**Der Kern gewinnt 42 Kontakte und verliert gleichzeitig weiter an
Aktivität.** Im vierten Abschnitt entfallen 2.210 Neubildungen auf
zuvor entfernte Paare, 2.201 führen über eine Hemisphärengrenze.
Die Kategorien überlappen sich in 1.675 Fällen. Die Gewichtssumme
der visuellen Eingänge ist bei Fenster 38.840 auf 144,49 gesunken.
Ob diese Abschwächung den Aktivitätsrückgang erklärt, lässt sich
auf Kopien des vierten Standes mit den früheren Gewichten überprüfen.

**260 von 10.000 freigegebenen Fenstern bleiben ohne Aktion.** In
203 schweigen die Motorzellen, in 30 erzeugt die Motorauslese trotz
Impulsen keinen Vorschlag und in 27 entfernt der Desktopfilter die
vorgeschlagenen Modifikatortasten. Die 2.000 extern gesperrten Fenster
sind von der Zählung ausgeschlossen. Von 230 zusammenhängenden Ausgabepausen dauern
206 nur ein Fenster, die längste vier Fenster oder 200 ms. In der
letzten freien Phase bleiben 190 der 2.000 Fenster ohne Ausgabe,
davon 180 ohne Motorimpulse. In allen 10.000 freigegebenen Fenstern
sind visuelle Impulse vorhanden.

Auf Kopien desselben Standes erkennt die feste Versuchsmethode
35 von 48 helleren Seiten im Sensormuster, 26 im Kern und 22 in
der Motorik. Ohne weiteres Gewichtslernen auf der Hintergrundfolge
sind es im Kern 28. Das Kernbit liefert 0,00565 Bit gegenüber
0,00566 Bit in der Tauschreferenz. Acht der 24 Seitenwechsel
verändern den Vorschlag. Die zusätzliche Messung stützt weiterhin
keinen verlässlichen Vorteil für das geprüfte Merkmal.

Die beiden neuen Dunkelversuche erfüllen die Vorhersage zum Abbau
erneut nicht. Damit traf sie in einem von acht Vergleichen zu.
Bei der Bildfolge aus Phase 1 kommt die erste Ausgabe nach fünf
wie nach sechs dunklen Fenstern erst mit dem zweiten hellen Bild
zurück. Bei der Folge aus Phase 3 gelingt sie mit dem ersten.
Dies ist die erste Verzögerung in dieser Anschlussreihe.

Der zeitgleiche Kontrollverlauf ohne Dunkelheit grenzt die Wirkung
weiter ein. In Phase 1 schweigen nach fünf dunklen Bildern beim
ersten wieder hellen Bild **beide** Kopien. Nach sechs dunklen
Bildern erzeugt die durchgehend beleuchtete Kontrolle im gleichen
Fenster zwei Motorimpulse und eine Aktion. Die zuvor abgedunkelte
Kopie bleibt bei null Impulsen. In Phase 3 gibt es bei beiden
Dauern zunächst eine Aktion, die abgedunkelte Kopie schweigt jeweils
erst im zweiten hellen Fenster. Das spricht dafür, mehrere aufeinander
folgende Fenster zu vergleichen, auch wenn die erste Reaktion gelingt.

## Nächste Fragen an dieselbe Linie

1. **Wachstum und Abbau.** Wo ein Paar wiederkehrt, die Wirkung
   derselben kurzzeitigen Blockade vor Abbau und nach Rückkehr
   vergleichen. Als Kontrollgruppe gleich alte, gleich starke Kontakte
   mit ähnlicher Verzögerung und räumlicher Distanz verwenden.
   Erst eine wiederkehrende Wirkung würde eine funktionale
   Regeneration stützen.
2. **Bewegung und Rückmeldung.** Zeit seit dem letzten Randkontakt,
   Zeigerposition und Bewegungsrichtung berücksichtigen. Auf Kopien
   mit identischer Bildfolge die Rückmeldung über die blockierte
   Richtung variieren. Messen, ob der nächste Versuch wieder an
   dieselbe Grenze führt.
3. **Spezialisierung.** Tatsächlich sichtbare Fenster und Fokus
   unabhängig prüfen. Aufnahmen derselben Anwendung über mehrere
   Besuche trennen und Helligkeit sowie Position als Kontrollen
   aufnehmen. Erst dann die Rolle einzelner Zellgruppen durch
   Einzel- und Doppelausfälle prüfen.
4. **Langzeitentwicklung.** Dieselben Bildpaare an jedem weiteren
   gesicherten Stand verwenden. Die frühere Vorhersage, dass erst
   sechs statt fünf dunkle Fenster zusätzlichen Abbau auslösen,
   traf bis einschließlich Abschnitt 3 nur in einem von sechs
   Vergleichen zu. In allen sechs kehrte die Ausgabe mit dem ersten
   hellen Bild wieder. An weiteren Ständen beide Befunde getrennt
   prüfen. Unbekannte Bilder und andere Initialisierungen bleiben
   eine spätere Prüfung der Übertragbarkeit.

## Fortführung und Nachprüfung

Der [Betriebsablauf](OPEN_LINE.md#sicherung-unterbrechung-und-weiterbetrieb)
gilt weiter. `nerva-free01-guarded.service` sichert Gast und Netz
zusammen. `nerva-free01-probes.service` führt die
[Dunkelversuche](open_followup.py) aus. Ab Abschnitt 4 liest
`nerva-free01-information.service` mit [line_extend.py](line_extend.py)
jeweils erst nach Veröffentlichung der Abschnittszusammenfassung.
Es prüft die Anschlussdaten und misst die festgelegten Bildpaare mit
und ohne laufendes Gewichtslernen. Die Ergebnisse liegen getrennt
unter `.nerva-runs/free01/information-next/`. Die Dienste laufen in
der lokalen Benutzersitzung zeitlich begrenzt. Das Ziel von sechs
Modellstunden hängt vom Speicherbudget und der Laufzeit ab.

**Ohne Gastdaten.** Im Ordner `NERVA_Modell/research` mit NumPy
und Pillow die veröffentlichten Tabellen prüfen. Der Prüfer gleicht
Zeitachsen, Prüfsummen, Zählbilanzen und die Angaben zum früheren
Versuch ab. Er berechnet Informationswerte und Tauschreferenzen aus
den veröffentlichten Häufigkeiten neu.

```bash
python3 -B -m observatory.line_evidence
python3 -B -m observatory.line_series observatory/line-04.json.gz
python3 -B -m unittest discover -s observatory -t .
```

**Mit lokaler Aufzeichnung.** Die Rohdaten, die ursprüngliche
Beobachterdatei und die Sicherungen bleiben im Labor. Eine vollständige
Wiederholung benötigt außerdem das benachbarte NERVA-Repository mit
dem in [build.py](../sensory_model/build.py) festgelegten Stand und
die lokalen Cargo-Abhängigkeiten. Für jede Wiederholung ein neues
Ausgabeverzeichnis wählen. Die Binärprüfsummen können je nach
Werkzeugkette abweichen.

```bash
OUT="$PWD/../../.nerva-runs/free01"
export NERVA_OBSERVER_BINARY="$OUT/bin/observe"
mkdir -p target/line-growth
python3 -B -m observatory.line_history "$OUT" --through 3
python3 -B -S -m observatory.growth_return "$OUT" >target/line-growth/report.json
python3 -B -m observatory.pair_turnover "$OUT"
python3 -B -S -m sensory_model.build --observer --offline --test
python3 -B -m observatory.contact_lesion "$OUT/long/segment-0002" \
  --observer "$OUT/bin/observe" --binary target/desktop-observer/release/examples/observe
python3 -B -S -m sensory_model.build --offline --line-information --test
python3 -B -m observatory.line_inputs "$OUT" target/line-replica
python3 -B -m observatory.line_information target/line-replica target/line-replica/analysis.json
python3 -B -m observatory.line_evidence --assemble target/line-replica/analysis.json \
  --archive target/line-replica/report.json.gz
python3 -B -m observatory.line_series target/line-replica/line-04.json.gz \
  --assemble "$OUT" --through 4
```

Der letzte Befehl setzt die beiden lokalen Auswertungen unter
`probes/` und `information-next/` mit den archivierten Programmen voraus.
Für spätere Zusammenführungen eine neue Datei und die Nummer des
letzten beidseitig ausgewerteten Abschnitts angeben.

Für eine zusätzliche lokale Auswertung späterer gesicherter Stände
genügt `python3 -B -m observatory.line_extend "$OUT" target/line-later`.
Ohne Dienstnamen endet die Auswertung beim ersten noch offenen
Abschnitt. `python3 -B -m observatory.line_history "$OUT" --output target/line-later/history.json`
liest den Verlauf bis zum letzten zusammenhängenden gesicherten
Abschnitt. Das Ergebnisarchiv dieser Seite bleibt unverändert.
