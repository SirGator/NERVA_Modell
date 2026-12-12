# H128 · Mehr Übung, aber noch keine passende Befehlsfolge

**0 von 64 Übungen und 0 von 36 Prüfungen gelöst.** In allen
18 Paaren änderte der Austausch von „contents“ gegen „location“
mindestens eine eigene Entscheidung. Das galt auch in den festen
Kontrollgruppen. Nach 32 Übungen zeigte die erste Taste bei der
neuen Formulierung keinen Vorteil der passenden Vorführung.

[Vorabplan](H128.md) · [Erhebung](binding_study.py) ·
[Auswertung](binding_score.py) · [Begleituntersuchung der Sensorik](H129-results.md)

## Die Prüfungen ohne Unterricht

Jede Zeile enthält vier Prüfungen aus demselben Speicherstand.
In den Spalten Show und Give steht zuerst die erste eigene Taste
bei der Inhaltsfrage, dann jene bei der Pfadfrage. Nach dem
Mittelpunkt folgt die Nummer der ersten unterschiedlichen Wahl
ab eins. „Leer“ bezeichnet die Leertaste. Die vier Prüfungen
umfassen zusammen 64 freie Entscheidungen je Zeile.

| Verlauf | Übungen | Show | Give | Anschläge | Tastenarten | Enter | Rücktaste | Motorimpulse |
|---|---:|---|---|---:|---:|---:|---:|---:|
| Start | 16 | Enter / Enter · 7 | Enter / Enter · 7 | 56 | 12 | 7 | 0 | 896 |
| Passend | 24 | L / L · 10 | S / S · 4 | 64 | 14 | 4 | 5 | 1250 |
| Passend | 32 | J / J · 2 | K / Enter · 1 | 64 | 17 | 2 | 0 | 1565 |
| Vertauscht | 24 | R / R · 4 | R / R · 7 | 64 | 12 | 0 | 0 | 1905 |
| Vertauscht | 32 | D / D · 2 | D / D · 2 | 64 | 14 | 1 | 0 | 1836 |
| Fest passend | 24 | C / X · 1 | K / K · 8 | 64 | 14 | 8 | 0 | 1432 |
| Fest passend | 32 | Y / Leer · 1 | Q / Leer · 1 | 62 | 19 | 0 | 0 | 507 |
| Fest vertauscht | 24 | C / K · 1 | K / X · 1 | 63 | 16 | 0 | 0 | 777 |
| Fest vertauscht | 32 | Y / Leer · 1 | Q / Leer · 1 | 63 | 17 | 4 | 0 | 952 |

Bis einschließlich der ersten unterschiedlichen Wahl waren alle
vorherigen eigenen Eingaben gleich. In der Vorschau und in jedem
dieser Eingabebilder unterschieden sich jeweils genau 2.000
Sensorpixel im Wort und kein Pixel außerhalb. Das belegt eine
Wirkung der sichtbaren Schrift auf die Motorik in diesen Paaren.
Ab der ersten anderen Wahl können die Tastenrückmeldung und der
Bildschirm selbst neue Unterschiede hervorrufen.

Bei 576 Entscheidungen gab es 564 eigene Anschläge, neun Fenster
ohne Motorimpulse und drei unaufgelöste Gleichstände. Die 29
physischen Tasten kamen zusammen alle vor. Es gab 44 L, 13 S,
fünf P, vier W und 19 D. In keiner einzigen Prüfung waren alle
für die passende Eingabe erforderlichen Tasten samt Enter vorhanden,
selbst ohne Vorgabe einer Reihenfolge. Die 26 Folgebilder nach
Enter zeigen 15 unbekannte Befehle und elf leere Eingaben.
Auch unter Berücksichtigung von Rücktasten und vorangegangenen
Fehlern gab es keine korrekte Lösung.

Nach 32 Übungen mit passender Vorführung tippte das Netz zur
neuen Inhaltsfrage `ksjhslhfbfeefeew`. Bei der Pfadfrage folgte
auf Enter eine leere Zeile, danach kam `jqeslw bfvemkwx`.
Beide letzten Zeilen blieben unabgeschickt. Die einzige passende
erste Taste aller 36 Prüfungen war das L bei Show nach 24 Übungen.
Bei der Pfadfrage begann das Netz dort ebenfalls mit L.

## Vergleich der vier Verläufe

Für das Paar zählt die erste gesendete Taste L bei der Inhaltsfrage
+1 und bei der Pfadfrage −1. Für P ist es umgekehrt. Alle anderen
Tasten tragen null bei. D ist die Differenz zwischen passender
und vertauschter Vorführung bei aktiver Anpassung abzüglich
derselben Differenz bei festen Gewichten und Motorströmen.

| Auftrag | Übungen | Passend | Vertauscht | Fest passend | Fest vertauscht | D | Mindestens gleicher Betrag |
|---|---:|---:|---:|---:|---:|---:|---:|
| Show | 24 | 0 | 0 | 0 | 0 | 0 | 812 / 812 |
| Give | 24 | 0 | 0 | 0 | 0 | 0 | 812 / 812 |
| Show | 32 | 0 | 0 | 0 | 0 | 0 | 812 / 812 |
| Give | 32 | 0 | 0 | 0 | 0 | 0 | 812 / 812 |

Der geplante Hauptvergleich für Give nach 32 Übungen liegt bei
null. Bei allen 812 gemeinsamen Umbenennungen der Tasten ist der
Betrag mindestens so groß. 702 ergeben dort genau null, 54 jeweils
−1 und +1 sowie eine jeweils −2 und +2. Für Show nach 32 Übungen
liefern alle 812 Umbenennungen null. Das sind Vergleichszahlen
für die vorhandenen Aufnahmen. Eine tatsächliche Änderung der
Belegung würde auch die späteren Bildgeschichten verändern.

[Lean](https://github.com/SirGator/NERVA_Math/blob/5a0ea9bd2c0f67d578f6cdf4c3159e24edcf2372/research/validation/CheckTerminalBinding.lean)
beweist die Grenzen −8 und +8 und die Symmetrie der Referenz.
Ein positives D wäre auch allein durch die Verschlechterung des
vertauschten Verlaufs möglich. Umgekehrt bedeutet D gleich null
keine Gleichheit der gesamten Tastenfolgen. Die Teilmessung
erfasst nur L und P an erster Stelle. Aus einem Ausgangszustand
und zwei fast identischen Formulierungen folgt keine allgemeine
Aussage über Lernzeit oder Netzgröße. Die feste Kontrolle
schaltet Gewichtsänderungen und lokale Motorregelung gemeinsam
aus. Die beiden Anteile lassen sich damit nicht einzeln erklären.

## Gleicher Ausgangspunkt und vier Fortsetzungen

Die gemeinsame Vorgeschichte sind acht Übungen aus
[H120](H120-results.md) mit vollständiger Abdeckung der
Rückmeldung und acht weitere aus [H124](H124-results.md)
mit schneller lokaler Motorregelung. Der Zustand bei Takt 8.240
enthielt auch die ausstehende eigene Taste L. Seine SHA-256 war
`a6ea5dc8fdbfca4e77517f8579344426b9c92d1509552a568184e0d32bb3f8bb`.
Die beiden geprüften Programme aus H124 blieben unverändert.

Eine Million verbundene Kernzellen in acht Regionen, insgesamt
1.012.346 Neuronen und 52.014.848 logische Kontakte. Alle Verläufe
verwenden dieselben 29 Tasten. Die Rückmeldung einer eigenen Taste
erreicht 256 Zellen. Für jede Labortaste fehlt diese Rückmeldung.
Jedes Fenster umfasst 32 Takte zu 10 ms mit einem neuen Bild vom
gesamten 1.280 × 800 Pixel großen Desktop. Nach Abdunklung messen
drei Ebenen mit je 64 × 64 Kanälen die Helligkeit sowie die positiven
und negativen Änderungen. Ein externer Vergleich der Motorimpulse
gibt höchstens eine tatsächliche Taste frei. Alle Messungen und
Bewertungen bleiben außerhalb des Lernvorgangs.

Das Labor öffnete Aufgabe.txt und Terminal vorab in Debian 13.
Die Fragen begannen beim Üben mit „Show“. Bei passender Vorführung
sah das Netz für „contents“ die Eingabe `ls`, für „location“ die
Eingabe `pwd`, jeweils mit Enter. Der gegenläufige Verlauf vertauschte
die Befehle gezielt. In allen vier Verläufen gab es acht Vorführungen
je Befehl. In jeder Übung blieben sechs Beobachtungsfenster für die
eigene Tastatur gesperrt. Nach Wiederherstellung des leeren Prompts
folgten zehn eigene Entscheidungen. Das Netz lief dabei durch.
Bei aktiver Anpassung liefen lokale Paarplastizität und die Regelung
jeder Motorzelle mit Rate 1. In den beiden festen Vergleichsgruppen
blieben die rekurrenten Gewichte und Motorströme unverändert.
Die schnelle Dynamik und die Rückmeldung eigener Tasten liefen
auch dort weiter. Die Topologie blieb in allen Gruppen fest.

Nach insgesamt 24 und 32 Übungen erreichte das Netz Takt 12.336
und 16.432. Das entspricht 122,88 bzw. 163,84 Sekunden Übungszeit
zuzüglich der ersten 48 Takte vor Beginn der Übungen. Jede
Prüfung startete aus einem eigenen neu geladenen Speicherstand.
Ein Vorschaufenster zeigte bereits die Aufgabe, danach waren 16
eigene Entscheidungen möglich. Gewichte und Motorströme blieben
im Test fest. Kein Gesprächspartner, keine Vorführung, keine
Rückgabe der Bewertung. Die abgewandelte Formulierung begann
mit „Give“. Der Wechsel des Verbs betraf 1.257 Bildpunkte im
Original. Die beiden Substantive unterschieden sich an denselben
2.032 Stellen wie beim ursprünglichen Satz. Das ist eine enge
Übertragungsprobe mit gleichbleibendem Textort.

## Was in den Übungen geschah

Je Verlauf 160 eigene Entscheidungen nach den Vorführungen.
Die Hälften umfassen je 80 Entscheidungen. Als passender Anfang
zählt die erste tatsächlich gesendete Taste für die sichtbare
Frage, auch bei vertauschter Vorführung.

| Verlauf | Anschläge 17–24 / 25–32 | Tastenarten | Stille | Gleichstand | Passender Anfang | Enter | Rücktaste |
|---|---:|---:|---:|---:|---:|---:|---:|
| Passend | 60 / 60 | 28 | 40 | 0 | 1 | 9 | 5 |
| Vertauscht | 60 / 62 | 28 | 38 | 0 | 0 | 2 | 5 |
| Fest passend | 74 / 79 | 25 | 7 | 0 | 3 | 3 | 1 |
| Fest vertauscht | 75 / 77 | 27 | 7 | 1 | 0 | 3 | 1 |

Bei den 17 eigenen Enter-Anschlägen zeigte das Folgebild im Gast
14 unbekannte Befehle und drei leere Zeilen. Unter anderem tippte
der passende Verlauf in Übung 18 zur Frage nach dem Pfad `pl`
gefolgt von Enter. Debian meldete den Fehler, unmittelbar danach
kam erneut Enter. In Übung 31 entfernte eine Rücktaste das Y aus
`erkqny`. Es entstand `erkqnihb`. Keine der 64 Übungen enthielt
überhaupt alle für die richtige Antwort nötigen Tasten, auch wenn
man Reihenfolge und zusätzliche Anschläge außer Acht lässt.

| Verlauf | Kernimpulse | Zwischen Regionen | Erhöhungen | Absenkungen | Motorimpulse | Mittlerer Motorstrom nach 24 / 32 Übungen |
|---|---:|---:|---:|---:|---:|---:|
| Passend | 452.092.749 | 781.007.789 | 550.406.478 | 523.803.882 | 10.678 | 5,218 / 7,557 |
| Vertauscht | 444.662.030 | 768.157.245 | 537.275.721 | 509.561.453 | 10.572 | 8,241 / 8,551 |
| Fest passend | 450.439.820 | 778.112.027 | 0 | 0 | 9.535 | 4,957 / 4,957 |
| Fest vertauscht | 450.411.218 | 778.060.151 | 0 | 0 | 9.350 | 4,957 / 4,957 |

Die neuronalen Summen enthalten die 96 Beobachtungsfenster pro
Verlauf. Ein Kontakt kann mehrfach gezählt sein. In beiden aktiven
Verläufen nahm jede Motorzelle 410 Anpassungen in der ersten
und 409 in der zweiten Hälfte vor. Die Uhr lief ab Takt 4.144
auch über die Speichergrenze weiter. Die erste Anpassung nach
der Übernahme erfolgte bei Takt 8.244. In beiden festen Gruppen
blieben die Gewichte und Motorströme gleich.

## Welche Messungen sind abgesichert?

Die 1.024 Übungsfenster enthalten 640 eigene Entscheidungen.
In den 612 Prüffenstern waren es 576. Für die Kalibrierung mit
der früheren Testserie dienten die beiden Aufgaben mit bereits
sichtbarer Show-Vorschau. Für beide Aufgaben bestätigte
die Prüfung jeweils neun identische Eingänge einschließlich
der Vorschau und alle acht eigenen Entscheidungen des
[früheren Versuchs](H124-results.md).

Der [vollständige Nachlauf](binding_audit.py) bestätigte alle
1.636 Fenster und die gespeicherten Zustände nach jeder Hälfte
der vier Übungsreihen und nach jeder der 36 Prüfungen. Alle 44
Endzustände stimmten bytegenau überein. Dabei erhielt das Netz
die archivierten Sensorbilder und die vorherigen eigenen Tasten.

Die [getrennte Rechnung](binding_check.py) bestätigte die
Helligkeits- und Änderungskanäle sowie die Motorströme und
Motorimpulse für 52.352 Takte mit 1.518.208 Messwerten der
29 Motorzellen. Einschließlich gesperrter Fenster gab es 40.135
Motorimpulse beim Üben und 17.595 in den Prüfungen. Kein Strom
erreichte die Grenzen von ±25. Die höchste gemeldete Prozessspitze
der Modellerhebung lag bei 81,56 MB. Die Speicherstände lagen
zwischen 58.967.601 und 58.987.993 Byte. Die Größenangaben schließen
die VM und die Kamera aus.

Die drei Aufzeichnungen für Einrichtung, Übung und Prüfung ergeben
zusammen 15.302 Bilder bei zehn Bildern pro Sekunde. Darin enthalten
sind 5.785 Wiederholungen, davon 4.039 beim Einrichten mit den
beiden Speichervorgängen im Gast. Der Vollfilm läuft 25 Minuten
und 30,2 Sekunden. Die erste Übung beginnt bei 07:00,3 und die
erste Prüfung bei 18:40,7. Die Kurzfassung zeigt aus dem passenden
Verlauf die Übungen 31 und 32 und die beiden Give-Prüfungen nach
der letzten Übung in 46,1 Sekunden. Beide Filme bleiben lokal.

## Reproduktion mit den privaten Archiven

Aus `NERVA_Modell/research`. H128 liegt neben H105, H120 und H124.
GUEST ist eine isolierte Arbeitskopie des H126-Gasts mit den Ansichten
aus H120. Für neue Aufnahmen und die separate Motorprüfung jeweils
leere Zielordner verwenden. Die Modellprozesse und der unabhängige
Prüfer laufen in getrennten Diensten mit 8 GiB Speichergrenze
und deaktiviertem Swap. Die VM erhält separat 4 GiB.

```bash
umask 077
python3 -B -m unittest intrinsic.test_binding_score
python3 -B -m intrinsic.binding_desk "$GUEST" "$DATA/setup"
python3 -B -m intrinsic.binding_prepare "$DATA"
python3 -B -m intrinsic.binding_check "$DATA" "$MOTORS" build
for phase in train tests
do
  python3 -B -m intrinsic.binding_study "$GUEST" "$DATA" "$phase"
  python3 -B -m intrinsic.binding_audit "$DATA" "$phase" --quick
  python3 -B -m intrinsic.binding_check "$DATA" "$MOTORS" "$phase"
  python3 -B -m intrinsic.binding_audit "$DATA" "$phase"
done
python3 -B -m intrinsic.binding_score "$DATA"
```

Der [Erhebungsplan](H128.md) lag vor der Aufnahme fest. Bei
der Entwicklung des Auswerters fiel auf, dass H124 zweimal
dieselben Sätze mit unterschiedlicher Vorschau geprüft hatte.
Die [Kalibrierung](binding_score.py) verwendet deshalb die
Durchgänge mit sichtbarer Aufgabe und endet beim ersten
abweichenden Sensorbild. Diese Änderung betrifft ausschließlich
die nachträgliche Prüfung des Ausgangszustands.
