# Kann NERVA ohne Paar-STDP lernen?

**Erster Forschungszyklus vom 31.12.2026.** Lokale Zustände können in einem
kleinen Schaltkreis eine zeitliche Assoziation auch ohne Zielspikes speichern.
Im regulären Sensory-Netz fehlt der Nachweis eines funktional gleichwertigen
Ersatzes. Die getestete zentrierte Regel verstärkt viele Kontakte schon durch
die Form ihrer Gewichtsbegrenzung. Wir behalten Paar-STDP als Vergleich und
lassen den produktiven Lernpfad unverändert.

[Nach einer Stunde auf identischen Eingaben](INTRINSIC_HOUR.md)
erreicht die integrierte Regel E bei der helleren Bildhälfte 24 von 48
Treffern. Mit festen Gewichten sind es 31. Trotz 2,64-facher Kernaktivität
im letzten Abschnitt zeigt E hier keinen Vorteil. Bei angeglichener
Kamera liegen alle elf Varianten für Wiederholung gegen Wechsel bei
45 bis 51 von 96 Treffern. Der Erwartungswert beim Raten beträgt 48.
Auf [neuen Bildern eines zweiten Gasts](INTRINSIC_HOUR.md#transfer-auf-einen-anderen-debian-gast)
erreichen E und C nach erneuter Kalibrierung 29 bzw. 37 von 48.
Sieben der acht Treffer Unterschied entfallen auf zwei Aufnahmephasen
mit besonders hohem Kontrast.

## Folgeversuche

* Nach 50 Sekunden auf zwei frischen Initialisierungen lag die 5-ms-Regel
  mit angeglichener Kamera bei 53 und 48 von 96 Treffern. Bei 50 ms
  waren es 53 und 47. Die zusätzliche Eingangsspur blieb in beiden
  Starts darunter. [Zeitauflösung](INTRINSIC_RESOLUTION.md)
* Bei 768 einzelnen Blockaden sagte die lokale Rechnung mit
  Membranleck alle 633 ersten Impulsabweichungen im Bildfenster
  genau voraus. Das Verfahren erfasst die unmittelbare Wirkung
  erregender und hemmender Eingänge. [Kontaktbeitrag](INTRINSIC_CONTRIBUTION.md)
* In G und H gab es nach einer Stunde ausreichend geeignete Partner.
  Das Bedarfssignal lag bei null. Zehn Sekunden Schwarzbild eröffneten
  den Zubau nach Rückkehr der Bilder, lösten zugleich aber den
  vollständigen Abbau der erregenden Kernkontakte aus. Auch ohne diesen
  Abbau entstanden je 256 neue Kontakte. [Strukturentwicklung](INTRINSIC_GROWTH.md)
* In G erhöhte eine akute Blockade der erregenden Kernkontakte in zwei
  Ausgangszuständen die neu kalibrierte Helligkeitsauslese von 27 auf
  39 bzw. 40 von 48. Die reguläre Auslese verlor zwei bzw. vier Treffer.
  [Auslese nach Dunkelheit und Blockade](INTRINSIC_RECOVERY_READOUT.md)
* Kurzzeitfreisetzung reduzierte die Kernaktivität deutlich. Eine
  angepasste Entscheidungsschwelle stellte einen Teil der Treffer nach
  akutem Einschalten ohne neue Seitenangaben wieder her.
  [Kurzzeitfreisetzung](INTRINSIC_RELEASE.md)

## Ausgangsbefunde

Der wichtigste Befund im [Vergleich nach 30 Minuten](#nach-30-minuten-lernen)
betrifft die Verteilung der Sehgewichte. Bei gleicher Gewichtssumme kann
der Kern auf alle 48 Testbilder stumm bleiben oder tausende Impulse
erzeugen. Auch die zeitliche Reihenfolge ließ sich mit kontrolliertem
Kameraeingang in keinem Zweig zuverlässig auslesen.

[Bestandsaufnahme der vier Projekte](INTRINSIC_INVENTORY.md) ·
[Versuchsplan und Zusatzhypothese](INTRINSIC_PLAN.md) ·
[Kontaktblockaden und Rücktausch](INTRINSIC_LESIONS.md) ·
[Biologische Vergleichsarbeiten und nächste Gegenproben](INTRINSIC_CONTEXT.md) ·
[Unterbrechung der Referenz](FREE01_RECOVERY.md) ·
[Abweichungen der beiden Debian-Verläufe](INTRINSIC_GUESTS.md) ·
[Maschinenlesbare Messungen](intrinsic-results.json.gz)

## Erster Vergleich auf derselben Erfahrung

Der Start bei Fenster 2.853 von `free01` enthält schon **142,65 s Lernen
mit der Paarregel**. Elf CPU-Kopien erhielten im zweiten Abschnitt 12.000
aufgezeichnete Beobachtungen zu je 50 ms, insgesamt 600 s Modellzeit in
561,91 s realer Laufzeit für den parallelen Replay. Bild, ausgeführte
Handlung und Rückmeldung über Zeigergrenzen stammen aus der Referenz.
Eigene Handlungsvorschläge wurden nur gezählt. Der unveränderte Zweig
reproduzierte den archivierten Modellzustand samt ausstehenden Impulsen
bytegleich. Er hat im Gegensatz zu A–H kein zusätzliches Kurzzeitprofil.

Jeder Vergleichszweig behält die vier Hemisphären mit je vier Zellgruppen,
die zelluläre Homöostase und die Messung des erregenden Nutzens.
A–H starten mit identischer Kurzzeitfreisetzung an allen 1.024 Sehkontakten.
A bis F haben eine feste Topologie. Mit G und H prüfen wir zusätzlich
die vorhandene Strukturregel. Sie kann weiterhin nur erregende Kontakte
abbauen. In H dürfen Neubildung und Abbau die Gewichtssumme ändern.

| Variante | Summe der Sehgewichte | Kernimpulse je 50 ms | Hellere Hälfte /48 | Bit | Wiederholung oder Wechsel /96 |
|---|---:|---:|---:|---:|---:|
| A · Paar-STDP | 234,61 | 304,60 | 28 | 0,020 | 50 |
| B · ratenkorrigiert | 519,41 | 702,29 | 31 | 0,069 | 48 |
| C · feste Gewichte | 692,54 | 707,66 | **35** | **0,158** | **53** |
| D · zentriertes Produkt | 955,79 | 1.198,26 | 29 | 0,032 | 52 |
| E · zusätzlich 200-ms-Spur | 863,28 | 972,05 | 28 | 0,022 | 46 |
| F · E mit lokaler Chemie | 805,20 | 875,39 | 29 | 0,033 | 50 |
| G · F mit Umbau | 808,62 | 871,14 | 33 | 0,104 | 50 |
| H · nur vorhandene Dynamik und Umbau ohne Paarlernen | 692,54 | 706,49 | 33 | 0,115 | 48 |
| Cplain · C ohne Kurzzeitfreisetzung | 692,54 | 960,44 | 32 | 0,102 | 45 |
| Epos · E ohne hemmende Änderungen | 835,26 | 1.021,06 | 30 | 0,046 | 51 |
| Unveränderte Referenz | 358,42 | 613,52 | 26 | 0,007 | 50 |

Die Impulsrate stammt aus dem Lernen. Die letzten drei Spalten stammen
aus **eingefrorenen Kopien** einschließlich eingefrorener Lernprozesse
während des gemeinsamen Hintergrunds. Ein auswertungsseitiger Klassifikator
mit dem nächsten Klassenmittel wurde pro Kopie mit 24 Bildpaaren aus
Abschnitt 2 kalibriert. Für die 24 Testbilder aus Abschnitt 4 fehlten
beide exakten RGB-Orientierungen in der Vorgeschichte bis einschließlich
Abschnitt 3. Ähnliche Szenen und gleiche Rezeptormuster bleiben möglich.
Die Bitspalte misst die empirische gegenseitige Information von binärer
Vorhersage und heller Seite. Diese Schätzung kann bei kleinen Stichproben
nach oben verzerrt sein. Die Auswertung liefert dem Modell keine Signale.

* Die Rezeptoren allein erreichen 42/48 und 0,486 Bit. Bei C liefert
  die bloße Impulszahl 24/48, das räumliche Muster nach Abzug des
  Zellmittels 34/48. Die vier Hemisphären erreichen einzeln 31, 24, 32
  und 31. Die Unterschiede belegen noch keine erlernte Spezialisierung.
  D erzeugte im Helligkeitstest 71.306 Kernimpulse, C nur 34.742.
* Für jedes Testbild und seine um halbierte Bildbreite verschobene
  Version werden AA, BA, BB und AB untersucht. Nur das zweite Fenster
  fließt in die primäre Auslese ein. Selbst bei gleichem Endbild
  unterscheiden sich alle 48 Paare von Eingangsimpulsfolgen. Die
  Rezeptoren allein erzielen 50/96. Im ersten dunklen Folgefenster
  treffen in 6/96 Fällen noch externe Impulse ein. Im zweiten dunklen
  Fenster gibt es in allen Varianten 48/96 Treffer.
* E liegt bei beiden Aufgaben sieben Treffer unter C. Beim gepaarten
  Vertauschen der Zuordnungen je Ursprungsbild ergeben sich zweiseitige
  Anteile von 0,1702 und 0,2515. Der kleinste Wert über die geplanten
  Vergleiche beträgt 0,0762 bei C gegen Cplain im Wechseltest.
  Die Reihenfolge der Punktwerte ist unsicher. Ein Gleichwertigkeitsnachweis
  bräuchte eine fachlich begründete Toleranz und weitere Entwicklungslinien.

### Gegenprobe mit angeglichener Kamera

Die [Kontrolle der Kamera](INTRINSIC_EXPOSURE.md) gleicht vor dem
letzten Bild den Kamerazustand einschließlich Belichtung und Poisson-Phase
an. Neuronale und synaptische Zustände bleiben erhalten. Nach 1 µs
für ausstehende äußere Eingänge stimmten pro Variante bei allen
144 Vergleichen die Raten, neu erzeugten Pulse und externen Ankünfte
exakt überein. Mit der gleichen Pause ohne Kameraübertragung unterschieden
sie sich in allen 144 Vergleichen.

Die Folgeauslese erreicht danach **44 bis 49 von 96**, C und E jeweils
48. Bei einem grauen Endbild unterscheiden sich im Kern alle 24
Testpaare jedes Arms. Die hellere Seite ihres ersten Bildes lässt sich mit
19 bis 30 von 48 Treffern nicht verlässlich auslesen. Damit beeinflusst
die vorherige Stimulation die spätere Aktivität, doch das hier geprüfte
Bildmerkmal ist daraus nicht zuverlässig rekonstruierbar.

## Nach 30 Minuten Lernen

Die elf Zweige erreichten ohne Reset Fenster 38.853, also 1.942,65 s
Gesamtalter. Alle drei archivierten Kontrollzustände stimmten bytegleich
überein. Hier betrachten wir die zweite und dritte Etappe der
[Folgemessung](intrinsic-duration.json.gz). Zusammen mit der ersten Etappe benötigte die parallele
Wiedergabe der 1.800 s rund 1.712,54 s reale Laufzeit ohne Auslesetests.
Die Mittelwerte und stillen Motorfenster beziehen sich hier auf die
**letzten 12.000 Fenster**. Die Gewichte sind Endwerte. Die beiden
Auslesetests wiederholen das ursprüngliche Panel. Die unverschobenen
Testbilder sind nun bekannt.

| Variante | Sehgewichte | Kernimpulse je 50 ms | Fenster ohne Motorimpuls | Hell /48 | Folge /96 |
|---|---:|---:|---:|---:|---:|
| A | 174,92 | 2,82 | 7.371 | 24 | 50 |
| B | 165,69 | 830,30 | 0 | 31 | 52 |
| C | 692,54 | 739,85 | 0 | 32 | 50 |
| D | 1.016,29 | 1.710,69 | 0 | 22 | 46 |
| E | 974,19 | 1.488,68 | 0 | 27 | 46 |
| F | 899,19 | 1.275,98 | 0 | 25 | 44 |
| G | 904,98 | 1.266,30 | 0 | 31 | 55 |
| H | 692,54 | 737,99 | 0 | 32 | 59 |
| Cplain | 692,54 | 1.005,71 | 0 | 33 | 56 |
| Epos | 938,47 | 1.521,13 | 0 | 24 | 50 |
| Unveränderte Referenz | 144,46 | 108,08 | 203 | 33 | 54 |

**Die Ratenkorrektur erhält die visuelle Gewichtssumme nur vorübergehend.**
Nach 10, 20 und 30 Minuten beträgt die Summe in B 519,41, 273,16 und
165,69. Bei A sind es 234,61, 183,14 und 174,92. Am Ende liegen in B
698 Sehkontakte unter 0,01, in A nur 187. Gleichzeitig steigt die Summe
erregender Kerngewichte in B auf 1.003,51 gegenüber 308,96 in A. In
der eingefrorenen Helligkeitsprobe feuert der Kern von A kein einziges Mal.
Die 24 Treffer entstehen dort durch die feste Entscheidung bei Gleichstand.
In B sind es 39.592 Impulse. Der Unterschied zwischen beiden Verläufen
lässt sich an der visuellen Gewichtssumme allein nicht ablesen.

Der [akute Gewichtstausch](INTRINSIC_PEER.md) stellt in A mit
den Sehgewichten aus B allein 7.227 Kernimpulse wieder her. Der
Kerngewichtstausch allein ergibt null. Beide Eingriffe zusammen ergeben
39.843. Bei B vermindert schon das Ersetzen der Verbindungen innerhalb
der Hemisphären die Aktivität auf 20.710, das Ersetzen nur der Brücken
auf 22.936. Die Rückkopplung verstärkt die Übertragung erheblich.
Für die Auslese ist der Tausch der Sehgewichte allein in A bereits
ausreichend für 35/48 bei Neukalibrierung, mit beiden Gruppen sind es
33/48. Beim Beibehalten des ursprünglichen Auslesers sind es 26 bzw. 23.
Die akuten Eingriffe zeigen eine Wechselwirkung unter diesen Testreizen.
Eine Handlungsverbesserung im Gast ist damit nicht belegt.

**Bei gleicher Summe unterscheiden sich die Antworten grundlegend.**
Auf der A-Kopie blieben beim Ersetzen aller 1.024 Sehgewichte durch
das globale Mittel der B-Gewichte sämtliche 256 Kernzellen stumm.
Eine Mittelung je Zielzelle mit derselben Gesamtsumme ergab 6.556 Impulse
bei 151 aktiven Zellen und 32/48 Treffern nach Neukalibrierung.
Bei umgekehrter Zuordnung der B-Gewichte zu den Kontakten blieben es
6.061 Impulse und 34/48. Die genaue Zuordnung der einzelnen B-Gewichte
ist für die beobachtete Reaktivierung entbehrlich. Der Versuch spricht
für eine Rolle ungleich verteilter Eingänge. Er identifiziert noch
keine optimale Verteilung.

Eine [weitere Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/ccf7049d61a75b2c1288d8b4ca222e6c16f30bf1/research/validation/VisualBudget.md)
liefert eine hinreichende Bedingung für ein isoliertes Eingangsereignis.
Haben zwei Zellen je zwei Kontakte mit Einheitsreiz und einen
Schwellenabstand von 1,5, so bleiben sie bei gleich verteiltem Gewicht
mit Eingang 1 und 1 stumm. Bei gleicher Summe und Eingängen 1,8 und
0,2 überschreitet die erste Zelle ihre Schwelle. Diese Rechnung zeigt
die Möglichkeit des Effekts.

Im [ersten Testbild](INTRINSIC_THRESHOLD.md) überschritt der Eingang
von Zelle 58 an Zelle 311 mit dem B-Profil nach 1.811 µs die Schwelle 1
bei einer Summe von 1,080. Bei identischem Vorpotenzial ergaben das
Mittel je Ziel 0,776 und das globale Mittel 0,156. Beim Mittel je Ziel
feuerte zuerst Zelle 334 nach 2.609 µs. Dafür waren zwei Eingänge im
Abstand von 493 µs nötig. Beim globalen Mittel blieb der Höchstwert in
diesem Bild und seiner vertauschten Version unter 0,61. Das erklärt den
Beginn der Entladungen in einem Bildpaar. Wie weit dieser Mechanismus
die spätere Auslese bestimmt, ist offen.

Die unveränderte Referenz hat jetzt 133 erregende und 650 hemmende
Kernkontakte. In H sind es 1.631 und 390. Der auffällige Wert von
59/96 bei H führte zu einer [zweiten Kamerakontrolle](INTRINSIC_EXPOSURE.md).
Mit gleichem Zeitabstand und angeglichener Kamera sank der Abstand von
H zu C von neun auf zwei Treffer. H erreichte 47/96, C 45/96. Für den
Unterschied der beiden Abstände beträgt der gepaarte Tauschwert 0,240.
Ein spezifischer Vorteil der Strukturregel bleibt offen.

### Bleiben dieselben Antworten erhalten?

Die [Wiederholungsmessung mit festem Ausleser](INTRINSIC_RETENTION.md)
ergibt bei C nach zehn und 30 Minuten jeweils 35/48. Nur 26 Antworten
bleiben richtig. Neun gehen verloren und neun kommen hinzu. In der
unveränderten Referenz steigt die Zahl durch reine Neukalibrierung am
späten Netz von 24 auf 33. Bei A liefert die erste Kalibrierung immer
links, die zweite immer rechts. Einzelne wieder richtige Antworten
können daher selbst bei vollständig stummem Kern auftreten. Aussagen über
den Erhalt einer Fähigkeit brauchen zusätzlich ein Kriterium dafür, dass
die ursprüngliche Leistung tatsächlich schon erlernt war.

### Welche Information bleibt auf neuen Bildern zugänglich?

Ein zusätzlicher [Transfervergleich](intrinsic-transfer.json.gz) zeigt beiden
Altersstufen dieselben 24 Bildpaare aus Abschnitt 5. Wir schließen beide
exakten RGB-Orientierungen gegen die gesamte erfasste Vorgeschichte bis
einschließlich Abschnitt 4 aus. In Abschnitt 5 gab es mit der ursprünglichen
Mindestdifferenz von 12 Helligkeitseinheiten nicht genügend Bilder beider
Richtungen. Für diesen explorativen Vergleich wurde vor der Auslese eine
Schwelle von 4 gewählt. Die zwölf Originale mit hellerer rechter Hälfte
haben alle einen Kontrast unter 8. Die Kalibrierbilder bleiben unverändert.
Die Ergebnisse der beiden Bildauswahlen sind deshalb getrennt zu lesen.

| Variante | 10 min | 30 min mit früherer Auslese | 30 min neu kalibriert |
|---|---:|---:|---:|
| Rezeptoren | 30 | 30 | 29 |
| A | 32 | 24 | 24 |
| B | 28 | 24 | 28 |
| C | 25 | 28 | 30 |
| D | 24 | 24 | 23 |
| E | 25 | 24 | 25 |
| F | 28 | 27 | 27 |
| G | 21 | 25 | 28 |
| H | 27 | 24 | 28 |
| Cplain | 29 | 29 | 28 |
| Epos | 33 | 25 | 27 |
| Unveränderte Referenz | 27 | 24 | 23 |

Alle Angaben in Treffern von 48. In der mittleren Spalte bleiben die
Klassenmittel vom 10-Minuten-Checkpoint fest. Rechts werden nur diese
Mittel auf den bekannten Kalibrierbildern neu bestimmt. Die Neuronen
lernen in keiner Probe. In B wählt die frühe Auslese am späteren Zustand
bei 21 von 24 Paaren zweimal die linke Seite, in D ausnahmslos die rechte.
Der Zugewinn durch Neukalibrierung in B hat einen gepaarten Tauschwert
von 0,2188. In E bleibt trotz des starken Anstiegs der Gewichte die
neu kalibrierte Auslese bei 25. Auch die Rezeptoren verändern sich über die
Zeit. Diese einzelne Vorgeschichte trennt Verlust einer Repräsentation,
geänderte Zugänglichkeit und veränderte visuelle Kodierung noch nicht.

## Warum stiegen die Gewichte?

Der [Versuchscode](../../Modell/src/model/intrinsic.rs) verwendet die
[gemeinsame lokale Dynamik](https://github.com/SirGator/NERVA/blob/2b5264e/src/learning/centered.rs).
Pro Fenster ist $s$ die Summe der Beträge der tatsächlich angekommenen
Amplituden einer Synapse. Wir messen $x=s/(1+s)$ und an einer auf das
Fensterende fortgeschriebenen Zellkopie $u=\operatorname{clip}_{[0,1]}(0{,}5+0{,}5V/\theta)$.
Die Spannung kann bereits zurückgesetzt sein. Beide Mittel haben 2 s
Zeitkonstante. Das erste Sample initialisiert sie ohne Lernstoß. Der
Zielmittelwert wird von allen Eingängen der Zelle geteilt. D und E–G
unterscheiden sich in der Glättung des zentrierten Produkts.

$$
e'=(1-\alpha)e+\alpha(x-\mu_x)(u-\mu_u),\quad
\alpha_D=1,\quad \alpha_E=1-\exp(-50/200).
$$

Für das feste Vorzeichen $p=\pm1$, die Gewichtsobergrenze $W=2$,
Schrittweite $\eta=0{,}01$ pro Probe und den Lernfaktor $M$ gilt die
[in Lean bewiesene Zerlegung](https://github.com/SirGator/NERVA_Math/blob/91ea2e4/research/validation/CenteredPlasticity.md)

$$
\Delta w=\eta M (W/2) p e'+\eta M |e'| (W/2-w).
$$

Der zweite Term zieht bei Evidenz zur Intervallmitte. Er bleibt auch
bei zwei entgegengesetzten Evidenzen aus demselben Ausgangszustand
erhalten. Eine zufällige Folge im rekurrenten Netz erfüllt diese
Symmetrie nicht automatisch. Auch der erste Term kann die Wirkung
des Kontakts auf seine eigene Zielzelle enthalten.

**Nachträgliche Gegenprobe.** Zwei frische Netze sahen unabhängig von
einer früheren STDP-Phase die ersten 1.000 Fenster derselben Aufzeichnung
(50 s, reale Replayzeiten 55,53 und 54,71 s). Nach Einbau der Messung
waren in allen 22 Wiederholungen Modell und zusätzlicher Lernzustand
bytegleich zu den jeweiligen ersten Läufen.

| Start | E · vorzeichenabhängig | E · Grenzen | E · gemessene Nettoänderung | Esym · Nettoänderung |
|---|---:|---:|---:|---:|
| 33025 | −5,738 | +25,682 | +19,943 | −3,791 |
| 33026 | −5,206 | +25,677 | +20,471 | −3,410 |

Die Spalten summieren über Sehkontakte und 1.000 Schritte. Die
Gesamtabweichung durch FP32-Rundung liegt je E-Lauf unter 0,0001.
Esym verwendet $\eta M p e'\min(w,W-w)$ und führt die Simulation
neu aus. Der erwartete Richtungswechsel trat zweimal ein. Da die
Folgezustände auseinanderlaufen, entspricht die Esym-Spalte keiner
bloßen Subtraktion. Beide Grenzen sind für Esym absorbierend. Eine
Verbindung mit dem Betrag null kann so nie wieder zulegen.

| Start | C · hell / Folge | E · hell / Folge | Esym · hell / Folge |
|---|---:|---:|---:|
| 33025 | 33 / 53 | 31 / 55 | 29 / 53 |
| 33026 | 27 / 50 | 29 / 52 | 26 / 53 |

Die Bewegungen der Gewichte sind reproduzierbar. Die Helligkeitsauslese
von E relativ zu C wechselt zwischen den Starts das Vorzeichen. Der
kleine Vorsprung bei der Folge ist nach zehn Minuten auf der älteren
Linie nicht zu sehen. Die Dauer und die Vorentwicklung unterscheiden
sich zwischen diesen Versuchen.

### Was verhindert die Erholung von einem Gewicht null?

Der [Regenerationsversuch](INTRINSIC_REVIVAL.md) trennt zwei Hindernisse.
Bei E mit leeren Lernspuren liefert eine Übertragung der Amplitude null
keine Abweichung vom Mittel. In Esym ist zusätzlich der symmetrische
Spielraum am Rand null. Ersetzt man bei E die Amplitudensumme durch die
lokale Zahl der eingetroffenen Ereignisse, übertragen in zwei späten
50-s-Fortsetzungen alle 293 bzw. 243 vorher stummen Sehkontakte wieder.
Bei Esym bleiben auch damit alle stumm. Die [Lean-Rechnung](https://github.com/SirGator/NERVA_Math/blob/bcf0bbe4fd17c6b0d65cc5545459117123a57212/research/validation/CenteredRecovery.md)
zeigt die Bedingungen für beide Sperren.

Ein akutes Stummschalten der reaktivierten Gruppe verändert 31 bzw. 27
der 48 Kernantworten, bei neu kalibrierter Auslese gehen ein bzw. zwei
Treffer verloren. Ein verlässlicher funktionaler Nutzen ist damit offen.
Die beiden Modellstände stammen aus derselben STDP-Vorgeschichte.

Auch bei [allen 999 zyklischen Verschiebungen](INTRINSIC_ALIGNMENT.md)
der bereits zentrierten Zielspannung bleibt am Ende jeder untersuchte
Betrag positiv. Die tatsächliche zeitliche Zuordnung ergibt in beiden
Verläufen die höchste Gewichtssumme. Ersetzt man die Gewichte akut
durch den Mittelwert je Kontakt aus den Verschiebungen und gleicht die
Gesamtsumme an, ändern sich acht bzw. vier der 48 Kernmuster. Die
Bildauslese weicht um höchstens einen Treffer ab.

## Welche Mechanismen tragen bei?

**Spuren und Modulation.** Nach zehn Minuten betrug die aufsummierte
absolute Bewegung der plastischen Gewichte in D 2.622,55, in E 1.274,66.
F speichert pro Zielzelle eine vorhandene chemische Spur mit
$c'=\exp(-50/400)c+n_{\mathrm{Spikes}}/32$. Die vorhandene
D2-artige Rezeptorantwort ergibt $M=1/(1+c')$. Nur die Gewichtsänderung
wird so moduliert. Mit einem mittleren Lernfaktor von 0,577 sinkt die
Bewegung auf 733,49. Ob eine räumliche Verteilung des Signals oder eine
Kopplung an selektive Konsolidierung nützt, bleibt offen.

Ein [konstanter Lernfaktor von 0,65](INTRINSIC_CHEMISTRY.md) erreicht in
den beiden frischen 50-s-Starts 93,8 % bzw. 92,5 % der Abnahme der
Gewichtsbewegung von E zu F. Bei der Helligkeitsauslese erreicht F
gegenüber dem konstanten Faktor sechs bzw. drei zusätzliche Treffer.
Gegenüber C sind es null bzw. einer. Im Folgetest wechselt das Vorzeichen
des Unterschieds zwischen F und konstantem Faktor.

**Erregung und Hemmung.** Bei E stieg die Summe erregender Kerngewichte
von 235,07 auf 518,57 und die der hemmenden von 92,39 auf 176,51.
Bei G verschwanden zwölf, bei H dreizehn erregende Kernkontakte. In
beiden Fällen gab es in diesen zehn Minuten keine Neubildungen. Die
ursprüngliche Referenz hatte 43 Neubildungen und 601 Abgänge. Der
Unterschied der Referenz zu G umfasst auch das Kurzzeitprofil. Ein
festes Verhältnis der Polaritäten wurde nicht vorgegeben.

**Kausalität.** Beim [Rücktausch einzelner Kontaktgewichte](INTRINSIC_LESIONS.md)
auf der sonst unveränderten E-Kopie erhöhte das neue Gewicht den Abstand
zur blockierten Antwort bei 21/24 stark veränderten Kontakten der Frühstarts.
Bei durchgehender Blockade über 1,6 s traf das auf 7/24 zu. Nach zehn
Minuten waren es 12/12 bzw. 10/12. Auch Kontrollen mit geringerem
Gewichtszuwachs hatten zum Teil stärkere Wirkung. Damit fehlt die
Grundlage, allein die Größe der Gewichtsänderung als lokalen Nutzen für
den Abbau zu verwenden. Die Verfahren messen eine Änderung der neuronalen
Antwort. Wann eine Unterdrückung nützlich ist, bleibt separat zu prüfen.

## Zeitliche Assoziation am Einzelkontakt

Im [Zweizellversuch](https://github.com/SirGator/NERVA/blob/4f0a83c/docs/research/centered-timing.md)
sahen beide Reihenfolgen gleich viele Impulse. Beim binären Versuch mit
5 ms Abstand trennten D und E die Reihenfolge in 0/25 Abrufpaaren.
Mit einer zusätzlichen Eingangsspur von 10 ms trennte Epre 20/25. Eine
Verlagerung derselben Spur auf die Zielseite drehte die Richtung um.
Paar-STDP erreichte mit Standardamplituden 25/25, mit den hundertfach
kleineren Sensory-Amplituden 0/25 und im feineren Raster 55/5.000.
Die Raster messen, bei welchen zusätzlichen unterschwelligen Strömen
ein einzelnes Ziel feuert. Ihre Punkte sind keine unabhängigen Versuche.

Eine zweite Prüfung hielt den Zielreiz während des Trainings unterschwellig.
Ohne Zielspikes blieben beide Paarregeln unverändert. Epre mit
lokal abgezogenem eigenem Spannungsbeitrag trennte bei 5 ms **14/25**,
bei 15 ms **6/25**. Mit der schwächeren Sensory-Normierung blieben
nur 71/5.000 und 27/5.000 im feinen Raster. Der Abzug setzt hier eine
additive passive Zelle, bekannte Leckzeit und einen kontrollierten Reset
voraus. In einem geschlossenen Schaltkreis kann sich nach der Entfernung
eines Kontakts bereits die nächste Entladung ändern.

### Zeitfenster und Lernfreigabe

Der [Lean-Beweis zur Eingangsspur](https://github.com/SirGator/NERVA_Math/blob/e4d0000c5f4b84649bd015f209d55b9d75a8f55f/research/validation/CenteredTiming.md)
sagt bei einem 5-ms-Takt, 10 ms Eingangs-, 200 ms Mittel- und
20 ms Evidenzzeitkonstante eine Grenze für **ein Paar aus Ruhe** voraus.
Bis 25 ms Abstand sind die Vorzeichen beim zweiten Impuls verschieden.
Ab 30 ms liegen beide unter null. Die Restspur ist dann kleiner als ihr
vorheriges lokales Mittel. Der [numerische Abgleich](https://github.com/SirGator/NERVA/blob/710f5d10045ce9ff533d7074ffb32e8bb641f268/docs/research/centered-lag.md)
ergab auf sieben Abständen höchstens 0,0000000064 absolute Abweichung
von der Formel.

Bei 25 ms ist die Vorlaufevidenz nach dem zweiten Impuls nur im ersten
von 64 Paaren positiv. Bei 30 ms beträgt die mittlere Gewichtsdifferenz
zwischen Vorlauf und Nachlauf nach 64 Paaren trotzdem +0,050599. Davon
entfallen +0,046385 auf Takte ohne neuen Impuls. Erlaubt man die
Gewichtsänderung nur beim zweiten Impuls, wird die Differenz −0,004412
bei identischer Evidenzfolge. Der Zeitpunkt der Lernfreigabe kann
demnach die Präferenz umkehren. Der Freigabezeitpunkt war in dieser
Gegenprobe extern festgelegt. Eine autonome chemische Freigabe mit
derselben Wirkung ist offen.

## Was wäre ein Fortschritt?

1. Den Schwellenvergleich vom ersten Bildpaar auf weitere Bilder und
   unabhängige Initialisierungen ausweiten. Vorhersagen aus ankommenden
   Strömen und Schwellenabstand mit Vorhersagen aus der Gesamtsumme
   auf getrennten Reizen vergleichen. Gleich
   verteilte Sehgewichte in B lassen immer noch 2.993 Impulse zu.
   Der Empfängerzustand muss also mitgeprüft werden.
2. Eine kausale Eingangsspur und die Abtrennung der passiven Eigenwirkung
   sind Kandidaten für kürzere Messintervalle. Die Schrittweite muss an
   die Abtastdauer angepasst werden. Im Hauptversuch fallen Ereignisse
   mit Abstand unter 50 ms oft in dasselbe Fenster. Die Reihenfolge
   fehlt dann in der synaptischen Amplitudensumme.
3. Vor einer eigenen reagierenden VM mit veränderter Regel brauchen wir
   belastbarere Transfer- und Erhaltstests auf unabhängigen Verläufen.
   Die bisherigen Vergleiche zeigen weder ein robustes Lernen neuer
   Handlungsketten noch selbständige Konsolidierung, Regeneration oder
   eine Lösung des einseitigen Abbaus. Eine höhere Aktivität rechtfertigt
   für sich allein keine Übernahme in Sensory oder Token.

## Kosten, Grenzen und Reproduktion

Der reine Filter benötigt zwei FP32-Werte pro Kontakt und ein
Spannungsmittel pro Ziel. Zusätzlich kosten unter anderem IDs, Zeitstempel,
chemische Spuren und die Zuordnung zu erneuerten Kontakten Speicher.
Der [Sensory-Versuch](../examples/intrinsic_line.rs) geht pro Fenster
über alle plastischen Kanten und verwendet geordnete Zustände je
Kontakt-ID. Der CPU-Pfad ist eine Forschungsimplementierung. Der
Framework-Build mit CUDA-Feature prüft die Kompilierbarkeit. Laufzeit,
numerische Gleichheit und Leistung dieser Dynamik auf CUDA sind offen.
Der eingefrorene Token-Pfad bleibt unverändert.

Die folgenden Befehle ab `research/` prüfen veröffentlichte Zahlen
ohne VM und persönliche Bilddaten. Sie können die Aufnahme selbst
nicht unabhängig rekonstruieren.

```sh
python3 -B -m observatory.intrinsic_evidence
python3 -B -m observatory.intrinsic_duration
python3 -B -m observatory.intrinsic_transfer
python3 -B -m unittest discover -s observatory -t .
```

Für eine neue Rechnung auf dem privaten Archiv werden die Git-Objekte
des Frameworks `2b5264e` und `4f2a8de` sowie die lokalen Cargo-Pakete
benötigt. `model.nvm` und `branch.bin` bleiben bei der Fortsetzung
zusammen. Eine geänderte ausführbare Datei wird beim Anschluss abgewiesen.
Den Lauf in einem neuen Verzeichnis beginnen. Die zusätzliche
Messung der Gewichtsanteile und Esym kamen nach dem ersten Replay hinzu.

```sh
root=../../.nerva-runs/free01
dest=target/intrinsic-reproduction
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_model.build --intrinsic-line --offline --test
python3 -B -m observatory.intrinsic_line "$root" "$dest"
python3 -B -m observatory.intrinsic_information "$root" "$dest" --build
for seed in 33025 33026
do
  python3 -B -m observatory.intrinsic_line "$root" "$dest-$seed" --seed "$seed"
  python3 -B -m observatory.intrinsic_information "$root" "$dest-$seed" --offset 1000
  python3 -B -m observatory.intrinsic_line "$root" "$dest-sym-$seed" --seed "$seed" --symmetric
  python3 -B -m observatory.intrinsic_information "$root" "$dest-sym-$seed" --offset 1000
done
```

Der [Stundenvergleich](intrinsic_followup.py) setzt die erste Zeitreihe
mit derselben ausführbaren Datei fort. Er verwendet ab dem letzten
gemeinsamen Gastcheckpoint den [separaten Abzweig](FREE01_RECOVERY.md).
Die erneute Auslese nach 30 und 60 Minuten verwendet dasselbe Panel.
Die Originalbilder aus Abschnitt 4 sind dann bereits in der Erfahrung
enthalten. Diese Messungen dürfen nicht als Transfer auf unbekannte Bilder
gewertet werden.

```sh
python3 -B -m observatory.intrinsic_followup "$root" "$dest" \
  --last-segment ../../.nerva-runs/free01-paired/guarded/segment-0001
```
