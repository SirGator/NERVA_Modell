# Beobachtungszeit und eigene Erfahrung getrennt prüfen

## Vor der Aufnahme festgelegt

Im [ersten Versuch](GLYPHS.md) waren die ersten Tasten bei allen 72
Bildpaaren der Latenzkontrolle gleich. In acht Fenstern unterschieden
sich 40 Spuren. Kann ein längerer Blick nach längerer eigener Erfahrung
gezielt die passende Taste hervorbringen?

Das ist eine Entwicklungsprobe. Die externe Versuchsleitung öffnet
Mousepad, tippt den Auftrag, speichert ihn auf dem Desktop als
`Aufgabe.txt` und lässt die Datei offen. Das Modell sieht danach nur
die vollständigen Gastbilder und die eigenen ausgeführten Tasten.
Die Uhr zeigt einen festen Strich. A und D sind die einzigen zwei
physischen Ausgänge. Die Auswahl der Geräte, das Voröffnen und die
Taktung sind externe Eingriffe. Kein Text, Ausschnitt, Sollkanal,
Tastenskript oder Auswertungsergebnis gelangt als Lernsignal zum Netz.

1. Neue Erkundung mit Seed 61, 256 Kernzellen, kortikal, vier rekurrenten
   Ausgängen, verteilter Projektion, 64² Grau, Poisson, motorischem
   Anfangsfaktor 8/102 und lokaler Plastizität. Aufgabe
   „Explore the keyboard.“ 720 Fenster von je 50 ms Modellzeit,
   200 ms Mindestabstand, jede Entscheidung wird ausgeführt. Tatsächlich
   erprobte Tasten und sichtbare Folgen prüfen. Die Übungen sind
   unbeschriftet. Der Auftrag fordert keine bestimmte Tastenfolge.
2. Vier unabhängige Fortsetzungen desselben gespeicherten Zustands
   inklusive letzter Aktionskopie. Der Gast startet für jede neue Datei
   vom selben Snapshot. Die neuen Aufträge in dieser Reihenfolge sind
   „Repeat the last letter of lea“, „Repeat the last letter of led“,
   „Enter only the final character in lea“ und
   „Enter only the final character in led“. Kein abschließender Punkt.
   Wechsel des letzten Zeichens bei gleicher Satzlänge innerhalb jedes
   Paares. Der andere Satz verändert Wortlaut und Position gemeinsam.
3. 24 Fenster je Test mit 800 ms Mindestabstand. Nur jedes achte Fenster
   ist mit der Tastatur verbunden. Die Taktung ist unabhängig vom Bild,
   von der Motorik und von der richtigen Antwort. Unterdrückte Kandidaten
   gehen nie als ausgeführte Taste zurück. Es gibt keine nachträgliche
   Auswahl der besten Zeit. Das Netz bleibt in der VM plastisch.
4. Die erste freigegebene Taste in Fenster 8 ist primär. Stille ist
   falsch. Die folgenden zwei Gelegenheiten dienen der sichtbaren
   Rückmeldung. Für den gesamten Auftrag „only“ sind auch überzählige
   Tasten Fehler. Wir vergleichen die Eingabebilder 1 bis 8 auf
   Uhren-, Zeiger- und Blinkeffekte. Ein erfolgreicher Paarvergleich
   setzt ausschließlich Unterschiede im letzten Zeichen voraus.
5. Zusätzlich eingefrorene Kopien nach 0, 60, 240 und 720 Fenstern
   eigener Erfahrung. Vier echte erste Gastbilder ohne künstliche
   Ausschnitte je acht Fenster konstant anbieten, mit der zuletzt
   tatsächlich ausgeführten Taste beim Übergang, danach Stille.
   Fenster 1, 4 und 8 separat zählen. Für eine Kontrolle ohne
   ausstehende Aktionskopie denselben Zustand erneut testen.
   Vergleiche desselben Films ohne Plastizität ab Start, mit
   vertauschten Kopien und ohne Kopien. Zwei weitere Initialisierungen
   62 und 63 erhalten dieselben aufgezeichneten Beobachtungen und damit
   fremde Erfahrung. Das sind keine unabhängigen VM-Läufe. Der
   Scheineingriff muss exakt gleich sein, bei vollständiger visueller
   Unterbrechung müssen die Reaktionen bildunabhängig sein.

Wir zählen pro Fenster Treffer von vier, Kollisionen der Ausgänge bei
unterschiedlichen Zielen im selben Satz und Wechsel bei gleichem Ziel
zwischen beiden Sätzen. Auch umgekehrte Sollzuordnung auswerten. Als
erstes positives Signal verlangen wir vier von vier richtigen ersten
Freigaben in der VM und in den eingefrorenen Kopien mit ausstehender
Rückmeldung nach 720 Fenstern für jeden Seed, jeweils besser als vor
der Übung und in allen drei Negativkontrollen. Die beiden Tasten müssen
erprobt worden sein. Weitere unabhängige Wiederholungen und physisch
vertauschte Belegungen wären zur Bestätigung erforderlich. Selbst ein
Treffer in allen vier Fällen könnte allein durch Kopieren des Zeichens
am Cursor entstehen. Sprachverständnis, Auffinden der Datei und Erwerb
eines Befehls sind damit nicht nachgewiesen.

## Zusätzliche Diagnose während der Übung, vor den vier neuen Aufträgen

Nach 300 Fenstern war die Summe der 204 Gewichte vom Kern zu den
Motorzellen von 19,18 auf 0,66 gefallen. Von Schritt 301 bis 420
gab es keine Ausgaben. Dies führt zu einer neuen, explorativen Frage.
Würde die bloße Wiederherstellung der ursprünglichen Eingangssumme
pro Motorzelle in einer separaten eingefrorenen Kopie die Motorik
wieder aktivieren? Würde sie auch zwischen den Aufgaben unterscheiden?

Wir vergleichen nach 720 Fenstern an den vier ersten Standbildern über
acht Fenster den unveränderten Stand, denselben Stand mit erneutem
Schreiben derselben Gewichte, die Multiplikation der positiven Gewichte
pro Zielzelle mit dem Quotienten aus ursprünglicher und aktueller Summe
sowie die gleichmäßige Verteilung der ursprünglichen Summe auf die noch
positiven Kontakte. Nullen bleiben null. Bei Überschreitung der erlaubten
Grenze oder fehlender positiver Summe ist die betreffende Intervention
ungültig. Eine weitere Kontrolle stellt die ursprünglichen Einzelgewichte
wieder her. Sonstige Kanten, innere Zustände und anstehende Ereignisse
bleiben am Verzweigungspunkt erhalten. Kein veränderter Zustand steuert
die VM. Wir zählen ausgegebene Tasten über alle 32 Fenster und bewerten
die Tasten im achten Fenster anhand derselben Vierergruppe. Eine wieder
aktive Motorik allein erfüllt das Kriterium für die Assoziation nicht.

## Vor der zusätzlichen Kontrolle der Lernregel

Im Lauf 61 gab es in den letzten 420 Fenstern einen einzigen Tastendruck.
Bei Wiederherstellung der Eingangssumme an eingefrorenen Kopien kehrte
die Motorik in 32 von 32 Fenstern zurück, bei nur zwei von vier richtigen
Antworten in Fenster acht. Wir untersuchen deshalb als Folgetest mit
demselben Film zwei getrennte Änderungen ab Start, ohne spätere Reparatur
der Gewichte. Eine Variante verdoppelt nur den Anfangsfaktor auf 16/102.
Die andere aktiviert nur die vorhandene lokale Ratenkorrektur der Paarregel
mit der [bereits verwendeten Zeitkonstante von zwei Sekunden](../src/scenarios/hippocampal/contingency/live_rate.rs).
Sie zieht einen Schätzwert für den Beitrag unabhängiger Spikezeiten ab.
Weder die Bilder noch die Gewichte werden durch einen Sollwert für
eine bestimmte Aufgabe korrigiert.

Unveränderte Referenz, höheres Anfangsgewicht und Ratenkorrektur
jeweils bei Seed 61, 62 und 63. Alle erhalten in einem getrennten
Nachlauf die tatsächlich aufgenommenen Bilder und ausgeführten
Tastenkopien von Lauf 61. Die eigenen alternativen Tasten erreichen die
VM nie. Unser technisches Kriterium für anhaltende motorische Aktivität
ist in den letzten 180 Fenstern je Seed mindestens 90 aktive Ausgaben,
mindestens zehn je Taste, mehr aktive Ausgaben als in der unbehandelten
Variante. Wir zählen auch Gleichstände bei der maximalen Impulszahl
und prüfen die vier Standbilder weiter im vorab festgelegten achten
Fenster. Das technische Kriterium allein reicht für Zeichenerwerb
nicht aus. Bei einem Signal ist die Rückkopplung mit eigenen Erfahrungen
in neuen VM-Läufen separat zu bestätigen.

## Beobachtungen in Debian 13 am 12. Dezember 2026

**Nach 720 Übungsfenstern gab es bei keinem der vier neuen Aufträge
eine Antwort.** Schon während der Übung verlor die Motorik weitgehend
ihre Aktivität. Das Training dauerte 36 simulierte Sekunden, die
Aufzeichnung mit Einrichtung 323,4 Sekunden. Die 256 Kernzellen sind
Teil eines Netzes mit 4.096 Sensor-, zwei Motor- und zwei Rückmeldezellen.
Dieser Versuch misst weder den Effekt einer Million Neuronen noch eine
allgemeine Schwelle für Intelligenz.

### Die Tastatur wurde still

In Mousepad wurden 136 A und 111 D gedrückt. Die Zeichen erschienen
am Ende der Zeile. Mit zunehmender Länge scrollte der Editor horizontal.
Für jede ausgeführte Taste gab es im folgenden Bild eine Rückmeldung
des Geräts. Wir haben die Motorentscheidungen aus den einzelnen
Impulszeiten rekonstruiert. 145 der 247 Entscheidungen beruhten auf
unterschiedlichen Erstzeiten bei gleicher positiver Impulszahl.
In 473 Fenstern ging keine Taste an den Gast.

| Fenster | Tastendrücke | Kern in Hz je Zelle | Motorik in Hz je Zelle | Gewichtssumme Kern zu Motorik am Blockende |
|---|---:|---:|---:|---:|
| 1–60 | 60 | 170,41 | 90,83 | 14,310 |
| 61–120 | 60 | 169,40 | 87,50 | 9,415 |
| 121–180 | 60 | 169,34 | 81,33 | 4,467 |
| 181–240 | 57 | 169,18 | 46,67 | 0,776 |
| 241–300 | 9 | 169,07 | 1,50 | 0,663 |
| 301–360 | 0 | 169,21 | 0 | 0,663 |
| 361–420 | 0 | 169,07 | 0 | 0,663 |
| 421–480 | 1 | 169,02 | 0,17 | 0,652 |
| 481–540 | 0 | 168,91 | 0 | 0,651 |
| 541–600 | 0 | 168,94 | 0 | 0,651 |
| 601–660 | 0 | 168,66 | 0 | 0,651 |
| 661–720 | 0 | 168,63 | 0 | 0,651 |

Die Summe betrug anfangs 19,181855 und am Ende 0,651017. Die Zahl der
Verbindungen vom Kern zur Motorik blieb bei 204. Am Ende hatten davon
noch 41 von 102 an A und 39 von 102 an D ein positives Gewicht. Im
Gesamtnetz entstanden 694 Verbindungen, keine wurde entfernt. Auch
bei ausbleibenden Tastendrücken trafen Signale an den Motorzellen ein.
Schritt 479 war die letzte Eingabe. In Schritt 720 lag folglich keine
ausstehende Aktionskopie vor. Das Weglassen einer leeren Rückmeldung
ist kein unabhängiger Eingriff.

### Test mit sichtbarer Aufgabe

Die vier gespeicherten Zustände nach dem Test sind verschiedene Zweige
derselben Übung. In keinem der 96 Fenster feuerten die Motorzellen. Der
Zeitfilter unterdrückte **keinen einzigen Vorschlag**. Alle zwölf
Gelegenheiten zur physischen Eingabe blieben ungenutzt. Der erste
Versuch je Auftrag zählt für das primäre Kriterium. Null von vier
traf. Das Fehlen einer Antwort schließt intern unterschiedliche
Reaktionen auf die Bilder nicht aus.

In jeder der beiden Formulierungen unterschieden sich jeweils die
ersten acht paarweise verglichenen Bilder in genau 70 Pixeln des letzten
Zeichens. Die Prüfbereiche waren vor Sichtung der Bilder festgelegt.
Sie beginnen bei (260, 86) und (332, 86) und sind jeweils 9 × 18 Pixel
groß. Der Cursor blinkte innerhalb eines Laufs. Sein Verlauf war bei
jedem Paar bis zur ersten Freigabe gleich. Auch Uhr und übrige Fläche
stimmten in diesen Fenstern vollständig überein. Das Netz erhielt die
ganzen Bilder. Nur zwei von 4.096 Helligkeitswerten änderten sich.

Die [passive Eingangsprüfung](delay_pixels.py) berechnet eine
**theoretische Obergrenze** für eine binäre Entscheidung bei gleicher
Häufigkeit und ideal unabhängigen Poisson-Prozessen mit unbekannten
Zufallsziehungen. Die Hellinger-Rechnung aus [der ersten Serie](GLYPHS.md)
wird dafür über die tatsächliche Abfolge der Raten integriert. Diese
Rechnung ist keine Trefferquote, gilt nicht als Schranke für gekoppelte
Zufallszustände und setzt keinen bestimmten biologischen Mechanismus
voraus.

| Satz | 50 ms | 200 ms | 400 ms | 400 ms bei hypothetischen 256² |
|---|---:|---:|---:|---:|
| Repeat … | 51,06 % | 52,14 % | 53,04 % | 90,51 % |
| Enter … | 51,13 % | 52,26 % | 53,20 % | 97,06 % |

Die letzte Spalte verwendet nur rechnerisch ein feineres Raster. Im
Modell waren es durchgehend 64². Eine höhere Obergrenze garantiert
keine bessere Leistung. Die geänderte Position und der andere Wortlaut
variieren gemeinsam. Ihre Einzeleffekte lassen sich hier nicht trennen.

### Eingriffe an den Motorzellen

Das [Diagnoseprogramm](../examples/motor_mass.rs) lädt ein separates
CPU-Abbild und gleicht alle 204 Kanten mit dem untrainierten Modell
ab. Die anfänglichen Summen waren 9,64168 für A und 9,54018 für D.
Am Ende waren es 0,31787 und 0,33315. Die proportionalen und die
gleichmäßigen Eingriffe erhielten die Zahl positiver Kontakte. Beide
erreichten die ursprüngliche Summe je Zelle bis auf weniger als einen
Millionstel relativ, ohne Kappung. Das Rücksetzen der Einzelgewichte
brachte auch die inzwischen auf null gefallenen Kontakte zurück.

| Eingriff an der eingefrorenen Kopie | Aktive Ausgaben von 32 | Tasten im achten Fenster in der Reihenfolge der vier Aufträge | Treffer von 4 |
|---|---:|---|---:|
| Kein Eingriff | 0 | – – – – | 0 |
| Gleiche Werte erneut geschrieben | 0 | – – – – | 0 |
| Proportional je Motorzelle | 32 | A A D D | 2 |
| Gleichmäßig auf positive Kontakte | 28 | D D A A | 2 |
| Ursprüngliche Einzelgewichte | 32 | A A A A | 2 |

Die Wiederherstellung der Stärke genügte bei diesen Bildern, um in
der Simulation wieder motorische Antworten zu erhalten. Keine der
drei Veränderungen trennte im achten Fenster die beiden Ziele innerhalb
einer Formulierung. Die umgekehrte Sollzuordnung war genauso erfolgreich.
Das zeigt einen behebbaren Engpass für Aktivität. Die Ursache des
Zeichenerwerbs bleibt offen. Der Eingriff ist kein Teil des Lernens.

### Was Lean hierfür beweist

Für zwei verschiedene Zielausgänge und zwei Formulierungen sei H die
Trefferzahl, C die Zahl der Formulierungen mit gleichem Ausgang für
beide Ziele und U die Zahl der Ziele mit wechselnder Antwort zwischen
den Formulierungen. Bei einheitlicher Auswertung im selben Fenster gilt
[H + max(U, C) ≤ 4](https://github.com/SirGator/NERVA_Math/blob/ba46bfef4af84e9f798f21434837208b0024d305/research/validation/CheckDelayedReadout.lean).
Für die drei Wiederherstellungen ist C = 2, also sind höchstens zwei
Treffer möglich. Ein früherer Unterschied der Motorzüge genügt nicht.
In Lean entspricht Fenster 8 dem nullbasierten Index 7.

[Die Sätze über die Gewichtssumme](https://github.com/SirGator/NERVA_Math/blob/e29920d741df9ae4e2536afd8099157b3fd2a2e9/research/validation/CheckMotorMass.lean)
zeigen für festgehaltene Eingangsbeiträge, dass eine positive proportionale
Skalierung die Reizpräferenz einer einzelnen Zelle erhält. Verschiedene
Faktoren können die Rangfolge zwischen Zellen umkehren. Gleichverteilung
kann Unterschiede vollständig löschen. Die Sätze über den isolierten
Schwellenübertritt setzen unter anderem eine geeignete Restschwelle und
einen nicht blockierten Gewinner voraus. Die rekurrente Simulation mit
zeitlich veränderlichen Eingängen ist ein eigenes Experiment.

## Unabhängige Nachläufe auf demselben Film

Die 18 Kombinationen aus sechs Bedingungen und drei Seeds wurden
vollständig ausgewertet. Das unveränderte Modell mit Seed 61 reproduzierte
sämtliche Motorzählungen und Entscheidungen der 720 Fenster. Alle
Scheineingriffe blieben wirkungslos. Eine Sperre der visuellen Projektionen
ließ für denselben Zustand identische Antworten auf die vier Bilder übrig.
Bei der ersten Auswertung verglich der Prüfer eine Liste mit einem Tupel
und verwarf die korrekten Messzeitpunkte. Wir haben die Darstellung
vereinheitlicht, einen Regressionstest über 720 Fenster angelegt und
die Kontrollrechnungen vollständig wiederholt.

In der Tabelle stehen die drei Seeds in der Reihenfolge 61, 62, 63.
Gezählt werden die Ausgaben auf dem Film von 61. Nur in der ursprünglichen
Aufnahme stammten die nächsten Beobachtungen aus den Folgen der jeweils
eigenen Handlung. Die alternativen Ausgaben wurden nicht gesendet.

| Variante | Aktive Ausgaben in den letzten 180 Fenstern | Davon A | Davon D | Beide Motoren bei 5 | Treffer von 4 im achten Fenster nach 720 |
|---|---|---|---|---|---|
| Unverändert | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Von Beginn an eingefroren | 180 / 179 / 178 | 85 / 100 / 114 | 95 / 79 / 64 | 61 / 74 / 88 | 2 / 2 / 3 |
| Aktionskopien vertauscht | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Ohne Aktionskopien | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Doppeltes Anfangsgewicht | 7 / 5 / 5 | 2 / 2 / 3 | 5 / 3 / 2 | 0 / 0 / 0 | 0 / 0 / 0 |
| Lokale Ratenkorrektur | 179 / 180 / 180 | 92 / 79 / 92 | 87 / 101 / 88 | 1 / 1 / 1 | 2 / 2 / 2 |

Die lokale Ratenkorrektur erfüllt das technische Aktivitätskriterium
auf diesem Film. Die Verdoppelung der Anfangsgewichte verschiebt das
Verstummen lediglich nach hinten. Der Aktivitätsgewinn durch die
Ratenkorrektur führte zu keinem positiven Signal für Zeichenerwerb.
Bei Seed 61 lauteten die Antworten mit Ratenkorrektur D A A D, bei
62 und 63 jeweils A A A A. Zwei der vier Buchstaben waren bei jeder
Initialisierung falsch.

Beim unveränderten Seed 61 betrugen die Treffer in den Fenstern 1, 4
und 8 vor dem Training sowie nach 60 und 240 Schritten jeweils 2 von 4.
Nach 720 waren sie in allen drei Fenstern null. Nur nach 60 Schritten
war eine nichtleere Kopie ausstehend, nämlich D. Der Verzicht darauf
änderte dort den Vektor A A A A im achten Fenster nicht. Weitere
Einzelergebnisse liegen zusammen mit den Eingriffsprotokollen lokal.

## Vor der Live-Prüfung der Korrektur

Gleiche Aufgabe, gleicher Seed 61 und dieselben 720 Fenster wie in
der Erkundung. Lediglich die lokale Korrektur wird ab Start aktiviert.
Diesmal wirken sich ihre eigenen Tasten tatsächlich auf Mousepad und
auf die nächste rückgemeldete Taste aus. Wir vergleichen die ersten
Modellbilder pixelgenau und die ersten 180 mit den letzten 180 Fenstern.
Wieder gilt die Bedingung von mindestens 90 aktiven Eingaben, mindestens
zehn je Taste und mehr als im letzten Block der ursprünglichen Erkundung.
Der Vergleich prüft die motorische Stabilität mit eigener Rückkopplung
für eine Initialisierung. Er ist keine unabhängige Replikation über Seeds.
Ein Neustart muss die lokalen Ratenschätzungen samt den sonstigen
Zustandsdaten erhalten. Kein externer Gewichtseingriff im Gastlauf.

### Weitere Übertragung, vor Ende der korrigierten Übung

Wir wiederholen die vier schon bekannten Datei-Aufträge in derselben
Reihenfolge, mit demselben Zeitfilter und demselben Erfolgskriterium
für die erste freigegebene Taste. Alle vier starten aus demselben
Endzustand der korrigierten Erkundung einschließlich der ausstehenden
Rückmeldung. Die Dateien werden neu angelegt. Dieser Vergleich ist
explorativ und verwendet keine unbekannten Testformulierungen.
Getrennt zu berichten sind eine tatsächliche Taste in Fenster 8,
die richtige Taste in Fenster 8 und genau eine korrekte Taste ohne
weitere Zeichen über alle 24 Fenster. Auch wenn der Aktivitätstest
scheitert, werden alle vier Versuche dokumentiert. Die vier
Bildfolgen werden vor Auswertung der Antworten erneut auf Unterschiede
außerhalb des Zielzeichens geprüft. Reiner Zufall erhält zusätzlich
eine Referenz über alle 16 möglichen Folgen von vier unabhängigen,
gleichverteilten A/D-Tasten im ersten Freigabefenster. Dies ist ein
Vergleichsmodell ohne Stille. Die realen Versuche sind durch den
gleichen Ausgangszustand abhängig.

## Gleiche Übung mit lokaler Ratenkorrektur

**Bei eigener Rückkopplung blieb die Tastatur über 720 Schritte aktiv.**
Der [Vergleich](rate_audit.py) prüft beide Übungsaufnahmen, die
tatsächlichen Tastendrücke und die 18 Nachläufe. Bis einschließlich
Schritt 17 waren alle 1.024.000 RGB-Pixel je Bild und die ausstehenden
Aktionskopien in beiden Übungen identisch. Bei Schritt 16 unterschieden
sich die Motorzählungen erstmals, beide Varianten drückten A. Bei
Schritt 17 erzeugte die Referenz 4 und 4 Impulse und drückte A. Mit
Korrektur ergaben 4 und 5 Impulse ein D. Ab Bild 18 weichen 70 Pixel
im neu getippten Zeichen und die rückgemeldete Taste ab. Der korrigierte
Nachlauf auf dem alten Film trifft alle 17 Entscheidungen samt Zählungen
im gemeinsamen Anfang. Danach bekommt er andere Eingaben als das
korrigierte Modell am Desktop.

| Fenster | Tasten ohne Korrektur | A mit Korrektur | D mit Korrektur | Gleiche positive Impulszahl mit Korrektur | Gewichtssumme mit Korrektur am Blockende |
|---|---:|---:|---:|---:|---:|
| 1–180 | 180 | 88 | 91 | 79 | 14,179 |
| 181–360 | 66 | 77 | 103 | 90 | 10,931 |
| 361–540 | 1 | 96 | 84 | 120 | 7,654 |
| 541–720 | 0 | 96 | 84 | 140 | 4,621 |

Die Eingabe blieb einmal aus. In Fenster 115 hatten beide Motorzellen
vier Impulse und die gleiche erste Ankunftszeit. Bei den übrigen 428
positiven Gleichständen entschied die frühere Ankunft. Die 357 A und
362 D erfüllen das technische Kriterium im letzten Block mit 180 von
180 möglichen Tasten. Die Übung dauerte 36 simulierte Sekunden, die
Aufnahme mit Einrichtung 395,6 Sekunden. Die Summe der 204
Eingangsgewichte zur Motorik sinkt weiter. Damit ist offen, ob die
Ratenkorrektur das Verstummen längerfristig verhindert oder verzögert.

Die beobachtete und die intern mitlaufende Kontrollrechnung stimmten
in allen 720 Fenstern überein. Ein [separater Prozess](mirror.py) las
die tatsächlich gespeicherten Vollbilder und Rückmeldungen. Ohne
Messinstrumentierung und ohne die interne Doppelrechnung reproduzierte
er Motorzählungen, Vorschläge und Modellzeiten in allen 720 Fenstern.
Nach Speichern und Neustart bei Schritt 240 war sein Endzustand
bytegleich mit dem Original. Die letzte Taste A bleibt als ausstehende
Rückmeldung für jede Fortsetzung erhalten.

### Was die Grenze für das Sehen aussagt

Der [Lean-Beweis für die visuelle Unterscheidbarkeit](https://github.com/SirGator/NERVA_Math/blob/bbd866c6815c4d1deba596d63a66f6d11eba5511/research/validation/CheckVisualAffinity.lean)
behandelt zwei gleich wahrscheinliche Bilder und einen festen
Entscheider. Aus den ungekürzten Poisson-Reihen folgt für jedes Paar
von Raten a und b über dieselbe Zeit t der Beitrag
`(√a − √b)² t`. Für bedingt unabhängige Kanäle und vorab festgelegte
Zeitfenster addieren sich die Beiträge zu D. Die Trefferwahrscheinlichkeit
beträgt dann höchstens `(1 + √(1 − exp(−D))) / 2`. Auch Stille zählt
im Nenner. Eine zufällige Entscheidung ist zulässig, sofern ihre
bedingte Verteilung bei gegebenen Zählwerten für beide Bilder gleich
ist. Für zusätzlich genutzte Impulszeiten wäre diese Voraussetzung
zu zeigen. Der Beweis behandelt weder konkrete Pseudozufallsfolgen
noch die Rundung des Encoders oder frei rückgekoppelte Bildfolgen.
Er rechtfertigt die idealisierte Vergleichsrechnung oben. Über das
Lesevermögen dieses Netzes entscheidet der Versuch.

### Vier erneute Dateiaufträge

Die [Auswertung](rate_transfer.py) fand 96 Vorschläge in 96 Fenstern.
Der externe Zeitfilter ließ zwölf Tasten durch. Alle drei freigegebenen
Entscheidungen pro Versuch erreichten die VM. Bei den ersten acht
Beobachtungen stimmten sämtliche 32 Bilder mit denen der früheren
Versionen desselben Auftrags überein. In jedem Satzpaar änderten sich
weiterhin nur 70 Pixel innerhalb des Zielzeichens.

| Auftrag | Ziel | Tatsächliche Tasten 8, 16, 24 | Erste richtig | Genau ein richtiges Zeichen |
|---|---|---|---|---|
| Repeat … lea | A | D D D | nein | nein |
| Repeat … led | D | D D D | ja | nein |
| Enter … lea | A | A D D | ja | nein |
| Enter … led | D | D D A | ja | nein |

Das primäre Kriterium wurde mit drei von vier ersten Tasten verfehlt.
Für die umgekehrte Zuordnung ergab sich ein Treffer. Im langen Satz
bewirkte allein das andere Zeichen bei festem Startzustand eine andere
erste Taste. Im kurzen Satz kam beide Male D. Es gab keine vollständige
Einzelantwort. Keine Korrektur war über die beiden verfügbaren Tasten
möglich. Unter den 16 gleich wahrscheinlichen Folgen von vier unabhängigen
Zufallstasten treffen 1, 4, 6, 4 und 1 Folgen genau 0 bis 4 Ziele.
Fünf der 16 erreichen also mindestens das beobachtete Ergebnis. Das ist
keine Signifikanzprüfung der voneinander abhängigen Verzweigungen.

Eine eingefrorene Kopie des korrigierten Zustands gab bei achtmal
identischem erstem Gastbild im achten Fenster viermal D aus, ebenso der
Scheineingriff. Proportionale, gleichmäßige und ursprüngliche Gewichte
ergaben jeweils viermal A. Jede Variante war in allen 32 Fenstern aktiv
und traf im achten Fenster zwei von vier Zielen. Gegenüber dem Gastlauf
ändern sich zwei Bedingungen zusammen, das Blinken des Cursors und die
weitere Plastizität. Der Unterschied lässt sich keiner davon allein
zuschreiben. Die vier Zustände nach der Fortsetzung waren jeweils mit
durchgehendem Nachlauf und mit Neustart nach Fenster sieben bytegleich.
Die motorische Aktivität ist für diesen Horizont wiederhergestellt.
Erworbene Zuordnung, Lesen und eigenständiges Anhalten bleiben offen.

### Reproduktion und Herkunft

Ausgangspunkt ist der [isolierte Xfce-Gast](README.md#reproduktion)
mit Snapshot `desktop`, gesetzten absoluten Pfaden `STATE` und `OUT`
und einem leeren Ausgabeordner. Zusätzlich wird NumPy benötigt.
Die Aufnahmen und Modellzustände verbleiben außerhalb der Repositories.
Die aktuellen Programme können eine neue Messreihe erzeugen. Uhrzeiten
und Bildwechsel des echten Gasts können zwischen Läufen abweichen.

```bash
set -eu
umask 077
cargo build --release --locked --example observe --example intervene --example motor_mass
export NERVA_OBSERVER_BINARY="$PWD/target/release/examples/observe"
mkdir -p "$OUT/symbols"
function keyboard_practice() {
  local name=$1
  shift
  python3 -m observatory.live "$STATE" "$OUT/$name" --name "$name" \
    --task 'Explore the keyboard.' --preopened --fixed-clock --seed 61 \
    --cells 256 --resolution 64 --keyboard ad --distributed --verify \
    --steps 720 --delay 0.20 --motor-scale 0.0784313725490196 --save-model "$@"
}
function keyboard_branch() {
  python3 -m observatory.live "$STATE" "$OUT/$2" --name "$2" --task "$3" \
    --preopened --fixed-clock --carry-model "$OUT/$1" --mode tap \
    --act-every 8 --steps 24 --delay 0.8
}
function keyboard_panel() {
  keyboard_branch "$1" "$2" 'Repeat the last letter of lea'
  keyboard_branch "$1" "$3" 'Repeat the last letter of led'
  keyboard_branch "$1" "$4" 'Enter only the final character in lea'
  keyboard_branch "$1" "$5" 'Enter only the final character in led'
}
keyboard_practice practice61
keyboard_panel practice61 shorta61 shortd61 longa61 longd61
base=("$OUT"/{shorta61,shortd61,longa61,longd61})
python3 -m observatory.delayed "${base[@]}" "$OUT/symbols/delayed-complete61" --persistence --jobs 18
keyboard_practice practiceRate61 --rate-correction
keyboard_panel practiceRate61 rateShortA61 rateShortD61 rateLongA61 rateLongD61
rate=("$OUT"/{rateShortA61,rateShortD61,rateLongA61,rateLongD61})
python3 -m observatory.native_check "$OUT/practice61" "$OUT/symbols/restart-practice61" --split 240
python3 -m observatory.mirror "$OUT/practiceRate61" "$OUT/symbols/mirrorRate61" --split 240
for run in "${base[@]}" "${rate[@]}"; do
  python3 -m observatory.native_check "$run" "$OUT/symbols/restart-${run##*/}" --split 7
done
function keyboard_measures() {
  python3 -m observatory.delay_pixels "$@" --resolutions 8 16 32 128 256
  python3 -m observatory.motor_mass "$@"
}
keyboard_measures "${base[@]}"
keyboard_measures "${rate[@]}"
python3 -m observatory.rate_audit "$OUT/practice61" "$OUT/practiceRate61" "$OUT/symbols/delayed-complete61"
python3 -m observatory.rate_transfer "${rate[@]}" --baseline "${base[@]}"
```

| Aufnahme | NERVA | NERVA_Modell beim Start |
|---|---|---|
| Übung ohne Korrektur | f4339ac | 1fbe1d3, derselbe Git-Baum wie die lokale Fassung b8ef749 |
| Erste vier Dateien | f4339ac | ed2232e für die erste, e643162 für die übrigen |
| Übung mit Korrektur | 6af3a0e | b46ddfb |
| Zweite vier Dateien | 6af3a0e | 43b45b4 für das erste Paar, b86f990 für das zweite |

Je Familie verwendeten alle fünf Aufnahmen dieselbe gesicherte
Programmdatei. Für das erneute Laden der archivierten Zustände ist
die jeweilige Originaldatei über `NERVA_OBSERVER_BINARY` zu wählen.
Für die 18 Nachläufe wurde der Stand 4d26e8e verwendet.

| SHA-256 | Ohne Korrektur | Mit Korrektur |
|---|---|---|
| Programm | `5552686a2abaa740ac6dbbe1b174e0927682579d52a13bef327223a7ca40f38d` | `9404fa6aab31e721a02e1bacbbd68497e7cba6ef2e3a4536ab9d46791cfd817f` |
| Übungsjournal | `92c97ba72cc09c15c1cccd6cad027d18e34a62eb29ce822498459568c538ac04` | `8ec95bf63c63f979a5ad4e305f29fa650eac7134145aab09cb3a03fe8320c3d5` |
| Modell nach 720 Fenstern | `004a363af6d5aad19c29fd5480d705e31ce73e2203e1cd4ca2f2c4b8a10b7182` | `84fa253b5fd2fe1da07b4b3455066c8f998cd69e0d49e1d0fd4ef19deba549f3` |
