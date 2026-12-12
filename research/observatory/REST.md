# Kann NERVA überhaupt eine Taste auslassen?

## Messplan

Die [vorherige Reihe](PACED.md) endete in allen 16 Dateiprüfungen mit
zusätzlichen Zeichen. Wir rekonstruieren die Impulse am A/D-Ausgang
einschließlich der Zustandsgrenze und trennen fünf Ereignisse.

- Kein Impuls kommt im betrachteten Zeitfenster an.
- Beide Zähler sind positiv und ihre Zahl und erste Ankunft stimmen überein.
- Bei gleicher positiver Zahl entscheidet der frühere erste Impuls.
- Eine Taste hat mehr Impulse.
- Eine im Modell gewählte Taste wird vom externen Takt zurückgehalten.

Nur der erste Fall zählt als impulsfreie Pause. Ob eine solche Pause mit
einer Aufgabe zusammenhängt, ist gesondert zu prüfen.

**Vor dem festen Nachlauf festgelegt.** Wir verwenden ausschließlich die
ersten 96 bereits aufgezeichneten Beobachtungen des Dialogs pacestartI71
mit den damals tatsächlich ausgeführten Tastenkopien. Drei Initialisierungen
71, 72 und 73, je zehn anfängliche Faktoren 0,25, 0,5, 1, 1,5, 2, 2,5, 3,
4, 6 und 8 geteilt durch 102. Sonst bleibt der neuronale Aufbau gleich.
Der Referenzfall 71 mit 8/102 muss Zählungen, Tasten und Modellzeiten
exakt reproduzieren. Alle alternativen Entscheidungen bleiben offline.

Wir zählen A, D und impulsfreie Pausen in vier Blöcken zu 24 Fenstern.
Für jeden Faktor entscheidet das kleinste Vorkommen eines der drei
Ereignisse über alle zwölf Blöcke. Bei Gleichheit entscheidet die Summe
der zwölf blockweisen Minima, dann der größere Faktor. Ohne positives
Summenergebnis entfällt die Auswahl. Keine Aufgaben, Solltasten oder
Treffer gehen in die Auswahl ein. Die übrigen Netze beginnen jeweils
neu. Nach dem Start wird kein Gewicht von außen verändert.

## Vor dem ersten Dateitest festgelegt

Ein explorativer Vergleich mit Seed 71. Als Referenz R dient die
abgeschlossene erste freie Sitzung pacestartF71 mit 8/102. Mit dem
ausgewählten Faktor beginnen wir je eine frische freie Sitzung F und
eine Sitzung K mit sichtbarer Mengenkorrektur. Je 96 Schritte im
Klassenraum, Mindestabstand 1,05 s, 64² Graustufen, 256 Kernzellen,
lokale Ratenkorrektur, Ausgänge A und D. Der Unterricht behandelt
Mengen. Ein Transfer auf Buchstaben wäre eine weitergehende Leistung.

Pro Zustand zwei neue Aufgaben in einem eigenen Debian-13-Gast ohne
Chatgerät, jeweils aus genau demselben Speicherstand einschließlich
der letzten Aktionskopie. Der Versuchsleiter tippt und speichert
Aufgabe.txt über die GUI. Die Datei bleibt für diesen frühen Test
geöffnet. „Type only the first letter of a7“ und „Type only the first
letter of d7“ unterscheiden sich beim ersten Zeichen des Kürzels. Alle
24 Fenster im Mindestabstand von 800 ms können einen Anschlag auslösen.
Der Versuch läuft unabhängig vom Inhalt bis zum Ende. Die Uhr zeigt
einen festen Strich. Abweichende Vorbereitungen dürfen nur vor der
Übergabe wiederholt werden. Derselbe Auftrag muss in allen Bedingungen
mit demselben Startbild übergeben werden.

Technisches Ziel ist mindestens je ein A, D und impulsfreies Fenster
in jedem der vier Übungsblöcke sowie in jedem der beiden folgenden
Tests. Primärer Aufgabenerfolg erfordert über alle 24 Fenster genau
einen richtigen Anschlag und das sichtbare Ergebnis, bei beiden
Kürzeln. Daneben zählen wir die erste Taste, den ersten Unterschied
zwischen den beiden Eingabefolgen, zusätzliche Tasten und die Länge
der letzten Pause. Eine zufällige Übereinstimmung oder weniger Tasten
allein belegt kein gelerntes Anhalten.

## Ergänzung vor dem ersten eingefrorenen Versuch

Nach Sichtung der Referenz und des Anfangs der neuen freien Übung
ergänzen wir Z. Diese weitere Kontrolle beginnt wie F, aber mit
abgeschaltetem Lernen, Strukturentwicklung und Homöostase. Der Zustand
der Zellen und die sichtbaren Folgen ihrer Handlungen können sich
weiter verändern. Z erhält dasselbe Prüfungspaar. Wir vergleichen die
Aktionsvielfalt und die Aufgabenleistung mit F. Bereits bei Z auftretende
Pausen wären ohne plastischen Erwerb möglich. Ein Unterschied zwischen F
und Z schließt veränderte Folgeerfahrungen ein. Dieser Zusatz ist eine
explorative Kontrolle und bleibt getrennt vom ursprünglichen Vergleich.

## Ergebnis vom 12. Dezember 2026

**Die Motorik kann pausieren. Die Aufgabe bleibt ungelöst.** Nach
freier und nach angeleiteter Übung kamen je Dateiversuch in 14 der
24 Fenster überhaupt keine Motorimpulse an. Trotzdem erzeugten beide
Netze für beide Aufträge dieselben zehn Zeichen `dadadadada`. In der
Referenz und in der eingefrorenen Kontrolle erhielt die Tastatur in
jedem Fenster einen Anschlag. Alle acht Antworten waren zu lang.

### Rückblick auf die 16 zuvor getakteten Dateiprüfungen

[Die Rekonstruktion](rest_audit.py) prüft die Ankunft der Impulse
eine Mikrosekunde nach Emission, einschließlich möglicher Überträge
aus dem letzten Fenster vor dem Speichern. Zusätzlich werden beide
Tastenflanken, die ausgeführten Aktionskopien und das externe
Freigabemuster geprüft. Von 3.399 Zustellungen entfielen 1.696 auf A
und 1.703 auf D.

| Ausgang | Alle 384 Fenster | Davon 72 freigegeben |
| --- | ---: | ---: |
| Kein Impuls | 0 | 0 |
| Gleiche positive Zahl und identische erste Ankunft | 3 | 0 |
| Gleiche positive Zahl, frühere Ankunft entscheidet | 196 | 36 |
| Unterschiedliche Impulszahlen | 185 | 36 |

In 309 von 312 gesperrten Fenstern lag ein Tastenvorschlag vor. Eine
Regel ohne Zeitentscheid würde in 15 von 16 Läufen mindestens einen
anderen Geräteausgang erzeugen. Ab der ersten Abweichung wäre der
weitere Verlauf unbekannt. Die Tabelle verwendet stets die protokollierte
Geschichte. Ein externer Stopp beim Erreichen der Ziellänge würde die
eigentliche Aufgabe vereinfachen und wurde nicht eingesetzt.

### Auswahl ohne Kenntnis der Aufgaben

[30 Nachläufe](silence.py) auf derselben Folge von Bildern und
Aktionskopien. Die unveränderte Konfiguration reproduzierte in allen
96 Fenstern die Referenz. Die folgende Tabelle fasst pro Zeile drei
Startwerte mit 288 Fenstern zusammen. „Vollständig“ bedeutet, dass
A, D und mindestens eine impulsfreie Pause im selben Block vorkamen.

| Zähler des Faktors über 102 | A | D | Impulsfrei | Exakt unentschieden | Vollständige Blöcke von 12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0,25 | 2 | 3 | 283 | 0 | 0 |
| 0,5 | 55 | 61 | 172 | 0 | 11 |
| 1 | 144 | 128 | 14 | 2 | 4 |
| 1,5 | 116 | 172 | 0 | 0 | 0 |
| 2 | 135 | 152 | 0 | 1 | 0 |
| 2,5 | 106 | 180 | 0 | 2 | 0 |
| 3 | 141 | 146 | 0 | 1 | 0 |
| 4 | 119 | 167 | 0 | 2 | 0 |
| 6 | 134 | 149 | 0 | 5 | 0 |
| 8 | 148 | 138 | 0 | 2 | 0 |

Kein Faktor erfüllte die Forderung über alle zwölf Blöcke. Der zweite
Vergleich entschied mit einer Summe von 34 für 0,5/102 vor 10 für
1/102. Bei 0,5/102 fehlte D im zweiten Block von Seed 72. Aus diesem
engen Bereich folgt keine allgemeine Schwelle für Intelligenz.

### Tatsächliche Übung im Klassenraum

Die freie Referenz R, F und Z sahen beim Start pixelgenau denselben
Desktop. F und Z hatten zudem einen identischen anfänglichen
Strukturbericht. Die sichtbare Lernumgebung in K unterschied sich
bereits vor der ersten Taste. Ein Beitrag umfasst jeweils vier
Anschläge. Ein Rest von bis zu drei Zeichen bleibt gesondert erhalten.

| Bedingung | Anschläge | Impulsfreie Fenster je Block | Ausgeglichene Beiträge | Wechsel zwischen Tasten | Rest |
| --- | ---: | --- | ---: | ---: | ---: |
| R, freie Referenz | 95 | 0 / 0 / 0 / 0 | 3/23 | 45/94 | 3 |
| F, frei | 48 | 8 / 16 / 12 / 12 | 9/12 | 35/47 | 0 |
| K, sichtbare Korrektur | 47 | 12 / 12 / 12 / 13 | 9/11 | 37/46 | 3 |
| Z, frei und eingefroren | 96 | 0 / 0 / 0 / 0 | 3/24 | 16/95 | 0 |

Die eine Enthaltung in R war ein exakter Gleichstand. Die letzten
28 Anschläge in F und die letzten 36 in K wechselten lückenlos.
In F waren alle neun ausgeglichenen Beiträge DADA, in K acht von neun
ADAD. Ein einfacher Wechselrhythmus kann so eine scheinbar erfolgreiche
Mengenleistung ergeben.

Der lokale Partner wählte bei K unter vorbereiteten Rückmeldungen.
Alle elf Antworten wurden bestätigt und auf nachfolgenden Eingabebildern
nachgewiesen. Es gab keine Ersatzantwort. Bei acht Beiträgen war die
nächste Taste schon vor dem ersten Bildnachweis gewählt. Nach den beiden
ungleichen Beiträgen folgte einmal ein ausgeglichener Vierer. Auch ab
der separaten Grenze von 100 ms nach Gastbestätigung war einer von zwei
Vierern ausgeglichen. Der Plan und diese Daten tragen keine Aussage
über einen ursächlichen Unterrichtserfolg.

| Netzwerk | Gemessene Spikes | Summe absoluter Gewichtsänderungen | Neu gebildete Synapsen | Entfernt |
| --- | ---: | ---: | ---: | ---: |
| R | 1.479.682 | 567,79 | 512 | 0 |
| F | 1.482.531 | 563,35 | 512 | 0 |
| K | 1.453.616 | 561,64 | 512 | 0 |
| Z | 2.115.714 | 0,00 | 0 | 0 |

Der [zusätzliche feste Nachlauf](rest_fixed.py) hält auch die späteren
Eingabebilder und Aktionskopien auf der Kalibrierfolge konstant. Mit
0,5/102 und aktiven Lernmechanismen reproduzierten die Seeds 71, 72
und 73 ihre 56, 59 und 57 Pausen. Eingefroren blieben in allen drei
Läufen null Pausen. Damit reicht der kleinere Anfangsfaktor hier allein
nicht aus. Der Vergleich schaltet Gewichtslernen, Strukturentwicklung
und Homöostase gemeinsam um. Der Anteil der einzelnen Mechanismen
bleibt offen. Diese Zusatzkontrolle verwendet die Kalibrierdaten erneut.

### Prüfung ohne Partner

Für jeden Auftrag war das erste Sensorbild über alle vier Bedingungen
identisch. Zwischen den Aufträgen änderten sich ausschließlich 70 Pixel
im Zeichenfeld des ersten Buchstabens von a7 oder d7. Die abschließende
Zeile in Mousepad wurde in allen acht Videos getrennt geprüft. Die
Eingaben standen direkt hinter der Anweisung. Alle sichtbaren Folgen
stimmten mit den protokollierten Anschlägen überein.

| Zustand | Erste Taste in beiden Tests | Länge je Antwort | Zusätzliche Zeichen je Antwort | Erste abweichende Entscheidung | Erste abweichende Taste nach Entfernen der Pausen | Impulsfreie Fenster am Ende a7 / d7 |
| --- | --- | ---: | ---: | ---: | --- | --- |
| R | A in Fenster 1 | 24 | 23 | 8 | 8 | 0 / 0 |
| F | D in Fenster 4 | 10 | 9 | 11 | keine | 0 / 0 |
| K | D in Fenster 4 | 10 | 9 | 22 | keine | 2 / 1 |
| Z | D in Fenster 1 | 24 | 23 | 8 | 8 | 0 / 0 |

Nur F und K bestanden das technische Kriterium über alle vier
Übungsblöcke und beide Dateiprüfungen. In diesen vier Prüfungen
waren die 40 Tasten jeweils durch unterschiedliche Impulszahlen
entschieden. Die übrigen 56 Fenster waren vollständig impulsfrei.
Über alle acht Versuche passte die erste Taste viermal. Kein Netz
unterschied die Aufgaben anhand dieser ersten Taste.

### Der blinkende Cursor kann die folgende Wahl ändern

Die unabhängige Koordinationssitzung hat die bewegten Originalbilder
bis zur ersten abweichenden Ausgabe paarweise geprüft. Die 192
unveränderten Entscheidungen einschließlich der ersten Impulszeiten
und alle acht Endzustände waren reproduzierbar. Bei R, F und Z lagen
die Pixelunterschiede bis zur Trennung vollständig im Zielzeichen.
Bei K unterschieden sich zusätzlich in den Fenstern 11, 14 und 21
je 18 Pixel an der jeweiligen Schreibmarke.

In K genügte es, ausschließlich die 18 Pixel bei x = 368 und
y = 86 bis 103 im 21. Eingabebild zwischen den Versuchen zu tauschen.
In Fenster 22 entfiel dann das A bei a7, bei d7 erschien ein A.
Der durchgehende Tausch nur des Zielzeichens reproduzierte in K in
keiner Richtung den jeweils anderen Verlauf. Mit d im a7-Verlauf
erschien bereits in Fenster 20 ein D anstelle einer Pause. Mit a im
d7-Verlauf blieb die Auswahl bis einschließlich 22 unverändert.
Der Versuchsaufbau erlaubt damit keine eindeutige Zuschreibung der
ersten abweichenden Wahl an den Zielbuchstaben. Diese nachträgliche
Kontrolle verändert keine Originalaufnahme und erreicht keinen Gast.

### Wie viel vom Zeichen erreicht die Sensorik?

Für die [ergänzende Standbildkontrolle](rest_still.py) wurde das erste
volle Sensorbild jedes Tests 24-mal ohne Desktopveränderungen verwendet.
Jeder Zweig begann mit dem originalen Speicherstand und seiner ausstehenden
Kopie. Danach wurde die jeweils eigene neue Auswahl zurückgemeldet.
Alle acht ersten Schritte stimmten mit dem Live-Lauf überein. Keine Taste
wurde an die VM gesendet.

| Zustand | Erste abweichende Motorzählung | Erste abweichende Auswahl einschließlich Ruhe |
| --- | ---: | ---: |
| R | 19 | 16 |
| F | keine | keine |
| K | 13 | 14 |
| Z | 7 | 8 |

Eine frühere Auswahländerung als Zähländerung ist durch die
Zeitentscheidung möglich. Die beiden Bilder können so bei gleichem
Startzustand spätere Ausgänge verändern. Auch Z reagiert auf die
Änderung. Das belegt keine erlernte Bedeutung.

Für dieselben zwei Standbilder liefert der
[bedingte Lean-Satz zur Unterscheidbarkeit](https://github.com/SirGator/NERVA_Math/blob/bbd866c6815c4d1deba596d63a66f6d11eba5511/research/validation/CheckVisualAffinity.lean)
mit der [numerischen Rechnung](delay_pixels.py) folgende Obergrenzen
für eine ideale binäre Unterscheidung bei gleicher Vorwahrscheinlichkeit.
Vorausgesetzt sind unabhängige Poisson-Kanäle mit konstanten Bildraten
und keine zusätzliche Information über das Bild. Die Spalten sind
Obergrenzen, keine gemessenen Erfolgsraten des Netzes.

| Grauraster | Kanäle mit geänderter Rate | 1 Fenster | 8 Fenster | 24 Fenster |
| --- | ---: | ---: | ---: | ---: |
| 32² | 3 | 50,19 % | 50,55 % | 50,95 % |
| 64² | 3 | 50,78 % | 52,21 % | 53,83 % |
| 128² | 5 | 55,61 % | 65,52 % | 75,60 % |
| 256² | 12 | 66,62 % | 88,99 % | 98,47 % |

Nur 64² wurde in der Live-Reihe eingesetzt. Diese Modellgrenzen
gelten weder automatisch für gekoppelte Zufallsfolgen mit gleichem
Seed noch für einen sich verändernden Desktop. Der Vergleich motiviert
größere sichtbare Schrift und eine getrennte Untersuchung der Auflösung.

### Formale Trennung

[CheckMotorRest.lean](https://github.com/SirGator/NERVA_Math/blob/41e69fe6073d4611793f5e1ef4e2206dab74372f/research/validation/CheckMotorRest.lean)
beweist die Fälle für fehlende Impulse, Gleichstand und Freigabe.
Bei drei unabhängigen Gelegenheiten mit gleicher Aktivierungswahrscheinlichkeit
ist die Wahrscheinlichkeit für genau einen Anschlag höchstens 4/9,
bei fairer Zeichenwahl für genau einen bestimmten Buchstaben höchstens
2/9. Ein Gegenbeispiel mit abhängigen Entscheidungen zeigt, warum diese
Kontrolle nicht allgemein für rekurrente Netze gilt. Für 24 unabhängige
Gelegenheiten ist die entsprechende Einzelanschlagswahrscheinlichkeit
24 p (1−p)²³. Identische Zeichenfolgen können die beiden verschiedenen
Einzelaufträge nicht zugleich erfüllen.

### Reproduktion und Abweichungen

Der [Vorabplan](https://github.com/SirGator/NERVA_Modell/commit/83fadb401252c40e2e2063f09002cc46e701601f)
lag vor dem ersten Dateitest vor. Die zusätzliche eingefrorene Kontrolle
wurde vor ihrer Ausführung ergänzt. Beim Erweitern des laufenden
Startskripts las die bereits laufende Shell nach Abschluss von F und K
ein verschobenes Dateiende und meldete einen Syntaxfehler. Beide Läufe
waren bereits vollständig gespeichert. Die endgültige Skriptfassung
besteht die Syntaxprüfung. Vor K mit d7 scheiterte eine Vorbereitung an
der Bildschirmleiste. Das leere Journal bestätigt null Modellabfragen.
Der zweite Aufbau bestand die Pixelprüfung. Kein begonnener Modelllauf
wurde verworfen.

Elf neue ungeschnittene Aufnahmen, 7.014 Kamerabilder bei 10 Hz ohne
technische Bildwiederholung, 480 Modellfenster und 327 übertragene
Anschläge. Alle Beobachterzwillinge stimmten überein. Für jede der elf
Aufnahmen reproduzierten ein durchgehender und ein nach sieben Fenstern
neu gestarteter Nachlauf die vollständigen Modellmessungen außer der
Rechenzeit sowie den binär identischen Endzustand. Die Rohdaten, die
lokalen Filme 79 bis 89 und die Gespräche verbleiben privat.

Es gelten die [beiden Gäste und das archivierte Programm](PACED.md#betrieb)
der vorigen Reihe. Unter research mit OUT außerhalb der Repositories,
CLASS und STATE für die getrennten Gastzustände, PANEL für das
Referenzbild der Uhr und NERVA_OBSERVER_BINARY für dieselbe ausführbare
Datei werden die folgenden Befehle nacheinander ausgeführt. Vorhandene
Eingaben sind pacestartI71, pacestartF71 und die abgeschlossenen früheren
pbl-Versuche. Für neue Aufnahmen eigene leere Zielverzeichnisse verwenden.

```bash
umask 077
python3 -m observatory.rest_audit "$OUT"/pbl*71 --windows
python3 -m observatory.silence "$OUT/pacestartI71" "$OUT/calibration"
export REPORT="$OUT/calibration/report.json"
bash observatory/rest.sh R
bash observatory/rest.sh practice
bash observatory/rest.sh F
bash observatory/rest.sh K
bash observatory/rest.sh frozen
bash observatory/rest.sh Z
python3 -m observatory.rest_test "$OUT"/rest{R,F,K,Z}{a7,d7}71 --report "$REPORT"
python3 -m observatory.rest_fixed "$OUT/pacestartI71" --report "$REPORT"
for arm in R F K Z; do
    python3 -m observatory.rest_still "$OUT"/rest"$arm"{a7,d7}71
done
for session in "$OUT"/rest{F,K,Z}71 "$OUT"/rest{R,F,K,Z}{a7,d7}71; do
    python3 -m observatory.native_check "$session" "$session-replay" --split 7
done
```

Der [Auswerter](rest_test.py) kennzeichnet die Filmprüfung separat.
Die übermittelten Tasten allein belegen den sichtbaren Endzustand
nicht. Die Blindtests verwenden zwei unterschiedliche Kürzel
bei identischer Satzschablone und genau einen gemeinsamen Seed. Es
gibt noch keinen Nachweis für selbstständiges Öffnen der Datei,
Aufgabenverständnis, gerichtetes Anhalten oder Übertragung des Unterrichts.

## Lokaler Filmvergleich

[Der Vergleich](rest_view.py) benötigt die acht Messordner, den
Kalibrierbericht und die separat aufbewahrten Veröffentlichungspakete
mit Full.mp4 und Provenance.json. Er gleicht Prüfsummen, Bildzahl,
Tastaturereignisse und Kamerazeiten vor dem Export ab.

```bash
python3 -m observatory.rest_view "$OUT" "$REPORT" "$FILMS"
```

Die erzeugte Vergleich.html funktioniert im selben Verzeichnis ohne
Server. Sie zeigt zwei auswählbare Aufnahmen vom ersten Kamerabild
nach der jeweiligen Sensorabfrage an. In Echtzeit können die Schritte
wegen der gemessenen unterschiedlichen Rechenzeiten auseinanderlaufen.
Ein Schrittsprung richtet beide Filme nach derselben Fensternummer aus.
Die Zielposition liegt nach dem protokollierten Loslassen, mit bis zu
zwei weiteren Kamerabildern für die Darstellung im Editor und immer
vor der nächsten Entscheidung. Bei Stille zählt das leere Geräteereignis.
Die Vorlage enthält keine Aufnahmen, Eingabeprotokolle oder Versuchsdaten.

Optional bindet `--cursor-report PFAD` den gesonderten Nachlauf aus
`research/reply_effect/glyph.py` ein. Die Anzeige des Cursorbefunds
setzt passende Journalprüfsummen und den beidseitigen Wechsel zwischen
A und Pause voraus.
