# LR-0074 · Was begrenzt die nutzbare Kapazität?

**Ergebnis vom 15. Dezember 2026.** Auf den zurückgehaltenen synthetischen
Reizen gewann die externe Zeitablesung bei 512 Zellen und Eingangsgrad 24
in zwei Serien rund 50 Prozentpunkte. Ein Gewinn war auch bei vollständig
eingefrorenen Netzen sichtbar. Der vorab festgelegte Größenfit scheiterte
an einem Zwischenwert. Die Versuche liefern keine ausreichende Mindestmasse
und keinen Beleg für lernbare Generalisierung.

[Plan](PLAN.md) · [Screening](prereg/screen.md) · [Bestätigungsregeln](prereg/confirm.md) ·
[Regionales Design](prereg/regions.md) · [Diagnose](prereg/diagnosis.md) ·
[Messdefinitionen](schemas/README.md) · [Reproduktion](README.md)

## 1. Referenz, Daten und Prüfgrenzen

E00 verwendet die drei in der [Abhängigkeitskarte](DEPENDENCIES.md)
festgehaltenen Commit-IDs. Vor dem Umbau und nach dem Umbau stimmten
alle 13 Referenztabellen von LR-0073 bytegenau. Der Vergleich umfasst
auch den bisherigen Beobachter, die Episode und die Doppelreize.
Bei ruhendem Cursor ergeben sich im Originalversuch 52, 123, 107 und 5
Treffer, bei bewegtem Cursor 30, 46, 81 und 0 für Verdichtung,
wiederholte Verzweigung ohne Gain, feste Rezeptoren und komplett
eingefrorene Gewichte. Jeweils zwölf Initialisierungen sehen dieselben
36 Bilder. Ein Vergleich dieser Zählwerte mit dem folgenden Protokoll
wäre wegen der geänderten Fenster, Bilder, Zielgruppen und Netze irreführend.

| Stufe | Bedingungen | Läufe | Entscheidungen |
|---|---:|---:|---:|
| Pilot E01–02 | 14 | 168 | 3.024 |
| Aktivitätskalibrierung | 16 | 64 | 1.152 |
| Plastizität und Geometrie | 32 | 384 | 6.912 |
| Faktorielle Matrix E06 | 36 | 432 | 7.776 |
| Einzelkontraste E02–05 | 42 | 504 | 9.072 |
| Bestätigung und Wiederholung E04, E12 | 16 | 1.024 | 18.432 |
| Regionen, Gedächtnis, Wachstum | 26 | 624 | 11.232 |
| Debian E08, E10 | 10 | 240 | 4.320 |
| Debian mit 128 Zielen, dasselbe Archiv | 4 | 96 | 1.728 |
| Nachprobe E04, E09 | 22 | 528 | 9.504 |
| **Summe** | **218** | **4.064** | **73.152** |

Zwei E00-Fortsetzungen und zwei Pilotwiederholungen kommen hinzu.
In der zweiten technischen Durchführung stimmten die Hashes aller
4.068 nativen Ergebnismengen, Spikejournale, Reize und Abläufe mit den
Erstläufen überein. Das portable Archiv enthält 381.360 Fenster,
einschließlich der diagnostischen Zweige. Die Messdaten enthalten bewusst
Wiederholungen identischer Bedingungen für Paarvergleiche. Eine über
alle Zeilen gemittelte Erfolgsquote wäre wissenschaftlich bedeutungslos.

Über die 4.064 Prozesse summierten sich 1.681,70 CPU-Sekunden und
1.705,19 Sekunden einzelner Prozesslaufzeiten. Letztere sind bei paralleler
Ausführung keine verstrichene Gesamtzeit. Der langsamste Prozess brauchte
3,50 s, der größte beobachtete RSS-Wert lag bei 295.056 KiB. Beim Replay
mit zusätzlicher Zustandsbilanz lagen die Maxima bei 4,54 s und 372.024 KiB.
Messung einschließlich Prozessstart, Forks und Ausgabe, ohne Aufnahme,
Kompilierung, separate Kalibriermessungen und statistische Nachbearbeitung.
Linux kann beim Prozessstart den Speicher des aufrufenden Prozesses
mitberücksichtigen. RSS ist kein isolierter Speicherbedarf pro Neuron.
Der technische Pilot erlaubte die Messung der Stufe 3072. Größere
Ausbaustufen, GPU und Echtzeitbetrieb wurden hier nicht geprüft.

## 2. Aufbau und Trennung der Rollen

* Der Reizgenerator wählt je Form 32 verschiedene Stellen eines 10 × 10
  Feldes und drei positive 8-Bit-Pegel je Stelle. Sechs unabhängige Formen
  pro Quelle. Die Ortskoordinaten variieren. Wahlweise wächst jeder
  belegte Ort zu einem p × p Block oder bleibt ein einzelner Pixel.
  Bei Ansicht 3 werden alle drei Pegel um 12 abgeschwächt. Ansicht 4
  addiert acht unabhängig vom Objekt platzierte RGB-Änderungen.
  Für p=1 fallen die beiden Größenbedingungen zusammen. Die synthetischen
  Muster werden rein algorithmisch ohne externe Bildvorlagen erzeugt.
* Das rekurrente Gewebe besitzt N Zellen in gleichem Volumen, davon
  32 mit Kopieimpulsen und gewöhnlich 64 mit Reizimpulsen. Die hintere
  Hälfte der IDs erhält keine externen Impulse und bleibt die feste
  Messpopulation. Sie enthält verschiedene Tiefen. Das ist eine
  Konstruktionsannahme. Die Rekrutierung dieser Zellen beweist keine
  selbstorganisierte anatomische Funktion.
* Reproduzierbare räumliche Initialisierung mit fünf Tiefenschwerpunkten
  und stetiger Streuung. Hemmende Polarität mit Wahrscheinlichkeit 0,2.
  Exakt d unterschiedliche Vorgänger pro Zelle, keine Selbstkante.
  Pro Kante in der Grundbedingung zu 50 % ein zufälliger Kandidat und
  sonst der nächste von acht Ziehungen. Identische Teilzufallsfolgen
  pro Zelle und Seed koppeln die Gruppen. Bei anderer Größe können
  Endpunkte, Polaritätsanteile, Distanzen und Messzellzahl wechseln.
* Schwelle 1, Anfangsgewicht 0,43, Membranzeit 4 ms, Spur 12 ms,
  Refraktärzeit 6 ms, Schwellenanpassung 0,08, Leitungszeit mindestens
  1 ms. Paar-STDP mit 2-ms-Zeitkonstanten, 3,5-ms-Fenster und
  Schritten +0,005 und −0,0056. Das Ruheexperiment betrifft den
  lokalen Abgleich der beiden Rezeptorregister. Zeitverlauf, Ressourcen
  und Spuren laufen auch bei eingefrorenen Gewichten weiter.
* Für jede Projektion wird der Kehrwert des Medians des Stroms am
  Rang Portzahl/4 aus Quellen 11–13 und Netzen 51,52 verwendet.
  Für Debian liefert das getrennte Archiv von LR-0073 die Kalibrierbilder.
  Die Dosis verändert sich damit zwischen einigen Bauarten. Der Vergleich
  ist keine Garantie gleicher Ladung. Die tatsächliche Ladung ist pro
  Fenster gespeichert.
* Lernfenster dauern 24 ms. Je Kopie acht Motorimpulse bei 1,1 ms,
  ein Bildimpuls bei 2,5 ms. Die normalen Blöcke A und B umfassen je
  zwei Formen, je zwei Ansichten und zwei Wiederholungen mit zwei
  Ruhefenstern dazwischen. Die Hauptbahn dauert 432 ms. Alle Prüfungen
  beginnen auf unabhängigen Kopien des jeweils aktuellen Zustands.
  Die sechs Referenzantworten sind getrennte Proben desselben Zustands.
  Vier Klassen wurden gepaart, zwei erstmals für die Messung gezeigt.
  Verglichen wird mit einem Beispiel pro Klasse. Dies ist ein Test der
  Ähnlichkeit unbekannter Ansichten. Semantisches Benennen, Planung
  und freies Handeln sind damit nicht geprüft.
* Primär die ersten 12 ms ab Bild, vier gleich lange Abschnitte,
  binäre Zell-Zeit-Paare, striktes Kosinusmaximum. Stille und
  Gleichstand sind Fehler. Sättigung bedeutet mindestens 90 % aktive
  Messzellen. Mehrere Leser verwenden dieselben Spikes. Labels,
  Ähnlichkeiten, Fehler und Modellparameter der Auswertung erreichen
  keine neuronale Lernregel. Die einzige Motorik ist eine vorgegebene
  Kopie, keine aus dem Ergebnis konstruierte Belohnung.
* Gekreuzte Stichprobe aus Netzen und Quellen. Für gepaarte Differenzen
  werden beide Achsen unabhängig mit Zurücklegen gezogen und die
  identischen Indexmengen auf beide Arme angewandt. 4.000 Ziehungen mit
  Seed 7406 für 95%-Perzentilintervalle. 500 Ziehungen für die bedingt
  ausgewählte Modellform. Diese Intervalle können insbesondere bei nur
  zwei Kalibrierquellen zu eng sein. Weitere Kontraste sind explorativ.

## 3. Wo gehen Unterscheidungen verloren?

Bei 512 Zellen und konstanter aktiver Adresszahl waren bei 320 × 200 und
640 × 400 jeweils 76/216 Entscheidungen richtig. Die hochskalierten
Blöcke ergaben 48 und 41 Treffer. Die Zahl veränderter Kanalwerte
über alle 216 Entscheidungen stieg von jeweils 22.464 auf 84.672
und 333.504. Die festen Reize behalten dabei auch ihre lokale Form.
Blockbildung verändert räumliche Nachbarschaft, Frequenz und Dosis.
Mit diesem Design lassen sich A und P im skalierten Teil nicht als
zwei unabhängige Ursachen schätzen.

Am problematischsten war die Kombination 1280 × 800, N=2048 mit
Blöcken. Innerhalb der Ansichten blieben über alle zwölf Läufe
216 verschiedene Eingaben und 216 verschiedene Stromvektoren, aber
nur 190 frühe Eingangsmuster und 40 Rasterantworten übrig. 210/216
Antworten blieben stumm. Alle 1024 Messzellen waren bei jedem Netz
strukturell erreichbar. Eine korrekt erfasste Änderung kann damit
bereits bei der Schwelle oder auf einem späteren Weg verloren gehen.

| N bei 320 × 200 | d=16 | Gesamtbudget 8192 Kontakte | d=N/64 | Unabhängig, 64 Ziele | Unabhängig, N/4 Ziele |
|---:|---:|---:|---:|---:|---:|
| 256 | 98 | 131 | 0 | 31 | 31 |
| 512 | 48 | 48 | 0 | 37 | 42 |
| 1024 | 6 | 0 | 6 | 7 | 30 |
| 2048 | 0 | 0 | 7 | 0 | 40 |

Jede Zahl hat den Nenner 216. Die ersten drei Spalten verwenden
wiederholte Verzweigung. Bei 2048 und N/4 unabhängig verzweigten
Zielen waren alle Antworten gesättigt, bei 64 Zielen 182 stumm.
Am breiten Eingang gab es keine exakten Codekollisionen innerhalb der
Ansichten und dennoch nur 40 richtige Zuordnungen. Die mittlere
Participation Ratio lag dort bei 13,16. Hohe Diversität der Codes
allein erklärt keine robuste Wiedererkennung.

Bei N=512 ergaben ausschließlich lokale Kandidaten 70, zufällige 1,
Kacheln 20 und verschachtelte Kacheln 9 Treffer. Gleichmäßige zusätzliche
Laufzeitstreuung zwischen 0 und 1 bzw. 3 ms reduzierte die 48 Treffer
auf 28 bzw. 3. Gleiche Dichte wurde ergänzend durch Skalierung der
Koordinaten mit der Kubikwurzel des Größenverhältnisses geprüft.
Distanz beeinflusst die Projektion und die Wahl naher Endpunkte.
Die Kantenlaufzeit bleibt hier separat parametriert.

**Kontrollproblem.** Bei 256 Zellen und konstantem A ergaben volle
Plastizität, nur Gewebe, nur Rezeptoren und eingefrorene Synapsen
145, 138, 116 und 117 Treffer. Die auf anderen Quellen angepasste
eingefrorene Variante hatte später eine um
21,7 Prozentpunkte niedrigere Belegung als die Referenz. Ihre Sättigung lag um
25,9 Punkte niedriger. Bei unabhängigen Zweigen derselben Größe
scheiterte bereits die Kalibrierung trotz später geringer Differenz.
In den weitgehend stummen Armen gelang der Abgleich ohne klaren
Leistungsgewinn. Die aktivitätsangepassten Arme erlauben hier keine
allgemeine Aussage über den Beitrag des Lernens.

## 4. Vorab festgelegte Kontraste und Vorhersage

| E04 bei Grad 24 | 4 Abschnitte | Zellmenge | Differenz und 95%-Intervall | Sättigung |
|---|---:|---:|---:|---:|
| Netze 201–216, Quellen 31–34 | 734/1152 | 143/1152 | +51,30 [39,58, 61,37] Pp. | 941/1152 |
| Netze 301–316, Quellen 41–44 | 751/1152 | 198/1152 | +48,00 [34,90, 60,68] Pp. | 844/1152 |

Die Auswertung erfüllt in beiden Serien den vorab bestimmten Mindestvorteil
von 15 Prozentpunkten und eine positive untere Intervallgrenze. Da das
Raster auf denselben Spikefolgen berechnet wird, sind Antwortdauer,
Stille, Aktivität und Sättigung innerhalb jedes Vergleichs exakt gleich.
Die Sättigung erklärt, warum eine reine Zellmenge wenig unterscheiden
kann. Eine interne Nutzung der zeitlichen Unterschiede bleibt offen.

Die nachfolgende Kontrolle mit acht weiteren Netzen und drei Quellen
ergab für vier Abschnitte gegenüber einem 269 gegen 56 Treffer mit
Plastizität, 286 gegen 134 bei eingefrorenen Gewichten, je 432.
Die Differenz plastisch minus eingefroren für vier Abschnitte lag bei
−3,94 Prozentpunkten [−12,50, 4,63]. Die Sättigung unterschied sich
dabei um 22,45 Prozentpunkte. Die zeitliche Information ist auch ohne
Gewichtsänderung auslesbar.

**E06.** Die Leistungsfläche basiert auf 36 Konfigurationen und
denselben sechs Netzen und zwei Quellen je Punkt. Die Matrix kombiniert
drei Raster, vier Größen und drei Eingangsgrade. Zwei Auslesearten
geben 72 gepaarte Zellen des faktoriellen Designs. Jeweils vollständige
N-Stufen wurden bei der Modellauswahl zurückgehalten. Für konstantes
Modell, linearen Logit und quadratischen Logit mit Wechselwirkungen
betrugen die mittleren quadratischen Validierungsfehler 0,07135,
0,00708 und 0,02708. Die Ridge-Strafe von 0,1 wirkt allein in der
externen Schätzung auf die Koeffizienten außer dem Achsenabschnitt.

Gewählt wurde folgende explorative Funktion. p skaliert beide
Bildachsen. Eine Verdopplung von p vervierfacht P.

```text
logit(Trefferanteil) =
   −1,4788 − 0,3781 log₂(p/2) − 1,2191 log₂(N/512) + 2,0701 log₂(d/16)
```

Die bedingten 95%-Intervalle in derselben Reihenfolge sind
[−1,892, −1,179], [−0,575, −0,139], [−1,387, −1,105] und
[1,924, 2,274]. Das sind Regressionskoeffizienten einer Leistungsfläche.
Sie sind keine Elastizitäten einer identifizierten Mindestmasse. Die
[gesperrten Prognosen](prereg/forecasts.json) enthalten auch Aktivität,
Latenz, Codes, Erwerb und Prozesskosten. Die A- und B-Erfolge in der
Fitmatrix waren konstant null. Retention bleibt ohne Nenner offen.

| E12 · vorab zurückgehalten, p=2, d=16 | Prognose | Erster Test | Wiederholung |
|---|---:|---:|---:|
| N=768 | 10,05 % | 21,44 % | 15,45 % |
| N=3072 | 0,97 % | 0,52 % | 1,39 % |

Der maximale absolute Prognosefehler von **11,39 Prozentpunkten**
verfehlt die Grenze von 10. Das gesamte Kriterium ist gescheitert.
Der mittlere absolute Fehler von 4,42 Punkten verdeckt dieses Problem.
Bei 3072 Zellen waren 1056 und 1125 der jeweils 1152 Reaktionen stumm.
Die geringe Trefferquote war in diesem Bereich leicht zu prognostizieren.
Bei p=3 und N=768 wurden 14,58 % und 13,37 % gegenüber 8,22 % erwartetem
Anteil beobachtet. Andere Verzweigung und veränderte Leitung sind in
[den Einzelprognosen](results/predictions.csv) separat ausgewiesen.

Die gemeinsame Zulassung fordert mindestens 50 % Treffer, maximal je
10 % Stille und Sättigung, 90%-Latenz ≤ 10 ms, mindestens je 50 %
A- und B-Erfolg und 75 % Erhalt der A-Identitäten sowie die festgelegten
Budgets. **Kein Punkt genügt.** Eine deskriptive Pareto-Front über
Treffer, Zell- und Kontaktzahl und Latenz enthält je Raster die drei
256er-Konfigurationen. Diese Front erfüllt die Gesamtanforderungen nicht.
Weder der Bereich oberhalb 3072 noch alternativer Kontaktaufbau ist
ausgeschlossen. Es gibt keine belastbare Massenpotenz oder regionale
Substitutionsrate.

## 5. Räumliche Eingriffe und lokale Entwicklung

**E07.** Jede Zelle verteilt eine Masse von eins auf die beiden
benachbarten Tiefenstützstellen −0,8, −0,4, 0, 0,4 und 0,8. Außerhalb
der äußeren Stützstellen liegt die gesamte Masse am nächsten Rand.
Für Kanten zählt das Produkt der beiden Endpunktgewichte. Die fünf
Koordinaten sind ein externes Messraster. Die reine Lage rechtfertigt
keine funktionale Benennung.

Bei 512 Zellen wurden jeweils 32 gewöhnlich verteilte Positionen
an einem der fünf Schwerpunkte initialisiert. Im zweiten Feld stieg
die mittlere Masse so von 89,5 auf 107,9. Für die Bedingung mit 640
Zellen wurden jeweils 128 Positionen dem regulären Schema, dem
Schwerpunkt −0,4 oder dem Schwerpunkt +0,4 zugeordnet. Dies ist eine
Neugenerierung bei gleicher Zellzahl innerhalb des Vergleichs.
Die Eingangskontakte bleiben in allen drei Armen identisch konfiguriert.

| N=640, acht Netze × drei Quellen | Masse im zweiten Feld | Kontakte vom ersten zum zweiten Feld | Treffer / 432 | Stille / 432 |
|---|---:|---:|---:|---:|
| Regulär | 114,5 | 561 | 95 | 178 |
| Mehr bei −0,4 | 187,9 | 797 | 71 | 184 |
| Mehr bei +0,4 | 89,4 | 393 | 70 | 221 |

Die Differenz zwischen den gezielten Varianten beträgt +0,23
Prozentpunkte [−6,94, 8,33]. Der Unterschied der Stille von 8,56
Punkten verfehlt bereits die Aktivitätstoleranz. Mehr Kontakte in der
gemessenen Richtung liefern keine nachgewiesene funktionale Verbesserung.

**E08.** Vollständige Zustandsfingerabdrücke vor jedem Paar aus
absteigender und lokaler Unterbrechung stimmten überein. Pro Zustand
werden absteigende Kanten mit noch unbenutzten lokalen Kanten am
selben Ziel und bei gleicher Quellpolarität gepaart. Die Auswahl
minimiert nacheinander Abweichungen der Quellspikes, Verzögerung und
Gewichtsstärke. Durchtrennte Kontakte und bereits geplante Ankünfte
werden gemeinsam ausgeschaltet.

| Summe über 24 Debian-Läufe | Absteigend | Lokale Kontrolle |
|---|---:|---:|
| Unterbrochene Kontakte | 29.496 | 29.496 |
| Davon hemmend | 4.152 | 4.152 |
| Laufzeitsumme in µs | 29.496.000 | 29.496.000 |
| Gewichtssumme | 12.688,68 | 12.686,34 |
| Bisherige Quellspikes, je Kante gezählt | 16.275 | 17.197 |
| Strikte Treffer / 432 | 84 | 76 |

Die Quellaktivität blieb ungleich. Die Trefferdifferenz von 1,85
Punkten [−2,08, 7,87] isoliert keine spezifische Rückwegfunktion.
Nur 20 der 48 isolierten Partnerpaare waren im Referenzarm überhaupt
beide aktiv und verschieden. Kein Paar erfüllte das strikte Kriterium
aus richtiger beidseitiger Auswahl, umgekehrter Zuordnung nach
vertauschter Begleitung, fehlender Erklärung durch die alleinige
Kopie und fehlendem Wechsel ohne Paarung. Der optionale vorhandene
Gain erreichte 85 statt 84 Treffer bei 154 statt 102 stillen Antworten.
Ein zusätzlicher adaptiver Relay-Mechanismus bleibt ungetestet.

**E11.** Zwischen A und B war genau ein Aufwuchs möglich. Die Zelle
speichert die Anzahl aufeinanderfolgender Lernfenster mit wenigstens
einer Entladung. Nach zwei Fenstern kann sie eine lokale Ressource
einsetzen. Eine zufällige Reihenfolge teilt maximal acht Plätze zu.
Der Ort einer neuen Zelle liegt pro Achse höchstens 0,04 Raumlängen
vom Elternort entfernt. Je acht nächstgelegene alte Zellen erhalten
reziproke Verbindungen. Auslese weiterhin ausschließlich an den
ursprünglich gemessenen Zellen. Identische Zustände vor dem Eingriff,
in allen 24 Paarungen genau acht Zellen und 128 Kontakte zusätzlich.

Ohne Wachstum und bei zufälliger Platzierung gab es je 164 Treffer,
mit vorgegebenen Eltern 165, mit aktiven Eltern 174 von 432.
Gegenüber Zufall betrug der Vorteil +2,31 Punkte [−2,78, 7,87],
gegenüber den festgelegten Eltern +2,08 [−2,78, 7,64]. Das Intervall
schließt auch schlechtere Leistung ein. Ohne vorab definierte
Nichtunterlegenheitsgrenze ist Gleichwertigkeit offen. Die Regel
misst allein Aktivität, keine lokale Selektivität. Wegen des einmaligen
Termins und der in allen Läufen ausgeschöpften Zuteilung sind weder
ein stabiler Wachstumspfad noch Bedarfsregulation nachgewiesen.

## 6. Erwerb, Interferenz und Übertragung auf Debian

**E09.** Die reine Handlungskopie wird auf eigene Zustandskopien gegeben.
Das frühe Signal wird an den Eingangsstellen zwischen 1,1 und 2,1 ms
einschließlich gemessen. Referenz ist die Zellmenge zum Zeitpunkt des
separaten Bildimpulses. Vier Alternativen, dieselbe strikte Entscheidungsregel.
Die Eingangsstellen sind eigene Zellen und erhalten keine direkten
Kopieimpulse. Bei der üblichen Mindestleitung von 1 ms bleibt innerhalb
dieser Probe nur eine Kante. Das ist eine Einschränkung des Experiments.

Nach A blieben alle 96 solchen Probeantworten der regionalen Referenz
stumm. Das galt auch bei Anfangsgewicht 0,56. Eine oder sechs
Wiederholungen, längere Ruhe, ausgelassener Registerabgleich, andere
Reihenfolge und vertauschte Paarung erbrachten keinen frühen Erwerb.
Bei Gewicht 1 wurden 18/96 Kopieproben bei Grad 16 und 51/96 bei Grad 32
aktiv. In beiden plastischen Varianten waren sämtliche 432 visuellen
Prüfungen gesättigt. Über die gesamte Studie waren alle **24** nach A
richtig zugeordneten A-Fälle schon vor A richtig. Identische Fälle in
verschiedenen Kontrollarmen zählen dabei wiederholt. Es liegt kein
neu erworbener A-Fall für die Prüfung von Interferenz vor.
Die scheinbar hohe Schnittmenge der seltenen vorher richtigen Fälle
ist kein Nachweis für das Behalten neu erworbener Fähigkeiten.

**E10.** Auf einer privaten Offline-Kopie der Debian-Entwicklungsumgebung
wurden über Xfce und die emulierte Tastatur vier frische Serien mit je
sechs unterschiedlichen Zeichen aufgenommen. Gleiche Anzahl Leerzeichen
und Buchstaben hält die Cursorposition eines Bildpaares gleich.
Die Ansichten sind Grundstellung, Zoom, Verschiebung, verschobene andere
Schrift mit Zoom sowie verschobene Fettschrift. Die letzte Variante muss
als gemeinsame Änderung betrachtet werden. Der Cursor bewegt sich
in den LR-0073-Kontrollen. Die neue Serie verwendet keine getrennte
Manipulation eines bewegten Cursors.

Die 144 Bildpaare umfassen 120 Einzelansichten sowie 24 Doppel- und
Partneransichten. Die 24 Zeichen verteilen sich auf die Quellen 71–74.
Das Labor speichert vollständige Bilder und kodiert die Änderungen
im nativen Versuch vor jeder Projektion. Aufnahmebezeichnungen dienen
ausschließlich der Reihenfolge und externen Auswertung. Der laufende
Dauergast blieb aktiv. Das neuronale Experiment verwendet Replay der
Aufnahmen, keine autonome Bedienung des Gasts.

| Arm | Treffer / 432 | Verschoben / 144 | Andere Schrift und Zoom / 144 | Fettdruck / 144 | Still | Gesättigt |
|---|---:|---:|---:|---:|---:|---:|
| Bisherige Verdichtung, 128 Ziele | 214 | 132 | 41 | 41 | 18 | 24 |
| Wiederholte Zweige, 64 Ziele | 84 | 41 | 25 | 18 | 102 | 0 |
| Gleiche Projektion eingefroren | 76 | 36 | 22 | 18 | 113 | 0 |
| Wiederholte Zweige, 128 Ziele | 230 | 137 | 48 | 45 | 0 | 346 |
| Breite Variante eingefroren | 245 | 144 | 52 | 49 | 0 | 271 |

Die Breitenkontrolle war eine nachträgliche Diagnose am selben Archiv.
Gegenüber der alten Verdichtung betrug der Vorteil bei voller Plastizität
+3,70 Prozentpunkte [−5,8, 13,4]. Die starke Änderung der Sättigung
verhindert die Zuordnung zu einem Lernmechanismus. Bei 64 Zielen lagen
für die zwei ungepaarten Zeichen 41/144 Treffer vor, für die vier
gepaarten 43/288. Die Bildähnlichkeit mit einem separaten Referenzbild
lässt keine Aussage über semantische Kategorien zu. Gezielte
Vergrößerung bei −0,4 gegen +0,4 ergab 32 gegen 50 von 432,
Differenz −4,17 Punkte [−15,74, 4,63].

## 7. Entscheidung und Grenzen

Die nächste Untersuchung prüft [zeitliche Erreichbarkeit vor dem Bild](prereg/next.md).
Eine größere Population allein löst das Messproblem eines zu kurzen
Vorhersagefensters nicht. Die Ergebnisse begründen einen Test des
Zusammenwirkens von Zeit, Stärke und inhibitorischer Konkurrenz.
Eine zusätzliche feste Schnittstelle oder ein Verhältnis zwischen
Regionen wurde aus den Daten nicht abgeleitet.

Offen bleiben insbesondere kontinuierliche Belastung über längere
Zeiträume, eigenständige Handlungen bei unbekannten Aufgaben, mehrere
Wachstums- und Abbauzyklen, echte kausale Beiträge alternativer Pfade,
größere Netze und eine statistisch abgesicherte zulässige Grenzfläche.
Die mathematischen Beweise beschreiben reduzierte Modelle. Eine
Verifikation der CPU-Dynamik, biologische Gleichwertigkeit oder
wissenschaftliche Neuheit ist damit nicht verbunden.
