# LR-0073 · Sensorische Wahrnehmung und lokale Regulation

**Die räumliche Vorstruktur trägt die frühe Wiedererkennung.** Eine
wiederholte Verteilung der Zielkontakte verbessert den Transfer zwischen
Positionen bereits bei festen Synapsen. Aktives Lernen kann deutliche
Antworten in weiter entfernten Zellen ermöglichen. Ob die zusätzliche
Regulation dabei hilft, hängt vom Eingang ab. Ein verlässlicher Vorteil
bei bewegtem Cursor oder eine erlernte Auswahl zwischen zwei Zeichen ließ
sich nicht zeigen. Der [bisherige Beobachter](../generalization/README.md)
bleibt als Vergleich erhalten.

[Versuchsplan und zeitliche Reihenfolge](PLAN.md) ·
[Gesamttabelle](results/summary.csv) · [Natives Experiment](../examples/sensory_field.rs) ·
[Wiederholung](verify.sh)

## Befund am Ende der Versuchsreihe

Für jeden der zwölf neuen Startwerte 821–832 werden vier unbekannte
Darstellungen mit je neun Zeichen geprüft. Die 432 Entscheidungen jeder
Spalte beruhen auf **denselben 36 Testbildern**. Die beiden Bildarchive
wurden bereits in den vorausgegangenen Versuchen analysiert. Unabhängig
sind hier die neuen Netzinitialisierungen. Jede Zahl gibt die strikten
Treffer unter 432 Versuchen in den 192 Zellen ohne direkte Bild- oder
Handlungselektroden an.

| Eingang und Gewebe | Cursor bleibt stehen | Cursor bewegt sich |
|---|---:|---:|
| Bisherige Verdichtung | 52 | 30 |
| RGB mit unabhängigen Zielen und Regulation | 33 | 32 |
| Wiederholte Verzweigung mit Regulation | 48 | 44 |
| Wiederholte Verzweigung ohne Zusatzregel | **123** | 46 |
| Dieselbe Variante mit festen Rezeptorgewichten und plastischem Gewebe | 107 | **81** |
| Dieselbe Variante mit allen Gewichten eingefroren | 5 | 0 |

![Frühe und späte Zuordnung über zwölf gepaarte Startwerte](results/transfer.png)

Mit ruhendem Cursor gewinnt die wiederholte Verzweigung ohne Zusatzregel
gegenüber der regulierten Version bei allen zwölf Startwerten. 69 der 123
Treffer entfallen auf die reine Verschiebung. Bei den drei übrigen
Darstellungen sind es zusammen 54 von 324. Von den unbekannten Zeichen
über alle vier Testansichten werden 40 von 144 zugeordnet. Beim bewegten
Cursor gewinnt dieselbe Variante nur fünfmal, verliert fünfmal und liegt
zweimal gleichauf. Mit festen Rezeptorgewichten liegt sie hier in zehn von
zwölf Vergleichen vor der vollplastischen Variante, bei zwei Gleichständen.

**Ein wichtiger Unterschied betrifft Stille.** Bei ruhendem Cursor bleibt
der vollständig eingefrorene Vergleich ohne Zusatzregel 366 von 432 Mal
stumm, der aktive einmal. 100 aktive Antworten rekrutieren mindestens
173 der 192 Zellen. Ein Vorsprung gegenüber dem eingefrorenen Netz kann
zum Teil durch die Verfügbarkeit einer Antwort entstehen. Die Daten
reichen für keinen Nachweis einer erlernten abstrakten Klasse. Eine
Kontrolle mit vergleichbarer Aktivität ist die nächste Prüfung.

## Was die VM tatsächlich liefert

Grundlage war ein eigener netzloser Zweig des dauerhaften Debian-Labors
mit dem Zustand `terminalH120x8`. Der laufende Entwicklungsdienst blieb
unberührt. Tastatur und Maus wurden physisch über QEMU bedient. Der
sensorische Eingang stammt aus vollständigen Bildpaaren mit 1280 × 800
RGB-Pixeln. Es gab keinen Zugriff auf Terminaltext oder Zeichenkoordinaten.
Die Buchstaben wurden nicht als Shell-Befehle abgeschickt.

* [Erste Aufnahme](results/stimuli.json.gz) mit 70 Bildpaaren. Nach dem
  Anschlag verändert sich auch die Position des Blockcursors.
* [Zweite Aufnahme](results/still.json.gz) mit weiteren 70 Paaren. Ein
  Leerzeichen gleicher Breite im Vergleichsbild hält die Position des
  Cursors konstant. Das ist eine Veränderung des Versuchsaufbaus.
* In beiden Serien jeweils sieben unveränderte Warteproben, pro Ansicht
  neun verschiedene Tasteneffekte und Rückkehr zum Ausgangsbild nach
  Löschen. In der Grundansicht veränderten sich 369–379 bzw. 38–79 Pixel.
  Bei reiner Verschiebung sind die neun Differenzmuster nach Abzug der
  Verschiebung in beiden Serien exakt gleich. Diese Ortsprüfung erfolgt
  ausschließlich nach der Aufnahme.
* [Doppelreize](results/pairs.json.gz) mit 36 weiteren Bildpaaren und
  [fortlaufende Episode](results/episode.json.gz) mit 114 Übergängen.
  Rohbilder, Video, Zeitprotokoll und vollständige Spikeverläufe bleiben
  lokal im Messarchiv `DebianEntwicklung/Sensorik-01`. Die komprimierten
  Archive enthalten adressierte Änderungen und die erforderlichen alten
  Eingabecodes. Ohne Anfangsbild kann daraus kein vollständiger Desktop
  rekonstruiert werden.

Die Trainingsansichten sind Grundansicht, einmaliger Zoom und geänderte
Schrift. In allen vier Testansichten ist das Fenster versetzt. Bei
`move` bleibt die Darstellung sonst gleich, bei `zoom2` kommt zweifacher
Zoom hinzu, bei `joint` ein anderer Font und einfacher Zoom, bei `bold`
ein fetter Schriftschnitt. Deshalb isoliert nur `move` einen einzelnen
Faktor. Kein neues Bild liefert ein Trainingslabel. Die sechs gepaarten
Zeichen sind `im`, `cx`, `wg`. Die Zeichen `hry` tauchen erst in der
abschließenden visuellen Prüfung auf. Für sie gibt es eine Referenz der
Grundansicht zur externen Auswertung. Geprüft wird Ähnlichkeit, keine
Benennung aus dem Gedächtnis.

## Mechanismen im Rust-Kern

1. **Sensorische Grenze.** Ein Zustand pro RGB-Adresse hält den letzten
   Pegel. Jede Änderung wird mit Vorzeichen und Ort übermittelt. Ein
   zweiter Zustand rekonstruiert das Folgebild vor der Projektion bytegenau.
   Die erste Aufnahme dient zur Adaptation. Das nachfolgende Gewebe erhält
   nur die zeitliche Differenz. Zwischen den Aufnahmen liegende Ereignisse
   bleiben unbekannt. Die Simulationszeiten sind kontrollierte Versuchszeiten.
2. **Lokale Rezeptorfelder.** Ein- und Ausschaltkontakte je Farbe mit Radien
   eins und drei überlappen sich. Vier gleichpolige Nachbarn hemmen den
   Zentralreiz anteilig. Selbst eine einzelne Farbstufe löst Strom aus.
   Der Grundversuch verteilt die Kontakte unabhängig auf 128 Zellen.
   `wide` verwendet 256. Die spätere Verzweigungsprüfung trennt die
   räumliche Anordnung von der Lernregel.
3. **Zwei Geschwindigkeiten.** Ein aktiver Kontakt verschiebt bei
   postsynaptischer Entladung innerhalb von 4 ms sein schnelles Gewicht
   in Richtung 1,5, sonst in Richtung 0,5. Der Schritt beträgt 0,09
   mal Voraktivität mal Abstand. Das langsame Gewicht folgt mit 0,012.
   In Ruhe bewegt sich erst das langsame Register um ein Achtel, dann
   das schnelle um ein Sechzehntel aufeinander zu. Die Mischung 3 zu 1
   wird lokal übertragen. Die Register sind ein Modell unterschiedlicher
   Zeitkonstanten. Einen Austausch episodischer Erinnerungen zwischen
   spezialisierten Regionen haben wir damit nicht nachgewiesen.
4. **Ein Gewebe.** 512 Zellen in vier räumlich angeordneten Populationen
   mit jeweils 16 Eingängen, zwei überlappenden Ressourcenfeldern, lokaler
   zeitabhängiger Plastizität und radialer Ersetzung von Kontakten.
   Richtung und Reichweite gehen aus der gewöhnlichen Verschaltung hervor.
   Die vier Populationen legen Ausgangseigenschaften fest. Die Lernrate
   ist für die Gruppe um z = −1 erhöht. Die räumliche Modulation ist stetig,
   die gewählten anfänglichen Lernraten sind gruppenweise konstant.
5. **Thalamisch inspirierte Zusatzregel.** Ein Gaußfeld mit Zentrum
   z = −0,8 und Breite 1,7 skaliert positive Ströme vor der Integration.
   Mit Feldstärke w, normierter vorheriger Spannung v und Aktivitätsspur t
   gilt `(1 + 0,65 w v) / (1 + 1,6 w t)`. Negative Ströme bleiben erhalten.
   Die Feldform ist vorgegeben. Die entscheidenden Zustände und Verbindungen
   entwickeln sich im Gewebe. Rücklaufende Aktivität verwendet dieselben
   Synapsen und dieselbe Ereignisverarbeitung wie alle anderen Signale.
   Keine Region erhält einen externen Relevanzwert. Eine Cortical- oder
   Thalamusfunktion wird aus der Lage allein nicht abgeleitet.

Lokale Modulation, Hemmung, Refraktärzeiten und Konkurrenz um begrenzte
Verbindungen sind verschiedene Eingriffe. Auch bei deaktivierter
Zusatzregel bleiben die übrigen Mechanismen erhalten. Das unverdichtete
Bild hat 1.024.000 Rezeptororte. Nur 512 Zellen bilden anfänglich das
rekurrente Spikegewebe. Dieser Versuch erlaubt keine Aussage über den
Bedarf an Millionen Zellen. Große flächige Reizänderungen können bei
expliziter Verzweigung erheblich mehr Arbeitsspeicher benötigen.

## Durchführung und Kriterien

Die [Kalibrierung](inputs.py) verwendet nur drei gesonderte Startwerte
731–733 und die sechs gepaarten Zeichen in den drei Trainingsansichten.
Eine einzige feste Dosis pro Aufnahme und Bauart setzt den Median des
24.-stärksten Endpunktstroms auf die anfängliche Schwelle. Der Maßstab
stammt aus der alten Verdichtung auf höchstens 24 aktive Elektroden,
deren Einzelimpuls 1,6 beträgt. Der Versuch gleicht weder die Gesamtladung
noch die Zellenzahl nach Integration an. Es gibt keine Normierung einzelner
Bilder und keine Anpassung aus den Trefferzahlen.

Die [Hauptserie](study.py) beginnt mit sechs Fenstern zufälliger, äußerer
Anregung und zwei unbegleiteten Bildern der ersten Gruppe. Danach laufen
A, B und C mit je 18 Paarungen und drei Pausen im selben Zustand. Ein
Fenster umfasst 64 ms mit drei Wiederholungen im Abstand von 20 ms.
Die motorische Kopie beginnt bei 1,1 ms, der Bildreiz bei 2,5 ms. Die
Lernspur der Rezeptoren wird einmal pro Fenster am ersten Reiz ausgewertet.
Zwischen den Lernblöcken sind die Kontakte für die Abrufmessung fest.
Die dynamischen Zustände laufen weiter. Die Prüfsumme über Zellkennung,
Tiefe, Polarität, synaptische Endpunkte, Gewichte, Freigaben und beide
Rezeptorregister erfasst keine vollständigen dynamischen Zustände.
Eine Reihenfolgewirkung zwischen Proben ist daher möglich.
Frühe Proben zeigen auch spätere
Paarungszeichen einzeln ohne Lernschritt. Die strikte Neuheitskontrolle
bezieht sich auf `hry`.

* Die primäre visuelle Messung verwendet die Menge aktiver Zellen 320–511
  ab 2,5 bis unter 16 ms. Ein striktes Maximum der Kosinusähnlichkeit
  zur passenden Grundansicht unter neun Kandidaten zählt als Treffer.
  Stille und Gleichstände scheitern. Die früheste Messung berücksichtigt
  Zielzellen genau bei ihrer jeweiligen Ankunft. Die Auswertung hat keinen
  Rückkanal zum Gewebe.
* Die Vorhersage vergleicht eine reine motorische Kopie mit den sechs
  separat erfassten frühen Bildantworten der jeweiligen Phase. Das kurze
  Fenster enthält den ersten möglichen Ankunftszeitpunkt 2,1 ms, das
  lange endet vor 16 ms. Bei der ersten Auswertung war der Rand 2,1 ms
  versehentlich ausgeschlossen. Die Berichtigung änderte ausschließlich
  die Auswertung. Alle 208 ursprünglichen Spikeprotokolle der Hauptserie
  wurden nach der Berichtigung bytegleich wiederholt.
* Eine spezialisierte Zelle darf je Ansicht genau ein Zeichen beantworten
  und muss dieses Zeichen in allen fünf gemessenen Ansichten beibehalten.
  Der Test ist streng. Verteilte oder schwächer selektive Muster können
  bestehen, obwohl keine einzelne Zelle dieses Kriterium erfüllt.

## Befunde in der Reihenfolge der Prüfung

### 1 · Unabhängige Ziele und Lernkontrollen

[16 Startwerte 741–756, 13 Varianten](results/main.csv). Bei bewegtem Cursor
erreicht die regulierte RGB-Projektion 64 von 576 frühen und 50 späten
Zuordnungen. Die alte Verdichtung erreicht 268 und 42, mit Zusatzregel
282 und 52. RGB ohne Zusatzregel erreicht 66 und 43. Die Regulation
senkt unter RGB die Zahl fast vollständig aktiver Antworten von 244 auf
133, erhöht aber die Stille von 1 auf 131. Eine breitere Projektion ergibt
39 späte Treffer. Beim Anfügen von 64 Zellen nach A gibt es deutliche
Aktivität in der Erweiterung und 40 Treffer in den ursprünglichen fernen
Zellen. Diese beiden Eingriffe lösen die Übertragung nicht zuverlässig.

Nach A sind in der regulierten Bedingung 3 von 32 frühen Zuordnungen
korrekt, davon bleibt eine nach C erhalten. Mit Lernstopp nach A bleiben
alle drei erhalten. Ohne Konsolidierung bleibt eine von vier erhalten.
Nach C werden mit Regulation 6 von 96 frühen und 8 von 96 längeren
Zuordnungen erreicht. Die alte Verdichtung erzielt 19 und 18. In den
Ruhefenstern der Hauptserie entstehen keine Spikes. Einzelne andere
Serien zeigen Nachaktivität, die ohne Identitätskontrolle kein Beleg für
Wiedererleben ist. Kein RGB-Arm erreichte alle sechs Zuordnungen früh
nach dem jeweiligen Erwerb und am Ende. Einzelne Gewebe mit der bisherigen
Verdichtung erfüllten das Kriterium in den Folgeserien.

Die [frühere kompetitive Auswertung](observer.py) arbeitet direkt auf
den verdichteten Sensorcodes. Bei bewegtem Cursor erzielen die ursprünglichen
Kanäle 23 von 36, der initialisierte Beobachter 18 und der weitergelernte
19. Bei ruhendem Cursor liegen die Werte bei 33, 30 und 32. Das ist ein
anderer Ausleseort als in der Spikeprüfung. Diese Zahlen sind keine
unabhängigen Wiederholungen pro neuem Gewebe.

### 2 · Störungen im laufenden Gast

In der [Online-Episode](online.py) sahen drei fortlaufende Systeme dieselben
Aufnahmen. Das regulierte System bestimmte über sechs gleich große Gruppen
der entfernten Zellen die Ausgabe. Die häufigsten Spikes im Messfenster
entschieden. Gleichstand führte zu Abwarten. Die Buchstabenzuordnung zu
Motoranschlüssen ist Teil des Geräts. Beide Vergleichsgruppen
beobachteten den gleichen Verlauf. Das plastische Vergleichsgewebe mit
alter Verdichtung lernte mit, das eingefrorene behielt seinen anfänglichen
Kontaktzustand. Die Kamerawirkung und die Ausgabe wurden ohne externe
Korrekturanweisung zurückgeführt.

Nach 18 vorgeführten Einzelzeichen und sechs extern zusammengesetzten
Dreierfolgen traten unter 18 Reizen vier Gleichstände auf. Von 14
eindeutigen Ausgaben wurden fünf unverändert ausgesendet, sechs
unterdrückt und drei vertauscht. Im Fernbereich erschienen bei Auslassung
null, bei korrekter Ausführung 161–172 und bei Ersetzung 171–176 aktive
Zellen. Die überlappenden Zahlen für Ausführung und Ersetzung belegen
keine automatische Fehlererkennung. Das Leeren der Eingabe gehörte zum
Versuch. Die Dreierfolgen belegen keine selbstständige Planung.
[Ausgaben und Aktivität](results/episode.csv) sind mit
[Zustands- und Spikevergleich](episode.py) reproduzierbar.

### 3 · Störbewegung und Laufzeiten

[Mit bewegtem](results/moving.csv) und [mit ruhendem Cursor](results/fixed.csv)
wurden die Startwerte 761–772 verglichen. Die Kalibrierung für reguliertes
RGB verschiebt sich von 0,1974 auf 0,6508. Mit der ersten Dosis bleiben
bei isoliertem Zeichen alle 432 Prüfungen im Fernbereich stumm.
Eine feste Streuung der Leitungszeiten über null bis drei Millisekunden
senkt den Anteil nahezu vollständiger Rekrutierung bei ruhendem Cursor
von 135 auf 120 der 432 Antworten. Die visuelle Zuordnung ändert sich
von 39 auf 37. Bei Bewegung ändern sich die entsprechenden Zahlen
von 177 auf 165 und von 29 auf 33.

### 4 · Kontext, Rückwege und konkurrierende Reize

Nach C werden absteigende Synapsen von z > 0 nach z < 0 paarweise mit
Synapsen von z < 0 zum gleichen Empfänger und gleichem Quellvorzeichen
verglichen. Die zweite Gruppe verliert jeweils das noch verfügbare
Gewicht mit der kleinsten Abweichung. In der Hauptserie wurden über die 16
Startwerte in jeder Gruppe 16.165 Kontakte unterbrochen. Die Gewichtssummen betrugen etwa 6.273 und 6.762.
Quellaktivität und Gewichtsmasse sind also nicht identisch. 46 gegenüber
45 Zuordnungen erlauben keinen spezifischen Nachweis eines Rückweges.

Der [Doppelreizversuch](attention.py) mit zwölf neuen Startwerten 781–792
vergleicht jedes Zeichenpaar in beiden Anordnungen an zwei Positionen.
Die beiden Kopien müssen beim exakt gleichen Bild jeweils die Ähnlichkeit
zum passenden Einzelreiz strikt über den Rivalen heben. Beide Einzelreize
müssen antworten. Ein Wechsel allein durch die Kopien ohne Bild zählt
nicht. Die [Ergebnisse](results/attention.csv) ergeben 21 von 144 Wechseln
mit Regulation, 20 bei vertauschter Kopplung, 2 ohne Lernen, 14 ohne
Zusatzregel, 16 nach absteigender und 9 nach lokaler Kontrollunterbrechung.
Das Muster stützt weder eine verlässliche erlernte Auswahl noch eine
spezifische Notwendigkeit des unterbrochenen Rückwegs.

### 5 · Anatomische Symmetrie und Übertragung

Die [Verzweigungsserie](results/branches.csv) mit 801–812 teilt jeden
Kontakt an den vier Nachbarn stufenlos in insgesamt bis zu 16 Zweige.
Die ungegewichtete Summe bleibt erhalten. Bei zwischen Orten unabhängiger
Zielverteilung gibt es mit Regulation 56 von 432 frühen Treffern.
Mit den gleichen anfänglichen Zielorten für homologe Zweige werden es
278, im eingefrorenen Vergleich schon 276. Jeder Ort behält seine eigenen
plastischen Gewichte. Die Wiederholung der anfänglichen Verschaltung ist
eine konstruktive Annahme. Der letzte Vergleich oben wiederholt diese
Prüfung mit neuen Startwerten und ergänzt gleichzeitig die Bedingungen
[ohne Cursorbewegung](results/check_still.csv) und
[mit Cursorbewegung](results/check_stimuli.csv) um die gepaarten
[alten Eingänge](results/control_still.csv) und
[Bewegungskontrollen](results/control_stimuli.csv).

## Reproduktion

Vom Ordner `NERVA_Modell/research` aus genügen für die vollständige
Wiederholung die beiden benachbarten Rust-Repositories, die abgelegten
Archive, Python mit Pillow sowie die lokal vorhandenen Cargo-Abhängigkeiten.
Das Zielverzeichnis muss neu sein. Die Grafik benötigt zusätzlich Matplotlib.

```bash
python3 -m unittest sensory_field.test_protocol
PYTHONDONTWRITEBYTECODE=1 WORKERS=4 bash sensory_field/verify.sh /tmp/nerva-lr73
python3 -m sensory_field.figure /tmp/nerva-lr73/transfer.png
```

Der Lauf erzeugt 652 Gewebeverläufe und 96 weitere für die Doppelreize,
prüft die fortlaufende Episode und beide Auswertungen des bisherigen
Beobachters. Die CSV-Dateien werden byteweise verglichen. In den
Einzeltabellen sind die Zeichenfolgen aus Nullen und Einsen Bitfolgen in
der Reihenfolge `imcxwghry` bzw. `imcxwg`. Als Text importieren, damit die
führenden Nullen erhalten bleiben. Die Gegenüberstellung in der
Gesamttabelle zählt je Startwert mehr, gleich viele oder weniger Treffer
als in der angegebenen Referenzgruppe. Die genauen Versuchsparameter
stehen in [inputs.py](inputs.py) und [study.py](study.py).

Eine neue Aufnahme erfordert das [Debian-Labor](../generalization/debian.py)
mit einem eigenen laufenden Zweig `generalisation-*` und den Abhängigkeiten
des Observatoriums. Das Labor lädt vorbereitete Bildschirmzustände.
Die Umgebungsvariablen G und D bezeichnen diesen Zweig und ein leeres
lokales Aufnahmeverzeichnis.

```bash
python3 -m sensory_field.capture "$G" "$D/optics"
python3 -m sensory_field.capture "$G" "$D/still" --matched
python3 -m sensory_field.inputs "$D/optics" "$D/stimuli.json.gz"
python3 -m sensory_field.inputs "$D/still" "$D/still.json.gz"
python3 -m sensory_field.online "$G" "$D/stimuli.json.gz" "$D/live"
python3 -m sensory_field.episode "$D/episode.json.gz" "$D/episode.csv" --pack "$D/live"
python3 -m sensory_field.attention "$D/pairs.json.gz" "$D/still.json.gz" "$D/attention" --guest "$G" --recording "$D/pairs"
```

## Offene Hypothesen

1. Eine zeitlich geordnete Bewegung könnte die lokalen Gewichtsunterschiede
   zwischen korrespondierenden Orten verringern. Vergleiche mit gleicher
   Bildzahl und zerstörter Zeitreihenfolge. Prüfe neue Orte und neue
   Zeichen auf frischen Aufnahmen.
2. Der Unterschied zwischen Lernen und Stillstand könnte überwiegend auf
   veränderter Rekrutierung beruhen. Prüfe ein eingefrorenes Vergleichsgewebe
   bei ähnlicher Aktivitätsverteilung und vergleiche Erstankunftszeiten
   zusätzlich zu den aktiven Mengen.
3. Ein gemeinsamer bewegter Hintergrund könnte viele lokale Kontakte
   gleichzeitig verstärken. Lasse Inhalt und Hintergrund unabhängig
   voneinander laufen. Prüfe, ob die Vorhersage von Auslassung und Ersetzung
   bei identischem Bild vor der Handlung getrennte Muster entwickelt.

Die Untersuchung `NERVA_Math/research/investigations/LR-0073.md`
behandelt die mathematischen Bedingungen separat. Die hier beschriebenen
Experimente setzen keinen globalen Fehlerwert, keine Aufgabenbelohnung,
kein OCR-System und keine feste Schnittstelle zwischen Regionen ein.
